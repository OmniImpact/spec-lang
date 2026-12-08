#! Package specedit
#! Composition root for SpecEdit (wires Model -> ViewModel -> View -> SuitApp).

Class is SpecEdit{
	replace [String] is namespace: ['specedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'suit', SuitApp],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'view', EditorView],
		['specedit', 'util', [EditorIcons, SpecEditStrings]]
	];

	replace Function is init(Map of String is args){
		local EditorIcons is icons: ();
		local EditorViewModel is vm: (
			files: Cli():parseOrExit():positionals()
		);
		SuitApp(
			title: SpecEditStrings:APP_NAME,
			minWidth: 500,
			minHeight: 300,
			screenWidthRatio: 0.80,
			screenHeightRatio: 0.90,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: icons:appIcon,
			interceptClose: true,
			onCloseRequest: local Function of Boolean(){ return vm:requestWindowClose(); }
		):setRootView(
			view: EditorView(vm: vm, icons: icons)
		):run();
	}
}
