#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Inputs & Feedback gallery page state and clipboard actions.

Class of IInputsCoordinator is InputsCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['base', 'scrap', TextEditUtil],
		['suitshowcase', 'util', ShowcaseStrings],
		['suitshowcase', 'coordinator', 'interfaces', IInputsCoordinator]
	];

	local TextEmitter is statusEm: (initial: ShowcaseStrings:DEFAULT_INPUT_STATUS);
	local TextEmitter is decoratedEm: (initial: 'Copy or paste me');
	local Function is onRedraw: local Function(){};

	replace Function of TextEmitter is statusText(){ return statusEm; }
	replace Function of TextEmitter is decoratedText(){ return decoratedEm; }

	replace Function is onAnimationsChanged(Boolean is next){
		local String is state: if({ next }, { 'checked' }, { 'unchecked' });
		statusEm:emit(value: "Checkbox: {{state}}");
	}

	replace Function is onCompactChanged(Boolean is next){
		local String is state: if({ next }, { 'on' }, { 'off' });
		statusEm:emit(value: "Compact: {{state}}");
	}

	replace Function is onRadioSelected(Int is idx){
		statusEm:emit(value: "Radio index: {{idx}}");
	}

	replace Function is onAutoSaveChanged(Boolean is next){
		local String is state: if({ next }, { 'ON' }, { 'OFF' });
		statusEm:emit(value: "Auto-save: {{state}}");
	}

	replace Function is onVerboseChanged(Boolean is next){
		local String is state: if({ next }, { 'ON' }, { 'OFF' });
		statusEm:emit(value: "Verbose: {{state}}");
	}

	replace Function is onTextInputChanged(String is next){
		statusEm:emit(value: "TextInput: {{next}}");
	}

	replace Function is onDecoratedChanged(String is next){
		decoratedEm:emit(value: next);
		statusEm:emit(value: "Decorated: {{next}}");
	}

	replace Function is onCopyDecorated(){
		TextEditUtil:shared:writeClipboard(text: decoratedEm:current());
		statusEm:emit(value: "Copied: {{TextEditUtil:shared:readClipboard()}}");
	}

	replace Function is onPasteDecorated(){
		local String is pasted: TextEditUtil:shared:readClipboard();
		decoratedEm:emit(value: pasted);
		statusEm:emit(value: "Pasted: {{pasted}}");
	}

	replace Function is onNumberChanged(Float is next){
		local Int is rounded: (next + 0.5) as Int;
		statusEm:emit(value: "NumberInput: {{rounded}}");
	}

	replace Function is onNotesChanged(String is _next){
		onRedraw();
	}
}
