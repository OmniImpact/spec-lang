#! Package specwidgets:view
#! Custom [Node] building controllable text key/input rows for [RunnerControllerView].

## Renders dynamic key + [TextInput] rows in a 2-column [Grid] for [IRunnerControllerCoordinator].
Class of Node is RunnerControllerScrap{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Constraints, Grid, Node, Rect, Size]],
		['base', 'stitch', [Label, TextInput]],
		['specwidgets', 'coordinator', 'interfaces', IRunnerControllerCoordinator]
	];

	IRunnerControllerCoordinator is coord;
	local SignalBag is bag: ();
	local Grid is container: (columns: 2, fitColumns: false, colGapPt: 8.0, rowGapPt: 8.0);

	replace Function is init(IRunnerControllerCoordinator is coord){
		:coord: coord;
		addChild(child: container);
		rebuildRows();
		bag:track(slot: 'rev', emitter: coord:revision(), collector: coord:revision():collect(onEmit: local Function(Int is _rev){
			rebuildRows();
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

	local Function is rebuildRows(){
		local Array of Node is nextChildren: Array();
		local Array of String is keys: coord:controlKeys();
		if { keys:length() == 0 } then {
			nextChildren:add(item: Label(text: 'No controllable text items in widget.', muted: true));
			container:setChildren(children: nextChildren);
			return;
		}
		keys:each(action: local Function(String is k){
			local String is keyCap: k;
			nextChildren:add(item: Label(text: keyCap, bold: true));
			nextChildren:add(item: TextInput(
				text: coord:valueForKey(key: keyCap),
				minWidthPt: 110.0,
				onChange: local Function(String is next){
					coord:setValue(key: keyCap, value: next);
				}
			));
		});
		container:setChildren(children: nextChildren);
	}
}
