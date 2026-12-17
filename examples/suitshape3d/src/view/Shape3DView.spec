#! Package suitshape3d:view
#! Pure composable Suit CIMV View for SuitShape3D bound reactively to [IShape3DCoordinator].

## Pure CIMV [SuitView] composing the Vulkan 3D viewport, menu bar, status bar, and About dialog.
Class of SuitView is Shape3DView{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, SignalBag]],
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
	local SuitApp is attachedApp: ();
	local SignalBag is bag: ();
	local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	local MenuBar is topBar: ();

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

	## Binds a radio [MenuEntry] checkmark reactively to a [BoolEmitter].
	local Function is bindMenuCheck(String is slot, MenuEntry is entry, BoolEmitter is emitter){
		bag:track(
			slot: slot,
			emitter: emitter,
			collector: emitter:collect(onEmit: local Function(Boolean is checked){
				entry:checked: checked;
				attachedApp:requestUiRedraw();
			})
		);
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

	## Attaches theme, lifecycle emitters, and coordinator hooks to [app].
	##
	## @param app: Host [SuitApp] instance.
	replace Function is onAttach(SuitApp is app){
		attachedApp: app;
		app:setTheme(theme: theme);
		app:onBeforeRenderUi: coord:onBeforeRenderUi;
		app:onAfterArrangeUi: drawMenuBarChrome;
		bag:track(
			slot: 'running',
			emitter: coord:running(),
			collector: coord:running():collect(onEmit: local Function(Boolean is isRunning){
				unless { isRunning } then {
					attachedApp:stop();
				}
			})
		);
		bag:track(
			slot: 'targetFps',
			emitter: coord:targetFps(),
			collector: coord:targetFps():collect(onEmit: local Function(Int is fps){
				attachedApp:setTargetFps(fps: fps);
				attachedApp:requestUiRedraw();
			})
		);
	}

	## Detaches reactive emitter subscriptions on view teardown.
	replace Function is onDestroy(){
		bag:clear();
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

		local MenuEntry is fps30: (label: '30', kind: MenuEntryKind:RADIO, onSelect: coord:setFps30);
		local MenuEntry is fps60: (label: '60', kind: MenuEntryKind:RADIO, onSelect: coord:setFps60);
		local MenuEntry is fpsUnlocked: (label: 'Unlocked', kind: MenuEntryKind:RADIO, onSelect: coord:setFpsUnlocked);

		local MenuEntry is speed50: (label: '0.5x', kind: MenuEntryKind:RADIO, onSelect: coord:setSpeed50);
		local MenuEntry is speed100: (label: '1.0x', kind: MenuEntryKind:RADIO, onSelect: coord:setSpeed100);
		local MenuEntry is speed200: (label: '2.0x', kind: MenuEntryKind:RADIO, onSelect: coord:setSpeed200);

		bindMenuCheck(slot: 'fps30', entry: fps30, emitter: coord:fps30Checked());
		bindMenuCheck(slot: 'fps60', entry: fps60, emitter: coord:fps60Checked());
		bindMenuCheck(slot: 'fpsUnlocked', entry: fpsUnlocked, emitter: coord:fpsUnlockedChecked());
		bindMenuCheck(slot: 'speed50', entry: speed50, emitter: coord:speed50Checked());
		bindMenuCheck(slot: 'speed100', entry: speed100, emitter: coord:speed100Checked());
		bindMenuCheck(slot: 'speed200', entry: speed200, emitter: coord:speed200Checked());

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
		attachedApp:setMenuBar(menuBar: topBar);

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
