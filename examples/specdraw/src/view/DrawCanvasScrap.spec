#! Package specdraw:view
#! SpecDraw canvas view built on `base:wardrobe:canvas:CanvasView`.

## Interactive vector canvas binding [ICanvasCoordinator] onto [CanvasView].
Class of CanvasView is DrawCanvasScrap{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['base', 'suit', KeyMod],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasView, ICanvasLayer, ICanvasOverlay
		]],
		['specdraw', 'util', [CanvasLayerRenderer, CanvasOverlayRenderer, DrawInputUtil, SpecDrawConsts]],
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
		local DrawCanvasScrap is selfRef: :;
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
				CanvasOverlayRenderer:paintGridOverlay(
					ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc(), zoom: zoom, theme: selfRef:activeTheme
				);
			}
		);
		local CanvasOverlay is editOverlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is zoom){
				CanvasOverlayRenderer:paintEditOverlay(
					ctx: ctx, ox: ox, oy: oy, coord: coord, zoom: zoom, theme: selfRef:activeTheme, scale: selfRef:activeScale
				);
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
				return coord:onKeyInput(
					key: DrawInputUtil:mapKey(key: key),
					pressed: pressed,
					ctrlHeld: DrawInputUtil:hasCtrl(mods: mods),
					shiftHeld: DrawInputUtil:hasShift(mods: mods)
				);
			},
			onTextInput: local Function of Boolean (Int is codepoint, Int is mods){
				return coord:onTextInput(
					codepoint: codepoint,
					ctrlHeld: DrawInputUtil:hasCtrl(mods: mods),
					altHeld: DrawInputUtil:hasAlt(mods: mods)
				);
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
			onFileDrop: coord:onFileDrop,
			onScroll: local Function of Boolean (Int is axis, Int is delta, Boolean is _precise){
				return coord:onScrollInput(axis: axis, delta: delta, ctrlHeld: DrawInputUtil:isCurrentCtrlHeld());
			}
		);
	}

	local Function is syncCanvasState(){
		active: coord:hasActiveDoc();
		zoom: coord:zoomFactor();
		panX: coord:panX();
		panY: coord:panY();
		quality: coord:renderQuality();
		docRev: coord:docRevision();
		docWidth: coord:docWidth();
		docHeight: coord:docHeight();
		docBg:fillColor: coord:docBackgroundColor();
	}
}
