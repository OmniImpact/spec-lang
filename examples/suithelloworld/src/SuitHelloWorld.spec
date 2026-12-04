#! Package suithelloworld
#! Composition root for SuitHelloWorld (wires ViewModel -> View -> SuitApp).

Class is SuitHelloWorld{
	replace [String] is namespace: ['suithelloworld'];

	merge [[String]] is using: [
		['base', 'suit', SuitApp],
		['suithelloworld', 'viewmodel', ClickCounterViewModel],
		['suithelloworld', 'view', ClickCounterView],
		['suithelloworld', 'util', AppIcons]
	];

	replace Function is init(){
		SuitApp(
			title: 'Suit Hello World',
			iconSvg: AppIcons:appIcon()
		):setRoot(root: ClickCounterView(vm: ClickCounterViewModel())):run();
	}
}
