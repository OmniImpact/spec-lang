#! Package specdraw:view
#! SpecDraw canvas view built on `base:wardrobe:canvas:CanvasView`.

## Interactive vector canvas binding [ICanvasCoordinator] onto [CanvasView].
Class of CanvasView is DrawCanvasScrap{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['base', 'suit', [KeyMod, Theme]],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasOverlayPrimitives, CanvasView,
			ICanvasLayer, ICanvasOverlay, OverlayHandleKind
		]],
		['specdraw', 'model', [DrawDoc, DrawShape, DrawTool, FillKind, NodeMode, ShapeKind, ShapeNode]],
		['specdraw', 'util', [CanvasLayerRenderer, SpecDrawConsts, TextLayoutUtil]],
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
				CanvasLayerRenderer:paintDocLayers(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc());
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
			onKeyInput: coord:onKeyInput,
			onTextInput: coord:onTextInput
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
			onFileDrop: coord:onFileDrop,
			onScroll: local Function of Boolean (Int is axis, Int is delta, Boolean is _precise){
				return coord:onScrollInput(axis: axis, delta: delta, mods: KeyMod:shared:currentMods);
			}
		);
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

	local Function is paintGridOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc, Float is zoom){
		if { !doc:gridEnabled || doc:gridSpacing < SpecDrawConsts:MIN_GRID_SPACING || zoom <= 0.0 } then { return; }
		local Int is sp: doc:gridSpacing;
		local Int is dw: doc:width;
		local Int is dh: doc:height;
		local Int is maxX: ox + (Math:round(value: (dw as Float) * zoom) as Int);
		local Int is maxY: oy + (Math:round(value: (dh as Float) * zoom) as Int);
		local Int is themeRgb: activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb() & 0x00FFFFFF;
		local Int is gridCol: (89 << 24) | themeRgb;
		local Int is gx: sp;
		while { gx < dw } {
			local Int is sx: ox + (Math:round(value: (gx as Float) * zoom) as Int);
			ctx:drawLine(x0: sx, y0: oy, x1: sx, y1: maxY, color: gridCol, thickness: 1.0);
			gx: gx + sp;
		}
		local Int is gy: sp;
		while { gy < dh } {
			local Int is sy: oy + (Math:round(value: (gy as Float) * zoom) as Int);
			ctx:drawLine(x0: ox, y0: sy, x1: maxX, y1: sy, color: gridCol, thickness: 1.0);
			gy: gy + sp;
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
					if { draft:kind == ShapeKind:RECTANGLE || draft:kind == ShapeKind:IMAGE || draft:kind == ShapeKind:TEXT_BOX } then {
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
		if { coord:isEditingText() && s:id == coord:editingTextShapeId() && s:isTextKind() } then {
			paintInlineTextCaretOverlay(ctx: ctx, ox: ox, oy: oy, shape: s, caretByte: coord:editingCaretPos(), zoom: zoom, theme: theme, scale: uiScale);
			return;
		}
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
			paintArmStopHandles(
				ctx: ctx, ox: ox, oy: oy, shape: shape,
				x0: x1, y0: y1, x1: x2, y1: y2,
				zoom: zoom, theme: theme, scale: scale
			);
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
		local Float is rad: shape:gradAngleDeg * pi() / 180.0;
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
			paintArmStopHandles(
				ctx: ctx, ox: ox, oy: oy, shape: shape,
				x0: cx, y0: cy, x1: hx, y1: hy,
				zoom: zoom, theme: theme, scale: scale
			);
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
		local Int is cStopCount: shape:gradStops:length();
		if { cStopCount > 2 } then {
			times cStopCount - 2 { (Int is offsetIdx)
				local Float is stAng: rad + shape:gradStops:get(index: offsetIdx + 1):offset * tau();
				local Int is csx: ((shape:x as Float) + (shape:gradCx + Math:cos(value: stAng) * armU) * fw + 0.5) as Int;
				local Int is csy: ((shape:y as Float) + (shape:gradCy + Math:sin(value: stAng) * armU) * fh + 0.5) as Int;
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: csx, y: csy, zoom: zoom,
					kind: OverlayHandleKind:SPIKE, theme: theme, scale: scale, radius: 4, accent: true
				);
			}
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

	local Function is paintArmStopHandles(
		DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape,
		Int is x0, Int is y0, Int is x1, Int is y1,
		Float is zoom, Theme is theme, Float is scale
	){
		local Int is stopCount: shape:gradStops:length();
		if { stopCount <= 2 } then { return; }
		times stopCount - 2 { (Int is offsetIdx)
			local Float is t: shape:gradStops:get(index: offsetIdx + 1):offset;
			local Int is sx: (x0 as Float + ((x1 - x0) as Float) * t + 0.5) as Int;
			local Int is sy: (y0 as Float + ((y1 - y0) as Float) * t + 0.5) as Int;
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: sx, y: sy, zoom: zoom,
				kind: OverlayHandleKind:SPIKE, theme: theme, scale: scale, radius: 4, accent: true
			);
		}
	}

	local Function is paintShapeNodesOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape, Float is zoom){
		local Theme is theme: activeTheme;
		local Float is uiScale: activeScale:factor * theme:sizes:uiScaleFactor;
		shape:nodes:each(action: local Function(ShapeNode is nd){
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
			local OverlayHandleKind is nodeKind: match nd:nodeMode() when [
				NodeMode:SHARP: { OverlayHandleKind:SPIKE },
				NodeMode:SMOOTH: { OverlayHandleKind:CIRCLE },
				else: { OverlayHandleKind:SQUARE }
			];
			CanvasOverlayPrimitives:paintHandle(
				ctx: ctx, hx: hx, hy: hy,
				kind: nodeKind,
				theme: theme,
				scale: uiScale,
				radius: SpecDrawConsts:HANDLE_RADIUS_PX
			);
		});
	}

	local Function is paintInlineTextCaretOverlay(
		DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape,
		Int is caretByte, Float is zoom, Theme is theme, Float is scale
	){
		CanvasOverlayPrimitives:paintBoundaryRect(
			ctx: ctx, ox: ox, oy: oy, x: shape:x, y: shape:y, w: shape:w, h: shape:h, zoom: zoom,
			theme: theme, scale: scale, fillColor: 0
		);
		local String is prefix: shape:textContent:substring(start: 0, end: caretByte);
		local Array of String is lines: prefix:split(delimiter: "\n");
		local Int is lineIdx: if({ lines:length() > 0 }, { lines:length() - 1 }, { 0 });
		local String is curLine: if({ lines:length() > 0 }, { lines:get(index: lineIdx) }, { '' });
		local Int is fs: if({ shape:fontSize > 4 }, { shape:fontSize }, { 4 });
		local Int is lh: TextLayoutUtil:lineHeightPx(s: shape);
		local Int is lineW: TextLayoutUtil:measureWidth(ctx: ctx, hasCtx: true, s: shape, text: curLine);
		local Int is fullLineW: lineW;
		local Array of String is allLines: TextLayoutUtil:layoutLines(ctx: ctx, hasCtx: true, s: shape);
		if { lineIdx < allLines:length() } then {
			fullLineW: TextLayoutUtil:measureWidth(ctx: ctx, hasCtx: true, s: shape, text: allLines:get(index: lineIdx));
		}
		local Int is docCaretX: TextLayoutUtil:alignedLineX(s: shape, lineW: fullLineW) + lineW;
		local Int is docCaretY: shape:y + lineIdx * lh;
		local Int is sx: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: docCaretX, zoom: zoom);
		local Int is sy0: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: docCaretY, zoom: zoom);
		local Int is sy1: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: docCaretY + fs, zoom: zoom);
		local Int is caretCol: theme:accent:resolvedBackground():fill:baseColorA():toArgb();
		ctx:drawLine(x0: sx, y0: sy0, x1: sx, y1: sy1, color: caretCol, thickness: 2.0);
	}
}
