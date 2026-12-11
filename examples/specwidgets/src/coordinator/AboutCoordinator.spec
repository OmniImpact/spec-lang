#! Package specwidgets:coordinator
#! Sub-coordinator driving the About dialog.

## Manages visibility of the About Spectacular Widgets dialog.
Class of IAboutCoordinator is AboutCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['specwidgets', 'coordinator', 'interfaces', IAboutCoordinator]
	];

	local BoolEmitter is openEm: (initial: false);

	replace Function of BoolEmitter is isOpen(){ return openEm; }

	replace Function is open(){
		openEm:emit(value: true);
	}

	replace Function is close(){
		openEm:emit(value: false);
	}
}
