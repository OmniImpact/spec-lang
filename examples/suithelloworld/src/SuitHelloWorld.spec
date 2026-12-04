#! Package suithelloworld
#! Composition root for SuitHelloWorld (wires ViewModel -> View -> SuitApp).

Class is SuitHelloWorld{
	replace [String] is namespace: ['suithelloworld'];

	merge [[String]] is using: [
		['base', 'suit', SuitApp],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', [AppConsts, AppIcons]]
	];

	replace Function is init(){
		SuitApp(
			title: AppConsts:APP_TITLE,
			iconSvg: AppIcons:appIcon()
		):setRoot(
			root: ClickCounterView:build(
				vm: ClickCounterViewModel()
			)
		):run();
	}
}
