#! Package suithelloworld:viewmodel
#! Pure MVVM ViewModel for SuitHelloWorld (no UI imports).

Class is ClickCounterViewModel{
	replace [String] is namespace: ['suithelloworld', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'signal', [IntEmitter, TextEmitter]],
		['suithelloworld', 'model', ClickCounterModel]
	];

	ClickCounterModel is model: ClickCounterModel();
	IntEmitter is clickCount: IntEmitter(initial: 0);
	TextEmitter is buttonLabel: TextEmitter(initial: 'You have Clicked me 0 times.');
	Int is windowWidth: 420;
	Int is windowHeight: 240;

	## Initializes the ViewModel from [model] and synchronizes emitter initial values.
	replace Function is init(ClickCounterModel is model: ClickCounterModel()){
		:model: model;
		local Int is initial: model:clickCount;
		:clickCount: IntEmitter(initial: initial);
		:buttonLabel: TextEmitter(initial: :formatLabel(count: initial));
	}

	## Formats the button label for a given click [count].
	Function of String is formatLabel(Int is count){
		"You have Clicked me {{count}} times."
	}

	## Records a button click and emits the updated count and label.
	Function is recordClick(){
		local Int is next: :model:increment();
		:clickCount:emit(value: next);
		:buttonLabel:emit(value: :formatLabel(count: next));
	}
}
