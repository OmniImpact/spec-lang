#! Package specdraw:view
#! SpecDraw canvas view built on `base:wardrobe:canvas:CanvasView`.

## Interactive vector canvas binding [ICanvasCoordinator] onto [CanvasView].
Class of CanvasView is DrawCanvasScrap{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'math', as Math()],
		['base', 'sys', as Mem()],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Array],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [DrawContext, FillStyle, PixelCanvas, VectorPath]],
		['base', 'suit', [KeyCode, KeyMod, Theme]],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasOverlayPrimitives, CanvasView,
			ICanvasLayer, ICanvasOverlay, OverlayHandleKind
		]],
		['specdraw', 'model', [DrawDoc, DrawShape, DrawTool, FillKind, ShapeKind, ShapeNode]],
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
		local CanvasOverlay is gridOverlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is zoom){
				if { !coord:hasActiveDoc() } then { return; }
				paintGridOverlay(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc(), zoom: zoom);
			}
		);
		local CanvasOverlay is editOverlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is zoom){
				if { !coord:hasActiveDoc() } then { return; }
				paintEditOverlay(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc(), zoom: zoom);
			},
			onDown: local Function of Boolean (Int is docX, Int is docY){
				coord:onPointerDown(docX: docX, docY: docY, shift: KeyMod:hasShift(mods: KeyMod:shared:currentMods));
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
			onKeyInput: local Function of Boolean (Int is key, Boolean is pressed, Int is mods){
				if { !pressed } then { return false; }
				if { KeyMod:hasCtrl(mods: mods) && (key == 122 || key == 90 || key == 26) } then {
					if { KeyMod:hasShift(mods: mods) } then {
						coord:redo();
					} else {
						coord:undo();
					}
					return true;
				}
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
		overlayList:add(item: gridOverlay as ICanvasOverlay);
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
			onLockRenderState: coord:lockDoc,
			onUnlockRenderState: coord:unlockDoc,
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
		local Int is si: 0;
		while { si < visShapes:length() } {
			local DrawShape is s: visShapes:get(index: si);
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
			si: si + 1;
		}
		if { totalShapes == 0 } then { return; }

		DrawCanvasScrap:prepPolylineCache(staleShapes: staleShapes, tolDoc: tolDoc);

		local Int is stripCount: 1;
		if { totalShapes >= 8 && cH >= 64 } then {
			stripCount: if({ totalShapes >= 32 && cH >= 128 }, { 16 }, { 8 });
		}
		local Float is syScale: if({ ctx:hasVisual }, { ctx:visScaleY }, { 1.0 });
		local Float is syAnchor: if({ ctx:hasVisual }, { ctx:visAnchorY }, { 0.0 });
		local Float is sxAnchor: if({ ctx:hasVisual }, { ctx:visAnchorX }, { 0.0 });

		if { stripCount <= 1 } then {
			DrawCanvasScrap:paintStrip(
				ctx: ctx, ox: ox, oy: oy, doc: doc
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
								ctx: wCtx, ox: ox, oy: oy, doc: roDoc
							);
							wPx:pixelsPtr: 0;
						});
					}
					ti: ti + 1;
				}
			}
		);
	}

	local held Function is prepPolylineCache([DrawShape] is staleShapes, Float is tolDoc){
		if { staleShapes:length() < 8 } then {
			local Int is si: 0;
			while { si < staleShapes:length() } {
				staleShapes:get(index: si, default: DrawShape()):ensureVectorPath(tolDoc: tolDoc);
				si: si + 1;
			}
			return;
		}
		local Int is n: staleShapes:length();
		local Int is bufPtr: Mem:alloc(bytes: n * 8);
		local Int is bi: 0;
		while { bi < n } {
			Mem:storeI64(ptr: bufPtr, byteOffset: bi * 8, val: Mem:objToAddr(obj: staleShapes:get(index: bi, default: DrawShape())));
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
								sh:ensureVectorPath(tolDoc: tolDoc);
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

	local held Function is paintStrip(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc){
		local Array of DrawShape is visShapes: Array();
		doc:collectVisibleShapes(out: visShapes);
		local Int is si: 0;
		while { si < visShapes:length() } {
			local DrawShape is s: visShapes:get(index: si);
			local Int is pad: s:strokeWidth + 4;
			if { ctx:isVisibleRect(
				x: (ox + s:x - pad) as Float, y: (oy + s:y - pad) as Float,
				w: (s:w + pad * 2) as Float, h: (s:h + pad * 2) as Float
			) } then {
				DrawCanvasScrap:paintShape(ctx: ctx, ox: ox, oy: oy, shape: s);
			}
			si: si + 1;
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

	local Function is paintGridOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc, Float is zoom){
		if { !doc:gridEnabled || doc:gridSpacing < 4 || zoom <= 0.0 } then { return; }
		local Int is sp: doc:gridSpacing;
		local Int is dw: doc:width;
		local Int is dh: doc:height;
		local Int is maxX: ox + (Math:round(value: (dw as Float) * zoom) as Int);
		local Int is maxY: oy + (Math:round(value: (dh as Float) * zoom) as Int);
		local Int is minorCol: 0x26406090;
		local Int is majorCol: 0x48406090;
		local Int is gx: sp;
		local Int is stepIdx: 1;
		while { gx < dw } {
			local Int is sx: ox + (Math:round(value: (gx as Float) * zoom) as Int);
			local Int is col: if({ stepIdx % 5 == 0 }, { majorCol }, { minorCol });
			ctx:drawLine(x0: sx, y0: oy, x1: sx, y1: maxY, color: col, thickness: 1.0);
			gx: gx + sp;
			stepIdx: stepIdx + 1;
		}
		local Int is gy: sp;
		stepIdx: 1;
		while { gy < dh } {
			local Int is sy: oy + (Math:round(value: (gy as Float) * zoom) as Int);
			local Int is col: if({ stepIdx % 5 == 0 }, { majorCol }, { minorCol });
			ctx:drawLine(x0: ox, y0: sy, x1: maxX, y1: sy, color: col, thickness: 1.0);
			gy: gy + sp;
			stepIdx: stepIdx + 1;
		}
	}

	local Function is paintEditOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc, Float is zoom){
		local Theme is theme: activeTheme;
		local Float is uiScale: activeScale:factor * theme:sizes:uiScaleFactor;
		if { coord:hasDraftShape() } then {
			local DrawShape is draft: coord:draftShape();
			if { draft:kind == ShapeKind:POLYGON || draft:kind == ShapeKind:CURVE } then {
				local Array of Int is dxs: Array();
				local Array of Int is dys: Array();
				draft:samplePolyline(outXs: dxs, outYs: dys, segsPerSpan: 12);
				CanvasOverlayPrimitives:paintPolyline(
					ctx: ctx, ox: ox, oy: oy, xs: dxs, ys: dys, zoom: zoom,
					theme: theme, scale: uiScale, closed: false
				);
				paintShapeNodesOverlay(ctx: ctx, ox: ox, oy: oy, shape: draft, zoom: zoom);
			} else {
				if { draft:w > 0 && draft:h > 0 } then {
					if { draft:kind == ShapeKind:RECTANGLE } then {
						CanvasOverlayPrimitives:paintBoundaryRect(
							ctx: ctx, ox: ox, oy: oy, x: draft:x, y: draft:y, w: draft:w, h: draft:h, zoom: zoom,
							theme: theme, scale: uiScale, fillColor: SpecDrawConsts:COLOR_DRAFT_FILL
						);
					} else {
						CanvasOverlayPrimitives:paintBoundaryEllipse(
							ctx: ctx, ox: ox, oy: oy, x: draft:x, y: draft:y, w: draft:w, h: draft:h, zoom: zoom,
							theme: theme, scale: uiScale, fillColor: SpecDrawConsts:COLOR_DRAFT_FILL
						);
					}
				}
			}
		}

		local Array of Int is sb: coord:selectedBounds();
		if { sb:length() < 4 } then { return; }
		local Int is bx: sb:get(index: 0);
		local Int is by: sb:get(index: 1);
		local Int is bw: sb:get(index: 2);
		local Int is bh: sb:get(index: 3);
		local DrawShape is s: doc:findShapeById(shapeId: coord:selectedShapeId());
		if { coord:activeTool() == DrawTool:MANIPULATE && s:id > 0 } then {
			if { s:kind == ShapeKind:POLYGON || s:kind == ShapeKind:CURVE } then {
				CanvasOverlayPrimitives:paintBoundaryRect(
					ctx: ctx, ox: ox, oy: oy, x: s:x, y: s:y, w: s:w, h: s:h, zoom: zoom,
					theme: theme, scale: uiScale, fillColor: 0
				);
				paintShapeNodesOverlay(ctx: ctx, ox: ox, oy: oy, shape: s, zoom: zoom);
				if { s:fillKind != FillKind:SOLID } then {
					paintGradientOverlay(ctx: ctx, ox: ox, oy: oy, shape: s, zoom: zoom, theme: theme, scale: uiScale);
				}
				return;
			}
			if { s:kind == ShapeKind:RECTANGLE } then {
				CanvasOverlayPrimitives:paintSelectionBox(
					ctx: ctx, ox: ox, oy: oy, x: s:x, y: s:y, w: s:w, h: s:h, zoom: zoom,
					theme: theme, scale: uiScale, handleRadius: SpecDrawConsts:HANDLE_RADIUS_PX
				);
				local Int is rxPt: s:x + s:cornerRadius;
				local Int is ryPt: s:y + s:cornerRadius;
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: rxPt, y: ryPt, zoom: zoom,
					kind: OverlayHandleKind:CURVE_TL, theme: theme, scale: uiScale, radius: 4, accent: true
				);
				if { s:fillKind != FillKind:SOLID } then {
					paintGradientOverlay(ctx: ctx, ox: ox, oy: oy, shape: s, zoom: zoom, theme: theme, scale: uiScale);
				}
				return;
			}
		}
		if { coord:isRotateMode() } then {
			CanvasOverlayPrimitives:paintBoundaryRect(
				ctx: ctx, ox: ox, oy: oy, x: bx, y: by, w: bw, h: bh, zoom: zoom,
				theme: theme, scale: uiScale, fillColor: 0
			);
			local Int is x0: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: bx, zoom: zoom);
			local Int is y0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: by, zoom: zoom);
			local Int is x2: x0 + CanvasOverlayPrimitives:docToScreenDim(d: bw, zoom: zoom);
			local Int is y2: y0 + CanvasOverlayPrimitives:docToScreenDim(d: bh, zoom: zoom);
			local Int is xm: x0 + (x2 - x0) / 2;
			local Int is ym: y0 + (y2 - y0) / 2;
			local Int is hr: SpecDrawConsts:HANDLE_RADIUS_PX;
			CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: y0, kind: OverlayHandleKind:CURVE_TL, theme: theme, scale: uiScale, radius: hr, accent: true);
			CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: y0, kind: OverlayHandleKind:CURVE_TR, theme: theme, scale: uiScale, radius: hr, accent: true);
			CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x2, hy: y2, kind: OverlayHandleKind:CURVE_BR, theme: theme, scale: uiScale, radius: hr, accent: true);
			CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: x0, hy: y2, kind: OverlayHandleKind:CURVE_BL, theme: theme, scale: uiScale, radius: hr, accent: true);
			CanvasOverlayPrimitives:paintHandle(ctx: ctx, hx: xm, hy: ym, kind: OverlayHandleKind:CIRCLE, theme: theme, scale: uiScale, radius: 3);
			return;
		}
		CanvasOverlayPrimitives:paintSelectionBox(
			ctx: ctx, ox: ox, oy: oy, x: bx, y: by, w: bw, h: bh, zoom: zoom,
			theme: theme, scale: uiScale, handleRadius: SpecDrawConsts:HANDLE_RADIUS_PX
		);
		if { s:id > 0 && s:fillKind != FillKind:SOLID } then {
			paintGradientOverlay(ctx: ctx, ox: ox, oy: oy, shape: s, zoom: zoom, theme: theme, scale: uiScale);
		}
	}

	local Function is paintGradientOverlay(
		DrawContext is ctx,
		Int is ox, Int is oy,
		DrawShape is shape,
		Float is zoom,
		Theme is theme,
		Float is scale
	){
		if { shape:w <= 0 || shape:h <= 0 } then { return; }
		local Float is fw: shape:w as Float;
		local Float is fh: shape:h as Float;
		shape:ensureGradStops();
		local Int is hr: SpecDrawConsts:HANDLE_RADIUS_PX;
		if { shape:fillKind == FillKind:LINEAR_GRADIENT } then {
			local Int is x1: ((shape:x as Float) + shape:effectiveGradX1() * fw + 0.5) as Int;
			local Int is y1: ((shape:y as Float) + shape:effectiveGradY1() * fh + 0.5) as Int;
			local Int is x2: ((shape:x as Float) + shape:effectiveGradX2() * fw + 0.5) as Int;
			local Int is y2: ((shape:y as Float) + shape:effectiveGradY2() * fh + 0.5) as Int;
			CanvasOverlayPrimitives:paintControlArm(
				ctx: ctx, ox: ox, oy: oy, x0: x1, y0: y1, x1: x2, y1: y2,
				zoom: zoom, theme: theme, scale: scale
			);
			local Int is si: 1;
			while { si + 1 < shape:gradStops:length() } {
				local Float is t: shape:gradStops:get(index: si):offset;
				local Int is sx: (x1 as Float + ((x2 - x1) as Float) * t + 0.5) as Int;
				local Int is sy: (y1 as Float + ((y2 - y1) as Float) * t + 0.5) as Int;
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: sx, y: sy, zoom: zoom,
					kind: OverlayHandleKind:SPIKE, theme: theme, scale: scale, radius: 4, accent: true
				);
				si: si + 1;
			}
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: x1, y: y1, zoom: zoom,
				kind: OverlayHandleKind:SQUARE, theme: theme, scale: scale, radius: hr, accent: true
			);
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: x2, y: y2, zoom: zoom,
				kind: OverlayHandleKind:CIRCLE, theme: theme, scale: scale, radius: hr, accent: true
			);
			return;
		}
		local Int is cx: ((shape:x as Float) + shape:gradCx * fw + 0.5) as Int;
		local Int is cy: ((shape:y as Float) + shape:gradCy * fh + 0.5) as Int;
		local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
		local Float is cosA: Math:cos(value: rad);
		local Float is sinA: Math:sin(value: rad);
		if { shape:fillKind == FillKind:RADIAL_GRADIENT } then {
			local Float is rxN: shape:effectiveGradRx();
			local Float is ryN: shape:effectiveGradRy();
			local Int is hx: ((shape:x as Float) + (shape:gradCx + cosA * rxN) * fw + 0.5) as Int;
			local Int is hy: ((shape:y as Float) + (shape:gradCy + sinA * rxN) * fh + 0.5) as Int;
			local Int is vx: ((shape:x as Float) + (shape:gradCx - sinA * ryN) * fw + 0.5) as Int;
			local Int is vy: ((shape:y as Float) + (shape:gradCy + cosA * ryN) * fh + 0.5) as Int;
			CanvasOverlayPrimitives:paintControlArm(
				ctx: ctx, ox: ox, oy: oy, x0: cx, y0: cy, x1: hx, y1: hy,
				zoom: zoom, theme: theme, scale: scale
			);
			CanvasOverlayPrimitives:paintControlArm(
				ctx: ctx, ox: ox, oy: oy, x0: cx, y0: cy, x1: vx, y1: vy,
				zoom: zoom, theme: theme, scale: scale
			);
			local Int is si: 1;
			while { si + 1 < shape:gradStops:length() } {
				local Float is t: shape:gradStops:get(index: si):offset;
				local Int is sx: (cx as Float + ((hx - cx) as Float) * t + 0.5) as Int;
				local Int is sy: (cy as Float + ((hy - cy) as Float) * t + 0.5) as Int;
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: sx, y: sy, zoom: zoom,
					kind: OverlayHandleKind:SPIKE, theme: theme, scale: scale, radius: 4, accent: true
				);
				si: si + 1;
			}
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: cx, y: cy, zoom: zoom,
				kind: OverlayHandleKind:SQUARE, theme: theme, scale: scale, radius: hr, accent: true
			);
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: hx, y: hy, zoom: zoom,
				kind: OverlayHandleKind:CIRCLE, theme: theme, scale: scale, radius: hr, accent: true
			);
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: vx, y: vy, zoom: zoom,
				kind: OverlayHandleKind:CIRCLE, theme: theme, scale: scale, radius: hr, accent: true
			);
			return;
		}
		# CONICAL_GRADIENT (normalized u,v space aligns arm with GradientFill:evalT angle seam)
		local Float is armU: 0.35;
		local Int is ax: ((shape:x as Float) + (shape:gradCx + cosA * armU) * fw + 0.5) as Int;
		local Int is ay: ((shape:y as Float) + (shape:gradCy + sinA * armU) * fh + 0.5) as Int;
		CanvasOverlayPrimitives:paintControlArm(
			ctx: ctx, ox: ox, oy: oy, x0: cx, y0: cy, x1: ax, y1: ay,
			zoom: zoom, theme: theme, scale: scale
		);
		local Int is csi: 1;
		while { csi + 1 < shape:gradStops:length() } {
			local Float is stAng: rad + shape:gradStops:get(index: csi):offset * 6.283185307179586;
			local Int is csx: ((shape:x as Float) + (shape:gradCx + Math:cos(value: stAng) * armU) * fw + 0.5) as Int;
			local Int is csy: ((shape:y as Float) + (shape:gradCy + Math:sin(value: stAng) * armU) * fh + 0.5) as Int;
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: csx, y: csy, zoom: zoom,
				kind: OverlayHandleKind:SPIKE, theme: theme, scale: scale, radius: 4, accent: true
			);
			csi: csi + 1;
		}
		CanvasOverlayPrimitives:paintControlHandle(
			ctx: ctx, ox: ox, oy: oy, x: cx, y: cy, zoom: zoom,
			kind: OverlayHandleKind:SQUARE, theme: theme, scale: scale, radius: hr, accent: true
		);
		CanvasOverlayPrimitives:paintControlHandle(
			ctx: ctx, ox: ox, oy: oy, x: ax, y: ay, zoom: zoom,
			kind: OverlayHandleKind:CIRCLE, theme: theme, scale: scale, radius: hr, accent: true
		);
	}

	local Function is paintShapeNodesOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape, Float is zoom){
		local Theme is theme: activeTheme;
		local Float is uiScale: activeScale:factor * theme:sizes:uiScaleFactor;
		local Int is i: 0;
		while { i < shape:nodes:length() } {
			local ShapeNode is nd: shape:nodes:get(index: i);
			local Int is nx: (nd:x + 0.5) as Int;
			local Int is ny: (nd:y + 0.5) as Int;
			if { shape:kind == ShapeKind:CURVE && nd:hasHandles() } then {
				local Int is ncx1: (nd:cx1 + 0.5) as Int;
				local Int is ncy1: (nd:cy1 + 0.5) as Int;
				local Int is ncx2: (nd:cx2 + 0.5) as Int;
				local Int is ncy2: (nd:cy2 + 0.5) as Int;
				CanvasOverlayPrimitives:paintControlArm(ctx: ctx, ox: ox, oy: oy, x0: nx, y0: ny, x1: ncx1, y1: ncy1, zoom: zoom, theme: theme, scale: uiScale);
				CanvasOverlayPrimitives:paintControlArm(ctx: ctx, ox: ox, oy: oy, x0: nx, y0: ny, x1: ncx2, y1: ncy2, zoom: zoom, theme: theme, scale: uiScale);
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: ncx1, y: ncy1, zoom: zoom,
					kind: OverlayHandleKind:CIRCLE, theme: theme, scale: uiScale, radius: 3, accent: true
				);
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: ncx2, y: ncy2, zoom: zoom,
					kind: OverlayHandleKind:CIRCLE, theme: theme, scale: uiScale, radius: 3, accent: true
				);
			}
			local Int is hx: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: nx, zoom: zoom);
			local Int is hy: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: ny, zoom: zoom);
			local OverlayHandleKind is nodeKind: OverlayHandleKind:SQUARE;
			if { nd:mode == 1 } then { nodeKind: OverlayHandleKind:SPIKE; }
			if { nd:mode == 2 } then { nodeKind: OverlayHandleKind:CIRCLE; }
			CanvasOverlayPrimitives:paintHandle(
				ctx: ctx, hx: hx, hy: hy,
				kind: nodeKind,
				theme: theme,
				scale: uiScale,
				radius: SpecDrawConsts:HANDLE_RADIUS_PX
			);
			i: i + 1;
		}
	}
}
