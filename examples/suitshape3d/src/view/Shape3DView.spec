#! Package suitshape3d:view
#! Pure composable Suit CIMV View for SuitShape3D bound reactively to [IShape3DCoordinator].

## Pure CIMV [SuitView] composing the Vulkan 3D viewport, menu bar, status bar, and About dialog.
Class of SuitView is Shape3DView{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, ThemePreset]],
		['base', 'suit', [SuitApp, Theme, ISuitDialog]],
		['base', 'stitch', SuitView],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['suitshape3d', 'coordinator', 'interfaces', IShape3DCoordinator],
		['suitshape3d', 'util', Shape3DConstants],
		['suitshape3d', 'view', AboutDialog]
	];

	IShape3DCoordinator is coord;
	local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	local MenuBar is topBar: ();
	local MenuEntry is fps30: (label: '30', kind: MenuEntryKind:RADIO, checked: false);
	local MenuEntry is fps60: (label: '60', kind: MenuEntryKind:RADIO, checked: true);
	local MenuEntry is fpsUnlocked: (label: 'Unlocked', kind: MenuEntryKind:RADIO, checked: false);
	local MenuEntry is speed50: (label: '0.5x', kind: MenuEntryKind:RADIO, checked: false);
	local MenuEntry is speed100: (label: '1.0x', kind: MenuEntryKind:RADIO, checked: true);
	local MenuEntry is speed200: (label: '2.0x', kind: MenuEntryKind:RADIO, checked: false);

	## Initializes the view with its hoisted [IShape3DCoordinator] interface.
	##
	## @param coord: Scene coordinator contract.
	replace Function is init(IShape3DCoordinator is coord){
		:coord: coord;
	}

	## Returns the view's modal dialogs.
	##
	## @return: Array containing the About [ISuitDialog].
	replace Function of Array of ISuitDialog is dialogs(){
		Array([
			AboutDialog:build(coord: coord, theme: theme) as ISuitDialog
		])
	}

	## Synchronizes radio-menu checkmarks from [coord].
	local Function is syncMenuChecks(){
		fps30:checked: coord:isFps30();
		fps60:checked: coord:isFps60();
		fpsUnlocked:checked: coord:isFpsUnlocked();
		speed50:checked: coord:isSpeed50();
		speed100:checked: coord:isSpeed100();
		speed200:checked: coord:isSpeed200();
	}

	## Draws the top menu bar background and groove chrome after layout arrangement.
	##
	## @param ctx: Active [DrawContext].
	## @param width: Window width in pixels.
	## @param height: Window height in pixels.
	## @param scale: Display scale factor.
	local Function is drawMenuBarChrome(DrawContext is ctx, Int is width, Int is height, Float is scale){
		theme:panel:render(ctx: ctx, x: 0, y: 0, w: width, h: topBar:bounds:height, scaleFactor: scale);
		theme:groove:render(ctx: ctx, x: 0, y: topBar:bounds:height - 1, w: width, h: 2, scaleFactor: scale);
	}

	## Attaches theme, menu bar, and coordinator callbacks to [app].
	##
	## @param app: Host [SuitApp] instance.
	replace Function is onAttach(SuitApp is app){
		app:setTheme(theme: theme);
		app:setMenuBar(menuBar: topBar);
		app:onBeforeRenderUi: coord:onBeforeRenderUi;
		app:onAfterArrangeUi: drawMenuBarChrome;
		coord:bindViewCallbacks(
			onStop: app:stop,
			onTargetFps: app:setTargetFps,
			onRedraw: app:requestUiRedraw,
			onMenuStateChanged: syncMenuChecks
		);
	}

	## Builds the pure declarative [Node] tree for SuitShape3D.
	##
	## @return: Root [Node] tree.
	replace Function of Node is onCreate(){
		local VulkanViewport is viewport: (
			widthPt: Shape3DConstants:VIEWPORT_WIDTH_PT,
			heightPt: Shape3DConstants:VIEWPORT_HEIGHT_PT,
			speedMult: coord:speedMult(),
			tooltip: Shape3DConstants:VIEWPORT_TOOLTIP
		);

		fps30: MenuEntry(label: '30', kind: MenuEntryKind:RADIO, checked: coord:isFps30(), onSelect: coord:setFps30);
		fps60: MenuEntry(label: '60', kind: MenuEntryKind:RADIO, checked: coord:isFps60(), onSelect: coord:setFps60);
		fpsUnlocked: MenuEntry(label: 'Unlocked', kind: MenuEntryKind:RADIO, checked: coord:isFpsUnlocked(), onSelect: coord:setFpsUnlocked);

		speed50: MenuEntry(label: '0.5x', kind: MenuEntryKind:RADIO, checked: coord:isSpeed50(), onSelect: coord:setSpeed50);
		speed100: MenuEntry(label: '1.0x', kind: MenuEntryKind:RADIO, checked: coord:isSpeed100(), onSelect: coord:setSpeed100);
		speed200: MenuEntry(label: '2.0x', kind: MenuEntryKind:RADIO, checked: coord:isSpeed200(), onSelect: coord:setSpeed200);

		topBar: MenuBar(menus: Array([
			MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
				MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: coord:requestQuit)
			])),
			MenuEntry(label: 'Config', shortcut: 'Alt+C', children: Array([
				MenuEntry(label: 'Framerate', children: Array([fps30, fps60, fpsUnlocked])),
				MenuEntry(label: 'Rotation Speed', children: Array([speed50, speed100, speed200]))
			])),
			MenuEntry(label: 'Help', shortcut: 'Alt+H', children: Array([
				MenuEntry(label: 'About', shortcut: 'Ctrl+A', onSelect: coord:requestAbout)
			]))
		]));

		local Bar is bottomBar: (
			leftText: coord:versionLabel(),
			rightText: coord:fpsText(),
			drawTopBorder: true,
			drawBottomBorder: false
		);

		local Column is root: (
			flexFlags: Array([false, true, false]),
			children: Array([topBar, viewport, bottomBar])
		);
		root:applyTheme(theme: theme);
		return root;
	}
}
