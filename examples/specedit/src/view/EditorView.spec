#! Package specedit:view
#! Pure declarative MVVM View for SpecEdit built on [SuitApp], [base:scrap], and [base:wardrobe].

Class of BaseView, EditorHost is EditorView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'signal', [BoolEmitter, TextEmitter, SignalBag]],
		['base', 'suit', [SuitApp, InputEvent, KeyCode, KeyMod, Theme]],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', [MenuEntry, UndoHistory]],
		['base', 'wardrobe', [CodeEditorView, FileTreeView]],
		['base', 'wardrobe', 'file', FileDialog],
		['base', 'wardrobe', 'highlighter', Highlighter],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', [AboutDialogView, ConflictAlertDialogView, ConflictBannerView, FileSearchPopoverView, FindReplaceBarView, UndoHistoryPopoverView, WelcomeView]],
		['specedit', 'view', 'settings', SettingsDialogView],
		['specedit', 'viewmodel', [EditorHost, EditorViewModel]]
	];

	EditorViewModel is vm: ();
	Theme is activeTheme: ();
	Scale is activeScale: (factor: 1.0);
	CodeEditorView is editorBody: (text: TextEmitter(initial: ''));
	ScrollView is editorScroll: (child: CodeEditorView(text: TextEmitter(initial: '')));
	TabContainer is tabContainer: ();
	FileTreeView is fileTree: ();
	MenuContext is ctxMenu: ();
	GridFlexH is splitGrid: ();
	NavStack is mainNav: ();
	UndoHistoryPopoverView is undoHistoryView: (vm: EditorViewModel(), editorBody: CodeEditorView(), anchor: Node());
	FindReplaceBarView is findReplaceBar: (vm: EditorViewModel(), editorBody: CodeEditorView());
	FileSearchPopoverView is fileSearchView: (vm: EditorViewModel(), anchor: Node());
	Time is historyClock: ();
	SignalBag is signalBag: ();

	local Function of Theme is buildTheme(ThemePreset is preset, Float is baseTextPt){
		local Theme is t: Theme:forPreset(preset: preset);
		t:sizes:baseTextPt: baseTextPt;
		t:sizes:uiScaleFactor: vm:settingsVm:model:zoomFactor();
		return t;
	}

	replace Function is init(EditorViewModel is vm){
		:vm: vm;
		activeTheme: buildTheme(preset: vm:settingsVm:model:themePreset, baseTextPt: vm:settingsVm:model:baseTextPt);
		activeScale: Scale(factor: 1.0);

		editorBody: CodeEditorView(
			text: vm:documentText,
			filePath: vm:activeFilePath,
			language: vm:activeLanguage,
			wrap: vm:wrapEnabled,
			lineNumbers: vm:lineNumbersEnabled,
			monospace: vm:monospaceEnabled,
			readOnly: vm:conflictVm:readOnlyMode,
			showBackground: BoolEmitter(initial: false),
			cursorStatus: vm:cursorStatus,
			onTextChange: local Function(String is next){
				vm:onDocumentEdited(text: next);
				undoHistoryView:refreshIfOpen();
				findReplaceBar:refreshIfOpen();
			},
			onRightClickMenu: local Function(Int is x, Int is y){ vm:showEditorContextMenu(x: x, y: y); },
			defaultContextMenu: false
		);
		editorBody:setFocused(next: true);
		editorBody:setDocTextDeltaPt(deltaPt: vm:settingsVm:model:docTextDeltaPt);
		editorScroll: ScrollView(child: editorBody, horizontal: !vm:wrapEnabled:current(), compact: true, showEndCaps: true, showJumpButtons: true);
		vm:wrapEnabled:collect(onEmit: local Function(Boolean is wrap){
			editorScroll:setHorizontal(next: !wrap);
		});

		fileTree: FileTreeView(
			minWidthPt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
			onOpenFile: local Function(String is path){ vm:openFiles(paths: Array([path])); }
		);
		if { vm:fileTreeEnabled:current() } then {
			fileTree:matchDocumentPath(filePath: vm:activeFilePath:current());
		}
		undoHistoryView: UndoHistoryPopoverView(vm: vm, editorBody: editorBody, anchor: editorScroll);
		findReplaceBar: FindReplaceBarView(vm: vm, editorBody: editorBody);
		local Column is editorPage: (
			flexFlags: Array([false, true, false]),
			children: Array([
				ConflictBannerView:build(
					vm: :vm:conflictVm,
					onReload: local Function(){ :vm:requestReloadConfirm(); },
					onOverwrite: local Function(){ :vm:requestOverwriteConfirm(); },
					onOpenNew: local Function(){ :vm:openConflictAsNewTab(); }
				),
				undoHistoryView:popover,
				findReplaceBar:container
			])
		);
		tabContainer: TabContainer(
			pages: Array([editorPage]),
			draggable: true,
			closable: true,
			useBackgroundSurface: true,
			contentPaddingPt: 0.0,
			onTabChange: local Function(Int is idx){ vm:selectTab(index: idx); },
			onReorder: local Function(Int is fromIdx, Int is toIdx){ vm:reorderTab(fromIdx: fromIdx, toIdx: toIdx); },
			onRightClickTab: local Function(Int is idx, Int is x, Int is y){ vm:showTabContextMenu(index: idx, x: x, y: y); },
			onCloseTab: local Function(Int is idx){ vm:closeTab(index: idx); }
		);
		vm:bindHost(host: :);
	}

	local Function of Node is buildMainNav(){
		splitGrid: GridFlexH(
			panels: Array([
				GridFlexPanel(
					child: fileTree,
					sizePt: SpecEditNumerics:FILE_TREE_WIDTH_PT,
					minSizePt: SpecEditNumerics:FILE_TREE_MIN_WIDTH_PT,
					maxSizePt: SpecEditNumerics:FILE_TREE_MAX_WIDTH_PT,
					flex: false,
					visible: vm:fileTreeEnabled:current()
				),
				GridFlexPanel(
					child: tabContainer,
					minSizePt: SpecEditNumerics:EDITOR_MIN_WIDTH_PT,
					flex: true
				)
			]),
			spacingPt: SpecEditNumerics:SPLIT_SPACING_PT,
			movable: true
		);
		signalBag:track(
			slot: 'file_tree_visible',
			emitter: vm:fileTreeEnabled,
			collector: vm:fileTreeEnabled:collect(onEmit: local Function(Boolean is visible){
				if { visible } then {
					fileTree:matchDocumentPath(filePath: vm:activeFilePath:current());
				}
				splitGrid:setPanelVisible(index: 0, visible: visible);
			})
		);
		fileSearchView: FileSearchPopoverView(vm: vm, anchor: splitGrid);
		mainNav: NavStack(
			route: vm:activeRoute,
			routes: Array([
				NavRoute(name: SpecEditStrings:ROUTE_WELCOME, child: WelcomeView():build(vm: vm)),
				NavRoute(name: SpecEditStrings:ROUTE_FILES, child: fileSearchView:popover)
			])
		);
		mainNav
	}

	local Function is bindSettingsHandlers(
		SuitApp is app,
		Column is root,
		AboutDialogView is aboutDlg,
		SettingsDialogView is settingsDlg,
		ConflictAlertDialogView is conflictDlg,
		FileDialog is fileDlg
	){
		vm:settingsVm:bindHandlers(
			onThemeChange: local Function(ThemePreset is preset, Float is baseTextPt){
				local Theme is t: buildTheme(preset: preset, baseTextPt: baseTextPt);
				activeTheme: t;
				app:setTheme(theme: t);
				root:applyTheme(theme: t);
				aboutDlg:applyTheme(theme: t);
				settingsDlg:applyTheme(theme: t);
				conflictDlg:applyTheme(theme: t);
				fileDlg:applyTheme(theme: t);
				app:requestUiRedraw();
			},
			onZoomChange: local Function(Float is z){
				activeTheme:sizes:uiScaleFactor: z;
				root:applyTheme(theme: activeTheme);
				root:markLayoutDirty();
				aboutDlg:applyTheme(theme: activeTheme);
				settingsDlg:applyTheme(theme: activeTheme);
				conflictDlg:applyTheme(theme: activeTheme);
				fileDlg:applyTheme(theme: activeTheme);
				app:requestUiRedraw();
			},
			onDocTextDeltaChange: local Function(Float is d){
				editorBody:setDocTextDeltaPt(deltaPt: d);
				app:requestUiRedraw();
			},
			onPinnedChange: local Function(){
				fileTree:markLayoutDirty();
				app:requestUiRedraw();
			},
			onDefaultsChange: local Function(Boolean is mono, Boolean is wrap, Boolean is showTree){
				vm:applyInterfaceDefaults(mono: mono, wrap: wrap, showTree: showTree);
				app:requestUiRedraw();
			},
			onAddLocation: local Function(){ vm:requestPinLocation(); },
			getActiveDir: local Function of String(){ fileTree:rootDir }
		);
	}

	local Function is wireAppCallbacks(SuitApp is app, Column is root){
		app:onInput: local Function(InputEvent is ev){
			local Boolean is handled: false;
			match ev when [
				InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
					if { pressed } then {
						local Boolean is shift: KeyMod:hasShift(mods: mods);
						local Boolean is ctrl: KeyMod:hasCtrl(mods: mods);
						if { key == KeyCode:ESC } then {
							if { fileSearchView:popover:isOpen } then {
								fileSearchView:close();
								handled: true;
							} else if { findReplaceBar:open } then {
								findReplaceBar:close();
								handled: true;
							}
						} else if { key == 292 && vm:hasOpenDocument() } then {
							if { shift } then {
								findReplaceBar:findPrev();
							} else {
								findReplaceBar:findNext();
							}
							handled: true;
						} else if { vm:handleShortcut(key: key, ctrl: ctrl, shift: shift) } then {
							handled: true;
						}
					}
				},
				else: {}
			]
			if { !handled } then {
				handled: root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev);
			}
			if { handled } then {
				app:markInputHandled();
				vm:refreshMenuStates();
				app:requestUiRedraw();
			}
		};

		app:onBeforeRenderUi: local Function(Int is w, Int is h, Float is _scale){
			if { !vm:running:current() } then { app:stop(); return; }
			vm:stepFileMonitor(nowMs: historyClock:nowMs());
			ctxMenu:viewportW: w;
			ctxMenu:viewportH: h;
		};
	}

	Function of SuitApp is build(){
		local Boolean is hadConfig: vm:settingsVm:model:hasPersistedConfig;
		if { !hadConfig } then {
			vm:settingsVm:model:save();
		}

		local SuitApp is app: (
			title: vm:title:current(),
			width: 1024,
			height: 680,
			minWidth: 640,
			minHeight: 420,
			screenWidthRatio: 0.80,
			screenHeightRatio: 0.90,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: vm:icons:appIcon,
			interceptClose: true,
			onCloseRequest: local Function of Boolean(){ return vm:requestWindowClose(); }
		);

		local MenuBar is topBar: (menus: vm:menuBarMenus, useOsMenuBar: true, drawChrome: true);
		local SelectDropdown is syntaxDropdown: (
			compact: true,
			options: vm:syntaxOptionLabels(),
			selectedIndex: vm:syntaxSelectedIndex(),
			onSelect: local Function(Int is idx){
				vm:selectSyntaxByIndex(idx: idx);
				app:requestUiRedraw();
			}
		);
		syntaxDropdown:setVisible(next: vm:hasOpenDocument());
		local Bar is bottomBar: (
			leftText: vm:cursorStatus,
			rightWidgets: Array([syntaxDropdown])
		);
		signalBag:track(
			slot: 'syntax_status',
			emitter: vm:syntaxStatus,
			collector: vm:syntaxStatus:collect(onEmit: local Function(String is _next){
				syntaxDropdown:options: vm:syntaxOptionLabels();
				syntaxDropdown:selectedIndex: vm:syntaxSelectedIndex();
				syntaxDropdown:setVisible(next: vm:hasOpenDocument());
				syntaxDropdown:updatePopupHeight();
				syntaxDropdown:markLayoutDirty();
				topBar:markLayoutDirty();
				app:requestUiRedraw();
			})
		);

		local Tooltip is tipOverlay: ();
		ctxMenu: MenuContext();
		ctxMenu:registerShared();
		local Column is root: (
			gapPt: 0.0,
			flexFlags: Array([false, true, false, false, false]),
			children: Array([
				topBar,
				buildMainNav(),
				bottomBar,
				tipOverlay,
				ctxMenu
			])
		);
		tipOverlay:setTarget(root: root);
		root:applyTheme(theme: activeTheme);
		root:setScale(scale: activeScale);
		app:setRoot(root: root);
		app:setTheme(theme: activeTheme);
		app:setMenuBar(menuBar: topBar);

		local AboutDialogView is aboutDlg: (vm: vm:aboutVm, icons: vm:icons);
		local SettingsDialogView is settingsDlg: (vm: vm:settingsVm);
		local ConflictAlertDialogView is conflictDlg: (vm: vm:conflictVm);
		local FileDialog is fileDlg: (
			open: vm:fileDialogOpen,
			saveMode: vm:fileDialogSaveMode,
			directoryMode: vm:fileDialogDirMode,
			dialogTitle: vm:fileDialogTitle,
			suggestedName: vm:fileDialogSuggestedName,
			allowMultiple: vm:allowMultipleFiles,
			onSelect: local Function(Array of String is paths){ vm:onFileDialogSelected(paths: paths); },
			onCancel: local Function(){ vm:cancelOpen(); }
		);
		aboutDlg:applyTheme(theme: activeTheme);
		settingsDlg:applyTheme(theme: activeTheme);
		conflictDlg:applyTheme(theme: activeTheme);
		fileDlg:applyTheme(theme: activeTheme);
		app:addDialog(dlg: aboutDlg);
		app:addDialog(dlg: settingsDlg);
		app:addDialog(dlg: conflictDlg);
		app:addDialog(dlg: fileDlg);

		bindSettingsHandlers(
			app: app,
			root: root,
			aboutDlg: aboutDlg,
			settingsDlg: settingsDlg,
			conflictDlg: conflictDlg,
			fileDlg: fileDlg
		);
		wireAppCallbacks(app: app, root: root);

		app
	}

	replace Function is onTabsChanged(Array of String is labels, Int is selectedIdx){
		tabContainer:setTabs(titles: labels, selectedIndex: selectedIdx);
	}

	replace Function is onDirtyPathsChanged(Array of String is paths){
		fileTree:setDirtyPaths(paths: paths);
	}

	replace Function is onFileTreeRefresh(){
		fileTree:refreshOpenNodes();
	}

	replace Function is onMatchFileTreeToDocument(String is path){
		fileTree:matchDocumentPath(filePath: path);
	}

	replace Function is onUndoHistoryChanged(UndoHistory is next){
		editorBody:setUndoHistory(next: next);
	}

	replace Function is onUndoLimitChanged(Int is limit){
		editorBody:setUndoLimit(maxSteps: limit);
	}

	replace Function is onRestoreHistoryIndex(Int is index){
		editorBody:restoreHistoryIndex(index: index);
	}

	replace Function of String is syntaxName(String is langOverride, String is path){
		editorBody:highlighterFor(langOverride: langOverride, path: path):displayName()
	}

	replace Function of Array of String is syntaxIds(){
		local Array of String is ids: Array();
		editorBody:registeredHighlighters():each(action: local Function(Highlighter is h){
			ids:add(item: h:languageId());
		});
		return ids;
	}

	replace Function of Array of String is syntaxNames(){
		local Array of String is names: Array();
		editorBody:registeredHighlighters():each(action: local Function(Highlighter is h){
			names:add(item: h:displayName());
		});
		return names;
	}

	replace Function is onContextMenu(Int is x, Int is y, Array of MenuEntry is items){
		ctxMenu:open(x: x, y: y, items: items);
		ctxMenu:invalidate();
	}

	replace Function is onUndo(){
		editorBody:undo();
		undoHistoryView:refreshIfOpen();
	}

	replace Function is onRedo(){
		editorBody:redo();
		undoHistoryView:refreshIfOpen();
	}

	replace Function is onToggleUndoHistory(){
		undoHistoryView:toggle();
	}

	replace Function is onRefreshUndoHistory(){
		undoHistoryView:refresh();
	}

	replace Function is onCopy(){ editorBody:copySelection(); }
	replace Function is onCut(){ editorBody:cutSelection(); }
	replace Function is onPaste(){ editorBody:pasteText(); }
	replace Function is onSelectAll(){ editorBody:selectAll(); }
	replace Function is onFind(){ findReplaceBar:openFind(); }
	replace Function is onReplace(){ findReplaceBar:openReplace(); }
	replace Function is onFindNext(){ findReplaceBar:findNext(); }
	replace Function is onFindPrev(){ findReplaceBar:findPrev(); }
	replace Function is onFileSearch(){
		fileSearchView:open(activeFilePath: vm:activeFilePath:current(), treeRootDir: fileTree:rootDir);
	}
	replace Function is onJumpToLocation(Int is line, Int is col, Int is length){
		editorBody:selectRange(startLine: line, startCol: col, endLine: line, endCol: col + length);
		editorBody:setFocused(next: true);
	}
	replace Function of Boolean is canUndo(){ editorBody:canUndo() }
	replace Function of Boolean is canRedo(){ editorBody:canRedo() }
	replace Function of Boolean is canCopy(){ editorBody:hasSelectedText() }
	replace Function of Boolean is canPaste(){ editorBody:hasClipboardText() }
}
