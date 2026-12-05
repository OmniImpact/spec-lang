#! Package spectoolkit:view
#! Virtualized grid lint analysis tab with rule/file checkbox filters and a read-only code preview.

Class of SuitView is LintAnalysisTabView{
	replace [String] is namespace: ['spectoolkit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'struct', [Array, Map]],
		['base', 'signal', [TextEmitter, BoolEmitter]],
		['base', 'fabric', [Color, SolidFill]],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [CodeEditorView, TableView]],
		['speclint', [LintFileResult, LintIssue, LintReport]],
		['spectoolkit', 'util', BrowserStrings],
		['spectoolkit', 'view', MultiCheckDropdown]
	];

	local Function of String is displayPath(String is rootDir, String is fullPath){
		if({ rootDir != '' && fullPath:startsWith(prefix: rootDir) }, {
			local String is rel: fullPath:substring(start: rootDir:length(), end: fullPath:length());
			if({ rel:startsWith(prefix: '/') }, {
				return rel:substring(start: 1, end: rel:length());
			});
			if({ rel != '' }, { return rel; });
		});
		return fullPath;
	}

	local Function of String is ruleDisplayName(LintIssue is issue){
		if({ issue:ruleName != '' }, { return issue:ruleName; });
		if({ issue:ruleId != '' }, { return issue:ruleId; });
		return 'Other';
	}

	## Builds a split analysis view with rule/file checkbox dropdowns, TableView grid, and read-only preview.
	Function of Node is build(LintReport is report){
		local Array of String is ruleNames: Array();
		local Map of String to Int is ruleIndexMap: Map();
		local Array of String is fileFullPaths: Array();
		local Array of String is fileLabels: Array();
		local Map of String to Int is fileIndexMap: Map();

		local Int is fi: 0;
		while({ fi < report:fileResults:length() }, {
			local LintFileResult is fr: report:fileResults:get(index: fi);
			if({ fr:broken || fr:issues:length() > 0 }, {
				if({ !fileIndexMap:has(key: fr:path) }, {
					fileIndexMap:set(key: fr:path, value: fileFullPaths:length());
					fileFullPaths:add(item: fr:path);
					fileLabels:add(item: :displayPath(rootDir: report:rootDir, fullPath: fr:path));
				});
				if({ fr:broken }, {
					if({ !ruleIndexMap:has(key: 'Syntax Error') }, {
						ruleIndexMap:set(key: 'Syntax Error', value: ruleNames:length());
						ruleNames:add(item: 'Syntax Error');
					});
				}, {
					local Int is ii: 0;
					while({ ii < fr:issues:length() }, {
						local String is rname: :ruleDisplayName(issue: fr:issues:get(index: ii));
						if({ !ruleIndexMap:has(key: rname) }, {
							ruleIndexMap:set(key: rname, value: ruleNames:length());
							ruleNames:add(item: rname);
						});
						ii: ii + 1;
					});
				});
			});
			fi: fi + 1;
		});

		local Array of Array of String is tableRows: Array();
		local Array of String is rowPaths: Array();
		local Array of Int is rowLines: Array();
		local TextEmitter is filterSummary: TextEmitter(initial: '');
		local TextEmitter is headerTitleText: TextEmitter(initial: BrowserStrings:LINT_TAB_TITLE);
		local BoolEmitter is hasPreview: BoolEmitter(initial: false);
		local TextEmitter is codeText: TextEmitter(initial: '');
		local TextEmitter is codeFilePath: TextEmitter(initial: '');

		local CodeEditorView is codeViewer: CodeEditorView(
			text: codeText,
			filePath: codeFilePath,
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
			columns: Array(['Severity', 'Rule', 'File', 'Line', 'Message']),
			colWidthsPt: Array([64.0, 130.0, 150.0, 48.0, 160.0]),
			rows: tableRows,
			flexCol: 4,
			maxCellLines: 1,
			sortable: false,
			emptyText: BrowserStrings:LINT_CLEAN_MSG,
			onSelect: local Function(Int is idx){
				if({ idx < 0 || idx >= rowPaths:length() }, { return; });
				local String is fpath: rowPaths:get(index: idx);
				local Int is lineNum: rowLines:get(index: idx);
				if({ fpath == '' }, { return; });
				local String is src: fileRead(path: fpath, default: '');
				splitPane:setPanelVisible(index: 1, visible: true);
				splitPane:onArrange(bounds: splitPane:bounds);
				codeFilePath:emit(value: fpath);
				codeText:emit(value: src);
				hasPreview:emit(value: true);
				codeScroll:onArrange(bounds: codeScroll:bounds);
				codeViewer:clearGutterLineBackgrounds();
				codeViewer:clearGutterBars();
				if({ lineNum > 0 }, {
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
					local Int is lineCount: src:split(delimiter: "\n"):length();
					local Int is lineH: if({ lineCount > 0 && codeViewer:bounds:height > 0 }, { codeViewer:bounds:height / lineCount }, { 18 });
					if({ lineH < 12 }, { lineH: 18; });
					local Int is viewH: codeScroll:bounds:height;
					local Int is targetY: (zeroLine * lineH) - (viewH / 3);
					if({ targetY < 0 }, { targetY: 0; });
					codeScroll:scrollTo(x: 0, y: targetY, animate: false);
					headerTitleText:emit(value: "{{:displayPath(rootDir: report:rootDir, fullPath: fpath)}} · Line {{lineNum}}");
				}, {
					codeViewer:hasSelection: false;
					codeViewer:cursorLine: 0;
					codeViewer:cursorCol: 0;
					codeScroll:scrollTo(x: 0, y: 0, animate: false);
					headerTitleText:emit(value: :displayPath(rootDir: report:rootDir, fullPath: fpath));
				});
			}
		);

		splitPane:addPanel(panel: GridFlexPanel(child: grid, minSizePt: 260.0, flex: true));
		splitPane:addPanel(panel: GridFlexPanel(child: codePanel, minSizePt: 260.0, flex: true, visible: false));

		local MultiCheckDropdown is ruleDropdown: MultiCheckDropdown(
			allLabel: BrowserStrings:LINT_ALL_LINTERS,
			items: ruleNames
		);
		local MultiCheckDropdown is fileDropdown: MultiCheckDropdown(
			allLabel: BrowserStrings:LINT_ALL_FILES,
			items: fileLabels
		);

		local Function is rebuildFiltered: local Function(){
			tableRows:clear();
			rowPaths:clear();
			rowLines:clear();
			local Int is warnCount: 0;
			local Int is noticeCount: 0;
			local Int is i: 0;
			while({ i < report:fileResults:length() }, {
				local LintFileResult is fr: report:fileResults:get(index: i);
				if({ fr:broken || fr:issues:length() > 0 }, {
					local Int is fIdx: fileIndexMap:get(key: fr:path, default: -1);
					if({ fileDropdown:isAllChecked() || (fIdx >= 0 && fileDropdown:isItemChecked(itemIndex: fIdx)) }, {
						local String is shortPath: :displayPath(rootDir: report:rootDir, fullPath: fr:path);
						if({ fr:broken }, {
							local Int is rIdx: ruleIndexMap:get(key: 'Syntax Error', default: -1);
							if({ ruleDropdown:isAllChecked() || (rIdx >= 0 && ruleDropdown:isItemChecked(itemIndex: rIdx)) }, {
								local Int is si: 0;
								while({ si < fr:syntaxErrors:length() }, {
									tableRows:add(item: Array(['Error', 'Syntax Error', shortPath, '-', fr:syntaxErrors:get(index: si)]));
									rowPaths:add(item: fr:path);
									rowLines:add(item: 0);
									si: si + 1;
								});
							});
						}, {
							local Int is ii: 0;
							while({ ii < fr:issues:length() }, {
								local LintIssue is issue: fr:issues:get(index: ii);
								local String is rname: :ruleDisplayName(issue: issue);
								local Int is rIdx: ruleIndexMap:get(key: rname, default: -1);
								if({ ruleDropdown:isAllChecked() || (rIdx >= 0 && ruleDropdown:isItemChecked(itemIndex: rIdx)) }, {
									local String is sev: if({ issue:isWarning }, { 'Warning' }, { 'Notice' });
									local String is lnStr: if({ issue:line > 0 }, { issue:line as String }, { '-' });
									tableRows:add(item: Array([sev, rname, shortPath, lnStr, issue:message]));
									rowPaths:add(item: fr:path);
									rowLines:add(item: issue:line);
									if({ issue:isWarning }, {
										warnCount: warnCount + 1;
									}, {
										noticeCount: noticeCount + 1;
									});
								});
								ii: ii + 1;
							});
						});
					});
				});
				i: i + 1;
			});
			grid:setRows(next: tableRows);
			grid:setSelectedIndex(index: -1);
			splitPane:setPanelVisible(index: 1, visible: false);
			hasPreview:emit(value: false);
			headerTitleText:emit(value: BrowserStrings:LINT_TAB_TITLE);
			filterSummary:emit(value: "{{warnCount}} warnings · {{noticeCount}} notices · {{report:elapsedMs}}ms");
		};

		ruleDropdown:onChange: rebuildFiltered;
		fileDropdown:onChange: rebuildFiltered;
		rebuildFiltered();

		local Button is closePreviewBtn: Button(
			label: '×',
			compact: true,
			padXPt: 6.0,
			padYPt: 1.0,
			visible: hasPreview,
			onClick: {
				grid:setSelectedIndex(index: -1);
				splitPane:setPanelVisible(index: 1, visible: false);
				splitPane:onArrange(bounds: splitPane:bounds);
				codeViewer:clearGutterLineBackgrounds();
				codeViewer:clearGutterBars();
				codeViewer:hasSelection: false;
				codeFilePath:emit(value: '');
				codeText:emit(value: '');
				hasPreview:emit(value: false);
				headerTitleText:emit(value: BrowserStrings:LINT_TAB_TITLE);
			}
		);

		local Row is headerRow: Row(
			gapPt: 6.0,
			crossAlign: Align:CENTER,
			flexFlags: Array([false, false]),
			children: Array([
				Label(
					text: headerTitleText,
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
				Label(text: filterSummary, muted: true, wrap: true) as Node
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
		col:setPaddingPt(all: 16.0);
		return col as Node;
	}
}
