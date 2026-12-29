#! Package specdraw:util
#! Parallel strip renderer for SpecDraw [DrawDoc] layers.

## Renders visible [DrawDoc] layers onto a [DrawContext], parallelizing vector
## path tessellation and horizontal strip rasterization via [ThreadScope].
Class is CanvasLayerRenderer{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [DrawContext, FillStyle, PixelCanvas, VectorPath]],
		['base', 'media', MediaImageCache],
		['base', 'struct', Array],
		['base', 'sys', [as Defer(), as Mem()]],
		['base', 'sys', 'thread', ThreadScope],
		['specdraw', 'model', [DrawDoc, DrawShape, FillKind, ShapeKind]],
		['specdraw', 'util', TextLayoutUtil]
	];

	## Paints all visible layers of [doc] into [ctx] at document origin ([ox], [oy]).
	held Function is paintDocLayers(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc){
		local PixelCanvas is targetPx: ctx:canvas;
		local Int is cX0: if({ ctx:hasClip }, { ctx:clipX }, { 0 });
		local Int is cY0: if({ ctx:hasClip }, { ctx:clipY }, { 0 });
		local Int is cW: if({ ctx:hasClip }, { ctx:clipW }, { targetPx:width });
		local Int is cH: if({ ctx:hasClip }, { ctx:clipH }, { targetPx:height });
		if { cX0 < 0 } then { cW: cW + cX0; cX0: 0; }
		if { cY0 < 0 } then { cH: cH + cY0; cY0: 0; }
		if { cX0 + cW > targetPx:width } then { cW: targetPx:width - cX0; }
		if { cY0 + cH > targetPx:height } then { cH: targetPx:height - cY0; }
		if { cW <= 0 || cH <= 0 } then { return; }

		local Float is sxScale: if({ ctx:hasVisual }, { ctx:visScaleX }, { 1.0 });
		local Float is tolDoc: VectorPath:toleranceFor(quality: ctx:quality, scale: sxScale);
		local Int is totalShapes: 0;
		local [DrawShape] is staleShapes: [];
		local Array of DrawShape is visShapes: Array();
		doc:collectVisibleShapes(out: visShapes);
		times visShapes:length() { (Int is si)
			local DrawShape is s: visShapes:get(index: si);
			if { s:kind == ShapeKind:TEXT } then {
				TextLayoutUtil:syncPointTextBounds(ctx: ctx, hasCtx: true, s: s);
			}
			local Int is pad: s:strokeWidth + 4;
			if { ctx:isVisibleRect(
				x: (ox + s:x - pad) as Float, y: (oy + s:y - pad) as Float,
				w: (s:w + pad * 2) as Float, h: (s:h + pad * 2) as Float
			) } then {
				if { (s:kind == ShapeKind:POLYGON || s:kind == ShapeKind:CURVE) && s:needsVectorPath(tolDoc: tolDoc) } then {
					staleShapes:push(item: s);
				}
				totalShapes: totalShapes + 1;
			}
		}
		if { totalShapes == 0 } then { return; }

		CanvasLayerRenderer:prepPolylineCache(staleShapes: staleShapes, tolDoc: tolDoc);

		local Int is stripCount: 1;
		if { totalShapes >= 8 && cH >= 64 } then {
			stripCount: if({ totalShapes >= 32 && cH >= 128 }, { 16 }, { 8 });
		}
		local Float is syScale: if({ ctx:hasVisual }, { ctx:visScaleY }, { 1.0 });
		local Float is syAnchor: if({ ctx:hasVisual }, { ctx:visAnchorY }, { 0.0 });
		local Float is sxAnchor: if({ ctx:hasVisual }, { ctx:visAnchorX }, { 0.0 });

		if { stripCount <= 1 } then {
			CanvasLayerRenderer:paintStrip(ctx: ctx, ox: ox, oy: oy, shapes: visShapes);
			return;
		}

		local Int is nVis: visShapes:length();
		local Int is bufPtr: Mem:alloc(bytes: nVis * 8);
		Defer:push(action: local Function(){
			Mem:free(ptr: bufPtr);
		});
		times nVis { (Int is vi)
			Mem:storeI64(ptr: bufPtr, byteOffset: vi * 8, val: Mem:objToAddr(obj: visShapes:get(index: vi)));
		}

		local Int is pxPtr: targetPx:pixelsAddr();
		local Int is pxW: targetPx:width;
		local Int is pxH: targetPx:height;
		local RenderQuality is qVal: ctx:quality;
		local Boolean is hasVis: ctx:hasVisual;
		local Int is stepH: (cH + stripCount - 1) / stripCount;
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _err){ return false; },
			body: local Function(ThreadScope is scope){
				times stripCount { (Int is ti)
					local Int is y0: cY0 + ti * stepH;
					local Int is y1: y0 + stepH;
					if { y1 > cY0 + cH } then { y1: cY0 + cH; }
					if { y1 > y0 } then {
						scope:spawn(task: local Function(){
							local PixelCanvas is wPx: (width: 0, height: 0);
							Defer:push(action: local Function(){
								wPx:pixelsPtr: 0;
							});
							wPx:width: pxW;
							wPx:height: pxH;
							wPx:pixelsPtr: pxPtr;
							local DrawContext is wCtx: (canvas: wPx);
							wCtx:quality: qVal;
							wCtx:setClip(x: cX0, y: y0, w: cW, h: y1 - y0);
							if { hasVis } then {
								wCtx:pushVisual(scaleX: sxScale, scaleY: syScale, anchorX: sxAnchor, anchorY: syAnchor);
							}
							CanvasLayerRenderer:paintStripBuf(ctx: wCtx, ox: ox, oy: oy, bufPtr: bufPtr, count: nVis);
						});
					}
				}
			}
		);
	}

	local held Function is prepPolylineCache([DrawShape] is staleShapes, Float is tolDoc){
		if { staleShapes:length() < 8 } then {
			each staleShapes { (DrawShape is sh)
				sh:ensureVectorPath(tolDoc: tolDoc);
			}
			return;
		}
		local Int is n: staleShapes:length();
		local Int is bufPtr: Mem:alloc(bytes: n * 8);
		Defer:push(action: local Function(){
			Mem:free(ptr: bufPtr);
		});
		times n { (Int is bi)
			Mem:storeI64(ptr: bufPtr, byteOffset: bi * 8, val: Mem:objToAddr(obj: staleShapes:get(index: bi, default: DrawShape())));
		}
		local Int is prepWorkers: if({ n >= 64 }, { 8 }, { 4 });
		local Int is chunkSz: (n + prepWorkers - 1) / prepWorkers;
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _err){ return false; },
			body: local Function(ThreadScope is scope){
				times prepWorkers { (Int is wi)
					local Int is cStart: wi * chunkSz;
					local Int is cEnd: cStart + chunkSz;
					if { cEnd > n } then { cEnd: n; }
					if { cEnd > cStart } then {
						scope:spawn(task: local Function(){
							times cEnd - cStart { (Int is off)
								local Int is addr: Mem:loadI64(ptr: bufPtr, byteOffset: (cStart + off) * 8);
								local DrawShape is sh: Mem:addrToObj(addr: addr, default: DrawShape()) as DrawShape;
								sh:ensureVectorPath(tolDoc: tolDoc);
							}
						});
					}
				}
			}
		);
	}

	local held Function is paintStrip(DrawContext is ctx, Int is ox, Int is oy, Array of DrawShape is shapes){
		times shapes:length() { (Int is si)
			local DrawShape is s: shapes:get(index: si);
			local Int is pad: s:strokeWidth + 4;
			if { ctx:isVisibleRect(
				x: (ox + s:x - pad) as Float, y: (oy + s:y - pad) as Float,
				w: (s:w + pad * 2) as Float, h: (s:h + pad * 2) as Float
			) } then {
				CanvasLayerRenderer:paintShape(ctx: ctx, ox: ox, oy: oy, shape: s);
			}
		}
	}

	local held Function is paintStripBuf(DrawContext is ctx, Int is ox, Int is oy, Int is bufPtr, Int is count){
		times count { (Int is si)
			local Int is addr: Mem:loadI64(ptr: bufPtr, byteOffset: si * 8);
			local DrawShape is s: Mem:addrToObj(addr: addr, default: DrawShape()) as DrawShape;
			local Int is pad: s:strokeWidth + 4;
			if { ctx:isVisibleRect(
				x: (ox + s:x - pad) as Float, y: (oy + s:y - pad) as Float,
				w: (s:w + pad * 2) as Float, h: (s:h + pad * 2) as Float
			) } then {
				CanvasLayerRenderer:paintShape(ctx: ctx, ox: ox, oy: oy, shape: s);
			}
		}
	}

	local held Function is paintShape(DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape){
		local FillStyle is fillStyle: shape:buildFillStyle();
		if { shape:kind == ShapeKind:POLYGON || shape:kind == ShapeKind:CURVE } then {
			local Float is zScale: if({ ctx:hasVisual }, { ctx:visScaleX }, { 1.0 });
			local Float is tolDoc: VectorPath:toleranceFor(quality: ctx:quality, scale: zScale);
			shape:ensureVectorPath(tolDoc: tolDoc);
			local Array of Float is cxs: shape:cachedXsF();
			local Array of Float is cys: shape:cachedYsF();
			local Int is n: cxs:length();
			if { n < 2 } then { return; }
			local Float is fox: ox as Float;
			local Float is foy: oy as Float;
			if { shape:closed && n >= 3 } then {
				ctx:fillPolygonStyledF(xs: cxs, ys: cys, fill: fillStyle, offX: fox, offY: foy);
			}
			if { shape:strokeWidth > 0 } then {
				local Float is sw: (shape:strokeWidth as Float) * zScale;
				if { sw < 0.75 } then { sw: 0.75; }
				if { shape:closed && n >= 3 } then {
					ctx:strokePolygonF(xs: cxs, ys: cys, color: shape:strokeColor, thickness: sw, offX: fox, offY: foy);
				} else {
					ctx:drawPolylineF(xs: cxs, ys: cys, color: shape:strokeColor, thickness: sw, closed: false, offX: fox, offY: foy);
				}
			}
			return;
		}
		if { shape:kind == ShapeKind:TEXT || shape:kind == ShapeKind:TEXT_BOX } then {
			CanvasLayerRenderer:paintTextShape(ctx: ctx, ox: ox, oy: oy, shape: shape);
			return;
		}
		if { shape:w <= 0 || shape:h <= 0 } then { return; }
		local Int is sx: ox + shape:x;
		local Int is sy: oy + shape:y;
		if { shape:kind == ShapeKind:IMAGE } then {
			local PixelCanvas is src: MediaImageCache:shared:getOrDecode(href: shape:imageHref);
			ctx:blitArgbScaled(
				x: sx, y: sy, w: shape:w, h: shape:h,
				srcAddr: src:pixelsAddr(), srcW: src:width, srcH: src:height
			);
			return;
		}
		if { shape:kind == ShapeKind:RECTANGLE } then {
			if { shape:cornerRadius > 0 || shape:fillKind != FillKind:SOLID } then {
				ctx:fillRoundRectStyled(x: sx, y: sy, w: shape:w, h: shape:h, radius: shape:cornerRadius, fill: fillStyle);
			} else {
				ctx:fillRect(x: sx, y: sy, w: shape:w, h: shape:h, color: shape:fillColor);
			}
			if { shape:strokeWidth > 0 } then {
				if { shape:cornerRadius > 0 } then {
					ctx:strokeRoundRect(
						x: sx, y: sy, w: shape:w, h: shape:h, radius: shape:cornerRadius,
						color: shape:strokeColor, thickness: shape:strokeWidth
					);
				} else {
					ctx:strokeRect(x: sx, y: sy, w: shape:w, h: shape:h, color: shape:strokeColor, thickness: shape:strokeWidth);
				}
			}
			return;
		}
		local Int is rx: shape:w / 2;
		local Int is ry: shape:h / 2;
		local Int is cx: sx + rx;
		local Int is cy: sy + ry;
		ctx:fillEllipseStyled(cx: cx, cy: cy, rx: rx, ry: ry, fill: fillStyle);
		if { shape:strokeWidth > 0 } then {
			ctx:strokeEllipse(cx: cx, cy: cy, rx: rx, ry: ry, color: shape:strokeColor, thickness: shape:strokeWidth as Float);
		}
	}

	local held Function is paintTextShape(DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape){
		local Array of String is lines: TextLayoutUtil:layoutLines(ctx: ctx, hasCtx: true, s: shape);
		local Int is fs: if({ shape:fontSize > 4 }, { shape:fontSize }, { 4 });
		local Int is lh: TextLayoutUtil:lineHeightPx(s: shape);
		local Int is boxX: ox + shape:x;
		local Int is boxY: oy + shape:y;
		local Boolean is clipBox: shape:kind == ShapeKind:TEXT_BOX && shape:w > 0 && shape:h > 0;
		local Boolean is prevHasClip: ctx:hasClip;
		local Int is prevClipX: ctx:clipX;
		local Int is prevClipY: ctx:clipY;
		local Int is prevClipW: ctx:clipW;
		local Int is prevClipH: ctx:clipH;
		if { clipBox } then {
			local Int is cx0: boxX;
			local Int is cy0: boxY;
			local Int is cx1: boxX + shape:w;
			local Int is cy1: boxY + shape:h;
			if { prevHasClip } then {
				if { prevClipX > cx0 } then { cx0: prevClipX; }
				if { prevClipY > cy0 } then { cy0: prevClipY; }
				if { prevClipX + prevClipW < cx1 } then { cx1: prevClipX + prevClipW; }
				if { prevClipY + prevClipH < cy1 } then { cy1: prevClipY + prevClipH; }
			}
			if { cx1 <= cx0 || cy1 <= cy0 } then { return; }
			ctx:setClip(x: cx0, y: cy0, w: cx1 - cx0, h: cy1 - cy0);
		}
		local Int is curY: boxY;
		lines:each(action: local Function(String is lineStr){
			if { !clipBox || curY < boxY + shape:h } then {
				local Int is lw: TextLayoutUtil:measureWidth(ctx: ctx, hasCtx: true, s: shape, text: lineStr);
				local Int is lx: ox + TextLayoutUtil:alignedLineX(s: shape, lineW: lw);
				ctx:drawTextStyled(
					x: lx, y: curY, text: lineStr, color: shape:fillColor,
					pixelHeight: fs, bold: shape:textBold, italic: shape:textItalic, mono: shape:textMono,
					outlinePx: shape:strokeWidth, outlineColor: shape:strokeColor
				);
			}
			curY: curY + lh;
		});
		if { clipBox } then {
			if { prevHasClip } then {
				ctx:setClip(x: prevClipX, y: prevClipY, w: prevClipW, h: prevClipH);
			} else {
				ctx:clearClip();
			}
		}
	}
}
