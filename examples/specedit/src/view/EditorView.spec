#! Package specedit:view
#! Pure declarative MVVM View for SpecEdit built on [SuitApp], [base:scrap], and [base:wardrobe].

Class of BaseView is EditorView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', [DateTime, Time]],
		['base', 'sys', as DateTime()],
		['base', 'signal', [TextEmitter, SignalBag]],
		['base', 'suit', [SuitApp, SuitCanvas, InputEvent, KeyMod, Theme]],
		['base', 'suit', 'layout', [Node, Rect, Constraints, Scale, Row, Column, NavStack, NavRoute, GridFlexH, GridFlexPanel]],
		['base', 'fabric', [DrawContext, TextStyle, ThemePreset]],
		['base', 'scrap', [Bar, Button, Dialog, Label, MenuBar, MenuContext, MenuEntry, ScrollView, SelectDropdown, TabBar, TextEditOp, TextEditUtil, Tooltip, UndoHistory]],
		['base', 'wardrobe', [CodeEditorView, FileTreeView, Popover, TableView, TextAlign]],
		['base', 'wardrobe', 'file', FileDialog],
		['base', 'wardrobe', 'highlighter', Highlighter],
		['specedit', 'view', [AboutDialogView, ConflictAlertDialogView, ConflictBannerView, WelcomeView]],
		['specedit', 'view', 'settings', SettingsDialogView],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'util', EditorSignalSlot]
	];

	EditorViewModel is vm: EditorViewModel();
	Theme is activeTheme: Theme();
	Scale is activeScale: Scale(factor: 1.0);
	CodeEditorView is editorBody: CodeEditorView(text: TextEmitter(initial: ''));
	ScrollView is editorScroll: ScrollView(child: CodeEditorView(text: TextEmitter(initial: '')));
	TabBar is tabBar: TabBar();
	FileTreeView is fileTree: FileTreeView();
	GridFlexH is splitGrid: GridFlexH();
	Column is undoHistoryPanel: Column(gapPt: 6.0);
	TableView is undoHistoryTable: TableView();
	Popover is undoHistoryPopover: Popover();
	Bar is bottomBar: Bar();
	Time is historyClock: Time();
	SignalBag is signalBag: SignalBag();

	local Function of Theme is buildTheme(ThemePreset is preset, Float is baseTextPt){
		local Theme is t: Theme:forPreset(preset: preset);
		t:sizes:baseTextPt: baseTextPt;
		t:sizes:uiScaleFactor: :vm:settingsVm:model:zoomFactor();
		return t;
	}

	replace Function is init(EditorViewModel is vm){
		:vm: vm;
		:activeTheme: :buildTheme(preset: vm:settingsVm:model:themePreset, baseTextPt: vm:settingsVm:model:baseTextPt);
		:activeScale: Scale(factor: 1.0);

		:editorBody: CodeEditorView(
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
				if({ :undoHistoryPopover:isOpen }, { :refreshUndoHistoryList(); });
			},
			onRightClickMenu: local Function(Int is x, Int is y){ vm:showEditorContextMenu(x: x, y: y); },
			defaultContextMenu: false,
			onClipboardWrite: local Function(String is txt){ TextEditUtil:shared:writeClipboard(text: txt); },
			onClipboardRead: local Function of String(){ TextEditUtil:shared:readClipboard() }
		);
		:editorBody:setFocused(next: true);
		:editorBody:setDocTextDeltaPt(deltaPt: vm:settingsVm:model:docTextDeltaPt);
		:editorScroll: ScrollView(child: :editorBody, horizontal: !vm:wrapEnabled:current(), compact: true, showEndCaps: true, showJumpButtons: true);
		vm:wrapEnabled:collect(onEmit: local Function(){
			:editorScroll:setHorizontal(next: !vm:wrapEnabled:current());
		});

		:tabBar: TabBar(
			draggable: true,
			closable: true,
			onSelect: local Function(Int is idx){ vm:selectTab(index: idx); },
			onReorder: local Function(Int is fromIdx, Int is toIdx){ vm:reorderTab(fromIdx: fromIdx, toIdx: toIdx); },
			onRightClickTab: local Function(Int is idx, Int is x, Int is y){ vm:showTabContextMenu(index: idx, x: x, y: y); },
			onCloseTab: local Function(Int is idx){ vm:closeTab(index: idx); }
		);
		vm:bindTabsHandler(onTabsChanged: local Function(Array of String is labels, Int is selectedIdx){
			:tabBar:tabs: labels;
			if({ selectedIdx >= 0 && selectedIdx < labels:length() }, {
				:tabBar:setSelectedIndex(idx: selectedIdx);
			});
			:tabBar:markLayoutDirty();
		});
		vm:bindCodeEditorHost(
			onUndoHistoryChanged: local Function(UndoHistory is next){ :editorBody:setUndoHistory(next: next); },
			onUndoLimitChanged: local Function(Int is limit){ :editorBody:setUndoLimit(maxSteps: limit); },
			onRestoreHistoryIndex: local Function(Int is idx){ :editorBody:restoreHistoryIndex(index: idx); },
			onSyntaxName: local Function of String(String is langOverride, String is path){
				:editorBody:highlighterFor(langOverride: langOverride, path: path):displayName()
			},
			onSyntaxIds: local Function of Array of String(){
				local Array of String is ids: Array();
				:editorBody:registeredHighlighters():each(action: local Function(Highlighter is h){
					ids:add(item: h:languageId());
				});
				return ids;
			},
			onSyntaxNames: local Function of Array of String(){
				local Array of String is names: Array();
				:editorBody:registeredHighlighters():each(action: local Function(Highlighter is h){
					names:add(item: h:displayName());
				});
				return names;
			}
		);

		:fileTree: FileTreeView(
			minWidthPt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
			onOpenFile: local Function(String is path){ vm:openFiles(paths: Array([path])); }
		);
		vm:bindFileTreeHandlers(
			onDirtyPathsChanged: local Function(Array of String is dirtyPaths){ :fileTree:setDirtyPaths(paths: dirtyPaths); },
			onRefresh: local Function(){ :fileTree:refreshOpenNodes(); }
		);

		:undoHistoryTable: TableView(
			columns: Array(['Time', 'Type', 'Change', 'Action']),
			colWidthsPt: Array([56.0, 64.0, 200.0, 68.0]),
			sortable: false,
			autoSort: false,
			headerAlign: TextAlign:CENTER,
			flexCol: 2,
			emptyText: SpecEditStrings:UNDO_HISTORY_EMPTY,
			rowHeightPt: 26.0,
			minWidthPt: 380.0,
			heightPt: 240.0
		);
		:undoHistoryPanel: Column(
			gapPt: 6.0,
			flexFlags: Array([true, false]),
			children: Array([
				:undoHistoryTable,
				Row(
					flexFlags: Array([true, false]),
					children: Array([
						Node(),
						Label(text: SpecEditStrings:UNDO_HISTORY_TITLE, style: TextStyle:OVERLINE, useTextStyle: true, muted: true)
					])
				)
			])
		);
		:undoHistoryPopover: Popover(
			anchor: :editorScroll,
			content: :undoHistoryPanel,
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
				:editorBody:undo();
				if({ :undoHistoryPopover:isOpen }, { :refreshUndoHistoryList(); });
			},
			onRedo: local Function(){
				:editorBody:redo();
				if({ :undoHistoryPopover:isOpen }, { :refreshUndoHistoryList(); });
			},
			onOpenUndoHistory: local Function(){ :toggleUndoHistoryPopover(); },
			onCopy: local Function(){ :editorBody:copySelection(); },
			onCut: local Function(){ :editorBody:cutSelection(); },
			onPaste: local Function(){ :editorBody:pasteText(); },
			onSelectAll: local Function(){ :editorBody:selectAll(); },
			canUndo: local Function of Boolean(){ :editorBody:canUndo() },
			canRedo: local Function of Boolean(){ :editorBody:canRedo() },
			canCopy: local Function of Boolean(){ :editorBody:hasSelectedText() },
			canPaste: local Function of Boolean(){ :editorBody:hasClipboardText() }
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

	local Function of Node is historyActionButton(Int is stepIdx, Int is cursorIdx){
		local String is btnLabel: match(when: [
			{ stepIdx == cursorIdx }: { 'Current' },
			{ stepIdx < cursorIdx }:  { 'Revert' },
			else:                     { 'Apply' }
		]);
		Button(
			label: btnLabel,
			enabled: stepIdx != cursorIdx,
			compact: true,
			onClick: local Function(){
				:vm:restoreUndoHistory(index: stepIdx);
				:refreshUndoHistoryList();
			}
		)
	}

	local Function is refreshUndoHistoryList(){
		local UndoHistory is hist: :editorBody:undoHistory();
		local Array of TextEditOp is ops: hist:ops;
		local Int is nowMs: :historyClock:nowMs();
		local Int is curIdx: hist:cursor;
		local Array of Array of String is nextRows: Array();
		local Array of Int is stepIndices: Array();
		:undoHistoryTable:cellWidgets: Array();
		if({ ops:length() > 0 }, {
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
		:undoHistoryTable:setRows(next: nextRows);
		times(count: stepIndices:length(), worker: local Function(Int is r){
			local Int is sIdx: stepIndices:get(index: r);
			:undoHistoryTable:setCellWidget(row: r, col: 3, widget: :historyActionButton(stepIdx: sIdx, cursorIdx: curIdx));
		});
		:undoHistoryTable:markLayoutDirty();
		:undoHistoryPanel:markLayoutDirty();
	}

	local Function is toggleUndoHistoryPopover(){
		if({ :undoHistoryPopover:isOpen }, {
			:undoHistoryPopover:setOpen(next: false);
		}, {
			:refreshUndoHistoryList();
			:undoHistoryPopover:setOpen(next: true);
		});
	}

	local Function of Node is filesContainer(){
		Column(
			flexFlags: Array([false, false, true]),
			children: Array([
				:tabBar,
				ConflictBannerView(
					vm: :vm:conflictVm,
					onReload: local Function(){ :vm:requestReloadConfirm(); },
					onOverwrite: local Function(){ :vm:requestOverwriteConfirm(); },
					onOpenNew: local Function(){ :vm:openConflictAsNewTab(); }
				),
				:undoHistoryPopover
			])
		)
	}

	local Function of Node is buildSplitBody(){
		local NavStack is nav: NavStack(
			route: :vm:activeRoute,
			routes: Array([
				NavRoute(name: SpecEditStrings:ROUTE_WELCOME, child: WelcomeView():build(vm: :vm)),
				NavRoute(name: SpecEditStrings:ROUTE_FILES, child: :filesContainer())
			])
		);
		:splitGrid: GridFlexH(
			panels: Array([
				GridFlexPanel(
					child: :fileTree,
					sizePt: SpecEditNumerics:FILE_TREE_WIDTH_PT,
					minSizePt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
					maxSizePt: SpecEditNumerics:FILE_TREE_MAX_WIDTH_PT,
					flex: false,
					visible: :vm:fileTreeEnabled:current()
				),
				GridFlexPanel(
					child: nav,
					minSizePt: SpecEditNumerics:EDITOR_MIN_WIDTH_PT,
					flex: true
				)
			]),
			spacingPt: SpecEditNumerics:SPLIT_SPACING_PT,
			movable: true
		);
		:signalBag:track(
			slot: EditorSignalSlot:FILE_TREE_VISIBLE as String,
			emitter: :vm:fileTreeEnabled,
			collector: :vm:fileTreeEnabled:collect(onEmit: local Function(){
				:splitGrid:setPanelVisible(index: 0, visible: :vm:fileTreeEnabled:current());
			})
		);
		:splitGrid
	}

	Function of SuitApp is build(){
		local Boolean is hadConfig: :vm:settingsVm:model:hasPersistedConfig;
		if({ !hadConfig }, {
			:vm:settingsVm:model:save();
		});

		local SuitApp is app: SuitApp(
			title: :vm:title:current(),
			width: 1024,
			height: 680,
			minWidth: 640,
			minHeight: 420,
			screenWidthRatio: 0.80,
			screenHeightRatio: 0.90,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: :vm:icons:appIcon,
			interceptClose: true,
			onCloseRequest: local Function of Boolean(){ return :vm:requestWindowClose(); }
		);

		local MenuBar is topBar: MenuBar(menus: :vm:menuBarMenus, useOsMenuBar: true, drawChrome: true);
		local SelectDropdown is syntaxDropdown: SelectDropdown(
			compact: true,
			options: :vm:syntaxOptionLabels(),
			selectedIndex: :vm:syntaxSelectedIndex(),
			onSelect: local Function(Int is idx){
				:vm:selectSyntaxByIndex(idx: idx);
				app:requestUiRedraw();
			}
		);
		syntaxDropdown:setVisible(next: :vm:hasOpenDocument());
		:bottomBar: Bar(
			leftText: :vm:cursorStatus:current(),
			rightWidgets: Array([syntaxDropdown])
		);
		:signalBag:track(
			slot: 'cursor_status',
			emitter: :vm:cursorStatus,
			collector: :vm:cursorStatus:collect(onEmit: local Function(String is next){
				:bottomBar:setLeftText(next: next);
				app:requestUiRedraw();
			})
		);
		:signalBag:track(
			slot: 'syntax_status',
			emitter: :vm:syntaxStatus,
			collector: :vm:syntaxStatus:collect(onEmit: local Function(String is _next){
				syntaxDropdown:options: :vm:syntaxOptionLabels();
				syntaxDropdown:selectedIndex: :vm:syntaxSelectedIndex();
				syntaxDropdown:setVisible(next: :vm:hasOpenDocument());
				syntaxDropdown:updatePopupHeight();
				syntaxDropdown:markLayoutDirty();
				topBar:markLayoutDirty();
				app:requestUiRedraw();
			})
		);

		local Tooltip is tipOverlay: Tooltip();
		local MenuContext is ctxMenu: MenuContext();
		ctxMenu:registerShared();
		:vm:onContextMenu: local Function(Int is x, Int is y, Array of MenuEntry is items){
			ctxMenu:open(x: x, y: y, items: items);
			app:requestUiRedraw();
		};
		local Column is root: Column(
			gapPt: 0.0,
			flexFlags: Array([false, true, false, false, false]),
			children: Array([
				topBar,
				:buildSplitBody(),
				:bottomBar,
				tipOverlay,
				ctxMenu
			])
		);
		tipOverlay:setTarget(root: root);
		root:applyTheme(theme: :activeTheme);
		root:setScale(scale: :activeScale);
		app:setRoot(root: root);
		app:setMenuBar(menuBar: topBar);

		local AboutDialogView is aboutDlg: AboutDialogView(vm: :vm:aboutVm, icons: :vm:icons);
		local SettingsDialogView is settingsDlg: SettingsDialogView(vm: :vm:settingsVm);
		local ConflictAlertDialogView is conflictDlg: ConflictAlertDialogView(vm: :vm:conflictVm);
		local FileDialog is fileDlg: FileDialog(
			open: :vm:fileDialogOpen,
			saveMode: :vm:fileDialogSaveMode,
			directoryMode: :vm:fileDialogDirMode,
			dialogTitle: :vm:fileDialogTitle,
			suggestedName: :vm:fileDialogSuggestedName,
			allowMultiple: :vm:allowMultipleFiles,
			onSelect: local Function(Array of String is paths){ :vm:onFileDialogSelected(paths: paths); },
			onCancel: local Function(){ :vm:cancelOpen(); }
		);
		aboutDlg:applyTheme(theme: :activeTheme);
		settingsDlg:applyTheme(theme: :activeTheme);
		conflictDlg:applyTheme(theme: :activeTheme);
		fileDlg:applyTheme(theme: :activeTheme);
		app:addDialog(dlg: aboutDlg);
		app:addDialog(dlg: settingsDlg);
		app:addDialog(dlg: conflictDlg);
		app:addDialog(dlg: fileDlg);

		:vm:settingsVm:bindHandlers(
			onThemeChange: local Function(ThemePreset is preset, Float is baseTextPt){
				local Theme is t: :buildTheme(preset: preset, baseTextPt: baseTextPt);
				:activeTheme: t;
				root:applyTheme(theme: t);
				aboutDlg:applyTheme(theme: t);
				settingsDlg:applyTheme(theme: t);
				conflictDlg:applyTheme(theme: t);
				fileDlg:applyTheme(theme: t);
				app:requestUiRedraw();
			},
			onZoomChange: local Function(Float is z){
				:activeTheme:sizes:uiScaleFactor: z;
				root:applyTheme(theme: :activeTheme);
				root:markLayoutDirty();
				aboutDlg:applyTheme(theme: :activeTheme);
				settingsDlg:applyTheme(theme: :activeTheme);
				conflictDlg:applyTheme(theme: :activeTheme);
				fileDlg:applyTheme(theme: :activeTheme);
				app:requestUiRedraw();
			},
			onDocTextDeltaChange: local Function(Float is d){
				:editorBody:setDocTextDeltaPt(deltaPt: d);
				app:requestUiRedraw();
			},
			onPinnedChange: local Function(){
				:fileTree:markLayoutDirty();
				app:requestUiRedraw();
			},
			onDefaultsChange: local Function(Boolean is mono, Boolean is wrap, Boolean is showTree){
				:vm:applyInterfaceDefaults(mono: mono, wrap: wrap, showTree: showTree);
				app:requestUiRedraw();
			},
			onAddLocation: local Function(){ :vm:requestPinLocation(); },
			getActiveDir: local Function of String(){ :fileTree:rootDir }
		);

		app:onInput: local Function(InputEvent is ev){
			local Boolean is handled: false;
			match(on: ev, when: [
				InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
					if({ pressed && :vm:handleShortcut(key: key, ctrl: KeyMod:hasCtrl(mods: mods), shift: KeyMod:hasShift(mods: mods)) }, {
						handled: true;
					});
				},
				else: {}
			]);
			if({ !handled }, {
				handled: root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev);
			});
			if({ handled }, {
				:vm:refreshMenuStates();
				app:requestUiRedraw();
			});
		};

		local DrawContext is uiCtx: DrawContext(canvas: SuitCanvas:EMPTY);
		app:onRenderUi: local Function(SuitCanvas is canvas, Int is w, Int is h, Float is scale){
			if({ !:vm:running:current() }, { app:stop(); return; });
			:vm:stepFileMonitor(nowMs: :historyClock:nowMs());
			topBar:viewportW: w;
			topBar:viewportH: h;
			ctxMenu:viewportW: w;
			ctxMenu:viewportH: h;

			uiCtx:rebind(canvas: canvas);
			local DrawContext is ctx: uiCtx;
			:activeTheme:background:render(ctx: ctx, x: 0, y: 0, w: w, h: h, scaleFactor: scale * :activeScale:factor);

			root:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
			root:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));
			root:paint(ctx: ctx);
			root:paintOverlay(ctx: ctx);
		};

		app
	}
}
