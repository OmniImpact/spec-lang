#! Package suithelloworld
#! Composition root for SuitHelloWorld (wires Model -> ViewModel -> View -> SuitApp).

Class is SuitHelloWorld{
	replace [String] is namespace: ['suithelloworld'];

	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'cli', Cli],
		['base', 'suit', SuitApp],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', AppIcons]
	];

	replace Function is init(Map of String to String is args){
		local Cli is cli: Cli():parseOrExit();
		local Int is durationMs: cli:getInt(name: 'duration-ms', default: 0);

		local ClickCounterModel is model: ClickCounterModel();
		local ClickCounterViewModel is vm: ClickCounterViewModel(model: model);

		local SuitApp is app: SuitApp(
			title: 'Suit Hello World',
			iconSvg: AppIcons:appIcon()
		);
		local ClickCounterView is view: ClickCounterView(
			vm: vm,
			onInvalidate: { app:requestUiRedraw(); }
		);
		app:setRoot(root: view);

		if({ durationMs > 0 }, {
			app:runHeadless(durationMs: durationMs);
		}, {
			app:run(durationMs: 0);
		});
	}
}
