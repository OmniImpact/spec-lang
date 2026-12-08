#! Package specedit
#! Composition root for SpecEdit (wires Model -> ViewModel -> View -> SuitApp).

Class is SpecEdit{
	replace [String] is namespace: ['specedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'suit', SuitApp],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'view', EditorView],
		['specedit', 'util', [EditorIcon, EditorIcons, SpecEditNumerics, SpecEditStrings]]
	];

	replace Function is init(Map of String is args){
		local EditorIcons is icons: ();
		local EditorViewModel is vm: (
			files: Cli():parseOrExit():positionals()
		);
		SuitApp(
			title: SpecEditStrings:APP_NAME,
			minWidth: SpecEditNumerics:WINDOW_MIN_WIDTH_PX,
			minHeight: SpecEditNumerics:WINDOW_MIN_HEIGHT_PX,
			screenWidthRatio: SpecEditNumerics:WINDOW_SCREEN_WIDTH_RATIO,
			screenHeightRatio: SpecEditNumerics:WINDOW_SCREEN_HEIGHT_RATIO,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: icons:get(icon: EditorIcon:APP_ICON),
			interceptClose: true,
			onCloseRequest: local Function of Boolean(){ return vm:requestWindowClose(); }
		):setRootView(
			view: EditorView(vm: vm, icons: icons)
		):run();
	}
}
