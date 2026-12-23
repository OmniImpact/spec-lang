#! Package specwidgets:view
#! Custom [Node] displaying per-key editable [TextInput] rows for the Run-mode Widget Controller.

## Renders each controllable text key alongside its own editable [TextInput] in a 2-column [Grid].
Class of Node is RunnerControllerScrap{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Column, Constraints, Grid, Node, Rect, Size]],
		['base', 'stitch', [Label, TextInput]],
		['specwidgets', 'coordinator', 'interfaces', IRunnerControllerCoordinator]
	];

	IRunnerControllerCoordinator is coord;
	local SignalBag is bag: ();
	local Column is container: ();
	local Grid is grid: (columns: 2, fitColumns: false, colGapPt: 8.0, rowGapPt: 8.0);

	replace Function is init(IRunnerControllerCoordinator is coord){
		:coord: coord;
		grid: Grid(
			columns: 2,
			fitColumns: false,
			colGapPt: 8.0,
			rowGapPt: 8.0,
			visible: coord:hasControlKeys()
		);
		container: Column(
			gapPt: 8.0,
			children: Array([
				Label(text: 'No controllable text items in widget.', muted: true, visible: coord:hasNoControlKeys()) as Node,
				grid as Node
			])
		);
		addChild(child: container);
		rebuildRows(keys: coord:keysEmitter():current());
		bag:track(slot: 'keys', emitter: coord:keysEmitter(), collector: coord:keysEmitter():collect(onEmit: local Function([String] is nextKeys){
			rebuildRows(keys: nextKeys);
			grid:applyTheme(theme: activeTheme);
			grid:setScale(scale: activeScale);
			markLayoutDirty();
			invalidate();
		}));
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		return container:measure(c: c);
	}

	replace Function is onArrange(Rect is bounds){
		container:arrange(bounds: bounds);
	}

	local Function is rebuildRows([String] is keys){
		local Array of Node is nextChildren: Array();
		local Int is i: 0;
		while { i < keys:length() } {
			local String is keyCap: keys:get(index: i);
			nextChildren:add(item: Label(text: keyCap, bold: true));
			nextChildren:add(item: TextInput(
				text: coord:valueForKey(key: keyCap),
				minWidthPt: 110.0,
				onChange: local Function(String is next){
					coord:setValue(key: keyCap, value: next);
				}
			));
			i: i + 1;
		}
		grid:setChildren(children: nextChildren);
	}
}
