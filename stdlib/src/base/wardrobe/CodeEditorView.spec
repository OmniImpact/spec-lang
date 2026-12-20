#! Package base:wardrobe
#! Syntax-highlighting code editor extending [TextView] with pluggable [Highlighter] instances.

Class of TextView is CodeEditorView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [TextEmitter, BoolEmitter, FloatEmitter]],
		['base', 'fabric', DrawContext],
		['base', 'wardrobe', TextView],
		['base', 'wardrobe', 'highlighter', [
			Highlighter, HighlighterSpec, HighlighterMarkdown, HighlighterJson,
			HighlighterC, HighlighterPython, HighlighterJava, HighlighterRuby,
			HighlighterRust, HighlighterJavaScript, HighlighterKotlin, HighlighterCss,
			HighlighterCSharp, HighlighterPhp, HighlighterSql, HighlighterHtml,
			HighlighterXml
		]]
	];

	TextEmitter is filePath: (initial: '');
	TextEmitter is language: (initial: '');
	Array of Highlighter is highlighters: Array();
	Highlighter is activeHighlighter: ();

	## Initializes a new [CodeEditorView] instance with [text].
	replace Function is init(
		TextEmitter is text: (initial: ''),
		TextEmitter is filePath: (initial: ''),
		TextEmitter is language: (initial: ''),
		BoolEmitter is wrap: (initial: false),
		BoolEmitter is lineNumbers: (initial: false),
		BoolEmitter is monospace: (initial: false),
		BoolEmitter is readOnly: (initial: false),
		BoolEmitter is showBackground: (initial: true),
		BoolEmitter is showGutterBackground: (initial: true),
		TextEmitter is cursorStatus: (initial: 'Ln 1, Col 1'),
		Function is onTextChange: local Function(String is _next){},
		Function is onRightClickMenu: local Function(Int is _x, Int is _y){},
		Boolean is defaultContextMenu: true,
		Function is onClipboardWrite: local Function(String is _text){},
		Function of String is onClipboardRead: local Function of String(){ '' },
		Float is padPt: 0.0,
		Float is lineGapPt: 0.0,
		Float is lineHeightMultiplier: 1.0,
		Boolean | BoolEmitter is focused: false,
		Float | FloatEmitter is docTextDeltaPt: 0.0
	){
		initTextView(
			text: text,
			wrap: wrap,
			lineNumbers: lineNumbers,
			monospace: monospace,
			readOnly: readOnly,
			showBackground: showBackground,
			showGutterBackground: showGutterBackground,
			cursorStatus: cursorStatus,
			onTextChange: onTextChange,
			onRightClickMenu: onRightClickMenu,
			defaultContextMenu: defaultContextMenu,
			onClipboardWrite: onClipboardWrite,
			onClipboardRead: onClipboardRead,
			padPt: padPt,
			lineGapPt: lineGapPt,
			lineHeightMultiplier: lineHeightMultiplier,
			focused: focused,
			docTextDeltaPt: docTextDeltaPt
		);
		:filePath: filePath;
		:language: language;
		highlighters: CodeEditorView:builtInHighlighters();
		activeHighlighter: Highlighter();
		updateHighlighter();

		signalBag:track(
			slot: 'filePath',
			emitter: :filePath,
			collector: :filePath:collect(onEmit: local Function(String is _p){
				updateHighlighter();
				layoutDirty: true;
			})
		);
		signalBag:track(
			slot: 'language',
			emitter: :language,
			collector: :language:collect(onEmit: local Function(String is _l){
				updateHighlighter();
				layoutDirty: true;
			})
		);
	}

	## Registers a custom [Highlighter] implementation and refreshes matching.
	Function is registerHighlighter(Highlighter is highlighter){
		highlighters:add(item: highlighter);
		updateHighlighter();
		layoutDirty: true;
	}

	## Returns the built-in language highlighters in detection order.
	held Function of Array of Highlighter is builtInHighlighters(){
		Array([
			HighlighterSpec() as Highlighter,
			HighlighterMarkdown() as Highlighter,
			HighlighterJson() as Highlighter,
			HighlighterC() as Highlighter,
			HighlighterPython() as Highlighter,
			HighlighterJava() as Highlighter,
			HighlighterRuby() as Highlighter,
			HighlighterRust() as Highlighter,
			HighlighterJavaScript() as Highlighter,
			HighlighterKotlin() as Highlighter,
			HighlighterCss() as Highlighter,
			HighlighterCSharp() as Highlighter,
			HighlighterPhp() as Highlighter,
			HighlighterSql() as Highlighter,
			HighlighterHtml() as Highlighter,
			HighlighterXml() as Highlighter
		])
	}

	## Returns the registered language highlighters in detection order.
	Function of Array of Highlighter is registeredHighlighters(){
		return highlighters;
	}

	## Resolves the highlighter for [langOverride] (if non-empty) or [path] extension.
	Function of Highlighter is highlighterFor(String is langOverride, String is path){
		local String is lang: langOverride:toLower();
		local String is low: path:toLower();
		local Int is i: 0;
		while { i < highlighters:length() } {
			local Highlighter is h: highlighters:get(index: i);
			if { lang != '' } then {
				if { h:languageId() == lang } then { return h; }
			} else {
				if { h:matchesExtension(lowPath: low) } then { return h; }
			}
			i: i + 1;
		}
		return Highlighter();
	}

	local Function is updateHighlighter(){
		activeHighlighter: highlighterFor(langOverride: language:current(), path: filePath:current());
	}

	## Executes paint line text with [ctx], [x], [y], [lineStr], ....
	replace Function is paintLineText(DrawContext is ctx, Int is x, Int is y, String is lineStr, Int is rLine, Int is rStart, Int is fpx){
		activeHighlighter:monoMode: monoCached;
		activeHighlighter:paintLine(ctx: ctx, theme: syntaxThemeCache, x: x, y: y, lineStr: lineStr, fpx: fpx);
	}

	## Computes/returns measure line prefix (`Int`) from [ctx], [lineStr], [col], [fpx].
	replace Function of Int is measureLinePrefix(DrawContext is ctx, String is lineStr, Int is col, Int is fpx){
		activeHighlighter:monoMode: monoCached;
		return activeHighlighter:measureLinePrefix(ctx: ctx, theme: syntaxThemeCache, lineStr: lineStr, fpx: fpx, col: col);
	}

	## Computes/returns create wrap context (`Highlighter`).
	replace Function of Highlighter is createWrapContext(){
		return activeHighlighter:clone();
	}

	## Returns `true` when parallel wrap measurement should use the highlighter context.
	replace Function of Boolean is usesHighlighterWrap(){
		return true;
	}

	## Returns the [SyntaxTheme] used for highlighter-based wrap measurement.
	replace Function of SyntaxTheme is wrapSyntaxTheme(){
		return syntaxThemeCache;
	}

	## Executes measure line advances in ctx with [hl], [lineStr], [fpx], [mono], ....
	replace Function is measureLineAdvancesInCtx(Highlighter is hl, String is lineStr, Int is fpx, Boolean is mono, Int is outAdvI32Ptr, Int is scratchPtr){
		hl:monoMode: mono;
		hl:measureLineAdvances(ctx: DrawContext:shared, theme: syntaxThemeCache, lineStr: lineStr, fpx: fpx, outAdvI32Ptr: outAdvI32Ptr, scratchPtr: scratchPtr);
	}
}
