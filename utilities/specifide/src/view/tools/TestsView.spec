#! Package specifide:view:tools
#! Dockable/main-area `Tests` [SuitView] showing live circular compile progress, suite results, and output.

## Pure declarative CIMV [SuitView] rendering background SpecUnit test execution.
Class of SuitView is TestsView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'scrap', [Bar, Spinner]],
		['base', 'suit', 'layout', [Align, Column, GridFlexH, GridFlexPanel, Node, Padding, Row]],
		['base', 'stitch', [Button, Label, ProgressBar, ScrollView, SuitView]],
		['base', 'wardrobe', TableView],
		['specifide', 'coordinator', 'interfaces', ITestCoordinator]
	];

	ITestCoordinator is testCoord;
	local SignalBag is bag: ();
	local TableView is suiteTableRef: ();
	local [Float] is latestProgs: [];
	local [Boolean] is latestCompFlags: [];

	## Initializes [TestsView] with hoisted [testCoord].
	replace Function is init(ITestCoordinator is testCoord){
		:testCoord: testCoord;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	local Function is syncStatusWidgets(){
		local Int is n: latestCompFlags:length();
		times n { (Int is i)
			if { latestCompFlags:get(index: i, default: false) } then {
				local Float is pr: latestProgs:get(index: i, default: 0.0);
				local Int is pct: (pr * 100.0) as Int;
				local Node is cell: Row(
					gapPt: 4.0,
					crossAlign: Align:CENTER,
					children: Array([
						Spinner(
							active: true,
							sizePt: 14.0,
							indeterminate: false,
							progress: pr
						) as Node,
						Label(text: "Compiling {{pct}}%", muted: true) as Node
					])
				) as Node;
				suiteTableRef:setCellWidget(row: i, col: 0, widget: cell, sortKey: "{{pct}}", sortNum: pct, hasSortNum: true);
			}
		}
		suiteTableRef:invalidate();
	}

	replace Function of Node is onCreate(){
		local Bar is headerBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Button(
					label: 'Run All',
					compact: true,
					tooltip: 'Discover and run all Test*.spec suites in the project',
					onClick: testCoord:runAll
				) as Node,
				Button(
					label: 'Stop',
					compact: true,
					enabled: testCoord:running(),
					tooltip: 'Cancel the running test batch',
					onClick: testCoord:stopRun
				) as Node,
				Button(
					label: 'Clear',
					compact: true,
					tooltip: 'Clear test results',
					onClick: testCoord:clearResults
				) as Node
			]),
			rightWidgets: Array([
				Label(text: testCoord:statusText(), muted: true) as Node
			])
		);

		suiteTableRef: TableView(
			columns: Array(['Status', 'Suite', 'Pass', 'Fail', 'Note']),
			colWidthsPt: Array([124.0, 260.0, 48.0, 48.0, 68.0]),
			rowsEmitter: testCoord:suiteRows(),
			sortable: true,
			flexCol: 1,
			emptyText: 'No test suites run yet.',
			minWidthPt: 240.0,
			onSelect: testCoord:selectSuiteAt,
			onDoubleClick: testCoord:openSuiteAt
		);

		bag:track(
			slot: 'compileProg',
			emitter: testCoord:compileProgress(),
			collector: testCoord:compileProgress():collect(onEmit: local Function([Float] is next){
				latestProgs: next;
				syncStatusWidgets();
			})
		);
		bag:track(
			slot: 'compilingFlags',
			emitter: testCoord:compilingFlags(),
			collector: testCoord:compilingFlags():collect(onEmit: local Function([Boolean] is next){
				latestCompFlags: next;
				syncStatusWidgets();
			})
		);

		local Node is detailsPane: Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([
				TableView(
					columns: Array(['Result', 'Test Case', 'Details']),
					colWidthsPt: Array([56.0, 210.0, 220.0]),
					rowsEmitter: testCoord:selectedCaseRows(),
					maxCellLines: 4,
					sortable: false,
					flexCol: 2,
					emptyText: 'Select a completed suite to inspect test cases.',
					minWidthPt: 200.0
				) as Node,
				Column(
					visible: testCoord:hasSelectedOutput(),
					crossAlign: Align:STRETCH,
					children: Array([
						ScrollView(
							child: Padding(
								all: 6.0,
								child: Label(text: testCoord:selectedOutputText(), wrap: true) as Node
							) as Node
						) as Node
					])
				) as Node
			])
		) as Node;

		local Node is splitBody: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 240.0, flex: true, child: suiteTableRef as Node),
				GridFlexPanel(sizePt: 340.0, minSizePt: 180.0, maxSizePt: 680.0, flex: false, child: detailsPane)
			])
		) as Node;

		local Bar is progressFooter: (
			drawTopBorder: true,
			drawBottomBorder: false,
			leftWidgets: Array([
				Label(text: testCoord:statusText(), muted: true) as Node
			]),
			rightWidgets: Array([
				ProgressBar(value: testCoord:progress(), showPercent: true, minWidthPt: 200.0) as Node
			])
		);

		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true, false]),
			children: Array([
				headerBar as Node,
				splitBody,
				progressFooter as Node
			])
		) as Node;
	}
}
