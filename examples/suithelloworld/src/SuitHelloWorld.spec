#! Package suithelloworld
#! Composition root for SuitHelloWorld (wires Coordinator -> View -> SuitApp).

Class is SuitHelloWorld{
	replace [String] is namespace: ['suithelloworld'];

	merge [[String]] is using: [
		['base', 'suit', SuitApp],
		['suithelloworld', 'coordinator', ClickCounterCoordinator],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', [AppConsts, AppIcons]]
	];

	replace Function is init(){
		SuitApp(
			title: AppConsts:APP_TITLE,
			iconSvg: AppIcons:appIcon()
		):setRootView(
			view: ClickCounterView(
				coord: ClickCounterCoordinator()
			)
		):run();
	}
}
