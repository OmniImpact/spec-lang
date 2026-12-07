#! Package base:theo
#! Syntax-highlighted multi-line text editing widget extending [TextArea].

Class of TextArea is CodeTextArea{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [TextArea, TheoBind, SyntaxHighlighter, SyntaxTheme]],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	SyntaxHighlighter is highlighter: SyntaxHighlighter();
	SyntaxTheme is syntaxTheme: SyntaxTheme();
	Boolean is hasCustomSyntaxTheme: false;
	String is language: 'auto';

	local Function is syncLanguage(String is filePath){
		if { language == 'auto' } then {
			highlighter:setLanguageFromPath(path: filePath);
		} else {
			highlighter:language: language;
		}
		highlighter:computeStates(lines: lines);
	}

	## Initializes a new [CodeTextArea] instance with static or reactive [value], [filePath], [language], and [visible].
	replace Function is init(
		String | TextEmitter is value: '',
		String | TextEmitter is filePath: '',
		String | TextEmitter is language: 'auto',
		SyntaxTheme is syntaxTheme: SyntaxTheme(),
		Boolean is useThemeSyntax: true,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onChange: local Function(String is _s){},
		Boolean | BoolEmitter is visible: true
	){
		:focusTarget: focusTarget;
		:onChange: onChange;
		highlighter: SyntaxHighlighter();
		:syntaxTheme: syntaxTheme;
		hasCustomSyntaxTheme: !useThemeSyntax;
		:language: TheoBind:text(owner: :, prop: language, slot: 'language', onUpdate: local Function(String is nextLang){
			setLanguage(nextLanguage: nextLang);
		});
		match(on: value, when: [
			String: local Function(String is _s){},
			TextEmitter: local Function(TextEmitter is em){
				syncTextOut: local Function(String is next){
					runMuted(action: { em:emit(value: next); });
				};
			}
		]);
		local String is initialPath: TheoBind:text(owner: :, prop: filePath, slot: 'filePath', onUpdate: local Function(String is nextPath){
			syncLanguage(filePath: nextPath);
			invalidate();
		});
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		setText(text: TheoBind:text(owner: :, prop: value, slot: 'value', onUpdate: local Function(String is next){
			setText(text: next);
			invalidate();
		}));
		syncLanguage(filePath: initialPath);
	}

	## Binds [filePath] reactively after construction.
	Function is bindFilePath(TextEmitter is filePath){
		syncLanguage(filePath: filePath:current());
		trackBinding(slot: 'filePath', emitter: filePath, collector: filePath:collect(onEmit: local Function(String is nextPath){
			syncLanguage(filePath: nextPath);
			invalidate();
		}));
	}

	## Legacy alias for `CodeTextArea(value: ..., filePath: ...)`.
	held Function of CodeTextArea is fromEmitters(
		TextEmitter is value,
		TextEmitter is filePath,
		String is language: 'auto',
		SyntaxTheme is syntaxTheme: SyntaxTheme(),
		Boolean is useThemeSyntax: true,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onChange: local Function(String is _s){}
	){
		return CodeTextArea(
			value: value,
			filePath: filePath,
			language: language,
			syntaxTheme: syntaxTheme,
			useThemeSyntax: useThemeSyntax,
			focusTarget: focusTarget,
			onChange: onChange
		);
	}

	## Sets file path using [filePath].
	Function is setFilePath(String is filePath){
		syncLanguage(filePath: filePath);
		invalidate();
	}

	## Sets language using [nextLanguage].
	Function is setLanguage(String is nextLanguage){
		language: nextLanguage;
		highlighter:language: nextLanguage;
		highlighter:computeStates(lines: lines);
		invalidate();
	}

	## Handles the lines changed callback.
	replace Function is onLinesChanged(){
		highlighter:computeStates(lines: lines);
	}

	## Executes paint line with [buf], [y], [lineIndex], [rawLine], ....
	replace Function is paintLine(TheoBuffer is buf, Int is y, Int is lineIndex, String is rawLine, Int is scrollX){
		local SyntaxTheme is effTheme: if({ hasCustomSyntaxTheme }, { syntaxTheme }, { activeTheme:syntaxTheme });
		highlighter:paintLine(
			buf: buf,
			x: boxX,
			y: y,
			maxW: boxW,
			scrollX: scrollX,
			rawLine: rawLine,
			lineIndex: lineIndex,
			theme: effTheme
		);
	}
}

