#! Package suithelloworld:view
#! Pure composable Suit2 MVVM View for SuitHelloWorld bound reactively to [ClickCounterViewModel].

Class is ClickCounterView{
	replace [String] is namespace: ['suithelloworld', 'view'];

	merge [[String]] is using: [
		['base', 'sys', [Bundle, as File()]],
		['base', 'fabric', ThemePreset],
		['base', 'suit', [SuitApp, Theme]],
		['base', 'suit', 'layout', Center],
		['base', 'scrap', Button],
		['suithelloworld', 'viewmodel', ClickCounterViewModel]
	];

	## Loads the bundled application SVG icon (falling back to the workspace path in unbundled runs).
	Function of String is loadAppIcon(){
		local String is relPath: 'resources/icons/app-icon.svg';
		local String is bundled: Bundle():readText(path: relPath);
		if({ bundled != '' }, { return bundled; });
		return fileRead(path: 'examples/suithelloworld/' . relPath, default: '', onSuccess: {}, onError: {});
	}

	## Builds and binds the [SuitApp] window to [vm].
	Function of SuitApp is build(ClickCounterViewModel is vm){
		local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
		local SuitApp is app: SuitApp(
			title: vm:model:appName,
			width: vm:windowWidth,
			height: vm:windowHeight,
			minWidth: 320,
			minHeight: 180,
			centerOnOpen: true,
			iconSvg: :loadAppIcon()
		);

		local Button is clickBtn: Button(
			label: vm:buttonLabel:current(),
			onClick: { vm:recordClick(); }
		);

		vm:buttonLabel:collect(onEmit: local Function(String is next){
			clickBtn:label: next;
			app:requestUiRedraw();
		});

		local Center is root: Center(child: clickBtn);
		root:applyTheme(theme: theme);

		app:setRoot(root: root);
		app:setTheme(theme: theme);

		return app;
	}
}
