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
	TextEmitter is buttonLabel: TextEmitter();

	replace Function is init(){
		updateButtonText();
	}

	local Function is updateButtonText(){
		buttonLabel:emit(
			value: AppConsts:BUTTON_LABEL_TEMPLATE:replaceFirst(search: AppConsts:COUNT_PLACEHOLDER, replacement: (model:clickCount as String))
		);
	}

	## Increments the click count and updates the button label.
	Function is onClick(){
		model:clickCount++;
		updateButtonText();
	}
}
