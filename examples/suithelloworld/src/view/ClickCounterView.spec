#! Package suithelloworld:view
#! Pure Suit MVVM View for SuitHelloWorld using `base:stitch:SuitView` and reactive `Button`.

Class of SuitView is ClickCounterView{
	replace [String] is namespace: ['suithelloworld', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', SuitView],
		['suithelloworld', 'viewmodel', ClickCounterViewModel]
	];

	ClickCounterViewModel is vm;

	replace Function is init(ClickCounterViewModel is vm){
		:vm: vm;
	}

	replace Function of Node is onCreate(){
		Panel(
			child: Center(
				child: Button(
					label: vm:buttonLabel,
					onClick: { vm:onClick(); }
				)
			)
		)
	}
}
