#! Package specdraw:view
#! SpecDraw canvas view built on `base:wardrobe:canvas:CanvasView`.

## Interactive vector canvas binding [ICanvasCoordinator] onto [CanvasView].
Class of CanvasView is DrawCanvasScrap{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sys', as Mem()],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [DrawContext, FillStyle, PixelCanvas]],
		['base', 'suit', [KeyCode, KeyMod]],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasOverlayPrimitives, CanvasView, ICanvasLayer, ICanvasOverlay
		]],
		['specdraw', 'model', [DrawDoc, DrawLayer, DrawShape, DrawTool, FillKind, ShapeKind, ShapeNode]],
		['specdraw', 'util', SpecDrawConsts],
		['specdraw', 'coordinator', 'interfaces', ICanvasCoordinator]
	];

	ICanvasCoordinator is coord;
	local CanvasBackground is docBg: (
		fillColor: SpecDrawConsts:COLOR_CANVAS_BG,
		borderColor: SpecDrawConsts:COLOR_CANVAS_BORDER,
		borderThickness: 1
	);

	merge Function is init(ICanvasCoordinator is coord){
		:coord: coord;
		local CanvasLayer is docLayer: (
			name: 'Document Layers',
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h){
				if { !coord:hasActiveDoc() } then { return; }
				paintDocLayers(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc());
			}
		);
		local CanvasOverlay is editOverlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is zoom){
				if { !coord:hasActiveDoc() } then { return; }
				paintEditOverlay(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc(), zoom: zoom);
			},
			onDown: local Function of Boolean (Int is docX, Int is docY){
				coord:onPointerDown(docX: docX, docY: docY);
				return true;
			},
			onMove: local Function of Boolean (Int is docX, Int is docY){
				coord:onPointerMove(docX: docX, docY: docY);
				return true;
			},
			onUp: local Function of Boolean (Int is docX, Int is docY){
				coord:onPointerUp(docX: docX, docY: docY);
				return true;
			},
			onKeyInput: local Function of Boolean (Int is key, Boolean is pressed, Int is _mods){
				if { !pressed } then { return false; }
				if { key == KeyCode:ENTER } then {
					coord:finishNodeDraft();
					return true;
				}
				if { key == KeyCode:ESC } then {
					coord:cancelNodeDraft();
					return true;
				}
				if { key == KeyCode:DELETE || key == KeyCode:BACKSPACE } then {
					coord:deleteSelected();
					return true;
				}
				return false;
			}
		);
		local Array of ICanvasLayer is layerList: Array();
		layerList:add(item: docLayer as ICanvasLayer);
		local Array of ICanvasOverlay is overlayList: Array();
		overlayList:add(item: editOverlay as ICanvasOverlay);
		(
			docWidth: SpecDrawConsts:DEFAULT_DOC_WIDTH,
			docHeight: SpecDrawConsts:DEFAULT_DOC_HEIGHT,
			zoom: coord:zoomFactor(),
			panX: coord:panX(),
			panY: coord:panY(),
			quality: coord:renderQuality(),
			active: coord:hasActiveDoc(),
			padPx: SpecDrawConsts:CANVAS_PAD_PX,
			background: docBg,
			layers: layerList,
			overlays: overlayList,
			revision: coord:canvasRevision(),
			onBeforePaint: syncCanvasState,
			onViewportResize: coord:setViewportSize,
			onPanDelta: coord:onPanDelta,
			onPinch: coord:onPinch,
			onScroll: local Function of Boolean (Int is axis, Int is delta, Boolean is _precise){
				if { axis == 0 && isCtrlHeld() } then {
					coord:onCtrlScroll(delta: delta);
					return true;
				}
				return false;
			}
		);
	}

	local Function of Boolean is isCtrlHeld(){
		return KeyMod:hasCtrl(mods: KeyMod:shared:currentMods);
	}

	local Function is syncCanvasState(){
		local Boolean is hasDoc: coord:hasActiveDoc();
		active: hasDoc;
		zoom: coord:zoomFactor();
		panX: coord:panX();
		panY: coord:panY();
		quality: coord:renderQuality();
		docRev: coord:docRevision();
		if { hasDoc } then {
			local DrawDoc is doc: coord:currentDoc();
			docWidth: doc:width;
			docHeight: doc:height;
			docBg:fillColor: doc:backgroundColor;
		}
	}

	local held Function of Int is resolveCurveSegs(RenderQuality is q, Float is scale){
		local Float is s: if({ scale > 1.0 }, { scale }, { 1.0 });
		if { q == RenderQuality:LOW } then {
			local Int is segs: (4.0 * s + 0.5) as Int;
			return if({ segs > 16 }, { 16 }, { if({ segs < 4 }, { 4 }, { segs }) });
		}
		if { q == RenderQuality:MEDIUM } then {
			local Int is segs: (8.0 * s + 0.5) as Int;
			return if({ segs > 32 }, { 32 }, { if({ segs < 8 }, { 8 }, { segs }) });
		}
		local Int is segs: (14.0 * s + 0.5) as Int;
		return if({ segs > 48 }, { 48 }, { if({ segs < 14 }, { 14 }, { segs }) });
	}

	local Function is paintDocLayers(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc){
		local Float is sxScale: if({ ctx:hasVisual }, { ctx:visScaleX }, { 1.0 });
		local Int is segs: DrawCanvasScrap:resolveCurveSegs(q: ctx:quality, scale: sxScale);
		local Int is totalShapes: 0;
		local Array of DrawShape is staleShapes: Array();
		local Int is li: 0;
		while { li < doc:layers:length() } {
			local DrawLayer is layer: doc:layers:get(index: li);
			if { layer:visible } then {
				local Int is si: 0;
				while { si < layer:shapes:length() } {
					local DrawShape is s: layer:shapes:get(index: si);
					if { (s:kind == ShapeKind:POLYGON || s:kind == ShapeKind:CURVE) && s:needsPolylineCache(segsPerSpan: segs) } then {
						staleShapes:add(item: s);
					}
					totalShapes: totalShapes + 1;
					si: si + 1;
				}
			}
			li: li + 1;
		}
		if { totalShapes == 0 } then { return; }

		DrawCanvasScrap:prepPolylineCache(staleShapes: staleShapes, segs: segs);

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

		local Int is stripCount: 1;
		if { totalShapes >= 8 && cH >= 64 } then {
			stripCount: if({ totalShapes >= 32 && cH >= 128 }, { 16 }, { 8 });
		}
		local Float is syScale: if({ ctx:hasVisual }, { ctx:visScaleY }, { 1.0 });
		local Float is syAnchor: if({ ctx:hasVisual }, { ctx:visAnchorY }, { 0.0 });
		local Float is sxScale: if({ ctx:hasVisual }, { ctx:visScaleX }, { 1.0 });
		local Float is sxAnchor: if({ ctx:hasVisual }, { ctx:visAnchorX }, { 0.0 });

		if { stripCount <= 1 } then {
			DrawCanvasScrap:paintStrip(
				ctx: ctx, ox: ox, oy: oy, doc: doc,
				sy0: cY0, sy1: cY0 + cH,
				scaleY: syScale, anchorY: syAnchor
			);
			return;
		}

		local Int is pxPtr: targetPx:pixelsAddr();
		local Int is pxW: targetPx:width;
		local Int is pxH: targetPx:height;
		local <<DrawDoc>> is roDoc: doc;
		local RenderQuality is qVal: ctx:quality;
		local Boolean is hasVis: ctx:hasVisual;
		local Int is stepH: (cH + stripCount - 1) / stripCount;
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _err){ return false; },
			body: local Function(ThreadScope is scope){
				local Int is ti: 0;
				while { ti < stripCount } {
					local Int is y0: cY0 + ti * stepH;
					local Int is y1: y0 + stepH;
					if { y1 > cY0 + cH } then { y1: cY0 + cH; }
					if { y1 > y0 } then {
						scope:spawn(task: local Function(){
							local PixelCanvas is wPx: (width: 0, height: 0);
							wPx:width: pxW;
							wPx:height: pxH;
							wPx:pixelsPtr: pxPtr;
							local DrawContext is wCtx: (canvas: wPx);
							wCtx:quality: qVal;
							wCtx:setClip(x: cX0, y: y0, w: cW, h: y1 - y0);
							if { hasVis } then {
								wCtx:pushVisual(scaleX: sxScale, scaleY: syScale, anchorX: sxAnchor, anchorY: syAnchor);
							}
							DrawCanvasScrap:paintStrip(
								ctx: wCtx, ox: ox, oy: oy, doc: roDoc,
								sy0: y0, sy1: y1,
								scaleY: syScale, anchorY: syAnchor
							);
							wPx:pixelsPtr: 0;
						});
					}
					ti: ti + 1;
				}
			}
		);
	}

	local held Function is prepPolylineCache(Array of DrawShape is staleShapes, Int is segs){
		if { staleShapes:length() < 8 } then {
			local Int is si: 0;
			while { si < staleShapes:length() } {
				staleShapes:get(index: si):ensurePolylineCache(segsPerSpan: segs);
				si: si + 1;
			}
			return;
		}
		local Int is n: staleShapes:length();
		local Int is bufPtr: Mem:alloc(bytes: n * 8);
		local Int is bi: 0;
		while { bi < n } {
			Mem:storeI64(ptr: bufPtr, byteOffset: bi * 8, val: Mem:objToAddr(obj: staleShapes:get(index: bi)));
			bi: bi + 1;
		}
		local Int is prepWorkers: if({ n >= 64 }, { 8 }, { 4 });
		local Int is chunkSz: (n + prepWorkers - 1) / prepWorkers;
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _err){ return false; },
			body: local Function(ThreadScope is scope){
				local Int is wi: 0;
				while { wi < prepWorkers } {
					local Int is cStart: wi * chunkSz;
					local Int is cEnd: cStart + chunkSz;
					if { cEnd > n } then { cEnd: n; }
					if { cEnd > cStart } then {
						scope:spawn(task: local Function(){
							local Int is k: cStart;
							while { k < cEnd } {
								local Int is addr: Mem:loadI64(ptr: bufPtr, byteOffset: k * 8);
								local DrawShape is sh: Mem:addrToObj(addr: addr, default: DrawShape()) as DrawShape;
								sh:ensurePolylineCache(segsPerSpan: segs);
								k: k + 1;
							}
						});
					}
					wi: wi + 1;
				}
			}
		);
		Mem:free(ptr: bufPtr);
	}

	local held Function is paintStrip(
		DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc,
		Int is sy0, Int is sy1, Float is scaleY, Float is anchorY
	){
		local Int is li: 0;
		while { li < doc:layers:length() } {
			local DrawLayer is layer: doc:layers:get(index: li);
			if { layer:visible } then {
				local Int is si: 0;
				while { si < layer:shapes:length() } {
					local DrawShape is s: layer:shapes:get(index: si);
					if { DrawCanvasScrap:shapeIntersectsStrip(shape: s, oy: oy, sy0: sy0, sy1: sy1, scaleY: scaleY, anchorY: anchorY) } then {
						DrawCanvasScrap:paintShape(ctx: ctx, ox: ox, oy: oy, shape: s);
					}
					si: si + 1;
				}
			}
			li: li + 1;
		}
	}

	local held Function of Boolean is shapeIntersectsStrip(
		DrawShape is shape, Int is oy, Int is sy0, Int is sy1, Float is scaleY, Float is anchorY
	){
		local Int is pad: shape:strokeWidth + 4;
		local Float is docY0: ((oy + shape:y - pad) as Float);
		local Float is docY1: ((oy + shape:y + shape:h + pad) as Float);
		local Int is scrY0: (((docY0 - anchorY) * scaleY) + anchorY) as Int;
		local Int is scrY1: (((docY1 - anchorY) * scaleY) + anchorY + 1.0) as Int;
		return scrY1 >= sy0 && scrY0 < sy1;
	}

	local held Function is paintShape(DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape){
		local FillStyle is fillStyle: shape:buildFillStyle();
		if { shape:kind == ShapeKind:POLYGON || shape:kind == ShapeKind:CURVE } then {
			local Float is zScale: if({ ctx:hasVisual }, { ctx:visScaleX }, { 1.0 });
			local Int is segs: DrawCanvasScrap:resolveCurveSegs(q: ctx:quality, scale: zScale);
			shape:ensurePolylineCache(segsPerSpan: segs);
			local Array of Float is cxs: shape:cachedXsF();
			local Array of Float is cys: shape:cachedYsF();
			local Int is n: cxs:length();
			if { n < 2 } then { return; }
			local Array of Float is xs: cxs;
			local Array of Float is ys: cys;
			if { ox != 0 || oy != 0 } then {
				local Float is fox: ox as Float;
				local Float is foy: oy as Float;
				xs: Array();
				ys: Array();
				local Int is oi: 0;
				while { oi < n } {
					xs:add(item: fox + cxs:get(index: oi));
					ys:add(item: foy + cys:get(index: oi));
					oi: oi + 1;
				}
			}
			if { shape:closed && xs:length() >= 3 } then {
				ctx:fillPolygonStyledF(xs: xs, ys: ys, fill: fillStyle);
			}
			if { shape:strokeWidth > 0 } then {
				local Float is sw: (shape:strokeWidth as Float) * zScale;
				if { sw < 0.75 } then { sw: 0.75; }
				if { shape:closed && xs:length() >= 3 } then {
					ctx:strokePolygonF(xs: xs, ys: ys, color: shape:strokeColor, thickness: sw);
				} else {
					local Int is pi: 0;
					while { pi + 1 < xs:length() } {
						ctx:drawLineF(
							x0: xs:get(index: pi), y0: ys:get(index: pi),
							x1: xs:get(index: pi + 1), y1: ys:get(index: pi + 1),
							color: shape:strokeColor, thickness: sw
						);
						pi: pi + 1;
					}
				}
			}
			return;
		}
		if { shape:w <= 0 || shape:h <= 0 } then { return; }
		local Int is sx: ox + shape:x;
		local Int is sy: oy + shape:y;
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

	local Function is paintEditOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc, Float is zoom){
		if { coord:hasDraftShape() } then {
			local DrawShape is draft: coord:draftShape();
			if { draft:kind == ShapeKind:POLYGON || draft:kind == ShapeKind:CURVE } then {
				local Array of Int is dxs: Array();
				local Array of Int is dys: Array();
				draft:samplePolyline(outXs: dxs, outYs: dys, segsPerSpan: 12);
				CanvasOverlayPrimitives:paintPolyline(
					ctx: ctx, ox: ox, oy: oy, xs: dxs, ys: dys, zoom: zoom,
					color: SpecDrawConsts:COLOR_DRAFT_STROKE, thickness: 1.5, closed: false
				);
				paintShapeNodesOverlay(ctx: ctx, ox: ox, oy: oy, shape: draft, zoom: zoom);
			} else {
				if { draft:w > 0 && draft:h > 0 } then {
					if { draft:kind == ShapeKind:RECTANGLE } then {
						CanvasOverlayPrimitives:paintBoundaryRect(
							ctx: ctx, ox: ox, oy: oy, x: draft:x, y: draft:y, w: draft:w, h: draft:h, zoom: zoom,
							color: SpecDrawConsts:COLOR_DRAFT_STROKE, thickness: 1, fillColor: SpecDrawConsts:COLOR_DRAFT_FILL
						);
					} else {
						CanvasOverlayPrimitives:paintBoundaryEllipse(
							ctx: ctx, ox: ox, oy: oy, x: draft:x, y: draft:y, w: draft:w, h: draft:h, zoom: zoom,
							color: SpecDrawConsts:COLOR_DRAFT_STROKE, thickness: 1.0, fillColor: SpecDrawConsts:COLOR_DRAFT_FILL
						);
					}
				}
			}
		}

		local DrawShape is s: doc:findShapeById(shapeId: coord:selectedShapeId());
		if { s:id <= 0 } then { return; }
		if { coord:activeTool() == DrawTool:MANIPULATE } then {
			if { s:kind == ShapeKind:POLYGON || s:kind == ShapeKind:CURVE } then {
				CanvasOverlayPrimitives:paintBoundaryRect(
					ctx: ctx, ox: ox, oy: oy, x: s:x, y: s:y, w: s:w, h: s:h, zoom: zoom,
					color: 0x663898FF, thickness: 1, fillColor: 0
				);
				paintShapeNodesOverlay(ctx: ctx, ox: ox, oy: oy, shape: s, zoom: zoom);
				return;
			}
			if { s:kind == ShapeKind:RECTANGLE } then {
				CanvasOverlayPrimitives:paintSelectionBox(
					ctx: ctx, ox: ox, oy: oy, x: s:x, y: s:y, w: s:w, h: s:h, zoom: zoom,
					accentColor: SpecDrawConsts:COLOR_OVERLAY_ACCENT,
					handleFillColor: SpecDrawConsts:COLOR_HANDLE_FILL,
					handleRadius: SpecDrawConsts:HANDLE_RADIUS_PX
				);
				local Int is rxPt: s:x + s:cornerRadius;
				local Int is ryPt: s:y + s:cornerRadius;
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: rxPt, y: ryPt, zoom: zoom,
					accentColor: 0xFFF59E0B, fillColor: SpecDrawConsts:COLOR_HANDLE_FILL, radius: 4
				);
				return;
			}
		}
		CanvasOverlayPrimitives:paintSelectionBox(
			ctx: ctx, ox: ox, oy: oy, x: s:x, y: s:y, w: s:w, h: s:h, zoom: zoom,
			accentColor: SpecDrawConsts:COLOR_OVERLAY_ACCENT,
			handleFillColor: SpecDrawConsts:COLOR_HANDLE_FILL,
			handleRadius: SpecDrawConsts:HANDLE_RADIUS_PX
		);
	}

	local Function is paintShapeNodesOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape, Float is zoom){
		local Int is i: 0;
		while { i < shape:nodes:length() } {
			local ShapeNode is nd: shape:nodes:get(index: i);
			local Int is nx: (nd:x + 0.5) as Int;
			local Int is ny: (nd:y + 0.5) as Int;
			if { shape:kind == ShapeKind:CURVE && nd:smooth } then {
				local Int is ncx1: (nd:cx1 + 0.5) as Int;
				local Int is ncy1: (nd:cy1 + 0.5) as Int;
				local Int is ncx2: (nd:cx2 + 0.5) as Int;
				local Int is ncy2: (nd:cy2 + 0.5) as Int;
				CanvasOverlayPrimitives:paintControlArm(ctx: ctx, ox: ox, oy: oy, x0: nx, y0: ny, x1: ncx1, y1: ncy1, zoom: zoom);
				CanvasOverlayPrimitives:paintControlArm(ctx: ctx, ox: ox, oy: oy, x0: nx, y0: ny, x1: ncx2, y1: ncy2, zoom: zoom);
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: ncx1, y: ncy1, zoom: zoom,
					accentColor: 0xFF818CF8, fillColor: SpecDrawConsts:COLOR_HANDLE_FILL, radius: 3
				);
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: ncx2, y: ncy2, zoom: zoom,
					accentColor: 0xFF818CF8, fillColor: SpecDrawConsts:COLOR_HANDLE_FILL, radius: 3
				);
			}
			local Int is hx: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: nx, zoom: zoom);
			local Int is hy: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ny, zoom: zoom);
			CanvasOverlayPrimitives:paintHandle(
				ctx: ctx, hx: hx, hy: hy,
				accentColor: SpecDrawConsts:COLOR_OVERLAY_ACCENT,
				fillColor: SpecDrawConsts:COLOR_HANDLE_FILL,
				radius: SpecDrawConsts:HANDLE_RADIUS_PX
			);
			i: i + 1;
		}
	}
}
