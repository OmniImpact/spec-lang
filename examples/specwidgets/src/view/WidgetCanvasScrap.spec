#! Package specwidgets:view
#! Interactive widget canvas built on `base:wardrobe:canvas:CanvasView` and `CanvasOverlayPrimitives`.

## Interactive canvas [CanvasView] for editing [WidgetDoc] placements, theme-tinted grid, and embossed selection handles.
Class of CanvasView is WidgetCanvasScrap{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', [Array, Map]],
		['base', 'fabric', DrawContext],
		['base', 'suit', [KeyMod, Theme]],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasOverlayPrimitives, CanvasView,
			ICanvasLayer, ICanvasOverlay, OverlayHandleKind
		]],
		['specwidgets', 'model', [ItemPlacement, WidgetDoc, WidgetItem, WidgetItemKind]],
		['specwidgets', 'util', [SpecWidgetsConsts, WidgetRenderer]],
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
				paintGridOverlay(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc(), zoom: z);
			}
		);
		local CanvasOverlay is editOverlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is z){
				paintEditOverlay(ctx: ctx, ox: ox, oy: oy, doc: coord:currentDoc(), zoom: z);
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
			onKeyInput: coord:onKeyInput
		);
		local Array of ICanvasLayer is layerList: Array();
		layerList:add(item: docLayer as ICanvasLayer);
		local Array of ICanvasOverlay is overlayList: Array();
		overlayList:add(item: gridOverlay as ICanvasOverlay);
		overlayList:add(item: editOverlay as ICanvasOverlay);
		(
			docWidth: coord:currentDoc():widthPt,
			docHeight: coord:currentDoc():heightPt,
			zoom: 1.0,
			padPx: 24,
			background: docBg,
			layers: layerList,
			overlays: overlayList,
			applyLayerZoomVisual: false,
			revision: coord:canvasRevision(),
			onBeforePaint: syncCanvasState,
			onScroll: local Function of Boolean (Int is axis, Int is delta, Boolean is _precise){
				return coord:onScrollInput(axis: axis, delta: delta, mods: KeyMod:shared:currentMods);
			}
		);
	}

	local Function of Float is effectiveScale(){
		local Float is s: coord:zoomFactor() * activeScale:factor;
		return if({ s > 0.05 }, { s }, { 0.05 });
	}

	local Function is syncCanvasState(){
		local WidgetDoc is doc: coord:currentDoc();
		docWidth: doc:widthPt;
		docHeight: doc:heightPt;
		zoom: effectiveScale();
		docRev: coord:docRevision();
	}

	local Function is paintGridOverlay(DrawContext is ctx, Int is ox, Int is oy, WidgetDoc is doc, Float is zoom){
		if { !doc:showGrid || doc:gridSizePt < 4 || zoom <= 0.0 } then { return; }
		local Int is sp: doc:gridSizePt;
		local Int is dw: doc:widthPt;
		local Int is dh: doc:heightPt;
		local Int is maxX: ox + (Math:round(value: (dw as Float) * zoom) as Int);
		local Int is maxY: oy + (Math:round(value: (dh as Float) * zoom) as Int);
		local Int is alpha: doc:gridOpacity;
		if { alpha < 5 } then { alpha: 5; }
		if { alpha > 213 } then { alpha: 213; }
		local Int is lightCol: (alpha << 24) | 0xFFFFFF;
		local Int is darkCol: (alpha << 24) | 0x000000;
		local Int is gx: sp;
		while { gx < dw } {
			local Int is sx: CanvasOverlayPrimitives:docToScreenX(ox: ox, x: gx, zoom: zoom);
			ctx:drawLine(x0: sx, y0: oy, x1: sx, y1: maxY, color: lightCol, thickness: 1.0);
			ctx:drawLine(x0: sx + 1, y0: oy, x1: sx + 1, y1: maxY, color: darkCol, thickness: 1.0);
			gx: gx + sp;
		}
		local Int is gy: sp;
		while { gy < dh } {
			local Int is sy: CanvasOverlayPrimitives:docToScreenY(oy: oy, y: gy, zoom: zoom);
			ctx:drawLine(x0: ox, y0: sy, x1: maxX, y1: sy, color: lightCol, thickness: 1.0);
			ctx:drawLine(x0: ox, y0: sy + 1, x1: maxX, y1: sy + 1, color: darkCol, thickness: 1.0);
			gy: gy + sp;
		}
	}

	local Function is paintEditOverlay(DrawContext is ctx, Int is ox, Int is oy, WidgetDoc is doc, Float is zoom){
		local Theme is theme: activeTheme;
		local Float is uiScale: activeScale:factor * theme:sizes:uiScaleFactor;
		local Int is selIdx: coord:selectedItemIndex();
		local Int is selPlIdx: coord:selectedPlacementIndex();
		local Array of Int is multiSel: coord:selectedItemIndices();
		local Int is idx: 0;
		while { idx < doc:items:length() } {
			local WidgetItem is item: doc:items:get(index: idx);
			local Int is pi: 0;
			while { pi < item:placements:length() } {
				local Boolean is isMultiSel: pi == 0 && containsInt(arr: multiSel, target: idx);
				local Boolean is isSel: (idx == selIdx && pi == selPlIdx) || isMultiSel;
				if { isSel } then {
					paintItemSelectionOverlay(
						ctx: ctx, ox: ox, oy: oy, zoom: zoom, theme: theme, uiScale: uiScale,
						item: item, p: item:placements:get(index: pi)
					);
				}
				pi: pi + 1;
			}
			idx: idx + 1;
		}
	}

	local Function is paintItemSelectionOverlay(
		DrawContext is ctx, Int is ox, Int is oy, Float is zoom,
		Theme is theme, Float is uiScale, WidgetItem is item, ItemPlacement is p
	){
		local Int is px0: Math:round(value: p:x) as Int;
		local Int is py0: Math:round(value: p:y) as Int;
		if { item:kind == WidgetItemKind:LINE } then {
			local Int is px1: Math:round(value: item:lineEndXFor(p: p)) as Int;
			local Int is py1: Math:round(value: item:lineEndYFor(p: p)) as Int;
			CanvasOverlayPrimitives:paintEmbossedLine(
				ctx: ctx, ox: ox, oy: oy, x0: px0, y0: py0, x1: px1, y1: py1,
				zoom: zoom, theme: theme, scale: uiScale
			);
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: px0, y: py0, zoom: zoom,
				kind: OverlayHandleKind:SQUARE, theme: theme, scale: uiScale, radius: 4, accent: true
			);
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: px1, y: py1, zoom: zoom,
				kind: OverlayHandleKind:SQUARE, theme: theme, scale: uiScale, radius: 4, accent: true
			);
			return;
		}
		local Int is pw: Math:round(value: item:width) as Int;
		local Int is ph: Math:round(value: item:height) as Int;
		if { pw < 1 } then { pw: 1; }
		if { ph < 1 } then { ph: 1; }
		CanvasOverlayPrimitives:paintSelectionBox(
			ctx: ctx, ox: ox, oy: oy, x: px0, y: py0, w: pw, h: ph,
			zoom: zoom, theme: theme, scale: uiScale, handleRadius: 4
		);
		if { item:kind == WidgetItemKind:SURFACE } then {
			local Float is rOff: item:cornerRadius;
			local Float is maxOff: item:height * 0.5;
			if { rOff > maxOff } then { rOff: maxOff; }
			local Int is ry: Math:round(value: p:y + rOff) as Int;
			CanvasOverlayPrimitives:paintControlHandle(
				ctx: ctx, ox: ox, oy: oy, x: px0 + pw, y: ry, zoom: zoom,
				kind: OverlayHandleKind:CIRCLE, theme: theme, scale: uiScale, radius: 4, accent: true
			);
		}
	}

	local Function of Boolean is containsInt(Array of Int is arr, Int is target){
		local Int is i: 0;
		while { i < arr:length() } {
			if { arr:get(index: i) == target } then { return true; }
			i: i + 1;
		}
		return false;
	}
}
