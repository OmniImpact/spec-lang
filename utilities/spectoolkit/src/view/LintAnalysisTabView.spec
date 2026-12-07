#! Package spectoolkit:view
#! Pure MVVM view for the Spec Lint Analysis tab backed by [LintAnalysisViewModel].

Class of SuitView is LintAnalysisTabView{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', [Color, SolidFill]],
		['base', 'suit', Theme],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [CodeEditorView, TableView]],
		['base', 'tooling', 'lint', LintReport],
		['spectoolkit', 'util', BrowserStrings],
		['spectoolkit', 'viewmodel', LintAnalysisViewModel],
		['spectoolkit', 'view', MultiCheckDropdown]
	];

	## Builds the [LintAnalysisTabView] for [report].
	Function of Node is build(LintReport is report){
		local LintAnalysisViewModel is lintVm: LintAnalysisViewModel(report: report);

		local CodeEditorView is codeViewer: CodeEditorView(
			text: lintVm:codeText,
			filePath: lintVm:codeFilePath,
			lineNumbers: BoolEmitter(initial: true),
			monospace: BoolEmitter(initial: true),
			readOnly: BoolEmitter(initial: true),
			lineHeightMultiplier: 1.04
		);
		local ScrollView is codeScroll: ScrollView(
			child: codeViewer,
			horizontal: true,
			compact: true
		);
		local Panel is codePanel: Panel(
			child: codeScroll,
			paddingPt: 1.0
		);

		local CodeEditorView is beforeViewer: CodeEditorView(
			text: lintVm:fixBeforeText,
			filePath: lintVm:codeFilePath,
			lineNumbers: BoolEmitter(initial: false),
			monospace: BoolEmitter(initial: true),
			readOnly: BoolEmitter(initial: true),
			lineHeightMultiplier: 1.04
		);
		local CodeEditorView is afterViewer: CodeEditorView(
			text: lintVm:fixAfterText,
			filePath: lintVm:codeFilePath,
			lineNumbers: BoolEmitter(initial: false),
			monospace: BoolEmitter(initial: true),
			readOnly: BoolEmitter(initial: true),
			lineHeightMultiplier: 1.04
		);
		local ScrollView is beforeScroll: ScrollView(
			child: beforeViewer,
			horizontal: true,
			compact: true
		);
		local ScrollView is afterScroll: ScrollView(
			child: afterViewer,
			horizontal: true,
			compact: true
		);

		local Boolean is syncingFixScroll: false;
		local Function is syncScrollByPct: local Function(ScrollView is src, ScrollView is dst, Int is sx, Int is sy){
			if { syncingFixScroll } then { return; }
			syncingFixScroll: true;
			local Int is srcMaxX: src:maxScrollX();
			local Int is srcMaxY: src:maxScrollY();
			local Int is dstMaxX: dst:maxScrollX();
			local Int is dstMaxY: dst:maxScrollY();
			local Int is tx: if({ srcMaxX > 0 && dstMaxX > 0 }, { (((sx as Float) / (srcMaxX as Float)) * (dstMaxX as Float) + 0.5) as Int }, { 0 });
			local Int is ty: if({ srcMaxY > 0 && dstMaxY > 0 }, { (((sy as Float) / (srcMaxY as Float)) * (dstMaxY as Float) + 0.5) as Int }, { 0 });
			dst:scrollTo(x: tx, y: ty, animate: false);
			syncingFixScroll: false;
		};
		beforeScroll:setOnScroll(action: local Function(Int is sx, Int is sy){
			syncScrollByPct(src: beforeScroll, dst: afterScroll, sx: sx, sy: sy);
		});
		afterScroll:setOnScroll(action: local Function(Int is sx, Int is sy){
			syncScrollByPct(src: afterScroll, dst: beforeScroll, sx: sx, sy: sy);
		});

		local Function is kindColor: local Function of Color(Theme is th, String is kind){
			if { kind == 'remove' } then { return th:tints:negative:baseColorA(); }
			if { kind == 'add' } then { return th:tints:positive:baseColorA(); }
			return th:tints:neutral:baseColorA();
		};

		local Function is applyDiffHighlights: local Function(CodeEditorView is viewer, Int is chStart, Int is chEnd, String is lineKind, Array of TextEdit is spans, Array of String is spanKinds){
			viewer:clearGutterLineBackgrounds();
			viewer:clearGutterBars();
			viewer:clearLineBackgrounds();
			viewer:clearInlineHighlights();
			local Theme is th: viewer:activeTheme;
			if { chStart >= 0 && chEnd >= chStart && lineKind != '' } then {
				local Color is lineTint: kindColor(th: th, kind: lineKind);
				viewer:addLineBackground(startLine: chStart, endLine: chEnd, color: lineTint:withAlpha(a: 0.45));
			}
			local Int is si: 0;
			while { si < spans:length() } {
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
				si++;
			}
		};

		local GridFlexV is rightColumn: GridFlexV(
			spacingPt: 6.0,
			movable: true
		);
		local GridFlexH is splitPane: GridFlexH(
			spacingPt: 6.0,
			movable: true
		);

		local TableView is grid: TableView(
			columns: Array([
				BrowserStrings:LINT_COL_SEVERITY,
				BrowserStrings:LINT_COL_RULE,
				BrowserStrings:LINT_COL_FILE,
				BrowserStrings:LINT_COL_LINE,
				BrowserStrings:LINT_COL_MESSAGE
			]),
			colWidthsPt: Array([64.0, 130.0, 150.0, 48.0, 160.0]),
			rows: lintVm:tableRows,
			flexCol: 4,
			maxCellLines: 1,
			sortable: false,
			emptyText: BrowserStrings:LINT_CLEAN_MSG,
			onSelect: local Function(Int is idx){
				local Int is lineNum: lintVm:selectRow(idx: idx);
				if { lineNum <= 0 } then { return; }
				splitPane:setPanelVisible(index: 1, visible: true);
				rightColumn:setPanelVisible(index: 1, visible: lintVm:hasActiveFix());
				splitPane:onArrange(bounds: splitPane:bounds);
				rightColumn:onArrange(bounds: rightColumn:bounds);
				codeScroll:onArrange(bounds: codeScroll:bounds);
				beforeScroll:scrollTo(x: 0, y: 0, animate: false);
				afterScroll:scrollTo(x: 0, y: 0, animate: false);
				if { lintVm:hasActiveFix() } then {
					applyDiffHighlights(
						viewer: beforeViewer,
						chStart: lintVm:fixBeforeChangeStart,
						chEnd: lintVm:fixBeforeChangeEnd,
						lineKind: lintVm:fixBeforeLineKind,
						spans: lintVm:fixBeforeInlineSpans,
						spanKinds: lintVm:fixBeforeSpanKinds
					);
					applyDiffHighlights(
						viewer: afterViewer,
						chStart: lintVm:fixAfterChangeStart,
						chEnd: lintVm:fixAfterChangeEnd,
						lineKind: lintVm:fixAfterLineKind,
						spans: lintVm:fixAfterInlineSpans,
						spanKinds: lintVm:fixAfterSpanKinds
					);
				} else {
					beforeViewer:clearGutterLineBackgrounds();
					beforeViewer:clearGutterBars();
					beforeViewer:clearLineBackgrounds();
					beforeViewer:clearInlineHighlights();
					afterViewer:clearGutterLineBackgrounds();
					afterViewer:clearGutterBars();
					afterViewer:clearLineBackgrounds();
					afterViewer:clearInlineHighlights();
				}
				codeViewer:clearGutterLineBackgrounds();
				codeViewer:clearGutterBars();
				codeViewer:clearLineBackgrounds();
				local Int is zeroLine: lineNum - 1;
				codeViewer:hasSelection: false;
				local Theme is topTh: codeViewer:activeTheme;
				local Color is topNeg: topTh:tints:negative:baseColorA();
				codeViewer:addLineBackground(
					startLine: zeroLine,
					endLine: zeroLine,
					color: topNeg:withAlpha(a: 0.45)
				);
				codeViewer:addGutterLineBackground(
					startLine: zeroLine,
					endLine: zeroLine,
					fill: SolidFill(colorA: topNeg:withAlpha(a: 0.55))
				);
				codeViewer:addGutterBar(
					startLine: zeroLine,
					endLine: zeroLine,
					fill: SolidFill(colorA: topNeg),
					widthPt: 3.0
				);
				local Int is lineCount: codeViewer:rawLines:length();
				local Int is lineH: if({ lineCount > 0 && codeViewer:bounds:height > 0 }, { codeViewer:bounds:height / lineCount }, { 18 });
				if { lineH < 12 } then { lineH: 18; }
				local Int is viewH: codeScroll:bounds:height;
				local Int is targetY: (zeroLine * lineH) - (viewH / 3);
				if { targetY < 0 } then { targetY: 0; }
				codeScroll:scrollTo(x: 0, y: targetY, animate: false);
			}
		);

		local Column is beforeCol: Column(
			gapPt: 2.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				Label(text: BrowserStrings:LINT_FIX_BEFORE, muted: true, bold: true) as Node,
				Panel(child: beforeScroll, paddingPt: 1.0) as Node
			])
		);
		local Column is afterCol: Column(
			gapPt: 2.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true]),
			children: Array([
				Label(text: BrowserStrings:LINT_FIX_AFTER, muted: true, bold: true) as Node,
				Panel(child: afterScroll, paddingPt: 1.0) as Node
			])
		);
		local Row is diffRow: Row(
			gapPt: 6.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([true, true]),
			children: Array([
				beforeCol as Node,
				afterCol as Node
			])
		);
		local Button is applyFixBtn: Button(
			label: BrowserStrings:LINT_FIX_APPLY,
			compact: true,
			padXPt: 10.0,
			padYPt: 3.0,
			onClick: {
				if { lintVm:applySelectedFix() } then {
					grid:setRows(next: lintVm:tableRows);
					grid:setSelectedIndex(index: -1);
					rightColumn:setPanelVisible(index: 1, visible: false);
					rightColumn:onArrange(bounds: rightColumn:bounds);
					codeViewer:clearGutterLineBackgrounds();
					codeViewer:clearGutterBars();
					codeViewer:clearLineBackgrounds();
					codeViewer:hasSelection: false;
				}
			}
		);
		local Row is applyRow: Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([true, false]),
			children: Array([
				Node(),
				applyFixBtn as Node
			])
		);
		local Column is fixCol: Column(
			gapPt: 4.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, true, false]),
			children: Array([
				Label(text: lintVm:fixTitleText, bold: true, wrap: true) as Node,
				diffRow as Node,
				applyRow as Node
			])
		);
		local Panel is fixPanel: Panel(
			child: fixCol,
			paddingPt: 6.0
		);

		rightColumn:addPanel(panel: GridFlexPanel(child: codePanel, minSizePt: 140.0, flex: true));
		rightColumn:addPanel(panel: GridFlexPanel(child: fixPanel, minSizePt: 130.0, sizePt: 190.0, flex: false, visible: false));

		splitPane:addPanel(panel: GridFlexPanel(child: grid, minSizePt: 260.0, flex: true));
		splitPane:addPanel(panel: GridFlexPanel(child: rightColumn, minSizePt: 260.0, flex: true, visible: false));

		local MultiCheckDropdown is typeDropdown: MultiCheckDropdown(
			allLabel: BrowserStrings:LINT_ALL_TYPES,
			items: lintVm:typeNames
		);
		local MultiCheckDropdown is ruleDropdown: MultiCheckDropdown(
			allLabel: BrowserStrings:LINT_ALL_LINTERS,
			items: lintVm:ruleNames
		);
		local MultiCheckDropdown is fileDropdown: MultiCheckDropdown(
			allLabel: BrowserStrings:LINT_ALL_FILES,
			items: lintVm:fileDisplayNames
		);

		local Function is rebuildFiltered: local Function(){
			lintVm:rebuildFiltered(
				ruleChecked: ruleDropdown:checkedItemMask(),
				fileChecked: fileDropdown:checkedItemMask(),
				typeChecked: typeDropdown:checkedItemMask()
			);
			grid:setRows(next: lintVm:tableRows);
			grid:setSelectedIndex(index: -1);
			splitPane:setPanelVisible(index: 1, visible: false);
			rightColumn:setPanelVisible(index: 1, visible: false);
			lintVm:closePreview();
		};

		typeDropdown:onChange: rebuildFiltered;
		ruleDropdown:onChange: rebuildFiltered;
		fileDropdown:onChange: rebuildFiltered;
		rebuildFiltered();

		local Button is closePreviewBtn: Button(
			label: BrowserStrings:BTN_CLOSE_GLYPH,
			compact: true,
			padXPt: 6.0,
			padYPt: 1.0,
			visible: lintVm:hasPreview,
			onClick: {
				grid:setSelectedIndex(index: -1);
				splitPane:setPanelVisible(index: 1, visible: false);
				rightColumn:setPanelVisible(index: 1, visible: false);
				splitPane:onArrange(bounds: splitPane:bounds);
				rightColumn:onArrange(bounds: rightColumn:bounds);
				codeViewer:clearGutterLineBackgrounds();
				codeViewer:clearGutterBars();
				codeViewer:clearLineBackgrounds();
				codeViewer:hasSelection: false;
				lintVm:codeFilePath:emit(value: '');
				lintVm:codeText:emit(value: '');
				lintVm:closePreview();
			}
		);

		local Row is headerRow: Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([false, false]),
			children: Array([
				Label(
					text: lintVm:headerTitleText,
					sizeMultiplier: 1.35,
					bold: true,
					wrap: true
				) as Node,
				closePreviewBtn as Node
			])
		);

		local Row is filterBar: Row(
			gapPt: 8.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([false, false, false, true]),
			children: Array([
				typeDropdown as Node,
				ruleDropdown as Node,
				fileDropdown as Node,
				Label(text: lintVm:filterSummary, muted: true, wrap: true) as Node
			])
		);

		local Column is col: Column(
			gapPt: 8.0,
			crossAlign: Align:STRETCH,
			flexFlags: Array([false, false, false, true]),
			children: Array([
				headerRow as Node,
				filterBar as Node,
				Line(thicknessPt: 1.0) as Node,
				splitPane as Node
			])
		);
		col:setPaddingPt(all: 8.0);
		return col as Node;
	}
}
