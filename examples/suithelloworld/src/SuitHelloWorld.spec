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

	held String is APP_TITLE: 'Suit Hello World';

	replace Function is init(){
		SuitApp(
			title: SuitHelloWorld:APP_TITLE,
			iconSvg: AppIcons:appIcon()
		):setRoot(
            root: ClickCounterView(
                vm: ClickCounterViewModel()
            )
        ):run();
	}
}
