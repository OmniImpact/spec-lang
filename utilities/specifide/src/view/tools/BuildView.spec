#! Package specifide:view:tools
#! Dockable `Build` [SuitView] showing flowing status cards, diagnostics, passes, and a bottom-anchored progress bar.

## Pure declarative CIMV [SuitView] rendering headless build progress and statistics.
Class of SuitView is BuildView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'struct', Array],
		['base', 'scrap', Bar],
		['base', 'suit', 'layout', [Align, Column, FlowH, Node, Padding]],
		['base', 'stitch', [Button, Label, Panel, ProgressBar, ScrollView, SelectDropdown, SuitView]],
		['specifide', 'coordinator', 'interfaces', IBuildCoordinator],
		['specifide', 'util', IdeStrings]
	];

	IBuildCoordinator is buildCoord;

	## Initializes [BuildView] with hoisted [buildCoord].
	replace Function is init(IBuildCoordinator is buildCoord){
		:buildCoord: buildCoord;
	}

	local Function of Node is statusCard(
		String is title,
		Array of Node is content,
		Float is widthPt: 250.0,
		Boolean | BoolEmitter is visible: true
	){
		local Array of Node is items: Array([
			Label(text: title, bold: true) as Node
		]);
		times content:length() { (Int is i)
			items:add(item: content:get(index: i));
		}
		return Panel(
			widthPt: widthPt,
			paddingPt: 8.0,
			visible: visible,
			child: Column(
				gapPt: 4.0,
				crossAlign: Align:STRETCH,
				children: items
			) as Node
		) as Node;
	}

	local Function of Bar is buildHeaderBar(){
		return Bar(
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Button(
					label: IdeStrings:BUILD_BTN_BUILD,
					compact: true,
					tooltip: IdeStrings:BUILD_TOOLTIP_BUILD,
					onClick: buildCoord:triggerBuild
				) as Node,
				Button(
					label: IdeStrings:BUILD_BTN_REBUILD,
					compact: true,
					tooltip: IdeStrings:BUILD_TOOLTIP_REBUILD,
					onClick: buildCoord:triggerRebuild
				) as Node,
				Button(
					label: IdeStrings:BUILD_BTN_CANCEL,
					compact: true,
					enabled: buildCoord:running(),
					tooltip: IdeStrings:BUILD_TOOLTIP_CANCEL,
					onClick: buildCoord:cancelBuild
				) as Node,
				Button(
					label: IdeStrings:BUILD_BTN_CLEAR,
					compact: true,
					tooltip: IdeStrings:BUILD_TOOLTIP_CLEAR,
					onClick: buildCoord:clearBuild
				) as Node,
				Button(
					label: IdeStrings:BUILD_BTN_RAW,
					compact: true,
					selected: buildCoord:rawLogVisible(),
					tooltip: IdeStrings:BUILD_TOOLTIP_RAW,
					onClick: buildCoord:toggleRawLog
				) as Node
			])
		);
	}

	local Function of Node is buildStatusFlow(){
		return FlowH(
			mainGapPt: 8.0,
			crossGapPt: 8.0,
			stretchCross: true,
			children: Array([
				statusCard(
					title: IdeStrings:BUILD_SECTION_STATUS,
					widthPt: 180.0,
					content: Array([
						Label(text: buildCoord:statusText(), bold: true, wrap: true) as Node
					])
				),
				statusCard(
					title: IdeStrings:BUILD_SECTION_STAGE,
					widthPt: 230.0,
					content: Array([
						Label(text: buildCoord:stageLabel(), bold: true, wrap: true) as Node,
						Label(text: buildCoord:activeItemText(), muted: true, wrap: true) as Node
					])
				),
				statusCard(
					title: IdeStrings:BUILD_SECTION_METRICS,
					widthPt: 210.0,
					content: Array([
						Label(text: buildCoord:metricsText(), muted: true, wrap: true) as Node
					])
				),
				statusCard(
					title: IdeStrings:BUILD_SECTION_DIAGNOSTICS,
					widthPt: 260.0,
					visible: buildCoord:hasDiagnostics(),
					content: Array([
						SelectDropdown(
							optionsEmitter: buildCoord:diagnosticLabels(),
							onSelect: buildCoord:openDiagnosticAt
						) as Node
					])
				),
				statusCard(
					title: IdeStrings:BUILD_SECTION_SUMMARY,
					widthPt: 290.0,
					content: Array([
						Label(text: buildCoord:summaryText(), wrap: true) as Node
					])
				),
				statusCard(
					title: IdeStrings:BUILD_SECTION_PASSES,
					widthPt: 300.0,
					content: Array([
						Label(text: buildCoord:passesText(), muted: true, wrap: true) as Node
					])
				),
				statusCard(
					title: IdeStrings:BUILD_SECTION_RAW,
					widthPt: 380.0,
					visible: buildCoord:rawLogVisible(),
					content: Array([
						Label(text: buildCoord:rawLogText(), muted: true, wrap: true) as Node
					])
				)
			])
		) as Node;
	}

	replace Function of Node is onCreate(){
		local Bar is headerBar: buildHeaderBar();
		local Node is cardFlow: buildStatusFlow();

		local Node is body: ScrollView(
			child: Padding(
				all: 8.0,
				child: cardFlow
			) as Node
		) as Node;

		local Bar is progressFooter: (
			drawTopBorder: true,
			drawBottomBorder: false,
			leftWidgets: Array([
				Label(text: buildCoord:stageLabel(), muted: true) as Node
			]),
			rightWidgets: Array([
				ProgressBar(value: buildCoord:progress(), showPercent: true, minWidthPt: 200.0) as Node
			])
		);

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true, false]),
			children: Array([
				headerBar as Node,
				body,
				progressFooter as Node
			])
		) as Node;
	}
}
