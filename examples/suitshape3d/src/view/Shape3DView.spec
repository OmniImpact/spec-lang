#! Package suitshape3d:view
#! Pure composable Suit2 MVVM View for SuitShape3D bound reactively to [Shape3DViewModel].

Class is Shape3DView{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, ThemePreset]],
		['base', 'suit', [SuitApp, SuitCanvas, InputEvent, Theme]],
		['base', 'suit', 'layout', [Column, Rect, Constraints]],
		['base', 'scrap', [MenuBar, MenuEntry, MenuEntryKind, Bar, VulkanViewport]],
		['suitshape3d', 'view', AboutDialog],
		['suitshape3d', 'viewmodel', Shape3DViewModel]
	];

	## Builds and binds the [SuitApp] shell to [vm].
	Function of SuitApp is build(Shape3DViewModel is vm){
		local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
		local SuitApp is app: SuitApp(
			title: vm:model:appName,
			width: vm:windowWidth,
			height: vm:windowHeight,
			minWidth: 480,
			minHeight: 360
		);

		local VulkanViewport is viewport: VulkanViewport(
			widthPt: 640.0,
			heightPt: 480.0,
			speedMult: (vm:speedPercent:current() as Float) / 100.0,
			tooltip: 'Spinning Vulkan 3D cube'
		);

		local MenuEntry is speed50: MenuEntry(label: '0.5x', kind: MenuEntryKind:RADIO, checked: false, onSelect: { vm:setSpeedPercent(pct: 50); });
		local MenuEntry is speed100: MenuEntry(label: '1.0x', kind: MenuEntryKind:RADIO, checked: true, onSelect: { vm:setSpeedPercent(pct: 100); });
		local MenuEntry is speed200: MenuEntry(label: '2.0x', kind: MenuEntryKind:RADIO, checked: false, onSelect: { vm:setSpeedPercent(pct: 200); });

		local MenuBar is topBar: MenuBar(menus: Array([
			MenuEntry(label: 'File', shortcut: 'Alt+F', children: Array([
				MenuEntry(label: 'Quit', shortcut: 'Ctrl+Q', onSelect: { vm:requestQuit(); })
			])),
			MenuEntry(label: 'Config', shortcut: 'Alt+C', children: Array([
				MenuEntry(label: 'Rotation Speed', children: Array([speed50, speed100, speed200]))
			])),
			MenuEntry(label: 'Help', shortcut: 'Alt+H', children: Array([
				MenuEntry(label: 'About', shortcut: 'Ctrl+A', onSelect: { vm:requestAbout(); })
			]))
		]));

		local Bar is bottomBar: Bar(
			leftText: vm:versionLabel(),
			rightText: vm:fpsText:current(),
			drawTopBorder: true,
			drawBottomBorder: false
		);

		# Reactive bindings from ViewModel Emitters -> View widgets
		vm:running:collect(onEmit: local Function(Boolean is active){
			if({ !active }, { app:stop(); });
		});
		vm:speedPercent:collect(onEmit: local Function(Int is pct){
			viewport:speedMult: (pct as Float) / 100.0;
			speed50:checked: (pct == 50);
			speed100:checked: (pct == 100);
			speed200:checked: (pct == 200);
			app:requestUiRedraw();
		});
		vm:fpsText:collect(onEmit: local Function(String is next){
			bottomBar:rightText: next;
		});

		local Column is root: Column();
		root:addChildFlex(child: topBar, expand: false);
		root:addChildFlex(child: viewport, expand: true);
		root:addChildFlex(child: bottomBar, expand: false);
		root:applyTheme(theme: theme);

		app:setRoot(root: root);
		app:setMenuBar(menuBar: topBar);
		app:addDialog(dlg: AboutDialog:build(vm: vm, theme: theme));

		app:onInput: local Function(InputEvent is ev){
			if({ root:onOverlayEvent(ev: ev) || root:onEvent(ev: ev) }, {
				app:requestUiRedraw();
			});
		};

		local DrawContext is uiCtx: DrawContext(canvas: SuitCanvas:EMPTY);
		app:onRenderUi: local Function(SuitCanvas is canvas, Int is w, Int is h, Float is scale){
			topBar:viewportW: w;
			topBar:viewportH: h;
			vm:recordFrame(nowMs: monotonicMs());

			uiCtx:rebind(canvas: canvas);
			theme:background:render(ctx: uiCtx, x: 0, y: 0, w: w, h: h, scaleFactor: scale);
			root:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
			root:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));
			theme:panel:render(ctx: uiCtx, x: 0, y: 0, w: w, h: topBar:bounds:height, scaleFactor: scale);
			theme:groove:render(ctx: uiCtx, x: 0, y: topBar:bounds:height - 1, w: w, h: 2, scaleFactor: scale);
			root:paint(ctx: uiCtx);
			root:paintOverlay(ctx: uiCtx);
		};

		return app;
	}
}
