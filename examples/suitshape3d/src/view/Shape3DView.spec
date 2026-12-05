#! Package suitshape3d:view
#! Pure composable Suit2 MVVM View for SuitShape3D bound reactively to [Shape3DViewModel].

Class of SuitView is Shape3DView{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, ThemePreset]],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'stitch', SuitView],
		['base', 'scrap', [MenuEntry, MenuEntryKind]],
		['suitshape3d', 'view', AboutDialog],
		['suitshape3d', 'viewmodel', Shape3DViewModel]
	];

	local Shape3DViewModel is vm: Shape3DViewModel();
	local SuitApp is app: SuitApp();
	local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	local MenuBar is topBar: MenuBar();

	replace Function of Node is onCreate(){
		local Shape3DViewModel is vm: :vm;
		local SuitApp is app: :app;

		local VulkanViewport is viewport: VulkanViewport(
			widthPt: 640.0,
			heightPt: 480.0,
			speedMult: vm:speedMult,
			tooltip: 'Spinning Vulkan 3D cube'
		);

		local MenuEntry is fps30: MenuEntry(label: '30', kind: MenuEntryKind:RADIO, checked: false, onSelect: { vm:setTargetFps(fps: 30); });
		local MenuEntry is fps60: MenuEntry(label: '60', kind: MenuEntryKind:RADIO, checked: true, onSelect: { vm:setTargetFps(fps: 60); });
		local MenuEntry is fpsUnlocked: MenuEntry(label: 'Unlocked', kind: MenuEntryKind:RADIO, checked: false, onSelect: { vm:setTargetFps(fps: 0); });

		local MenuEntry is speed50: MenuEntry(label: '0.5x', kind: MenuEntryKind:RADIO, checked: false, onSelect: { vm:setSpeedPercent(pct: 50); });
		local MenuEntry is speed100: MenuEntry(label: '1.0x', kind: MenuEntryKind:RADIO, checked: true, onSelect: { vm:setSpeedPercent(pct: 100); });
		local MenuEntry is speed200: MenuEntry(label: '2.0x', kind: MenuEntryKind:RADIO, checked: false, onSelect: { vm:setSpeedPercent(pct: 200); });

		:topBar: MenuBar(menus: Array([
			MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
				MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: { vm:requestQuit(); })
			])),
			MenuEntry(label: 'Config', shortcut: 'Alt+C', children: Array([
				MenuEntry(label: 'Framerate', children: Array([fps30, fps60, fpsUnlocked])),
				MenuEntry(label: 'Rotation Speed', children: Array([speed50, speed100, speed200]))
			])),
			MenuEntry(label: 'Help', shortcut: 'Alt+H', children: Array([
				MenuEntry(label: 'About', shortcut: 'Ctrl+A', onSelect: { vm:requestAbout(); })
			]))
		]));

		local Bar is bottomBar: Bar(
			leftText: vm:versionLabel(),
			drawTopBorder: true,
			drawBottomBorder: false
		):bindRightText(emitter: vm:fpsText);

		# Reactive bindings from ViewModel Emitters -> SuitApp / MenuEntry state
		vm:running:collect(onEmit: local Function(Boolean is active){
			if({ !active }, { app:stop(); });
		});
		vm:targetFps:collect(onEmit: local Function(Int is fps){
			app:setTargetFps(fps: fps);
			fps30:checked: (fps == 30);
			fps60:checked: (fps == 60);
			fpsUnlocked:checked: (fps == 0);
			app:requestUiRedraw();
		});
		vm:speedPercent:collect(onEmit: local Function(Int is pct){
			speed50:checked: (pct == 50);
			speed100:checked: (pct == 100);
			speed200:checked: (pct == 200);
			app:requestUiRedraw();
		});

		local Column is root: Column(
			flexFlags: Array([false, true, false]),
			children: Array([:topBar, viewport, bottomBar])
		);
		root:applyTheme(theme: :theme);
		return root;
	}

	## Builds and binds the [SuitApp] shell to [vm].
	Function of SuitApp is build(Shape3DViewModel is vm){
		:vm: vm;
		:theme: Theme:forPreset(preset: ThemePreset:LIGHT);
		:app: SuitApp(
			title: vm:model:appName,
			width: vm:windowWidth,
			height: vm:windowHeight,
			minWidth: 480,
			minHeight: 360,
			targetFps: vm:targetFps:current()
		);

		:app:setRootView(view: :);
		:app:setTheme(theme: :theme);
		:app:setMenuBar(menuBar: :topBar);
		:app:addDialog(dlg: AboutDialog:build(vm: vm, theme: :theme));

		local Theme is theme: :theme;
		local MenuBar is topBar: :topBar;
		:app:onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){
			vm:recordFrame(nowMs: monotonicMs());
		};
		:app:onAfterArrangeUi: local Function(DrawContext is ctx, Int is w, Int is _h, Float is scale){
			theme:panel:render(ctx: ctx, x: 0, y: 0, w: w, h: topBar:bounds:height, scaleFactor: scale);
			theme:groove:render(ctx: ctx, x: 0, y: topBar:bounds:height - 1, w: w, h: 2, scaleFactor: scale);
		};

		return :app;
	}
}
