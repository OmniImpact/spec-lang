#! Package suithelloworld:coordinator:interfaces
#! Cohesive CIMV interface hoisted into [ClickCounterView].

Interface is IClickCounterCoordinator{
	replace [String] is namespace: ['suithelloworld', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter]
	];

	## Reactive button label text reflecting the current click count.
	Function of TextEmitter is buttonLabel();

	## Handles a click on the counter button.
	Function is onClick();
}
