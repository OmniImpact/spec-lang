#! Package specdraw:coordinator
#! Sub-coordinator managing the About dialog state.

## Drives [IAboutCoordinator] for [AboutDialogView].
Class of IAboutCoordinator is AboutCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['specdraw', 'coordinator', 'interfaces', IAboutCoordinator]
	];

	local BoolEmitter is openEm: (initial: false);

	replace Function of BoolEmitter is isOpen(){
		return openEm;
	}

	replace Function is open(){
		openEm:emit(value: true);
	}

	replace Function is close(){
		openEm:emit(value: false);
	}
}
