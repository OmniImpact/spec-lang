#! Package specedit:coordinator
#! Sub-Coordinator owning external disk-change conflict banner, read-only lock, and alert confirmation state.

Class of BaseCoordinator, IConflictCoordinator is ConflictCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', IConflictCoordinator],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'model', EditorModel]
	];

	BoolEmitter is readOnlyMode: (initial: false);
	BoolEmitter is bannerOpen: (initial: false);
	TextEmitter is bannerMessage: (initial: '');
	BoolEmitter is alertOpen: (initial: false);
	TextEmitter is alertTitle: (initial: '');
	TextEmitter is alertMessage: (initial: '');
	TextEmitter is alertConfirmLabel: (initial: SpecEditStrings:CONFLICT_OK);
	BoolEmitter is alertShowCancel: (initial: false);
	Function is pendingAlertConfirm: local Function(){};
	Function is reloadAction: local Function(){};
	Function is overwriteAction: local Function(){};
	Function is openNewAction: local Function(){};
	Int is lastFileMonitorMs: 0;

	replace Function of BoolEmitter is getReadOnlyMode(){ readOnlyMode }
	replace Function of BoolEmitter is getBannerOpen(){ bannerOpen }
	replace Function of TextEmitter is getBannerMessage(){ bannerMessage }
	replace Function of BoolEmitter is getAlertOpen(){ alertOpen }
	replace Function of TextEmitter is getAlertTitle(){ alertTitle }
	replace Function of TextEmitter is getAlertMessage(){ alertMessage }
	replace Function of TextEmitter is getAlertConfirmLabel(){ alertConfirmLabel }
	replace Function of BoolEmitter is getAlertShowCancel(){ alertShowCancel }

	## Syncs read-only and conflict-banner emitters to match [doc] when switching tabs.
	##
	## @param doc: Newly activated [EditorModel].
	Function is syncForDocument(EditorModel is doc){
		readOnlyMode:emit(value: doc:readOnly);
		if { doc:conflictPending } then {
			bannerMessage:emit(value: SpecEditStrings:CONFLICT_BANNER_PREFIX . doc:documentName . SpecEditStrings:CONFLICT_BANNER_SUFFIX);
			bannerOpen:emit(value: true);
		} else {
			bannerOpen:emit(value: false);
		}
	}

	## Clears read-only and conflict-banner state when no document is active.
	Function is clear(){
		readOnlyMode:emit(value: false);
		bannerOpen:emit(value: false);
	}

	## Locks [doc] read-only and displays the top disk-conflict banner.
	##
	## @param doc: Active [EditorModel] whose file changed on disk.
	Function is triggerConflict(EditorModel is doc){
		# Keep conflict state on the EditorModel itself so switching tabs preserves
		# per-document read-only locks and re-shows the banner when returning to that tab.
		doc:conflictPending: true;
		doc:readOnly: true;
		readOnlyMode:emit(value: true);
		bannerMessage:emit(value: SpecEditStrings:CONFLICT_BANNER_PREFIX . doc:documentName . SpecEditStrings:CONFLICT_BANNER_SUFFIX);
		bannerOpen:emit(value: true);
	}

	## Returns `true` when the file-monitoring interval has elapsed since the last poll.
	##
	## @param nowMs: Current monotonic clock in milliseconds.
	## @return: Whether a disk-change check should run on this tick.
	Function of Boolean is shouldPollMonitor(Int is nowMs){
		if { nowMs - lastFileMonitorMs < SpecEditNumerics:FILE_MONITOR_INTERVAL_MS } then { return false; }
		lastFileMonitorMs: nowMs;
		return true;
	}

	## Opens a confirmation alert dialog before reloading [docName] from disk.
	##
	## @param docName: Active document display name.
	## @param onConfirm: Callback executed if the user confirms Reload.
	Function is requestReloadConfirm(String is docName, Function is onConfirm){
		alertTitle:emit(value: SpecEditStrings:CONFLICT_RELOAD_TITLE);
		alertMessage:emit(value: SpecEditStrings:CONFLICT_RELOAD_MSG_PREFIX . docName . SpecEditStrings:CONFLICT_RELOAD_MSG_SUFFIX);
		alertConfirmLabel:emit(value: SpecEditStrings:CONFLICT_RELOAD_CONFIRM);
		alertShowCancel:emit(value: true);
		pendingAlertConfirm: onConfirm;
		alertOpen:emit(value: true);
	}

	## Opens a confirmation alert dialog before overwriting [docName] on disk.
	##
	## @param docName: Active document display name.
	## @param onConfirm: Callback executed if the user confirms Overwrite.
	Function is requestOverwriteConfirm(String is docName, Function is onConfirm){
		alertTitle:emit(value: SpecEditStrings:CONFLICT_OVERWRITE_TITLE);
		alertMessage:emit(value: SpecEditStrings:CONFLICT_OVERWRITE_MSG_PREFIX . docName . SpecEditStrings:CONFLICT_OVERWRITE_MSG_SUFFIX);
		alertConfirmLabel:emit(value: SpecEditStrings:CONFLICT_OVERWRITE_CONFIRM);
		alertShowCancel:emit(value: true);
		pendingAlertConfirm: onConfirm;
		alertOpen:emit(value: true);
	}

	## Shows an informational notice that [docName]'s changes were copied to a background tab.
	##
	## @param docName: Original document display name.
	Function is showBackgroundCopyNotice(String is docName){
		alertTitle:emit(value: SpecEditStrings:CONFLICT_OPEN_NEW_TITLE);
		alertMessage:emit(value: SpecEditStrings:CONFLICT_OPEN_NEW_MSG_PREFIX . docName . SpecEditStrings:CONFLICT_OPEN_NEW_MSG_SUFFIX);
		alertConfirmLabel:emit(value: SpecEditStrings:CONFLICT_OK);
		alertShowCancel:emit(value: false);
		pendingAlertConfirm: local Function(){};
		alertOpen:emit(value: true);
	}

	## Opens a confirmation alert dialog before closing unsaved document(s).
	##
	## @param message: Warning message naming the unsaved file(s).
	## @param onConfirm: Callback executed if the user confirms closing without saving.
	Function is requestUnsavedCloseConfirm(String is message, Function is onConfirm){
		alertTitle:emit(value: SpecEditStrings:UNSAVED_CLOSE_TITLE);
		alertMessage:emit(value: message);
		alertConfirmLabel:emit(value: SpecEditStrings:UNSAVED_CLOSE_CONFIRM);
		alertShowCancel:emit(value: true);
		pendingAlertConfirm: onConfirm;
		alertOpen:emit(value: true);
	}

	## Binds banner action handlers invoked by [ConflictBannerView].
	Function is bindBannerActions(Function is onReload, Function is onOverwrite, Function is onOpenNew){
		reloadAction: onReload;
		overwriteAction: onOverwrite;
		openNewAction: onOpenNew;
	}

	## Requests reload confirmation from the conflict banner.
	replace Function is requestReload(){
		local Function is fn: reloadAction;
		fn();
	}

	## Requests overwrite confirmation from the conflict banner.
	replace Function is requestOverwrite(){
		local Function is fn: overwriteAction;
		fn();
	}

	## Copies conflicted edits into a new tab and reloads from disk.
	replace Function is openAsNewTab(){
		local Function is fn: openNewAction;
		fn();
	}

	## Executes the pending confirmation callback and closes the alert dialog.
	replace Function is confirmAlert(){
		alertOpen:emit(value: false);
		# Clear pendingAlertConfirm before invoking so re-entrant dialogs cannot double-fire.
		local Function is fn: pendingAlertConfirm;
		pendingAlertConfirm: local Function(){};
		fn();
	}

	## Dismisses the alert dialog without running the pending callback.
	replace Function is dismissAlert(){
		alertOpen:emit(value: false);
		pendingAlertConfirm: local Function(){};
	}
}
