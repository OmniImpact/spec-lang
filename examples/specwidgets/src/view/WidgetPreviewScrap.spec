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
		['specwidgets', 'model', [ItemPlacement, WidgetDoc, WidgetItem]],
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

	## Computes shadow bleed padding [left, top, right, bottom] in points for [doc].
	held Function of Array of Float is shadowMarginsPt(WidgetDoc is doc){
		local Float is left: 0.0;
		local Float is top: 0.0;
		local Float is right: 0.0;
		local Float is bottom: 0.0;
		local Int is docW: doc:widthPt;
		local Int is docH: doc:heightPt;
		times doc:items:length() { (Int is i)
			local WidgetItem is it: doc:items:get(index: i);
			if { it:shadowColorArgb != 0 } then {
				local Float is reach: it:shadowBlur + it:shadowSpread;
				times it:placements:length() { (Int is pi)
					local ItemPlacement is pl: it:placements:get(index: pi);
					local Float is x0: pl:x + it:shadowOffsetX - reach;
					local Float is y0: pl:y + it:shadowOffsetY - reach;
					local Float is x1: pl:x + it:width + it:shadowOffsetX + reach;
					local Float is y1: pl:y + it:height + it:shadowOffsetY + reach;
					if { x0 < 0.0 && (0.0 - x0) > left } then { left: 0.0 - x0; }
					if { y0 < 0.0 && (0.0 - y0) > top } then { top: 0.0 - y0; }
					if { x1 > (docW as Float) && (x1 - (docW as Float)) > right } then { right: x1 - (docW as Float); }
					if { y1 > (docH as Float) && (y1 - (docH as Float)) > bottom } then { bottom: y1 - (docH as Float); }
				}
			}
		}
		return Array([left, top, right, bottom]);
	}

	replace Function of Size is onMeasure(Constraints is c){
		local WidgetDoc is doc: coord:currentDoc();
		local Array of Float is pad: WidgetPreviewScrap:shadowMarginsPt(doc: doc);
		local Float is totW: (doc:widthPt as Float) + pad:get(index: 0) + pad:get(index: 2);
		local Float is totH: (doc:heightPt as Float) + pad:get(index: 1) + pad:get(index: 3);
		local Int is w: activeScale:px(pt: totW);
		local Int is h: activeScale:px(pt: totH);
		return Size(width: w, height: h);
	}

	replace Function is onPaint(DrawContext is ctx){
		local WidgetDoc is doc: coord:currentDoc();
		local Array of Float is pad: WidgetPreviewScrap:shadowMarginsPt(doc: doc);
		local Int is padLeftPx: activeScale:px(pt: pad:get(index: 0));
		local Int is padTopPx: activeScale:px(pt: pad:get(index: 1));
		WidgetRenderer():render(
			ctx: ctx,
			doc: doc,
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
