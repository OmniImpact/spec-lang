#! Package specwidgets:view
#! Pure CIMV [Node] displaying controllable text key/value rows for [RunnerControllerView].

## Renders controllable key/value rows in a reactive [TableView] with an editor [TextInput].
Class of Node is RunnerControllerScrap{
	replace [String] is namespace: ['specwidgets', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Column, Constraints, Node, Rect, Row, Size]],
		['base', 'stitch', [Label, TextInput]],
		['base', 'wardrobe', [TableView, TextAlign]],
		['specwidgets', 'coordinator', 'interfaces', IRunnerControllerCoordinator]
	];

	IRunnerControllerCoordinator is coord;
	local Column is container: ();

	replace Function is init(IRunnerControllerCoordinator is coord){
		:coord: coord;
		container: Column(
			gapPt: 8.0,
			flexFlags: Array([false, true]),
			children: Array([
				Label(text: 'No controllable text items in widget.', muted: true, visible: coord:hasNoControlKeys()) as Node,
				Column(
					gapPt: 8.0,
					visible: coord:hasControlKeys(),
					flexFlags: Array([true, false]),
					children: Array([
						TableView(
							columns: Array(['Key', 'Value']),
							colWidthsPt: Array([110.0, 140.0]),
							rowsEmitter: coord:controlRows(),
							sortable: false,
							autoSort: false,
							headerAlign: TextAlign:LEFT,
							flexCol: 1,
							emptyText: 'No controllable text items in widget.',
							rowHeightPt: 24.0,
							minWidthPt: 250.0,
							heightPt: 140.0,
							onSelect: coord:selectKeyIndex
						) as Node,
						Row(
							gapPt: 8.0,
							flexFlags: Array([false, true]),
							children: Array([
								Label(text: coord:selectedKeyLabel(), bold: true),
								TextInput(
									text: coord:selectedValue(),
									minWidthPt: 110.0,
									onChange: coord:setSelectedValue
								)
							])
						) as Node
					])
				) as Node
			])
		);
		addChild(child: container);
	}

	replace Function of Size is onMeasure(Constraints is c){
		return container:measure(c: c);
	}

	replace Function is onArrange(Rect is bounds){
		container:arrange(bounds: bounds);
	}
}
