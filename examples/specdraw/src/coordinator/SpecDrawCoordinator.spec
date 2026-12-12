#! Package specdraw:coordinator
#! Root CIMV coordinator for SpecDraw.

## Coordinates open documents, tabs, tools, canvas overlay, recent files, menus, and dialogs.
Class of ISpecDrawCoordinator, IWelcomeCoordinator, IToolboxCoordinator, ICanvasCoordinator is SpecDrawCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, EnumEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['base', 'scrap', MenuEntry],
		['specdraw', 'model', [DrawDoc, DrawShape, DrawTool, ShapeKind]],
		['specdraw', 'util', [SpecDrawConsts, SpecDrawStrings]],
		['specdraw', 'coordinator', [AboutCoordinator, FileDialogCoordinator]],
		['specdraw', 'coordinator', 'interfaces', [
			IAboutCoordinator, ICanvasCoordinator, IDrawFileStore, IFileDialogCoordinator,
			IRecentStore, ISpecDrawCoordinator, IToolboxCoordinator, IWelcomeCoordinator
		]]
	];

	local IDrawFileStore is fileStore;
	local IRecentStore is recentStore;
	local AboutCoordinator is aboutDlg: ();
	local FileDialogCoordinator is fileDlg: ();

	local Array of DrawDoc is docs: Array();
	local Int is activeIdx: -1;
	local Int is nextUntitledNum: 1;
	local Array of String is recentList: Array();

	local BoolEmitter is welcomeOpenEm: (initial: true);
	local BoolEmitter is recentEmptyEm: (initial: true);
	local Array of BoolEmitter is recentSlotVisEms: Array();
	local Array of TextEmitter is recentSlotLabelEms: Array();

	local TextEmitter is windowTitleEm: (initial: SpecDrawStrings:APP_TITLE);
	local TextEmitter is statusTextEm: (initial: 'Ready');
	local EnumEmitter of ThemePreset is themePresetEm: (initial: ThemePreset:DARK);
	local TextEmitter is docSummaryEm: (initial: '');
	local StringListEmitter is tabTitlesEm: ();
	local IntEmitter is activeTabIndexEm: (initial: 0);
	local TextEmitter is activeDocTitleEm: (initial: SpecDrawStrings:CANVAS_PLACEHOLDER_TITLE);
	local TextEmitter is activeDocInfoEm: (initial: SpecDrawStrings:CANVAS_PLACEHOLDER_HINT);

	local DrawTool is activeTool: DrawTool:SELECT;
	local BoolEmitter is selectActiveEm: (initial: true);
	local BoolEmitter is circleActiveEm: (initial: false);
	local BoolEmitter is rectangleActiveEm: (initial: false);

	local IntEmitter is canvasRevEm: (initial: 0);
	local Int is selectedId: -1;
	local Boolean is drafting: false;
	local DrawShape is draft: ();
	local Int is dragMode: 0;
	local Int is resizeHandle: -1;
	local Int is dragStartX: 0;
	local Int is dragStartY: 0;
	local Int is origX: 0;
	local Int is origY: 0;
	local Int is origW: 0;
	local Int is origH: 0;

	Function is onRequestExit: local Function(){};

	replace Function is init(IDrawFileStore is fileStore, IRecentStore is recentStore){
		:fileStore: fileStore;
		:recentStore: recentStore;
		local Int is i: 0;
		while { i < SpecDrawConsts:MAX_RECENT_FILES } {
			recentSlotVisEms:add(item: BoolEmitter(initial: false));
			recentSlotLabelEms:add(item: TextEmitter(initial: ''));
			i: i + 1;
		}
		recentList: recentStore:loadRecent();
		syncRecentEmitters();
		syncDocumentEmitters();
	}

	## ISpecDrawCoordinator emitters & sub-coordinators.
	replace Function of TextEmitter is windowTitle(){ return windowTitleEm; }
	replace Function of TextEmitter is statusText(){ return statusTextEm; }
	replace Function of EnumEmitter of ThemePreset is themePreset(){ return themePresetEm; }
	replace Function of TextEmitter is docSummaryText(){ return docSummaryEm; }
	replace Function of StringListEmitter is tabTitles(){ return tabTitlesEm; }
	replace Function of IntEmitter is activeTabIndex(){ return activeTabIndexEm; }
	replace Function of TextEmitter is activeDocTitle(){ return activeDocTitleEm; }
	replace Function of TextEmitter is activeDocInfo(){ return activeDocInfoEm; }
	replace Function of IWelcomeCoordinator is welcome(){ return :; }
	replace Function of IAboutCoordinator is about(){ return aboutDlg; }
	replace Function of IFileDialogCoordinator is fileDialog(){ return fileDlg; }
	replace Function of IToolboxCoordinator is toolbox(){ return :; }
	replace Function of ICanvasCoordinator is canvas(){ return :; }

	## IToolboxCoordinator.
	replace Function of BoolEmitter is isSelectActive(){ return selectActiveEm; }
	replace Function of BoolEmitter is isCircleActive(){ return circleActiveEm; }
	replace Function of BoolEmitter is isRectangleActive(){ return rectangleActiveEm; }

	replace Function is chooseSelect(){ setTool(tool: DrawTool:SELECT); }
	replace Function is chooseCircle(){ setTool(tool: DrawTool:CIRCLE); }
	replace Function is chooseRectangle(){ setTool(tool: DrawTool:RECTANGLE); }

	local Function is setTool(DrawTool is tool){
		activeTool: tool;
		selectActiveEm:emit(value: tool == DrawTool:SELECT);
		circleActiveEm:emit(value: tool == DrawTool:CIRCLE);
		rectangleActiveEm:emit(value: tool == DrawTool:RECTANGLE);
		drafting: false;
		dragMode: 0;
		bumpCanvasRev();
	}

	## ICanvasCoordinator.
	replace Function of IntEmitter is canvasRevision(){ return canvasRevEm; }
	replace Function of Boolean is hasActiveDoc(){ return activeIdx >= 0 && activeIdx < docs:length(); }

	replace Function of DrawDoc is currentDoc(){
		if { activeIdx >= 0 && activeIdx < docs:length() } then {
			return docs:get(index: activeIdx);
		}
		return DrawDoc();
	}

	replace Function of Int is selectedShapeId(){ return selectedId; }
	replace Function of Boolean is hasDraftShape(){ return drafting; }
	replace Function of DrawShape is draftShape(){ return draft; }

	replace Function is onPointerDown(Int is docX, Int is docY){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		if { activeTool == DrawTool:RECTANGLE || activeTool == DrawTool:CIRCLE } then {
			local ShapeKind is kind: if({ activeTool == DrawTool:CIRCLE }, { ShapeKind:CIRCLE }, { ShapeKind:RECTANGLE });
			drafting: true;
			dragMode: 1;
			dragStartX: docX;
			dragStartY: docY;
			draft: DrawShape(id: 0, kind: kind, x: docX, y: docY, w: 0, h: 0);
			selectedId: -1;
			bumpCanvasRev();
			return;
		}
		# Select tool: check resize handles on currently selected shape first
		local DrawShape is sel: doc:findShapeById(shapeId: selectedId);
		if { sel:id > 0 } then {
			local Int is hIdx: hitTestHandle(shape: sel, px: docX, py: docY);
			if { hIdx >= 0 } then {
				dragMode: 3;
				resizeHandle: hIdx;
				dragStartX: docX;
				dragStartY: docY;
				origX: sel:x;
				origY: sel:y;
				origW: sel:w;
				origH: sel:h;
				return;
			}
		}
		# Otherwise hit-test topmost shape in active layer
		local Int is hitIdx: doc:activeLayer():hitTestTopShape(px: docX, py: docY);
		if { hitIdx >= 0 } then {
			local DrawShape is hit: doc:activeLayer():shapes:get(index: hitIdx);
			selectedId: hit:id;
			dragMode: 2;
			dragStartX: docX;
			dragStartY: docY;
			origX: hit:x;
			origY: hit:y;
			origW: hit:w;
			origH: hit:h;
			statusTextEm:emit(value: "Selected #{{hit:id}} ({{hit:w}}x{{hit:h}})");
			bumpCanvasRev();
			return;
		}
		selectedId: -1;
		dragMode: 0;
		bumpCanvasRev();
	}

	replace Function is onPointerMove(Int is docX, Int is docY){
		if { !hasActiveDoc() || dragMode == 0 } then { return; }
		if { dragMode == 1 && drafting } then {
			local Int is rx: if({ docX < dragStartX }, { docX }, { dragStartX });
			local Int is ry: if({ docY < dragStartY }, { docY }, { dragStartY });
			local Int is rw: if({ docX > dragStartX }, { docX - dragStartX }, { dragStartX - docX });
			local Int is rh: if({ docY > dragStartY }, { docY - dragStartY }, { dragStartY - docY });
			draft:x: rx;
			draft:y: ry;
			draft:w: rw;
			draft:h: rh;
			bumpCanvasRev();
			return;
		}
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: selectedId);
		if { s:id <= 0 } then { return; }
		local Int is dx: docX - dragStartX;
		local Int is dy: docY - dragStartY;
		if { dragMode == 2 } then {
			s:x: origX + dx;
			s:y: origY + dy;
			doc:dirty: true;
			statusTextEm:emit(value: "Move #{{s:id}} ({{s:x}}, {{s:y}})");
			bumpCanvasRev();
			return;
		}
		if { dragMode == 3 } then {
			applyResize(shape: s, handle: resizeHandle, dx: dx, dy: dy);
			doc:dirty: true;
			statusTextEm:emit(value: "Resize #{{s:id}} ({{s:w}}x{{s:h}})");
			bumpCanvasRev();
		}
	}

	replace Function is onPointerUp(Int is docX, Int is docY){
		if { !hasActiveDoc() } then {
			dragMode: 0;
			drafting: false;
			return;
		}
		if { dragMode == 1 && drafting } then {
			onPointerMove(docX: docX, docY: docY);
			drafting: false;
			dragMode: 0;
			if { draft:w >= SpecDrawConsts:MIN_SHAPE_SIZE_PX && draft:h >= SpecDrawConsts:MIN_SHAPE_SIZE_PX } then {
				local DrawDoc is doc: currentDoc();
				local Int is sid: doc:addShape(
					kind: draft:kind, x: draft:x, y: draft:y, w: draft:w, h: draft:h
				);
				selectedId: sid;
				statusTextEm:emit(value: "Created shape #{{sid}} ({{draft:w}}x{{draft:h}})");
				syncDocumentEmitters();
			} else {
				bumpCanvasRev();
			}
			return;
		}
		if { dragMode == 2 || dragMode == 3 } then {
			dragMode: 0;
			syncDocumentEmitters();
		}
	}

	replace Function is deleteSelected(){
		if { !hasActiveDoc() || selectedId <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		if { doc:removeShapeById(shapeId: selectedId) } then {
			statusTextEm:emit(value: "Deleted shape #{{selectedId}}");
			selectedId: -1;
			syncDocumentEmitters();
		}
	}

	local Function is bumpCanvasRev(){
		canvasRevEm:emit(value: canvasRevEm:current() + 1);
	}

	local Function of Int is hitTestHandle(DrawShape is shape, Int is px, Int is py){
		local Int is x0: shape:x;
		local Int is y0: shape:y;
		local Int is x2: shape:x + shape:w;
		local Int is y2: shape:y + shape:h;
		local Int is xm: x0 + shape:w / 2;
		local Int is ym: y0 + shape:h / 2;
		local Int is r: SpecDrawConsts:HANDLE_HIT_PX;
		if { nearPt(px: px, py: py, tx: x0, ty: y0, r: r) } then { return 0; }
		if { nearPt(px: px, py: py, tx: xm, ty: y0, r: r) } then { return 1; }
		if { nearPt(px: px, py: py, tx: x2, ty: y0, r: r) } then { return 2; }
		if { nearPt(px: px, py: py, tx: x2, ty: ym, r: r) } then { return 3; }
		if { nearPt(px: px, py: py, tx: x2, ty: y2, r: r) } then { return 4; }
		if { nearPt(px: px, py: py, tx: xm, ty: y2, r: r) } then { return 5; }
		if { nearPt(px: px, py: py, tx: x0, ty: y2, r: r) } then { return 6; }
		if { nearPt(px: px, py: py, tx: x0, ty: ym, r: r) } then { return 7; }
		return -1;
	}

	local Function of Boolean is nearPt(Int is px, Int is py, Int is tx, Int is ty, Int is r){
		local Int is dx: px - tx;
		local Int is dy: py - ty;
		return dx >= -r && dx <= r && dy >= -r && dy <= r;
	}

	local Function is applyResize(DrawShape is shape, Int is handle, Int is dx, Int is dy){
		local Int is minS: SpecDrawConsts:MIN_SHAPE_SIZE_PX;
		local Int is nx: origX;
		local Int is ny: origY;
		local Int is nw: origW;
		local Int is nh: origH;
		# Left edge: NW(0), SW(6), W(7)
		if { handle == 0 || handle == 6 || handle == 7 } then {
			local Int is maxX: origX + origW - minS;
			nx: origX + dx;
			if { nx > maxX } then { nx: maxX; }
			nw: origX + origW - nx;
		}
		# Right edge: NE(2), E(3), SE(4)
		if { handle == 2 || handle == 3 || handle == 4 } then {
			nw: origW + dx;
			if { nw < minS } then { nw: minS; }
		}
		# Top edge: NW(0), N(1), NE(2)
		if { handle == 0 || handle == 1 || handle == 2 } then {
			local Int is maxY: origY + origH - minS;
			ny: origY + dy;
			if { ny > maxY } then { ny: maxY; }
			nh: origY + origH - ny;
		}
		# Bottom edge: SE(4), S(5), SW(6)
		if { handle == 4 || handle == 5 || handle == 6 } then {
			nh: origH + dy;
			if { nh < minS } then { nh: minS; }
		}
		shape:x: nx;
		shape:y: ny;
		shape:w: nw;
		shape:h: nh;
	}

	## IWelcomeCoordinator emitters.
	replace Function of BoolEmitter is isOpen(){ return welcomeOpenEm; }
	replace Function of BoolEmitter is isRecentEmpty(){ return recentEmptyEm; }

	replace Function of BoolEmitter is recentSlotVisible(Int is index){
		if { index >= 0 && index < recentSlotVisEms:length() } then {
			return recentSlotVisEms:get(index: index);
		}
		return BoolEmitter(initial: false);
	}

	replace Function of TextEmitter is recentSlotLabel(Int is index){
		if { index >= 0 && index < recentSlotLabelEms:length() } then {
			return recentSlotLabelEms:get(index: index);
		}
		return TextEmitter(initial: '');
	}

	## Top menu bar definitions.
	replace Function of Array of MenuEntry is topMenuBarMenus(){
		local MenuEntry is fileMenu: (
			label: SpecDrawStrings:MENU_FILE,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_NEW, shortcut: 'Ctrl+N', onSelect: newDrawing),
				MenuEntry(label: SpecDrawStrings:ITEM_OPEN, shortcut: 'Ctrl+O', onSelect: requestOpen),
				MenuEntry(label: SpecDrawStrings:ITEM_WELCOME, onSelect: openWelcome),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_SAVE, shortcut: 'Ctrl+S', onSelect: saveDrawing),
				MenuEntry(label: SpecDrawStrings:ITEM_SAVE_AS, shortcut: 'Ctrl+Shift+S', onSelect: requestSaveAs),
				MenuEntry(label: SpecDrawStrings:ITEM_CLOSE_TAB, shortcut: 'Ctrl+W', onSelect: closeActiveTab),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_QUIT, shortcut: 'Ctrl+Q', onSelect: requestQuit)
			])
		);
		local MenuEntry is editMenu: (
			label: SpecDrawStrings:MENU_EDIT,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_CUT, shortcut: 'Ctrl+X', onSelect: placeholderCut),
				MenuEntry(label: SpecDrawStrings:ITEM_COPY, shortcut: 'Ctrl+C', onSelect: placeholderCopy),
				MenuEntry(label: SpecDrawStrings:ITEM_PASTE, shortcut: 'Ctrl+V', onSelect: placeholderPaste)
			])
		);
		local MenuEntry is viewMenu: (
			label: SpecDrawStrings:MENU_VIEW,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_THEME_LIGHT, onSelect: setLightTheme),
				MenuEntry(label: SpecDrawStrings:ITEM_THEME_DARK, onSelect: setDarkTheme)
			])
		);
		local MenuEntry is docMenu: (
			label: SpecDrawStrings:MENU_DOCUMENT,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_PAGE, onSelect: placeholderPage)
			])
		);
		local MenuEntry is helpMenu: (
			label: SpecDrawStrings:MENU_HELP,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_ABOUT, onSelect: aboutDlg:open)
			])
		);
		return Array([fileMenu, editMenu, viewMenu, docMenu, helpMenu]);
	}

	local Function is setLightTheme(){
		themePresetEm:emit(value: ThemePreset:LIGHT);
		statusTextEm:emit(value: 'Theme: Light');
	}

	local Function is setDarkTheme(){
		themePresetEm:emit(value: ThemePreset:DARK);
		statusTextEm:emit(value: 'Theme: Dark');
	}

	local Function is placeholderCut(){
		statusTextEm:emit(value: 'Cut (placeholder)');
	}

	local Function is placeholderCopy(){
		statusTextEm:emit(value: 'Copy (placeholder)');
	}

	local Function is placeholderPaste(){
		statusTextEm:emit(value: 'Paste (placeholder)');
	}

	local Function is placeholderPage(){
		statusTextEm:emit(value: 'Page (placeholder)');
	}

	## Opens the Welcome dialog.
	Function is openWelcome(){
		recentList: recentStore:loadRecent();
		syncRecentEmitters();
		welcomeOpenEm:emit(value: true);
	}

	replace Function is close(){
		welcomeOpenEm:emit(value: false);
	}

	## Creates a new blank drawing tab and closes the Welcome dialog.
	replace Function is newDrawing(){
		local String is title: "{{SpecDrawStrings:UNTITLED_PREFIX}} {{nextUntitledNum}}";
		nextUntitledNum: nextUntitledNum + 1;
		local DrawDoc is doc: (
			title: title,
			width: SpecDrawConsts:DEFAULT_DOC_WIDTH,
			height: SpecDrawConsts:DEFAULT_DOC_HEIGHT
		);
		docs:add(item: doc);
		activeIdx: docs:length() - 1;
		welcomeOpenEm:emit(value: false);
		statusTextEm:emit(value: "Created {{title}}");
		syncDocumentEmitters();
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

	## Opens [path] into a tab, invalidating and pruning missing files from recent history.
	Function is openPath(String is path){
		if { path:length() == 0 } then { return; }
		if { !fileStore:exists(path: path) } then {
			removeRecentByPath(path: path);
			statusTextEm:emit(value: "File not found: {{path}}");
			return;
		}
		local Int is existingIdx: findDocIndexByPath(path: path);
		if { existingIdx >= 0 } then {
			activeIdx: existingIdx;
			recordRecent(path: path);
			welcomeOpenEm:emit(value: false);
			statusTextEm:emit(value: "Switched to {{path}}");
			syncDocumentEmitters();
			return;
		}
		local DrawDoc is doc: fileStore:readDoc(path: path);
		docs:add(item: doc);
		activeIdx: docs:length() - 1;
		recordRecent(path: path);
		welcomeOpenEm:emit(value: false);
		statusTextEm:emit(value: "Opened {{path}}");
		syncDocumentEmitters();
	}

	replace Function is selectTab(Int is index){
		if { index < 0 || index >= docs:length() } then { return; }
		activeIdx: index;
		syncDocumentEmitters();
	}

	replace Function is closeTab(Int is index){
		if { index < 0 || index >= docs:length() } then { return; }
		docs:removeAt(index: index);
		if { docs:length() == 0 } then {
			activeIdx: -1;
		} else if { activeIdx >= docs:length() } then {
			activeIdx: docs:length() - 1;
		} else if { index < activeIdx } then {
			activeIdx: activeIdx - 1;
		}
		syncDocumentEmitters();
	}

	local Function is closeActiveTab(){
		closeTab(index: activeIdx);
	}

	replace Function is saveDrawing(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local DrawDoc is doc: docs:get(index: activeIdx);
		if { doc:filePath:length() == 0 } then {
			requestSaveAs();
			return;
		}
		if { fileStore:writeDoc(path: doc:filePath, doc: doc) } then {
			doc:dirty: false;
			recordRecent(path: doc:filePath);
			statusTextEm:emit(value: "Saved {{doc:filePath}}");
			syncDocumentEmitters();
		}
	}

	replace Function is requestSaveAs(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local DrawDoc is doc: docs:get(index: activeIdx);
		local String is suggested: if({ doc:filePath:length() > 0 }, { doc:filePath }, { SpecDrawStrings:UNTITLED_FILENAME });
		fileDlg:showSave(suggestedName: suggested, onSelect: saveAsPath);
	}

	## Saves the active drawing to [path].
	Function is saveAsPath(String is path){
		if { path:length() == 0 || activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local DrawDoc is doc: docs:get(index: activeIdx);
		doc:filePath: path;
		if { fileStore:writeDoc(path: path, doc: doc) } then {
			doc:dirty: false;
			recordRecent(path: path);
			statusTextEm:emit(value: "Saved {{path}}");
			syncDocumentEmitters();
		}
	}

	local Function is requestQuit(){
		local Function() is cb: onRequestExit;
		cb();
	}

	local Function of Int is findDocIndexByPath(String is path){
		local Int is i: 0;
		while { i < docs:length() } {
			if { docs:get(index: i):filePath == path } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	local Function is recordRecent(String is path){
		local Array of String is next: Array([path]);
		recentList:each(action: local Function(String is existing){
			if { existing != path && next:length() < SpecDrawConsts:MAX_RECENT_FILES } then {
				next:add(item: existing);
			}
		});
		recentList: next;
		recentStore:saveRecent(paths: recentList);
		syncRecentEmitters();
	}

	local Function is removeRecentByPath(String is path){
		local Array of String is next: Array();
		recentList:each(action: local Function(String is existing){
			if { existing != path } then {
				next:add(item: existing);
			}
		});
		if { next:length() != recentList:length() } then {
			recentList: next;
			recentStore:saveRecent(paths: recentList);
			syncRecentEmitters();
		}
	}

	local Function is syncRecentEmitters(){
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

	local Function of [String] is toStringList(Array of String is arr){
		local [String] is out: [];
		arr:each(action: local Function(String is item){
			out:push(item: item);
		});
		return out;
	}

	local Function is syncDocumentEmitters(){
		local Array of String is titles: Array();
		docs:each(action: local Function(DrawDoc is d){
			titles:add(item: d:displayTitle());
		});
		tabTitlesEm:emit(value: toStringList(arr: titles));
		if { activeIdx >= 0 && activeIdx < docs:length() } then {
			local DrawDoc is active: docs:get(index: activeIdx);
			activeTabIndexEm:emit(value: activeIdx);
			windowTitleEm:emit(value: "{{active:displayTitle()}} - {{SpecDrawStrings:APP_TITLE}}");
			docSummaryEm:emit(value: active:dimensionSummary());
			activeDocTitleEm:emit(value: active:displayTitle());
			activeDocInfoEm:emit(value: "Canvas area ({{active:dimensionSummary()}})");
		} else {
			activeTabIndexEm:emit(value: 0);
			windowTitleEm:emit(value: SpecDrawStrings:APP_TITLE);
			docSummaryEm:emit(value: '');
			activeDocTitleEm:emit(value: SpecDrawStrings:CANVAS_PLACEHOLDER_TITLE);
			activeDocInfoEm:emit(value: SpecDrawStrings:CANVAS_PLACEHOLDER_HINT);
		}
		bumpCanvasRev();
	}
}
