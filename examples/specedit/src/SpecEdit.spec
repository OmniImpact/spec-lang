#! Package specedit
#! Composition root for SpecEdit (wires Model -> Coordinator -> View -> SuitApp).

Class is SpecEdit{
	replace [String] is namespace: ['specedit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'suit', [InputEvent, SuitApp]],
		['specedit', 'coordinator', EditorCoordinator],
		['specedit', 'view', EditorView],
		['specedit', 'util', [EditorHostAdapter, EditorIcon, EditorIcons, FileStoreAdapter, SettingsStoreAdapter, SpecEditNumerics, SpecEditStrings]]
	];

	replace Function is init(Map of String is args){
		local EditorCoordinator is coord: (
			files: Cli():parseOrExit():positionals(),
			fileStore: FileStoreAdapter(),
			settingsStore: SettingsStoreAdapter()
		);
		local SuitApp is app: (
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
		);
		app:onBeforeRenderUi: coord:onAppBeforeRender;
		local EditorView is view: (coord: coord);
		app:setTheme(theme: EditorHostAdapter:buildTheme(
			preset: coord:initialThemePreset(),
			baseTextPt: coord:initialBaseTextPt(),
			uiScaleFactor: coord:initialZoomFactor()
		));
		app:setRootView(view: view);
		app:setMenuBar(menuBar: view:getMenuBar());
		local EditorHostAdapter is host: (
			app: app,
			root: view:getRootNode(),
			editorBody: view:getEditorBody(),
			fileTree: view:getFileTree(),
			ctxMenu: view:getContextMenu(),
			menuController: view:getMenuController(),
			onKeyInput: coord:onKeyInput,
			onInputHandled: coord:onInputHandled
		);
		app:onInput: host:handleAppInput;
		coord:bindHost(host: host);
		app:run();
		coord:destroy();
		host:destroy();
		app:onCloseRequest: local Function of Boolean(){ true };
		app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _s){};
		app:onInput: local Function(InputEvent is _ev){};
	}
}
