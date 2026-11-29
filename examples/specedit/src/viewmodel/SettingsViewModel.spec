#! Package specedit:viewmodel
#! ViewModel for the SpecEdit Settings dialog (Appearance, Locations, Interface).

Class of BaseViewModel is SettingsViewModel{
	replace [String] is namespace: ['specedit', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'sys', Dir],
		['base', 'fabric', [Theme, ThemePreset]],
		['base', 'wardrobe', 'file', FilePinnedLocations],
		['specedit', 'model', SettingsModel]
	];

	SettingsModel is model: SettingsModel();
	FilePinnedLocations is pinned: FilePinnedLocations();
	BoolEmitter is open: BoolEmitter(initial: false);
	TextEmitter is selectedRoute: TextEmitter(initial: SpecEditStrings:SETTINGS_ROUTE_APPEARANCE);

	Function is themeChangeHandler: local Function(Theme is _t){};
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
	replace Function is init(){
		:model: SettingsModel();
		:model:load();
		:pinned: FilePinnedLocations();
		:pinned:load();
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
		Function is onDocTextDeltaChange,
		Function is onPinnedChange,
		Function is onDefaultsChange,
		Function is onAddLocation,
		Function of String is getActiveDir
	){
		:themeChangeHandler: onThemeChange;
		:zoomChangeHandler: onZoomChange;
		:docDeltaHandler: onDocTextDeltaChange;
		:pinnedChangeHandler: onPinnedChange;
		:defaultsChangeHandler: onDefaultsChange;
		:addLocationHandler: onAddLocation;
		:activeDirProvider: getActiveDir;
	}

	## Registers a listener invoked whenever settings state changes so views can resync.
	##
	## @param onRefresh: Zero-arg callback run after state updates.
	Function is bindViewRefresh(Function is onRefresh){
		viewRefreshListeners:add(item: onRefresh);
	}

	local Function is notifyRefresh(){
		viewRefreshListeners:each(action: local Function(Function is cb){ cb(); });
	}

	## Returns a [Theme] configured with the current preset and base UI font size.
	##
	## @return: Active [Theme] instance.
	Function of Theme is currentTheme(){
		return Theme:forPreset(preset: model:themePreset, baseTextPt: model:baseTextPt);
	}

	## Opens the Settings dialog and refreshes all bound category views.
	Function is openSettings(){
		pinned:load();
		open:emit(value: true);
		:notifyRefresh();
	}

	## Closes the Settings dialog.
	Function is closeSettings(){
		open:emit(value: false);
	}

	## Switches the active Settings category route if [routeName] is valid.
	##
	## @param routeName: Route identifier from [SpecEditStrings].
	Function is selectRoute(String is routeName){
		if({ !SpecEditStrings:isValidSettingsRoute(routeName: routeName) }, { return; });
		selectedRoute:emit(value: routeName);
		:notifyRefresh();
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
		if({ pendingApplies:length() == 0 }, { return false; });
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
		:notifyRefresh();
		local Theme is nextTheme: :currentTheme();
		:enqueueApply(work: local Function(){
			model:save();
			local Function is cb: themeChangeHandler;
			cb(nextTheme);
		});
	}

	## Updates the editor document font-size offset (clamped to `[-6, 16]` pt).
	##
	## @param nextVal: Requested offset in points.
	Function is setDocTextDelta(Float is nextVal){
		local Float is next: nextVal;
		if({ next < -6.0 }, { next: -6.0; });
		if({ next > 16.0 }, { next: 16.0; });
		model:docTextDeltaPt: next;
		:notifyRefresh();
		:enqueueApply(work: local Function(){
			model:save();
			local Function is cb: docDeltaHandler;
			cb(next);
		});
	}

	## Updates the base UI font size (clamped to `[8, 20]` pt) and refreshes the theme.
	##
	## @param nextVal: Requested base text size in points.
	Function is setBaseTextPt(Float is nextVal){
		local Float is next: nextVal;
		if({ next < Theme:MIN_BASE_TEXT_PT }, { next: Theme:MIN_BASE_TEXT_PT; });
		if({ next > Theme:MAX_BASE_TEXT_PT }, { next: Theme:MAX_BASE_TEXT_PT; });
		model:baseTextPt: next;
		:notifyRefresh();
		local Theme is nextTheme: :currentTheme();
		:enqueueApply(work: local Function(){
			model:save();
			local Function is cb: themeChangeHandler;
			cb(nextTheme);
		});
	}

	## Applies a supported UI zoom percentage (`70`, `100`, `115`, `130`).
	##
	## @param pct: Zoom percentage.
	Function is selectZoomPct(Int is pct){
		if({ pct != 70 && pct != 100 && pct != 115 && pct != 130 }, { return; });
		model:uiZoomPct: pct;
		:notifyRefresh();
		local Float is z: model:zoomFactor();
		:enqueueApply(work: local Function(){
			model:save();
			local Function is cb: zoomChangeHandler;
			cb(z);
		});
	}

	## Resets the document font-size offset to `0.0` pt.
	Function is resetDocTextDelta(){
		:setDocTextDelta(nextVal: 0.0);
	}

	## Resets the base UI font size to `10.0` pt.
	Function is resetBaseTextPt(){
		:setBaseTextPt(nextVal: Theme:DEFAULT_BASE_TEXT_PT);
	}

	## Resets the UI zoom percentage to `100%`.
	Function is resetZoomPct(){
		:selectZoomPct(pct: 100);
	}

	## Restores all appearance settings (theme, font sizes, and zoom) to defaults.
	Function is resetAppearance(){
		model:themePreset: ThemePreset:LIGHT;
		model:docTextDeltaPt: 0.0;
		model:baseTextPt: Theme:DEFAULT_BASE_TEXT_PT;
		model:uiZoomPct: 100;
		:notifyRefresh();
		local Theme is nextTheme: :currentTheme();
		:enqueueApply(work: local Function(){
			model:save();
			local Function is tcb: themeChangeHandler;
			tcb(nextTheme);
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
		if({ pinned:removeAt(index: index) }, {
			pinned:save();
			local Function is cb: pinnedChangeHandler;
			cb();
			:notifyRefresh();
		});
	}

	## Moves a pinned location from [fromIdx] to [toIdx] and saves the updated order.
	##
	## @param fromIdx: Source index.
	## @param toIdx: Destination index.
	Function is movePinned(Int is fromIdx, Int is toIdx){
		if({ pinned:move(fromIdx: fromIdx, toIdx: toIdx) }, {
			pinned:save();
			local Function is cb: pinnedChangeHandler;
			cb();
			:notifyRefresh();
		});
	}

	## Pins a valid directory [path] if it is not already pinned.
	##
	## @param path: Directory path to pin.
	Function is pinPath(String is path){
		if({ path == '' || !Dir():isDir(path: path) }, { return; });
		local String is name: SpecEditStrings:baseName(path: path, fallback: path);
		if({ pinned:add(name: name, path: path) }, {
			pinned:save();
			local Function is cb: pinnedChangeHandler;
			cb();
			:notifyRefresh();
		});
	}

	## Triggers the host's folder-picker dialog to pin a new location.
	Function is requestAddLocation(){
		local Function is cb: addLocationHandler;
		cb();
	}

	## Pins the file tree's currently active directory.
	Function is pinCurrentDirectory(){
		local Function of String is dirFn: activeDirProvider;
		:pinPath(path: dirFn());
	}

	local Function is commitInterfaceDefaults(){
		:notifyRefresh();
		local Boolean is m: model:defaultMonospace;
		local Boolean is w: model:defaultWrap;
		local Boolean is t: model:defaultShowFileTree;
		:enqueueApply(work: local Function(){
			model:save();
			local Function is cb: defaultsChangeHandler;
			cb(m, w, t);
		});
	}

	## Toggles the default monospace setting for newly opened documents.
	Function is toggleDefaultMonospace(){
		model:defaultMonospace: !model:defaultMonospace;
		:commitInterfaceDefaults();
	}

	## Toggles the default word-wrap setting for newly opened documents.
	Function is toggleDefaultWrap(){
		model:defaultWrap: !model:defaultWrap;
		:commitInterfaceDefaults();
	}

	## Toggles whether the file tree sidebar is visible on startup.
	Function is toggleDefaultShowFileTree(){
		model:defaultShowFileTree: !model:defaultShowFileTree;
		:commitInterfaceDefaults();
	}

	Function is bindUndoLimitHandler(Function is onUndoLimitChange){
		:undoLimitChangeHandler: onUndoLimitChange;
	}

	Function is setUndoLimit(Int is nextVal){
		local Int is clamped: nextVal;
		if({ clamped < SpecEditNumerics:UNDO_LIMIT_MIN }, { clamped: SpecEditNumerics:UNDO_LIMIT_MIN; });
		if({ clamped > SpecEditNumerics:UNDO_LIMIT_MAX }, { clamped: SpecEditNumerics:UNDO_LIMIT_MAX; });
		if({ clamped != model:undoLimit }, {
			model:undoLimit: clamped;
			:notifyRefresh();
			:enqueueApply(work: local Function(){
				model:save();
				local Function is cb: undoLimitChangeHandler;
				cb(clamped);
			});
		});
	}

	Function is resetUndoLimit(){
		:setUndoLimit(nextVal: SpecEditNumerics:UNDO_LIMIT_DEFAULT);
	}
}