#! Package specwidgets:coordinator
#! Root CIMV Coordinator for the Spectacular Widgets editor application.

## Orchestrates document state, selection, canvas zoom/drag, inspector mutations, file I/O, and Run mode.
Class of
	ISpecWidgetsCoordinator,
	IWelcomeCoordinator,
	IItemListCoordinator,
	ICanvasCoordinator,
	IInspectorCoordinator
is SpecWidgetsCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, StrokeStyle]],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['specwidgets', 'model', [
			CanvasHandleKind, ItemPlacement, SurfaceFillKind, WidgetAlign, WidgetDoc,
			WidgetItem, WidgetItemKind, WidgetJsonCodec, WidgetMenuItem, WidgetMenuItemKind,
			WidgetNavKey, WidgetTextAlign
		]],
		['specwidgets', 'util', [SpecWidgetsConsts, SpecWidgetsStrings]],
		['specwidgets', 'coordinator', [AboutCoordinator, FileDialogCoordinator, InspectorEmitters]],
		['specwidgets', 'coordinator', 'interfaces', [
			IAboutCoordinator, ICanvasCoordinator, IFileDialogCoordinator, IInspectorCoordinator,
			IItemListCoordinator, IRecentStore, IRunnerHost, ISpecWidgetsCoordinator,
			IWelcomeCoordinator, IWidgetFileStore, NoOpRunnerHost
		]]
	];

	IWidgetFileStore is fileStore;
	IRecentStore is recentStore;
	IRunnerHost is runnerHost;

	local FileDialogCoordinator is fileDlg: ();
	local AboutCoordinator is aboutDlg: ();
	local InspectorEmitters is insp: ();

	local WidgetDoc is doc: ();
	local String is activeFilePath: '';
	local Int is selItemIdx: -1;
	local Int is selPlacementIdx: 0;
	local Boolean is varsPanelActive: false;
	local Int is selVarIdx: -1;
	local String is pendingVarKey: '';
	local Array of Int is multiSelIndices: Array();
	local Float is zoom: SpecWidgetsConsts:ZOOM_DEFAULT;
	local CanvasHandleKind is activeHandle: CanvasHandleKind:NONE;
	local Float is dragOffsetX: 0.0;
	local Float is dragOffsetY: 0.0;
	local Float is dragAnchorX: 0.0;
	local Float is dragAnchorY: 0.0;
	local Array of WidgetItem is clipboardItemSlot: Array();
	local Array of String is recentList: Array();
	local Array of String is undoStack: Array();
	local Array of String is redoStack: Array();
	local Boolean is dirtyFlag: false;

	local BoolEmitter is welcomeVisibleEm: (initial: true);
	local BoolEmitter is editorVisibleEm: (initial: false);
	local StringListEmitter is recentFilesEm: ();
	local BoolEmitter is recentEmptyEm: (initial: true);
	local Int is docRevVal: 0;
	local Array of BoolEmitter is recentSlotVisEms: Array();
	local Array of TextEmitter is recentSlotLabelEms: Array();
	local StringListEmitter is itemLabelsEm: ();
	local IntEmitter is selectedRowEm: (initial: 0);
	local IntEmitter is canvasRevEm: (initial: 1);
	local TextEmitter is zoomLabelEm: (initial: '100%');
	local TextEmitter is runBtnLabelEm: (initial: SpecWidgetsStrings:BTN_RUN);
	local TextEmitter is statusTextEm: (initial: SpecWidgetsStrings:UNTITLED_NAME);
	local TextEmitter is windowTitleEm: (initial: SpecWidgetsStrings:APP_TITLE);

	Function is onRequestExit: local Function(){};

	replace Function is init(IWidgetFileStore is fileStore, IRecentStore is recentStore, IRunnerHost is runnerHost){
		:fileStore: fileStore;
		:recentStore: recentStore;
		:runnerHost: runnerHost;
		local Int is ri: 0;
		while { ri < SpecWidgetsConsts:MAX_RECENT_FILES } {
			recentSlotVisEms:add(item: BoolEmitter(initial: false));
			recentSlotLabelEms:add(item: TextEmitter(initial: ''));
			ri: ri + 1;
		}
		recentList: recentStore:loadRecent();
		syncRecentEmitters();
		refreshAll();
	}

	## Clears host and exit callback references on teardown to break retain cycles.
	Function is destroy(){
		runnerHost:stopRun();
		runnerHost: NoOpRunnerHost() as IRunnerHost;
		onRequestExit: local Function(){};
	}

	## Sub-coordinator accessors.
	replace Function of IWelcomeCoordinator is welcome(){ return :; }
	replace Function of IItemListCoordinator is itemList(){ return :; }
	replace Function of ICanvasCoordinator is canvas(){ return :; }
	replace Function of IInspectorCoordinator is inspector(){ return :; }
	replace Function of IAboutCoordinator is about(){ return aboutDlg; }
	replace Function of IFileDialogCoordinator is fileDialog(){ return fileDlg; }

	## Shell emitters.
	replace Function of BoolEmitter is isWelcomeVisible(){ return welcomeVisibleEm; }
	replace Function of BoolEmitter is isEditorVisible(){ return editorVisibleEm; }
	replace Function of StringListEmitter is recentFiles(){ return recentFilesEm; }
	replace Function of BoolEmitter is isRecentEmpty(){ return recentEmptyEm; }
	replace Function of BoolEmitter is recentSlotVisible(Int is index){
		if { index < 0 || index >= recentSlotVisEms:length() } then { return BoolEmitter(initial: false); }
		return recentSlotVisEms:get(index: index);
	}
	replace Function of TextEmitter is recentSlotLabel(Int is index){
		if { index < 0 || index >= recentSlotLabelEms:length() } then { return TextEmitter(initial: ''); }
		return recentSlotLabelEms:get(index: index);
	}
	replace Function of TextEmitter is windowTitle(){ return windowTitleEm; }
	replace Function of TextEmitter is runButtonLabel(){ return runBtnLabelEm; }
	replace Function of TextEmitter is statusText(){ return statusTextEm; }

	replace Function of Array of WidgetMenuItem is topMenuBarMenus(){
		local Array of WidgetMenuItem is recentChildren: Array();
		local Int is ri: 0;
		while { ri < recentList:length() } {
			local Int is capIdx: ri;
			recentChildren:add(item: WidgetMenuItem(
				label: recentList:get(index: ri),
				onSelect: local Function(){ openRecentAt(index: capIdx); }
			));
			ri: ri + 1;
		}
		if { recentChildren:length() == 0 } then {
			recentChildren:add(item: WidgetMenuItem(label: SpecWidgetsStrings:RECENT_EMPTY, enabled: false));
		}
		local WidgetMenuItem is fileMenu: (
			label: SpecWidgetsStrings:MENU_FILE,
			children: Array([
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_NEW, shortcut: 'Ctrl+N', onSelect: newWidget),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_OPEN, shortcut: 'Ctrl+O', onSelect: requestOpen),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_OPEN_RECENT, children: recentChildren),
				WidgetMenuItem(kind: WidgetMenuItemKind:SEPARATOR),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_SAVE, shortcut: 'Ctrl+S', onSelect: saveWidget),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_SAVE_AS, shortcut: 'Ctrl+Shift+S', onSelect: requestSaveAs),
				WidgetMenuItem(kind: WidgetMenuItemKind:SEPARATOR),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_EXIT, onSelect: exitApp)
			])
		);
		local WidgetMenuItem is editMenu: (
			label: SpecWidgetsStrings:MENU_EDIT,
			children: Array([
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_UNDO, shortcut: 'Ctrl+Z', onSelect: undo),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_REDO, shortcut: 'Ctrl+Shift+Z', onSelect: redo),
				WidgetMenuItem(kind: WidgetMenuItemKind:SEPARATOR),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_COPY, shortcut: 'Ctrl+C', onSelect: copySelected),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_PASTE, shortcut: 'Ctrl+V', onSelect: pasteItem),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_DUPLICATE, shortcut: 'Ctrl+D', onSelect: duplicateSelected),
				WidgetMenuItem(kind: WidgetMenuItemKind:SEPARATOR),
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_DELETE, shortcut: 'Delete', onSelect: deleteSelected)
			])
		);
		local WidgetMenuItem is helpMenu: (
			label: SpecWidgetsStrings:MENU_HELP,
			children: Array([
				WidgetMenuItem(label: SpecWidgetsStrings:ITEM_ABOUT, onSelect: aboutDlg:open)
			])
		);
		return Array([fileMenu, editMenu, helpMenu]);
	}

	local Function is resetVariableState(){
		varsPanelActive: false;
		selVarIdx: -1;
		pendingVarKey: '';
		insp:newVarKey:emit(value: '');
	}

	## Welcome & File actions.
	replace Function is newWidget(){
		doc: WidgetDoc();
		activeFilePath: '';
		resetVariableState();
		setSingleSelection(itemIdx: -1, placementIdx: 0);
		zoom: SpecWidgetsConsts:ZOOM_DEFAULT;
		undoStack: Array();
		redoStack: Array();
		dirtyFlag: false;
		enterEditor();
	}

	replace Function is requestOpen(){
		fileDlg:showOpen(onSelect: openPath);
	}

	replace Function is openRecentAt(Int is index){
		if { index < 0 || index >= recentList:length() } then { return; }
		openPath(path: recentList:get(index: index));
	}

	replace Function is removeRecentAt(Int is index){
		if { index < 0 || index >= recentList:length() } then { return; }
		recentList:removeAt(index: index);
		recentStore:saveRecent(paths: recentList);
		syncRecentEmitters();
	}

	Function is openPath(String is path){
		if { path:length() == 0 } then { return; }
		doc: fileStore:readDoc(path: path);
		activeFilePath: path;
		resetVariableState();
		setSingleSelection(itemIdx: -1, placementIdx: 0);
		undoStack: Array();
		redoStack: Array();
		dirtyFlag: false;
		recordRecent(path: path);
		enterEditor();
	}

	replace Function is saveWidget(){
		if { activeFilePath:length() == 0 } then {
			requestSaveAs();
			return;
		}
		if { fileStore:writeDoc(path: activeFilePath, doc: doc) } then {
			dirtyFlag: false;
			recordRecent(path: activeFilePath);
			updateWindowTitle();
			updateStatusText();
		}
	}

	replace Function is requestSaveAs(){
		local String is suggested: if({ activeFilePath:length() > 0 }, { activeFilePath }, { SpecWidgetsStrings:UNTITLED_NAME });
		fileDlg:showSave(suggestedName: suggested, onSelect: saveAsPath);
	}

	Function is saveAsPath(String is path){
		if { path:length() == 0 } then { return; }
		local String is finalPath: if({ path:endsWith(suffix: '.json') }, { path }, { path . '.json' });
		activeFilePath: finalPath;
		saveWidget();
	}

	replace Function is exitApp(){
		runnerHost:stopRun();
		onRequestExit();
	}

	## Edit menu intents.
	replace Function is undo(){
		if { undoStack:length() == 0 } then { return; }
		redoStack:add(item: WidgetJsonCodec():encodeDoc(doc: doc));
		local String is prevJson: undoStack:pop(default: '');
		doc: WidgetJsonCodec():decodeDoc(jsonText: prevJson);
		local Int is nextSel: if({ selItemIdx >= doc:items:length() }, { doc:items:length() - 1 }, { selItemIdx });
		setSingleSelection(itemIdx: nextSel, placementIdx: 0);
		dirtyFlag: true;
		updateWindowTitle();
		updateStatusText();
		refreshAll();
		runnerHost:syncDoc(doc: doc);
	}

	replace Function is redo(){
		if { redoStack:length() == 0 } then { return; }
		undoStack:add(item: WidgetJsonCodec():encodeDoc(doc: doc));
		local String is nextJson: redoStack:pop(default: '');
		doc: WidgetJsonCodec():decodeDoc(jsonText: nextJson);
		local Int is nextSel: if({ selItemIdx >= doc:items:length() }, { doc:items:length() - 1 }, { selItemIdx });
		setSingleSelection(itemIdx: nextSel, placementIdx: 0);
		dirtyFlag: true;
		updateWindowTitle();
		updateStatusText();
		refreshAll();
		runnerHost:syncDoc(doc: doc);
	}

	replace Function is copySelected(){
		if { selItemIdx < 0 || selItemIdx >= doc:items:length() } then { return; }
		clipboardItemSlot:clear();
		clipboardItemSlot:add(item: doc:items:get(index: selItemIdx):clone(newId: 0));
		statusTextEm:emit(value: 'Copied item');
	}

	replace Function is pasteItem(){
		if { clipboardItemSlot:length() == 0 } then { return; }
		pushUndoSnapshot();
		local WidgetItem is cloned: clipboardItemSlot:get(index: 0):clone(newId: doc:allocateId());
		cloned:name: "{{cloned:name}} Copy";
		cloned:placements:each(action: local Function(ItemPlacement is p){
			p:x: p:x + 16.0;
			p:y: p:y + 16.0;
		});
		if { cloned:kind == WidgetItemKind:LINE } then {
			cloned:endX: cloned:endX + 16.0;
			cloned:endY: cloned:endY + 16.0;
		}
		doc:items:add(item: cloned);
		setSingleSelection(itemIdx: doc:items:length() - 1, placementIdx: 0);
		notifyDocMutated();
	}

	replace Function is duplicateSelected(){
		if { selItemIdx < 0 || selItemIdx >= doc:items:length() } then { return; }
		pushUndoSnapshot();
		local Int is nextP: doc:duplicatePlacement(itemIndex: selItemIdx);
		if { nextP >= 0 } then {
			selPlacementIdx: nextP;
			notifyDocMutated();
		}
	}

	replace Function is deleteSelected(){
		if { !hasSelectedItem() && multiSelIndices:length() == 0 } then { return; }
		pushUndoSnapshot();
		if { multiSelIndices:length() > 1 } then {
			local Int is i: doc:items:length() - 1;
			while { i >= 0 } {
				if { isMultiSelected(itemIdx: i) } then {
					doc:removeItemAt(itemIndex: i);
				}
				i: i - 1;
			}
			local Int is nextIdx: if({ doc:items:length() > 0 }, { 0 }, { -1 });
			setSingleSelection(itemIdx: nextIdx, placementIdx: 0);
			notifyDocMutated();
			return;
		}
		if { doc:removeItemAt(itemIndex: selItemIdx) } then {
			local Int is nextIdx: selItemIdx;
			if { nextIdx >= doc:items:length() } then {
				nextIdx: doc:items:length() - 1;
			}
			setSingleSelection(itemIdx: nextIdx, placementIdx: 0);
			notifyDocMutated();
		}
	}

	## Run mode.
	replace Function is toggleRun(){
		if { runnerHost:isRunActive() } then {
			runnerHost:stopRun();
			runBtnLabelEm:emit(value: SpecWidgetsStrings:BTN_RUN);
			return;
		}
		if { runnerHost:startRun(doc: doc) } then {
			runBtnLabelEm:emit(value: SpecWidgetsStrings:BTN_CLOSE_RUN);
		}
	}

	replace Function is pollRunState(){
		if { !runnerHost:isRunActive() && runBtnLabelEm:current() != SpecWidgetsStrings:BTN_RUN } then {
			runBtnLabelEm:emit(value: SpecWidgetsStrings:BTN_RUN);
		}
	}

	## IItemListCoordinator.
	replace Function of StringListEmitter is itemLabels(){ return itemLabelsEm; }
	replace Function of IntEmitter is selectedRowIndex(){ return selectedRowEm; }

	replace Function is selectRow(Int is idx){
		if { idx <= 1 } then {
			varsPanelActive: idx == 1;
			setSingleSelection(itemIdx: -1, placementIdx: 0);
		} else {
			local Int is itemIdx: idx - 2;
			if { itemIdx < doc:items:length() } then {
				setSingleSelection(itemIdx: itemIdx, placementIdx: 0);
			}
		}
		refreshSelection();
	}

	replace Function of Array of WidgetMenuItem is itemContextMenuItems(Int is idx){
		selectRow(idx: idx);
		if { idx < 2 } then { return Array(); }
		return Array([
			WidgetMenuItem(label: SpecWidgetsStrings:ITEM_COPY, shortcut: 'Ctrl+C', onSelect: copySelected),
			WidgetMenuItem(label: SpecWidgetsStrings:ITEM_PASTE, shortcut: 'Ctrl+V', onSelect: pasteItem),
			WidgetMenuItem(label: SpecWidgetsStrings:ITEM_DUPLICATE, shortcut: 'Ctrl+D', onSelect: duplicateSelected),
			WidgetMenuItem(kind: WidgetMenuItemKind:SEPARATOR),
			WidgetMenuItem(label: SpecWidgetsStrings:ITEM_DELETE, shortcut: 'Delete', onSelect: deleteSelected)
		]);
	}

	replace Function is reorderRow(Int is fromIdx, Int is toIdx){
		if { fromIdx < 2 || toIdx < 2 || fromIdx == toIdx } then {
			rebuildItemLabels();
			return;
		}
		local Int is fromItem: fromIdx - 2;
		local Int is toItem: toIdx - 2;
		if { fromItem >= doc:items:length() || toItem >= doc:items:length() } then {
			rebuildItemLabels();
			return;
		}
		pushUndoSnapshot();
		local WidgetItem is moved: doc:items:removeAt(index: fromItem, default: WidgetItem());
		local Array of WidgetItem is next: Array();
		local Int is i: 0;
		while { i <= doc:items:length() } {
			if { i == toItem } then { next:add(item: moved); }
			if { i < doc:items:length() } then { next:add(item: doc:items:get(index: i)); }
			i: i + 1;
		}
		doc:items: next;
		setSingleSelection(itemIdx: toItem, placementIdx: 0);
		notifyDocMutated();
	}

	replace Function is addSurface(){
		pushUndoSnapshot();
		setSingleSelection(itemIdx: doc:addSurface(), placementIdx: 0);
		notifyDocMutated();
	}

	replace Function is addLine(){
		pushUndoSnapshot();
		setSingleSelection(itemIdx: doc:addLine(), placementIdx: 0);
		notifyDocMutated();
	}

	replace Function is addText(){
		pushUndoSnapshot();
		setSingleSelection(itemIdx: doc:addText(), placementIdx: 0);
		notifyDocMutated();
	}

	## ICanvasCoordinator.
	replace Function of IntEmitter is canvasRevision(){ return canvasRevEm; }
	replace Function of Int is docRevision(){ return docRevVal; }
	replace Function of TextEmitter is zoomLabel(){ return zoomLabelEm; }
	replace Function of Float is zoomFactor(){ return zoom; }
	replace Function of WidgetDoc is currentDoc(){ return doc; }
	replace Function of Int is canvasDocWidthPt(){ return doc:widthPt; }
	replace Function of Int is canvasDocHeightPt(){ return doc:heightPt; }
	replace Function of Int is selectedItemIndex(){ return selItemIdx; }
	replace Function of Int is selectedPlacementIndex(){ return selPlacementIdx; }
	replace Function of Array of Int is selectedItemIndices(){ return multiSelIndices; }

	replace Function is zoomIn(){
		zoom: min(a: SpecWidgetsConsts:ZOOM_MAX, b: zoom + SpecWidgetsConsts:ZOOM_STEP);
		refreshCanvasAndZoom();
	}

	replace Function is zoomOut(){
		zoom: max(a: SpecWidgetsConsts:ZOOM_MIN, b: zoom - SpecWidgetsConsts:ZOOM_STEP);
		refreshCanvasAndZoom();
	}

	replace Function of Boolean is onKeyInput(WidgetNavKey is key, Boolean is pressed){
		if { !pressed } then { return false; }
		if { key == WidgetNavKey:LEFT } then { nudgeSelected(dirX: -1.0, dirY: 0.0); return true; }
		if { key == WidgetNavKey:RIGHT } then { nudgeSelected(dirX: 1.0, dirY: 0.0); return true; }
		if { key == WidgetNavKey:UP } then { nudgeSelected(dirX: 0.0, dirY: -1.0); return true; }
		if { key == WidgetNavKey:DOWN } then { nudgeSelected(dirX: 0.0, dirY: 1.0); return true; }
		return false;
	}

	replace Function of Boolean is onScrollInput(Int is axis, Int is delta, Boolean is zoomModHeld){
		if { axis == 0 && delta != 0 && zoomModHeld } then {
			if { delta < 0 } then { zoomIn(); } else { zoomOut(); }
			return true;
		}
		return false;
	}

	replace Function is beginCanvasDrag(Float is wx, Float is wy, Float is handleTolPt, Boolean is shiftHeld: false){
		if { !shiftHeld && hasSelectedItem() && multiSelIndices:length() <= 1 } then {
			local CanvasHandleKind is h: doc:hitTestHandle(
				itemIndex: selItemIdx,
				placementIndex: selPlacementIdx,
				wx: wx,
				wy: wy,
				tolPt: handleTolPt
			);
			if { h != CanvasHandleKind:NONE } then {
				pushUndoSnapshot();
				local WidgetItem is it: doc:items:get(index: selItemIdx);
				local ItemPlacement is p: it:placements:get(index: selPlacementIdx);
				activeHandle: h;
				dragAnchorX: if({ it:kind == WidgetItemKind:LINE }, { it:lineEndXFor(p: p) }, { p:x + it:width });
				dragAnchorY: if({ it:kind == WidgetItemKind:LINE }, { it:lineEndYFor(p: p) }, { p:y + it:height });
				return;
			}
		}

		local [Int] is hit: doc:hitTest(wx: wx, wy: wy);
		local Int is hitItem: hit:get(index: 0, default: -1);
		local Int is hitLoc: hit:get(index: 1, default: 0);
		local Int is useLoc: if({ hitLoc >= 0 }, { hitLoc }, { 0 });

		if { shiftHeld } then {
			if { hitItem >= 0 } then {
				toggleMultiSelection(itemIdx: hitItem, placementIdx: useLoc);
				refreshSelection();
			}
			activeHandle: CanvasHandleKind:NONE;
			return;
		}

		if { hitItem >= 0 && isMultiSelected(itemIdx: hitItem) && multiSelIndices:length() > 1 } then {
			selItemIdx: hitItem;
			selPlacementIdx: useLoc;
		} else {
			setSingleSelection(itemIdx: hitItem, placementIdx: useLoc);
		}
		if { hasSelectedItem() } then {
			pushUndoSnapshot();
			local WidgetItem is it: doc:items:get(index: selItemIdx);
			local ItemPlacement is p: it:placements:get(index: selPlacementIdx);
			activeHandle: CanvasHandleKind:MOVE;
			dragOffsetX: wx - p:x;
			dragOffsetY: wy - p:y;
		} else {
			activeHandle: CanvasHandleKind:NONE;
		}
		refreshSelection();
	}

	replace Function is dragCanvasTo(Float is wx, Float is wy){
		if { activeHandle == CanvasHandleKind:NONE || !hasSelectedItem() } then { return; }
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { selPlacementIdx < 0 || selPlacementIdx >= it:placements:length() } then { return; }
		local ItemPlacement is p: it:placements:get(index: selPlacementIdx);
		local Float is sx: doc:snapCoord(coord: wx);
		local Float is sy: doc:snapCoord(coord: wy);

		match activeHandle when [
			CanvasHandleKind:MOVE: {
				local Float is nextX: doc:snapCoord(coord: wx - dragOffsetX);
				local Float is nextY: doc:snapCoord(coord: wy - dragOffsetY);
				local Float is dx: nextX - p:x;
				local Float is dy: nextY - p:y;
				p:x: nextX;
				p:y: nextY;
				syncLinePlacementMove(it: it, pi: selPlacementIdx, p: p, dx: dx, dy: dy);
				if { multiSelIndices:length() > 1 && (dx != 0.0 || dy != 0.0) } then {
					multiSelIndices:each(action: local Function(Int is midx){
						if { midx != selItemIdx && midx >= 0 && midx < doc:items:length() } then {
							local WidgetItem is mit: doc:items:get(index: midx);
							if { mit:placements:length() > 0 } then {
								local ItemPlacement is mp: mit:placements:get(index: 0);
								mp:x: mp:x + dx;
								mp:y: mp:y + dy;
								syncLinePlacementMove(it: mit, pi: 0, p: mp, dx: dx, dy: dy);
							}
						}
					});
				}
			},
			CanvasHandleKind:SURF_SE: {
				it:width: max(a: 8.0, b: sx - p:x);
				it:height: max(a: 8.0, b: sy - p:y);
			},
			CanvasHandleKind:SURF_NW: {
				local Float is nx: min(a: sx, b: dragAnchorX - 8.0);
				local Float is ny: min(a: sy, b: dragAnchorY - 8.0);
				p:x: nx;
				p:y: ny;
				it:width: dragAnchorX - nx;
				it:height: dragAnchorY - ny;
			},
			CanvasHandleKind:SURF_NE: {
				local Float is ny: min(a: sy, b: dragAnchorY - 8.0);
				p:y: ny;
				it:width: max(a: 8.0, b: sx - p:x);
				it:height: dragAnchorY - ny;
			},
			CanvasHandleKind:SURF_SW: {
				local Float is nx: min(a: sx, b: dragAnchorX - 8.0);
				p:x: nx;
				it:width: dragAnchorX - nx;
				it:height: max(a: 8.0, b: sy - p:y);
			},
			CanvasHandleKind:SURF_RADIUS: {
				local Float is maxR: min(a: it:width, b: it:height) * 0.5;
				local Float is rawR: max(a: 0.0, b: min(a: maxR, b: wy - p:y));
				it:cornerRadius: ((rawR + 0.5) as Int) as Float;
			},
			CanvasHandleKind:LINE_START: {
				p:x: sx;
				p:y: sy;
			},
			CanvasHandleKind:LINE_END: {
				p:hasEnd: true;
				p:endX: sx;
				p:endY: sy;
				if { selPlacementIdx == 0 } then {
					it:endX: sx;
					it:endY: sy;
				}
			},
			CanvasHandleKind:TEXT_SIZE: {
				it:fontSize: max(a: 8.0, b: min(a: 256.0, b: (wy - p:y) / 1.3));
			},
			else: {}
		]
		notifyDocMutated();
	}

	replace Function is endCanvasDrag(){
		activeHandle: CanvasHandleKind:NONE;
	}

	replace Function is nudgeSelected(Float is dirX, Float is dirY){
		if { !hasSelectedItem() } then { return; }
		local Float is step: if({ doc:snapEnabled && doc:gridSizePt > 0 }, { doc:gridSizePt as Float }, { 1.0 });
		local Float is dx: dirX * step;
		local Float is dy: dirY * step;
		pushUndoSnapshot();
		if { multiSelIndices:length() > 1 } then {
			multiSelIndices:each(action: local Function(Int is midx){
				if { midx >= 0 && midx < doc:items:length() } then {
					local WidgetItem is mit: doc:items:get(index: midx);
					if { mit:placements:length() > 0 } then {
						local Int is pi: if({ midx == selItemIdx && selPlacementIdx >= 0 && selPlacementIdx < mit:placements:length() }, { selPlacementIdx }, { 0 });
						local ItemPlacement is mp: mit:placements:get(index: pi);
						mp:x: mp:x + dx;
						mp:y: mp:y + dy;
						syncLinePlacementMove(it: mit, pi: pi, p: mp, dx: dx, dy: dy);
					}
				}
			});
			notifyDocMutated();
			return;
		}
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { selPlacementIdx < 0 || selPlacementIdx >= it:placements:length() } then { return; }
		local ItemPlacement is p: it:placements:get(index: selPlacementIdx);
		p:x: p:x + dx;
		p:y: p:y + dy;
		syncLinePlacementMove(it: it, pi: selPlacementIdx, p: p, dx: dx, dy: dy);
		notifyDocMutated();
	}

	local Function is syncLinePlacementMove(WidgetItem is it, Int is pi, ItemPlacement is p, Float is dx, Float is dy){
		if { it:kind != WidgetItemKind:LINE } then { return; }
		if { p:hasEnd } then {
			p:endX: p:endX + dx;
			p:endY: p:endY + dy;
		}
		if { pi == 0 } then {
			it:endX: it:endX + dx;
			it:endY: it:endY + dy;
		}
	}

	local Function is setSingleSelection(Int is itemIdx, Int is placementIdx){
		selItemIdx: itemIdx;
		selPlacementIdx: placementIdx;
		multiSelIndices: Array();
		if { itemIdx >= 0 } then {
			multiSelIndices:add(item: itemIdx);
		}
	}

	local Function of Boolean is isMultiSelected(Int is itemIdx){
		local Int is i: 0;
		while { i < multiSelIndices:length() } {
			if { multiSelIndices:get(index: i) == itemIdx } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function is toggleMultiSelection(Int is itemIdx, Int is placementIdx){
		local Array of Int is next: Array();
		local Boolean is removed: false;
		local Int is i: 0;
		while { i < multiSelIndices:length() } {
			local Int is cur: multiSelIndices:get(index: i);
			if { cur == itemIdx } then {
				removed: true;
			} else {
				next:add(item: cur);
			}
			i: i + 1;
		}
		if { !removed } then {
			next:add(item: itemIdx);
			selItemIdx: itemIdx;
			selPlacementIdx: placementIdx;
		} else {
			if { next:length() > 0 } then {
				selItemIdx: next:get(index: next:length() - 1);
				selPlacementIdx: 0;
			} else {
				selItemIdx: -1;
				selPlacementIdx: 0;
			}
		}
		multiSelIndices: next;
	}

	## IInspectorCoordinator emitters.
	replace Function of BoolEmitter is showWidgetProps(){ return insp:showWidgetProps; }
	replace Function of BoolEmitter is showWidgetVars(){ return insp:showWidgetVars; }
	replace Function of BoolEmitter is showItemProps(){ return insp:showItemProps; }
	replace Function of BoolEmitter is showSurfaceProps(){ return insp:showSurfaceProps; }
	replace Function of BoolEmitter is showGradientProps(){ return insp:showGradientProps; }
	replace Function of BoolEmitter is showLineProps(){ return insp:showLineProps; }
	replace Function of BoolEmitter is showTextProps(){ return insp:showTextProps; }
	replace Function of BoolEmitter is showControlKeyProp(){ return insp:showControlKeyProp; }
	replace Function of TextEmitter is docWidgetName(){ return insp:docWidgetName; }
	replace Function of FloatEmitter is docWidthPt(){ return insp:docWidthPt; }
	replace Function of FloatEmitter is docHeightPt(){ return insp:docHeightPt; }
	replace Function of FloatEmitter is docGridSizePt(){ return insp:docGridSizePt; }
	replace Function of BoolEmitter is docSnapEnabled(){ return insp:docSnapEnabled; }
	replace Function of BoolEmitter is docShowGrid(){ return insp:docShowGrid; }
	replace Function of FloatEmitter is docGridOpacity(){ return insp:docGridOpacity; }
	replace Function of TextEmitter is docGridOpacityText(){ return insp:docGridOpacityText; }
	replace Function of StringListEmitter is variableKeys(){ return insp:variableKeys; }
	replace Function of IntEmitter is selectedVarRow(){ return insp:selectedVarRow; }
	replace Function of TextEmitter is newVarKey(){ return insp:newVarKey; }
	replace Function of StringListEmitter is varDropdownOptions(){ return insp:varDropdownOptions; }
	replace Function of BoolEmitter is showVarDropdowns(){ return insp:showVarDropdowns; }
	replace Function of TextEmitter is itemName(){ return insp:itemName; }
	replace Function of TextEmitter is placementSummary(){ return insp:placementSummary; }
	replace Function of FloatEmitter is placementX(){ return insp:placementX; }
	replace Function of FloatEmitter is placementY(){ return insp:placementY; }
	replace Function of FloatEmitter is surfWidth(){ return insp:surfWidth; }
	replace Function of FloatEmitter is surfHeight(){ return insp:surfHeight; }
	replace Function of FloatEmitter is surfRadius(){ return insp:surfRadius; }
	replace Function of IntEmitter is surfFillKindIdx(){ return insp:surfFillKindIdx; }
	replace Function of IntEmitter is surfFillColor(){ return insp:surfFillColor; }
	replace Function of IntEmitter is surfGradColorB(){ return insp:surfGradColorB; }
	replace Function of FloatEmitter is surfGradAngle(){ return insp:surfGradAngle; }
	replace Function of TextEmitter is surfGradAngleText(){ return insp:surfGradAngleText; }
	replace Function of FloatEmitter is surfGradBlend(){ return insp:surfGradBlend; }
	replace Function of TextEmitter is surfGradBlendText(){ return insp:surfGradBlendText; }
	replace Function of BoolEmitter is surfGradReflected(){ return insp:surfGradReflected; }
	replace Function of IntEmitter is surfBorderColor(){ return insp:surfBorderColor; }
	replace Function of FloatEmitter is surfBorderWidth(){ return insp:surfBorderWidth; }
	replace Function of IntEmitter is surfBorderStyleIdx(){ return insp:surfBorderStyleIdx; }
	replace Function of FloatEmitter is surfShadowX(){ return insp:surfShadowX; }
	replace Function of FloatEmitter is surfShadowY(){ return insp:surfShadowY; }
	replace Function of FloatEmitter is surfShadowBlur(){ return insp:surfShadowBlur; }
	replace Function of FloatEmitter is surfShadowSpread(){ return insp:surfShadowSpread; }
	replace Function of IntEmitter is surfShadowColor(){ return insp:surfShadowColor; }
	replace Function of FloatEmitter is lineDx(){ return insp:lineDx; }
	replace Function of FloatEmitter is lineDy(){ return insp:lineDy; }
	replace Function of IntEmitter is lineColor(){ return insp:lineColor; }
	replace Function of FloatEmitter is lineThickness(){ return insp:lineThickness; }
	replace Function of IntEmitter is lineStyleIdx(){ return insp:lineStyleIdx; }
	replace Function of TextEmitter is textContent(){ return insp:textContent; }
	replace Function of FloatEmitter is textWidth(){ return insp:textWidth; }
	replace Function of FloatEmitter is textHeight(){ return insp:textHeight; }
	replace Function of FloatEmitter is textFontSize(){ return insp:textFontSize; }
	replace Function of IntEmitter is textColor(){ return insp:textColor; }
	replace Function of BoolEmitter is textBold(){ return insp:textBold; }
	replace Function of IntEmitter is textHAlignIdx(){ return insp:textHAlignIdx; }
	replace Function of IntEmitter is textVAlignIdx(){ return insp:textVAlignIdx; }
	replace Function of BoolEmitter is textWrap(){ return insp:textWrap; }
	replace Function of BoolEmitter is textControllable(){ return insp:textControllable; }
	replace Function of TextEmitter is textControlKey(){ return insp:textControlKey; }
	replace Function of TextEmitter is textPrefix(){ return insp:textPrefix; }
	replace Function of BoolEmitter is textPrefixBold(){ return insp:textPrefixBold; }
	replace Function of IntEmitter is textPrefixVarIdx(){ return insp:textPrefixVarIdx; }
	replace Function of TextEmitter is textSuffix(){ return insp:textSuffix; }
	replace Function of BoolEmitter is textSuffixBold(){ return insp:textSuffixBold; }
	replace Function of IntEmitter is textSuffixVarIdx(){ return insp:textSuffixVarIdx; }
	replace Function of FloatEmitter is textOutlinePx(){ return insp:textOutlinePx; }
	replace Function of IntEmitter is textOutlineColor(){ return insp:textOutlineColor; }
	replace Function of FloatEmitter is textShadowX(){ return insp:textShadowX; }
	replace Function of FloatEmitter is textShadowY(){ return insp:textShadowY; }
	replace Function of FloatEmitter is textShadowBlur(){ return insp:textShadowBlur; }
	replace Function of IntEmitter is textShadowColor(){ return insp:textShadowColor; }

	## IInspectorCoordinator mutators.
	replace Function is setDocWidgetName(String is v){
		pushUndoSnapshot();
		doc:widgetName: v;
		dirtyFlag: true;
		updateWindowTitle();
		updateStatusText();
		runnerHost:syncDoc(doc: doc);
	}

	replace Function is setDocWidth(Float is v){
		doc:widthPt: max(a: 32.0, b: v) as Int;
		notifyDocMutated();
	}

	replace Function is setDocHeight(Float is v){
		doc:heightPt: max(a: 32.0, b: v) as Int;
		notifyDocMutated();
	}

	replace Function is setDocGridSize(Float is v){
		doc:gridSizePt: max(a: 2.0, b: v) as Int;
		notifyDocMutated();
	}

	replace Function is setDocSnap(Boolean is v){
		doc:snapEnabled: v;
		notifyDocMutated();
	}

	replace Function is setDocShowGrid(Boolean is v){
		doc:showGrid: v;
		notifyDocMutated();
	}

	replace Function is setDocGridOpacity(Float is v){
		local Int is clamped: Math:round(value: v) as Int;
		if { clamped < 5 } then { clamped: 5; }
		if { clamped > 213 } then { clamped: 213; }
		doc:gridOpacity: clamped;
		insp:docGridOpacity:emit(value: clamped as Float);
		insp:docGridOpacityText:emit(value: formatGridOpacityPct(alpha: clamped));
		notifyDocMutated();
	}

	replace Function is setItemName(String is v){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):name: v;
		rebuildItemLabels();
		runnerHost:syncDoc(doc: doc);
	}

	replace Function is setPlacementX(Float is v){
		if { !hasSelectedItem() } then { return; }
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { selPlacementIdx >= 0 && selPlacementIdx < it:placements:length() } then {
			it:placements:get(index: selPlacementIdx):x: v;
			notifyDocMutated();
		}
	}

	replace Function is setPlacementY(Float is v){
		if { !hasSelectedItem() } then { return; }
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { selPlacementIdx >= 0 && selPlacementIdx < it:placements:length() } then {
			it:placements:get(index: selPlacementIdx):y: v;
			notifyDocMutated();
		}
	}

	replace Function is prevPlacement(){
		if { !hasSelectedItem() } then { return; }
		local Int is count: doc:items:get(index: selItemIdx):placements:length();
		if { count <= 1 } then { return; }
		selPlacementIdx: if({ selPlacementIdx > 0 }, { selPlacementIdx - 1 }, { count - 1 });
		refreshSelection();
	}

	replace Function is nextPlacement(){
		if { !hasSelectedItem() } then { return; }
		local Int is count: doc:items:get(index: selItemIdx):placements:length();
		if { count <= 1 } then { return; }
		selPlacementIdx: (selPlacementIdx + 1) % count;
		refreshSelection();
	}

	replace Function is removePlacement(){
		if { !hasSelectedItem() } then { return; }
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { it:placements:length() <= 1 } then { return; }
		it:placements:removeAt(index: selPlacementIdx, default: ItemPlacement());
		if { selPlacementIdx >= it:placements:length() } then {
			selPlacementIdx: it:placements:length() - 1;
		}
		notifyDocMutated();
	}

	replace Function is setSurfWidth(Float is v){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):width: max(a: 4.0, b: v);
		notifyDocMutated();
	}

	replace Function is setSurfHeight(Float is v){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):height: max(a: 4.0, b: v);
		notifyDocMutated();
	}

	replace Function is setSurfRadius(Float is v){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):cornerRadius: max(a: 0.0, b: v);
		notifyDocMutated();
	}

	replace Function is setSurfFillKindIdx(Int is idx){
		if { !hasSelectedItem() } then { return; }
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { idx == 1 } then {
			it:fillKind: SurfaceFillKind:LINEAR;
		} else if { idx == 2 } then {
			it:fillKind: SurfaceFillKind:RADIAL;
		} else {
			it:fillKind: SurfaceFillKind:SOLID;
		}
		insp:showGradientProps:emit(value: it:fillKind != SurfaceFillKind:SOLID);
		notifyDocMutated();
	}

	replace Function is setSurfFillColor(Color is c){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):fillColorArgb: c:toArgb();
		notifyDocMutated();
	}

	replace Function is setSurfGradColorB(Color is c){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):gradientColorBArgb: c:toArgb();
		notifyDocMutated();
	}

	replace Function is setSurfGradAngle(Float is v){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):gradientAngleDeg: v;
		insp:surfGradAngleText:emit(value: formatAngle(deg: v));
		notifyDocMutated();
	}

	replace Function is setSurfGradBlend(Float is v){
		if { !hasSelectedItem() } then { return; }
		local Float is clamped: clamp01(val: v);
		doc:items:get(index: selItemIdx):gradientBlendWidth: clamped;
		insp:surfGradBlendText:emit(value: formatBlend(v: clamped));
		notifyDocMutated();
	}

	replace Function is setSurfGradReflected(Boolean is v){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):gradientReflected: v;
		notifyDocMutated();
	}

	replace Function is setSurfBorderColor(Color is c){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):borderColorArgb: c:toArgb();
		notifyDocMutated();
	}

	replace Function is setSurfBorderWidth(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):borderWidth: max(a: 0.0, b: v);
		notifyDocMutated();
	}

	replace Function is setSurfBorderStyleIdx(Int is idx){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):borderStyle: idxToStrokeStyle(idx: idx);
		notifyDocMutated();
	}

	local Function of StrokeStyle is idxToStrokeStyle(Int is idx){
		local Array of StrokeStyle is styles: Array([
			StrokeStyle:NONE,
			StrokeStyle:SINGLE,
			StrokeStyle:DOTTED,
			StrokeStyle:DOUBLE,
			StrokeStyle:BEVEL,
			StrokeStyle:GROOVE,
			StrokeStyle:INSET,
			StrokeStyle:OUTSET
		]);
		return styles:get(index: idx, default: StrokeStyle:SINGLE);
	}

	replace Function is setSurfShadowX(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):shadowOffsetX: v;
		notifyDocMutated();
	}

	replace Function is setSurfShadowY(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):shadowOffsetY: v;
		notifyDocMutated();
	}

	replace Function is setSurfShadowBlur(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):shadowBlur: max(a: 0.0, b: v);
		notifyDocMutated();
	}

	replace Function is setSurfShadowSpread(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):shadowSpread: v;
		notifyDocMutated();
	}

	replace Function is setSurfShadowColor(Color is c){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):shadowColorArgb: c:toArgb();
		notifyDocMutated();
	}

	replace Function is setLineDx(Float is v){
		if { !hasSelectedItem() } then { return; }
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { selPlacementIdx >= 0 && selPlacementIdx < it:placements:length() } then {
			local ItemPlacement is p: it:placements:get(index: selPlacementIdx);
			if { !p:hasEnd } then {
				p:endY: it:lineEndYFor(p: p);
			}
			p:hasEnd: true;
			p:endX: v;
		}
		if { selPlacementIdx == 0 } then { it:endX: v; }
		notifyDocMutated();
	}

	replace Function is setLineDy(Float is v){
		if { !hasSelectedItem() } then { return; }
		local WidgetItem is it: doc:items:get(index: selItemIdx);
		if { selPlacementIdx >= 0 && selPlacementIdx < it:placements:length() } then {
			local ItemPlacement is p: it:placements:get(index: selPlacementIdx);
			if { !p:hasEnd } then {
				p:endX: it:lineEndXFor(p: p);
			}
			p:hasEnd: true;
			p:endY: v;
		}
		if { selPlacementIdx == 0 } then { it:endY: v; }
		notifyDocMutated();
	}

	replace Function is setLineColor(Color is c){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):lineColorArgb: c:toArgb();
		notifyDocMutated();
	}

	replace Function is setLineThickness(Float is v){
		if { !hasSelectedItem() } then { return; }
		doc:items:get(index: selItemIdx):lineThickness: max(a: 0.0, b: v);
		notifyDocMutated();
	}

	replace Function is setLineStyleIdx(Int is idx){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):lineStyle: idxToStrokeStyle(idx: idx);
		notifyDocMutated();
	}

	replace Function is setTextContent(String is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):text: v;
		notifyDocMutated();
	}

	replace Function is setTextWidth(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):width: max(a: 16.0, b: v);
		notifyDocMutated();
	}

	replace Function is setTextHeight(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):height: max(a: 16.0, b: v);
		notifyDocMutated();
	}

	replace Function is setTextFontSize(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):fontSize: max(a: 8.0, b: v);
		notifyDocMutated();
	}

	replace Function is setTextColor(Color is c){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textColorArgb: c:toArgb();
		notifyDocMutated();
	}

	replace Function is setTextBold(Boolean is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):bold: v;
		notifyDocMutated();
	}

	replace Function is setTextHAlignIdx(Int is idx){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		local Array of WidgetTextAlign is vals: Array([WidgetTextAlign:LEFT, WidgetTextAlign:CENTER, WidgetTextAlign:RIGHT]);
		doc:items:get(index: selItemIdx):textHAlign: vals:get(index: idx, default: WidgetTextAlign:LEFT);
		notifyDocMutated();
	}

	replace Function is setTextVAlignIdx(Int is idx){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		local Array of WidgetAlign is vals: Array([WidgetAlign:START, WidgetAlign:CENTER, WidgetAlign:END]);
		doc:items:get(index: selItemIdx):textVAlign: vals:get(index: idx, default: WidgetAlign:START);
		notifyDocMutated();
	}

	replace Function is setTextWrap(Boolean is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textWrap: v;
		notifyDocMutated();
	}

	replace Function is setTextControllable(Boolean is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		local WidgetItem is item: doc:items:get(index: selItemIdx);
		item:controllable: v;
		if { v } then {
			item:controlKey: doc:makeUniqueControlKey(base: item:controlKey, excludeIdx: selItemIdx);
			insp:textControlKey:emit(value: item:controlKey);
		}
		insp:showControlKeyProp:emit(value: v);
		notifyDocMutated();
	}

	replace Function is setNewVarKey(String is v){
		pendingVarKey: v;
		insp:newVarKey:emit(value: v);
	}

	replace Function is submitNewVarKey(String is v){
		pendingVarKey: v;
		addVariable();
	}

	replace Function is addVariable(){
		if { doc:hasVariableKey(key: pendingVarKey:trim()) || doc:hasControlKey(key: pendingVarKey:trim()) || pendingVarKey:trim():length() == 0 } then {
			return;
		}
		pushUndoSnapshot();
		doc:addVariable(rawKey: pendingVarKey);
		pendingVarKey: '';
		insp:newVarKey:emit(value: '');
		selVarIdx: doc:variables:length() - 1;
		notifyDocMutated();
	}

	replace Function is selectVariableRow(Int is idx){
		if { idx >= 0 && idx < doc:variables:length() } then {
			selVarIdx: idx;
		} else {
			selVarIdx: -1;
		}
		insp:selectedVarRow:emit(value: selVarIdx);
	}

	replace Function is removeSelectedVariable(){
		if { selVarIdx < 0 || selVarIdx >= doc:variables:length() } then { return; }
		pushUndoSnapshot();
		doc:removeVariableAt(idx: selVarIdx);
		if { selVarIdx >= doc:variables:length() } then {
			selVarIdx: doc:variables:length() - 1;
		}
		notifyDocMutated();
	}

	replace Function is setTextControlKey(String is v){
		if { !hasSelectedItem() } then { return; }
		local WidgetItem is item: doc:items:get(index: selItemIdx);
		local String is k: v:trim();
		if { k:length() == 0 || doc:hasVariableKey(key: k) || doc:hasControlKey(key: k, excludeIdx: selItemIdx) } then {
			insp:textControlKey:emit(value: item:controlKey);
			return;
		}
		pushUndoSnapshot();
		item:controlKey: k;
		notifyDocMutated();
	}

	replace Function is setTextPrefix(String is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):prefixText: v;
		notifyDocMutated();
	}

	replace Function is setTextPrefixBold(Boolean is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):prefixBold: v;
		notifyDocMutated();
	}

	replace Function is setTextPrefixVarIdx(Int is idx){
		if { !hasSelectedItem() } then { return; }
		local String is varKey: varKeyForDropdownIdx(idx: idx);
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):prefixVarKey: varKey;
		notifyDocMutated();
	}

	replace Function is setTextSuffix(String is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):suffixText: v;
		notifyDocMutated();
	}

	replace Function is setTextSuffixBold(Boolean is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):suffixBold: v;
		notifyDocMutated();
	}

	replace Function is setTextSuffixVarIdx(Int is idx){
		if { !hasSelectedItem() } then { return; }
		local String is varKey: varKeyForDropdownIdx(idx: idx);
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):suffixVarKey: varKey;
		notifyDocMutated();
	}

	replace Function is setTextOutlinePx(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textOutlinePt: max(a: 0.0, b: v);
		notifyDocMutated();
	}

	replace Function is setTextOutlineColor(Color is c){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textOutlineColorArgb: c:toArgb();
		notifyDocMutated();
	}

	replace Function is setTextShadowX(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textShadowOffsetX: v;
		notifyDocMutated();
	}

	replace Function is setTextShadowY(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textShadowOffsetY: v;
		notifyDocMutated();
	}

	replace Function is setTextShadowBlur(Float is v){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textShadowBlur: max(a: 0.0, b: v);
		notifyDocMutated();
	}

	replace Function is setTextShadowColor(Color is c){
		if { !hasSelectedItem() } then { return; }
		pushUndoSnapshot();
		doc:items:get(index: selItemIdx):textShadowColorArgb: c:toArgb();
		notifyDocMutated();
	}

	## Internal orchestration helpers.
	local Function of String is formatAngle(Float is deg){
		local Int is rounded: if({ deg >= 0.0 }, { (deg + 0.5) as Int }, { (deg - 0.5) as Int });
		return "{{rounded}}°";
	}

	local Function of String is formatBlend(Float is v){
		local Int is pct: ((clamp01(val: v) * 100.0) + 0.5) as Int;
		return "{{pct}}%";
	}

	local Function of String is formatGridOpacityPct(Int is alpha){
		local Int is pct: Math:round(value: (alpha as Float) * 100.0 / 255.0) as Int;
		return "{{pct}}%";
	}

	local Function of Boolean is hasSelectedItem(){
		return selItemIdx >= 0 && selItemIdx < doc:items:length();
	}

	local Function of [String] is toStringList(Array of String is arr){
		local [String] is out: [];
		arr:each(action: local Function(String is s){
			out:push(item: s);
		});
		return out;
	}

	local Function is pushUndoSnapshot(){
		undoStack:add(item: WidgetJsonCodec():encodeDoc(doc: doc));
		if { undoStack:length() > 64 } then {
			undoStack:removeAt(index: 0, default: '');
		}
		redoStack: Array();
	}

	local Function is enterEditor(){
		welcomeVisibleEm:emit(value: false);
		editorVisibleEm:emit(value: true);
		updateStatusText();
		updateWindowTitle();
		refreshAll();
	}

	local Function is updateStatusText(){
		local String is base: if({ activeFilePath:length() > 0 }, { activeFilePath }, { SpecWidgetsStrings:UNTITLED_NAME });
		local String is prefix: if({ dirtyFlag }, { '* ' }, { '' });
		statusTextEm:emit(value: "{{prefix}}{{base}}");
	}

	local Function is updateWindowTitle(){
		local String is wn: doc:widgetName:trim();
		local String is star: if({ dirtyFlag }, { ' *' }, { '' });
		if { wn:length() > 0 } then {
			windowTitleEm:emit(value: "{{SpecWidgetsStrings:APP_TITLE}} — {{wn}}{{star}}");
		} else {
			windowTitleEm:emit(value: "{{SpecWidgetsStrings:APP_TITLE}}{{star}}");
		}
	}

	local Function is recordRecent(String is path){
		local Array of String is next: Array([path]);
		recentList:each(action: local Function(String is existing){
			if { existing != path && next:length() < SpecWidgetsConsts:MAX_RECENT_FILES } then {
				next:add(item: existing);
			}
		});
		recentList: next;
		recentStore:saveRecent(paths: recentList);
		syncRecentEmitters();
	}

	local Function is syncRecentEmitters(){
		recentFilesEm:emit(value: toStringList(arr: recentList));
		recentEmptyEm:emit(value: recentList:length() == 0);
		local Int is i: 0;
		while { i < recentSlotVisEms:length() } {
			local Boolean is has: i < recentList:length();
			recentSlotVisEms:get(index: i):emit(value: has);
			if { has } then {
				recentSlotLabelEms:get(index: i):emit(value: recentList:get(index: i));
			} else {
				recentSlotLabelEms:get(index: i):emit(value: '');
			}
			i: i + 1;
		}
	}

	local Function is notifyDocMutated(){
		dirtyFlag: true;
		updateWindowTitle();
		updateStatusText();
		refreshAll();
		runnerHost:syncDoc(doc: doc);
	}

	local Function is refreshAll(){
		docRevVal: docRevVal + 1;
		rebuildItemLabels();
		refreshSelection();
		refreshCanvasAndZoom();
	}

	local Function is rebuildItemLabels(){
		local [String] is labels: [SpecWidgetsStrings:WIDGET_PROPERTIES_ITEM, SpecWidgetsStrings:WIDGET_VARIABLES_ITEM];
		doc:items:each(action: local Function(WidgetItem is item){
			local Int is locs: item:placements:length();
			labels:push(item: if({ locs > 1 }, { "{{item:name}} (x{{locs}})" }, { item:name }));
		});
		itemLabelsEm:emit(value: labels);
	}

	local Function is refreshSelection(){
		local Int is row: if({ selItemIdx < 0 }, { if({ varsPanelActive }, { 1 }, { 0 }) }, { selItemIdx + 2 });
		selectedRowEm:emit(value: row);
		syncInspectorFromState();
		canvasRevEm:emit(value: canvasRevEm:current() + 1);
	}

	local Function is refreshCanvasAndZoom(){
		docRevVal: docRevVal + 1;
		local Int is pct: ((zoom * 100.0) + 0.5) as Int;
		zoomLabelEm:emit(value: "{{pct}}%");
		canvasRevEm:emit(value: canvasRevEm:current() + 1);
	}

	local Function is syncDocInspectorProps(){
		insp:docWidgetName:emit(value: doc:widgetName);
		insp:docWidthPt:emit(value: doc:widthPt as Float);
		insp:docHeightPt:emit(value: doc:heightPt as Float);
		insp:docGridSizePt:emit(value: doc:gridSizePt as Float);
		insp:docSnapEnabled:emit(value: doc:snapEnabled);
		insp:docShowGrid:emit(value: doc:showGrid);
		insp:docGridOpacity:emit(value: doc:gridOpacity as Float);
		insp:docGridOpacityText:emit(value: formatGridOpacityPct(alpha: doc:gridOpacity));
	}

	local Function is syncInspectorFromState(){
		syncDocInspectorProps();

		local [String] is varList: toStringList(arr: doc:variables);
		insp:variableKeys:emit(value: varList);
		if { selVarIdx >= doc:variables:length() } then {
			selVarIdx: doc:variables:length() - 1;
		}
		insp:selectedVarRow:emit(value: selVarIdx);
		local [String] is ddOpts: [SpecWidgetsStrings:VAR_NONE_OPTION];
		doc:variables:each(action: local Function(String is vk){
			ddOpts:push(item: vk);
		});
		insp:varDropdownOptions:emit(value: ddOpts);
		insp:showVarDropdowns:emit(value: doc:variables:length() > 0);

		if { !hasSelectedItem() } then {
			insp:showWidgetProps:emit(value: !varsPanelActive);
			insp:showWidgetVars:emit(value: varsPanelActive);
			insp:showItemProps:emit(value: false);
			insp:showSurfaceProps:emit(value: false);
			insp:showGradientProps:emit(value: false);
			insp:showLineProps:emit(value: false);
			insp:showTextProps:emit(value: false);
			insp:showControlKeyProp:emit(value: false);
			return;
		}
		local WidgetItem is item: doc:items:get(index: selItemIdx);
		insp:showWidgetProps:emit(value: false);
		insp:showWidgetVars:emit(value: false);
		insp:showItemProps:emit(value: true);
		insp:itemName:emit(value: item:name);

		local Int is pCount: item:placements:length();
		if { selPlacementIdx >= pCount } then { selPlacementIdx: max(a: 0.0, b: (pCount - 1) as Float) as Int; }
		insp:placementSummary:emit(value: "{{selPlacementIdx + 1}} / {{pCount}}");
		if { pCount > 0 } then {
			local ItemPlacement is p: item:placements:get(index: selPlacementIdx);
			insp:placementX:emit(value: p:x);
			insp:placementY:emit(value: p:y);
		}

		insp:showSurfaceProps:emit(value: item:kind == WidgetItemKind:SURFACE);
		insp:showGradientProps:emit(value: item:kind == WidgetItemKind:SURFACE && item:fillKind != SurfaceFillKind:SOLID);
		insp:showLineProps:emit(value: item:kind == WidgetItemKind:LINE);
		insp:showTextProps:emit(value: item:kind == WidgetItemKind:TEXT);
		insp:showControlKeyProp:emit(value: item:kind == WidgetItemKind:TEXT && item:controllable);

		insp:surfWidth:emit(value: item:width);
		insp:surfHeight:emit(value: item:height);
		insp:surfRadius:emit(value: item:cornerRadius);
		insp:surfFillKindIdx:emit(value: match item:fillKind when [
			SurfaceFillKind:LINEAR: { 1 },
			SurfaceFillKind:RADIAL: { 2 },
			else: { 0 }
		]);
		insp:surfFillColor:emit(value: item:fillColorArgb);
		insp:surfGradColorB:emit(value: item:gradientColorBArgb);
		insp:surfGradAngle:emit(value: item:gradientAngleDeg);
		insp:surfGradAngleText:emit(value: formatAngle(deg: item:gradientAngleDeg));
		insp:surfGradBlend:emit(value: item:gradientBlendWidth);
		insp:surfGradBlendText:emit(value: formatBlend(v: item:gradientBlendWidth));
		insp:surfGradReflected:emit(value: item:gradientReflected);
		insp:surfBorderColor:emit(value: item:borderColorArgb);
		insp:surfBorderWidth:emit(value: item:borderWidth);
		insp:surfBorderStyleIdx:emit(value: strokeStyleToIdx(style: item:borderStyle));
		insp:surfShadowX:emit(value: item:shadowOffsetX);
		insp:surfShadowY:emit(value: item:shadowOffsetY);
		insp:surfShadowBlur:emit(value: item:shadowBlur);
		insp:surfShadowSpread:emit(value: item:shadowSpread);
		insp:surfShadowColor:emit(value: item:shadowColorArgb);

		if { pCount > 0 } then {
			local ItemPlacement is activeP: item:placements:get(index: selPlacementIdx);
			insp:lineDx:emit(value: item:lineEndXFor(p: activeP));
			insp:lineDy:emit(value: item:lineEndYFor(p: activeP));
		} else {
			insp:lineDx:emit(value: item:endX);
			insp:lineDy:emit(value: item:endY);
		}
		insp:lineColor:emit(value: item:lineColorArgb);
		insp:lineThickness:emit(value: item:lineThickness);
		insp:lineStyleIdx:emit(value: strokeStyleToIdx(style: item:lineStyle));

		insp:textContent:emit(value: item:text);
		insp:textWidth:emit(value: item:width);
		insp:textHeight:emit(value: item:height);
		insp:textFontSize:emit(value: item:fontSize);
		insp:textColor:emit(value: item:textColorArgb);
		insp:textBold:emit(value: item:bold);
		insp:textHAlignIdx:emit(value: match item:textHAlign when [
			WidgetTextAlign:CENTER: { 1 },
			WidgetTextAlign:RIGHT: { 2 },
			else: { 0 }
		]);
		insp:textVAlignIdx:emit(value: match item:textVAlign when [
			WidgetAlign:CENTER: { 1 },
			WidgetAlign:END: { 2 },
			else: { 0 }
		]);
		insp:textWrap:emit(value: item:textWrap);
		insp:textControllable:emit(value: item:controllable);
		insp:textControlKey:emit(value: item:controlKey);
		insp:textPrefix:emit(value: item:prefixText);
		insp:textPrefixBold:emit(value: item:prefixBold);
		insp:textPrefixVarIdx:emit(value: dropdownIdxForVarKey(varKey: item:prefixVarKey));
		insp:textSuffix:emit(value: item:suffixText);
		insp:textSuffixBold:emit(value: item:suffixBold);
		insp:textSuffixVarIdx:emit(value: dropdownIdxForVarKey(varKey: item:suffixVarKey));
		insp:textOutlinePx:emit(value: item:textOutlinePt);
		insp:textOutlineColor:emit(value: item:textOutlineColorArgb);
		insp:textShadowX:emit(value: item:textShadowOffsetX);
		insp:textShadowY:emit(value: item:textShadowOffsetY);
		insp:textShadowBlur:emit(value: item:textShadowBlur);
		insp:textShadowColor:emit(value: item:textShadowColorArgb);
	}

	local Function of String is varKeyForDropdownIdx(Int is idx){
		local Int is varIdx: idx - 1;
		if { varIdx >= 0 && varIdx < doc:variables:length() } then {
			return doc:variables:get(index: varIdx);
		}
		return '';
	}

	local Function of Int is dropdownIdxForVarKey(String is varKey){
		if { varKey:length() == 0 } then { return 0; }
		local Int is i: 0;
		while { i < doc:variables:length() } {
			if { doc:variables:get(index: i) == varKey } then { return i + 1; }
			i: i + 1;
		}
		return 0;
	}

	local Function of Int is strokeStyleToIdx(StrokeStyle is style){
		return match style when [
			StrokeStyle:NONE: { 0 },
			StrokeStyle:DOTTED: { 2 },
			StrokeStyle:DOUBLE: { 3 },
			StrokeStyle:BEVEL: { 4 },
			StrokeStyle:GROOVE: { 5 },
			StrokeStyle:INSET: { 6 },
			StrokeStyle:OUTSET: { 7 },
			else: { 1 }
		];
	}
}
