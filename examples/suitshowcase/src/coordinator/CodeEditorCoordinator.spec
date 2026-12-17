#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the CodeEditorView gallery page state and reactive emitters.

Class of ICodeEditorCoordinator is CodeEditorCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['suitshowcase', 'model', ShowcaseGalleryModel],
		['suitshowcase', 'coordinator', 'interfaces', [ICodeEditorCoordinator, IThemePort, NoOpThemePort]]
	];

	ShowcaseGalleryModel is model: ();
	IThemePort is themePort: NoOpThemePort();
	Function is onRedraw: local Function(){};

	local TextEmitter is docTextEm: (initial: '');
	local TextEmitter is langEm: (initial: 'spec');
	local BoolEmitter is wrapEm: (initial: true);
	local BoolEmitter is horizEm: (initial: false);
	local BoolEmitter is numsEm: (initial: true);
	local BoolEmitter is monoEm: (initial: true);
	local BoolEmitter is bgEm: (initial: true);
	local TextEmitter is cursorEm: (initial: 'Ln 1, Col 1');

	replace Function is init(ShowcaseGalleryModel is model: (), IThemePort is themePort: NoOpThemePort(), Function is onRedraw: local Function(){}){
		:model: model;
		:themePort: themePort;
		:onRedraw: onRedraw;
		docTextEm:emit(value: model:getEditorDocText());
	}

	replace Function of TextEmitter is docText(){ return docTextEm; }
	replace Function of TextEmitter is language(){ return langEm; }
	replace Function of BoolEmitter is wrap(){ return wrapEm; }
	replace Function of BoolEmitter is horizontalScroll(){ return horizEm; }
	replace Function of BoolEmitter is lineNumbers(){ return numsEm; }
	replace Function of BoolEmitter is monospace(){ return monoEm; }
	replace Function of BoolEmitter is showBackground(){ return bgEm; }
	replace Function of TextEmitter is cursorStatus(){ return cursorEm; }
	replace Function of Array of String is languages(){ return model:getEditorLanguages(); }

	replace Function of FillStyle is demoGutterFill(){
		return SolidFill(colorA: Color:fromArgb(argb: themePort:hintTintArgb()):withAlphaByte(a: 80)) as FillStyle;
	}

	replace Function is setWrap(Boolean is next){
		wrapEm:emit(value: next);
		horizEm:emit(value: !next);
		onRedraw();
	}

	replace Function is setLineNumbers(Boolean is next){
		numsEm:emit(value: next);
		onRedraw();
	}

	replace Function is setMonospace(Boolean is next){
		monoEm:emit(value: next);
		onRedraw();
	}

	replace Function is setShowBackground(Boolean is next){
		bgEm:emit(value: next);
		onRedraw();
	}

	replace Function is selectLanguage(Int is idx){
		langEm:emit(value: model:editorLanguageAt(idx: idx));
		onRedraw();
	}
}
