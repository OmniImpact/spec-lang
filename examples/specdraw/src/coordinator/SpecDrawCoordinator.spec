#! Package specdraw:coordinator
#! Root CIMV coordinator for SpecDraw.

## Coordinates open documents, tabs, tools, recent files, menus, and dialogs,
## delegating canvas interaction, layers, properties, and palettes to sub-coordinators.
Class of
	ISpecDrawCoordinator, IWelcomeCoordinator, IToolboxCoordinator, ICanvasCoordinator, IDocHost, SpecLintOverrides
is SpecDrawCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]],
		['base', 'sys', [as Defer(), as Thread()]],
		['base', 'sys', 'thread', Mutex],
		['base', 'struct', [Array, List]],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [PixelCanvas, ThemePreset]],
		['base', 'media', [MediaImage, MediaImageCache]],
		['specdraw', 'model', [CanvasKey, DrawDoc, DrawJsonCodec, DrawLayer, DrawMenuItem, DrawShape, DrawTool]],
		['specdraw', 'util', [SpecDrawConsts, SpecDrawStrings]],
		['specdraw', 'coordinator', [
			AboutCoordinator, CanvasInteractionCoordinator, FileDialogCoordinator,
			LayersCoordinator, PaletteCoordinator, PropertiesCoordinator, SpecDrawMenuBuilder
		]],
		['specdraw', 'coordinator', 'interfaces', [
			IAboutCoordinator, ICanvasCoordinator, IDocHost, IDrawFileStore, IFileDialogCoordinator, ILayersCoordinator,
			IPaletteCoordinator, IPropertiesCoordinator, IRecentStore, ISettingsStore, ISpecDrawCoordinator,
			ISpecDrawHost, IToolboxCoordinator, IWelcomeCoordinator, NoOpSpecDrawHost
		]]
	];

	replace [LintOverride] is lintOverrides: [
		LintOverride(rule: LintRuleId:LOCK_WITHOUT_DEFER_UNLOCK, targets: [LintTarget:Member(name: 'lockDoc')])
	];

	local IDrawFileStore is fileStore;
	local IRecentStore is recentStore;
	local ISettingsStore is settingsStore;
	local ISpecDrawHost is appHost: NoOpSpecDrawHost() as ISpecDrawHost;
	local AboutCoordinator is aboutDlg: ();
	local FileDialogCoordinator is fileDlg: ();
	local PaletteCoordinator is paletteCoord;
	local LayersCoordinator is layersCoord;
	local PropertiesCoordinator is propsCoord;
	local CanvasInteractionCoordinator is canvasCoord;

	local Array of DrawDoc is docs: Array();
	local Int is activeIdx: -1;
	local Int is nextUntitledNum: 1;
	local Array of String is recentList: Array();
	local Array of DrawShape is copiedShapes: Array();
	local Int is pasteOffsetCount: 0;
	local Mutex is docMutex: ();
	local |Int| is docLockOwner: 0;
	local Int is docLockDepth: 0;

	local BoolEmitter is welcomeOpenEm: (initial: true);
	local BoolEmitter is recentEmptyEm: (initial: true);
	local StringListEmitter is recentFilesEm: ();
	local [BoolEmitter] is recentSlotVisEms: [];
	local [TextEmitter] is recentSlotLabelEms: [];

	local TextEmitter is windowTitleEm: (initial: SpecDrawStrings:APP_TITLE);
	local TextEmitter is statusTextEm: (initial: 'Ready');
	local EnumEmitter of ThemePreset is themePresetEm: (initial: ThemePreset:DARK);
	local EnumEmitter of RenderQuality is qualityEm: (initial: RenderQuality:MEDIUM);
	local TextEmitter is docSummaryEm: (initial: '');
	local StringListEmitter is tabTitlesEm: ();
	local IntEmitter is activeTabIndexEm: (initial: 0);
	local TextEmitter is activeDocTitleEm: (initial: SpecDrawStrings:CANVAS_PLACEHOLDER_TITLE);
	local TextEmitter is activeDocInfoEm: (initial: SpecDrawStrings:CANVAS_PLACEHOLDER_HINT);

	local FloatEmitter is zoomMinEm: (initial: 22.0);
	local FloatEmitter is zoomMaxEm: (initial: 220.0);
	local FloatEmitter is zoomPercentEm: (initial: 100.0);
	local Int is viewportW: 720;
	local Int is viewportH: 560;
	local Boolean is hasViewportInit: false;

	local Boolean is pagePropSelected: false;
	local BoolEmitter is touchActiveEm: (initial: false);
	local BoolEmitter is selectActiveEm: (initial: true);
	local BoolEmitter is manipulateActiveEm: (initial: false);
	local BoolEmitter is circleActiveEm: (initial: false);
	local BoolEmitter is rectangleActiveEm: (initial: false);
	local BoolEmitter is polygonActiveEm: (initial: false);
	local BoolEmitter is curveActiveEm: (initial: false);
	local BoolEmitter is imageActiveEm: (initial: false);
	local BoolEmitter is textActiveEm: (initial: false);
	local BoolEmitter is textBoxActiveEm: (initial: false);

	local IntEmitter is canvasRevEm: (initial: 0);
	local Int is docRevVal: 0;
	local Array of Int is selectedIds: Array();

	Function() is onRequestExit: local Function(){};

	replace Function is init(IDrawFileStore is fileStore, IRecentStore is recentStore, ISettingsStore is settingsStore){
		:fileStore: fileStore;
		:recentStore: recentStore;
		:settingsStore: settingsStore;
		propsCoord: PropertiesCoordinator(host: :);
		layersCoord: LayersCoordinator(host: :, onDeleteSelected: deleteSelected);
		paletteCoord: PaletteCoordinator(settingsStore: settingsStore, onPickColor: propsCoord:pickPaletteColor);
		paletteCoord:bindDragCallbacks(
			onDragStart: local Function(String is payload){ appHost:setDropCursor(payload: payload); },
			onDragEnd: local Function(String is _payload){ appHost:clearDropCursor(); }
		);
		canvasCoord: CanvasInteractionCoordinator(host: :, propsCoord: propsCoord);
		canvasCoord:onUndo: undo;
		canvasCoord:onRedo: redo;
		canvasCoord:onDeleteSelected: deleteSelected;
		canvasCoord:onNewDrawing: newDrawing;
		canvasCoord:onSetTool: setTool;
		canvasCoord:onToggleSelection: toggleSelection;
		canvasCoord:checkShapeSelected: isShapeSelected;
		canvasCoord:getSelectedBounds: selectedBounds;
		canvasCoord:getZoomFactor: zoomFactor;
		canvasCoord:getZoomPercent: currentZoomPercent;
		canvasCoord:onSetZoomPercent: setZoomPercent;
		canvasCoord:onCtrlScroll: onCtrlScroll;
		canvasCoord:onBumpLayersRev: bumpLayersRev;
		canvasCoord:onBumpDocRev: bumpDocRev;
		MediaImageCache:shared:setAppName(name: 'specdraw');
		themePresetEm:emit(value: settingsStore:loadThemePreset());
		repeat SpecDrawConsts:MAX_RECENT_FILES {
			recentSlotVisEms:push(item: BoolEmitter(initial: false));
			recentSlotLabelEms:push(item: TextEmitter(initial: ''));
		}
		recentList: recentStore:loadRecent();
		syncRecentEmitters();
		syncDocumentEmitters();
	}

	## Breaks callback cycles owned by this coordinator.
	Function is destroy(){
		appHost: NoOpSpecDrawHost() as ISpecDrawHost;
		onRequestExit: local Function(){};
		propsCoord:clearHost();
		layersCoord:clearCallbacks();
		paletteCoord:clearCallbacks();
		canvasCoord:clearCallbacks();
	}

	## ISpecDrawCoordinator emitters & sub-coordinators.
	replace Function of TextEmitter is windowTitle(){ return windowTitleEm; }
	replace Function of TextEmitter is statusText(){ return statusTextEm; }
	replace Function of EnumEmitter of ThemePreset is themePreset(){ return themePresetEm; }
	replace Function of String is toolbarLayout(){ return settingsStore:loadToolbarLayout(); }
	replace Function is saveToolbarLayout(String is layoutJson){ settingsStore:saveToolbarLayout(layoutJson: layoutJson); }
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
	replace Function of ILayersCoordinator is layers(){ return layersCoord; }
	replace Function of IPropertiesCoordinator is properties(){ return propsCoord; }
	replace Function of IPaletteCoordinator is palette(){ return paletteCoord; }
	replace Function of MediaImageCache is imageCache(){ return MediaImageCache:shared; }

	## IDocHost.
	replace Function of Array of Int is selectedShapeIds(){ return selectedIds; }
	replace Function of Int is primarySelectedShapeId(){ return primarySelectedId(); }
	replace Function of Boolean is isPagePropSelected(){ return pagePropSelected; }
	replace Function is setPagePropSelected(Boolean is selected){ pagePropSelected: selected; }
	replace Function is emitStatus(String is text){ statusTextEm:emit(value: text); }
	replace Function is syncAllEmitters(){ syncDocumentEmitters(); }
	replace Function is bumpCanvasRevision(){
		docRevVal: docRevVal + 1;
		bumpCanvasRev();
	}

	local Function of Float is currentZoomPercent(){ return zoomPercentEm:current(); }

	replace Function of FloatEmitter is zoomMinPercent(){ return zoomMinEm; }
	replace Function of FloatEmitter is zoomMaxPercent(){ return zoomMaxEm; }
	replace Function of FloatEmitter is zoomPercent(){ return zoomPercentEm; }

	replace Function is setZoomPercent(Float is percent){
		local Float is minZ: zoomMinEm:current();
		local Float is maxZ: zoomMaxEm:current();
		local Float is clamped: percent;
		if { clamped < minZ } then { clamped: minZ; }
		if { clamped > maxZ } then { clamped: maxZ; }
		local Int is rounded: (clamped + 0.5) as Int;
		zoomPercentEm:emit(value: rounded as Float);
		bumpCanvasRev();
	}

	replace Function is zoomToFit(){
		canvasCoord:panXVal: 0;
		canvasCoord:panYVal: 0;
		recalcZoomBounds(snapToFit: true);
		bumpCanvasRev();
	}

	replace Function is setViewportSize(Int is width, Int is height){
		if { width <= 0 || height <= 0 } then { return; }
		if { hasViewportInit } then {
			local Int is dw: if({ width > viewportW }, { width - viewportW }, { viewportW - width });
			local Int is dh: if({ height > viewportH }, { height - viewportH }, { viewportH - height });
			if { dw <= 20 && dh <= 20 } then { return; }
		}
		hasViewportInit: true;
		viewportW: width;
		viewportH: height;
		recalcZoomBounds(snapToFit: false);
	}

	local Function of Float is computeFitPercent(){
		local Int is pad: SpecDrawConsts:CANVAS_PAD_PX * 2;
		local Int is availW: if({ viewportW - pad > 64 }, { viewportW - pad }, { 64 });
		local Int is availH: if({ viewportH - pad > 64 }, { viewportH - pad }, { 64 });
		local Int is docW: if({ hasActiveDoc() }, { currentDoc():width }, { SpecDrawConsts:DEFAULT_DOC_WIDTH });
		local Int is docH: if({ hasActiveDoc() }, { currentDoc():height }, { SpecDrawConsts:DEFAULT_DOC_HEIGHT });
		if { docW < 1 } then { docW: 1; }
		if { docH < 1 } then { docH: 1; }
		local Float is fitW: ((availW as Float) / (docW as Float)) * 100.0;
		local Float is fitH: ((availH as Float) / (docH as Float)) * 100.0;
		local Float is fit: if({ fitW < fitH }, { fitW }, { fitH });
		if { fit < 5.0 } then { fit: 5.0; }
		return fit;
	}

	local Function is recalcZoomBounds(Boolean is snapToFit){
		local Float is fit: computeFitPercent();
		local Int is minInt: ((fit * 0.25) + 0.5) as Int;
		if { minInt < 5 } then { minInt: 5; }
		local Float is minZ: minInt as Float;
		local Int is maxInt: ((fit + 2.0 * (fit - minZ)) * 2.0 + 0.5) as Int;
		if { maxInt < minInt + 60 } then { maxInt: minInt + 60; }
		local Float is maxZ: maxInt as Float;
		zoomMinEm:emit(value: minZ);
		zoomMaxEm:emit(value: maxZ);
		if { snapToFit } then {
			local Int is fitInt: (fit + 0.5) as Int;
			zoomPercentEm:emit(value: fitInt as Float);
			return;
		}
		local Float is cur: zoomPercentEm:current();
		if { cur < minZ } then {
			zoomPercentEm:emit(value: minZ);
		} else if { cur > maxZ } then {
			zoomPercentEm:emit(value: maxZ);
		}
	}

	## IToolboxCoordinator.
	replace Function of BoolEmitter is isSelectActive(){ return selectActiveEm; }
	replace Function of BoolEmitter is isManipulateActive(){ return manipulateActiveEm; }
	replace Function of BoolEmitter is isTouchActive(){ return touchActiveEm; }
	replace Function of BoolEmitter is isCircleActive(){ return circleActiveEm; }
	replace Function of BoolEmitter is isRectangleActive(){ return rectangleActiveEm; }
	replace Function of BoolEmitter is isPolygonActive(){ return polygonActiveEm; }
	replace Function of BoolEmitter is isCurveActive(){ return curveActiveEm; }
	replace Function of BoolEmitter is isImageActive(){ return imageActiveEm; }
	replace Function of BoolEmitter is isTextActive(){ return textActiveEm; }
	replace Function of BoolEmitter is isTextBoxActive(){ return textBoxActiveEm; }

	replace Function is chooseTouch(){ setTool(tool: DrawTool:TOUCH); }
	replace Function is chooseSelect(){ setTool(tool: DrawTool:SELECT); }
	replace Function is chooseManipulate(){ setTool(tool: DrawTool:MANIPULATE); }
	replace Function is chooseCircle(){ setTool(tool: DrawTool:CIRCLE); }
	replace Function is chooseRectangle(){ setTool(tool: DrawTool:RECTANGLE); }
	replace Function is choosePolygon(){ setTool(tool: DrawTool:POLYGON); }
	replace Function is chooseCurve(){ setTool(tool: DrawTool:CURVE); }
	replace Function is chooseImage(){
		if { !hasActiveDoc() } then { newDrawing(); }
		fileDlg:showOpen(onSelect: startImagePlacement);
	}
	replace Function is chooseText(){ setTool(tool: DrawTool:TEXT); }
	replace Function is chooseTextBox(){ setTool(tool: DrawTool:TEXT_BOX); }

	## Stages an image file from [path] for fixed-aspect-ratio rectangle placement on the canvas.
	Function is startImagePlacement(String is path){
		if { path:length() == 0 } then { return; }
		local PixelCanvas is pc: MediaImageCache:shared:getOrDecode(href: path);
		if { pc:pixelsAddr() == 0 || (pc:width <= 1 && pc:height <= 1 && !MediaImage:isSupportedImagePath(path: path)) } then {
			statusTextEm:emit(value: "Unsupported or unreadable image: {{path}}");
			return;
		}
		local String is dataUri: MediaImage:fileToDataUri(path: path);
		canvasCoord:pendingImageHref: if({ dataUri != '' }, { dataUri }, { path });
		canvasCoord:pendingImageNatW: pc:width;
		canvasCoord:pendingImageNatH: pc:height;
		if { dataUri != '' } then {
			MediaImageCache:shared:cacheCanvas(href: dataUri, pc: pc);
		}
		setTool(tool: DrawTool:IMAGE);
		statusTextEm:emit(value: "Drag on canvas to place image ({{pc:width}}x{{pc:height}})");
	}

	local Function is setTool(DrawTool is tool){
		canvasCoord:activeToolVal: tool;
		touchActiveEm:emit(value: tool == DrawTool:TOUCH);
		selectActiveEm:emit(value: tool == DrawTool:SELECT);
		manipulateActiveEm:emit(value: tool == DrawTool:MANIPULATE);
		circleActiveEm:emit(value: tool == DrawTool:CIRCLE);
		rectangleActiveEm:emit(value: tool == DrawTool:RECTANGLE);
		polygonActiveEm:emit(value: tool == DrawTool:POLYGON);
		curveActiveEm:emit(value: tool == DrawTool:CURVE);
		imageActiveEm:emit(value: tool == DrawTool:IMAGE);
		textActiveEm:emit(value: tool == DrawTool:TEXT);
		textBoxActiveEm:emit(value: tool == DrawTool:TEXT_BOX);
		canvasCoord:resetDragState();
		bumpCanvasRev();
	}

	## ICanvasCoordinator.
	replace Function of IntEmitter is canvasRevision(){ return canvasRevEm; }
	replace Function of Int is docRevision(){ return docRevVal; }
	replace Function of Boolean is hasActiveDoc(){ return activeIdx >= 0 && activeIdx < docs:length(); }
	replace Function of DrawTool is activeTool(){ return canvasCoord:activeToolVal; }

	replace Function of DrawDoc is currentDoc(){
		if { activeIdx >= 0 && activeIdx < docs:length() } then {
			return docs:get(index: activeIdx);
		}
		return DrawDoc();
	}

	replace Function of Int is docWidth(){
		if { hasActiveDoc() } then { return currentDoc():width; }
		return SpecDrawConsts:DEFAULT_DOC_WIDTH;
	}

	replace Function of Int is docHeight(){
		if { hasActiveDoc() } then { return currentDoc():height; }
		return SpecDrawConsts:DEFAULT_DOC_HEIGHT;
	}

	replace Function of Int is docBackgroundColor(){
		if { hasActiveDoc() } then { return currentDoc():backgroundColor; }
		return SpecDrawConsts:COLOR_CANVAS_BG;
	}

	## Binds the window-level [ISpecDrawHost] adapter from the composition root.
	Function is bindHost(ISpecDrawHost is host){
		appHost: host;
	}

	replace Function is lockDoc(){
		local Int is tid: Thread:currentId();
		if { docLockOwner:get() == tid } then {
			docLockDepth: docLockDepth + 1;
			return;
		}
		docMutex:lock();
		docLockOwner:set(value: tid);
		docLockDepth: 1;
	}

	replace Function is unlockDoc(){
		if { docLockOwner:get() == Thread:currentId() } then {
			docLockDepth: docLockDepth - 1;
			if { docLockDepth <= 0 } then {
				docLockDepth: 0;
				docLockOwner:set(value: 0);
				docMutex:unlock();
			}
		}
	}

	replace Function of RenderQuality is renderQuality(){ return qualityEm:current(); }
	replace Function of Float is zoomFactor(){ return zoomPercentEm:current() / 100.0; }
	replace Function of Int is panX(){ return canvasCoord:panXVal; }
	replace Function of Int is panY(){ return canvasCoord:panYVal; }
	replace Function of Boolean is onPanDelta(Int is dx, Int is dy){ return canvasCoord:onPanDelta(dx: dx, dy: dy); }
	replace Function of Boolean is onScrollInput(Int is axis, Int is delta, Boolean is ctrlHeld){
		return canvasCoord:onScrollInput(axis: axis, delta: delta, ctrlHeld: ctrlHeld);
	}
	replace Function of Boolean is onKeyInput(CanvasKey is key, Boolean is pressed, Boolean is ctrlHeld, Boolean is shiftHeld){
		return canvasCoord:onKeyInput(key: key, pressed: pressed, ctrlHeld: ctrlHeld, shiftHeld: shiftHeld);
	}
	replace Function of Boolean is onTextInput(Int is codepoint, Boolean is ctrlHeld, Boolean is altHeld){
		return canvasCoord:onTextInput(codepoint: codepoint, ctrlHeld: ctrlHeld, altHeld: altHeld);
	}
	replace Function of Boolean is isEditingText(){ return canvasCoord:isEditingText(); }
	replace Function of Int is editingTextShapeId(){ return canvasCoord:editingTextShapeId(); }
	replace Function of Int is editingCaretPos(){ return canvasCoord:editingCaretPos(); }
	replace Function is onCtrlScroll(Int is delta){
		if { delta == 0 } then { return; }
		local Float is cur: zoomPercentEm:current();
		local Float is step: if({ delta < 0 }, { cur * 0.1 }, { -(cur * 0.1) });
		if { step > 0.0 && step < 2.0 } then { step: 2.0; }
		if { step < 0.0 && step > -2.0 } then { step: -2.0; }
		setZoomPercent(percent: cur + step);
	}
	replace Function of Boolean is onPinch(Int is phase, Int is scalePermille, Int is dx, Int is dy){
		return canvasCoord:onPinch(phase: phase, scalePermille: scalePermille, dx: dx, dy: dy);
	}
	replace Function of Boolean is onFileDrop(String is path, Int is docX, Int is docY){
		return canvasCoord:onFileDrop(path: path, docX: docX, docY: docY);
	}
	replace Function of Boolean is isRotateMode(){ return canvasCoord:rotateMode; }
	replace Function of Boolean is hasDraftShape(){ return canvasCoord:drafting; }
	replace Function of DrawShape is draftShape(){ return canvasCoord:draft; }
	replace Function is onPointerDown(Int is docX, Int is docY, Boolean is shift: false){
		canvasCoord:onPointerDown(docX: docX, docY: docY, shift: shift);
	}
	replace Function is onPointerMove(Int is docX, Int is docY){ canvasCoord:onPointerMove(docX: docX, docY: docY); }
	replace Function is onPointerUp(Int is docX, Int is docY){ canvasCoord:onPointerUp(docX: docX, docY: docY); }
	replace Function is finishNodeDraft(){ canvasCoord:finishNodeDraft(); }
	replace Function is cancelNodeDraft(){ canvasCoord:cancelNodeDraft(); }

	replace Function of Int is selectedShapeId(){ return primarySelectedId(); }

	replace Function of Boolean is isShapeSelected(Int is shapeId){
		local Boolean is found: false;
		selectedIds:each(action: local Function(Int is id){
			if { id == shapeId } then { found: true; }
		});
		return found;
	}

	replace Function of Array of Int is selectedBounds(){
		local Array of Int is out: Array();
		if { !hasActiveDoc() || selectedIds:length() == 0 } then { return out; }
		local DrawDoc is doc: currentDoc();
		local Boolean is hasAny: false;
		local Int is minX: 0;
		local Int is minY: 0;
		local Int is maxX: 0;
		local Int is maxY: 0;
		selectedIds:each(action: local Function(Int is sid){
			local DrawShape is s: doc:findShapeById(shapeId: sid);
			if { s:id > 0 } then {
				local Int is x2: s:x + s:w;
				local Int is y2: s:y + s:h;
				if { !hasAny } then {
					minX: s:x;
					minY: s:y;
					maxX: x2;
					maxY: y2;
					hasAny: true;
				} else {
					if { s:x < minX } then { minX: s:x; }
					if { s:y < minY } then { minY: s:y; }
					if { x2 > maxX } then { maxX: x2; }
					if { y2 > maxY } then { maxY: y2; }
				}
			}
		});
		if { !hasAny } then { return out; }
		out:add(item: minX);
		out:add(item: minY);
		out:add(item: maxX - minX);
		out:add(item: maxY - minY);
		return out;
	}

	local Function of Int is primarySelectedId(){
		if { selectedIds:length() == 0 } then { return -1; }
		return selectedIds:get(index: selectedIds:length() - 1);
	}

	replace Function is clearSelection(){
		selectedIds:clear();
		canvasCoord:rotateMode: false;
	}

	replace Function is setSingleSelection(Int is id){
		selectedIds:clear();
		if { id > 0 } then { selectedIds:add(item: id); }
		canvasCoord:rotateMode: false;
	}

	local Function is toggleSelection(Int is id){
		local Int is foundIdx: -1;
		times selectedIds:length() { (Int is i)
			if { foundIdx < 0 && selectedIds:get(index: i) == id } then {
				foundIdx: i;
			}
		}
		if { foundIdx >= 0 } then {
			selectedIds:removeAt(index: foundIdx);
			canvasCoord:rotateMode: false;
			return;
		}
		if { id > 0 } then { selectedIds:add(item: id); }
		canvasCoord:rotateMode: false;
	}

	replace Function of String is captureUndoSnapshot(){
		if { !hasActiveDoc() } then { return ''; }
		return DrawJsonCodec():encodeDoc(doc: currentDoc());
	}

	replace Function is pushUndoSnapshot(String is snap){
		if { !hasActiveDoc() || snap:length() == 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		if { doc:undoStack:length() >= SpecDrawConsts:MAX_UNDO_STEPS } then {
			doc:undoStack:removeAt(index: 0);
		}
		doc:undoStack:add(item: snap);
		doc:redoStack:clear();
	}

	local Function is restoreSnapshot(String is snap, String is label, Boolean is pushToRedo){
		local DrawDoc is doc: currentDoc();
		local String is curSnap: captureUndoSnapshot();
		local DrawDoc is restored: DrawJsonCodec():decodeDoc(jsonText: snap, fallbackTitle: doc:title, filePath: doc:filePath);
		restored:dirty: true;
		restored:undoStack: doc:undoStack;
		restored:redoStack: doc:redoStack;
		if { curSnap:length() > 0 } then {
			if { pushToRedo } then {
				restored:redoStack:add(item: curSnap);
			} else {
				restored:undoStack:add(item: curSnap);
			}
		}
		docs:set(index: activeIdx, item: restored);
		clearSelection();
		canvasCoord:resetDragState();
		statusTextEm:emit(value: label);
		syncDocumentEmitters();
	}

	replace Function is undo(){
		if { !hasActiveDoc() } then { return; }
		lockDoc();
		Defer:push(action: unlockDoc);
		local DrawDoc is doc: currentDoc();
		if { doc:undoStack:length() == 0 } then {
			statusTextEm:emit(value: 'Nothing to undo');
			return;
		}
		local String is snap: doc:undoStack:get(index: doc:undoStack:length() - 1);
		doc:undoStack:removeAt(index: doc:undoStack:length() - 1);
		restoreSnapshot(snap: snap, label: 'Undo', pushToRedo: true);
	}

	replace Function is redo(){
		if { !hasActiveDoc() } then { return; }
		lockDoc();
		Defer:push(action: unlockDoc);
		local DrawDoc is doc: currentDoc();
		if { doc:redoStack:length() == 0 } then {
			statusTextEm:emit(value: 'Nothing to redo');
			return;
		}
		local String is snap: doc:redoStack:get(index: doc:redoStack:length() - 1);
		doc:redoStack:removeAt(index: doc:redoStack:length() - 1);
		restoreSnapshot(snap: snap, label: 'Redo', pushToRedo: false);
	}

	replace Function is deleteSelected(){
		if { !hasActiveDoc() || selectedIds:length() == 0 } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local DrawDoc is doc: currentDoc();
		local Int is removed: 0;
		selectedIds:each(action: local Function(Int is sid){
			if { doc:removeShapeById(shapeId: sid) } then {
				removed: removed + 1;
			}
		});
		if { removed > 0 } then {
			statusTextEm:emit(value: "Deleted {{removed}} shape(s)");
			clearSelection();
			syncDocumentEmitters();
		}
	}

	local Function is bumpCanvasRev(){ canvasRevEm:emit(value: canvasRevEm:current() + 1); }
	local Function is bumpDocRev(){ docRevVal: docRevVal + 1; }
	local Function is bumpLayersRev(){ layersCoord:bumpRevision(); }

	## IWelcomeCoordinator emitters.
	replace Function of BoolEmitter is isOpen(){ return welcomeOpenEm; }
	replace Function of BoolEmitter is isRecentEmpty(){ return recentEmptyEm; }
	replace Function of StringListEmitter is recentFiles(){ return recentFilesEm; }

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
	replace Function of Array of DrawMenuItem is topMenuBarMenus(){
		return SpecDrawMenuBuilder:buildMenus(
			theme: themePresetEm:current(),
			quality: qualityEm:current(),
			onNew: newDrawing,
			onOpen: requestOpen,
			onWelcome: openWelcome,
			onSave: saveDrawing,
			onSaveAs: requestSaveAs,
			onExportSvg: requestExportSvg,
			onCloseTab: closeActiveTab,
			onQuit: requestQuit,
			onUndo: undo,
			onRedo: redo,
			onCut: cutSelectedShapes,
			onCopy: copySelectedShapes,
			onPaste: pasteCopiedShapes,
			onLightTheme: setLightTheme,
			onDarkTheme: setDarkTheme,
			onQualityLow: setQualityLow,
			onQualityMedium: setQualityMedium,
			onQualityHigh: setQualityHigh,
			onOpenPageProps: openPageProperties,
			onAbout: aboutDlg:open
		);
	}

	local Function is setLightTheme(){ setTheme(preset: ThemePreset:LIGHT, label: 'Theme: Light'); }
	local Function is setDarkTheme(){ setTheme(preset: ThemePreset:DARK, label: 'Theme: Dark'); }

	local Function is setTheme(ThemePreset is preset, String is label){
		themePresetEm:emit(value: preset);
		settingsStore:saveThemePreset(preset: preset);
		statusTextEm:emit(value: label);
	}

	local Function is setQualityLow(){ setQuality(q: RenderQuality:LOW, label: 'Quality: Low'); }
	local Function is setQualityMedium(){ setQuality(q: RenderQuality:MEDIUM, label: 'Quality: Medium'); }
	local Function is setQualityHigh(){ setQuality(q: RenderQuality:HIGH, label: 'Quality: High'); }

	local Function is setQuality(RenderQuality is q, String is label){
		qualityEm:emit(value: q);
		statusTextEm:emit(value: label);
		bumpCanvasRev();
	}

	## Cuts selected shapes to the internal clipboard.
	Function is cutSelectedShapes(){
		if { !hasActiveDoc() || selectedIds:length() == 0 } then {
			statusTextEm:emit(value: 'Nothing selected to cut');
			return;
		}
		copySelectedShapes();
		deleteSelected();
	}

	## Copies selected shapes to the internal clipboard.
	Function is copySelectedShapes(){
		if { !hasActiveDoc() || selectedIds:length() == 0 } then {
			statusTextEm:emit(value: 'Nothing selected to copy');
			return;
		}
		local DrawDoc is doc: currentDoc();
		local Array of DrawShape is nextCopied: Array();
		times selectedIds:length() { (Int is i)
			local DrawShape is s: doc:findShapeById(shapeId: selectedIds:get(index: i));
			if { s:id > 0 } then {
				nextCopied:add(item: s:cloneWithId(newId: s:id));
			}
		}
		copiedShapes: nextCopied;
		pasteOffsetCount: 0;
		statusTextEm:emit(value: "Copied {{copiedShapes:length()}} shape(s)");
	}

	## Pastes previously copied shapes into the active layer with an incremental offset.
	Function is pasteCopiedShapes(){
		if { !hasActiveDoc() || copiedShapes:length() == 0 } then {
			statusTextEm:emit(value: 'Nothing to paste');
			return;
		}
		local DrawDoc is doc: currentDoc();
		local DrawLayer is target: doc:findLayerById(layerId: doc:activeLayerId);
		if { target:id <= 0 && doc:layers:length() > 0 } then {
			target: doc:layers:get(index: 0);
		}
		if { target:id <= 0 } then { return; }

		pushUndoSnapshot(snap: captureUndoSnapshot());
		pasteOffsetCount: pasteOffsetCount + 1;
		local Int is offset: pasteOffsetCount * 12;
		local Array of Int is newSel: Array();
		times copiedShapes:length() { (Int is i)
			local Int is nsid: doc:nextShapeId;
			doc:nextShapeId: doc:nextShapeId + 1;
			local DrawShape is cloned: copiedShapes:get(index: i):cloneWithId(newId: nsid);
			cloned:moveBy(dx: offset, dy: offset);
			target:shapes:add(item: cloned);
			newSel:add(item: nsid);
		}
		selectedIds: newSel;
		pagePropSelected: false;
		doc:dirty: true;
		syncAllEmitters();
		statusTextEm:emit(value: "Pasted {{newSel:length()}} shape(s)");
	}

	local Function is openPageProperties(){
		clearSelection();
		pagePropSelected: true;
		propsCoord:sync();
		bumpLayersRev();
		bumpCanvasRev();
		statusTextEm:emit(value: 'Page properties');
	}

	## Opens the Welcome dialog.
	Function is openWelcome(){
		recentList: recentStore:loadRecent();
		syncRecentEmitters();
		welcomeOpenEm:emit(value: true);
	}

	replace Function is close(){ welcomeOpenEm:emit(value: false); }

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

	replace Function is requestOpen(){ fileDlg:showOpen(onSelect: openPath); }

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
		clearSelection();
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

	local Function is closeActiveTab(){ closeTab(index: activeIdx); }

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

	local Function is requestExportSvg(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		fileDlg:showSave(suggestedName: SpecDrawStrings:UNTITLED_SVG_FILENAME, onSelect: exportSvgToPath);
	}

	## Exports the active drawing to an SVG file without changing `doc:filePath` or `doc:dirty`.
	Function is exportSvgToPath(String is path){
		if { path:length() == 0 || activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		local DrawDoc is doc: docs:get(index: activeIdx);
		if { fileStore:writeDoc(path: path, doc: doc) } then {
			statusTextEm:emit(value: "Exported {{path}}");
		}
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
		local Int is found: -1;
		times docs:length() { (Int is i)
			if { found < 0 && docs:get(index: i):filePath == path } then {
				found: i;
			}
		}
		return found;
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
		local [String] is paths: [];
		recentList:each(action: local Function(String is p){ paths:push(item: p); });
		recentFilesEm:emit(value: paths);
		times recentSlotVisEms:length() { (Int is i)
			local Boolean is has: i < recentList:length();
			recentSlotVisEms:get(index: i, default: BoolEmitter()):emit(value: has);
			recentSlotLabelEms:get(index: i, default: TextEmitter()):emit(value: if({ has }, { recentList:get(index: i) }, { '' }));
		}
	}

	local Function is syncDocumentEmitters(){
		local [String] is titles: [];
		docs:each(action: local Function(DrawDoc is d){
			titles:push(item: d:displayTitle());
		});
		tabTitlesEm:emit(value: titles);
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
		propsCoord:sync();
		bumpLayersRev();
		bumpDocRev();
		recalcZoomBounds(snapToFit: false);
		bumpCanvasRev();
	}
}
