#! Package specwidgets:view
#! Custom [Node] rendering the live widget with transparent background in Run mode.

## Renders [IWidgetRunnerCoordinator] state onto a backgroundless window.
Class of Node is WidgetPreviewScrap{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'fabric', DrawContext],
		['base', 'suit', [InputEvent, MouseButton]],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['specwidgets', 'util', WidgetRenderer],
		['specwidgets', 'coordinator', 'interfaces', IWidgetRunnerCoordinator]
	];

	IWidgetRunnerCoordinator is coord;
	Function is onStartDrag: local Function(){};
	local SignalBag is bag: ();

	replace Function is init(IWidgetRunnerCoordinator is coord, Function is onStartDrag: local Function(){}){
		:coord: coord;
		:onStartDrag: onStartDrag;
		bag:track(slot: 'rev', emitter: coord:revision(), collector: coord:revision():collect(onEmit: local Function(Int is _rev){
			invalidate();
		}));
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Array of Float is pad: coord:shadowMarginsPt();
		local Float is totW: (coord:docWidthPt() as Float) + pad:get(index: 0) + pad:get(index: 2);
		local Float is totH: (coord:docHeightPt() as Float) + pad:get(index: 1) + pad:get(index: 3);
		local Int is w: activeScale:px(pt: totW);
		local Int is h: activeScale:px(pt: totH);
		return Size(width: w, height: h);
	}

	replace Function is onPaint(DrawContext is ctx){
		local Array of Float is pad: coord:shadowMarginsPt();
		local Int is padLeftPx: activeScale:px(pt: pad:get(index: 0));
		local Int is padTopPx: activeScale:px(pt: pad:get(index: 1));
		WidgetRenderer():render(
			ctx: ctx,
			doc: coord:currentDoc(),
			originX: (bounds:x + padLeftPx) as Float,
			originY: (bounds:y + padTopPx) as Float,
			scale: activeScale:factor,
			textOverrides: coord:textOverrides(),
			showGuides: false,
			selectedItemIdx: -1,
			selectedPlacementIdx: -1
		);
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		match ev when [
			InputEvent:PointerButton: { (Int is button, Boolean is pressed, Int is _x, Int is _y)
				if { pressed && button == MouseButton:LEFT:value() } then {
					onStartDrag();
					return true;
				}
				return false;
			},
			else: { return false; }
		]
	}
}
