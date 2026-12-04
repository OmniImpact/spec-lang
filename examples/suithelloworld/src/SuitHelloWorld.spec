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
		['suithelloworld', 'view', ClickCounterView]
	];

	replace Function is init(Map of String to String is args){
		local Cli is cli: Cli():parseOrExit();
		local Int is durationMs: cli:getInt(name: 'duration-ms', default: 0);

		local String is name: if({ cli:appName != '' }, { cli:appName }, { 'Suit Hello World' });
		local String is ver: if({ cli:appVersion != '' }, { cli:appVersion }, { '0.1.0' });

		local ClickCounterModel is model: ClickCounterModel(appName: name, version: ver);
		local ClickCounterViewModel is vm: ClickCounterViewModel(model: model);
		local SuitApp is app: ClickCounterView():build(vm: vm);

		if({ durationMs > 0 }, {
			app:runHeadless(durationMs: durationMs);
		}, {
			app:run(durationMs: 0);
		});
	}
}
