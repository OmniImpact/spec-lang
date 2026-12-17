#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Overlays & Feedback (Toasts & Popovers) gallery page state.

Class of IOverlaysCoordinator is OverlaysCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['suitshowcase', 'coordinator', 'interfaces', IOverlaysCoordinator]
	];

	local TextEmitter is toastStatusEm: (initial: 'Click a button to trigger a live Toast banner.');
	local TextEmitter is popStatusEm: (initial: 'Popover state: closed');

	replace Function of TextEmitter is toastStatusText(){ return toastStatusEm; }
	replace Function of TextEmitter is popoverStatusText(){ return popStatusEm; }

	replace Function is onToastDismiss(){
		toastStatusEm:emit(value: 'Toast dismissed.');
	}

	replace Function is onShowInfoToast(){
		toastStatusEm:emit(value: 'Showing INFO toast');
	}

	replace Function is onShowSuccessToast(){
		toastStatusEm:emit(value: 'Showing SUCCESS toast');
	}

	replace Function is onShowWarningToast(){
		toastStatusEm:emit(value: 'Showing WARNING toast');
	}

	replace Function is onShowErrorToast(){
		toastStatusEm:emit(value: 'Showing ERROR toast');
	}

	replace Function is onActionSave(){
		toastStatusEm:emit(value: 'Action Toast: Saved!');
	}

	replace Function is onActionCancel(){
		toastStatusEm:emit(value: 'Action Toast: Cancelled');
	}

	replace Function is onActionDismiss(){
		toastStatusEm:emit(value: 'Action Toast: Dismissed');
	}

	replace Function is onInfoPopoverChange(Boolean is open){
		popStatusEm:emit(value: if({ open }, { 'Info Popover: open' }, { 'Info Popover: closed' }));
	}

	replace Function is onSettingsPopoverChange(Boolean is open){
		popStatusEm:emit(value: if({ open }, { 'Settings Popover: open' }, { 'Settings Popover: closed' }));
	}

	replace Function is onResizablePopoverChange(Boolean is open){
		popStatusEm:emit(value: if({ open }, { 'Resizable Popover: open' }, { 'Resizable Popover: closed' }));
	}
}
