#! Package suithelloworld:view
#! Pure Suit CIMV View for SuitHelloWorld hoisting [IClickCounterCoordinator]
#! and wiring events with first-class method references.

Class of SuitView is ClickCounterView{
	replace [String] is namespace: ['suithelloworld', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', SuitView],
		['suithelloworld', 'coordinator', 'interfaces', IClickCounterCoordinator]
	];

	IClickCounterCoordinator is coord;

	replace Function is init(IClickCounterCoordinator is coord){
		:coord: coord;
	}

	replace Function of Node is onCreate(){
		Panel(
			child: Center(
				child: Button(
					label: coord:buttonLabel(),
					onClick: coord:onClick
				)
			)
		)
	}
}
