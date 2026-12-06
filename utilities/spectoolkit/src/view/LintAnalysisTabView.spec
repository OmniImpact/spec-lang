#! Package spectoolkit:view
#! Pure MVVM view for the Spec Lint Analysis tab backed by [LintAnalysisViewModel].

Class of SuitView is LintAnalysisTabView{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'fabric', [Color, SolidFill]],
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
			readOnly: BoolEmitter(initial: true)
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
				if({ lineNum <= 0 }, { return; });
				splitPane:setPanelVisible(index: 1, visible: true);
				splitPane:onArrange(bounds: splitPane:bounds);
				codeScroll:onArrange(bounds: codeScroll:bounds);
				codeViewer:clearGutterLineBackgrounds();
				codeViewer:clearGutterBars();
				local Int is zeroLine: lineNum - 1;
				if({ zeroLine < codeViewer:rawLines:length() }, {
					local Int is lineLen: codeViewer:rawLines:get(index: zeroLine):length();
					codeViewer:selAnchorLine: zeroLine;
					codeViewer:selAnchorCol: 0;
					codeViewer:cursorLine: zeroLine;
					codeViewer:cursorCol: lineLen;
					codeViewer:hasSelection: lineLen > 0;
				});
				codeViewer:addGutterLineBackground(
					startLine: zeroLine,
					endLine: zeroLine,
					fill: SolidFill(colorA: Color(r: 235, g: 180, b: 60, a: 80))
				);
				codeViewer:addGutterBar(
					startLine: zeroLine,
					endLine: zeroLine,
					fill: SolidFill(colorA: Color(r: 235, g: 160, b: 40)),
					widthPt: 3.0
				);
				local Int is lineCount: codeViewer:rawLines:length();
				local Int is lineH: if({ lineCount > 0 && codeViewer:bounds:height > 0 }, { codeViewer:bounds:height / lineCount }, { 18 });
				if({ lineH < 12 }, { lineH: 18; });
				local Int is viewH: codeScroll:bounds:height;
				local Int is targetY: (zeroLine * lineH) - (viewH / 3);
				if({ targetY < 0 }, { targetY: 0; });
				codeScroll:scrollTo(x: 0, y: targetY, animate: false);
			}
		);

		splitPane:addPanel(panel: GridFlexPanel(child: grid, minSizePt: 260.0, flex: true));
		splitPane:addPanel(panel: GridFlexPanel(child: codePanel, minSizePt: 260.0, flex: true, visible: false));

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
				fileChecked: fileDropdown:checkedItemMask()
			);
			grid:setRows(next: lintVm:tableRows);
			grid:setSelectedIndex(index: -1);
			splitPane:setPanelVisible(index: 1, visible: false);
			lintVm:closePreview();
		};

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
				splitPane:onArrange(bounds: splitPane:bounds);
				codeViewer:clearGutterLineBackgrounds();
				codeViewer:clearGutterBars();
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
			flexFlags: Array([false, false, true]),
			children: Array([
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
