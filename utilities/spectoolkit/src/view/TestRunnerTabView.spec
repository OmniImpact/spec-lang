#! Package spectoolkit:view
#! Pure CIMV view for the SpecUnit Test Runner tab with per-suite progress bars,
#! pass/fail row tinting, overall progress + Run/Stop bar, and a right-side
#! pre-expanded Accordion output panel backed by [TestRunnerCoordinator].

Class of SuitView is TestRunnerTabView{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', SuitApp],
		['base', 'suit', 'layout', [Align, Column, GridFlexH, GridFlexPanel, Node, Padding, Row]],
		['base', 'scrap', [Accordion, Button, Label, Panel, ProgressBar, ScrollView]],
		['base', 'wardrobe', TableView],
		['base', 'tooling', 'unit', [SpecUnitCaseResult, SpecUnitSuiteOutcome, SpecUnitSuiteWork]],
		['spectoolkit', 'model', [SuiteDocSummary, UnitProgressEvent, UnitProgressKind]],
		['spectoolkit', 'util', BrowserStrings],
		['spectoolkit', 'coordinator', [BrowserCoordinator, TestRunnerCoordinator]],
		['spectoolkit', 'view', BrowserWorkers]
	];

	local Button is activeRunStopBtn: ();

	local Function of Column is buildOutputPanel(
		Label is outputTitleLbl,
		Label is classDocLbl,
		ScrollView is outputScroll,
		GridFlexH is splitPane,
		SuitApp is app
	){
		local Button is closeOutBtn: (
			label: BrowserStrings:BTN_CLOSE_GLYPH,
			compact: true,
			padXPt: 6.0,
			padYPt: 1.0,
			onClick: {
				splitPane:setPanelVisible(index: 1, visible: false);
				splitPane:onArrange(bounds: splitPane:bounds);
				app:requestUiRedraw();
			}
		);
		local Row is outHeaderRow: (
			gapPt: 6.0,
			crossAlign: Align:START,
			flexFlags: Array([true, false]),
			children: Array([outputTitleLbl as Node, closeOutBtn as Node])
		);
		local Panel is headerPanel: (
			child: Column(
				gapPt: 4.0,
				crossAlign: Align:STRETCH,
				children: Array([outHeaderRow as Node, classDocLbl as Node])
			),
			paddingPt: 8.0
		);
		local Panel is resultsPanel: (
			child: outputScroll,
			paddingPt: 6.0
		);
		return Column(
			gapPt: 6.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([headerPanel as Node, resultsPanel as Node])
		);
	}

	local Function is showSuiteOutput(
		Int is idx,
		TestRunnerCoordinator is runnerVm,
		BrowserCoordinator is vm,
		Label is outputTitleLbl,
		Label is classDocLbl,
		Column is accordionCol,
		GridFlexH is splitPane,
		ScrollView is outputScroll,
		SuitApp is app
	){
		if { !runnerVm:isCompleted(idx: idx) } then { return; }
		local SpecUnitSuiteOutcome is out: runnerVm:outcomeAt(idx: idx);
		outputTitleLbl:setText(next: out:path);

		local SuiteDocSummary is docs: runnerVm:loadSuiteDocs(suitePath: out:path);
		classDocLbl:setText(next: docs:classDoc);
		classDocLbl:visible: docs:classDoc != '';

		local Array of Node is accNodes: Array();
		local Int is ci: 0;
		while { ci < out:cases:length() } {
			local SpecUnitCaseResult is cr: out:cases:get(index: ci);
			local String is msgText: runnerVm:caseBodyText(cr: cr);
			local String is mName: runnerVm:extractMethodName(caseName: cr:name);
			local String is tDoc: docs:methodDocs:get(key: mName, default: '');
			local Node is bodyNode: if({ tDoc != '' }, {
				Column(
					gapPt: 4.0,
					crossAlign: Align:STRETCH,
					children: Array([
						Label(text: tDoc, muted: true, wrap: true) as Node,
						Label(text: msgText, wrap: true) as Node
					])
				) as Node
			}, {
				Label(text: msgText, wrap: true) as Node
			});
			local Accordion is acc: (
				title: cr:name,
				expanded: true,
				child: bodyNode
			);
			acc:headerTintKind: runnerVm:tintKindFor(passed: cr:passed);
			accNodes:add(item: acc as Node);
			ci: ci + 1;
		}
		accordionCol:setChildren(children: accNodes);
		accordionCol:applyTheme(theme: vm:theme);
		accordionCol:markLayoutDirty();
		splitPane:setPanelVisible(index: 1, visible: true);
		splitPane:onArrange(bounds: splitPane:bounds);
		outputScroll:scrollTo(x: 0, y: 0, animate: false);
		app:requestUiRedraw();
	}

	local Function is handleRunStopClick(
		String is rootDir,
		Array of SpecUnitSuiteWork is suites,
		TestRunnerCoordinator is runnerVm,
		BrowserCoordinator is vm,
		BrowserWorkers is workers,
		SuitApp is app,
		Array of ProgressBar is suiteBars,
		Array of Array of String is tableRows,
		TableView is grid,
		ProgressBar is overallBar,
		GridFlexH is splitPane,
		Button is runStopBtn
	){
		if { vm:unitRunning:current() } then {
			workers:cancelUnitRun();
			app:requestUiRedraw();
			return;
		}
		if { suites:length() == 0 } then { return; }
		runnerVm:resetForRun();
		local Int is ri: 0;
		while { ri < suites:length() } {
			suiteBars:get(index: ri):setIndeterminate(next: false);
			suiteBars:get(index: ri):setValue(next: 0.0);
			tableRows:get(index: ri):set(index: 2, item: BrowserStrings:UNIT_STATE_PENDING);
			grid:setRowMuted(row: ri, muted: true);
			grid:setRowTintKind(row: ri, tintKind: BrowserStrings:TINT_NEUTRAL);
			ri: ri + 1;
		}
		overallBar:setValue(next: 0.0);
		splitPane:setPanelVisible(index: 1, visible: false);
		splitPane:onArrange(bounds: splitPane:bounds);
		vm:unitHasRun: true;
		vm:unitRunning:emit(value: true);
		runStopBtn:label: BrowserStrings:UNIT_BTN_STOP;
		runStopBtn:markLayoutDirty();
		workers:requestUnitRun(rootDir: rootDir, suites: suites);
		app:requestUiRedraw();
	}

	local Function is handleUnitProgress(
		UnitProgressEvent is ev,
		Array of SpecUnitSuiteWork is suites,
		TestRunnerCoordinator is runnerVm,
		SuitApp is app,
		Array of ProgressBar is suiteBars,
		Array of Array of String is tableRows,
		TableView is grid,
		ProgressBar is overallBar,
		Button is runStopBtn
	){
		local Int is sIdx: ev:suiteIdx;
		local Boolean is validIdx: sIdx >= 0 && sIdx < suiteBars:length();
		if { ev:kind == UnitProgressKind:COMPILING && validIdx } then {
			suiteBars:get(index: sIdx):setIndeterminate(next: true);
			tableRows:get(index: sIdx):set(index: 2, item: BrowserStrings:UNIT_STATE_COMPILING);
			grid:markLayoutDirty();
			app:requestUiRedraw();
			return;
		}
		if { ev:kind == UnitProgressKind:RUNNING && validIdx } then {
			local ProgressBar is sb: suiteBars:get(index: sIdx);
			sb:setIndeterminate(next: false);
			sb:setValue(next: runnerVm:suiteProgressFraction(done: ev:done, total: ev:total));
			tableRows:get(index: sIdx):set(index: 2, item: BrowserStrings:formatSuiteRunning(
				done: ev:done,
				total: ev:total,
				passed: ev:passed,
				failed: ev:failed
			));
			grid:markLayoutDirty();
			app:requestUiRedraw();
			return;
		}
		if { ev:kind == UnitProgressKind:COMPLETED && validIdx } then {
			local ProgressBar is sb: suiteBars:get(index: sIdx);
			sb:setIndeterminate(next: false);
			sb:setValue(next: 1.0);
			local SpecUnitSuiteOutcome is out: ev:outcome;
			local Float is overallFrac: runnerVm:recordOutcome(idx: sIdx, outcome: out);
			tableRows:get(index: sIdx):set(index: 2, item: BrowserStrings:formatSuiteDone(
				passed: out:testsPassed,
				failed: out:testsFailed
			));
			grid:setRowMuted(row: sIdx, muted: false);
			grid:setRowTintKind(row: sIdx, tintKind: runnerVm:tintKindFor(passed: out:passed));
			overallBar:setValue(next: overallFrac);
			grid:markLayoutDirty();
			app:requestUiRedraw();
			return;
		}
		if { ev:kind == UnitProgressKind:FINISHED } then {
			local Int is ri: 0;
			while { ri < suites:length() } {
				if { !runnerVm:isCompleted(idx: ri) } then {
					suiteBars:get(index: ri):setIndeterminate(next: false);
					suiteBars:get(index: ri):setValue(next: 0.0);
					local String is curStatus: tableRows:get(index: ri):get(index: 2, default: '');
					if { curStatus != BrowserStrings:UNIT_STATE_PENDING } then {
						tableRows:get(index: ri):set(index: 2, item: BrowserStrings:UNIT_STATE_STOPPED);
					}
				}
				ri: ri + 1;
			}
			grid:markLayoutDirty();
			runStopBtn:label: BrowserStrings:UNIT_BTN_RUN;
			runStopBtn:markLayoutDirty();
			app:requestUiRedraw();
		}
	}

	## Builds the [TestRunnerTabView] for [suites] under [rootDir], bound to [vm], [workers], and [app].
	Function of Node is build(
		String is rootDir,
		Array of SpecUnitSuiteWork is suites,
		BrowserCoordinator is vm,
		BrowserWorkers is workers,
		SuitApp is app
	){
		local TestRunnerCoordinator is runnerVm: (rootDir: rootDir, suites: suites);
		local Array of Array of String is tableRows: runnerVm:initialTableRows();
		local Array of ProgressBar is suiteBars: Array();
		times suites:length() { (Int is _si)
			suiteBars:add(item: ProgressBar(value: 0.0, indeterminate: false, minWidthPt: 80.0, heightPt: 10.0));
		}

		local Label is outputTitleLbl: (text: BrowserStrings:UNIT_OUTPUT_PLACEHOLDER, bold: true, wrap: true);
		local Label is classDocLbl: (text: '', muted: true, wrap: true);
		classDocLbl:visible: false;
		local Column is accordionCol: (gapPt: 6.0, crossAlign: Align:STRETCH);
		local ScrollView is outputScroll: (
			child: accordionCol,
			compact: true,
			showEndCaps: true,
			showJumpButtons: false
		);

		local GridFlexH is splitPane: (spacingPt: 6.0, movable: true);
		local Column is outputPanel: buildOutputPanel(
			outputTitleLbl: outputTitleLbl,
			classDocLbl: classDocLbl,
			outputScroll: outputScroll,
			splitPane: splitPane,
			app: app
		);

		local TableView is grid: (
			columns: Array([BrowserStrings:UNIT_COL_SUITE, BrowserStrings:UNIT_COL_PROGRESS, BrowserStrings:UNIT_COL_RESULTS]),
			colWidthsPt: Array([240.0, 140.0, 180.0]),
			rows: tableRows,
			flexCol: 0,
			sortable: false,
			emptyText: BrowserStrings:UNIT_NO_TESTS,
			onSelect: local Function(Int is idx){
				showSuiteOutput(
					idx: idx,
					runnerVm: runnerVm,
					vm: vm,
					outputTitleLbl: outputTitleLbl,
					classDocLbl: classDocLbl,
					accordionCol: accordionCol,
					splitPane: splitPane,
					outputScroll: outputScroll,
					app: app
				);
			}
		);

		times suiteBars:length() { (Int is i)
			grid:setCellWidget(row: i, col: 1, widget: Padding(left: 4.0, right: 4.0, top: 3.0, bottom: 3.0, child: suiteBars:get(index: i)));
			grid:setRowMuted(row: i, muted: true);
		}
		splitPane:setPanels(newPanels: Array([
			GridFlexPanel(child: grid, minSizePt: 260.0, flex: true),
			GridFlexPanel(child: outputPanel, minSizePt: 240.0, flex: true, visible: false)
		]));

		local ProgressBar is overallBar: (value: 0.0, showPercent: true, minWidthPt: 160.0, heightPt: 16.0);
		local Button is runStopBtn: (label: BrowserStrings:UNIT_BTN_RUN, compact: false, padXPt: 14.0);
		activeRunStopBtn: runStopBtn;
		runStopBtn:onClick: {
			handleRunStopClick(
				rootDir: rootDir,
				suites: suites,
				runnerVm: runnerVm,
				vm: vm,
				workers: workers,
				app: app,
				suiteBars: suiteBars,
				tableRows: tableRows,
				grid: grid,
				overallBar: overallBar,
				splitPane: splitPane,
				runStopBtn: activeRunStopBtn
			);
		};
		workers:onUnitProgress: local Function(UnitProgressEvent is ev){
			handleUnitProgress(
				ev: ev,
				suites: suites,
				runnerVm: runnerVm,
				app: app,
				suiteBars: suiteBars,
				tableRows: tableRows,
				grid: grid,
				overallBar: overallBar,
				runStopBtn: runStopBtn
			);
		};

		local Row is bottomControls: (
			gapPt: 8.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([true, false]),
			children: Array([overallBar as Node, runStopBtn as Node])
		);
		local Column is col: (
			gapPt: 8.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, false]),
			children: Array([splitPane as Node, bottomControls as Node])
		);
		col:setPaddingPt(all: 8.0);
		if { vm:unitAutoRunPending && suites:length() > 0 && !vm:unitRunning:current() } then {
			vm:unitAutoRunPending: false;
			local Function is triggerRun: runStopBtn:onClick;
			triggerRun();
		}
		return col as Node;
	}
}
