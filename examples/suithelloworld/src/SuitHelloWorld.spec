#! Package suithelloworld
#! Composition root for SuitHelloWorld (wires Model -> ViewModel -> View -> SuitApp).

Class is SuitHelloWorld{
	replace [String] is namespace: ['suithelloworld'];

	merge [[String]] is using: [
		['base', 'suit', SuitApp],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', AppIcons]
	];

	replace Function is init(){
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
		app:run();
	}
}
