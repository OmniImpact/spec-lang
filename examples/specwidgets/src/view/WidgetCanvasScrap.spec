#! Package specwidgets:view
#! Custom interactive widget canvas scrap supporting zoom, grid/guides, click-to-select, and drag-to-move.

## Interactive canvas [Node] for editing [WidgetDoc] placements.
Class of Node is WidgetCanvasScrap{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Map],
		['base', 'signal', SignalBag],
		['base', 'fabric', DrawContext],
		['base', 'suit', [InputEvent, KeyCode, KeyMod, MouseButton]],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['specwidgets', 'model', WidgetDoc],
		['specwidgets', 'util', [SpecWidgetsConsts, WidgetRenderer]],
		['specwidgets', 'coordinator', 'interfaces', ICanvasCoordinator]
	];

	ICanvasCoordinator is coord;
	local SignalBag is bag: ();
	local Boolean is dragging: false;
	local Boolean is hasFocus: false;

	replace Function is init(ICanvasCoordinator is coord){
		:coord: coord;
		bag:track(slot: 'rev', emitter: coord:canvasRevision(), collector: coord:canvasRevision():collect(onEmit: local Function(Int is _rev){
			markLayoutDirty();
			invalidate();
		}));
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		local WidgetDoc is doc: coord:currentDoc();
		local Float is effScale: effectiveScale();
		local Int is needW: ((doc:widthPt as Float) * effScale) as Int + 64;
		local Int is needH: ((doc:heightPt as Float) * effScale) as Int + 64;
		local Int is w: max(a: c:minW as Float, b: min(a: c:maxW as Float, b: needW as Float)) as Int;
		local Int is h: max(a: c:minH as Float, b: min(a: c:maxH as Float, b: needH as Float)) as Int;
		if { needW > w } then { w: needW; }
		if { needH > h } then { h: needH; }
		return Size(width: w, height: h);
	}

	replace Function is onPaint(DrawContext is ctx){
		local Int is bx: bounds:x;
		local Int is by: bounds:y;
		local Int is bw: bounds:width;
		local Int is bh: bounds:height;
		ctx:fillRect(x: bx, y: by, w: bw, h: bh, color: SpecWidgetsConsts:COLOR_CANVAS_OUTSIDE);

		local WidgetDoc is doc: coord:currentDoc();
		local Float is effScale: effectiveScale();
		local Float is ox: originX(doc: doc, effScale: effScale);
		local Float is oy: originY(doc: doc, effScale: effScale);
		WidgetRenderer():render(
			ctx: ctx,
			doc: doc,
			originX: ox,
			originY: oy,
			scale: effScale,
			textOverrides: Map(),
			showGuides: true,
			selectedItemIdx: coord:selectedItemIndex(),
			selectedPlacementIdx: coord:selectedPlacementIndex(),
			selectedItemIndices: coord:selectedItemIndices()
		);
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		match ev when [
			InputEvent:PointerButton: { (Int is button, Boolean is pressed, Int is x, Int is y)
				if { pressed && !bounds:contains(px: x, py: y) } then {
					hasFocus: false;
					return false;
				}
				if { button == MouseButton:LEFT:value() } then {
					if { pressed } then {
						hasFocus: true;
						local WidgetDoc is doc: coord:currentDoc();
						local Float is effScale: effectiveScale();
						local Float is wx: ((x as Float) - originX(doc: doc, effScale: effScale)) / effScale;
						local Float is wy: ((y as Float) - originY(doc: doc, effScale: effScale)) / effScale;
						coord:beginCanvasDrag(wx: wx, wy: wy, handleTolPt: 8.0 / effScale, shiftHeld: KeyMod:isShiftDown());
						dragging: true;
						return true;
					} else {
						dragging: false;
						coord:endCanvasDrag();
						return true;
					}
				}
				return false;
			},
			InputEvent:PointerMotion: { (Int is x, Int is y)
				if { !dragging } then { return false; }
				local WidgetDoc is doc: coord:currentDoc();
				local Float is effScale: effectiveScale();
				local Float is wx: ((x as Float) - originX(doc: doc, effScale: effScale)) / effScale;
				local Float is wy: ((y as Float) - originY(doc: doc, effScale: effScale)) / effScale;
				coord:dragCanvasTo(wx: wx, wy: wy);
				return true;
			},
			InputEvent:Key: { (Int is key, Boolean is pressed, Int is _mods)
				if { !hasFocus || !pressed } then { return false; }
				if { key == KeyCode:LEFT } then { coord:nudgeSelected(dirX: -1.0, dirY: 0.0); return true; }
				if { key == KeyCode:RIGHT } then { coord:nudgeSelected(dirX: 1.0, dirY: 0.0); return true; }
				if { key == KeyCode:UP } then { coord:nudgeSelected(dirX: 0.0, dirY: -1.0); return true; }
				if { key == KeyCode:DOWN } then { coord:nudgeSelected(dirX: 0.0, dirY: 1.0); return true; }
				return false;
			},
			else: { return false; }
		]
	}

	local Function of Float is effectiveScale(){
		return coord:zoomFactor() * activeScale:factor;
	}

	local Function of Float is originX(WidgetDoc is doc, Float is effScale){
		local Float is docW: (doc:widthPt as Float) * effScale;
		local Float is bw: bounds:width as Float;
		local Float is pad: max(a: 24.0, b: (bw - docW) * 0.5);
		return (bounds:x as Float) + pad;
	}

	local Function of Float is originY(WidgetDoc is doc, Float is effScale){
		local Float is docH: (doc:heightPt as Float) * effScale;
		local Float is bh: bounds:height as Float;
		local Float is pad: max(a: 24.0, b: (bh - docH) * 0.5);
		return (bounds:y as Float) + pad;
	}
}
