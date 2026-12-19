#! Package specifide:view:tools
#! Split-pane JetBrains/Eclipse-style `Debug` [SuitView] with Call Stack, Variables, Breakpoints, Watches, and Console.

## Pure declarative CIMV [SuitView] rendering interactive DAP debugging state in resizable split panes.
Class of SuitView is DebugView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', Bar],
		['base', 'suit', 'layout', [Align, Column, GridFlexH, GridFlexPanel, Node, Padding, Row]],
		['base', 'stitch', [Button, Label, ScrollView, SuitView, TabContainer, TextInput]],
		['base', 'wardrobe', TableView],
		['specifide', 'coordinator', 'interfaces', IDebugCoordinator],
		['specifide', 'util', IdeStrings]
	];

	IDebugCoordinator is debugCoord;

	## Initializes [DebugView] with hoisted [debugCoord].
	replace Function is init(IDebugCoordinator is debugCoord){
		:debugCoord: debugCoord;
	}

	local Function of Bar is buildHeaderBar(){
		return Bar(
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Button(
					label: IdeStrings:DEBUG_BTN_CONTINUE,
					compact: true,
					enabled: debugCoord:paused(),
					tooltip: IdeStrings:DEBUG_TOOLTIP_CONTINUE,
					onClick: debugCoord:continueExec
				) as Node,
				Button(
					label: IdeStrings:DEBUG_BTN_STEP_OVER,
					compact: true,
					enabled: debugCoord:paused(),
					tooltip: IdeStrings:DEBUG_TOOLTIP_STEP_OVER,
					onClick: debugCoord:stepOver
				) as Node,
				Button(
					label: IdeStrings:DEBUG_BTN_STEP_IN,
					compact: true,
					enabled: debugCoord:paused(),
					tooltip: IdeStrings:DEBUG_TOOLTIP_STEP_IN,
					onClick: debugCoord:stepIn
				) as Node,
				Button(
					label: IdeStrings:DEBUG_BTN_STEP_OUT,
					compact: true,
					enabled: debugCoord:paused(),
					tooltip: IdeStrings:DEBUG_TOOLTIP_STEP_OUT,
					onClick: debugCoord:stepOut
				) as Node,
				Button(
					label: IdeStrings:DEBUG_BTN_STOP,
					compact: true,
					enabled: debugCoord:running(),
					tooltip: IdeStrings:DEBUG_TOOLTIP_STOP,
					onClick: debugCoord:stopSession
				) as Node,
				Button(
					label: IdeStrings:DEBUG_BTN_CLEAR,
					compact: true,
					tooltip: IdeStrings:DEBUG_TOOLTIP_CLEAR,
					onClick: debugCoord:clearOutput
				) as Node
			]),
			rightWidgets: Array([
				Label(text: debugCoord:statusText(), bold: true) as Node,
				Label(text: debugCoord:locationText(), muted: true) as Node
			])
		);
	}

	local Function of Node is buildStackPane(){
		return Column(
			gapPt: 2.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				Padding(
					top: 4.0, right: 6.0, bottom: 2.0, left: 6.0,
					child: Label(text: IdeStrings:DEBUG_SECTION_STACK, bold: true) as Node
				) as Node,
				TableView(
					columns: Array(['#', 'Function', 'Location']),
					colWidthsPt: Array([34.0, 150.0, 110.0]),
					rowsEmitter: debugCoord:stackRows(),
					selectedIndex: 0,
					sortable: false,
					flexCol: 1,
					emptyText: 'Not paused',
					minWidthPt: 140.0,
					onSelect: debugCoord:selectFrameAt
				) as Node
			])
		) as Node;
	}

	local Function of Node is buildVariablesPane(){
		return Column(
			gapPt: 2.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, true]),
			children: Array([
				Padding(
					top: 4.0, right: 6.0, bottom: 2.0, left: 6.0,
					child: Label(text: IdeStrings:DEBUG_SECTION_LOCALS, bold: true) as Node
				) as Node,
				Padding(
					top: 0.0, right: 6.0, bottom: 2.0, left: 6.0,
					child: Row(
						gapPt: 4.0,
						flexFlags: Array([true, false, false]),
						children: Array([
							TextInput(
								text: debugCoord:evalExprText(),
								placeholder: IdeStrings:DEBUG_PLACEHOLDER_EVAL,
								onChange: debugCoord:setEvalExpr,
								onSubmit: local Function(String is _v){ debugCoord:evaluateExpr(); }
							) as Node,
							Button(
								label: IdeStrings:DEBUG_BTN_EVAL,
								compact: true,
								enabled: debugCoord:paused(),
								tooltip: IdeStrings:DEBUG_TOOLTIP_EVAL,
								onClick: debugCoord:evaluateExpr
							) as Node,
							Button(
								label: 'Watch',
								compact: true,
								tooltip: 'Add expression to persistent Watches list',
								onClick: debugCoord:addWatchFromInput
							) as Node
						])
					) as Node
				) as Node,
				TableView(
					columns: Array(['Name', 'Type', 'Value']),
					colWidthsPt: Array([130.0, 110.0, 180.0]),
					rowsEmitter: debugCoord:varRows(),
					sortable: false,
					flexCol: 2,
					emptyText: IdeStrings:DEBUG_EMPTY_LOCALS,
					minWidthPt: 180.0,
					onDoubleClick: debugCoord:toggleVariableAt
				) as Node
			])
		) as Node;
	}

	local Function of Node is buildRightTabs(){
		local Node is consolePage: ScrollView(
			child: Padding(
				all: 6.0,
				child: Column(
					gapPt: 4.0,
					crossAlign: Align:STRETCH,
					children: Array([
						Label(text: debugCoord:evalResultText(), muted: true, wrap: true) as Node,
						Label(text: debugCoord:consoleText(), wrap: true) as Node
					])
				) as Node
			) as Node
		) as Node;

		local Node is bpsPage: Column(
			gapPt: 2.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([
				TableView(
					columns: Array(['Status', 'Location']),
					colWidthsPt: Array([84.0, 180.0]),
					rowsEmitter: debugCoord:bpRows(),
					sortable: false,
					flexCol: 1,
					emptyText: IdeStrings:DEBUG_EMPTY_BREAKPOINTS,
					minWidthPt: 140.0,
					onSelect: debugCoord:selectBreakpointAt,
					onDoubleClick: debugCoord:markSelectedBreakpoint
				) as Node,
				Row(
					gapPt: 4.0,
					children: Array([
						Button(
							label: 'Remove',
							compact: true,
							visible: debugCoord:hasBreakpoints(),
							tooltip: 'Remove selected breakpoint',
							onClick: debugCoord:removeSelectedBreakpoint
						) as Node,
						Button(
							label: IdeStrings:DEBUG_BTN_CLEAR_BPS,
							compact: true,
							visible: debugCoord:hasBreakpoints(),
							tooltip: IdeStrings:DEBUG_TOOLTIP_CLEAR_BPS,
							onClick: debugCoord:clearBreakpoints
						) as Node
					])
				) as Node
			])
		) as Node;

		local Node is watchesPage: Column(
			gapPt: 2.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([
				TableView(
					columns: Array(['Expression', 'Value']),
					colWidthsPt: Array([130.0, 140.0]),
					rowsEmitter: debugCoord:watchRows(),
					sortable: false,
					flexCol: 1,
					emptyText: 'No watches — enter an expression and click Watch.',
					minWidthPt: 140.0,
					onSelect: debugCoord:markSelectedWatch
				) as Node,
				Row(
					gapPt: 4.0,
					children: Array([
						Button(
							label: 'Remove Watch',
							compact: true,
							tooltip: 'Remove selected watch expression',
							onClick: debugCoord:removeSelectedWatch
						) as Node
					])
				) as Node
			])
		) as Node;

		local Node is adapterPage: ScrollView(
			child: Padding(
				all: 6.0,
				child: Label(text: debugCoord:adapterLogText(), muted: true, wrap: true) as Node
			) as Node
		) as Node;

		return TabContainer(
			titles: Array(['Console', 'Breakpoints', 'Watches', 'Adapter Log']),
			pages: Array([consolePage, bpsPage, watchesPage, adapterPage]),
			useBackgroundSurface: true,
			contentPaddingPt: 0.0
		) as Node;
	}

	replace Function of Node is onCreate(){
		local Bar is headerBar: buildHeaderBar();
		local Node is splitBody: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(sizePt: 280.0, minSizePt: 160.0, maxSizePt: 520.0, flex: false, child: buildStackPane()),
				GridFlexPanel(minSizePt: 240.0, flex: true, child: buildVariablesPane()),
				GridFlexPanel(sizePt: 340.0, minSizePt: 180.0, maxSizePt: 640.0, flex: false, child: buildRightTabs())
			])
		) as Node;

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				headerBar as Node,
				splitBody
			])
		) as Node;
	}
}
