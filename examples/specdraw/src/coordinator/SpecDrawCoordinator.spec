#! Package specdraw:coordinator
#! Root CIMV coordinator for SpecDraw.

## Coordinates open documents, tabs, tools, canvas overlay, recent files, menus, and dialogs.
Class of
	ISpecDrawCoordinator, IWelcomeCoordinator, IToolboxCoordinator, ICanvasCoordinator,
	ILayersCoordinator, IPropertiesCoordinator, IPaletteCoordinator
is SpecDrawCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', [as Defer(), as Thread(), as Time()]],
		['base', 'math', as Math()],
		['base', 'struct', [Array, List]],
		['base', 'signal', [BoolEmitter, EnumEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [Color, GradientStop, ThemePreset]],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['base', 'wardrobe', TreeNode],
		['specdraw', 'model', [ColorPalette, DocUnit, DrawDoc, DrawJsonCodec, DrawLayer, DrawShape, DrawTool, FillKind, PaletteDef, ShapeKind, ShapeNode]],
		['specdraw', 'util', [SpecDrawConsts, SpecDrawIcons, SpecDrawStrings]],
		['specdraw', 'coordinator', [AboutCoordinator, FileDialogCoordinator]],
		['specdraw', 'coordinator', 'interfaces', [
			IAboutCoordinator, ICanvasCoordinator, IDrawFileStore, IFileDialogCoordinator, ILayersCoordinator,
			IPaletteCoordinator, IPropertiesCoordinator, IRecentStore, ISettingsStore, ISpecDrawCoordinator,
			IToolboxCoordinator, IWelcomeCoordinator
		]]
	];

	local IDrawFileStore is fileStore;
	local IRecentStore is recentStore;
	local ISettingsStore is settingsStore;
	local AboutCoordinator is aboutDlg: ();
	local FileDialogCoordinator is fileDlg: ();

	local Array of DrawDoc is docs: Array();
	local Int is activeIdx: -1;
	local Int is nextUntitledNum: 1;
	local Array of String is recentList: Array();
	local Int is docMutex: Thread:mutexCreate();
	local |Int| is docLockOwner: 0;
	local Int is docLockDepth: 0;

	local BoolEmitter is welcomeOpenEm: (initial: true);
	local BoolEmitter is recentEmptyEm: (initial: true);
	local Array of BoolEmitter is recentSlotVisEms: Array();
	local Array of TextEmitter is recentSlotLabelEms: Array();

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
	local BoolEmitter is pagePropVisibleEm: (initial: false);
	local BoolEmitter is shapePropVisibleEm: (initial: false);
	local BoolEmitter is rectCornerVisibleEm: (initial: false);
	local BoolEmitter is gradPropVisibleEm: (initial: false);
	local BoolEmitter is linearGradVisibleEm: (initial: false);
	local BoolEmitter is solidFillVisibleEm: (initial: true);
	local BoolEmitter is propEmptyVisibleEm: (initial: true);
	local IntEmitter is gradStopRevEm: (initial: 0);
	local IntEmitter is selectedGradStopIdxEm: (initial: 0);
	local FloatEmitter is selectedGradStopOffsetPctEm: (initial: 0.0);
	local IntEmitter is selectedGradStopColorEm: (initial: 0xFF4C8BF5);
	local FloatEmitter is selectedGradStopAlphaPctEm: (initial: 100.0);
	local BoolEmitter is canRemoveGradStopEm: (initial: false);
	local Int is selectedGradStopIdx: 0;
	local Int is gradDragHandle: -1;
	local FloatEmitter is pageWidthEm: (initial: 800.0);
	local FloatEmitter is pageHeightEm: (initial: 600.0);
	local IntEmitter is pageUnitIdxEm: (initial: 0);
	local IntEmitter is pageBgColorEm: (initial: 0xFFFFFFFF);
	local BoolEmitter is pageGridEnabledEm: (initial: false);
	local BoolEmitter is pageSnapToGridEm: (initial: false);
	local FloatEmitter is pageGridSpacingEm: (initial: 20.0);
	local FloatEmitter is shapeBorderWidthEm: (initial: 2.0);
	local FloatEmitter is shapeCornerRadiusEm: (initial: 0.0);
	local IntEmitter is shapeFillKindIdxEm: (initial: 0);
	local IntEmitter is shapeBorderColorEm: (initial: 0xFF1B3A70);
	local IntEmitter is shapeFillColorEm: (initial: 0xFF4C8BF5);
	local IntEmitter is shapeFillColor2Em: (initial: 0xFF1E3A8A);
	local FloatEmitter is shapeGradAngleEm: (initial: 0.0);
	local IntEmitter is layersRevEm: (initial: 0);

	local IntEmitter is paletteIdxEm: (initial: 0);
	local IntEmitter is paletteRevEm: (initial: 0);
	local StringListEmitter is paletteNamesEm: (initial: [SpecDrawStrings:PALETTE_BASIC]);
	local BoolEmitter is paletteEditorOpenEm: (initial: false);
	local Array of PaletteDef is palettesList: Array();
	local Int is editorSwatchIdx: 0;
	local Array of Int is basicPaletteColors: ColorPalette:basicColors();
	local String is armedSwatchTarget: '';
	local BoolEmitter is armPageBgEm: (initial: false);
	local BoolEmitter is armBorderColEm: (initial: false);
	local BoolEmitter is armFillColEm: (initial: false);
	local BoolEmitter is armFillCol2Em: (initial: false);
	local BoolEmitter is armGradStopEm: (initial: false);

	local DrawTool is activeToolVal: DrawTool:SELECT;
	local BoolEmitter is touchActiveEm: (initial: false);
	local BoolEmitter is selectActiveEm: (initial: true);
	local BoolEmitter is manipulateActiveEm: (initial: false);
	local BoolEmitter is circleActiveEm: (initial: false);
	local BoolEmitter is rectangleActiveEm: (initial: false);
	local BoolEmitter is polygonActiveEm: (initial: false);
	local BoolEmitter is curveActiveEm: (initial: false);
	local Int is panXVal: 0;
	local Int is panYVal: 0;
	local Float is pinchStartZoom: 100.0;

	local IntEmitter is canvasRevEm: (initial: 0);
	local Int is docRevVal: 0;
	local Array of Int is selectedIds: Array();
	local Boolean is rotateMode: false;
	local Boolean is drafting: false;
	local DrawShape is draft: ();
	local Int is dragMode: 0;
	local Int is resizeHandle: -1;
	local Int is editNodeIdx: -1;
	local Int is editHandlePart: 0;
	local Int is lastNodeClickMs: 0;
	local Int is lastNodeClickShapeId: -1;
	local Int is lastNodeClickIdx: -1;
	local Boolean is curvingHandle: false;
	local Boolean is movedDuringDrag: false;
	local Boolean is wasSelectedBeforeDown: false;
	local Int is dragStartX: 0;
	local Int is dragStartY: 0;
	local Int is lastDragX: 0;
	local Int is lastDragY: 0;
	local Int is origX: 0;
	local Int is origY: 0;
	local Int is origW: 0;
	local Int is origH: 0;
	local Int is rotateCenterX: 0;
	local Int is rotateCenterY: 0;
	local Float is rotateStartRad: 0.0;
	local Float is lastRotateRad: 0.0;
	local Array of Int is resizeOrigIds: Array();
	local Array of Int is resizeOrigXs: Array();
	local Array of Int is resizeOrigYs: Array();
	local Array of Int is resizeOrigWs: Array();
	local Array of Int is resizeOrigHs: Array();
	local String is pendingDragUndo: '';

	Function is onRequestExit: local Function(){};

	replace Function is init(IDrawFileStore is fileStore, IRecentStore is recentStore, ISettingsStore is settingsStore){
		:fileStore: fileStore;
		:recentStore: recentStore;
		:settingsStore: settingsStore;
		themePresetEm:emit(value: settingsStore:loadThemePreset());
		local Int is i: 0;
		while { i < SpecDrawConsts:MAX_RECENT_FILES } {
			recentSlotVisEms:add(item: BoolEmitter(initial: false));
			recentSlotLabelEms:add(item: TextEmitter(initial: ''));
			i: i + 1;
		}
		recentList: recentStore:loadRecent();
		loadPalettesFromStore();
		syncRecentEmitters();
		syncDocumentEmitters();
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
	replace Function of ILayersCoordinator is layers(){ return :; }
	replace Function of IPropertiesCoordinator is properties(){ return :; }
	replace Function of IPaletteCoordinator is palette(){ return :; }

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
		panXVal: 0;
		panYVal: 0;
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

	## IPropertiesCoordinator.
	replace Function of BoolEmitter is isPageVisible(){ return pagePropVisibleEm; }
	replace Function of BoolEmitter is isShapeVisible(){ return shapePropVisibleEm; }
	replace Function of BoolEmitter is isRectCornerVisible(){ return rectCornerVisibleEm; }
	replace Function of BoolEmitter is isGradientVisible(){ return gradPropVisibleEm; }
	replace Function of BoolEmitter is isLinearGradVisible(){ return linearGradVisibleEm; }
	replace Function of BoolEmitter is isSolidFillVisible(){ return solidFillVisibleEm; }
	replace Function of IntEmitter is gradStopRev(){ return gradStopRevEm; }
	replace Function of IntEmitter is selectedGradStopIndex(){ return selectedGradStopIdxEm; }
	replace Function of FloatEmitter is selectedGradStopOffsetPct(){ return selectedGradStopOffsetPctEm; }
	replace Function of IntEmitter is selectedGradStopColor(){ return selectedGradStopColorEm; }
	replace Function of FloatEmitter is selectedGradStopAlphaPct(){ return selectedGradStopAlphaPctEm; }
	replace Function of BoolEmitter is canRemoveGradStop(){ return canRemoveGradStopEm; }
	replace Function of Array of GradientStop is activeGradStops(){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return Array(); }
		local DrawShape is s: currentDoc():findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return Array(); }
		s:ensureGradStops();
		return s:gradStops;
	}
	replace Function of BoolEmitter is isEmptyVisible(){ return propEmptyVisibleEm; }
	replace Function of FloatEmitter is pageWidth(){ return pageWidthEm; }
	replace Function of FloatEmitter is pageHeight(){ return pageHeightEm; }
	replace Function of IntEmitter is pageUnitIndex(){ return pageUnitIdxEm; }
	replace Function of IntEmitter is pageBackgroundColor(){ return pageBgColorEm; }
	replace Function of BoolEmitter is pageGridEnabled(){ return pageGridEnabledEm; }
	replace Function of BoolEmitter is pageSnapToGrid(){ return pageSnapToGridEm; }
	replace Function of FloatEmitter is pageGridSpacing(){ return pageGridSpacingEm; }
	replace Function of FloatEmitter is shapeBorderWidth(){ return shapeBorderWidthEm; }
	replace Function of FloatEmitter is shapeCornerRadius(){ return shapeCornerRadiusEm; }
	replace Function of IntEmitter is shapeFillKindIndex(){ return shapeFillKindIdxEm; }
	replace Function of IntEmitter is shapeBorderColor(){ return shapeBorderColorEm; }
	replace Function of IntEmitter is shapeFillColor(){ return shapeFillColorEm; }
	replace Function of IntEmitter is shapeFillColor2(){ return shapeFillColor2Em; }
	replace Function of FloatEmitter is shapeGradAngle(){ return shapeGradAngleEm; }

	replace Function is setPageWidth(Float is width){
		if { !hasActiveDoc() } then { return; }
		local Int is nextW: (width + 0.5) as Int;
		if { nextW < 1 } then { nextW: 1; }
		if { nextW > 16384 } then { nextW: 16384; }
		local DrawDoc is doc: currentDoc();
		if { doc:width == nextW } then { return; }
		doc:width: nextW;
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is setPageHeight(Float is height){
		if { !hasActiveDoc() } then { return; }
		local Int is nextH: (height + 0.5) as Int;
		if { nextH < 1 } then { nextH: 1; }
		if { nextH > 16384 } then { nextH: 16384; }
		local DrawDoc is doc: currentDoc();
		if { doc:height == nextH } then { return; }
		doc:height: nextH;
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is setPageUnitIndex(Int is index){
		if { !hasActiveDoc() } then { return; }
		local DocUnit is nextU: if({ index == 1 }, { DocUnit:POINTS }, { DocUnit:PIXELS });
		local DrawDoc is doc: currentDoc();
		if { doc:unit == nextU } then { return; }
		doc:unit: nextU;
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is setPageGridEnabled(Boolean is enabled){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		if { doc:gridEnabled == enabled } then { return; }
		doc:gridEnabled: enabled;
		doc:dirty: true;
		pageGridEnabledEm:emit(value: enabled);
		bumpCanvasRev();
	}

	replace Function is setPageSnapToGrid(Boolean is enabled){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		if { doc:snapToGrid == enabled } then { return; }
		doc:snapToGrid: enabled;
		doc:dirty: true;
		pageSnapToGridEm:emit(value: enabled);
	}

	replace Function is setPageGridSpacing(Float is spacing){
		if { !hasActiveDoc() } then { return; }
		local Int is nextSp: (spacing + 0.5) as Int;
		if { nextSp < 4 } then { nextSp: 4; }
		if { nextSp > 256 } then { nextSp: 256; }
		local DrawDoc is doc: currentDoc();
		if { doc:gridSpacing == nextSp } then { return; }
		doc:gridSpacing: nextSp;
		doc:dirty: true;
		pageGridSpacingEm:emit(value: nextSp as Float);
		if { doc:gridEnabled } then { bumpCanvasRev(); }
	}

	replace Function of BoolEmitter is isSwatchTargetArmed(String is targetId){
		if { targetId == 'page_bg' } then { return armPageBgEm; }
		if { targetId == 'border' } then { return armBorderColEm; }
		if { targetId == 'fill1' } then { return armFillColEm; }
		if { targetId == 'fill2' } then { return armFillCol2Em; }
		if { targetId == 'grad_stop' } then { return armGradStopEm; }
		return BoolEmitter(initial: false);
	}

	replace Function is armSwatchTarget(String is targetId){
		if { armedSwatchTarget == targetId } then {
			armedSwatchTarget: '';
		} else {
			armedSwatchTarget: targetId;
			statusTextEm:emit(value: 'Click a palette swatch to assign color');
		}
		syncArmedSwatchEmitters();
	}

	replace Function is pickPaletteColor(String is payload){
		if { armedSwatchTarget == '' } then { return; }
		local String is target: armedSwatchTarget;
		armedSwatchTarget: '';
		syncArmedSwatchEmitters();
		if { target == 'page_bg' } then { dropPageBackgroundColor(payload: payload); return; }
		if { target == 'border' } then { dropShapeBorderColor(payload: payload); return; }
		if { target == 'fill1' } then { dropShapeFillColor(payload: payload); return; }
		if { target == 'fill2' } then { dropShapeFillColor2(payload: payload); return; }
		if { target == 'grad_stop' } then { dropSelectedGradStopColor(payload: payload); }
	}

	local Function is syncArmedSwatchEmitters(){
		armPageBgEm:emit(value: armedSwatchTarget == 'page_bg');
		armBorderColEm:emit(value: armedSwatchTarget == 'border');
		armFillColEm:emit(value: armedSwatchTarget == 'fill1');
		armFillCol2Em:emit(value: armedSwatchTarget == 'fill2');
		armGradStopEm:emit(value: armedSwatchTarget == 'grad_stop');
	}

	replace Function is dropPageBackgroundColor(String is payload){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		local Int is col: ColorPalette:decodePayload(payload: payload, fallback: doc:backgroundColor);
		doc:backgroundColor: col;
		doc:dirty: true;
		statusTextEm:emit(value: 'Updated page background');
		syncDocumentEmitters();
	}

	replace Function is setShapeBorderWidth(Float is width){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		local Int is nextW: (width + 0.5) as Int;
		if { nextW < 0 } then { nextW: 0; }
		if { nextW > 64 } then { nextW: 64; }
		if { s:strokeWidth == nextW } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		s:strokeWidth: nextW;
		doc:dirty: true;
		statusTextEm:emit(value: "Shape #{{s:id}} border thickness: {{nextW}}");
		syncDocumentEmitters();
	}

	replace Function is dropShapeBorderColor(String is payload){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local Int is col: ColorPalette:decodePayload(payload: payload, fallback: s:strokeColor);
		s:strokeColor: col;
		doc:dirty: true;
		statusTextEm:emit(value: "Updated shape #{{s:id}} border color");
		syncDocumentEmitters();
	}

	replace Function is dropShapeFillColor(String is payload){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local Int is col: ColorPalette:decodePayload(payload: payload, fallback: s:fillColor);
		s:fillColor: col;
		doc:dirty: true;
		statusTextEm:emit(value: "Updated shape #{{s:id}} fill color");
		syncDocumentEmitters();
	}

	replace Function is setShapeCornerRadius(Float is radius){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		local Int is nextR: (radius + 0.5) as Int;
		if { nextR < 0 } then { nextR: 0; }
		if { nextR > 512 } then { nextR: 512; }
		if { s:cornerRadius == nextR } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		s:cornerRadius: nextR;
		doc:dirty: true;
		statusTextEm:emit(value: "Shape #{{s:id}} corner radius: {{nextR}}");
		syncDocumentEmitters();
	}

	replace Function is setShapeFillKindIndex(Int is index){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		local FillKind is nextFk: FillKind:SOLID;
		if { index == 1 } then { nextFk: FillKind:LINEAR_GRADIENT; }
		if { index == 2 } then { nextFk: FillKind:RADIAL_GRADIENT; }
		if { index == 3 } then { nextFk: FillKind:CONICAL_GRADIENT; }
		if { s:fillKind == nextFk } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		s:fillKind: nextFk;
		s:ensureGradStops();
		s:hasCustomGradCoords: false;
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is dropShapeFillColor2(String is payload){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local Int is col: ColorPalette:decodePayload(payload: payload, fallback: s:fillColor2);
		s:fillColor2: col;
		doc:dirty: true;
		statusTextEm:emit(value: "Updated shape #{{s:id}} gradient color");
		syncDocumentEmitters();
	}

	replace Function is setShapeGradAngle(Float is angle){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		s:gradAngleDeg: angle;
		s:hasCustomGradCoords: false;
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is selectGradStop(Int is index){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawShape is s: currentDoc():findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		s:ensureGradStops();
		local Int is n: s:gradStops:length();
		if { n == 0 } then { return; }
		selectedGradStopIdx: if({ index < 0 }, { 0 }, { if({ index >= n }, { n - 1 }, { index }) });
		armedSwatchTarget: 'grad_stop';
		syncArmedSwatchEmitters();
		syncPropertiesEmitters();
	}

	replace Function is addGradStop(Float is offset: -1.0){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		s:ensureGradStops();
		local Float is newOff: offset;
		if { newOff < 0.0 } then {
			local Int is n: s:gradStops:length();
			if { selectedGradStopIdx >= 0 && selectedGradStopIdx + 1 < n } then {
				newOff: (s:gradStops:get(index: selectedGradStopIdx):offset + s:gradStops:get(index: selectedGradStopIdx + 1):offset) * 0.5;
			} else if { n >= 2 } then {
				newOff: (s:gradStops:get(index: n - 2):offset + s:gradStops:get(index: n - 1):offset) * 0.5;
			} else {
				newOff: 0.5;
			}
		}
		if { newOff < 0.0 } then { newOff: 0.0; }
		if { newOff > 1.0 } then { newOff: 1.0; }
		local Int is baseArgb: if({ selectedGradStopIdx >= 0 && selectedGradStopIdx < s:gradStops:length() }, {
			DrawShape:colorToArgb(c: s:gradStops:get(index: selectedGradStopIdx):color)
		}, {
			s:fillColor
		});
		local GradientStop is inserted: (offset: newOff, color: DrawShape:argbToColor(argb: baseArgb));
		s:gradStops:add(item: inserted);
		local Int is insIdx: s:gradStops:length() - 1;
		while { insIdx > 0 && s:gradStops:get(index: insIdx - 1):offset > newOff } {
			local GradientStop is prev: s:gradStops:get(index: insIdx - 1);
			s:gradStops:set(index: insIdx - 1, item: inserted);
			s:gradStops:set(index: insIdx, item: prev);
			insIdx: insIdx - 1;
		}
		selectedGradStopIdx: insIdx;
		s:syncLegacyFillColorsFromStops();
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is removeSelectedGradStop(){
		removeGradStop(index: selectedGradStopIdx);
	}

	replace Function is removeGradStop(Int is index){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		s:ensureGradStops();
		if { s:gradStops:length() <= 2 } then { return; }
		if { index < 0 || index >= s:gradStops:length() } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		s:gradStops:removeAt(index: index);
		if { selectedGradStopIdx >= s:gradStops:length() } then {
			selectedGradStopIdx: s:gradStops:length() - 1;
		}
		s:syncLegacyFillColorsFromStops();
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is setGradStopOffset(Int is index, Float is offset01, Boolean is commitUndo: true){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		s:ensureGradStops();
		if { index < 0 || index >= s:gradStops:length() } then { return; }
		if { commitUndo } then {
			pushUndoSnapshot(snap: captureUndoSnapshot());
		}
		local Float is cl: if({ offset01 < 0.0 }, { 0.0 }, { if({ offset01 > 1.0 }, { 1.0 }, { offset01 }) });
		local GradientStop is target: s:gradStops:get(index: index);
		target:offset: cl;
		local Int is curIdx: index;
		while { curIdx > 0 && s:gradStops:get(index: curIdx - 1):offset > s:gradStops:get(index: curIdx):offset } {
			local GradientStop is prev: s:gradStops:get(index: curIdx - 1);
			s:gradStops:set(index: curIdx - 1, item: target);
			s:gradStops:set(index: curIdx, item: prev);
			curIdx: curIdx - 1;
		}
		while { curIdx + 1 < s:gradStops:length() && s:gradStops:get(index: curIdx + 1):offset < s:gradStops:get(index: curIdx):offset } {
			local GradientStop is nxt: s:gradStops:get(index: curIdx + 1);
			s:gradStops:set(index: curIdx + 1, item: target);
			s:gradStops:set(index: curIdx, item: nxt);
			curIdx: curIdx + 1;
		}
		selectedGradStopIdx: curIdx;
		s:syncLegacyFillColorsFromStops();
		doc:dirty: true;
		if { commitUndo } then {
			syncDocumentEmitters();
		} else {
			docRevVal: docRevVal + 1;
			syncPropertiesEmitters();
			bumpCanvasRev();
		}
	}

	replace Function is setSelectedGradStopOffsetPct(Float is pct){
		setGradStopOffset(index: selectedGradStopIdx, offset01: pct / 100.0, commitUndo: true);
	}

	replace Function is setSelectedGradStopAlphaPct(Float is pct){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		s:ensureGradStops();
		if { selectedGradStopIdx < 0 || selectedGradStopIdx >= s:gradStops:length() } then { return; }
		local Int is a: ((if({ pct < 0.0 }, { 0.0 }, { if({ pct > 100.0 }, { 100.0 }, { pct }) }) * 255.0 / 100.0) + 0.5) as Int;
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local GradientStop is st: s:gradStops:get(index: selectedGradStopIdx);
		local Int is curArgb: st:color:toArgb();
		st:color: DrawShape:argbToColor(argb: (curArgb & 0x00FFFFFF) | (a << 24));
		s:syncLegacyFillColorsFromStops();
		doc:dirty: true;
		syncDocumentEmitters();
	}

	replace Function is dropSelectedGradStopColor(String is payload){
		dropGradStopColor(index: selectedGradStopIdx, payload: payload);
	}

	replace Function is dropGradStopColor(Int is index, String is payload){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		s:ensureGradStops();
		if { index < 0 || index >= s:gradStops:length() } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local GradientStop is st: s:gradStops:get(index: index);
		local Int is col: ColorPalette:decodePayload(payload: payload, fallback: DrawShape:colorToArgb(c: st:color));
		st:color: DrawShape:argbToColor(argb: col);
		selectedGradStopIdx: index;
		s:syncLegacyFillColorsFromStops();
		doc:dirty: true;
		statusTextEm:emit(value: "Updated gradient stop #{{index + 1}} color");
		syncDocumentEmitters();
	}

	replace Function is swapGradStopColors(Int is fromIdx, Int is toIdx){
		local Int is sid: primarySelectedId();
		if { !hasActiveDoc() || sid <= 0 || fromIdx == toIdx } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is s: doc:findShapeById(shapeId: sid);
		if { s:id <= 0 } then { return; }
		s:ensureGradStops();
		local Int is n: s:gradStops:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local GradientStop is a: s:gradStops:get(index: fromIdx);
		local GradientStop is b: s:gradStops:get(index: toIdx);
		local Color is tmp: a:color;
		a:color: b:color;
		b:color: tmp;
		selectedGradStopIdx: toIdx;
		s:syncLegacyFillColorsFromStops();
		doc:dirty: true;
		syncDocumentEmitters();
	}

	## ILayersCoordinator.
	replace Function of IntEmitter is layersRevision(){ return layersRevEm; }

	local Function of String is shapeIconSvg(ShapeKind is kind){
		if { kind == ShapeKind:CIRCLE } then { return SpecDrawIcons:SHAPE_CIRCLE; }
		if { kind == ShapeKind:POLYGON } then { return SpecDrawIcons:SHAPE_POLY; }
		if { kind == ShapeKind:CURVE } then { return SpecDrawIcons:SHAPE_CURVE; }
		return SpecDrawIcons:SHAPE_RECT;
	}

	local Function of TreeNode is buildLayerTreeNode(DrawLayer is layer){
		local Array of TreeNode is childNodes: Array();
		local Int is ci: layer:children:length() - 1;
		while { ci >= 0 } {
			childNodes:add(item: buildLayerTreeNode(layer: layer:children:get(index: ci)));
			ci: ci - 1;
		}
		local Int is si: layer:shapes:length() - 1;
		while { si >= 0 } {
			local DrawShape is s: layer:shapes:get(index: si);
			local String is kindName: shapeKindLabel(kind: s:kind);
			childNodes:add(item: TreeNode(
				id: "shape:{{s:id}}",
				label: "{{kindName}} #{{s:id}}",
				iconSvg: shapeIconSvg(kind: s:kind),
				hasToggle: true,
				toggled: s:visible
			));
			si: si - 1;
		}
		return TreeNode(
			id: "layer:{{layer:id}}",
			label: layer:name,
			expandable: true,
			expanded: layer:expanded,
			loaded: true,
			iconSvg: if({ layer:isGroup }, { SpecDrawIcons:GROUP }, { SpecDrawIcons:LAYER }),
			hasToggle: true,
			toggled: layer:visible,
			canDropInto: layer:isGroup,
			children: childNodes
		);
	}

	replace Function of Array of TreeNode is layerTreeRoots(){
		local Array of TreeNode is roots: Array();
		if { !hasActiveDoc() } then { return roots; }
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is li: doc:layers:length() - 1;
		while { li >= 0 } {
			roots:add(item: buildLayerTreeNode(layer: doc:layers:get(index: li)));
			li: li - 1;
		}
		return roots;
	}

	replace Function of String is selectedTreeNodeId(){
		if { !hasActiveDoc() } then { return ''; }
		local Int is sid: primarySelectedId();
		if { sid > 0 } then { return "shape:{{sid}}"; }
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local DrawLayer is al: doc:findLayerById(layerId: doc:activeLayerId);
		if { al:id > 0 } then { return "layer:{{al:id}}"; }
		return "layer:{{doc:activeLayer():id}}";
	}

	local Function of Int is parseNodeNumId(String is id, String is prefix){
		if { !id:startsWith(prefix: prefix) } then { return -1; }
		local Int is p: prefix:byteLength();
		local Int is end: id:byteLength();
		if { p >= end } then { return -1; }
		local Int is val: 0;
		while { p < end } {
			local Int is ch: id:codePointAt(byteIndex: p, default: -1);
			if { ch < 48 || ch > 57 } then { return -1; }
			val: val * 10 + (ch - 48);
			p: p + 1;
		}
		return val;
	}

	local Function is insertShapeAt(Array of DrawShape is arr, Int is index, DrawShape is item){
		local Int is idx: index;
		if { idx < 0 } then { idx: 0; }
		if { idx >= arr:length() } then {
			arr:add(item: item);
			return;
		}
		arr:add(item: arr:get(index: arr:length() - 1));
		local Int is k: arr:length() - 2;
		while { k > idx } {
			arr:set(index: k, item: arr:get(index: k - 1));
			k: k - 1;
		}
		arr:set(index: idx, item: item);
	}

	local Function is insertLayerAt(Array of DrawLayer is arr, Int is index, DrawLayer is item){
		local Int is idx: index;
		if { idx < 0 } then { idx: 0; }
		if { idx >= arr:length() } then {
			arr:add(item: item);
			return;
		}
		arr:add(item: arr:get(index: arr:length() - 1));
		local Int is k: arr:length() - 2;
		while { k > idx } {
			arr:set(index: k, item: arr:get(index: k - 1));
			k: k - 1;
		}
		arr:set(index: idx, item: item);
	}

	replace Function is selectTreeNode(String is id){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is sid: parseNodeNumId(id: id, prefix: 'shape:');
		if { sid > 0 } then {
			local DrawShape is s: doc:findShapeById(shapeId: sid);
			if { s:id > 0 } then {
				setSingleSelection(id: s:id);
				pagePropSelected: false;
				syncPropertiesEmitters();
				bumpCanvasRev();
				statusTextEm:emit(value: "Selected #{{s:id}}");
			}
			return;
		}
		local Int is lid: parseNodeNumId(id: id, prefix: 'layer:');
		if { lid > 0 } then {
			local DrawLayer is layer: doc:findLayerById(layerId: lid);
			if { layer:id > 0 } then {
				doc:activeLayerId: lid;
				local Int is ri: 0;
				while { ri < doc:layers:length() } {
					if { doc:layers:get(index: ri):id == lid } then { doc:activeLayerIndex: ri; }
					ri: ri + 1;
				}
				clearSelection();
				syncPropertiesEmitters();
				bumpCanvasRev();
			}
		}
	}

	replace Function is toggleTreeNodeExpanded(String is id, Boolean is expanded){
		if { !hasActiveDoc() } then { return; }
		local Int is lid: parseNodeNumId(id: id, prefix: 'layer:');
		if { lid <= 0 } then { return; }
		local DrawLayer is layer: currentDoc():findLayerById(layerId: lid);
		if { layer:id > 0 } then {
			layer:expanded: expanded;
		}
	}

	replace Function is toggleNodeVisibility(String is id){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is sid: parseNodeNumId(id: id, prefix: 'shape:');
		if { sid > 0 } then {
			local DrawShape is s: doc:findShapeById(shapeId: sid);
			if { s:id > 0 } then {
				pushUndoSnapshot(snap: captureUndoSnapshot());
				s:visible: !s:visible;
				doc:dirty: true;
				syncDocumentEmitters();
			}
			return;
		}
		local Int is lid: parseNodeNumId(id: id, prefix: 'layer:');
		if { lid > 0 } then {
			local DrawLayer is layer: doc:findLayerById(layerId: lid);
			if { layer:id > 0 } then {
				pushUndoSnapshot(snap: captureUndoSnapshot());
				layer:visible: !layer:visible;
				doc:dirty: true;
				syncDocumentEmitters();
			}
		}
	}

	replace Function is addLayer(){
		if { !hasActiveDoc() } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is lid: doc:nextLayerId;
		doc:nextLayerId: doc:nextLayerId + 1;
		local DrawLayer is nl: (id: lid, name: "Layer {{lid}}", visible: true);
		doc:layers:add(item: nl);
		doc:activeLayerId: lid;
		doc:activeLayerIndex: doc:layers:length() - 1;
		doc:dirty: true;
		clearSelection();
		statusTextEm:emit(value: "Added {{nl:name}}");
		syncDocumentEmitters();
	}

	replace Function is addLayerGroup(){
		if { !hasActiveDoc() } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is lid: doc:nextLayerId;
		doc:nextLayerId: doc:nextLayerId + 1;
		local DrawLayer is grp: (id: lid, name: "Group {{lid}}", visible: true, isGroup: true, expanded: true);
		doc:layers:add(item: grp);
		doc:activeLayerId: lid;
		doc:activeLayerIndex: doc:layers:length() - 1;
		doc:dirty: true;
		clearSelection();
		statusTextEm:emit(value: "Added {{grp:name}}");
		syncDocumentEmitters();
	}

	local Function of DrawLayer is cloneLayerSubtree(DrawLayer is src, DrawDoc is doc){
		local Int is lid: doc:nextLayerId;
		doc:nextLayerId: doc:nextLayerId + 1;
		local DrawLayer is copy: (
			id: lid, name: "{{src:name}} Copy", visible: src:visible, isGroup: src:isGroup, expanded: src:expanded
		);
		local Int is si: 0;
		while { si < src:shapes:length() } {
			local Int is nsid: doc:nextShapeId;
			doc:nextShapeId: doc:nextShapeId + 1;
			copy:shapes:add(item: src:shapes:get(index: si):cloneWithId(newId: nsid));
			si: si + 1;
		}
		local Int is ci: 0;
		while { ci < src:children:length() } {
			copy:children:add(item: cloneLayerSubtree(src: src:children:get(index: ci), doc: doc));
			ci: ci + 1;
		}
		return copy;
	}

	local Function of DrawLayer is findParentLayerOfShape(DrawDoc is doc, Int is shapeId){
		local Array of DrawLayer is stack: Array();
		local Int is i: 0;
		while { i < doc:layers:length() } {
			stack:add(item: doc:layers:get(index: i));
			i: i + 1;
		}
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			local Int is si: 0;
			while { si < cur:shapes:length() } {
				if { cur:shapes:get(index: si):id == shapeId } then { return cur; }
				si: si + 1;
			}
			local Int is ci: 0;
			while { ci < cur:children:length() } {
				stack:add(item: cur:children:get(index: ci));
				ci: ci + 1;
			}
		}
		return DrawLayer();
	}

	local Function of Array of DrawLayer is findContainerForLayer(DrawDoc is doc, Int is layerId){
		local Int is i: 0;
		while { i < doc:layers:length() } {
			if { doc:layers:get(index: i):id == layerId } then { return doc:layers; }
			i: i + 1;
		}
		local Array of DrawLayer is stack: Array();
		i: 0;
		while { i < doc:layers:length() } {
			stack:add(item: doc:layers:get(index: i));
			i: i + 1;
		}
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			local Int is ci: 0;
			while { ci < cur:children:length() } {
				local DrawLayer is ch: cur:children:get(index: ci);
				if { ch:id == layerId } then { return cur:children; }
				stack:add(item: ch);
				ci: ci + 1;
			}
		}
		return Array();
	}

	local Function of Int is indexOfLayerIn(Array of DrawLayer is list, Int is layerId){
		local Int is i: 0;
		while { i < list:length() } {
			if { list:get(index: i):id == layerId } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	local Function of Int is indexOfShapeIn(Array of DrawShape is list, Int is shapeId){
		local Int is i: 0;
		while { i < list:length() } {
			if { list:get(index: i):id == shapeId } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	replace Function is duplicateSelectedLayerItem(){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is sid: primarySelectedId();
		if { sid > 0 } then {
			local DrawLayer is parent: findParentLayerOfShape(doc: doc, shapeId: sid);
			local Int is idx: indexOfShapeIn(list: parent:shapes, shapeId: sid);
			if { parent:id > 0 && idx >= 0 } then {
				pushUndoSnapshot(snap: captureUndoSnapshot());
				local Int is nsid: doc:nextShapeId;
				doc:nextShapeId: doc:nextShapeId + 1;
				local DrawShape is copy: parent:shapes:get(index: idx):cloneWithId(newId: nsid);
				copy:moveBy(dx: 12, dy: 12);
				insertShapeAt(arr: parent:shapes, index: idx + 1, item: copy);
				setSingleSelection(id: nsid);
				doc:dirty: true;
				statusTextEm:emit(value: "Duplicated shape #{{sid}}");
				syncDocumentEmitters();
			}
			return;
		}
		local Int is lid: doc:activeLayerId;
		local Array of DrawLayer is cont: findContainerForLayer(doc: doc, layerId: lid);
		local Int is lidx: indexOfLayerIn(list: cont, layerId: lid);
		if { lidx >= 0 } then {
			pushUndoSnapshot(snap: captureUndoSnapshot());
			local DrawLayer is copyL: cloneLayerSubtree(src: cont:get(index: lidx), doc: doc);
			insertLayerAt(arr: cont, index: lidx + 1, item: copyL);
			doc:activeLayerId: copyL:id;
			doc:dirty: true;
			statusTextEm:emit(value: "Duplicated {{copyL:name}}");
			syncDocumentEmitters();
		}
	}

	local Function is moveSelectedItemStep(Int is dir){
		if { !hasActiveDoc() } then { return; }
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is sid: primarySelectedId();
		if { sid > 0 } then {
			local DrawLayer is parent: findParentLayerOfShape(doc: doc, shapeId: sid);
			local Int is idx: indexOfShapeIn(list: parent:shapes, shapeId: sid);
			local Int is nextIdx: idx + dir;
			if { idx >= 0 && nextIdx >= 0 && nextIdx < parent:shapes:length() } then {
				pushUndoSnapshot(snap: captureUndoSnapshot());
				local DrawShape is item: parent:shapes:get(index: idx);
				parent:shapes:removeAt(index: idx);
				insertShapeAt(arr: parent:shapes, index: nextIdx, item: item);
				doc:dirty: true;
				syncDocumentEmitters();
			}
			return;
		}
		local Int is lid: doc:activeLayerId;
		local Array of DrawLayer is cont: findContainerForLayer(doc: doc, layerId: lid);
		local Int is lidx: indexOfLayerIn(list: cont, layerId: lid);
		local Int is nextL: lidx + dir;
		if { lidx >= 0 && nextL >= 0 && nextL < cont:length() } then {
			pushUndoSnapshot(snap: captureUndoSnapshot());
			local DrawLayer is itemL: cont:get(index: lidx);
			cont:removeAt(index: lidx);
			insertLayerAt(arr: cont, index: nextL, item: itemL);
			doc:dirty: true;
			syncDocumentEmitters();
		}
	}

	replace Function is moveSelectedLayerItemUp(){ moveSelectedItemStep(dir: 1); }
	replace Function is moveSelectedLayerItemDown(){ moveSelectedItemStep(dir: -1); }

	replace Function is toggleSelectedVisibility(){
		local String is id: selectedTreeNodeId();
		if { id:length() > 0 } then { toggleNodeVisibility(id: id); }
	}

	replace Function is deleteSelectedLayerItem(){
		if { !hasActiveDoc() } then { return; }
		if { primarySelectedId() > 0 } then {
			deleteSelected();
			return;
		}
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is lid: doc:activeLayerId;
		local Array of DrawLayer is cont: findContainerForLayer(doc: doc, layerId: lid);
		if { cont is doc:layers && doc:layers:length() <= 1 } then {
			statusTextEm:emit(value: 'Cannot delete the last layer');
			return;
		}
		local Int is lidx: indexOfLayerIn(list: cont, layerId: lid);
		if { lidx >= 0 } then {
			pushUndoSnapshot(snap: captureUndoSnapshot());
			cont:removeAt(index: lidx);
			if { doc:layers:length() > 0 } then {
				doc:activeLayerIndex: 0;
				doc:activeLayerId: doc:layers:get(index: 0):id;
			}
			doc:dirty: true;
			clearSelection();
			statusTextEm:emit(value: 'Deleted layer');
			syncDocumentEmitters();
		}
	}

	replace Function is reorderTreeNode(String is srcId, String is dstId, Int is zone){
		if { !hasActiveDoc() || srcId == dstId } then { return; }
		local DrawDoc is doc: currentDoc();
		doc:ensureLayerIds();
		local Int is srcSid: parseNodeNumId(id: srcId, prefix: 'shape:');
		local Int is dstSid: parseNodeNumId(id: dstId, prefix: 'shape:');
		local Int is srcLid: parseNodeNumId(id: srcId, prefix: 'layer:');
		local Int is dstLid: parseNodeNumId(id: dstId, prefix: 'layer:');

		# Reorder or reparent a shape
		if { srcSid > 0 } then {
			local DrawLayer is srcParent: findParentLayerOfShape(doc: doc, shapeId: srcSid);
			local Int is sIdx: indexOfShapeIn(list: srcParent:shapes, shapeId: srcSid);
			if { sIdx < 0 } then { return; }
			local DrawShape is movingShape: srcParent:shapes:get(index: sIdx);
			if { dstSid > 0 } then {
				local DrawLayer is dstParent: findParentLayerOfShape(doc: doc, shapeId: dstSid);
				local Int is dIdx: indexOfShapeIn(list: dstParent:shapes, shapeId: dstSid);
				if { dIdx < 0 } then { return; }
				pushUndoSnapshot(snap: captureUndoSnapshot());
				srcParent:shapes:removeAt(index: sIdx);
				local Int is newDIdx: indexOfShapeIn(list: dstParent:shapes, shapeId: dstSid);
				local Int is insIdx: if({ zone < 0 }, { newDIdx + 1 }, { newDIdx });
				insertShapeAt(arr: dstParent:shapes, index: insIdx, item: movingShape);
				doc:dirty: true;
				syncDocumentEmitters();
				return;
			}
			if { dstLid > 0 } then {
				local DrawLayer is dstLayer: doc:findLayerById(layerId: dstLid);
				if { dstLayer:id > 0 && !dstLayer:isGroup } then {
					pushUndoSnapshot(snap: captureUndoSnapshot());
					srcParent:shapes:removeAt(index: sIdx);
					dstLayer:shapes:add(item: movingShape);
					doc:dirty: true;
					syncDocumentEmitters();
				}
			}
			return;
		}

		# Reorder or reparent a layer/group
		if { srcLid > 0 && dstLid > 0 } then {
			local DrawLayer is srcLayer: doc:findLayerById(layerId: srcLid);
			local DrawLayer is dstLayer: doc:findLayerById(layerId: dstLid);
			if { srcLayer:id <= 0 || dstLayer:id <= 0 } then { return; }
			if { srcLayer:findLayerById(layerId: dstLid):id > 0 } then { return; }
			local Array of DrawLayer is srcCont: findContainerForLayer(doc: doc, layerId: srcLid);
			local Int is sIdx: indexOfLayerIn(list: srcCont, layerId: srcLid);
			if { sIdx < 0 } then { return; }
			if { zone == 0 && dstLayer:isGroup } then {
				pushUndoSnapshot(snap: captureUndoSnapshot());
				srcCont:removeAt(index: sIdx);
				dstLayer:children:add(item: srcLayer);
				dstLayer:expanded: true;
				doc:dirty: true;
				syncDocumentEmitters();
				return;
			}
			local Array of DrawLayer is dstCont: findContainerForLayer(doc: doc, layerId: dstLid);
			local Int is dIdx: indexOfLayerIn(list: dstCont, layerId: dstLid);
			if { dIdx < 0 } then { return; }
			pushUndoSnapshot(snap: captureUndoSnapshot());
			srcCont:removeAt(index: sIdx);
			local Int is newDIdx: indexOfLayerIn(list: dstCont, layerId: dstLid);
			local Int is insIdx: if({ zone < 0 }, { newDIdx + 1 }, { newDIdx });
			insertLayerAt(arr: dstCont, index: insIdx, item: srcLayer);
			doc:dirty: true;
			syncDocumentEmitters();
		}
	}

	## IPaletteCoordinator.
	replace Function of IntEmitter is selectedPaletteIndex(){ return paletteIdxEm; }
	replace Function of IntEmitter is paletteRevision(){ return paletteRevEm; }
	replace Function of BoolEmitter is isPaletteEditorOpen(){ return paletteEditorOpenEm; }

	local Function is loadPalettesFromStore(){
		palettesList:clear();
		palettesList:add(item: PaletteDef(name: SpecDrawStrings:PALETTE_BASIC, colors: basicPaletteColors, readOnly: true));
		local String is raw: settingsStore:loadPalettesJson();
		local Array of PaletteDef is custom: ColorPalette:decodePalettesJson(jsonText: raw);
		local Int is i: 0;
		while { i < custom:length() } {
			local PaletteDef is p: custom:get(index: i);
			if { p:name != SpecDrawStrings:PALETTE_BASIC } then {
				palettesList:add(item: p);
			}
			i: i + 1;
		}
		local String is activeName: ColorPalette:decodeActivePaletteName(jsonText: raw);
		local Int is targetIdx: 0;
		if { activeName:length() > 0 } then {
			local Int is k: 0;
			while { k < palettesList:length() } {
				if { palettesList:get(index: k):name == activeName } then { targetIdx: k; }
				k: k + 1;
			}
		}
		paletteIdxEm:emit(value: targetIdx);
		editorSwatchIdx: 0;
		bumpPaletteRev();
	}

	local Function is savePalettesToStore(){
		local PaletteDef is cur: activePaletteDef();
		settingsStore:savePalettesJson(
			palettesJson: ColorPalette:encodePalettesJson(palettes: palettesList, activeName: cur:name)
		);
	}

	local Function is bumpPaletteRev(){
		local Array of String is arr: paletteNames();
		local List of String is lst: List();
		local Int is i: 0;
		while { i < arr:length() } {
			lst:push(item: arr:get(index: i));
			i: i + 1;
		}
		paletteNamesEm:emit(value: lst);
		paletteRevEm:emit(value: paletteRevEm:current() + 1);
	}

	local Function of PaletteDef is activePaletteDef(){
		local Int is idx: paletteIdxEm:current();
		if { idx < 0 || idx >= palettesList:length() } then { idx: 0; }
		if { palettesList:length() == 0 } then {
			return PaletteDef(name: SpecDrawStrings:PALETTE_BASIC, colors: basicPaletteColors, readOnly: true);
		}
		return palettesList:get(index: idx);
	}

	local Function of String is uniquePaletteName(String is baseName){
		local String is candidate: baseName;
		local Int is suffix: 1;
		forever {
			local Boolean is taken: false;
			local Int is i: 0;
			while { i < palettesList:length() } {
				if { palettesList:get(index: i):name == candidate } then { taken: true; }
				i: i + 1;
			}
			if { !taken } then { return candidate; }
			suffix: suffix + 1;
			candidate: "{{baseName}} {{suffix}}";
		}
		return candidate;
	}

	replace Function of Array of String is paletteNames(){
		local Array of String is names: Array();
		local Int is i: 0;
		while { i < palettesList:length() } {
			names:add(item: palettesList:get(index: i):name);
			i: i + 1;
		}
		if { names:length() == 0 } then { names:add(item: SpecDrawStrings:PALETTE_BASIC); }
		return names;
	}

	replace Function of StringListEmitter is paletteNamesEmitter(){ return paletteNamesEm; }

	replace Function of Boolean is isActivePaletteReadOnly(){
		return activePaletteDef():readOnly;
	}

	replace Function of String is activePaletteName(){
		return activePaletteDef():name;
	}

	replace Function of Int is selectedEditorSwatchIndex(){
		local PaletteDef is p: activePaletteDef();
		if { p:colors:length() == 0 } then { return -1; }
		if { editorSwatchIdx < 0 } then { return 0; }
		if { editorSwatchIdx >= p:colors:length() } then { return p:colors:length() - 1; }
		return editorSwatchIdx;
	}

	replace Function is selectPalette(Int is index){
		if { index < 0 || index >= palettesList:length() } then { return; }
		if { paletteIdxEm:current() == index } then { return; }
		paletteIdxEm:emit(value: index);
		editorSwatchIdx: 0;
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is editPalette(){
		editorSwatchIdx: 0;
		paletteEditorOpenEm:emit(value: true);
		bumpPaletteRev();
	}

	replace Function is closePaletteEditor(){
		paletteEditorOpenEm:emit(value: false);
	}

	replace Function is createPalette(){
		local String is name: uniquePaletteName(baseName: 'Custom');
		local PaletteDef is next: (name: name, colors: ColorPalette:classic16Colors(), readOnly: false);
		palettesList:add(item: next);
		paletteIdxEm:emit(value: palettesList:length() - 1);
		editorSwatchIdx: 0;
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is duplicateActivePalette(){
		local PaletteDef is cur: activePaletteDef();
		local String is name: uniquePaletteName(baseName: "{{cur:name}} Copy");
		local Array of Int is copyCols: Array();
		local Int is i: 0;
		while { i < cur:colors:length() } {
			copyCols:add(item: cur:colors:get(index: i));
			i: i + 1;
		}
		palettesList:add(item: PaletteDef(name: name, colors: copyCols, readOnly: false));
		paletteIdxEm:emit(value: palettesList:length() - 1);
		editorSwatchIdx: 0;
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is renameActivePalette(String is name){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		local String is trimmed: name:trim();
		if { trimmed:length() == 0 || trimmed == SpecDrawStrings:PALETTE_BASIC } then { return; }
		if { cur:name == trimmed } then { return; }
		cur:name: trimmed;
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is deleteActivePalette(){
		local Int is idx: paletteIdxEm:current();
		if { idx <= 0 || idx >= palettesList:length() } then { return; }
		if { palettesList:get(index: idx):readOnly } then { return; }
		palettesList:removeAt(index: idx);
		local Int is nextIdx: if({ idx >= palettesList:length() }, { palettesList:length() - 1 }, { idx });
		if { nextIdx < 0 } then { nextIdx: 0; }
		paletteIdxEm:emit(value: nextIdx);
		editorSwatchIdx: 0;
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is selectEditorSwatch(Int is index){
		local PaletteDef is cur: activePaletteDef();
		if { index < 0 || index >= cur:colors:length() } then { return; }
		editorSwatchIdx: index;
		bumpPaletteRev();
	}

	replace Function is addPaletteSwatch(){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		local Int is sel: selectedEditorSwatchIndex();
		local Int is newCol: if({ sel >= 0 && sel < cur:colors:length() }, { cur:colors:get(index: sel) }, { 0xFF4C8BF5 });
		cur:colors:add(item: newCol);
		editorSwatchIdx: cur:colors:length() - 1;
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is removePaletteSwatch(Int is index){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		if { index < 0 || index >= cur:colors:length() } then { return; }
		cur:colors:removeAt(index: index);
		if { editorSwatchIdx >= cur:colors:length() } then {
			editorSwatchIdx: cur:colors:length() - 1;
		}
		if { editorSwatchIdx < 0 } then { editorSwatchIdx: 0; }
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is reorderPaletteSwatch(Int is fromIdx, Int is toIdx){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		local Int is n: cur:colors:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local Int is moved: cur:colors:get(index: fromIdx);
		if { fromIdx < toIdx } then {
			local Int is k: fromIdx;
			while { k < toIdx } {
				cur:colors:set(index: k, item: cur:colors:get(index: k + 1));
				k: k + 1;
			}
		} else {
			local Int is k: fromIdx;
			while { k > toIdx } {
				cur:colors:set(index: k, item: cur:colors:get(index: k - 1));
				k: k - 1;
			}
		}
		cur:colors:set(index: toIdx, item: moved);
		editorSwatchIdx: toIdx;
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function is setPaletteSwatchColor(Int is index, Int is argb){
		local PaletteDef is cur: activePaletteDef();
		if { cur:readOnly } then { return; }
		if { index < 0 || index >= cur:colors:length() } then { return; }
		if { cur:colors:get(index: index) == argb } then { return; }
		cur:colors:set(index: index, item: argb);
		savePalettesToStore();
		bumpPaletteRev();
	}

	replace Function of Array of Int is activeColors(){
		return activePaletteDef():colors;
	}

	## IToolboxCoordinator.
	replace Function of BoolEmitter is isSelectActive(){ return selectActiveEm; }
	replace Function of BoolEmitter is isManipulateActive(){ return manipulateActiveEm; }
	replace Function of BoolEmitter is isTouchActive(){ return touchActiveEm; }
	replace Function of BoolEmitter is isCircleActive(){ return circleActiveEm; }
	replace Function of BoolEmitter is isRectangleActive(){ return rectangleActiveEm; }
	replace Function of BoolEmitter is isPolygonActive(){ return polygonActiveEm; }
	replace Function of BoolEmitter is isCurveActive(){ return curveActiveEm; }

	replace Function is chooseTouch(){ setTool(tool: DrawTool:TOUCH); }
	replace Function is chooseSelect(){ setTool(tool: DrawTool:SELECT); }
	replace Function is chooseManipulate(){ setTool(tool: DrawTool:MANIPULATE); }
	replace Function is chooseCircle(){ setTool(tool: DrawTool:CIRCLE); }
	replace Function is chooseRectangle(){ setTool(tool: DrawTool:RECTANGLE); }
	replace Function is choosePolygon(){ setTool(tool: DrawTool:POLYGON); }
	replace Function is chooseCurve(){ setTool(tool: DrawTool:CURVE); }

	local Function is setTool(DrawTool is tool){
		activeToolVal: tool;
		touchActiveEm:emit(value: tool == DrawTool:TOUCH);
		selectActiveEm:emit(value: tool == DrawTool:SELECT);
		manipulateActiveEm:emit(value: tool == DrawTool:MANIPULATE);
		circleActiveEm:emit(value: tool == DrawTool:CIRCLE);
		rectangleActiveEm:emit(value: tool == DrawTool:RECTANGLE);
		polygonActiveEm:emit(value: tool == DrawTool:POLYGON);
		curveActiveEm:emit(value: tool == DrawTool:CURVE);
		drafting: false;
		dragMode: 0;
		curvingHandle: false;
		bumpCanvasRev();
	}

	local Function of String is shapeKindLabel(ShapeKind is kind){
		if { kind == ShapeKind:CIRCLE } then { return 'Circle'; }
		if { kind == ShapeKind:POLYGON } then { return 'Polygon'; }
		if { kind == ShapeKind:CURVE } then { return 'Curve'; }
		return 'Rectangle';
	}

	## ICanvasCoordinator.
	replace Function of IntEmitter is canvasRevision(){ return canvasRevEm; }
	replace Function of Int is docRevision(){ return docRevVal; }
	replace Function of Boolean is hasActiveDoc(){ return activeIdx >= 0 && activeIdx < docs:length(); }
	replace Function of DrawTool is activeTool(){ return activeToolVal; }

	replace Function of DrawDoc is currentDoc(){
		if { activeIdx >= 0 && activeIdx < docs:length() } then {
			return docs:get(index: activeIdx);
		}
		return DrawDoc();
	}

	replace Function is lockDoc(){
		if { docMutex == 0 } then { return; }
		local Int is tid: Thread:currentId();
		if { docLockOwner:get() == tid } then {
			docLockDepth: docLockDepth + 1;
			return;
		}
		Thread:mutexLock(handle: docMutex);
		docLockOwner:set(value: tid);
		docLockDepth: 1;
	}

	replace Function is unlockDoc(){
		if { docMutex == 0 } then { return; }
		if { docLockOwner:get() == Thread:currentId() } then {
			docLockDepth: docLockDepth - 1;
			if { docLockDepth <= 0 } then {
				docLockDepth: 0;
				docLockOwner:set(value: 0);
				Thread:mutexUnlock(handle: docMutex);
			}
		}
	}

	replace Function of RenderQuality is renderQuality(){ return qualityEm:current(); }

	replace Function of Float is zoomFactor(){
		return zoomPercentEm:current() / 100.0;
	}

	replace Function of Int is panX(){ return panXVal; }
	replace Function of Int is panY(){ return panYVal; }

	replace Function of Boolean is onPanDelta(Int is dx, Int is dy){
		if { dragMode != 4 } then { return false; }
		panXVal: panXVal + dx;
		panYVal: panYVal + dy;
		bumpCanvasRev();
		return true;
	}

	replace Function is onCtrlScroll(Int is delta){
		if { delta == 0 } then { return; }
		local Float is cur: zoomPercentEm:current();
		local Float is step: if({ delta < 0 }, { cur * 0.1 }, { -(cur * 0.1) });
		if { step > 0.0 && step < 2.0 } then { step: 2.0; }
		if { step < 0.0 && step > -2.0 } then { step: -2.0; }
		setZoomPercent(percent: cur + step);
	}

	replace Function of Boolean is onPinch(Int is phase, Int is scalePermille, Int is dx, Int is dy){
		if { !hasActiveDoc() } then { return false; }
		if { phase == 0 } then {
			pinchStartZoom: zoomPercentEm:current();
			return true;
		}
		if { phase == 1 } then {
			local Float is factor: (scalePermille as Float) / 1000.0;
			if { factor > 0.01 } then {
				setZoomPercent(percent: pinchStartZoom * factor);
			}
			if { dx != 0 || dy != 0 } then {
				panXVal: panXVal + dx;
				panYVal: panYVal + dy;
				bumpCanvasRev();
			}
			return true;
		}
		return phase == 2;
	}

	replace Function of Int is selectedShapeId(){ return primarySelectedId(); }

	replace Function of Boolean is isShapeSelected(Int is shapeId){
		local Int is i: 0;
		while { i < selectedIds:length() } {
			if { selectedIds:get(index: i) == shapeId } then { return true; }
			i: i + 1;
		}
		return false;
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
		local Int is i: 0;
		while { i < selectedIds:length() } {
			local DrawShape is s: doc:findShapeById(shapeId: selectedIds:get(index: i));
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
			i: i + 1;
		}
		if { !hasAny } then { return out; }
		out:add(item: minX);
		out:add(item: minY);
		out:add(item: maxX - minX);
		out:add(item: maxY - minY);
		return out;
	}

	replace Function of Boolean is isRotateMode(){ return rotateMode; }
	replace Function of Boolean is hasDraftShape(){ return drafting; }
	replace Function of DrawShape is draftShape(){ return draft; }

	local Function of Int is primarySelectedId(){
		if { selectedIds:length() == 0 } then { return -1; }
		return selectedIds:get(index: selectedIds:length() - 1);
	}

	local Function is clearSelection(){
		selectedIds:clear();
		rotateMode: false;
	}

	local Function is setSingleSelection(Int is id){
		selectedIds:clear();
		if { id > 0 } then { selectedIds:add(item: id); }
		rotateMode: false;
	}

	local Function is toggleSelection(Int is id){
		local Int is i: 0;
		while { i < selectedIds:length() } {
			if { selectedIds:get(index: i) == id } then {
				selectedIds:removeAt(index: i);
				rotateMode: false;
				return;
			}
			i: i + 1;
		}
		if { id > 0 } then { selectedIds:add(item: id); }
		rotateMode: false;
	}

	local Function of String is captureUndoSnapshot(){
		if { !hasActiveDoc() } then { return ''; }
		return DrawJsonCodec():encodeDoc(doc: currentDoc());
	}

	local Function is pushUndoSnapshot(String is snap){
		if { !hasActiveDoc() || snap:length() == 0 } then { return; }
		local DrawDoc is doc: currentDoc();
		if { doc:undoStack:length() >= 50 } then {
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
		dragMode: 0;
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

	local Function of Int is snapCoord(Int is v){
		if { !hasActiveDoc() } then { return v; }
		local DrawDoc is doc: currentDoc();
		if { !doc:snapToGrid || doc:gridSpacing < 4 } then { return v; }
		local Int is sp: doc:gridSpacing;
		local Int is rem: v % sp;
		if { rem < 0 } then { rem: rem + sp; }
		local Int is base: v - rem;
		if { rem * 2 >= sp } then { return base + sp; }
		return base;
	}

	local Function of Boolean is tryToolDraftDown(Int is docX, Int is docY){
		local Int is sx: snapCoord(v: docX);
		local Int is sy: snapCoord(v: docY);
		if { activeToolVal == DrawTool:RECTANGLE || activeToolVal == DrawTool:CIRCLE } then {
			local ShapeKind is kind: if({ activeToolVal == DrawTool:CIRCLE }, { ShapeKind:CIRCLE }, { ShapeKind:RECTANGLE });
			drafting: true;
			dragMode: 1;
			dragStartX: sx;
			dragStartY: sy;
			draft: DrawShape(id: 0, kind: kind, x: sx, y: sy, w: 0, h: 0);
			clearSelection();
			bumpCanvasRev();
			return true;
		}
		if { activeToolVal == DrawTool:POLYGON || activeToolVal == DrawTool:CURVE } then {
			local ShapeKind is nk: if({ activeToolVal == DrawTool:POLYGON }, { ShapeKind:POLYGON }, { ShapeKind:CURVE });
			if { !drafting || dragMode != 5 } then {
				drafting: true;
				dragMode: 5;
				curvingHandle: activeToolVal == DrawTool:CURVE;
				local Array of ShapeNode is initNodes: Array([
					ShapeNode(x: sx as Float, y: sy as Float),
					ShapeNode(x: sx as Float, y: sy as Float)
				]);
				draft: DrawShape(id: 0, kind: nk, closed: nk == ShapeKind:POLYGON, nodes: initNodes);
				clearSelection();
				statusTextEm:emit(value: 'Click points, Enter or click start to finish');
				bumpCanvasRev();
				return true;
			}
			local Int is nCount: draft:nodes:length();
			if { nCount >= 4 } then {
				local ShapeNode is first: draft:nodes:get(index: 0);
				if { nearPt(ax: docX, ay: docY, bx: (first:x + 0.5) as Int, by: (first:y + 0.5) as Int, tol: 10) } then {
					draft:closed: true;
					finishNodeDraft();
					return true;
				}
			}
			if { nCount >= 1 } then {
				local ShapeNode is tail: draft:nodes:get(index: nCount - 1);
				tail:x: sx as Float;
				tail:y: sy as Float;
				tail:cx1: sx as Float;
				tail:cy1: sy as Float;
				tail:cx2: sx as Float;
				tail:cy2: sy as Float;
			}
			draft:nodes:add(item: ShapeNode(x: sx as Float, y: sy as Float));
			curvingHandle: activeToolVal == DrawTool:CURVE;
			bumpCanvasRev();
			return true;
		}
		return false;
	}

	replace Function is onPointerDown(Int is docX, Int is docY, Boolean is shift: false){
		if { !hasActiveDoc() } then { return; }
		lockDoc();
		Defer:push(action: unlockDoc);
		if { activeToolVal == DrawTool:TOUCH } then {
			dragMode: 4;
			return;
		}
		if { tryToolDraftDown(docX: docX, docY: docY) } then { return; }
		local DrawDoc is doc: currentDoc();
		local DrawShape is sel: doc:findShapeById(shapeId: primarySelectedId());
		# Gradient overlay handles (Select or Manipulate tool on single gradient shape)
		local Boolean is gradTool: activeToolVal == DrawTool:SELECT || activeToolVal == DrawTool:MANIPULATE;
		if { gradTool && selectedIds:length() == 1 && sel:id > 0 && sel:fillKind != FillKind:SOLID } then {
			local Int is gh: hitTestGradientHandle(shape: sel, px: docX, py: docY);
			if { gh >= 0 } then {
				pendingDragUndo: captureUndoSnapshot();
				dragMode: 8;
				gradDragHandle: gh;
				dragStartX: docX;
				dragStartY: docY;
				if { gh >= 10 } then {
					selectedGradStopIdx: gh - 10;
					syncPropertiesEmitters();
				}
				return;
			}
		}
		# Manipulate tool: check node / control / corner-radius handles on single selected shape first
		if { activeToolVal == DrawTool:MANIPULATE && selectedIds:length() == 1 && sel:id > 0 } then {
			if { hitTestManipulateHandle(shape: sel, px: docX, py: docY) } then {
				if { editHandlePart == 0 && (sel:kind == ShapeKind:POLYGON || sel:kind == ShapeKind:CURVE) } then {
					local Int is nowMs: Time:monotonicMs();
					if { lastNodeClickShapeId == sel:id && lastNodeClickIdx == editNodeIdx && (nowMs - lastNodeClickMs) <= 400 } then {
						lastNodeClickMs: 0;
						cycleNodeMode(shape: sel, nodeIdx: editNodeIdx);
						return;
					}
					lastNodeClickMs: nowMs;
					lastNodeClickShapeId: sel:id;
					lastNodeClickIdx: editNodeIdx;
				}
				pendingDragUndo: captureUndoSnapshot();
				dragMode: 6;
				dragStartX: docX;
				dragStartY: docY;
				return;
			}
		}
		# Select/Manipulate tool: check rotation or resize handles on selection box
		local Array of Int is sb: selectedBounds();
		if { sb:length() == 4 } then {
			local Int is bx: sb:get(index: 0);
			local Int is by: sb:get(index: 1);
			local Int is bw: sb:get(index: 2);
			local Int is bh: sb:get(index: 3);
			if { rotateMode } then {
				local Int is rCorner: hitTestRotateCorner(bx: bx, by: by, bw: bw, bh: bh, px: docX, py: docY);
				if { rCorner >= 0 } then {
					pendingDragUndo: captureUndoSnapshot();
					dragMode: 7;
					rotateCenterX: bx + bw / 2;
					rotateCenterY: by + bh / 2;
					rotateStartRad: Math:atan2(y: (docY - rotateCenterY) as Float, x: (docX - rotateCenterX) as Float);
					lastRotateRad: 0.0;
					dragStartX: docX;
					dragStartY: docY;
					return;
				}
			} else {
				local Int is hIdx: hitTestBoxHandle(bx: bx, by: by, bw: bw, bh: bh, px: docX, py: docY);
				if { hIdx >= 0 } then {
					pendingDragUndo: captureUndoSnapshot();
					dragMode: 3;
					resizeHandle: hIdx;
					dragStartX: docX;
					dragStartY: docY;
					origX: bx;
					origY: by;
					origW: bw;
					origH: bh;
					snapshotResizeOrigins(doc: doc);
					return;
				}
			}
		}
		# Otherwise hit-test topmost visible shape across visible layers/groups
		local DrawShape is hit: doc:hitTestTopVisibleShape(px: docX, py: docY);
		if { hit:id > 0 } then {
			if { shift } then {
				toggleSelection(id: hit:id);
				pagePropSelected: false;
				dragMode: 0;
				statusTextEm:emit(value: "Selected {{selectedIds:length()}} shape(s)");
				syncPropertiesEmitters();
				bumpLayersRev();
				bumpCanvasRev();
				return;
			}
			local Boolean is alreadySel: isShapeSelected(shapeId: hit:id);
			if { !alreadySel } then {
				setSingleSelection(id: hit:id);
			}
			pagePropSelected: false;
			pendingDragUndo: captureUndoSnapshot();
			dragMode: 2;
			movedDuringDrag: false;
			wasSelectedBeforeDown: alreadySel;
			dragStartX: docX;
			dragStartY: docY;
			lastDragX: snapCoord(v: docX);
			lastDragY: snapCoord(v: docY);
			statusTextEm:emit(value: "Selected #{{hit:id}} ({{hit:w}}x{{hit:h}})");
			syncPropertiesEmitters();
			bumpLayersRev();
			bumpCanvasRev();
			return;
		}
		if { !shift } then {
			clearSelection();
		}
		dragMode: 0;
		syncPropertiesEmitters();
		bumpLayersRev();
		bumpCanvasRev();
	}

	replace Function is onPointerMove(Int is docX, Int is docY){
		if { !hasActiveDoc() || dragMode == 0 } then { return; }
		lockDoc();
		Defer:push(action: unlockDoc);
		if { dragMode == 5 && drafting } then {
			local Int is sx: snapCoord(v: docX);
			local Int is sy: snapCoord(v: docY);
			local Int is nCount: draft:nodes:length();
			if { curvingHandle && nCount >= 2 } then {
				local ShapeNode is anchor: draft:nodes:get(index: nCount - 2);
				local Float is dx: (sx as Float) - anchor:x;
				local Float is dy: (sy as Float) - anchor:y;
				anchor:smooth: true;
				anchor:cx2: sx as Float;
				anchor:cy2: sy as Float;
				anchor:cx1: anchor:x - dx;
				anchor:cy1: anchor:y - dy;
			}
			if { nCount >= 1 } then {
				local ShapeNode is tail: draft:nodes:get(index: nCount - 1);
				tail:x: sx as Float;
				tail:y: sy as Float;
				tail:cx1: sx as Float;
				tail:cy1: sy as Float;
				tail:cx2: sx as Float;
				tail:cy2: sy as Float;
			}
			bumpCanvasRev();
			return;
		}
		if { dragMode == 1 && drafting } then {
			local Int is sx: snapCoord(v: docX);
			local Int is sy: snapCoord(v: docY);
			local Int is rx: if({ sx < dragStartX }, { sx }, { dragStartX });
			local Int is ry: if({ sy < dragStartY }, { sy }, { dragStartY });
			local Int is rw: if({ sx > dragStartX }, { sx - dragStartX }, { dragStartX - sx });
			local Int is rh: if({ sy > dragStartY }, { sy - dragStartY }, { dragStartY - sy });
			draft:x: rx;
			draft:y: ry;
			draft:w: rw;
			draft:h: rh;
			bumpCanvasRev();
			return;
		}
		local DrawDoc is doc: currentDoc();
		if { selectedIds:length() == 0 } then { return; }
		if { dragMode == 8 } then {
			local DrawShape is gs: doc:findShapeById(shapeId: primarySelectedId());
			if { gs:id <= 0 } then { return; }
			applyGradientHandleDrag(shape: gs, docX: docX, docY: docY);
			doc:dirty: true;
			docRevVal: docRevVal + 1;
			syncPropertiesEmitters();
			bumpCanvasRev();
			return;
		}
		if { dragMode == 6 } then {
			local DrawShape is s: doc:findShapeById(shapeId: primarySelectedId());
			if { s:id <= 0 } then { return; }
			applyManipulateDrag(shape: s, docX: snapCoord(v: docX), docY: snapCoord(v: docY));
			doc:dirty: true;
			docRevVal: docRevVal + 1;
			bumpCanvasRev();
			return;
		}
		local Int is dx: docX - dragStartX;
		local Int is dy: docY - dragStartY;
		if { dragMode == 2 } then {
			local Int is adx: if({ dx >= 0 }, { dx }, { -dx });
			local Int is ady: if({ dy >= 0 }, { dy }, { -dy });
			if { !movedDuringDrag && adx + ady < 3 } then { return; }
			movedDuringDrag: true;
			local Int is sx: snapCoord(v: docX);
			local Int is sy: snapCoord(v: docY);
			local Int is stepDx: sx - lastDragX;
			local Int is stepDy: sy - lastDragY;
			local Int is i: 0;
			while { i < selectedIds:length() } {
				local DrawShape is s: doc:findShapeById(shapeId: selectedIds:get(index: i));
				if { s:id > 0 } then { s:moveBy(dx: stepDx, dy: stepDy); }
				i: i + 1;
			}
			lastDragX: sx;
			lastDragY: sy;
			doc:dirty: true;
			docRevVal: docRevVal + 1;
			statusTextEm:emit(value: "Moved {{selectedIds:length()}} shape(s)");
			bumpCanvasRev();
			return;
		}
		if { dragMode == 3 } then {
			local Int is sdx: snapCoord(v: docX) - snapCoord(v: dragStartX);
			local Int is sdy: snapCoord(v: docY) - snapCoord(v: dragStartY);
			applyResizeMulti(doc: doc, handle: resizeHandle, dx: sdx, dy: sdy);
			doc:dirty: true;
			docRevVal: docRevVal + 1;
			statusTextEm:emit(value: "Resized {{selectedIds:length()}} shape(s)");
			bumpCanvasRev();
			return;
		}
		if { dragMode == 7 } then {
			local Float is curRad: Math:atan2(y: (docY - rotateCenterY) as Float, x: (docX - rotateCenterX) as Float);
			local Float is totalRad: curRad - rotateStartRad;
			local Float is deltaRad: totalRad - lastRotateRad;
			lastRotateRad: totalRad;
			local Float is rcx: rotateCenterX as Float;
			local Float is rcy: rotateCenterY as Float;
			local Int is i: 0;
			while { i < selectedIds:length() } {
				local DrawShape is s: doc:findShapeById(shapeId: selectedIds:get(index: i));
				if { s:id > 0 } then { s:rotateBy(cx: rcx, cy: rcy, angleRad: deltaRad); }
				i: i + 1;
			}
			doc:dirty: true;
			docRevVal: docRevVal + 1;
			local Int is deg: ((totalRad * 57.2957795) + 0.5) as Int;
			statusTextEm:emit(value: "Rotate {{deg}}°");
			bumpCanvasRev();
		}
	}

	replace Function is onPointerUp(Int is docX, Int is docY){
		if { !hasActiveDoc() } then {
			dragMode: 0;
			drafting: false;
			curvingHandle: false;
			return;
		}
		lockDoc();
		Defer:push(action: unlockDoc);
		if { dragMode == 5 && drafting } then {
			curvingHandle: false;
			return;
		}
		if { dragMode == 1 && drafting } then {
			onPointerMove(docX: docX, docY: docY);
			drafting: false;
			dragMode: 0;
			if { draft:w >= SpecDrawConsts:MIN_SHAPE_SIZE_PX && draft:h >= SpecDrawConsts:MIN_SHAPE_SIZE_PX } then {
				pushUndoSnapshot(snap: captureUndoSnapshot());
				local DrawDoc is doc: currentDoc();
				local Int is sid: doc:addShape(
					kind: draft:kind, x: draft:x, y: draft:y, w: draft:w, h: draft:h
				);
				setSingleSelection(id: sid);
				pagePropSelected: false;
				statusTextEm:emit(value: "Created shape #{{sid}} ({{draft:w}}x{{draft:h}})");
				syncDocumentEmitters();
			} else {
				bumpCanvasRev();
			}
			return;
		}
		if { dragMode == 2 } then {
			dragMode: 0;
			if { !movedDuringDrag && wasSelectedBeforeDown } then {
				rotateMode: !rotateMode;
				pendingDragUndo: '';
				statusTextEm:emit(value: if({ rotateMode }, { 'Rotate mode: drag corner handles' }, { 'Resize mode' }));
				bumpCanvasRev();
				return;
			}
			if { movedDuringDrag } then {
				pushUndoSnapshot(snap: pendingDragUndo);
				pendingDragUndo: '';
				docRevVal: docRevVal + 1;
				syncDocumentEmitters();
			}
			return;
		}
		if { dragMode == 3 || dragMode == 6 || dragMode == 7 || dragMode == 8 } then {
			dragMode: 0;
			gradDragHandle: -1;
			pushUndoSnapshot(snap: pendingDragUndo);
			pendingDragUndo: '';
			docRevVal: docRevVal + 1;
			syncDocumentEmitters();
			return;
		}
		if { dragMode == 4 } then {
			dragMode: 0;
		}
	}

	replace Function is finishNodeDraft(){
		if { !hasActiveDoc() || !drafting || dragMode != 5 } then { return; }
		if { draft:nodes:length() >= 2 } then {
			draft:nodes:removeAt(index: draft:nodes:length() - 1);
		}
		local Int is minPts: if({ draft:kind == ShapeKind:POLYGON }, { 3 }, { 2 });
		drafting: false;
		dragMode: 0;
		curvingHandle: false;
		if { draft:nodes:length() < minPts } then {
			bumpCanvasRev();
			return;
		}
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local DrawDoc is doc: currentDoc();
		local Int is sid: doc:addNodeShape(kind: draft:kind, nodes: draft:nodes, closed: draft:closed);
		setSingleSelection(id: sid);
		pagePropSelected: false;
		statusTextEm:emit(value: "Created {{shapeKindLabel(kind: draft:kind)}} #{{sid}}");
		syncDocumentEmitters();
	}

	replace Function is cancelNodeDraft(){
		if { !drafting } then { return; }
		drafting: false;
		dragMode: 0;
		curvingHandle: false;
		bumpCanvasRev();
	}

	local Function of Boolean is nearPt(Int is ax, Int is ay, Int is bx, Int is by, Int is tol){
		local Int is dx: if({ ax > bx }, { ax - bx }, { bx - ax });
		local Int is dy: if({ ay > by }, { ay - by }, { by - ay });
		return dx <= tol && dy <= tol;
	}

	local Function of Boolean is hitTestManipulateHandle(DrawShape is shape, Int is px, Int is py){
		if { shape:kind == ShapeKind:RECTANGLE } then {
			if { nearPt(ax: px, ay: py, bx: shape:x + shape:cornerRadius, by: shape:y + shape:cornerRadius, tol: 8) } then {
				editNodeIdx: -1;
				editHandlePart: 3;
				return true;
			}
			return false;
		}
		if { shape:kind == ShapeKind:POLYGON || shape:kind == ShapeKind:CURVE } then {
			local Int is i: 0;
			while { i < shape:nodes:length() } {
				local ShapeNode is nd: shape:nodes:get(index: i);
				if { shape:kind == ShapeKind:CURVE && nd:hasHandles() } then {
					if { nearPt(ax: px, ay: py, bx: (nd:cx1 + 0.5) as Int, by: (nd:cy1 + 0.5) as Int, tol: 7) } then {
						editNodeIdx: i;
						editHandlePart: 1;
						return true;
					}
					if { nearPt(ax: px, ay: py, bx: (nd:cx2 + 0.5) as Int, by: (nd:cy2 + 0.5) as Int, tol: 7) } then {
						editNodeIdx: i;
						editHandlePart: 2;
						return true;
					}
				}
				if { nearPt(ax: px, ay: py, bx: (nd:x + 0.5) as Int, by: (nd:y + 0.5) as Int, tol: 8) } then {
					editNodeIdx: i;
					editHandlePart: 0;
					return true;
				}
				i: i + 1;
			}
		}
		return false;
	}

	local Function is applyManipulateDrag(DrawShape is shape, Int is docX, Int is docY){
		if { editHandlePart == 3 && shape:kind == ShapeKind:RECTANGLE } then {
			local Int is rx: docX - shape:x;
			local Int is ry: docY - shape:y;
			local Int is nextR: if({ rx < ry }, { rx }, { ry });
			local Int is maxR: if({ shape:w < shape:h }, { shape:w / 2 }, { shape:h / 2 });
			if { nextR < 0 } then { nextR: 0; }
			if { nextR > maxR } then { nextR: maxR; }
			shape:cornerRadius: nextR;
			shapeCornerRadiusEm:emit(value: nextR as Float);
			statusTextEm:emit(value: "Shape #{{shape:id}} corner radius: {{nextR}}");
			return;
		}
		if { editNodeIdx < 0 || editNodeIdx >= shape:nodes:length() } then { return; }
		local ShapeNode is nd: shape:nodes:get(index: editNodeIdx);
		if { editHandlePart == 0 } then {
			nd:moveBy(dx: (docX as Float) - nd:x, dy: (docY as Float) - nd:y);
		} else {
			if { editHandlePart == 1 } then {
				nd:cx1: docX as Float;
				nd:cy1: docY as Float;
				if { nd:mode == 2 } then {
					local Float is d1x: nd:x - nd:cx1;
					local Float is d1y: nd:y - nd:cy1;
					local Float is len1: Math:sqrt(value: d1x * d1x + d1y * d1y);
					local Float is o2x: nd:cx2 - nd:x;
					local Float is o2y: nd:cy2 - nd:y;
					local Float is len2: Math:sqrt(value: o2x * o2x + o2y * o2y);
					if { len1 > 0.001 } then {
						local Float is useLen: if({ len2 > 0.001 }, { len2 }, { len1 });
						nd:cx2: nd:x + (d1x / len1) * useLen;
						nd:cy2: nd:y + (d1y / len1) * useLen;
					}
				}
			} else {
				nd:cx2: docX as Float;
				nd:cy2: docY as Float;
				if { nd:mode == 2 } then {
					local Float is d2x: nd:x - nd:cx2;
					local Float is d2y: nd:y - nd:cy2;
					local Float is len2: Math:sqrt(value: d2x * d2x + d2y * d2y);
					local Float is o1x: nd:cx1 - nd:x;
					local Float is o1y: nd:cy1 - nd:y;
					local Float is len1: Math:sqrt(value: o1x * o1x + o1y * o1y);
					if { len2 > 0.001 } then {
						local Float is useLen: if({ len1 > 0.001 }, { len1 }, { len2 });
						nd:cx1: nd:x + (d2x / len2) * useLen;
						nd:cy1: nd:y + (d2y / len2) * useLen;
					}
				}
			}
		}
		shape:recomputeBoundsFromNodes();
		statusTextEm:emit(value: "Edited node {{editNodeIdx}} of #{{shape:id}}");
	}

	local Function is cycleNodeMode(DrawShape is shape, Int is nodeIdx){
		local Int is n: shape:nodes:length();
		if { nodeIdx < 0 || nodeIdx >= n } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local ShapeNode is nd: shape:nodes:get(index: nodeIdx);
		local Int is nextMode: (nd:mode + 1) % 3;
		if { nextMode == 0 } then {
			# Smooth -> Point (collapse handles)
			nd:mode: 0;
			nd:smooth: false;
			nd:cx1: nd:x;
			nd:cy1: nd:y;
			nd:cx2: nd:x;
			nd:cy2: nd:y;
			statusTextEm:emit(value: "Node {{nodeIdx}}: Point");
		} else if { nextMode == 1 } then {
			# Point -> Sharp (initialize independent handles if collapsed)
			if { shape:kind == ShapeKind:POLYGON } then {
				shape:kind: ShapeKind:CURVE;
			}
			nd:mode: 1;
			nd:smooth: false;
			initDefaultNodeHandles(shape: shape, nodeIdx: nodeIdx);
			statusTextEm:emit(value: "Node {{nodeIdx}}: Sharp");
		} else {
			# Sharp -> Smooth (align handles collinearly across anchor)
			if { shape:kind == ShapeKind:POLYGON } then {
				shape:kind: ShapeKind:CURVE;
			}
			nd:mode: 2;
			nd:smooth: true;
			initDefaultNodeHandles(shape: shape, nodeIdx: nodeIdx);
			alignSmoothNodeHandles(nd: nd);
			statusTextEm:emit(value: "Node {{nodeIdx}}: Smooth");
		}
		shape:recomputeBoundsFromNodes();
		currentDoc():dirty: true;
		syncDocumentEmitters();
	}

	local Function is initDefaultNodeHandles(DrawShape is shape, Int is nodeIdx){
		local Int is n: shape:nodes:length();
		local ShapeNode is nd: shape:nodes:get(index: nodeIdx);
		if { nd:cx1 == nd:x && nd:cy1 == nd:y } then {
			if { n >= 2 && (shape:closed || nodeIdx > 0) } then {
				local ShapeNode is prev: shape:nodes:get(index: (nodeIdx - 1 + n) % n);
				nd:cx1: nd:x + (prev:x - nd:x) * 0.25;
				nd:cy1: nd:y + (prev:y - nd:y) * 0.25;
			} else {
				nd:cx1: nd:x - 20.0;
				nd:cy1: nd:y;
			}
		}
		if { nd:cx2 == nd:x && nd:cy2 == nd:y } then {
			if { n >= 2 && (shape:closed || nodeIdx + 1 < n) } then {
				local ShapeNode is nxt: shape:nodes:get(index: (nodeIdx + 1) % n);
				nd:cx2: nd:x + (nxt:x - nd:x) * 0.25;
				nd:cy2: nd:y + (nxt:y - nd:y) * 0.25;
			} else {
				nd:cx2: nd:x + 20.0;
				nd:cy2: nd:y;
			}
		}
	}

	local Function is alignSmoothNodeHandles(ShapeNode is nd){
		local Float is v1x: nd:x - nd:cx1;
		local Float is v1y: nd:y - nd:cy1;
		local Float is v2x: nd:cx2 - nd:x;
		local Float is v2y: nd:cy2 - nd:y;
		local Float is l1: Math:sqrt(value: v1x * v1x + v1y * v1y);
		local Float is l2: Math:sqrt(value: v2x * v2x + v2y * v2y);
		local Float is tx: if({ l1 > 0.001 }, { v1x / l1 }, { 0.0 }) + if({ l2 > 0.001 }, { v2x / l2 }, { 0.0 });
		local Float is ty: if({ l1 > 0.001 }, { v1y / l1 }, { 0.0 }) + if({ l2 > 0.001 }, { v2y / l2 }, { 0.0 });
		local Float is tl: Math:sqrt(value: tx * tx + ty * ty);
		if { tl <= 0.001 } then {
			tx: 1.0;
			ty: 0.0;
			tl: 1.0;
		}
		local Float is ux: tx / tl;
		local Float is uy: ty / tl;
		local Float is useL1: if({ l1 > 0.001 }, { l1 }, { 20.0 });
		local Float is useL2: if({ l2 > 0.001 }, { l2 }, { 20.0 });
		nd:cx1: nd:x - ux * useL1;
		nd:cy1: nd:y - uy * useL1;
		nd:cx2: nd:x + ux * useL2;
		nd:cy2: nd:y + uy * useL2;
	}

	replace Function is deleteSelected(){
		if { !hasActiveDoc() || selectedIds:length() == 0 } then { return; }
		pushUndoSnapshot(snap: captureUndoSnapshot());
		local DrawDoc is doc: currentDoc();
		local Int is removed: 0;
		local Int is i: 0;
		while { i < selectedIds:length() } {
			if { doc:removeShapeById(shapeId: selectedIds:get(index: i)) } then {
				removed: removed + 1;
			}
			i: i + 1;
		}
		if { removed > 0 } then {
			statusTextEm:emit(value: "Deleted {{removed}} shape(s)");
			clearSelection();
			syncDocumentEmitters();
		}
	}

	local Function is bumpCanvasRev(){
		canvasRevEm:emit(value: canvasRevEm:current() + 1);
	}

	local Function is bumpDocRev(){
		docRevVal: docRevVal + 1;
	}

	local Function is bumpLayersRev(){
		layersRevEm:emit(value: layersRevEm:current() + 1);
	}

	local Function of Int is handleHitRadius(){
		local Float is z: zoomFactor();
		local Int is r: (((SpecDrawConsts:HANDLE_HIT_PX as Float) / if({ z > 0.05 }, { z }, { 1.0 })) + 0.5) as Int;
		return if({ r < 3 }, { 3 }, { r });
	}

	local Function of Int is hitTestGradientHandle(DrawShape is shape, Int is px, Int is py){
		if { shape:w <= 0 || shape:h <= 0 } then { return -1; }
		local Int is r: handleHitRadius();
		local Float is fw: shape:w as Float;
		local Float is fh: shape:h as Float;
		shape:ensureGradStops();
		if { shape:fillKind == FillKind:LINEAR_GRADIENT } then {
			local Float is x1: (shape:x as Float) + shape:effectiveGradX1() * fw;
			local Float is y1: (shape:y as Float) + shape:effectiveGradY1() * fh;
			local Float is x2: (shape:x as Float) + shape:effectiveGradX2() * fw;
			local Float is y2: (shape:y as Float) + shape:effectiveGradY2() * fh;
			# Check intermediate stop handles first
			local Int is si: 1;
			while { si + 1 < shape:gradStops:length() } {
				local Float is t: shape:gradStops:get(index: si):offset;
				local Int is sx: (x1 + (x2 - x1) * t + 0.5) as Int;
				local Int is sy: (y1 + (y2 - y1) * t + 0.5) as Int;
				if { nearPt(px: px, py: py, tx: sx, ty: sy, r: r) } then { return 10 + si; }
				si: si + 1;
			}
			if { nearPt(px: px, py: py, tx: (x1 + 0.5) as Int, ty: (y1 + 0.5) as Int, r: r) } then { return 0; }
			if { nearPt(px: px, py: py, tx: (x2 + 0.5) as Int, ty: (y2 + 0.5) as Int, r: r) } then { return 1; }
			return -1;
		}
		local Float is cx: (shape:x as Float) + shape:gradCx * fw;
		local Float is cy: (shape:y as Float) + shape:gradCy * fh;
		local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
		local Float is cosA: Math:cos(value: rad);
		local Float is sinA: Math:sin(value: rad);
		if { shape:fillKind == FillKind:RADIAL_GRADIENT } then {
			local Float is rxN: shape:effectiveGradRx();
			local Float is ryN: shape:effectiveGradRy();
			local Float is hx: (shape:x as Float) + (shape:gradCx + cosA * rxN) * fw;
			local Float is hy: (shape:y as Float) + (shape:gradCy + sinA * rxN) * fh;
			local Float is vx: (shape:x as Float) + (shape:gradCx - sinA * ryN) * fw;
			local Float is vy: (shape:y as Float) + (shape:gradCy + cosA * ryN) * fh;
			local Int is si: 1;
			while { si + 1 < shape:gradStops:length() } {
				local Float is t: shape:gradStops:get(index: si):offset;
				local Int is sx: (cx + (hx - cx) * t + 0.5) as Int;
				local Int is sy: (cy + (hy - cy) * t + 0.5) as Int;
				if { nearPt(px: px, py: py, tx: sx, ty: sy, r: r) } then { return 10 + si; }
				si: si + 1;
			}
			if { nearPt(px: px, py: py, tx: (cx + 0.5) as Int, ty: (cy + 0.5) as Int, r: r) } then { return 0; }
			if { nearPt(px: px, py: py, tx: (hx + 0.5) as Int, ty: (hy + 0.5) as Int, r: r) } then { return 1; }
			if { nearPt(px: px, py: py, tx: (vx + 0.5) as Int, ty: (vy + 0.5) as Int, r: r) } then { return 2; }
			return -1;
		}
		# CONICAL_GRADIENT
		local Float is armU: 0.35;
		local Int is csi: 1;
		while { csi + 1 < shape:gradStops:length() } {
			local Float is stAng: rad + shape:gradStops:get(index: csi):offset * 6.283185307179586;
			local Int is csx: ((shape:x as Float) + (shape:gradCx + Math:cos(value: stAng) * armU) * fw + 0.5) as Int;
			local Int is csy: ((shape:y as Float) + (shape:gradCy + Math:sin(value: stAng) * armU) * fh + 0.5) as Int;
			if { nearPt(px: px, py: py, tx: csx, ty: csy, r: r) } then { return 10 + csi; }
			csi: csi + 1;
		}
		local Int is ax: ((shape:x as Float) + (shape:gradCx + cosA * armU) * fw + 0.5) as Int;
		local Int is ay: ((shape:y as Float) + (shape:gradCy + sinA * armU) * fh + 0.5) as Int;
		if { nearPt(px: px, py: py, tx: (cx + 0.5) as Int, ty: (cy + 0.5) as Int, r: r) } then { return 0; }
		if { nearPt(px: px, py: py, tx: ax, ty: ay, r: r) } then { return 1; }
		return -1;
	}

	local Function is applyGradientHandleDrag(DrawShape is shape, Int is docX, Int is docY){
		if { shape:w <= 0 || shape:h <= 0 } then { return; }
		local Float is fw: shape:w as Float;
		local Float is fh: shape:h as Float;
		local Float is nx: ((docX - shape:x) as Float) / fw;
		local Float is ny: ((docY - shape:y) as Float) / fh;
		if { shape:fillKind == FillKind:LINEAR_GRADIENT } then {
			if { !shape:hasCustomGradCoords } then {
				shape:gradX1: shape:effectiveGradX1();
				shape:gradY1: shape:effectiveGradY1();
				shape:gradX2: shape:effectiveGradX2();
				shape:gradY2: shape:effectiveGradY2();
				shape:hasCustomGradCoords: true;
			}
			if { gradDragHandle == 0 } then {
				shape:gradX1: nx;
				shape:gradY1: ny;
				return;
			}
			if { gradDragHandle == 1 } then {
				shape:gradX2: nx;
				shape:gradY2: ny;
				return;
			}
			if { gradDragHandle >= 10 } then {
				local Float is dx: shape:gradX2 - shape:gradX1;
				local Float is dy: shape:gradY2 - shape:gradY1;
				local Float is len2: dx * dx + dy * dy;
				if { len2 > 0.0001 } then {
					local Float is t: ((nx - shape:gradX1) * dx + (ny - shape:gradY1) * dy) / len2;
					setGradStopOffset(index: gradDragHandle - 10, offset01: t, commitUndo: false);
					gradDragHandle: 10 + selectedGradStopIdx;
				}
				return;
			}
			return;
		}
		if { shape:fillKind == FillKind:RADIAL_GRADIENT } then {
			if { !shape:hasCustomGradCoords } then {
				shape:gradRx: shape:effectiveGradRx();
				shape:gradRy: shape:effectiveGradRy();
				shape:hasCustomGradCoords: true;
			}
			if { gradDragHandle == 0 } then {
				shape:gradCx: nx;
				shape:gradCy: ny;
				shape:gradFx: nx;
				shape:gradFy: ny;
				return;
			}
			local Float is ddx: nx - shape:gradCx;
			local Float is ddy: ny - shape:gradCy;
			local Float is rr: Math:sqrt(value: ddx * ddx + ddy * ddy);
			if { gradDragHandle == 1 } then {
				shape:gradRx: if({ rr < 0.02 }, { 0.02 }, { rr });
				shape:gradR: shape:gradRx;
				if { rr >= 0.02 } then {
					shape:gradAngleDeg: Math:atan2(y: ddy, x: ddx) * 180.0 / 3.141592653589793;
				}
				return;
			}
			if { gradDragHandle == 2 } then {
				shape:gradRy: if({ rr < 0.02 }, { 0.02 }, { rr });
				if { rr >= 0.02 } then {
					shape:gradAngleDeg: Math:atan2(y: ddy, x: ddx) * 180.0 / 3.141592653589793 - 90.0;
				}
				return;
			}
			if { gradDragHandle >= 10 && shape:gradRx > 0.001 } then {
				local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
				local Float is proj: ddx * Math:cos(value: rad) + ddy * Math:sin(value: rad);
				local Float is t: proj / shape:gradRx;
				setGradStopOffset(index: gradDragHandle - 10, offset01: t, commitUndo: false);
				gradDragHandle: 10 + selectedGradStopIdx;
				return;
			}
			return;
		}
		# CONICAL_GRADIENT
		if { gradDragHandle == 0 } then {
			shape:gradCx: nx;
			shape:gradCy: ny;
			return;
		}
		local Float is cdx: nx - shape:gradCx;
		local Float is cdy: ny - shape:gradCy;
		if { gradDragHandle == 1 } then {
			shape:gradAngleDeg: Math:atan2(y: cdy, x: cdx) * 180.0 / 3.141592653589793;
			return;
		}
		if { gradDragHandle >= 10 } then {
			local Float is rad: shape:gradAngleDeg * 3.141592653589793 / 180.0;
			local Float is ang: Math:atan2(y: cdy, x: cdx) - rad;
			local Float is norm: ang / 6.283185307179586;
			local Float is t: norm - Math:floor(value: norm);
			setGradStopOffset(index: gradDragHandle - 10, offset01: t, commitUndo: false);
			gradDragHandle: 10 + selectedGradStopIdx;
		}
	}

	local Function of Int is hitTestBoxHandle(Int is bx, Int is by, Int is bw, Int is bh, Int is px, Int is py){
		local Int is x0: bx;
		local Int is y0: by;
		local Int is x2: bx + bw;
		local Int is y2: by + bh;
		local Int is xm: x0 + bw / 2;
		local Int is ym: y0 + bh / 2;
		local Int is r: handleHitRadius();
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

	local Function of Int is hitTestRotateCorner(Int is bx, Int is by, Int is bw, Int is bh, Int is px, Int is py){
		local Int is r: handleHitRadius() + 2;
		if { nearPt(px: px, py: py, tx: bx, ty: by, r: r) } then { return 0; }
		if { nearPt(px: px, py: py, tx: bx + bw, ty: by, r: r) } then { return 1; }
		if { nearPt(px: px, py: py, tx: bx + bw, ty: by + bh, r: r) } then { return 2; }
		if { nearPt(px: px, py: py, tx: bx, ty: by + bh, r: r) } then { return 3; }
		return -1;
	}

	local Function is snapshotResizeOrigins(DrawDoc is doc){
		resizeOrigIds:clear();
		resizeOrigXs:clear();
		resizeOrigYs:clear();
		resizeOrigWs:clear();
		resizeOrigHs:clear();
		local Int is i: 0;
		while { i < selectedIds:length() } {
			local DrawShape is s: doc:findShapeById(shapeId: selectedIds:get(index: i));
			if { s:id > 0 } then {
				resizeOrigIds:add(item: s:id);
				resizeOrigXs:add(item: s:x);
				resizeOrigYs:add(item: s:y);
				resizeOrigWs:add(item: s:w);
				resizeOrigHs:add(item: s:h);
			}
			i: i + 1;
		}
	}

	local Function is applyResizeMulti(DrawDoc is doc, Int is handle, Int is dx, Int is dy){
		local Int is minS: SpecDrawConsts:MIN_SHAPE_SIZE_PX;
		local Int is nx: origX;
		local Int is ny: origY;
		local Int is nw: origW;
		local Int is nh: origH;
		if { handle == 0 || handle == 6 || handle == 7 } then {
			local Int is maxX: origX + origW - minS;
			nx: origX + dx;
			if { nx > maxX } then { nx: maxX; }
			nw: origX + origW - nx;
		}
		if { handle == 2 || handle == 3 || handle == 4 } then {
			nw: origW + dx;
			if { nw < minS } then { nw: minS; }
		}
		if { handle == 0 || handle == 1 || handle == 2 } then {
			local Int is maxY: origY + origH - minS;
			ny: origY + dy;
			if { ny > maxY } then { ny: maxY; }
			nh: origY + origH - ny;
		}
		if { handle == 4 || handle == 5 || handle == 6 } then {
			nh: origH + dy;
			if { nh < minS } then { nh: minS; }
		}
		local Float is sx: if({ origW > 0 }, { (nw as Float) / (origW as Float) }, { 1.0 });
		local Float is sy: if({ origH > 0 }, { (nh as Float) / (origH as Float) }, { 1.0 });
		local Int is i: 0;
		while { i < resizeOrigIds:length() } {
			local DrawShape is s: doc:findShapeById(shapeId: resizeOrigIds:get(index: i));
			if { s:id > 0 } then {
				local Int is ox0: resizeOrigXs:get(index: i);
				local Int is oy0: resizeOrigYs:get(index: i);
				local Int is ow0: resizeOrigWs:get(index: i);
				local Int is oh0: resizeOrigHs:get(index: i);
				local Int is snx: nx + (((ox0 - origX) as Float) * sx + 0.5) as Int;
				local Int is sny: ny + (((oy0 - origY) as Float) * sy + 0.5) as Int;
				local Int is snw: ((ow0 as Float) * sx + 0.5) as Int;
				local Int is snh: ((oh0 as Float) * sy + 0.5) as Int;
				if { snw < 1 } then { snw: 1; }
				if { snh < 1 } then { snh: 1; }
				s:resizeTo(nx: snx, ny: sny, nw: snw, nh: snh);
			}
			i: i + 1;
		}
	}

	local Function of Boolean is nearPt(Int is px, Int is py, Int is tx, Int is ty, Int is r){
		local Int is dx: px - tx;
		local Int is dy: py - ty;
		return dx >= -r && dx <= r && dy >= -r && dy <= r;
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
				MenuEntry(label: SpecDrawStrings:ITEM_NEW, shortcut: 'Ctrl+N', iconSvg: SpecDrawIcons:FILE_NEW, onSelect: newDrawing),
				MenuEntry(label: SpecDrawStrings:ITEM_OPEN, shortcut: 'Ctrl+O', iconSvg: SpecDrawIcons:FILE_OPEN, onSelect: requestOpen),
				MenuEntry(label: SpecDrawStrings:ITEM_WELCOME, iconSvg: SpecDrawIcons:WELCOME, onSelect: openWelcome),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_SAVE, shortcut: 'Ctrl+S', iconSvg: SpecDrawIcons:FILE_SAVE, onSelect: saveDrawing),
				MenuEntry(label: SpecDrawStrings:ITEM_SAVE_AS, shortcut: 'Ctrl+Shift+S', iconSvg: SpecDrawIcons:FILE_SAVE, onSelect: requestSaveAs),
				MenuEntry(label: SpecDrawStrings:ITEM_EXPORT_SVG, iconSvg: SpecDrawIcons:FILE_EXPORT, onSelect: requestExportSvg),
				MenuEntry(label: SpecDrawStrings:ITEM_CLOSE_TAB, shortcut: 'Ctrl+W', iconSvg: SpecDrawIcons:CLOSE_TAB, onSelect: closeActiveTab),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_QUIT, shortcut: 'Ctrl+Q', iconSvg: SpecDrawIcons:QUIT, onSelect: requestQuit)
			])
		);
		local MenuEntry is editMenu: (
			label: SpecDrawStrings:MENU_EDIT,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_UNDO, shortcut: 'Ctrl+Z', iconSvg: SpecDrawIcons:UNDO, onSelect: undo),
				MenuEntry(label: SpecDrawStrings:ITEM_REDO, shortcut: 'Ctrl+Shift+Z', iconSvg: SpecDrawIcons:REDO, onSelect: redo),
				MenuEntry(isSeparator: true),
				MenuEntry(label: SpecDrawStrings:ITEM_CUT, shortcut: 'Ctrl+X', iconSvg: SpecDrawIcons:CUT, onSelect: placeholderCut),
				MenuEntry(label: SpecDrawStrings:ITEM_COPY, shortcut: 'Ctrl+C', iconSvg: SpecDrawIcons:COPY, onSelect: placeholderCopy),
				MenuEntry(label: SpecDrawStrings:ITEM_PASTE, shortcut: 'Ctrl+V', iconSvg: SpecDrawIcons:PASTE, onSelect: placeholderPaste)
			])
		);
		local MenuEntry is viewMenu: (
			label: SpecDrawStrings:MENU_VIEW,
			children: Array([
				MenuEntry(
					label: SpecDrawStrings:ITEM_THEME,
					iconSvg: SpecDrawIcons:THEME,
					children: Array([
						MenuEntry(
							label: SpecDrawStrings:ITEM_THEME_LIGHT,
							kind: MenuEntryKind:RADIO,
							checked: themePresetEm:current() == ThemePreset:LIGHT,
							onSelect: setLightTheme
						),
						MenuEntry(
							label: SpecDrawStrings:ITEM_THEME_DARK,
							kind: MenuEntryKind:RADIO,
							checked: themePresetEm:current() == ThemePreset:DARK,
							onSelect: setDarkTheme
						)
					])
				),
				MenuEntry(
					label: SpecDrawStrings:ITEM_QUALITY,
					iconSvg: SpecDrawIcons:QUALITY,
					children: Array([
						MenuEntry(
							label: SpecDrawStrings:ITEM_QUALITY_LOW,
							kind: MenuEntryKind:RADIO,
							checked: qualityEm:current() == RenderQuality:LOW,
							onSelect: setQualityLow
						),
						MenuEntry(
							label: SpecDrawStrings:ITEM_QUALITY_MEDIUM,
							kind: MenuEntryKind:RADIO,
							checked: qualityEm:current() == RenderQuality:MEDIUM,
							onSelect: setQualityMedium
						),
						MenuEntry(
							label: SpecDrawStrings:ITEM_QUALITY_HIGH,
							kind: MenuEntryKind:RADIO,
							checked: qualityEm:current() == RenderQuality:HIGH,
							onSelect: setQualityHigh
						)
					])
				)
			])
		);
		local MenuEntry is docMenu: (
			label: SpecDrawStrings:MENU_DOCUMENT,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_PAGE, iconSvg: SpecDrawIcons:PAGE, onSelect: openPageProperties)
			])
		);
		local MenuEntry is helpMenu: (
			label: SpecDrawStrings:MENU_HELP,
			children: Array([
				MenuEntry(label: SpecDrawStrings:ITEM_ABOUT, iconSvg: SpecDrawIcons:ABOUT, onSelect: aboutDlg:open)
			])
		);
		return Array([fileMenu, editMenu, viewMenu, docMenu, helpMenu]);
	}

	local Function is setLightTheme(){
		themePresetEm:emit(value: ThemePreset:LIGHT);
		settingsStore:saveThemePreset(preset: ThemePreset:LIGHT);
		statusTextEm:emit(value: 'Theme: Light');
	}

	local Function is setDarkTheme(){
		themePresetEm:emit(value: ThemePreset:DARK);
		settingsStore:saveThemePreset(preset: ThemePreset:DARK);
		statusTextEm:emit(value: 'Theme: Dark');
	}

	local Function is setQualityLow(){
		qualityEm:emit(value: RenderQuality:LOW);
		statusTextEm:emit(value: 'Quality: Low');
		bumpCanvasRev();
	}

	local Function is setQualityMedium(){
		qualityEm:emit(value: RenderQuality:MEDIUM);
		statusTextEm:emit(value: 'Quality: Medium');
		bumpCanvasRev();
	}

	local Function is setQualityHigh(){
		qualityEm:emit(value: RenderQuality:HIGH);
		statusTextEm:emit(value: 'Quality: High');
		bumpCanvasRev();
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

	local Function is openPageProperties(){
		clearSelection();
		pagePropSelected: true;
		syncPropertiesEmitters();
		bumpLayersRev();
		bumpCanvasRev();
		statusTextEm:emit(value: 'Page properties');
	}

	local Function is syncPropertiesEmitters(){
		local Boolean is hasDoc: hasActiveDoc();
		local Int is sid: primarySelectedId();
		local DrawShape is selShape: if({ hasDoc && sid > 0 }, { currentDoc():findShapeById(shapeId: sid) }, { DrawShape() });
		local Boolean is showShape: hasDoc && selShape:id > 0 && !pagePropSelected;
		local Boolean is showPage: hasDoc && !showShape;
		shapePropVisibleEm:emit(value: showShape);
		pagePropVisibleEm:emit(value: showPage);
		propEmptyVisibleEm:emit(value: !showPage && !showShape);
		if { hasDoc } then {
			local DrawDoc is active: currentDoc();
			pageWidthEm:emit(value: active:width as Float);
			pageHeightEm:emit(value: active:height as Float);
			pageUnitIdxEm:emit(value: if({ active:unit == DocUnit:POINTS }, { 1 }, { 0 }));
			pageBgColorEm:emit(value: active:backgroundColor);
			pageGridEnabledEm:emit(value: active:gridEnabled);
			pageSnapToGridEm:emit(value: active:snapToGrid);
			pageGridSpacingEm:emit(value: active:gridSpacing as Float);
			if { showShape } then {
				local Int is fkIdx: 0;
				if { selShape:fillKind == FillKind:LINEAR_GRADIENT } then { fkIdx: 1; }
				if { selShape:fillKind == FillKind:RADIAL_GRADIENT } then { fkIdx: 2; }
				if { selShape:fillKind == FillKind:CONICAL_GRADIENT } then { fkIdx: 3; }
				rectCornerVisibleEm:emit(value: selShape:kind == ShapeKind:RECTANGLE);
				local Boolean is isGrad: selShape:fillKind != FillKind:SOLID;
				gradPropVisibleEm:emit(value: isGrad);
				solidFillVisibleEm:emit(value: !isGrad);
				linearGradVisibleEm:emit(value: selShape:fillKind == FillKind:LINEAR_GRADIENT || selShape:fillKind == FillKind:CONICAL_GRADIENT);
				shapeBorderWidthEm:emit(value: selShape:strokeWidth as Float);
				shapeCornerRadiusEm:emit(value: selShape:cornerRadius as Float);
				shapeFillKindIdxEm:emit(value: fkIdx);
				shapeBorderColorEm:emit(value: selShape:strokeColor);
				shapeFillColorEm:emit(value: selShape:fillColor);
				shapeFillColor2Em:emit(value: selShape:fillColor2);
				shapeGradAngleEm:emit(value: selShape:gradAngleDeg);
				if { isGrad } then {
					selShape:ensureGradStops();
					local Int is nStops: selShape:gradStops:length();
					if { selectedGradStopIdx < 0 } then { selectedGradStopIdx: 0; }
					if { selectedGradStopIdx >= nStops && nStops > 0 } then { selectedGradStopIdx: nStops - 1; }
					selectedGradStopIdxEm:emit(value: selectedGradStopIdx);
					canRemoveGradStopEm:emit(value: nStops > 2);
					if { selectedGradStopIdx >= 0 && selectedGradStopIdx < nStops } then {
						local GradientStop is activeSt: selShape:gradStops:get(index: selectedGradStopIdx);
						selectedGradStopOffsetPctEm:emit(value: activeSt:offset * 100.0);
						selectedGradStopColorEm:emit(value: DrawShape:colorToArgb(c: activeSt:color));
						local Int is stA: (activeSt:color:toArgb() >> 24) & 255;
						selectedGradStopAlphaPctEm:emit(value: (stA as Float) * 100.0 / 255.0);
					}
					gradStopRevEm:emit(value: gradStopRevEm:current() + 1);
				}
			} else {
				rectCornerVisibleEm:emit(value: false);
				gradPropVisibleEm:emit(value: false);
				solidFillVisibleEm:emit(value: false);
				linearGradVisibleEm:emit(value: false);
			}
		}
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

	local Function is requestExportSvg(){
		if { activeIdx < 0 || activeIdx >= docs:length() } then { return; }
		fileDlg:showSave(suggestedName: SpecDrawStrings:UNTITLED_SVG_FILENAME, onSelect: saveAsPath);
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
		syncPropertiesEmitters();
		bumpLayersRev();
		bumpDocRev();
		recalcZoomBounds(snapToFit: false);
		bumpCanvasRev();
	}
}
