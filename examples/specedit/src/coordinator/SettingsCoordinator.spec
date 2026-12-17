#! Package specedit:coordinator
#! Coordinator for the SpecEdit Settings dialog (Appearance, Locations, Interface).

Class of BaseCoordinator, ISettingsCoordinator is SettingsCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'fabric', ThemePreset],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', [
			IFileStore, IPinnedLocations, ISettingsCoordinator, ISettingsStore,
			NoOpFileStore, NoOpPinnedLocations, NoOpSettingsStore
		]],
		['specedit', 'util', [SettingsCategory, SpecEditNumerics, SpecEditStrings]],
		['specedit', 'model', SettingsModel]
	];

	SettingsModel is model: ();
	ISettingsStore is store: NoOpSettingsStore();
	IFileStore is fileStore: NoOpFileStore();
	IPinnedLocations is pinned: NoOpPinnedLocations();
	BoolEmitter is open: (initial: false);
	TextEmitter is selectedRoute: (initial: SpecEditStrings:SETTINGS_ROUTE_APPEARANCE);
	IntEmitter is selectedCategoryIdx: (initial: 0);
	IntEmitter is themePresetIdx: (initial: 0);
	IntEmitter is zoomPresetIdx: (initial: SpecEditNumerics:DEFAULT_ZOOM_PRESET_IDX);
	FloatEmitter is docTextDeltaPt: (initial: 0.0);
	FloatEmitter is baseTextPt: (initial: 10.0);
	BoolEmitter is defaultMonospace: (initial: true);
	BoolEmitter is defaultWrap: (initial: false);
	BoolEmitter is defaultShowFileTree: (initial: false);
	FloatEmitter is undoLimit: (initial: SpecEditNumerics:UNDO_LIMIT_DEFAULT as Float);
	StringListEmitter is pinnedLabels: (initial: []);
	BoolEmitter is canRemoveSelectedPinned: (initial: false);
	Int is selectedPinnedIdx: -1;

	Function is themeChangeHandler: local Function(ThemePreset is _preset, Float is _baseTextPt){};
	Function is zoomChangeHandler: local Function(Float is _z){};
	Function is docDeltaHandler: local Function(Float is _d){};
	Function is pinnedChangeHandler: local Function(){};
	Function is defaultsChangeHandler: local Function(Boolean is _mono, Boolean is _wrap, Boolean is _tree){};
	Function is undoLimitChangeHandler: local Function(Int is _limit){};
	Array of Function is viewRefreshListeners: Array();
	Array of Function is pendingApplies: Array();
	Function is addLocationHandler: local Function(){};
	Function of String is activeDirProvider: local Function of String(){ '' };

	## Loads persisted settings and pinned locations on startup.
	replace Function is init(ISettingsStore is store: NoOpSettingsStore(), IFileStore is fileStore: NoOpFileStore()){
		:store: store;
		:fileStore: fileStore;
		model: SettingsModel();
		if { !model:loadFromJson(raw: store:loadText()) } then {
			saveModel();
		}
		pinned: fileStore:loadPinnedLocations();
		syncEmitters();
	}

	local Function is saveModel(){
		store:saveText(content: model:toJsonString());
		model:hasPersistedConfig: true;
	}

	local Function of Int is zoomIndexOf(Int is pct){
		local Array of Int is zooms: SpecEditNumerics:zoomPresets();
		local Int is i: 0;
		while { i < zooms:length() } {
			if { zooms:get(index: i) == pct } then { return i; }
			i++;
		}
		return SpecEditNumerics:DEFAULT_ZOOM_PRESET_IDX;
	}

	local Function is syncEmitters(){
		selectedCategoryIdx:emit(value: SpecEditStrings:settingsCategoryIndex(routeName: selectedRoute:current()));
		themePresetIdx:emit(value: if({ model:themePreset == ThemePreset:DARK }, { 1 }, { 0 }));
		zoomPresetIdx:emit(value: zoomIndexOf(pct: model:uiZoomPct));
		docTextDeltaPt:emit(value: model:docTextDeltaPt);
		baseTextPt:emit(value: model:baseTextPt);
		defaultMonospace:emit(value: model:defaultMonospace);
		defaultWrap:emit(value: model:defaultWrap);
		defaultShowFileTree:emit(value: model:defaultShowFileTree);
		undoLimit:emit(value: model:undoLimit as Float);
		syncPinnedEmitters();
	}

	local Function is syncPinnedEmitters(){
		local [String] is labels: [];
		local Array of String is paths: pinned:paths();
		local Array of String is names: pinned:names();
		times paths:length() { (Int is i)
			local String is nm: names:get(index: i);
			local String is pp: paths:get(index: i);
			labels:push(item: "{{nm}}  ({{pp}})");
		}
		pinnedLabels:emit(value: labels);
		if { selectedPinnedIdx >= paths:length() } then {
			selectedPinnedIdx: -1;
		}
		local Boolean is canRem: selectedPinnedIdx >= 0 && !pinned:isDefaultAt(index: selectedPinnedIdx);
		canRemoveSelectedPinned:emit(value: canRem);
	}

	replace Function of BoolEmitter is getOpen(){ open }
	replace Function of TextEmitter is getSelectedRoute(){ selectedRoute }
	replace Function of IntEmitter is getSelectedCategoryIdx(){ selectedCategoryIdx }
	replace Function of IntEmitter is getThemePresetIdx(){ themePresetIdx }
	replace Function of IntEmitter is getZoomPresetIdx(){ zoomPresetIdx }
	replace Function of FloatEmitter is getDocTextDeltaPt(){ docTextDeltaPt }
	replace Function of FloatEmitter is getBaseTextPt(){ baseTextPt }
	replace Function of BoolEmitter is getDefaultMonospace(){ defaultMonospace }
	replace Function of BoolEmitter is getDefaultWrap(){ defaultWrap }
	replace Function of BoolEmitter is getDefaultShowFileTree(){ defaultShowFileTree }
	replace Function of FloatEmitter is getUndoLimit(){ undoLimit }
	replace Function of StringListEmitter is getPinnedLabels(){ pinnedLabels }
	replace Function of BoolEmitter is getCanRemoveSelectedPinned(){ canRemoveSelectedPinned }

	replace Function of Array of String is categoryLabels(){
		local Array of SettingsCategory is cats: SpecEditStrings:settingsCategories();
		local Array of String is labels: Array();
		cats:each(action: local Function(SettingsCategory is cat){
			labels:add(item: SpecEditStrings:settingsCategoryLabel(cat: cat));
		});
		return labels;
	}

	replace Function of Array of String is themeLabels(){
		return Array(['Light', 'Dark']);
	}

	replace Function of Array of String is zoomLabels(){
		local Array of Int is zooms: SpecEditNumerics:zoomPresets();
		local Array of String is labels: Array();
		zooms:each(action: local Function(Int is z){
			labels:add(item: "{{z}}{{SpecEditStrings:UNIT_PERCENT}}");
		});
		return labels;
	}

	replace Function is selectCategoryByIndex(Int is idx){
		local Array of SettingsCategory is cats: SpecEditStrings:settingsCategories();
		if { idx >= 0 && idx < cats:length() } then {
			selectRoute(routeName: SpecEditStrings:settingsCategoryRoute(cat: cats:get(index: idx)));
		}
	}

	replace Function is selectThemeByIndex(Int is idx){
		if { idx == 1 } then {
			selectTheme(preset: ThemePreset:DARK);
		} else if { idx == 0 } then {
			selectTheme(preset: ThemePreset:LIGHT);
		}
	}

	replace Function is selectZoomByIndex(Int is idx){
		local Array of Int is zooms: SpecEditNumerics:zoomPresets();
		if { idx >= 0 && idx < zooms:length() } then {
			selectZoomPct(pct: zooms:get(index: idx));
		}
	}

	replace Function is onDialogTick(Int is _nowMs){
		stepPending();
	}

	replace Function is onDefaultMonoChanged(Boolean is next){
		if { next != model:defaultMonospace } then { toggleDefaultMonospace(); }
	}

	replace Function is onDefaultWrapChanged(Boolean is next){
		if { next != model:defaultWrap } then { toggleDefaultWrap(); }
	}

	replace Function is onDefaultShowTreeChanged(Boolean is next){
		if { next != model:defaultShowFileTree } then { toggleDefaultShowFileTree(); }
	}

	replace Function is setUndoLimitFloat(Float is nextVal){
		setUndoLimit(nextVal: (nextVal + 0.5) as Int);
	}

	replace Function is selectPinned(Int is idx){
		selectedPinnedIdx: idx;
		local Boolean is canRem: idx >= 0 && idx < pinned:paths():length() && !pinned:isDefaultAt(index: idx);
		canRemoveSelectedPinned:emit(value: canRem);
	}

	replace Function is removeSelectedPinned(){
		if { selectedPinnedIdx >= 0 && selectedPinnedIdx < pinned:paths():length() } then {
			removePinned(index: selectedPinnedIdx);
		}
	}

	## Binds host callbacks used to apply settings changes to the main editor container.
	##
	## @param onThemeChange: Invoked with the updated [Theme] after preset or font-size changes.
	## @param onZoomChange: Invoked with the new zoom scale factor (e.g. `1.0` for 100%).
	## @param onDocTextDeltaChange: Invoked with the document font offset in points.
	## @param onPinnedChange: Invoked after pinned locations are added, removed, or reordered.
	## @param onDefaultsChange: Invoked when default monospace, wrap, or file-tree flags change.
	## @param onAddLocation: Invoked when the user requests browsing for a folder to pin.
	## @param getActiveDir: Provider returning the file tree's current root directory path.
	Function is bindHandlers(
		Function is onThemeChange,
		Function is onZoomChange,
		Function is onDocTextDeltaChange: local Function(Float is _d){},
		Function is onPinnedChange,
		Function is onDefaultsChange,
		Function is onAddLocation,
		Function of String is getActiveDir
	){
		themeChangeHandler: onThemeChange;
		zoomChangeHandler: onZoomChange;
		docDeltaHandler: onDocTextDeltaChange;
		pinnedChangeHandler: onPinnedChange;
		defaultsChangeHandler: onDefaultsChange;
		addLocationHandler: onAddLocation;
		activeDirProvider: getActiveDir;
	}

	## Resets bound host callbacks and listeners to release references on teardown.
	Function is unbindHandlers(){
		themeChangeHandler: local Function(ThemePreset is _preset, Float is _baseTextPt){};
		zoomChangeHandler: local Function(Float is _z){};
		docDeltaHandler: local Function(Float is _d){};
		pinnedChangeHandler: local Function(){};
		defaultsChangeHandler: local Function(Boolean is _mono, Boolean is _wrap, Boolean is _tree){};
		undoLimitChangeHandler: local Function(Int is _limit){};
		addLocationHandler: local Function(){};
		activeDirProvider: local Function of String(){ '' };
		viewRefreshListeners: Array();
		pendingApplies: Array();
	}

	## Registers a listener invoked whenever settings state changes so views can resync.
	##
	## @param onRefresh: Zero-arg callback run after state updates.
	Function is bindViewRefresh(Function is onRefresh){
		viewRefreshListeners:add(item: onRefresh);
	}

	local Function is notifyRefresh(){
		syncEmitters();
		viewRefreshListeners:each(action: local Function(Function is cb){ cb(); });
	}

	## Opens the Settings dialog and refreshes all bound category views.
	replace Function is openSettings(){
		pinned: fileStore:loadPinnedLocations();
		open:emit(value: true);
		notifyRefresh();
	}

	## Closes the Settings dialog.
	replace Function is closeSettings(){
		open:emit(value: false);
	}

	## Switches the active Settings category route if [routeName] is valid.
	##
	## @param routeName: Route identifier from [SpecEditStrings].
	Function is selectRoute(String is routeName){
		if { !SpecEditStrings:isValidSettingsRoute(routeName: routeName) } then { return; }
		selectedRoute:emit(value: routeName);
		notifyRefresh();
	}

	# Queue container-level updates (theme/zoom/persistence) so they run on the next
	# frame tick rather than mid-event-dispatch while a control is still handling input.
	local Function is enqueueApply(Function is work){
		pendingApplies:add(item: work);
	}

	## Runs at most one queued apply callback per frame tick.
	##
	## @return: `true` if a pending callback was executed, `false` when the queue is empty.
	Function of Boolean is stepPending(){
		if { pendingApplies:length() == 0 } then { return false; }
		local Function is work: pendingApplies:get(index: 0);
		pendingApplies:removeAt(index: 0);
		work();
		return true;
	}

	## Selects a theme [preset], persists it, and queues a container theme update.
	##
	## @param preset: Target [ThemePreset].
	Function is selectTheme(ThemePreset is preset){
		model:themePreset: preset;
		notifyRefresh();
		local Float is pt: model:baseTextPt;
		enqueueApply(work: local Function(){
			saveModel();
			local Function is cb: themeChangeHandler;
			cb(preset, pt);
		});
	}

	## Updates the editor document font-size offset (clamped to `[-6, 16]` pt).
	##
	## @param nextVal: Requested offset in points.
	replace Function is setDocTextDelta(Float is nextVal){
		local Float is next: nextVal;
		if { next < -6.0 } then { next: -6.0; }
		if { next > 16.0 } then { next: 16.0; }
		model:docTextDeltaPt: next;
		notifyRefresh();
		enqueueApply(work: local Function(){
			saveModel();
			local Function is cb: docDeltaHandler;
			cb(next);
		});
	}

	## Updates the base UI font size (clamped to `[8, 20]` pt) and refreshes the theme.
	##
	## @param nextVal: Requested base text size in points.
	replace Function is setBaseTextPt(Float is nextVal){
		local Float is next: nextVal;
		if { next < 8.0 } then { next: 8.0; }
		if { next > 20.0 } then { next: 20.0; }
		model:baseTextPt: next;
		notifyRefresh();
		local ThemePreset is preset: model:themePreset;
		enqueueApply(work: local Function(){
			saveModel();
			local Function is cb: themeChangeHandler;
			cb(preset, next);
		});
	}

	## Applies a supported UI zoom percentage (`70`, `100`, `115`, `130`).
	##
	## @param pct: Zoom percentage.
	Function is selectZoomPct(Int is pct){
		if { pct != 70 && pct != 100 && pct != 115 && pct != 130 } then { return; }
		model:uiZoomPct: pct;
		notifyRefresh();
		local Float is z: model:zoomFactor();
		enqueueApply(work: local Function(){
			saveModel();
			local Function is cb: zoomChangeHandler;
			cb(z);
		});
	}

	## Resets the document font-size offset to `0.0` pt.
	replace Function is resetDocTextDelta(){
		setDocTextDelta(nextVal: 0.0);
	}

	## Resets the base UI font size to `10.0` pt.
	replace Function is resetBaseTextPt(){
		setBaseTextPt(nextVal: 10.0);
	}

	## Resets the UI zoom percentage to `100%`.
	Function is resetZoomPct(){
		selectZoomPct(pct: 100);
	}

	## Restores all appearance settings (theme, font sizes, and zoom) to defaults.
	replace Function is resetAppearance(){
		model:themePreset: ThemePreset:LIGHT;
		model:docTextDeltaPt: 0.0;
		model:baseTextPt: 10.0;
		model:uiZoomPct: 100;
		notifyRefresh();
		enqueueApply(work: local Function(){
			saveModel();
			local Function is tcb: themeChangeHandler;
			tcb(ThemePreset:LIGHT, 10.0);
			local Function is dcb: docDeltaHandler;
			dcb(0.0);
			local Function is zcb: zoomChangeHandler;
			zcb(1.0);
		});
	}

	## Removes the user-pinned location at [index] and saves the updated list.
	##
	## @param index: Zero-based index in `pinned:paths`.
	Function is removePinned(Int is index){
		if { pinned:removeAt(index: index) } then {
			pinned:save();
			local Function is cb: pinnedChangeHandler;
			cb();
			notifyRefresh();
		}
	}

	## Moves a pinned location from [fromIdx] to [toIdx] and saves the updated order.
	##
	## @param fromIdx: Source index.
	## @param toIdx: Destination index.
	replace Function is movePinned(Int is fromIdx, Int is toIdx){
		if { pinned:move(fromIdx: fromIdx, toIdx: toIdx) } then {
			pinned:save();
			local Function is cb: pinnedChangeHandler;
			cb();
			notifyRefresh();
		}
	}

	## Pins a valid directory [path] if it is not already pinned.
	##
	## @param path: Directory path to pin.
	Function is pinPath(String is path){
		if { path == '' || !fileStore:isDir(path: path) } then { return; }
		local String is name: SpecEditStrings:baseName(path: path, fallback: path);
		if { pinned:add(name: name, path: path) } then {
			pinned:save();
			local Function is cb: pinnedChangeHandler;
			cb();
			notifyRefresh();
		}
	}

	## Triggers the host's folder-picker dialog to pin a new location.
	replace Function is requestAddLocation(){
		local Function is cb: addLocationHandler;
		cb();
	}

	## Pins the file tree's currently active directory.
	replace Function is pinCurrentDirectory(){
		local Function of String is dirFn: activeDirProvider;
		pinPath(path: dirFn());
	}

	local Function is commitInterfaceDefaults(){
		notifyRefresh();
		local Boolean is m: model:defaultMonospace;
		local Boolean is w: model:defaultWrap;
		local Boolean is t: model:defaultShowFileTree;
		enqueueApply(work: local Function(){
			saveModel();
			local Function is cb: defaultsChangeHandler;
			cb(m, w, t);
		});
	}

	## Toggles the default monospace setting for newly opened documents.
	Function is toggleDefaultMonospace(){
		model:defaultMonospace: !model:defaultMonospace;
		commitInterfaceDefaults();
	}

	## Toggles the default word-wrap setting for newly opened documents.
	Function is toggleDefaultWrap(){
		model:defaultWrap: !model:defaultWrap;
		commitInterfaceDefaults();
	}

	## Toggles whether the file tree sidebar is visible on startup.
	Function is toggleDefaultShowFileTree(){
		model:defaultShowFileTree: !model:defaultShowFileTree;
		commitInterfaceDefaults();
	}

	Function is bindUndoLimitHandler(Function is onUndoLimitChange){
		undoLimitChangeHandler: onUndoLimitChange;
	}

	Function is setUndoLimit(Int is nextVal){
		local Int is clamped: nextVal;
		if { clamped < SpecEditNumerics:UNDO_LIMIT_MIN } then { clamped: SpecEditNumerics:UNDO_LIMIT_MIN; }
		if { clamped > SpecEditNumerics:UNDO_LIMIT_MAX } then { clamped: SpecEditNumerics:UNDO_LIMIT_MAX; }
		if { clamped != model:undoLimit } then {
			model:undoLimit: clamped;
			notifyRefresh();
			enqueueApply(work: local Function(){
				saveModel();
				local Function is cb: undoLimitChangeHandler;
				cb(clamped);
			});
		}
	}

	replace Function is resetUndoLimit(){
		setUndoLimit(nextVal: SpecEditNumerics:UNDO_LIMIT_DEFAULT);
	}
}
