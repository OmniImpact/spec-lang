#! Package specedit:coordinator:interfaces
#! Interface contract driving [ConflictBannerView] and [ConflictAlertDialogView].

Interface is IConflictCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	## Reactive read-only lock, banner, and confirmation alert emitters.
	Function of BoolEmitter is getReadOnlyMode();
	Function of BoolEmitter is getBannerOpen();
	Function of TextEmitter is getBannerMessage();
	Function of BoolEmitter is getAlertOpen();
	Function of TextEmitter is getAlertTitle();
	Function of TextEmitter is getAlertMessage();
	Function of TextEmitter is getAlertConfirmLabel();
	Function of BoolEmitter is getAlertShowCancel();

	## Alert confirmation intents.
	Function is confirmAlert();
	Function is dismissAlert();

	## Conflict resolution intents triggered from [ConflictBannerView].
	Function is requestReload();
	Function is requestOverwrite();
	Function is openAsNewTab();
}
