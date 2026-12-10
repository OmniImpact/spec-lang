#! Package suithelloworld:coordinator
#! CIMV Coordinator for SuitHelloWorld (zero UI imports).

Class of IClickCounterCoordinator is ClickCounterCoordinator{
	replace [String] is namespace: ['suithelloworld', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['suithelloworld', 'coordinator', 'interfaces', IClickCounterCoordinator],
		['suithelloworld', 'model', ClickCounterModel],
		['suithelloworld', 'util', AppConsts]
	];

	local ClickCounterModel is model: ();
	local TextEmitter is labelEm: ();

	replace Function is init(){
		updateButtonText();
	}

	local Function is updateButtonText(){
		labelEm:emit(
			value: AppConsts:BUTTON_LABEL_TEMPLATE:replaceFirst(
				search: AppConsts:COUNT_PLACEHOLDER,
				replacement: "{{model:clickCount}}"
			)
		);
	}

	## Returns the reactive button label emitter.
	replace Function of TextEmitter is buttonLabel(){
		return labelEm;
	}

	## Increments the click count and updates the button label.
	replace Function is onClick(){
		model:clickCount++;
		updateButtonText();
	}
}
