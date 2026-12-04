#! Package suithelloworld:view
#! Pure composable Suit2 View for SuitHelloWorld bound reactively to [ClickCounterViewModel].

Class is ClickCounterView{
	replace [String] is namespace: ['suithelloworld', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Center, Node]],
		['base', 'scrap', Button],
		['suithelloworld', 'viewmodel', ClickCounterViewModel]
	];

	## Builds the centered click-counter view bound to [vm].
	held Function of Node is build(ClickCounterViewModel is vm: ClickCounterViewModel()){
		local Button is clickBtn: Button(
			label: vm:buttonLabel:current(),
			onClick: { vm:recordClick(); }
		);

		vm:buttonLabel:collect(onEmit: local Function(String is next){
			clickBtn:label: next;
		});

		return Center(child: clickBtn);
	}
}
