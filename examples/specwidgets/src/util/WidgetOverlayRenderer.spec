#! Package specwidgets:util
#! Stateless overlay renderer for [WidgetCanvasScrap] grid and selection handles.

## Renders the theme-tinted canvas grid and embossed item selection handles.
Class is WidgetOverlayRenderer{
	replace [String] is namespace: ['specwidgets', 'util'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', Scale],
		['base', 'wardrobe', 'canvas', [CanvasOverlayPrimitives, OverlayHandleKind]],
		['specwidgets', 'model', [ItemPlacement, WidgetDoc, WidgetItem, WidgetItemKind]],
		['specwidgets', 'coordinator', 'interfaces', ICanvasCoordinator]
	];

	## Paints the embossed grid overlay when enabled on [doc].
	held Function is paintGridOverlay(DrawContext is ctx, Int is ox, Int is oy, WidgetDoc is doc, Float is zoom){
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

	## Paints selection boxes and handles for all selected items in [coord].
	held Function is paintEditOverlay(
		DrawContext is ctx,
		Int is ox, Int is oy,
		ICanvasCoordinator is coord,
		Float is zoom,
		Theme is theme,
		Scale is scale
	){
		local WidgetDoc is doc: coord:currentDoc();
		local Float is uiScale: scale:factor * theme:sizes:uiScaleFactor;
		local Int is selIdx: coord:selectedItemIndex();
		local Int is selPlIdx: coord:selectedPlacementIndex();
		local Array of Int is multiSel: coord:selectedItemIndices();
		local Int is idx: 0;
		while { idx < doc:items:length() } {
			local WidgetItem is item: doc:items:get(index: idx);
			local Int is pi: 0;
			while { pi < item:placements:length() } {
				local Boolean is isMultiSel: pi == 0 && WidgetOverlayRenderer:containsInt(arr: multiSel, target: idx);
				local Boolean is isSel: (idx == selIdx && pi == selPlIdx) || isMultiSel;
				if { isSel } then {
					WidgetOverlayRenderer:paintItemSelectionOverlay(
						ctx: ctx, ox: ox, oy: oy, zoom: zoom, theme: theme, uiScale: uiScale,
						item: item, p: item:placements:get(index: pi)
					);
				}
				pi: pi + 1;
			}
			idx: idx + 1;
		}
	}

	local held Function is paintItemSelectionOverlay(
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

	local held Function of Boolean is containsInt(Array of Int is arr, Int is target){
		local Int is i: 0;
		while { i < arr:length() } {
			if { arr:get(index: i) == target } then { return true; }
			i: i + 1;
		}
		return false;
	}
}
