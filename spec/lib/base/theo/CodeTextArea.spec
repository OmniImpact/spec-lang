#! Package base:theo
#! Syntax-highlighted multi-line text editing widget extending [TextArea].

Class of TextArea is CodeTextArea{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [TextArea, SyntaxHighlighter, SyntaxTheme]],
		['base', 'signal', [TextEmitter, TextCollector]]
	];

	SyntaxHighlighter is highlighter: SyntaxHighlighter();
	SyntaxTheme is syntaxTheme: SyntaxTheme();
	Boolean is hasCustomSyntaxTheme: false;
	String is language: 'auto';

	local Function is syncLanguage(String is filePath){
		if({ language == 'auto' }, {
			highlighter:setLanguageFromPath(path: filePath);
		}, {
			highlighter:language: language;
		});
		highlighter:computeStates(lines: lines);
	}

	## Initializes a new [CodeTextArea] instance with [value], [filePath], [language], [syntaxTheme].
	replace Function is init(
		String is value: '',
		String is filePath: '',
		String is language: 'auto',
		SyntaxTheme is syntaxTheme: SyntaxTheme(),
		Boolean is useThemeSyntax: true,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onChange: local Function(String is _s){}
	){
		:focusTarget: focusTarget;
		:onChange: onChange;
		:highlighter: SyntaxHighlighter();
		:syntaxTheme: syntaxTheme;
		:hasCustomSyntaxTheme: !useThemeSyntax;
		:language: language;
		setText(text: value);
		syncLanguage(filePath: filePath);
	}

	## Executes bind file path with [filePath].
	Function is bindFilePath(TextEmitter is filePath){
		syncLanguage(filePath: filePath:current());
		trackBinding(slot: 'filePath', emitter: filePath, collector: filePath:collect(onEmit: local Function(String is nextPath){
			syncLanguage(filePath: nextPath);
			invalidate();
		}));
	}

	## Computes/returns from emitters (`CodeTextArea`) from [value], [filePath], [language], [syntaxTheme].
	held Function of CodeTextArea is fromEmitters(
		TextEmitter is value,
		TextEmitter is filePath,
		String is language: 'auto',
		SyntaxTheme is syntaxTheme: SyntaxTheme(),
		Boolean is useThemeSyntax: true,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onChange: local Function(String is _s){}
	){
		local CodeTextArea is ed: CodeTextArea(
			value: value:current(),
			filePath: filePath:current(),
			language: language,
			syntaxTheme: syntaxTheme,
			useThemeSyntax: useThemeSyntax,
			focusTarget: focusTarget,
			onChange: onChange
		);
		ed:bindValue(value: value);
		ed:bindFilePath(filePath: filePath);
		return ed;
	}

	## Sets file path using [filePath].
	Function is setFilePath(String is filePath){
		syncLanguage(filePath: filePath);
		invalidate();
	}

	## Sets language using [nextLanguage].
	Function is setLanguage(String is nextLanguage){
		:language: nextLanguage;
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