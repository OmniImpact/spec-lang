#! Package specifide:view:tools
#! Dockable `Lint` [SuitView] showing filterable `speclint` diagnostics, multi-facet
#! rule/file dropdowns, and an inline before/after auto-fix diff preview.

## Pure declarative CIMV [SuitView] rendering background Spec Lint analysis results.
Class of SuitView is LintView{
	replace [String] is namespace: ['specifide', 'view', 'tools'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'signal', [BoolEmitter, SignalBag, TextEmitter]],
		['base', 'struct', Array],
		['base', 'text', TextEdit],
		['base', 'scrap', Bar],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Align, Column, GridFlexH, GridFlexPanel, GridFlexV, Node, Padding]],
		['base', 'stitch', [Button, Label, ScrollView, SuitView]],
		['base', 'wardrobe', [CodeEditorView, TableView]],
		['specifide', 'coordinator', 'interfaces', ILintCoordinator],
		['specifide', 'model', [LintFilterMode, LintFixPreview]],
		['specifide', 'view', 'shared', MultiCheckDropdown]
	];

	ILintCoordinator is lintCoord;
	local SignalBag is bag: ();
	local MultiCheckDropdown is ruleDrop: ();
	local MultiCheckDropdown is fileDrop: ();
	local Label is fixTitleLbl: ();
	local TextEmitter is beforeTextEm: (initial: '');
	local TextEmitter is afterTextEm: (initial: '');
	local TextEmitter is fixPathEm: (initial: '');
	local CodeEditorView is beforeViewer: ();
	local CodeEditorView is afterViewer: ();

	## Initializes [LintView] with hoisted [lintCoord].
	replace Function is init(ILintCoordinator is lintCoord){
		:lintCoord: lintCoord;
	}

	replace Function is onDestroy(){
		bag:clear();
	}

	local Function of Color is kindColor(Theme is th, String is kind){
		if { kind == 'remove' } then { return th:tints:negative:baseColorA(); }
		if { kind == 'add' } then { return th:tints:positive:baseColorA(); }
		return th:tints:neutral:baseColorA();
	}

	local Function is applyDiffHighlights(
		CodeEditorView is viewer,
		Int is chStart,
		Int is chEnd,
		String is lineKind,
		Array of TextEdit is spans,
		Array of String is spanKinds
	){
		viewer:clearGutterLineBackgrounds();
		viewer:clearGutterBars();
		viewer:clearLineBackgrounds();
		viewer:clearInlineHighlights();
		local Theme is th: viewer:activeTheme;
		if { chStart >= 0 && chEnd >= chStart && lineKind != '' } then {
			local Color is lineTint: kindColor(th: th, kind: lineKind);
			viewer:addLineBackground(startLine: chStart, endLine: chEnd, color: lineTint:withAlpha(a: 0.45));
		}
		times spans:length() { (Int is si)
			local TextEdit is sp: spans:get(index: si);
			local String is sk: spanKinds:get(index: si, default: lineKind);
			local Color is spTint: kindColor(th: th, kind: sk);
			viewer:addInlineHighlight(
				startLine: sp:startLine,
				startCol: sp:startCol,
				endLine: sp:endLine,
				endCol: sp:endCol,
				color: spTint:withAlpha(a: 0.85)
			);
		}
	}

	local Function is wireSyncedScroll(ScrollView is leftScroll, ScrollView is rightScroll){
		local Boolean is syncing: false;
		local Function is syncByPct: local Function(ScrollView is src, ScrollView is dst, Int is sx, Int is sy){
			if { syncing } then { return; }
			syncing: true;
			local Int is sMaxX: src:maxScrollX();
			local Int is sMaxY: src:maxScrollY();
			local Int is dMaxX: dst:maxScrollX();
			local Int is dMaxY: dst:maxScrollY();
			local Int is tx: if({ sMaxX > 0 && dMaxX > 0 }, { (((sx as Float) / (sMaxX as Float)) * (dMaxX as Float) + 0.5) as Int }, { 0 });
			local Int is ty: if({ sMaxY > 0 && dMaxY > 0 }, { (((sy as Float) / (sMaxY as Float)) * (dMaxY as Float) + 0.5) as Int }, { 0 });
			dst:scrollTo(x: tx, y: ty, animate: false);
			syncing: false;
		};
		leftScroll:setOnScroll(action: local Function(Int is sx, Int is sy){
			syncByPct(src: leftScroll, dst: rightScroll, sx: sx, sy: sy);
		});
		rightScroll:setOnScroll(action: local Function(Int is sx, Int is sy){
			syncByPct(src: rightScroll, dst: leftScroll, sx: sx, sy: sy);
		});
	}

	local Function is syncFixPreview(){
		local LintFixPreview is p: lintCoord:currentFixPreview();
		fixTitleLbl:setText(next: if({ p:title != '' }, { "Fix: {{p:title}}" }, { 'Auto-Fix Preview' }));
		fixPathEm:emit(value: p:filePath);
		beforeTextEm:emit(value: p:beforeText);
		afterTextEm:emit(value: p:afterText);
		applyDiffHighlights(
			viewer: beforeViewer,
			chStart: p:beforeChangeStart,
			chEnd: p:beforeChangeEnd,
			lineKind: p:beforeLineKind,
			spans: p:beforeInlineSpans,
			spanKinds: p:beforeSpanKinds
		);
		applyDiffHighlights(
			viewer: afterViewer,
			chStart: p:afterChangeStart,
			chEnd: p:afterChangeEnd,
			lineKind: p:afterLineKind,
			spans: p:afterInlineSpans,
			spanKinds: p:afterSpanKinds
		);
	}

	local Function of Node is buildFixPane(){
		fixTitleLbl: Label(text: 'Auto-Fix Preview', bold: true);
		beforeViewer: CodeEditorView(
			text: beforeTextEm,
			filePath: fixPathEm,
			lineNumbers: BoolEmitter(initial: false),
			monospace: BoolEmitter(initial: true),
			readOnly: BoolEmitter(initial: true),
			lineHeightMultiplier: 1.04
		);
		afterViewer: CodeEditorView(
			text: afterTextEm,
			filePath: fixPathEm,
			lineNumbers: BoolEmitter(initial: false),
			monospace: BoolEmitter(initial: true),
			readOnly: BoolEmitter(initial: true),
			lineHeightMultiplier: 1.04
		);
		local ScrollView is beforeScroll: (child: beforeViewer, horizontal: true, compact: true);
		local ScrollView is afterScroll: (child: afterViewer, horizontal: true, compact: true);
		wireSyncedScroll(leftScroll: beforeScroll, rightScroll: afterScroll);

		local Bar is fixBar: (
			drawTopBorder: true,
			drawBottomBorder: true,
			leftWidgets: Array([fixTitleLbl as Node]),
			rightWidgets: Array([
				Button(
					label: 'Apply Fix',
					compact: true,
					tooltip: 'Apply this fix to disk and re-lint the file',
					onClick: lintCoord:applySelectedFix
				) as Node,
				Button(
					label: 'Dismiss',
					compact: true,
					tooltip: 'Hide the fix preview',
					onClick: lintCoord:dismissFixPreview
				) as Node
			])
		);

		local Node is diffRow: GridFlexH(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 140.0, flex: true, child: Column(
					gapPt: 2.0,
					crossAlign: Align:STRETCH,
					flexFlags: Array([false, true]),
					children: Array([
						Padding(left: 6.0, top: 2.0, child: Label(text: 'Before', muted: true) as Node) as Node,
						beforeScroll as Node
					])
				) as Node),
				GridFlexPanel(minSizePt: 140.0, flex: true, child: Column(
					gapPt: 2.0,
					crossAlign: Align:STRETCH,
					flexFlags: Array([false, true]),
					children: Array([
						Padding(left: 6.0, top: 2.0, child: Label(text: 'After', muted: true) as Node) as Node,
						afterScroll as Node
					])
				) as Node)
			])
		) as Node;

		return Column(
			visible: lintCoord:hasFixPreview(),
			gapPt: 0.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([fixBar as Node, diffRow])
		) as Node;
	}

	replace Function of Node is onCreate(){
		ruleDrop: MultiCheckDropdown(
			allLabel: 'All Rules',
			compact: true,
			onChange: local Function(){
				lintCoord:setRuleFilterMask(mask: ruleDrop:checkedItemMask());
			}
		);
		fileDrop: MultiCheckDropdown(
			allLabel: 'All Files',
			compact: true,
			onChange: local Function(){
				lintCoord:setFileFilterMask(mask: fileDrop:checkedItemMask());
			}
		);

		local Bar is headerBar: (
			drawTopBorder: false,
			drawBottomBorder: true,
			leftWidgets: Array([
				Button(
					label: 'Run Lint',
					compact: true,
					tooltip: 'Run speclint across the active project',
					onClick: lintCoord:runLint
				) as Node,
				Button(
					label: 'Clear',
					compact: true,
					tooltip: 'Clear lint results',
					onClick: lintCoord:clearResults
				) as Node,
				Button(
					label: 'All',
					compact: true,
					selected: lintCoord:filterAllSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:ALL); }
				) as Node,
				Button(
					label: 'Warnings',
					compact: true,
					selected: lintCoord:filterWarnSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:WARNINGS); }
				) as Node,
				Button(
					label: 'Notices',
					compact: true,
					selected: lintCoord:filterNoticeSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:NOTICES); }
				) as Node,
				Button(
					label: 'Errors',
					compact: true,
					selected: lintCoord:filterErrorSelected(),
					onClick: local Function(){ lintCoord:setFilterMode(mode: LintFilterMode:ERRORS); }
				) as Node,
				ruleDrop as Node,
				fileDrop as Node
			]),
			rightWidgets: Array([
				Label(text: lintCoord:statusText(), muted: true) as Node
			])
		);

		local Node is grid: TableView(
			columns: Array(['Severity', 'Rule', 'Location', 'Message']),
			colWidthsPt: Array([76.0, 150.0, 220.0, 320.0]),
			rowsEmitter: lintCoord:issueRows(),
			sortable: true,
			flexCol: 3,
			emptyText: 'No lint issues.',
			onSelect: lintCoord:selectIssueAt,
			onDoubleClick: lintCoord:openIssueAt
		) as Node;

		local Node is body: GridFlexV(
			spacingPt: 4.0,
			movable: true,
			panels: Array([
				GridFlexPanel(minSizePt: 100.0, flex: true, child: grid),
				GridFlexPanel(sizePt: 150.0, minSizePt: 90.0, maxSizePt: 360.0, flex: false, child: buildFixPane())
			])
		) as Node;

		bag:track(
			slot: 'ruleOptions',
			emitter: lintCoord:ruleOptions(),
			collector: lintCoord:ruleOptions():collect(onEmit: local Function([String] is next){
				local Array of String is arr: Array();
				times next:length() { (Int is i) arr:add(item: next:get(index: i)); }
				ruleDrop:setItems(items: arr);
			})
		);
		bag:track(
			slot: 'fileOptions',
			emitter: lintCoord:fileOptions(),
			collector: lintCoord:fileOptions():collect(onEmit: local Function([String] is next){
				local Array of String is arr: Array();
				times next:length() { (Int is i) arr:add(item: next:get(index: i)); }
				fileDrop:setItems(items: arr);
			})
		);
		bag:track(
			slot: 'fixPreviewRev',
			emitter: lintCoord:fixPreviewRevision(),
			collector: lintCoord:fixPreviewRevision():collect(onEmit: local Function(Int is _rev){
				syncFixPreview();
			})
		);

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
