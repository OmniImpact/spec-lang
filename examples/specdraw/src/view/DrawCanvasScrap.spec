#! Package specdraw:view
#! SpecDraw canvas view built on `base:wardrobe:canvas:CanvasView`.

## Interactive vector canvas binding [ICanvasCoordinator] onto [CanvasView].
Class of CanvasView is DrawCanvasScrap{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['base', 'suit', [KeyCode, KeyMod]],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasView, ICanvasLayer, ICanvasOverlay
		]],
		['specdraw', 'model', [DrawDoc, DrawLayer, DrawShape, ShapeKind]],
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
		if { shape:w <= 0 || shape:h <= 0 } then { return; }
		local Int is sx: ox + shape:x;
		local Int is sy: oy + shape:y;
		if { shape:kind == ShapeKind:RECTANGLE } then {
			ctx:fillRect(x: sx, y: sy, w: shape:w, h: shape:h, color: shape:fillColor);
			if { shape:strokeWidth > 0 } then {
				ctx:strokeRect(x: sx, y: sy, w: shape:w, h: shape:h, color: shape:strokeColor, thickness: shape:strokeWidth);
			}
			return;
		}
		local Int is rx: shape:w / 2;
		local Int is ry: shape:h / 2;
		local Int is cx: sx + rx;
		local Int is cy: sy + ry;
		ctx:fillEllipse(cx: cx, cy: cy, rx: rx, ry: ry, color: shape:fillColor);
		if { shape:strokeWidth > 0 } then {
			ctx:strokeEllipse(cx: cx, cy: cy, rx: rx, ry: ry, color: shape:strokeColor, thickness: shape:strokeWidth as Float);
		}
	}

	local Function is paintEditOverlay(DrawContext is ctx, Int is ox, Int is oy, DrawDoc is doc, Float is zoom){
		if { coord:hasDraftShape() } then {
			local DrawShape is draft: coord:draftShape();
			if { draft:w > 0 && draft:h > 0 } then {
				local Int is dx: ox + (((draft:x as Float) * zoom) + 0.5) as Int;
				local Int is dy: oy + (((draft:y as Float) * zoom) + 0.5) as Int;
				local Int is dw: (((draft:w as Float) * zoom) + 0.5) as Int;
				local Int is dh: (((draft:h as Float) * zoom) + 0.5) as Int;
				if { dw < 1 } then { dw: 1; }
				if { dh < 1 } then { dh: 1; }
				if { draft:kind == ShapeKind:RECTANGLE } then {
					ctx:fillRect(x: dx, y: dy, w: dw, h: dh, color: SpecDrawConsts:COLOR_DRAFT_FILL);
					ctx:strokeRect(x: dx, y: dy, w: dw, h: dh, color: SpecDrawConsts:COLOR_DRAFT_STROKE, thickness: 1);
				} else {
					local Int is rx: dw / 2;
					local Int is ry: dh / 2;
					ctx:fillEllipse(cx: dx + rx, cy: dy + ry, rx: rx, ry: ry, color: SpecDrawConsts:COLOR_DRAFT_FILL);
					ctx:strokeEllipse(cx: dx + rx, cy: dy + ry, rx: rx, ry: ry, color: SpecDrawConsts:COLOR_DRAFT_STROKE, thickness: 1.0);
				}
			}
		}

		local DrawShape is s: doc:findShapeById(shapeId: coord:selectedShapeId());
		if { s:id <= 0 } then { return; }
		CanvasOverlay:paintSelectionBox(
			ctx: ctx, ox: ox, oy: oy, x: s:x, y: s:y, w: s:w, h: s:h, zoom: zoom,
			accentColor: SpecDrawConsts:COLOR_OVERLAY_ACCENT,
			handleFillColor: SpecDrawConsts:COLOR_HANDLE_FILL,
			handleRadius: SpecDrawConsts:HANDLE_RADIUS_PX
		);
	}
}
