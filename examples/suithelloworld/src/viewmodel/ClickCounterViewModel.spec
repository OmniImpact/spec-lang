#! Package suithelloworld:viewmodel
#! Pure MVVM ViewModel for SuitHelloWorld (no UI imports).

Class is ClickCounterViewModel{
	replace [String] is namespace: ['suithelloworld', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'util', AppConsts]
	];

	local ClickCounterModel is model: ClickCounterModel();
	TextEmitter is buttonLabel: TextEmitter(initial: AppConsts:INITIAL_BUTTON_LABEL);

	## Increments the click count and emits the updated button label.
	Function is recordClick(){
		:model:clickCount++;
		local Int is count: :model:clickCount;
		:buttonLabel:emit(value: "You have Clicked me {{count}} times.");
	}
}
