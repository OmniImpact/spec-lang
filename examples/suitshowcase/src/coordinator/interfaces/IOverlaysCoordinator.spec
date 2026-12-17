#! Package suitshowcase:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [OverlaysView].

Interface is IOverlaysCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter]
	];

	## Returns the reactive toast status text emitter.
	Function of TextEmitter is toastStatusText();

	## Returns the reactive popover status text emitter.
	Function of TextEmitter is popoverStatusText();

	## Handles toast dismiss callback.
	Function is onToastDismiss();

	## Records that an INFO toast was triggered.
	Function is onShowInfoToast();

	## Records that a SUCCESS toast was triggered.
	Function is onShowSuccessToast();

	## Records that a WARNING toast was triggered.
	Function is onShowWarningToast();

	## Records that an ERROR toast was triggered.
	Function is onShowErrorToast();

	## Handles Save action in the action toast.
	Function is onActionSave();

	## Handles Cancel action in the action toast.
	Function is onActionCancel();

	## Handles Dismiss action in the action toast.
	Function is onActionDismiss();

	## Handles Info Popover open-state changes.
	Function is onInfoPopoverChange(Boolean is open);

	## Handles Settings Popover open-state changes.
	Function is onSettingsPopoverChange(Boolean is open);

	## Handles Resizable Popover open-state changes.
	Function is onResizablePopoverChange(Boolean is open);
}
