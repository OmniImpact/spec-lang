#! Package specedit
#! Composition root for SpecEdit (wires Model -> Coordinator -> View -> SuitApp).

Class is SpecEdit{
	replace [String] is namespace: ['specedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'suit', SuitApp],
		['specedit', 'coordinator', EditorCoordinator],
		['specedit', 'view', EditorView],
		['specedit', 'util', [EditorIcon, EditorIcons, FileStoreAdapter, SettingsStoreAdapter, SpecEditNumerics, SpecEditStrings]]
	];

	replace Function is init(Map of String is args){
		local EditorCoordinator is coord: (
			files: Cli():parseOrExit():positionals(),
			fileStore: FileStoreAdapter(),
			settingsStore: SettingsStoreAdapter()
		);
		SuitApp(
			title: SpecEditStrings:APP_NAME,
			minWidth: SpecEditNumerics:WINDOW_MIN_WIDTH_PX,
			minHeight: SpecEditNumerics:WINDOW_MIN_HEIGHT_PX,
			screenWidthRatio: SpecEditNumerics:WINDOW_SCREEN_WIDTH_RATIO,
			screenHeightRatio: SpecEditNumerics:WINDOW_SCREEN_HEIGHT_RATIO,
			centerOnOpen: true,
			useVulkan: false,
			iconSvg: EditorIcons:get(icon: EditorIcon:APP_ICON),
			interceptClose: true,
			onCloseRequest: coord:requestWindowClose
		):setRootView(
			view: EditorView(coord: coord)
		):run();
	}
}
