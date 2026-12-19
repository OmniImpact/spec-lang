#! Package specifide:view:tools
#! Dockable/main-area `Tests` [SuitView] showing live circular compile progress, suite results, and output.

## Pure declarative CIMV [SuitView] rendering background SpecUnit test execution.
Class of SuitView is TestsView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'struct', Array],
		['base', 'scrap', [Accordion, Bar, Spinner]],
		['base', 'suit', 'layout', [Align, Column, GridFlexH, GridFlexPanel, Node, Padding, Row]],
		['base', 'stitch', [Button, Label, ProgressBar, ScrollView, SuitView]],
		['base', 'wardrobe', TableView],
		['specifide', 'coordinator', 'interfaces', ITestCoordinator],
		['specifide', 'model', TestCaseDetail]
	];

	ITestCoordinator is testCoord;
	local SignalBag is bag: ();
	local TableView is suiteTableRef: ();
	local Column is accordionCol: ();
	local ScrollView is casesScroll: ();
	local Label is emptyCasesLbl: ();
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

	local Function is syncCaseAccordions(){
		local Array of TestCaseDetail is details: testCoord:selectedCaseDetails();
		local Array of Node is accNodes: Array();
		times details:length() { (Int is ci)
			local TestCaseDetail is d: details:get(index: ci);
			local Node is bodyNode: if({ d:doc != '' }, {
				Column(
					gapPt: 4.0,
					crossAlign: Align:STRETCH,
					children: Array([
						Label(text: d:doc, muted: true, wrap: true) as Node,
						Label(text: d:output, wrap: true) as Node
					])
				) as Node
			}, {
				Label(text: d:output, wrap: true) as Node
			});
			local Accordion is acc: (
				title: d:name,
				expanded: true,
				child: bodyNode
			);
			acc:headerTintKind: if({ d:passed }, { 1 }, { -1 });
			accNodes:add(item: acc as Node);
		}
		emptyCasesLbl:visible: details:length() == 0;
		accordionCol:setChildren(children: accNodes);
		accordionCol:markLayoutDirty();
		casesScroll:scrollTo(x: 0, y: 0, animate: false);
	}

	local Function of Node is buildDetailsPane(){
		accordionCol: Column(gapPt: 6.0, crossAlign: Align:STRETCH);
		emptyCasesLbl: Label(text: 'Select a completed suite to inspect test cases.', muted: true, wrap: true);
		casesScroll: ScrollView(
			child: Padding(
				all: 6.0,
				child: Column(
					gapPt: 6.0,
					crossAlign: Align:STRETCH,
					children: Array([
						Label(text: testCoord:selectedSuiteDoc(), muted: true, wrap: true) as Node,
						emptyCasesLbl as Node,
						accordionCol as Node
					])
				) as Node
			) as Node
		);
		return Column(
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([
				casesScroll as Node,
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

		local Node is detailsPane: buildDetailsPane();
		bag:track(
			slot: 'caseDetailsRev',
			emitter: testCoord:caseDetailsRevision(),
			collector: testCoord:caseDetailsRevision():collect(onEmit: local Function(Int is _rev){
				syncCaseAccordions();
			})
		);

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
