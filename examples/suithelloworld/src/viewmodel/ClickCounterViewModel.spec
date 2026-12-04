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
	TextEmitter is buttonLabel: TextEmitter(
		initial: AppConsts:BUTTON_LABEL_TEMPLATE:replaceFirst(search: AppConsts:COUNT_PLACEHOLDER, replacement: '0')
	);

	## Increments the click count and emits the updated button label.
	Function is recordClick(){
		:model:clickCount++;
		:buttonLabel:emit(
			value: AppConsts:BUTTON_LABEL_TEMPLATE:replaceFirst(search: AppConsts:COUNT_PLACEHOLDER, replacement: (:model:clickCount as String))
		);
	}
}
