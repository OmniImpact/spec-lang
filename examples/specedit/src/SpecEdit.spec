#! Package specedit
#! Composition root for SpecEdit (wires Model -> ViewModel -> View -> SuitApp).

Class is SpecEdit{
	replace [String] is namespace: ['specedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'suit', SuitApp],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'view', EditorView]
	];

	replace Function is init(Map of String is args){
		local EditorViewModel is vm: (
			files: Cli():parseOrExit():positionals()
		);
		SuitApp(
			title: vm:title:current(),
			width: 1024,
			height: 680,
			minWidth: 640,
			minHeight: 420,
			screenWidthRatio: 0.80,
			screenHeightRatio: 0.90,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: vm:icons:appIcon,
			interceptClose: true,
			onCloseRequest: local Function of Boolean(){ return vm:requestWindowClose(); }
		):setRootView(
			view: EditorView(vm: vm)
		):run();
	}
}
