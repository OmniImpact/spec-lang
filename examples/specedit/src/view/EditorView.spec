#! Package specedit:view
#! Pure declarative MVVM View for SpecEdit (ViewModel wired in `init`; `build` is a single View expression).

Class of BaseView is EditorView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', [DateTime, Time]],
		['base', 'sys', as DateTime()],
		['base', 'signal', TextEmitter],
		['base', 'sew', [Row, SewNode]],
		['base', 'sew', 'nav', [NavStack, NavRoute]],
		['base', 'sew', 'grid', [GridFlexH, GridFlexPanel]],
		['base', 'fabric', [TextStyle, Theme]],
		['base', 'scrap', [Bar, Label, Popover, ScrapButton, ScrollView, TableView, TextAlign, TextEditOp, ToolkitContainer, UndoHistory]],
		['base', 'scrap', 'toolbar', [ToolbarContainer, Toolbar]],
		['base', 'scrap', 'menu', MenuConfig],
		['base', 'scrap', 'tab', TabBar],
		['base', 'scrap', 'text', CodeEditorView],
		['base', 'wardrobe', 'file', [FileDialog, FileTree]],
		['specedit', 'view', [AboutDialogView, ConflictAlertDialogView, ConflictBannerView, WelcomeView]],
		['specedit', 'view', 'settings', SettingsDialogView],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'util', EditorSignalSlot]
	];

	EditorViewModel is vm: EditorViewModel();
	ToolkitContainer is container: ToolkitContainer();
	CodeEditorView is editorBody: CodeEditorView(text: TextEmitter(initial: ''));
	ScrollView is editorScroll: ScrollView(child: CodeEditorView(text: TextEmitter(initial: '')));
	TabBar is tabBar: TabBar();
	FileTree is fileTree: FileTree();
	GridFlexH is splitGrid: GridFlexH();
	Column is undoHistoryPanel: Column(gapPt: 6.0);
	TableView is undoHistoryTable: TableView();
	Popover is undoHistoryPopover: Popover();
	Time is historyClock: Time();

	replace Function is init(EditorViewModel is vm){
		:vm: vm;
		editorBody: CodeEditorView(
			text: vm:documentText,
			filePath: vm:activeFilePath,
			language: vm:activeLanguage,
			wrap: vm:wrapEnabled,
			lineNumbers: vm:lineNumbersEnabled,
			monospace: vm:monospaceEnabled,
			readOnly: vm:conflictVm:readOnlyMode,
			cursorStatus: vm:cursorStatus,
			onTextChange: local Function(String is next){
				vm:onDocumentEdited(text: next);
				if({ undoHistoryPopover:open }, { :refreshUndoHistoryList(); });
			},
			onRightClickMenu: local Function(Int is x, Int is y){ vm:showEditorContextMenu(x: x, y: y); },
			onClipboardWrite: local Function(String is txt){ container:setClipboard(text: txt); },
			onClipboardRead: local Function of String(){ container:getClipboard() }
		);
		editorBody:setFocused(next: true);
		editorScroll: ScrollView(child: editorBody);
		tabBar: TabBar(
			onSelectTab: local Function(Int is idx){ vm:selectTab(index: idx); },
			onCloseTab: local Function(Int is idx){ vm:closeTab(index: idx); },
			onRightClickTab: local Function(Int is idx, Int is x, Int is y){ vm:showTabContextMenu(index: idx, x: x, y: y); },
			onReorderTab: local Function(Int is fromIdx, Int is toIdx){ vm:reorderTab(fromIdx: fromIdx, toIdx: toIdx); }
		);
		vm:bindTabBar(tabBar: tabBar);
		vm:bindCodeEditor(editor: editorBody);
		fileTree: FileTree(
			contextMenu: vm:contextMenu,
			dropdownIconSvg: vm:icons:chevronDown,
			plusIconSvg: vm:icons:treePlus,
			minusIconSvg: vm:icons:treeMinus,
			onOpenFile: local Function(String is path){ vm:openFiles(paths: Array([path])); }
		);
		vm:bindFileTree(tree: fileTree);
		:undoHistoryTable: TableView(
			columns: Array(['Time', 'Type', 'Change', 'Action']),
			colWidthsPt: Array([56.0, 64.0, 200.0, 68.0]),
			sortable: false,
			autoSort: false,
			expand: true,
			headerAlign: TextAlign:CENTER,
			shrinkCols: Array([true, true, false, true]),
			flexCol: 2,
			maxCellLines: 3,
			emptyText: SpecEditStrings:UNDO_HISTORY_EMPTY,
			rowHeightPt: 26.0,
			minWidthPt: 380.0,
			heightPt: 240.0
		);
		:undoHistoryPanel: Column(
			children: Array([
				undoHistoryTable as SewNode,
				Row(
					children: Array([
						SewNode(),
						Label(text: SpecEditStrings:UNDO_HISTORY_TITLE, style: TextStyle:OVERLINE, muted: true)
					]),
					flexFlags: Array([true, false])
				) as SewNode
			]),
			flexFlags: Array([true, false])
		);
		:undoHistoryPopover: Popover(
			anchor: editorScroll,
			content: undoHistoryPanel,
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: false,
			resizable: true,
			maxWidthPt: 432.0,
			maxHeightPt: 320.0,
			onOpenChange: local Function(Boolean is isOpen){
				vm:setUndoHistoryOpen(open: isOpen);
			}
		);
		vm:bindUndoHistoryRefresh(onRefresh: local Function(){
			:refreshUndoHistoryList();
		});
		vm:bindEditorActions(
			onUndo: local Function(){
				editorBody:undo();
				if({ undoHistoryPopover:open }, { :refreshUndoHistoryList(); });
			},
			onRedo: local Function(){
				editorBody:redo();
				if({ undoHistoryPopover:open }, { :refreshUndoHistoryList(); });
			},
			onOpenUndoHistory: local Function(){ :toggleUndoHistoryPopover(); },
			onCopy: local Function(){ editorBody:copySelection(); },
			onCut: local Function(){ editorBody:cutSelection(); },
			onPaste: local Function(){ editorBody:pasteText(); },
			onSelectAll: local Function(){ editorBody:selectAll(); },
			canUndo: local Function of Boolean(){ editorBody:canUndo() },
			canRedo: local Function of Boolean(){ editorBody:canRedo() },
			canCopy: local Function of Boolean(){ editorBody:hasSelectedText() },
			canPaste: local Function of Boolean(){ editorBody:hasClipboardText() }
		);
	}

	local Function of String is formatHistoryTime(Int is tsMs, Int is nowMs){
		if({ tsMs <= 0 }, { return '—'; });
		local Int is diffSec: (nowMs - tsMs) / 1000;
		if({ diffSec < 1 }, { return 'now'; });
		if({ diffSec < 60 }, { return (diffSec as String) . 's'; });
		if({ diffSec <= 600 }, { return ((diffSec / 60) as String) . 'm'; });
		local DateTime is dt: DateTime:fromLocalEpochMs(epochMs: tsMs);
		local Int is h24: dt:getHour();
		local Int is min: dt:getMinute();
		local String is ampm: if({ h24 >= 12 }, { 'pm' }, { 'am' });
		local Int is h12: dt:hour12();
		local String is minStr: if({ min < 10 }, { '0' . (min as String) }, { min as String });
		return (h12 as String) . ':' . minStr . ' ' . ampm;
	}

	local Function of SewNode is historyActionButton(Int is stepIdx, Int is cursorIdx){
		local String is btnLabel: match(when: [
			{ stepIdx == cursorIdx }: { 'Current' },
			{ stepIdx < cursorIdx }:  { 'Revert' },
			else:                     { 'Apply' }
		]);
		return ScrapButton(
			label: btnLabel,
			enabled: stepIdx != cursorIdx,
			compact: true,
			onClick: local Function(){
				vm:restoreUndoHistory(index: stepIdx);
				:refreshUndoHistoryList();
			}
		);
	}

	local Function is refreshUndoHistoryList(){
		local UndoHistory is hist: editorBody:undoHistory();
		local Array of TextEditOp is ops: hist:entries();
		local Int is nowMs: historyClock:nowMs();
		local Int is curIdx: hist:cursor;
		local Array of Array of String is nextRows: Array();
		local Array of Int is stepIndices: Array();
		undoHistoryTable:clearCellWidgets();
		if({ ops:length() > 0 }, {
			# Newest edits first, followed by Original State (step 0)
			downto(start: ops:length() - 1, end: 0, worker: local Function(Int is i){
				local Int is stepIdx: i + 1;
				local TextEditOp is op: ops:get(index: i);
				local String is tStr: :formatHistoryTime(tsMs: op:timestampMs, nowMs: nowMs);
				local String is cStr: if({ op:changeSummary != '' }, { op:changeSummary }, { op:label });
				nextRows:add(item: Array([tStr, op:changeType, cStr, '']));
				stepIndices:add(item: stepIdx);
			});
			nextRows:add(item: Array(['—', 'Initial', SpecEditStrings:UNDO_HISTORY_INITIAL, '']));
			stepIndices:add(item: 0);
		});
		undoHistoryTable:setRows(next: nextRows);
		times(count: stepIndices:length(), worker: local Function(Int is r){
			local Int is sIdx: stepIndices:get(index: r);
			undoHistoryTable:setCellWidget(row: r, col: 3, widget: :historyActionButton(stepIdx: sIdx, cursorIdx: curIdx));
		});
		undoHistoryTable:invalidate();
		undoHistoryPanel:invalidate();
	}

	local Function is toggleUndoHistoryPopover(){
		if({ undoHistoryPopover:open }, {
			undoHistoryPopover:setOpen(next: false);
		}, {
			:refreshUndoHistoryList();
			undoHistoryPopover:hasPinnedPos: true;
			undoHistoryPopover:pinnedX: 48;
			undoHistoryPopover:pinnedY: 64;
			undoHistoryPopover:setOpen(next: true);
		});
		container:isDirty: true;
	}

	local Function of FileDialog is openFileDialog(){
		FileDialog(
			title: vm:fileDialogTitle:current(),
			open: vm:fileDialogOpen,
			saveMode: vm:fileDialogSaveMode,
			directoryMode: vm:fileDialogDirMode,
			dialogTitle: vm:fileDialogTitle,
			suggestedName: vm:fileDialogSuggestedName,
			allowMultiple: vm:allowMultipleFiles,
			onSelect: local Function(Array of String is paths){ vm:onFileDialogSelected(paths: paths); },
			onCancel: local Function(){ vm:cancelOpen(); }
		)
	}

	local Function of SewNode is filesContainer(){
		Column(
			children: Array([
				tabBar as SewNode,
				ConflictBannerView(
					vm: vm:conflictVm,
					onReload: local Function(){ vm:requestReloadConfirm(); },
					onOverwrite: local Function(){ vm:requestOverwriteConfirm(); },
					onOpenNew: local Function(){ vm:openConflictAsNewTab(); }
				) as SewNode,
				undoHistoryPopover as SewNode
			]),
			flexFlags: Array([false, false, true])
		)
	}

	local Function of SewNode is buildSplitBody(){
		local NavStack is nav: NavStack(
			route: vm:activeRoute,
			routes: Array([
				NavRoute(name: SpecEditStrings:ROUTE_WELCOME, child: WelcomeView():build(vm: vm)),
				NavRoute(name: SpecEditStrings:ROUTE_FILES, child: :filesContainer())
			])
		);
		:splitGrid: GridFlexH(
			panels: Array([
				GridFlexPanel(
					child: fileTree as SewNode,
					sizePt: SpecEditNumerics:FILE_TREE_WIDTH_PT,
					minSizePt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
					maxSizePt: SpecEditNumerics:FILE_TREE_MAX_WIDTH_PT,
					flex: false,
					visible: vm:fileTreeEnabled:current()
				),
				GridFlexPanel(
					child: nav as SewNode,
					minSizePt: SpecEditNumerics:EDITOR_MIN_WIDTH_PT,
					flex: true
				)
			]),
			spacingPt: SpecEditNumerics:SPLIT_SPACING_PT,
			movable: true
		);
		# Track fileTreeEnabled on splitGrid's SignalBag so the subscription is automatically
		# disposed if splitGrid is torn down.
		splitGrid:signalBag:track(
			slot: EditorSignalSlot:FILE_TREE_VISIBLE as String,
			emitter: vm:fileTreeEnabled,
			collector: vm:fileTreeEnabled:collect(onEmit: local Function(){
				splitGrid:setPanelVisible(index: 0, visible: vm:fileTreeEnabled:current());
			})
		);
		return splitGrid;
	}

	## Builds the main application [ToolkitContainer] and binds SettingsDialogView handlers.
	##
	## @return: Configured [ToolkitContainer] ready to run.
	Function of ToolkitContainer is build(){
		local Boolean is hadConfig: vm:settingsVm:model:hasPersistedConfig;
		if({ !hadConfig }, {
			vm:settingsVm:model:save();
		});
		:container: ToolkitContainer(
			title: vm:title,
			iconSvg: vm:icons:appIcon,
			running: vm:running,
			theme: vm:settingsVm:currentTheme(),
			widthPt: vm:windowWidthPt,
			heightPt: vm:windowHeightPt,
			widthPct: 70.0,
			heightPct: 70.0,
			centered: true,
			hasWindowConfig: hadConfig,
			toolbar: ToolbarContainer(
				toolbar: Toolbar(
					config: vm:toolbarConfig,
					onMenuOpen: local Function(MenuConfig is _m){ vm:refreshMenuStates(); }
				)
			),
			body: :buildSplitBody(),
			bottomBar: Bar(
				leftText: vm:cursorStatus,
				rightText: vm:syntaxStatus,
				rightInteractive: true,
				rightIconSvg: vm:icons:chevronDown,
				onRightClick: local Function(Int is x, Int is y){ vm:showSyntaxMenu(x: x, y: y); }
			),
			hasBottomBar: true,
			dialog: AboutDialogView(vm: vm:aboutVm, icons: vm:icons),
			hasDialog: true,
			fileDialog: :openFileDialog(),
			hasFileDialog: true,
			contextMenu: vm:contextMenu,
			onTick: local Function(Int is nowMs){ vm:stepFileMonitor(nowMs: nowMs); },
			onKey: local Function of Boolean(Int is key, Int is mods){ vm:handleShortcut(key: key, mods: mods) },
			interceptClose: true,
			closeOnEscape: false,
			onCloseRequest: local Function of Boolean(){ vm:requestWindowClose() }
		);
		container:addDialog(d: SettingsDialogView(vm: vm:settingsVm));
		container:addDialog(d: ConflictAlertDialogView(vm: vm:conflictVm));
		container:setZoom(zoomFactor: vm:settingsVm:model:zoomFactor());
		editorBody:setDocTextDeltaPt(deltaPt: vm:settingsVm:model:docTextDeltaPt);
		vm:settingsVm:bindHandlers(
			onThemeChange: local Function(Theme is t){ container:setTheme(nextTheme: t); },
			onZoomChange: local Function(Float is z){ container:setZoom(zoomFactor: z); },
			onDocTextDeltaChange: local Function(Float is d){
				editorBody:setDocTextDeltaPt(deltaPt: d);
				container:isDirty: true;
			},
			onPinnedChange: local Function(){ fileTree:invalidate(); },
			onDefaultsChange: local Function(Boolean is mono, Boolean is wrap, Boolean is showTree){
				vm:applyInterfaceDefaults(mono: mono, wrap: wrap, showTree: showTree);
			},
			onAddLocation: local Function(){ vm:requestPinLocation(); },
			getActiveDir: local Function of String(){ fileTree:rootPath }
		);
		container
	}
}
