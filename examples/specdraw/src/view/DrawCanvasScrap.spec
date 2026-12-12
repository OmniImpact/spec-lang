#! Package specdraw:view
#! SpecDraw canvas view built on `base:wardrobe:canvas:CanvasView`.

## Interactive vector canvas binding [ICanvasCoordinator] onto [CanvasView].
Class of CanvasView is DrawCanvasScrap{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, FillStyle]],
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
		if { hasDoc } then {
			local DrawDoc is doc: coord:currentDoc();
			docWidth: doc:width;
			docHeight: doc:height;
			docBg:fillColor: doc:backgroundColor;
		}
	}

	local Function is paintDocLayers(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc){
		local Int is li: 0;
		while { li < doc:layers:length() } {
			local DrawLayer is layer: doc:layers:get(index: li);
			if { layer:visible } then {
				local Int is si: 0;
				while { si < layer:shapes:length() } {
					paintShape(ctx: ctx, ox: ox, oy: oy, shape: layer:shapes:get(index: si));
					si: si + 1;
				}
			}
			li: li + 1;
		}
	}

	local Function is paintShape(DrawContext is ctx, Int is ox, Int is oy, DrawShape is shape){
		local FillStyle is fillStyle: shape:buildFillStyle();
		if { shape:kind == ShapeKind:POLYGON || shape:kind == ShapeKind:CURVE } then {
			local Array of Int is xs: Array();
			local Array of Int is ys: Array();
			shape:samplePolyline(outXs: xs, outYs: ys, segsPerSpan: 14);
			if { xs:length() < 2 } then { return; }
			if { shape:closed && xs:length() >= 3 } then {
				ctx:fillPolygonStyled(xs: xs, ys: ys, fill: fillStyle);
			}
			if { shape:strokeWidth > 0 } then {
				if { shape:closed && xs:length() >= 3 } then {
					ctx:strokePolygon(xs: xs, ys: ys, color: shape:strokeColor, thickness: shape:strokeWidth as Float);
				} else {
					local Int is pi: 0;
					while { pi + 1 < xs:length() } {
						ctx:drawLine(
							x0: ox + xs:get(index: pi), y0: oy + ys:get(index: pi),
							x1: ox + xs:get(index: pi + 1), y1: oy + ys:get(index: pi + 1),
							color: shape:strokeColor, thickness: shape:strokeWidth as Float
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
			if { shape:kind == ShapeKind:CURVE && nd:smooth } then {
				CanvasOverlayPrimitives:paintControlArm(ctx: ctx, ox: ox, oy: oy, x0: nd:x, y0: nd:y, x1: nd:cx1, y1: nd:cy1, zoom: zoom);
				CanvasOverlayPrimitives:paintControlArm(ctx: ctx, ox: ox, oy: oy, x0: nd:x, y0: nd:y, x1: nd:cx2, y1: nd:cy2, zoom: zoom);
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: nd:cx1, y: nd:cy1, zoom: zoom,
					accentColor: 0xFF818CF8, fillColor: SpecDrawConsts:COLOR_HANDLE_FILL, radius: 3
				);
				CanvasOverlayPrimitives:paintControlHandle(
					ctx: ctx, ox: ox, oy: oy, x: nd:cx2, y: nd:cy2, zoom: zoom,
					accentColor: 0xFF818CF8, fillColor: SpecDrawConsts:COLOR_HANDLE_FILL, radius: 3
				);
			}
			local Int is hx: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: nd:x, zoom: zoom);
			local Int is hy: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: nd:y, zoom: zoom);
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
