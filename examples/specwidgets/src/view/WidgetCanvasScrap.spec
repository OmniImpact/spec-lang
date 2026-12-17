#! Package specwidgets:view
#! Interactive widget canvas built on `base:wardrobe:canvas:CanvasView` and [WidgetOverlayRenderer].

## Interactive canvas [CanvasView] binding [ICanvasCoordinator] onto [CanvasView].
Class of CanvasView is WidgetCanvasScrap{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'fabric', DrawContext],
		['base', 'suit', KeyMod],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasView, ICanvasLayer, ICanvasOverlay
		]],
		['specwidgets', 'util', [SpecWidgetsConsts, WidgetInputUtil, WidgetOverlayRenderer, WidgetRenderer]],
		['specwidgets', 'coordinator', 'interfaces', ICanvasCoordinator]
	];

	ICanvasCoordinator is coord;
	local CanvasBackground is docBg: (
		fillColor: SpecWidgetsConsts:COLOR_WIDGET_PAPER,
		borderColor: SpecWidgetsConsts:COLOR_WIDGET_FRAME,
		borderThickness: 1
	);

	merge Function is init(ICanvasCoordinator is coord){
		:coord: coord;
		local WidgetCanvasScrap is selfRef: :;
		local CanvasLayer is docLayer: (
			name: 'Widget Items',
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h){
				WidgetRenderer():renderItemsOnly(
					ctx: ctx,
					doc: coord:currentDoc(),
					originX: ox as Float,
					originY: oy as Float,
					scale: selfRef:effectiveScale(),
					textOverrides: Map()
				);
			}
		);
		local CanvasOverlay is gridOverlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is z){
				WidgetOverlayRenderer:paintGridOverlay(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc(), zoom: z);
			}
		);
		local CanvasOverlay is editOverlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is z){
				WidgetOverlayRenderer:paintEditOverlay(
					ctx: ctx, ox: ox, oy: oy, coord: coord, zoom: z, theme: selfRef:activeTheme, scale: selfRef:activeScale
				);
			},
			onDown: local Function of Boolean (Int is docX, Int is docY){
				coord:beginCanvasDrag(
					wx: docX as Float,
					wy: docY as Float,
					handleTolPt: 8.0 / selfRef:effectiveScale(),
					shiftHeld: KeyMod:hasShift(mods: KeyMod:shared:currentMods)
				);
				return true;
			},
			onMove: local Function of Boolean (Int is docX, Int is docY){
				coord:dragCanvasTo(wx: docX as Float, wy: docY as Float);
				return true;
			},
			onUp: local Function of Boolean (Int is _docX, Int is _docY){
				coord:endCanvasDrag();
				return true;
			},
			onKeyInput: local Function of Boolean (Int is key, Boolean is pressed, Int is _mods){
				return coord:onKeyInput(key: WidgetInputUtil:mapNavKey(key: key), pressed: pressed);
			}
		);
		local Array of ICanvasLayer is layerList: Array();
		layerList:add(item: docLayer as ICanvasLayer);
		local Array of ICanvasOverlay is overlayList: Array();
		overlayList:add(item: gridOverlay as ICanvasOverlay);
		overlayList:add(item: editOverlay as ICanvasOverlay);
		(
			docWidth: coord:canvasDocWidthPt(),
			docHeight: coord:canvasDocHeightPt(),
			zoom: 1.0,
			padPx: 24,
			background: docBg,
			layers: layerList,
			overlays: overlayList,
			applyLayerZoomVisual: false,
			revision: coord:canvasRevision(),
			onBeforePaint: syncCanvasState,
			onScroll: local Function of Boolean (Int is axis, Int is delta, Boolean is _precise){
				return coord:onScrollInput(axis: axis, delta: delta, zoomModHeld: WidgetInputUtil:isCurrentZoomModHeld());
			}
		);
	}

	local Function of Float is effectiveScale(){
		local Float is s: coord:zoomFactor() * activeScale:factor;
		return if({ s > 0.05 }, { s }, { 0.05 });
	}

	local Function is syncCanvasState(){
		docWidth: coord:canvasDocWidthPt();
		docHeight: coord:canvasDocHeightPt();
		zoom: effectiveScale();
		docRev: coord:docRevision();
	}
}
