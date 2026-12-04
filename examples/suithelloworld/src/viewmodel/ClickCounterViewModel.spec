#! Package suithelloworld:viewmodel
#! Pure MVVM ViewModel for SuitHelloWorld (no UI imports).

Class is ClickCounterViewModel{
	replace [String] is namespace: ['suithelloworld', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['suithelloworld', 'model', ClickCounterModel]
	];

	ClickCounterModel is model: ClickCounterModel();
	TextEmitter is buttonLabel: TextEmitter(initial: 'You have Clicked me 0 times.');

	## Initializes the ViewModel with [model].
	replace Function is init(ClickCounterModel is model: ClickCounterModel()){
		:model: model;
	}

	## Increments the click count and emits the updated button label.
	Function is recordClick(){
		local Int is count: :model:increment();
		:buttonLabel:emit(value: "You have Clicked me {{count}} times.");
	}
}
