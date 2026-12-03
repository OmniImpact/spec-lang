#! Package suitshape3d:view
#! Pure composable Suit2 MVVM View for SuitShape3D: MenuBar, expanding VulkanViewport cube, status Bar, and AboutDialog.

Class is Shape3DView{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, ThemePreset]],
		['base', 'suit', [SuitApp, SuitCanvas, InputEvent, Theme]],
		['base', 'suit', 'layout', [Node, Column, Rect, Constraints]],
		['base', 'scrap', [MenuBar, MenuEntry, MenuEntryKind, Bar, VulkanViewport]],
		['suitshape3d', 'view', AboutDialog],
		['suitshape3d', 'viewmodel', Shape3DViewModel]
	];

	## Builds and wires the [SuitApp] shell around [vm].
	Function of SuitApp is build(Shape3DViewModel is vm){
		local SuitApp is app: SuitApp(
			title: vm:model:appName,
			width: vm:windowWidth,
			height: vm:windowHeight,
			minWidth: 480,
			minHeight: 360,
			useVulkan: false
		);

		vm:onRedraw: { app:requestUiRedraw(); };
		vm:onQuit: { app:stop(); };

		local AboutDialog is aboutDlg: AboutDialog(vm: vm);
		app:addDialog(dlg: aboutDlg);
		vm:onAbout: { aboutDlg:requestOpen(); };

		local VulkanViewport is viewport: VulkanViewport(
			widthPt: 640.0,
			heightPt: 480.0,
			sphereInCube: false,
			speedMult: vm:speedMult,
			tooltip: 'Spinning Vulkan 3D cube'
		);

		# Top MenuBar: File -> Quit, Config -> Speed, View -> Theme, Help -> About
		local MenuEntry is speedSlow: MenuEntry(label: '0.5x', kind: MenuEntryKind:RADIO, checked: false);
		local MenuEntry is speedNormal: MenuEntry(label: '1.0x', kind: MenuEntryKind:RADIO, checked: true);
		local MenuEntry is speedFast: MenuEntry(label: '2.0x', kind: MenuEntryKind:RADIO, checked: false);
		local Function is applySpeed: local Function(Float is spd){
			vm:setSpeed(speed: spd);
			viewport:speedMult: spd;
			speedSlow:checked: (spd == 0.5);
			speedNormal:checked: (spd == 1.0);
			speedFast:checked: (spd == 2.0);
		};
		speedSlow:onSelect: { applySpeed(0.5); };
		speedNormal:onSelect: { applySpeed(1.0); };
		speedFast:onSelect: { applySpeed(2.0); };

		local MenuEntry is lightThemeItem: MenuEntry(label: 'Light', kind: MenuEntryKind:RADIO, checked: true, shortcut: 'Ctrl+L');
		local MenuEntry is darkThemeItem: MenuEntry(label: 'Dark', kind: MenuEntryKind:RADIO, checked: false, shortcut: 'Ctrl+D');
		lightThemeItem:onSelect: { vm:applyThemePreset(preset: ThemePreset:LIGHT); };
		darkThemeItem:onSelect: { vm:applyThemePreset(preset: ThemePreset:DARK); };

		local MenuBar is topBar: MenuBar(menus: Array([
			MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
				MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: { vm:requestQuit(); })
			])),
			MenuEntry(label: 'Config', shortcut: 'Alt+C', children: Array([
				MenuEntry(label: 'Rotation Speed', children: Array([speedSlow, speedNormal, speedFast]))
			])),
			MenuEntry(label: 'View', shortcut: 'Alt+V', children: Array([
				MenuEntry(label: 'Theme', children: Array([lightThemeItem, darkThemeItem]))
			])),
			MenuEntry(label: 'Help', shortcut: 'Alt+H', children: Array([
				MenuEntry(label: 'About', shortcut: 'Ctrl+A', onSelect: { vm:requestAbout(); })
			]))
		]));

		local Bar is bottomBar: Bar(
			leftText: vm:versionLabel(),
			rightText: vm:fpsText,
			drawTopBorder: true,
			drawBottomBorder: false
		);

		local Column is root: Column();
		root:addChildFlex(child: topBar, expand: false);
		root:addChildFlex(child: viewport, expand: true);
		root:addChildFlex(child: bottomBar, expand: false);
		root:applyTheme(theme: vm:theme);

		vm:onThemeChanged: local Function(Theme is t){
			root:applyTheme(theme: t);
			aboutDlg:applyTheme(theme: t);
		};

		app:setRoot(root: root);
		app:setMenuBar(menuBar: topBar);

		app:onInput: local Function(InputEvent is ev){
			if({ root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev) }, {
				vm:requestRedraw();
			});
		};

		local DrawContext is uiCtx: DrawContext(canvas: SuitCanvas:EMPTY);

		app:onRenderUi: local Function(SuitCanvas is canvas, Int is w, Int is h, Float is scale){
			topBar:viewportW: w;
			topBar:viewportH: h;
			bottomBar:rightText: vm:recordFrame(nowMs: monotonicMs());

			uiCtx:rebind(canvas: canvas);
			vm:theme:background:render(ctx: uiCtx, x: 0, y: 0, w: w, h: h, scaleFactor: scale);

			root:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
			root:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));

			vm:theme:panel:render(ctx: uiCtx, x: 0, y: 0, w: w, h: topBar:bounds:height, scaleFactor: scale);
			vm:theme:groove:render(ctx: uiCtx, x: 0, y: topBar:bounds:height - 1, w: w, h: 2, scaleFactor: scale);

			root:paint(ctx: uiCtx);
			root:paintOverlay(ctx: uiCtx);
		};

		return app;
	}
}
