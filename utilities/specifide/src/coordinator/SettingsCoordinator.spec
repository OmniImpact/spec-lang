#! Package specifide:coordinator
#! Feature coordinator managing persisted user-level [AppSettings] and applying live updates.

## Implements [ISettingsCoordinator] over [IAppSettingsStore].
Class of ISettingsCoordinator is SettingsCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['base', 'math', as Math()],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [IAppSettingsStore, ISettingsCoordinator, InMemoryAppSettingsStore]],
		['specifide', 'model', AppSettings]
	];

	local IAppSettingsStore is store: InMemoryAppSettingsStore();
	local AppSettings is model: ();

	local TextEmitter is routeEm: (initial: 'appearance');
	local IntEmitter is catIdxEm: (initial: 0);
	local IntEmitter is themeIdxEm: (initial: 1);
	local IntEmitter is zoomIdxEm: (initial: 1);
	local FloatEmitter is basePtEm: (initial: 10.0);
	local FloatEmitter is docDeltaEm: (initial: 0.0);
	local BoolEmitter is monoEm: (initial: true);
	local BoolEmitter is wrapEm: (initial: false);
	local BoolEmitter is lineNumsEm: (initial: true);
	local BoolEmitter is showHiddenEm: (initial: false);
	local FloatEmitter is undoLimitEm: (initial: 200.0);

	local Function(ThemePreset, Float, Float, Float) is onAppearanceCb: local Function(ThemePreset is _p, Float is _b, Float is _z, Float is _d){};
	local Function(Boolean, Boolean, Boolean, Int) is onEditorDefaultsCb: local Function(Boolean is _m, Boolean is _w, Boolean is _l, Int is _u){};
	local Function(Boolean) is onShowHiddenCb: local Function(Boolean is _h){};

	## Initializes [SettingsCoordinator] loading persisted settings from [store].
	replace Function is init(IAppSettingsStore is store: InMemoryAppSettingsStore()){
		:store: store;
		model: AppSettings();
		if { !model:loadFromJson(raw: store:loadText()) } then {
			persist();
		}
		syncEmitters();
	}

	## Registers callbacks invoked when appearance, editor defaults, or explorer defaults change.
	Function is setCallbacks(
		Function(ThemePreset, Float, Float, Float) is onAppearance,
		Function(Boolean, Boolean, Boolean, Int) is onEditorDefaults,
		Function(Boolean) is onShowHidden
	){
		onAppearanceCb: onAppearance;
		onEditorDefaultsCb: onEditorDefaults;
		onShowHiddenCb: onShowHidden;
	}

	## Returns the currently loaded [AppSettings] snapshot.
	Function of AppSettings is current(){ return model; }

	## Clears callback references during teardown.
	Function is destroy(){
		onAppearanceCb: local Function(ThemePreset is _p, Float is _b, Float is _z, Float is _d){};
		onEditorDefaultsCb: local Function(Boolean is _m, Boolean is _w, Boolean is _l, Int is _u){};
		onShowHiddenCb: local Function(Boolean is _h){};
	}

	local Function is persist(){
		store:saveText(content: model:toJsonString());
	}

	local Function of Int is zoomIndexOf(Int is pct){
		if { pct == 70 } then { return 0; }
		if { pct == 115 } then { return 2; }
		if { pct == 130 } then { return 3; }
		return 1;
	}

	local Function of Int is zoomPctAt(Int is idx){
		if { idx == 0 } then { return 70; }
		if { idx == 2 } then { return 115; }
		if { idx == 3 } then { return 130; }
		return 100;
	}

	local Function is syncEmitters(){
		themeIdxEm:emit(value: if({ model:themePreset == ThemePreset:LIGHT }, { 0 }, { 1 }));
		zoomIdxEm:emit(value: zoomIndexOf(pct: model:uiZoomPct));
		basePtEm:emit(value: model:baseTextPt);
		docDeltaEm:emit(value: model:docTextDeltaPt);
		monoEm:emit(value: model:defaultMonospace);
		wrapEm:emit(value: model:defaultWrap);
		lineNumsEm:emit(value: model:defaultLineNumbers);
		showHiddenEm:emit(value: model:defaultShowHidden);
		undoLimitEm:emit(value: model:undoLimit as Float);
	}

	local Function is notifyAppearance(){
		local Function(ThemePreset, Float, Float, Float) is cb: onAppearanceCb;
		cb(model:themePreset, model:baseTextPt, model:zoomFactor(), model:docTextDeltaPt);
	}

	local Function is notifyEditorDefaults(){
		local Function(Boolean, Boolean, Boolean, Int) is cb: onEditorDefaultsCb;
		cb(model:defaultMonospace, model:defaultWrap, model:defaultLineNumbers, model:undoLimit);
	}

	replace Function of Array of String is categoryLabels(){
		return Array(['Appearance', 'Editor', 'Build Config']);
	}
	replace Function of Array of String is themeLabels(){ return Array(['Light', 'Dark']); }
	replace Function of Array of String is zoomLabels(){ return Array(['70%', '100%', '115%', '130%']); }

	replace Function of TextEmitter is selectedRoute(){ return routeEm; }
	replace Function of IntEmitter is selectedCategoryIdx(){ return catIdxEm; }
	replace Function of IntEmitter is themePresetIdx(){ return themeIdxEm; }
	replace Function of IntEmitter is zoomPresetIdx(){ return zoomIdxEm; }
	replace Function of FloatEmitter is baseTextPt(){ return basePtEm; }
	replace Function of FloatEmitter is docTextDeltaPt(){ return docDeltaEm; }
	replace Function of BoolEmitter is defaultMonospace(){ return monoEm; }
	replace Function of BoolEmitter is defaultWrap(){ return wrapEm; }
	replace Function of BoolEmitter is defaultLineNumbers(){ return lineNumsEm; }
	replace Function of BoolEmitter is defaultShowHidden(){ return showHiddenEm; }
	replace Function of FloatEmitter is undoLimit(){ return undoLimitEm; }

	replace Function is selectCategoryByIndex(Int is idx){
		catIdxEm:emit(value: idx);
		if { idx == 1 } then { routeEm:emit(value: 'editor'); }
		else if { idx == 2 } then { routeEm:emit(value: 'build'); }
		else { routeEm:emit(value: 'appearance'); }
	}

	replace Function is selectThemeByIndex(Int is idx){
		model:themePreset: if({ idx == 0 }, { ThemePreset:LIGHT }, { ThemePreset:DARK });
		themeIdxEm:emit(value: idx);
		persist();
		notifyAppearance();
	}

	replace Function is selectZoomByIndex(Int is idx){
		model:uiZoomPct: zoomPctAt(idx: idx);
		zoomIdxEm:emit(value: idx);
		persist();
		notifyAppearance();
	}

	replace Function is setBaseTextPt(Float is next){
		local Float is v: next;
		if { v < AppSettings:BASE_TEXT_MIN_PT } then { v: AppSettings:BASE_TEXT_MIN_PT; }
		if { v > AppSettings:BASE_TEXT_MAX_PT } then { v: AppSettings:BASE_TEXT_MAX_PT; }
		model:baseTextPt: v;
		basePtEm:emit(value: v);
		persist();
		notifyAppearance();
	}

	replace Function is resetBaseTextPt(){ setBaseTextPt(next: 10.0); }

	replace Function is setDocTextDelta(Float is next){
		local Float is v: next;
		if { v < AppSettings:DOC_DELTA_MIN_PT } then { v: AppSettings:DOC_DELTA_MIN_PT; }
		if { v > AppSettings:DOC_DELTA_MAX_PT } then { v: AppSettings:DOC_DELTA_MAX_PT; }
		model:docTextDeltaPt: v;
		docDeltaEm:emit(value: v);
		persist();
		notifyAppearance();
	}

	replace Function is resetDocTextDelta(){ setDocTextDelta(next: 0.0); }

	replace Function is resetAppearance(){
		model:resetAppearance();
		syncEmitters();
		persist();
		notifyAppearance();
	}

	replace Function is setDefaultMonospace(Boolean is next){
		model:defaultMonospace: next;
		monoEm:emit(value: next);
		persist();
		notifyEditorDefaults();
	}

	replace Function is setDefaultWrap(Boolean is next){
		model:defaultWrap: next;
		wrapEm:emit(value: next);
		persist();
		notifyEditorDefaults();
	}

	replace Function is setDefaultLineNumbers(Boolean is next){
		model:defaultLineNumbers: next;
		lineNumsEm:emit(value: next);
		persist();
		notifyEditorDefaults();
	}

	replace Function is setDefaultShowHidden(Boolean is next){
		model:defaultShowHidden: next;
		showHiddenEm:emit(value: next);
		persist();
		local Function(Boolean) is cb: onShowHiddenCb;
		cb(next);
	}

	replace Function is setUndoLimitFloat(Float is next){
		local Int is v: toInt(value: next + 0.5);
		if { v < AppSettings:UNDO_LIMIT_MIN } then { v: AppSettings:UNDO_LIMIT_MIN; }
		if { v > AppSettings:UNDO_LIMIT_MAX } then { v: AppSettings:UNDO_LIMIT_MAX; }
		model:undoLimit: v;
		undoLimitEm:emit(value: v as Float);
		persist();
		notifyEditorDefaults();
	}

	replace Function is resetUndoLimit(){ setUndoLimitFloat(next: 200.0); }
}
