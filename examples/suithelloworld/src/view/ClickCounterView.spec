#! Package suithelloworld:view
#! Pure composable Suit2 View for SuitHelloWorld bound reactively to [ClickCounterViewModel].

Class of Center is ClickCounterView{
	replace [String] is namespace: ['suithelloworld', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Center],
		['base', 'scrap', Button],
		['suithelloworld', 'viewmodel', ClickCounterViewModel]
	];

	## Initializes the centered click-counter view bound to [vm], invoking [onInvalidate] on label changes.
	replace Function is init(
		ClickCounterViewModel is vm: ClickCounterViewModel(),
		Function is onInvalidate: local Function(){}
	){
		local Button is clickBtn: Button(
			label: vm:buttonLabel:current(),
			onClick: { vm:recordClick(); }
		);

		vm:buttonLabel:collect(onEmit: local Function(String is next){
			clickBtn:label: next;
			onInvalidate();
		});

		:addChild(child: clickBtn);
	}
}
