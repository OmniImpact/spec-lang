#! Package specifide:view:tools
#! Dockable `Run` [SuitView] showing flowing status/resource cards and captured stdout/stderr logs.

## Pure declarative CIMV [SuitView] monitoring a launched application.
Class of SuitView is RunView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', Bar],
		['base', 'suit', 'layout', [Align, Column, FlowH, Node, Padding]],
		['base', 'stitch', [Button, Label, Panel, ScrollView, SuitView]],
		['specifide', 'coordinator', 'interfaces', IRunMonitorCoordinator],
		['specifide', 'util', IdeStrings]
	];

	IRunMonitorCoordinator is runMonCoord;

	## Initializes [RunView] with hoisted [runMonCoord].
	replace Function is init(IRunMonitorCoordinator is runMonCoord){
		:runMonCoord: runMonCoord;
	}

	local Function of Node is statusCard(String is title, Array of Node is content, Float is widthPt: 240.0){
		local Array of Node is items: Array([
			Label(text: title, bold: true) as Node
		]);
		times content:length() { (Int is i)
			items:add(item: content:get(index: i));
		}
		return Panel(
			widthPt: widthPt,
			paddingPt: 8.0,
			child: Column(
				gapPt: 4.0,
				crossAlign: Align:STRETCH,
				children: items
			) as Node
		) as Node;
	}

	replace Function of Node is onCreate(){
		local Bar is headerBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Button(
					label: IdeStrings:RUN_MON_BTN_STOP,
					compact: true,
					enabled: runMonCoord:running(),
					tooltip: IdeStrings:RUN_MON_TOOLTIP_STOP,
					onClick: runMonCoord:stopApp
				) as Node,
				Button(
					label: IdeStrings:RUN_MON_BTN_RESTART,
					compact: true,
					tooltip: IdeStrings:RUN_MON_TOOLTIP_RESTART,
					onClick: runMonCoord:restartApp
				) as Node,
				Button(
					label: IdeStrings:RUN_MON_BTN_CLEAR,
					compact: true,
					tooltip: IdeStrings:RUN_MON_TOOLTIP_CLEAR,
					onClick: runMonCoord:clearOutput
				) as Node
			])
		);

		local Node is cardFlow: FlowH(
			mainGapPt: 8.0,
			crossGapPt: 8.0,
			stretchCross: true,
			children: Array([
				statusCard(
					title: IdeStrings:RUN_MON_SECTION_STATUS,
					widthPt: 240.0,
					content: Array([
						Label(text: runMonCoord:appTitle(), bold: true, wrap: true) as Node,
						Label(text: runMonCoord:statusText(), bold: true, wrap: true) as Node,
						Label(text: runMonCoord:modeHintText(), muted: true, wrap: true) as Node
					])
				),
				statusCard(
					title: IdeStrings:RUN_MON_SECTION_METRICS,
					widthPt: 260.0,
					content: Array([
						Label(text: runMonCoord:metricsText(), muted: true, wrap: true) as Node
					])
				)
			])
		) as Node;

		local Node is body: ScrollView(
			child: Padding(
				all: 8.0,
				child: Column(
					gapPt: 8.0,
					crossAlign: Align:STRETCH,
					children: Array([
						cardFlow,
						Panel(
							paddingPt: 8.0,
							child: Column(
								gapPt: 4.0,
								crossAlign: Align:STRETCH,
								children: Array([
									Label(text: IdeStrings:RUN_MON_SECTION_OUTPUT, bold: true) as Node,
									Label(text: runMonCoord:outputText(), wrap: true) as Node
								])
							) as Node
						) as Node
					])
				) as Node
			) as Node
		) as Node;

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				headerBar as Node,
				body
			])
		) as Node;
	}
}
