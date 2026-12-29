#! Package base:wardrobe
#! Reactive multi-line text view ([Node]) with optional wrapping, parallel wrap pre-measurement,
#! incremental wrap cache, line-number gutter, blinking caret, selection, drag-move, undo/redo, and copy/cut/paste.

Class of Node is TextView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', [Process, Parallel, as Time()]],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'signal', [SignalBag, TextEmitter, BoolEmitter, FloatEmitter]],
		['base', 'suit', [InputEvent, KeyCode, KeyMod]],
		['base', 'fabric', [Color, DrawContext, FillStyle]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', [Theme, Material, MaterialBackground]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', [KeyRepeatState, MenuContext, ParsedEvent, TextCursor, TextEditUtil, TextEditOp, UndoHistory]],
		['base', 'wardrobe', TextDocument],
		['base', 'wardrobe', 'highlighter', [Highlighter, SyntaxTheme]]
	];

	TextEmitter is text: (initial: '');
	BoolEmitter is wrap: (initial: false);
	BoolEmitter is lineNumbers: (initial: false);
	BoolEmitter is monospace: (initial: false);
	BoolEmitter is readOnly: (initial: false);
	BoolEmitter is showBackground: (initial: true);
	BoolEmitter is showGutterBackground: (initial: true);
	BoolEmitter is tintColorEmoji: (initial: true);
	Material is gutterMaterial: (name: 'gutter', background: MaterialBackground(inheritFill: true));
	TextEmitter is cursorStatus: (initial: 'Ln 1, Col 1');
	Function is onTextChange: local Function(String is _next){};
	Function is onRightClickMenu: local Function(Int is _x, Int is _y){};
	Boolean is defaultContextMenu: true;
	Function is onClipboardWrite: local Function(String is _text){};
	Function of String is onClipboardRead: local Function of String(){ '' };
	Float is padPt: 0.0;
	Float is lineGapPt: 0.0;
	Float is lineHeightMultiplier: 1.0;
	Float is docTextDeltaPt: 0.0;

	Array of String is rawLines: Array(['']);
	Array of String is dispLines: Array(['']);
	Array of Int is dispRawLine: Array([0]);
	Array of Int is dispRawStart: Array([0]);
	Array of Array of String is cachedLineSegs: Array();
	Array of Array of Int is cachedLineStarts: Array();
	Int is lastWrapFpx: 0;
	Int is cursorLine: 0;
	Int is cursorCol: 0;
	Int is selAnchorLine: 0;
	Int is selAnchorCol: 0;
	Boolean is hasSelection: false;
	Int is lastClickMs: 0;
	Int is clickStreak: 0;
	Int is lastClickLine: -1;
	Int is lastClickCol: -1;
	UndoHistory is history: (maxSteps: 100, useLineCol: true);
	Boolean is wrapCached: false;
	Boolean is lineNumsCached: false;
	Boolean is monoCached: false;
	Boolean is showBgCached: true;
	Boolean is showGutterBgCached: true;
	Boolean is tintColorEmojiCached: true;
	Boolean is hasCustomGutterMaterial: false;
	Array of Int is gutterBarStarts: Array();
	Array of Int is gutterBarEnds: Array();
	Array of FillStyle is gutterBarFills: Array();
	Array of Float is gutterBarWidthsPt: Array();
	Array of Int is gutterBgStarts: Array();
	Array of Int is gutterBgEnds: Array();
	Array of FillStyle is gutterBgFills: Array();
	Array of Int is lineBgStarts: Array();
	Array of Int is lineBgEnds: Array();
	Array of Int is lineBgColors: Array();
	Array of Int is inlineHlStartLines: Array();
	Array of Int is inlineHlStartCols: Array();
	Array of Int is inlineHlEndLines: Array();
	Array of Int is inlineHlEndCols: Array();
	Array of Int is inlineHlColors: Array();
	Array of Int is gutterIconLines: Array();
	Array of String is gutterIconSvgs: Array();
	Array of Int is gutterIconColors: Array();
	Function(Int) is onGutterClick: local Function(Int is _line){};
	Int is lastWrapW: -1;
	Int is maxDispW: 0;
	String is clipboardText: '';
	Boolean is ignoreSelfEmit: false;
	TextCursor is caret: ();
	KeyRepeatState is keyRepeat: ();
	Boolean is focused: false;
	SignalBag is signalBag: ();
	SyntaxTheme is syntaxThemeCache: ();

	Boolean is selectingDrag: false;
	Boolean is draggingSelection: false;
	Boolean is didDragSelectionMove: false;
	Int is dragDropLine: -1;
	Int is dragDropCol: -1;

	## Initializes a new [TextView] instance with [text].
	replace Function is init(
		TextEmitter is text: (initial: ''),
		BoolEmitter is wrap: (initial: false),
		BoolEmitter is lineNumbers: (initial: false),
		BoolEmitter is monospace: (initial: false),
		BoolEmitter is readOnly: (initial: false),
		BoolEmitter is showBackground: (initial: true),
		BoolEmitter is showGutterBackground: (initial: true),
		BoolEmitter is tintColorEmoji: (initial: true),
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
			tintColorEmoji: tintColorEmoji,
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
	}

	## Executes init text view with [text], [wrap].
	Function is initTextView(
		TextEmitter is text,
		BoolEmitter is wrap: (initial: false),
		BoolEmitter is lineNumbers: (initial: false),
		BoolEmitter is monospace: (initial: false),
		BoolEmitter is readOnly: (initial: false),
		BoolEmitter is showBackground: (initial: true),
		BoolEmitter is showGutterBackground: (initial: true),
		BoolEmitter is tintColorEmoji: (initial: true),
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
		signalBag: SignalBag();
		:focused: match(on: focused, when: [
			Boolean: local Function of Boolean(Boolean is b){ return b; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){
				signalBag:track(
					slot: 'focused',
					emitter: em,
					collector: em:collect(onEmit: local Function(Boolean is next){ setFocused(next: next); })
				);
				return em:current();
			}
		]);
		:docTextDeltaPt: match(on: docTextDeltaPt, when: [
			Float: local Function of Float(Float is d){ return d; },
			FloatEmitter: local Function of Float(FloatEmitter is em){
				signalBag:track(
					slot: 'docTextDeltaPt',
					emitter: em,
					collector: em:collect(onEmit: local Function(Float is next){ setDocTextDeltaPt(deltaPt: next); })
				);
				return em:current();
			}
		]);
		:text: text;
		:wrap: wrap;
		:lineNumbers: lineNumbers;
		:monospace: monospace;
		:readOnly: readOnly;
		:showBackground: showBackground;
		:showGutterBackground: showGutterBackground;
		:tintColorEmoji: tintColorEmoji;
		:cursorStatus: cursorStatus;
		:onTextChange: onTextChange;
		:onRightClickMenu: onRightClickMenu;
		:defaultContextMenu: defaultContextMenu;
		:onClipboardWrite: onClipboardWrite;
		:onClipboardRead: onClipboardRead;
		:padPt: padPt;
		:lineGapPt: lineGapPt;
		:lineHeightMultiplier: lineHeightMultiplier;
		wrapCached: wrap:current();
		lineNumsCached: lineNumbers:current();
		monoCached: monospace:current();
		showBgCached: showBackground:current();
		showGutterBgCached: showGutterBackground:current();
		tintColorEmojiCached: tintColorEmoji:current();
		gutterMaterial: Material(name: 'gutter', background: MaterialBackground(inheritFill: true));
		hasCustomGutterMaterial: false;
		syncFabricTheme(theme: activeTheme);
		rebuildRawLines(raw: text:current());
		emitCursorStatus();
		bindSignals();
	}

	local Function is bindSignals(){

		signalBag:track(
			slot: 'text',
			emitter: text,
			collector: text:collect(onEmit: local Function(String is next){
				if { ignoreSelfEmit } then {
					ignoreSelfEmit: false;
					return;
				}
				rebuildRawLines(raw: next);
				cursorLine: 0;
				cursorCol: 0;
				hasSelection: false;
				emitCursorStatus();
				markLayoutDirty();
			})
		);
		signalBag:track(
			slot: 'wrap',
			emitter: wrap,
			collector: wrap:collect(onEmit: local Function(){
				wrapCached: wrap:current();
				lastWrapW: -1;
				markLayoutDirty();
			})
		);
		signalBag:track(
			slot: 'lineNumbers',
			emitter: lineNumbers,
			collector: lineNumbers:collect(onEmit: local Function(){
				lineNumsCached: lineNumbers:current();
				lastWrapW: -1;
				markLayoutDirty();
			})
		);
		signalBag:track(
			slot: 'monospace',
			emitter: monospace,
			collector: monospace:collect(onEmit: local Function(){
				monoCached: monospace:current();
				lastWrapW: -1;
				markLayoutDirty();
			})
		);
		signalBag:track(
			slot: 'showBackground',
			emitter: showBackground,
			collector: showBackground:collect(onEmit: local Function(){
				showBgCached: showBackground:current();
			})
		);
		signalBag:track(
			slot: 'showGutterBackground',
			emitter: showGutterBackground,
			collector: showGutterBackground:collect(onEmit: local Function(){
				showGutterBgCached: showGutterBackground:current();
			})
		);
		signalBag:track(
			slot: 'tintColorEmoji',
			emitter: tintColorEmoji,
			collector: tintColorEmoji:collect(onEmit: local Function(){
				tintColorEmojiCached: tintColorEmoji:current();
			})
		);
	}

	## Sets a custom [Material] for the line-number gutter background (overrides the default `theme:surface` anchor).
	Function is setGutterMaterial(Material is material){
		gutterMaterial: material;
		hasCustomGutterMaterial: true;
	}

	## Adds a vertical gutter bar addition across inclusive 0-based raw lines [startLine..endLine].
	Function is addGutterBar(Int is startLine, Int is endLine, FillStyle is fill, Float is widthPt: 2.5){
		local Int is s: if({ startLine <= endLine }, { startLine }, { endLine });
		local Int is e: if({ startLine <= endLine }, { endLine }, { startLine });
		gutterBarStarts:add(item: s);
		gutterBarEnds:add(item: e);
		gutterBarFills:add(item: fill);
		gutterBarWidthsPt:add(item: widthPt);
	}

	## Clears all gutter bar additions.
	Function is clearGutterBars(){
		gutterBarStarts: Array();
		gutterBarEnds: Array();
		gutterBarFills: Array();
		gutterBarWidthsPt: Array();
	}

	## Overrides the gutter background [FillStyle] across inclusive 0-based raw lines [startLine..endLine].
	Function is addGutterLineBackground(Int is startLine, Int is endLine, FillStyle is fill){
		local Int is s: if({ startLine <= endLine }, { startLine }, { endLine });
		local Int is e: if({ startLine <= endLine }, { endLine }, { startLine });
		gutterBgStarts:add(item: s);
		gutterBgEnds:add(item: e);
		gutterBgFills:add(item: fill);
	}

	## Clears all per-range gutter background overrides.
	Function is clearGutterLineBackgrounds(){
		gutterBgStarts: Array();
		gutterBgEnds: Array();
		gutterBgFills: Array();
	}

	## Adds a full-width line background tint across inclusive 0-based raw lines [startLine..endLine].
	Function is addLineBackground(Int is startLine, Int is endLine, Color is color){
		local Int is s: if({ startLine <= endLine }, { startLine }, { endLine });
		local Int is e: if({ startLine <= endLine }, { endLine }, { startLine });
		lineBgStarts:add(item: s);
		lineBgEnds:add(item: e);
		lineBgColors:add(item: color:toArgb());
		invalidate();
	}

	## Clears all line background tints.
	Function is clearLineBackgrounds(){
		lineBgStarts: Array();
		lineBgEnds: Array();
		lineBgColors: Array();
		invalidate();
	}

	## Adds an inline character-range highlight (0-based raw lines & columns).
	Function is addInlineHighlight(Int is startLine, Int is startCol, Int is endLine, Int is endCol, Color is color){
		inlineHlStartLines:add(item: startLine);
		inlineHlStartCols:add(item: startCol);
		inlineHlEndLines:add(item: endLine);
		inlineHlEndCols:add(item: endCol);
		inlineHlColors:add(item: color:toArgb());
		invalidate();
	}

	## Clears all inline character-range highlights.
	Function is clearInlineHighlights(){
		inlineHlStartLines: Array();
		inlineHlStartCols: Array();
		inlineHlEndLines: Array();
		inlineHlEndCols: Array();
		inlineHlColors: Array();
		invalidate();
	}

	## Sets (or clears if [svg] is empty) a gutter icon on 0-based raw [line], reserving 1 em on the outer gutter edge.
	Function is setGutterIcon(Int is line, String is svg, Int is tintColor: 0){
		local Int is found: -1;
		local Int is i: 0;
		while { i < gutterIconLines:length() } {
			if { gutterIconLines:get(index: i) == line } then { found: i; }
			i: i + 1;
		}
		if { svg == '' } then {
			if { found >= 0 } then {
				gutterIconLines:removeAt(index: found);
				gutterIconSvgs:removeAt(index: found);
				gutterIconColors:removeAt(index: found);
				lastWrapW: -1;
				markLayoutDirty();
			}
			return;
		}
		if { found >= 0 } then {
			gutterIconSvgs:set(index: found, item: svg);
			gutterIconColors:set(index: found, item: tintColor);
		} else {
			gutterIconLines:add(item: line);
			gutterIconSvgs:add(item: svg);
			gutterIconColors:add(item: tintColor);
		}
		lastWrapW: -1;
		markLayoutDirty();
	}

	## Clears all gutter line icons.
	Function is clearGutterIcons(){
		gutterIconLines: Array();
		gutterIconSvgs: Array();
		gutterIconColors: Array();
		lastWrapW: -1;
		markLayoutDirty();
	}

	local Function is syncFabricTheme(Theme is theme){
		syntaxThemeCache: SyntaxTheme:fromSuitTheme(t: theme);
		if { !hasCustomGutterMaterial } then {
			gutterMaterial:setAnchor(anchor: theme:surface);
		}
	}

	## Sets doc text delta pt using [deltaPt].
	Function is setDocTextDeltaPt(Float is deltaPt){
		docTextDeltaPt: deltaPt;
		lastWrapW: -1;
		markLayoutDirty();
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(Theme is theme){
		activeTheme: theme;
		syncFabricTheme(theme: theme);
		lastWrapW: -1;
	}

	local Function of Int is fontPx(){
		local Float is docPt: activeTheme:sizes:baseTextPt + docTextDeltaPt;
		local Float is clampedPt: if({ docPt < 8.0 }, { 8.0 }, { docPt });
		local Int is px: :px(pt: clampedPt * activeTheme:sizes:uiScaleFactor);
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is gapPxVal(){
		local Float is gp: if({ lineGapPt > 0.0 }, { lineGapPt }, { 2.0 });
		return px(pt: gp * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Int is rowHeightPx(Int is fpx, Int is gapPx){
		local Int is textH: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is baseH: if({ textH > fpx }, { textH }, { fpx }) + gapPx;
		if { lineHeightMultiplier > 0.0 && lineHeightMultiplier != 1.0 } then {
			local Int is scaled: ((baseH as Float) * :lineHeightMultiplier + 0.5) as Int;
			return if({ scaled < textH }, { textH }, { scaled });
		}
		return baseH;
	}

	local Function of Int is padPxVal(){
		local Float is pp: if({ padPt > 0.0 }, { padPt }, { activeTheme:sizes:containerPaddingPt });
		return px(pt: pp * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Int is measureStr(String is s, Int is fpx){
		if { s == '' } then { return 0; }
		return DrawContext:shared:measureTextWidth(text: s, pixelHeight: fpx, mono: monoCached);
	}

	local Function of Int is gutterWidthPx(Int is fpx){
		if { !lineNumsCached } then { return 0; }
		local Int is n: rawLines:length();
		local Int is contentW: DrawContext:shared:measureTextWidth(text: '' . n, pixelHeight: fpx);
		local Int is iconSpace: if({ gutterIconLines:length() > 0 }, {
			fpx + px(pt: 4.0 * activeTheme:sizes:uiScaleFactor)
		}, { 0 });
		return iconSpace + contentW + px(pt: 16.0 * activeTheme:sizes:uiScaleFactor);
	}

	local Function is emitCursorStatus(){
		cursorStatus:emit(value: "Ln {{cursorLine + 1}}, Col {{cursorCol + 1}}");
	}

	local Function is rebuildRawLines(String is raw){
		rawLines: Array();
		local Int is len: raw:length();
		if { len == 0 } then {
			rawLines:add(item: '');
			lastWrapW: -1;
			return;
		}
		local Int is start: 0;
		local Int is i: 0;
		while { i < len } {
			local Int is ch: raw:byteAt(index: i);
			if { ch == 10 } then {
				local Int is endIdx: i;
				if { endIdx > start && raw:byteAt(index: endIdx - 1) == 13 } then {
					endIdx: endIdx - 1;
				}
				rawLines:add(item: raw:substring(start: start, end: endIdx));
				start: i + 1;
			}
			i: i + 1;
		}
		if { start <= len } then {
			local Int is endIdx: len;
			if { endIdx > start && raw:byteAt(index: endIdx - 1) == 13 } then {
				endIdx: endIdx - 1;
			}
			rawLines:add(item: raw:substring(start: start, end: endIdx));
		}
		if { rawLines:length() == 0 } then { rawLines:add(item: ''); }
		lastWrapW: -1;
	}

	## Computes/returns create wrap context (`Highlighter`).
	Function of Highlighter is createWrapContext(){
		return Highlighter();
	}

	## Returns `true` when parallel wrap measurement should use the highlighter context.
	Function of Boolean is usesHighlighterWrap(){
		return false;
	}

	## Returns the [SyntaxTheme] used for highlighter-based wrap measurement.
	Function of SyntaxTheme is wrapSyntaxTheme(){
		return SyntaxTheme();
	}

	## Executes measure line advances in ctx with [hl], [lineStr], [fpx], [mono], ....
	Function is measureLineAdvancesInCtx(Highlighter is hl, String is lineStr, Int is fpx, Boolean is mono, Int is outAdvI32Ptr, Int is scratchPtr){
		DrawContext:shared:measurePrefixAdvances(text: lineStr, pixelHeight: fpx, mono: mono, outAdvI32Ptr: outAdvI32Ptr, scratchPtr: scratchPtr);
	}

	local Function of Boolean is lineHasNonAscii(String is line){
		local Int is len: line:length();
		local Int is i: 0;
		while { i < len } {
			if { (line:byteAt(index: i) & 255) >= 128 } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local held Function of Boolean is lineCannotWrap(String is line, Int is availTextW, Int is maxAsciiW, Int is tabW){
		local Int is len: line:length();
		if { len == 0 } then { return true; }
		if { len * maxAsciiW <= availTextW } then {
			local Int is i: 0;
			local Int is boundW: 0;
			while { i < len } {
				local Int is b: line:byteAt(index: i) & 255;
				if { b >= 128 } then { return false; }
				if { b == 9 } then {
					boundW: boundW + tabW;
				} else {
					boundW: boundW + maxAsciiW;
				}
				if { boundW > availTextW } then { return false; }
				i: i + 1;
			}
			return true;
		}
		return false;
	}

	local Function is wrapLineSingle(
		Highlighter is wrapCtx,
		String is line,
		Int is availTextW,
		Int is fpx,
		Boolean is mono,
		Int is scratchPtr,
		Array of String is outSegs,
		Array of Int is outStarts,
		Int is maxAsciiW: 0,
		Int is tabW: 0
	){
		if { line == '' } then {
			outSegs:add(item: '');
			outStarts:add(item: 0);
			return;
		}
		if { maxAsciiW > 0 && TextView:lineCannotWrap(line: line, availTextW: availTextW, maxAsciiW: maxAsciiW, tabW: tabW) } then {
			outSegs:add(item: line);
			outStarts:add(item: 0);
			return;
		}
		local Int is len: line:length();
		local Int is advBuf: Mem:alloc(bytes: (len + 1) * 4);
		measureLineAdvancesInCtx(hl: wrapCtx, lineStr: line, fpx: fpx, mono: mono, outAdvI32Ptr: advBuf, scratchPtr: scratchPtr);
		local Int is fullW: Mem:loadI32(ptr: advBuf, byteOffset: len * 4);
		if { fullW <= availTextW } then {
			Mem:free(ptr: advBuf);
			outSegs:add(item: line);
			outStarts:add(item: 0);
			return;
		}
		local Int is pos: 0;
		while { pos < len } {
			local Int is segEnd: TextView:findWrapSegEnd(line: line, advBuf: advBuf, pos: pos, len: len, availTextW: availTextW);
			outSegs:add(item: line:substring(start: pos, end: segEnd));
			outStarts:add(item: pos);
			pos: segEnd;
		}
		Mem:free(ptr: advBuf);
	}

	local held Function of Int is findWrapSegEnd(String is line, Int is advBuf, Int is pos, Int is len, Int is availTextW){
		local Int is baseAdv: Mem:loadI32(ptr: advBuf, byteOffset: pos * 4);
		local Int is totalAdv: Mem:loadI32(ptr: advBuf, byteOffset: len * 4);
		if { totalAdv - baseAdv <= availTextW } then { return len; }
		local Int is lo: pos + 1;
		local Int is hi: len - 1;
		local Int is maxFit: pos + 1;
		while { lo <= hi } {
			local Int is mid: lo + (hi - lo) / 2;
			if { Mem:loadI32(ptr: advBuf, byteOffset: mid * 4) - baseAdv <= availTextW } then {
				maxFit: mid;
				lo: mid + 1;
			} else {
				hi: mid - 1;
			}
		}
		local Int is segEnd: maxFit;
		if { segEnd < len } then {
			local Int is si: segEnd - 1;
			while { si >= pos } {
				if { line:byteAt(index: si) == 32 && si + 1 > pos } then {
					return si + 1;
				}
				si: si - 1;
			}
		}
		if { segEnd <= pos } then { return pos + 1; }
		return segEnd;
	}

	local held Function is wrapLineRanges(
		Highlighter is wrapCtx,
		Boolean is useHl,
		SyntaxTheme is syntaxTheme,
		String is line,
		Int is availTextW,
		Int is fpx,
		Boolean is mono,
		Int is scratchPtr,
		Int is slotPtrs,
		Int is slotCounts,
		Int is rIdx,
		Int is maxAsciiW: 0,
		Int is tabW: 0
	){
		if { line == '' || (maxAsciiW > 0 && TextView:lineCannotWrap(line: line, availTextW: availTextW, maxAsciiW: maxAsciiW, tabW: tabW)) } then {
			Mem:storeI32(ptr: slotCounts, byteOffset: rIdx * 4, val: 1);
			Mem:storeI64(ptr: slotPtrs, byteOffset: rIdx * 8, val: 0);
			return;
		}
		local Int is len: line:length();
		local Int is advBuf: Mem:alloc(bytes: (len + 1) * 4);
		if { useHl } then {
			wrapCtx:monoMode: mono;
			wrapCtx:measureLineAdvances(ctx: DrawContext:shared, theme: syntaxTheme, lineStr: line, fpx: fpx, outAdvI32Ptr: advBuf, scratchPtr: scratchPtr);
		} else {
			DrawContext:shared:measurePrefixAdvances(text: line, pixelHeight: fpx, mono: mono, outAdvI32Ptr: advBuf, scratchPtr: scratchPtr);
		}
		local Int is fullW: Mem:loadI32(ptr: advBuf, byteOffset: len * 4);
		if { fullW <= availTextW } then {
			Mem:free(ptr: advBuf);
			Mem:storeI32(ptr: slotCounts, byteOffset: rIdx * 4, val: 1);
			Mem:storeI64(ptr: slotPtrs, byteOffset: rIdx * 8, val: 0);
			return;
		}
		local Int is cap: 16;
		local Int is buf: Mem:alloc(bytes: cap * 8);
		local Int is cnt: 0;
		local Int is pos: 0;
		while { pos < len } {
			local Int is segEnd: TextView:findWrapSegEnd(line: line, advBuf: advBuf, pos: pos, len: len, availTextW: availTextW);
			if { cnt >= cap } then {
				local Int is newCap: cap * 2;
				local Int is newBuf: Mem:alloc(bytes: newCap * 8);
				local Int is ci: 0;
				while { ci < cnt } {
					Mem:storeI32(ptr: newBuf, byteOffset: ci * 8, val: Mem:loadI32(ptr: buf, byteOffset: ci * 8));
					Mem:storeI32(ptr: newBuf, byteOffset: ci * 8 + 4, val: Mem:loadI32(ptr: buf, byteOffset: ci * 8 + 4));
					ci: ci + 1;
				}
				Mem:free(ptr: buf);
				buf: newBuf;
				cap: newCap;
			}
			Mem:storeI32(ptr: buf, byteOffset: cnt * 8, val: pos);
			Mem:storeI32(ptr: buf, byteOffset: cnt * 8 + 4, val: segEnd);
			cnt: cnt + 1;
			pos: segEnd;
		}
		Mem:free(ptr: advBuf);
		Mem:storeI32(ptr: slotCounts, byteOffset: rIdx * 4, val: cnt);
		Mem:storeI64(ptr: slotPtrs, byteOffset: rIdx * 8, val: buf);
	}

	local Function is rebuildDisplayLinesParallel(Int is rcount, Int is availTextW, Int is fpx, Int is maxAsciiW, Int is tabW){
		DrawContext:shared:measureTextWidth(text: ' ', pixelHeight: fpx, mono: monoCached);
		DrawContext:shared:measureTextWidth(text: ' ', pixelHeight: fpx, bold: true, mono: monoCached);
		DrawContext:shared:measureTextWidth(text: ' ', pixelHeight: fpx, italic: true, mono: monoCached);
		DrawContext:shared:measureTextWidth(text: ' ', pixelHeight: fpx, bold: true, italic: true, mono: monoCached);
		DrawContext:shared:measureTextWidth(text: '...', pixelHeight: fpx, mono: monoCached);
		local Int is pw: 0;
		while { pw < rcount } {
			local String is pl: rawLines:get(index: pw);
			if { lineHasNonAscii(line: pl) } then {
				DrawContext:shared:prewarmText(text: pl, mono: monoCached);
			}
			pw: pw + 1;
		}
		local Int is slotPtrs: Mem:alloc(bytes: rcount * 8);
		local Int is slotCounts: Mem:alloc(bytes: rcount * 4);
		local Int is nThreads: Process():threadCount();
		if { nThreads < 2 } then { nThreads: 2; }
		if { nThreads > 8 } then { nThreads: 8; }
		if { nThreads > rcount } then { nThreads: rcount; }
		local Int is baseCount: rcount / nThreads;
		local Int is remCount: rcount % nThreads;
		local Boolean is monoVal: monoCached;
		local Boolean is useHl: usesHighlighterWrap();
		local SyntaxTheme is baseTheme: wrapSyntaxTheme();
		local >>Highlighter<< is wrapCtxQ: ();
		local >>SyntaxTheme<< is wrapThemeQ: ();
		times nThreads { (Int is _ti)
			wrapCtxQ:push(item: createWrapContext());
			wrapThemeQ:push(item: baseTheme:clone());
		}
		local <<Array of String>> is snapLines: rawLines:slice(start: 0, end: rawLines:length());
		Parallel():runScoped(
			threads: nThreads,
			iterations: rcount,
			worker: local Function of Int(Int is tid, Int is cnt){
				local Int is startR: tid * baseCount + if({ tid < remCount }, { tid }, { remCount });
				local Int is endR: startR + cnt;
				local Int is scratch: Mem:alloc(bytes: 8);
				local Highlighter is wrapCtx: wrapCtxQ:pop(default: Highlighter());
				local SyntaxTheme is wrapTheme: wrapThemeQ:pop(default: SyntaxTheme());
				local Int is r: startR;
				while { r < endR } {
					TextView:wrapLineRanges(
						wrapCtx: wrapCtx, useHl: useHl, syntaxTheme: wrapTheme, line: snapLines:get(index: r),
						availTextW: availTextW, fpx: fpx, mono: monoVal,
						scratchPtr: scratch, slotPtrs: slotPtrs, slotCounts: slotCounts, rIdx: r, maxAsciiW: maxAsciiW, tabW: tabW
					);
					r: r + 1;
				}
				wrapCtx:destroy();
				Mem:free(ptr: scratch);
				return 0;
			}
		);
		cachedLineSegs: Array();
		cachedLineStarts: Array();
		local Int is mr: 0;
		while { mr < rcount } {
			local String is line: rawLines:get(index: mr);
			local Int is cnt: Mem:loadI32(ptr: slotCounts, byteOffset: mr * 4);
			local Int is bufPtr: Mem:loadI64(ptr: slotPtrs, byteOffset: mr * 8);
			local Array of String is lineSegs: Array();
			local Array of Int is lineStarts: Array();
			if { bufPtr == 0 } then {
				lineSegs:add(item: line);
				lineStarts:add(item: 0);
				dispLines:add(item: line);
				dispRawLine:add(item: mr);
				dispRawStart:add(item: 0);
			} else {
				local Int is j: 0;
				while { j < cnt } {
					local Int is sp: Mem:loadI32(ptr: bufPtr, byteOffset: j * 8);
					local Int is ep: Mem:loadI32(ptr: bufPtr, byteOffset: j * 8 + 4);
					local String is segStr: line:substring(start: sp, end: ep);
					lineSegs:add(item: segStr);
					lineStarts:add(item: sp);
					dispLines:add(item: segStr);
					dispRawLine:add(item: mr);
					dispRawStart:add(item: sp);
					j: j + 1;
				}
				Mem:free(ptr: bufPtr);
			}
			cachedLineSegs:add(item: lineSegs);
			cachedLineStarts:add(item: lineStarts);
			mr: mr + 1;
		}
		Mem:free(ptr: slotPtrs);
		Mem:free(ptr: slotCounts);
		lastWrapW: availTextW;
		lastWrapFpx: fpx;
	}

	local Function is rebuildDisplayLines(Int is availTextW, Int is fpx){
		dispLines: Array();
		dispRawLine: Array();
		dispRawStart: Array();
		maxDispW: 0;
		local Int is rcount: rawLines:length();
		local Int is maxAsciiW: DrawContext:shared:measureTextWidth(text: 'W', pixelHeight: fpx, bold: true, mono: monoCached) + 2;
		if { maxAsciiW < fpx / 2 } then { maxAsciiW: fpx / 2; }
		if { maxAsciiW < 4 } then { maxAsciiW: 4; }
		local Int is tabW: DrawContext:shared:measureTextWidth(text: "\t", pixelHeight: fpx, bold: true, mono: monoCached) + 2;
		if { tabW < maxAsciiW * 2 } then { tabW: maxAsciiW * 2; }
		if { wrapCached && availTextW > fpx && rcount >= 64 } then {
			rebuildDisplayLinesParallel(rcount: rcount, availTextW: availTextW, fpx: fpx, maxAsciiW: maxAsciiW, tabW: tabW);
			return;
		}

		cachedLineSegs: Array();
		cachedLineStarts: Array();
		local Highlighter is seqWrapCtx: createWrapContext();
		local Int is r: 0;
		while { r < rcount } {
			local String is line: rawLines:get(index: r);
			local Array of String is lineSegs: Array();
			local Array of Int is lineStarts: Array();
			if { !wrapCached || availTextW <= fpx || line == '' } then {
				lineSegs:add(item: line);
				lineStarts:add(item: 0);
				dispLines:add(item: line);
				dispRawLine:add(item: r);
				dispRawStart:add(item: 0);
				if { !wrapCached && !TextView:lineCannotWrap(line: line, availTextW: maxDispW, maxAsciiW: maxAsciiW, tabW: tabW) } then {
					local Int is lw: measureStr(s: line, fpx: fpx);
					if { lw > maxDispW } then { maxDispW: lw; }
				}
			} else {
				wrapLineSingle(
					wrapCtx: seqWrapCtx,
					line: line,
					availTextW: availTextW,
					fpx: fpx,
					mono: monoCached,
					scratchPtr: 0,
					outSegs: lineSegs,
					outStarts: lineStarts,
					maxAsciiW: maxAsciiW,
					tabW: tabW
				);
				local Int is j: 0;
				while { j < lineSegs:length() } {
					dispLines:add(item: lineSegs:get(index: j));
					dispRawLine:add(item: r);
					dispRawStart:add(item: lineStarts:get(index: j));
					j: j + 1;
				}
			}
			cachedLineSegs:add(item: lineSegs);
			cachedLineStarts:add(item: lineStarts);
			r: r + 1;
		}
		seqWrapCtx:destroy();
		lastWrapW: availTextW;
		lastWrapFpx: fpx;
	}

	local Function of String is joinRawLines(){
		local Int is n: rawLines:length();
		if { n == 0 } then { return ''; }
		if { n == 1 } then { return rawLines:get(index: 0); }
		local Int is totalBytes: n - 1;
		local Int is i: 0;
		while { i < n } {
			totalBytes: totalBytes + rawLines:get(index: i):length();
			i: i + 1;
		}
		if { totalBytes <= 0 } then { return ''; }
		local Int is buf: Mem:alloc(bytes: totalBytes + 1);
		if { buf == 0 } then { return ''; }
		local Int is pos: 0;
		i: 0;
		while { i < n } {
			if { i > 0 } then {
				Mem:storeByte(ptr: buf, byteOffset: pos, val: 10);
				pos: pos + 1;
			}
			local String is ln: rawLines:get(index: i);
			local Int is sAddr: Mem:objToAddr(obj: ln);
			if { sAddr != 0 } then {
				local Int is dAddr: Mem:loadI64(ptr: sAddr, byteOffset: 0);
				local Int is slen: Mem:loadI64(ptr: sAddr, byteOffset: 8);
				if { dAddr != 0 && slen > 0 } then {
					Mem:copy(dst: buf + pos, src: dAddr, bytes: slen);
					pos: pos + slen;
				}
			}
			i: i + 1;
		}
		local String is out: Mem:strFromBytes(srcAddr: buf, len: pos);
		Mem:free(ptr: buf);
		return out;
	}

	local Function is notifyEdited(Boolean is keepWrapCache: false){
		local String is joined: joinRawLines();
		if { !keepWrapCache } then {
			lastWrapW: -1;
		}
		ignoreSelfEmit: true;
		text:emit(value: joined);
		local Function is cb: onTextChange;
		cb(joined);
		emitCursorStatus();
		caret:resetBlink();
		markLayoutDirty();
	}

	local Function of Int is findFirstDispForRaw(Int is rawIdx){
		local Int is n: dispRawLine:length();
		local Int is lo: 0;
		local Int is hi: n - 1;
		local Int is ans: -1;
		while { lo <= hi } {
			local Int is mid: lo + (hi - lo) / 2;
			local Int is v: dispRawLine:get(index: mid);
			if { v >= rawIdx } then {
				if { v == rawIdx } then { ans: mid; }
				hi: mid - 1;
			} else {
				lo: mid + 1;
			}
		}
		return ans;
	}

	local Function of Boolean is updateUnwrappedEditCache(Int is sl, Int is el, Int is newEndLine){
		local Int is rc: rawLines:length();
		if { sl == el && newEndLine == sl && dispLines:length() == rc } then {
			local String is edited: rawLines:get(index: sl);
			dispLines:set(index: sl, item: edited);
			if { cachedLineSegs:length() == rc } then {
				cachedLineSegs:set(index: sl, item: Array([edited]));
				cachedLineStarts:set(index: sl, item: Array([0]));
			}
			local Int is lw: measureStr(s: edited, fpx: lastWrapFpx);
			if { lw > maxDispW } then { maxDispW: lw; }
			return true;
		}
		dispLines: Array();
		dispRawLine: Array();
		dispRawStart: Array();
		cachedLineSegs: Array();
		cachedLineStarts: Array();
		local Int is r: 0;
		while { r < rc } {
			local String is ln: rawLines:get(index: r);
			dispLines:add(item: ln);
			dispRawLine:add(item: r);
			dispRawStart:add(item: 0);
			cachedLineSegs:add(item: Array([ln]));
			cachedLineStarts:add(item: Array([0]));
			if { r >= sl && r <= newEndLine } then {
				local Int is lw: measureStr(s: ln, fpx: lastWrapFpx);
				if { lw > maxDispW } then { maxDispW: lw; }
			}
			r: r + 1;
		}
		return true;
	}

	local Function of Boolean is updateWrapCacheForEdit(Int is sl, Int is el, Int is newEndLine){
		if { lastWrapW < 0 || lastWrapFpx <= 0 } then { return false; }
		if { !wrapCached } then {
			return updateUnwrappedEditCache(sl: sl, el: el, newEndLine: newEndLine);
		}
		if { lastWrapW <= lastWrapFpx || cachedLineSegs:length() == 0 } then { return false; }
		local Int is maxAsciiW: DrawContext:shared:measureTextWidth(text: 'W', pixelHeight: lastWrapFpx, bold: true, mono: monoCached) + 2;
		if { maxAsciiW < lastWrapFpx / 2 } then { maxAsciiW: lastWrapFpx / 2; }
		if { maxAsciiW < 4 } then { maxAsciiW: 4; }
		local Int is tabW: DrawContext:shared:measureTextWidth(text: "\t", pixelHeight: lastWrapFpx, bold: true, mono: monoCached) + 2;
		if { tabW < maxAsciiW * 2 } then { tabW: maxAsciiW * 2; }
		local Highlighter is editWrapCtx: createWrapContext();

		if { sl == el && newEndLine == sl && cachedLineSegs:length() == rawLines:length() } then {
			local Array of String is segs: Array();
			local Array of Int is starts: Array();
			wrapLineSingle(
				wrapCtx: editWrapCtx,
				line: rawLines:get(index: sl),
				availTextW: lastWrapW,
				fpx: lastWrapFpx,
				mono: monoCached,
				scratchPtr: 0,
				outSegs: segs,
				outStarts: starts,
				maxAsciiW: maxAsciiW,
				tabW: tabW
			);
			local Int is oldCnt: cachedLineSegs:get(index: sl):length();
			cachedLineSegs:set(index: sl, item: segs);
			cachedLineStarts:set(index: sl, item: starts);
			if { segs:length() == oldCnt } then {
				local Int is baseDisp: findFirstDispForRaw(rawIdx: sl);
				if { baseDisp >= 0 && baseDisp + oldCnt <= dispLines:length() } then {
					local Int is k: 0;
					while { k < oldCnt } {
						dispLines:set(index: baseDisp + k, item: segs:get(index: k));
						dispRawStart:set(index: baseDisp + k, item: starts:get(index: k));
						k: k + 1;
					}
					editWrapCtx:destroy();
					return true;
				}
			}
			dispLines: Array();
			dispRawLine: Array();
			dispRawStart: Array();
			local Int is rr: 0;
			while { rr < cachedLineSegs:length() } {
				local Array of String is rSegs: cachedLineSegs:get(index: rr);
				local Array of Int is rStarts: cachedLineStarts:get(index: rr);
				local Int is jj: 0;
				while { jj < rSegs:length() } {
					dispLines:add(item: rSegs:get(index: jj));
					dispRawLine:add(item: rr);
					dispRawStart:add(item: rStarts:get(index: jj));
					jj: jj + 1;
				}
				rr: rr + 1;
			}
			editWrapCtx:destroy();
			return true;
		}

		local Array of Array of String is nextSegs: Array();
		local Array of Array of Int is nextStarts: Array();
		local Int is i: 0;
		while { i < sl && i < cachedLineSegs:length() } {
			nextSegs:add(item: cachedLineSegs:get(index: i));
			nextStarts:add(item: cachedLineStarts:get(index: i));
			i: i + 1;
		}
		local Int is ni: sl;
		while { ni <= newEndLine && ni < rawLines:length() } {
			local Array of String is segs: Array();
			local Array of Int is starts: Array();
			wrapLineSingle(
				wrapCtx: editWrapCtx,
				line: rawLines:get(index: ni),
				availTextW: lastWrapW,
				fpx: lastWrapFpx,
				mono: monoCached,
				scratchPtr: 0,
				outSegs: segs,
				outStarts: starts,
				maxAsciiW: maxAsciiW,
				tabW: tabW
			);
			nextSegs:add(item: segs);
			nextStarts:add(item: starts);
			ni: ni + 1;
		}
		i: el + 1;
		while { i < cachedLineSegs:length() } {
			nextSegs:add(item: cachedLineSegs:get(index: i));
			nextStarts:add(item: cachedLineStarts:get(index: i));
			i: i + 1;
		}
		editWrapCtx:destroy();
		if { nextSegs:length() != rawLines:length() } then { return false; }
		cachedLineSegs: nextSegs;
		cachedLineStarts: nextStarts;

		dispLines: Array();
		dispRawLine: Array();
		dispRawStart: Array();
		local Int is r: 0;
		while { r < cachedLineSegs:length() } {
			local Array of String is rSegs: cachedLineSegs:get(index: r);
			local Array of Int is rStarts: cachedLineStarts:get(index: r);
			local Int is j: 0;
			while { j < rSegs:length() } {
				dispLines:add(item: rSegs:get(index: j));
				dispRawLine:add(item: r);
				dispRawStart:add(item: rStarts:get(index: j));
				j: j + 1;
			}
			r: r + 1;
		}
		return true;
	}

	local Function of Boolean is hasNonEmptySelection(){
		return hasSelection && (selAnchorLine != cursorLine || selAnchorCol != cursorCol);
	}

	local Function of Array of Int is orderedSelection(){
		return TextDocument():orderedRange(anchorLine: selAnchorLine, anchorCol: selAnchorCol, curLine: cursorLine, curCol: cursorCol);
	}

	## Returns the currently highlighted text, or `''` if nothing is selected.
	Function of String is selectedText(){
		if { !hasNonEmptySelection() } then { return ''; }
		local Array of Int is r: orderedSelection();
		local TextDocument is doc: ();
		doc:lines: rawLines;
		return doc:extractRange(sl: r:get(index: 0), sc: r:get(index: 1), el: r:get(index: 2), ec: r:get(index: 3));
	}

	## Computes/returns undo history (`UndoHistory`).
	Function of UndoHistory is undoHistory(){ return history; }
	## Sets undo history using [next].
	Function is setUndoHistory(UndoHistory is next){ history: next; }
	## Sets undo limit using [maxSteps].
	Function is setUndoLimit(Int is maxSteps){ history:setLimit(maxSteps: maxSteps); }
	## Sets undo pause ms using [ms].
	Function is setUndoPauseMs(Int is ms){ history:setPauseMs(ms: ms); }
	## Executes clear undo history.
	Function is clearUndoHistory(){ history:clear(); }
	## Returns `true` when can undo.
	Function of Boolean is canUndo(){ return history:canUndo(); }
	## Returns `true` when can redo.
	Function of Boolean is canRedo(){ return history:canRedo(); }

	local Function of Array of Int is spanEndForText(Int is startLine, Int is startCol, String is text){
		return TextDocument():spanEndForText(startLine: startLine, startCol: startCol, text: text);
	}

	local Function of Boolean is applySpanEdit(Int is sl, Int is sc, Int is el, Int is ec, String is replacement, Boolean is notify: true){
		local TextDocument is doc: ();
		doc:lines: rawLines;
		local Array of Int is res: doc:applySpanEdit(sl: sl, sc: sc, el: el, ec: ec, replacement: replacement);
		rawLines: doc:lines;
		cursorLine: res:get(index: 0);
		cursorCol: res:get(index: 1);
		local Int is csl: res:get(index: 2);
		local Int is cel: res:get(index: 3);
		hasSelection: false;
		local Boolean is kept: updateWrapCacheForEdit(sl: csl, el: cel, newEndLine: cursorLine);
		if { notify } then {
			notifyEdited(keepWrapCache: kept);
		}
		return kept;
	}

	## Performs undo, returning `true` on success.
	Function of Boolean is undo(){
		if { readOnly:current() || !history:canUndo() } then { return false; }
		local TextEditOp is op: history:stepUndo();
		local Array of Int is endPos: spanEndForText(startLine: op:line, startCol: op:col, text: op:insertedText);
		applySpanEdit(sl: op:line, sc: op:col, el: endPos:get(index: 0), ec: endPos:get(index: 1), replacement: op:deletedText);
		cursorLine: op:beforeLine;
		cursorCol: op:beforeCol;
		selAnchorLine: op:beforeAnchorLine;
		selAnchorCol: op:beforeAnchorCol;
		hasSelection: op:beforeHasSel;
		emitCursorStatus();
		return true;
	}

	## Performs redo, returning `true` on success.
	Function of Boolean is redo(){
		if { readOnly:current() || !history:canRedo() } then { return false; }
		local TextEditOp is op: history:stepRedo();
		local Array of Int is endPos: spanEndForText(startLine: op:line, startCol: op:col, text: op:deletedText);
		applySpanEdit(sl: op:line, sc: op:col, el: endPos:get(index: 0), ec: endPos:get(index: 1), replacement: op:insertedText);
		cursorLine: op:afterLine;
		cursorCol: op:afterCol;
		selAnchorLine: op:afterAnchorLine;
		selAnchorCol: op:afterAnchorCol;
		hasSelection: op:afterHasSel;
		emitCursorStatus();
		return true;
	}

	## Executes restore history index with [index].
	Function is restoreHistoryIndex(Int is index){
		local Int is target: Math:clamp(val: index, minVal: 0, maxVal: history:count());
		while { history:cursor > target } { undo(); }
		while { history:cursor < target } { redo(); }
	}

	local Function is replaceSelection(String is replacement, Int is editKind: 0){
		if { readOnly:current() } then { return; }
		local Int is beforeL: cursorLine;
		local Int is beforeC: cursorCol;
		local Int is beforeAL: selAnchorLine;
		local Int is beforeAC: selAnchorCol;
		local Boolean is beforeSel: hasSelection;
		local Int is sl: cursorLine;
		local Int is sc: cursorCol;
		local Int is el: cursorLine;
		local Int is ec: cursorCol;
		local String is deleted: '';
		if { hasNonEmptySelection() } then {
			local Array of Int is r: orderedSelection();
			sl: r:get(index: 0);
			sc: r:get(index: 1);
			el: r:get(index: 2);
			ec: r:get(index: 3);
			deleted: selectedText();
		}
		if { deleted == '' && replacement == '' } then { return; }
		local Boolean is kept: applySpanEdit(sl: sl, sc: sc, el: el, ec: ec, replacement: replacement, notify: false);
		history:record(op: TextEditOp(
			line: sl,
			col: sc,
			deletedText: deleted,
			insertedText: replacement,
			kind: editKind,
			beforeLine: beforeL,
			beforeCol: beforeC,
			beforeAnchorLine: beforeAL,
			beforeAnchorCol: beforeAC,
			beforeHasSel: beforeSel,
			afterLine: cursorLine,
			afterCol: cursorCol,
			afterAnchorLine: selAnchorLine,
			afterAnchorCol: selAnchorCol,
			afterHasSel: hasSelection
		));
		notifyEdited(keepWrapCache: kept);
	}

	## Returns the number of raw lines in the document.
	Function of Int is lineCount(){ return rawLines:length(); }
	## Returns the raw text of 0-based line [index], or `''` if out of bounds.
	Function of String is lineText(Int is index){
		if { index < 0 || index >= rawLines:length() } then { return ''; }
		return rawLines:get(index: index);
	}
	## Returns the 0-based cursor line index.
	Function of Int is getCursorLine(){ return cursorLine; }
	## Returns the 0-based byte offset of the cursor on the current line.
	Function of Int is getCursorCol(){ return cursorCol; }

	## Scrolls any enclosing [ScrollView] so the current cursor line is visible.
	Function is ensureCursorVisible(){
		local Int is dispIdx: 0;
		local Int is count: dispRawLine:length();
		local Int is i: 0;
		while { i < count } {
			local Int is rl: dispRawLine:get(index: i);
			local Int is rs: dispRawStart:get(index: i);
			if { rl < cursorLine || (rl == cursorLine && rs <= cursorCol) } then {
				dispIdx: i;
			}
			i++;
		}
		local Int is fpx: fontPx();
		local Int is rowH: rowHeightPx(fpx: fpx, gapPx: gapPxVal());
		local Int is padPx: padPxVal();
		local Int is targetY: bounds:y + padPx + dispIdx * rowH;
		notifyParentEnsureVisible(targetBounds: Rect(x: bounds:x, y: targetY, width: 40, height: rowH));
	}

	## Selects the character span from ([startLine], [startCol]) to ([endLine], [endCol]) and scrolls it into view.
	Function is selectRange(Int is startLine, Int is startCol, Int is endLine, Int is endCol){
		local Int is maxL: Math:max(a: rawLines:length() - 1, b: 0);
		local Int is sl: Math:clamp(val: startLine, minVal: 0, maxVal: maxL);
		local Int is el: Math:clamp(val: endLine, minVal: 0, maxVal: maxL);
		local Int is sc: Math:clamp(val: startCol, minVal: 0, maxVal: rawLines:get(index: sl):length());
		local Int is ec: Math:clamp(val: endCol, minVal: 0, maxVal: rawLines:get(index: el):length());
		selAnchorLine: sl;
		selAnchorCol: sc;
		cursorLine: el;
		cursorCol: ec;
		hasSelection: (sl != el || sc != ec);
		emitCursorStatus();
		caret:resetBlink();
		ensureCursorVisible();
		invalidate();
	}

	## Replaces the character span from ([startLine], [startCol]) to ([endLine], [endCol]) as an undoable edit.
	Function is replaceRange(Int is startLine, Int is startCol, Int is endLine, Int is endCol, String is replacement){
		selectRange(startLine: startLine, startCol: startCol, endLine: endLine, endCol: endCol);
		replaceSelection(replacement: replacement);
		ensureCursorVisible();
	}

	## Returns `true` when has selected text.
	Function of Boolean is hasSelectedText(){
		return hasNonEmptySelection();
	}

	## Returns `true` when has clipboard text.
	Function of Boolean is hasClipboardText(){
		if { clipboardText != '' } then { return true; }
		local Function of String is readFn: onClipboardRead;
		if { readFn() != '' } then { return true; }
		return TextEditUtil:shared:readClipboard() != '';
	}

	## Computes/returns copy selection (`String`).
	Function of String is copySelection(){
		local String is sel: selectedText();
		if { sel != '' } then {
			clipboardText: sel;
			TextEditUtil:shared:writeClipboard(text: sel);
			local Function is writeFn: onClipboardWrite;
			writeFn(sel);
		}
		return clipboardText;
	}

	## Computes/returns cut selection (`String`).
	Function of String is cutSelection(){
		if { readOnly:current() } then { return ''; }
		local String is sel: selectedText();
		if { sel == '' } then { return ''; }
		clipboardText: sel;
		TextEditUtil:shared:writeClipboard(text: sel);
		local Function is writeFn: onClipboardWrite;
		writeFn(sel);
		replaceSelection(replacement: '');
		return clipboardText;
	}

	## Executes paste text with [clip].
	Function is pasteText(String is clip: ''){
		if { readOnly:current() } then { return; }
		local String is src: clip;
		if { src == '' } then {
			local Function of String is readFn: onClipboardRead;
			src: readFn();
		}
		if { src == '' } then { src: TextEditUtil:shared:readClipboard(); }
		if { src == '' } then { src: clipboardText; }
		if { src == '' } then { return; }
		replaceSelection(replacement: src);
	}

	## Executes select all.
	Function is selectAll(){
		if { rawLines:length() == 0 } then { return; }
		selAnchorLine: 0;
		selAnchorCol: 0;
		cursorLine: rawLines:length() - 1;
		cursorCol: rawLines:get(index: cursorLine):length();
		hasSelection: true;
		emitCursorStatus();
		caret:resetBlink();
	}

	local Function is moveCursor(Int is line, Int is col, Boolean is extendSel){
		if { !extendSel } then {
			hasSelection: false;
		} else {
			if { !hasSelection } then {
				selAnchorLine: cursorLine;
				selAnchorCol: cursorCol;
				hasSelection: true;
			}
		}
		local Int is maxLine: rawLines:length() - 1;
		if { maxLine < 0 } then { maxLine: 0; }
		local Int is nl: line;
		if { nl < 0 } then { nl: 0; }
		if { nl > maxLine } then { nl: maxLine; }
		local String is targetLine: rawLines:get(index: nl);
		local Int is maxCol: targetLine:length();
		local Int is nc: col;
		if { nc < 0 } then { nc: 0; }
		if { nc > maxCol } then { nc: maxCol; }
		nc: TextEditUtil:shared:snapToRuneStart(text: targetLine, bytePos: nc);
		cursorLine: nl;
		cursorCol: nc;
		if { extendSel && selAnchorLine == cursorLine && selAnchorCol == cursorCol } then {
			hasSelection: false;
		}
		emitCursorStatus();
		caret:resetBlink();
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is blinkActive: caret:stepBlink(nowMs: nowMs, active: focused);
		local Boolean is repActive: if({ keyRepeat:active }, {
			keyRepeat:step(
				nowMs: nowMs,
				delayMs: activeTheme:sizes:keyRepeatDelayMs,
				intervalMs: activeTheme:sizes:keyRepeatIntervalMs,
				onRepeatKey: local Function(Int is k, Int is m){
					handleKey(key: k, mods: m);
				},
				onRepeatChar: local Function(Int is cp, Int is m){
					insertCodePoint(codepoint: cp, mods: m);
				}
			)
		}, { false });
		return blinkActive || repActive;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is fpx: fontPx();
		local Int is gapPx: gapPxVal();
		local Int is padPx: padPxVal();
		local Int is gw: gutterWidthPx(fpx: fpx);
		local Int is layoutMaxW: if({ c:maxW >= 1000000 && c:minW > 0 }, { c:minW }, { c:maxW });
		local Int is availTextW: layoutMaxW - gw - padPx * 2;
		if { availTextW < fpx } then { availTextW: fpx; }
		if { lastWrapW == -1 || (wrapCached && (lastWrapW != availTextW || lastWrapFpx != fpx)) } then {
			rebuildDisplayLines(availTextW: availTextW, fpx: fpx);
		}

		local Int is rowH: rowHeightPx(fpx: fpx, gapPx: gapPx);
		local Int is totalH: padPx * 2 + dispLines:length() * rowH;
		local Int is neededW: gw + padPx * 2 + maxDispW;
		local Int is outW: if({ c:maxW >= 1000000 }, {
			if({ neededW > c:minW }, { neededW }, { c:minW })
		}, {
			if({ !wrapCached && neededW > c:maxW }, { neededW }, { c:maxW })
		});
		local Int is outH: if({ c:minH > totalH }, { c:minH }, { totalH });
		return Size(width: outW, height: outH);
	}

	local Function of Boolean is isPosInSelection(Int is rLine, Int is rCol){
		if { !hasNonEmptySelection() } then { return false; }
		local Array of Int is r: orderedSelection();
		local Int is sl: r:get(index: 0);
		local Int is sc: r:get(index: 1);
		local Int is el: r:get(index: 2);
		local Int is ec: r:get(index: 3);
		if { rLine < sl || rLine > el } then { return false; }
		if { rLine == sl && rCol < sc } then { return false; }
		if { rLine == el && rCol > ec } then { return false; }
		return true;
	}

	local Function of Array of Int is hitTestLineCol(Int is x, Int is y, Boolean is requireInside){
		if { requireInside && !bounds:contains(px: x, py: y) } then {
			return Array();
		}
		local Int is fpx: fontPx();
		local Int is gapPx: gapPxVal();
		local Int is padPx: padPxVal();
		local Int is rowH: rowHeightPx(fpx: fpx, gapPx: gapPx);
		local Int is gw: gutterWidthPx(fpx: fpx);
		if { requireInside && lineNumsCached && gw > 0 && x < bounds:x + gw } then {
			return Array();
		}
		local Int is count: dispLines:length();
		if { count == 0 || rowH <= 0 } then { return Array(); }

		local Int is dispIdx: (y - (bounds:y + padPx)) / rowH;
		if { dispIdx < 0 } then { dispIdx: 0; }
		if { dispIdx >= count } then { dispIdx: count - 1; }

		local Int is relX: x - (bounds:x + gw + padPx);
		local String is seg: dispLines:get(index: dispIdx);
		local Int is bestCol: 0;
		if { relX > 0 && seg:length() > 0 } then {
			local Int is lo: 1;
			local Int is hi: seg:length();
			local Int is geIdx: seg:length();
			while { lo <= hi } {
				local Int is mid: lo + (hi - lo) / 2;
				local Int is mIdx: TextEditUtil:shared:snapToRuneStart(text: seg, bytePos: mid);
				local Int is mw: measureLinePrefix(ctx: DrawContext:shared, lineStr: seg, col: mIdx, fpx: fpx);
				if { mw >= relX } then {
					geIdx: mIdx;
					hi: mid - 1;
				} else {
					lo: mid + 1;
				}
			}
			local Int is prevIdx: TextEditUtil:shared:prevRuneBytePos(text: seg, bytePos: geIdx);
			local Int is wGe: measureLinePrefix(ctx: DrawContext:shared, lineStr: seg, col: geIdx, fpx: fpx);
			local Int is wPrev: if({ prevIdx > 0 }, { measureLinePrefix(ctx: DrawContext:shared, lineStr: seg, col: prevIdx, fpx: fpx) }, { 0 });
			local Int is dGe: if({ wGe >= relX }, { wGe - relX }, { relX - wGe });
			local Int is dPrev: if({ wPrev >= relX }, { wPrev - relX }, { relX - wPrev });
			bestCol: if({ dGe <= dPrev }, { geIdx }, { prevIdx });
		}
		local Int is rLine: dispRawLine:get(index: dispIdx);
		local Int is rCol: dispRawStart:get(index: dispIdx) + bestCol;
		return Array([rLine, rCol]);
	}

	local Function is selectWordAt(Int is rLine, Int is rCol){
		if { rLine < 0 || rLine >= rawLines:length() } then { return; }
		local String is ln: rawLines:get(index: rLine);
		if { ln:length() == 0 } then {
			moveCursor(line: rLine, col: 0, extendSel: false);
			return;
		}
		selAnchorLine: rLine;
		selAnchorCol: TextEditUtil:shared:wordStartAt(text: ln, pos: rCol);
		cursorLine: rLine;
		cursorCol: TextEditUtil:shared:wordEndAt(text: ln, pos: rCol);
		hasSelection: true;
		emitCursorStatus();
		caret:resetBlink();
	}

	local Function is selectLineAt(Int is rLine){
		if { rLine < 0 || rLine >= rawLines:length() } then { return; }
		local String is ln: rawLines:get(index: rLine);
		selAnchorLine: rLine;
		selAnchorCol: 0;
		cursorLine: rLine;
		cursorCol: ln:length();
		hasSelection: ln:length() > 0;
		emitCursorStatus();
		caret:resetBlink();
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return true; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){
		focused: next;
		if { next } then {
			caret:resetBlink();
		} else {
			selectingDrag: false;
			draggingSelection: false;
			didDragSelectionMove: false;
			keyRepeat:clear();
			caret:clearFocus();
		}
	}

	## Computes/returns cursor at (`Int`) from [x], [y].
	replace Function of Int is cursorAt(Int is x, Int is y){
		if { !visible || !containsPoint(x: x, y: y) } then { return 0; }
		local Int is gw: gutterWidthPx(fpx: fontPx());
		if { lineNumsCached && gw > 0 && x < bounds:x + gw } then { return 0; }
		return 1;
	}

	local Function of Int is hitTestGutterLine(Int is x, Int is y){
		if { !lineNumsCached || !bounds:contains(px: x, py: y) } then { return -1; }
		local Int is fpx: fontPx();
		local Int is gw: gutterWidthPx(fpx: fpx);
		if { gw <= 0 || x >= bounds:x + gw } then { return -1; }
		local Int is rowH: rowHeightPx(fpx: fpx, gapPx: gapPxVal());
		if { rowH <= 0 || dispLines:length() == 0 } then { return -1; }
		local Int is dy: y - (bounds:y + padPxVal());
		if { dy < 0 } then { return -1; }
		local Int is dIdx: dy / rowH;
		if { dIdx < 0 || dIdx >= dispRawLine:length() } then { return -1; }
		return dispRawLine:get(index: dIdx);
	}

	local Function of Boolean is handlePress(Int is x, Int is y, Int is mods){
		if { !isPointClippedVisible(x: x, y: y) } then { return false; }
		local Int is gLine: hitTestGutterLine(x: x, y: y);
		if { gLine >= 0 } then {
			local Function(Int) is gcb: onGutterClick;
			gcb(gLine);
			return true;
		}
		if { !focused } then { return false; }
		local Array of Int is pos: hitTestLineCol(x: x, y: y, requireInside: !selectingDrag);
		if { pos:length() < 2 } then { return false; }
		local Int is rLine: pos:get(index: 0);
		local Int is rCol: pos:get(index: 1);
		if { (mods & 1) != 0 } then {
			clickStreak: 1;
			lastClickMs: 0;
			selectingDrag: true;
			moveCursor(line: rLine, col: rCol, extendSel: true);
			return true;
		}
		local Int is nowMs: Time():monotonicMs();
		local Int is dCol: if({ rCol >= lastClickCol }, { rCol - lastClickCol }, { lastClickCol - rCol });
		if { lastClickMs > 0 && (nowMs - lastClickMs) <= 450 && rLine == lastClickLine && dCol <= 2 } then {
			clickStreak: clickStreak + 1;
			if { clickStreak > 3 } then { clickStreak: 1; }
		} else {
			clickStreak: 1;
		}
		lastClickMs: nowMs;
		lastClickLine: rLine;
		lastClickCol: rCol;
		if { clickStreak == 2 } then {
			selectingDrag: false;
			selectWordAt(rLine: rLine, rCol: rCol);
			return true;
		}
		if { clickStreak == 3 } then {
			selectingDrag: false;
			selectLineAt(rLine: rLine);
			return true;
		}
		if { !readOnly:current() && isPosInSelection(rLine: rLine, rCol: rCol) } then {
			draggingSelection: true;
			didDragSelectionMove: false;
			dragDropLine: rLine;
			dragDropCol: rCol;
			selectingDrag: false;
			return true;
		}
		selectingDrag: true;
		moveCursor(line: rLine, col: rCol, extendSel: false);
		return true;
	}

	local Function of Boolean is handleDrag(Int is x, Int is y){
		if { !focused || !isPointClippedVisible(x: x, y: y) } then {
			selectingDrag: false;
			draggingSelection: false;
			didDragSelectionMove: false;
			return false;
		}
		if { draggingSelection } then {
			local Array of Int is pos: hitTestLineCol(x: x, y: y, requireInside: false);
			if { pos:length() == 2 } then {
				didDragSelectionMove: true;
				dragDropLine: pos:get(index: 0);
				dragDropCol: pos:get(index: 1);
			}
			return true;
		}
		if { !selectingDrag } then { return false; }
		local Array of Int is pos: hitTestLineCol(x: x, y: y, requireInside: false);
		if { pos:length() == 2 } then {
			moveCursor(line: pos:get(index: 0), col: pos:get(index: 1), extendSel: true);
		}
		return true;
	}

	local Function of Boolean is handleRelease(){
		local Boolean is wasDragging: selectingDrag || draggingSelection;
		selectingDrag: false;
		if { draggingSelection } then {
			draggingSelection: false;
			local Boolean is moved: didDragSelectionMove;
			local Int is dl: dragDropLine;
			local Int is dc: dragDropCol;
			didDragSelectionMove: false;
			dragDropLine: -1;
			dragDropCol: -1;
			if { !moved } then {
				if { dl >= 0 } then { moveCursor(line: dl, col: dc, extendSel: false); }
				return true;
			}
			if { dl < 0 || isPosInSelection(rLine: dl, rCol: dc) || readOnly:current() } then {
				return true;
			}
			local Array of Int is r: orderedSelection();
			local Int is sl: r:get(index: 0);
			local Int is sc: r:get(index: 1);
			local Int is el: r:get(index: 2);
			local Int is ec: r:get(index: 3);
			local String is movedText: selectedText();
			if { movedText == '' } then { return true; }
			local Int is beforeL: cursorLine;
			local Int is beforeC: cursorCol;
			local Int is beforeAL: selAnchorLine;
			local Int is beforeAC: selAnchorCol;
			local Boolean is beforeSel: hasSelection;
			local Int is tl: dl;
			local Int is tc: dc;
			if { dl > el || (dl == el && dc > ec) } then {
				tl: dl - (el - sl);
				if { dl == el } then {
					tc: sc + (dc - ec);
				}
			}
			applySpanEdit(sl: sl, sc: sc, el: el, ec: ec, replacement: '', notify: false);
			history:record(op: TextEditOp(
				line: sl, col: sc,
				deletedText: movedText, insertedText: '', kind: 0,
				beforeLine: beforeL, beforeCol: beforeC,
				beforeAnchorLine: beforeAL, beforeAnchorCol: beforeAC, beforeHasSel: beforeSel,
				afterLine: cursorLine, afterCol: cursorCol,
				afterAnchorLine: selAnchorLine, afterAnchorCol: selAnchorCol, afterHasSel: hasSelection
			));
			local Int is midL: cursorLine;
			local Int is midC: cursorCol;
			local Boolean is kept: applySpanEdit(sl: tl, sc: tc, el: tl, ec: tc, replacement: movedText, notify: false);
			selAnchorLine: tl;
			selAnchorCol: tc;
			hasSelection: true;
			history:record(op: TextEditOp(
				line: tl, col: tc,
				deletedText: '', insertedText: movedText, kind: 0,
				beforeLine: midL, beforeCol: midC,
				beforeAnchorLine: midL, beforeAnchorCol: midC, beforeHasSel: false,
				afterLine: cursorLine, afterCol: cursorCol,
				afterAnchorLine: tl, afterAnchorCol: tc, afterHasSel: true
			));
			notifyEdited(keepWrapCache: kept);
			return true;
		}
		return wasDragging;
	}

	local Function of Boolean is handleKey(Int is key, Int is mods){
		if { !focused } then { return false; }
		local Boolean is shift: KeyMod:hasShift(mods: mods);
		local Boolean is ctrl: KeyMod:hasCtrl(mods: mods) || KeyMod:hasSuper(mods: mods);

		if { ctrl } then {
			if { key == 97 || key == 65 || key == 1 } then { selectAll(); return true; }
			if { key == 99 || key == 67 || key == 3 } then { copySelection(); return true; }
			if { key == 120 || key == 88 || key == 24 } then { cutSelection(); return true; }
			if { key == 118 || key == 86 || key == 22 } then { pasteText(); return true; }
			if { key == 122 || key == 90 || key == 26 } then {
				if { shift } then { redo(); } else { undo(); }
				return true;
			}
			if { key == 121 || key == 89 || key == 25 } then { redo(); return true; }
			return false;
		}

		if { key == KeyCode:LEFT } then {
			if { cursorCol > 0 } then {
				local Int is prevCol: TextEditUtil:shared:prevRuneBytePos(text: rawLines:get(index: cursorLine), bytePos: cursorCol);
				moveCursor(line: cursorLine, col: prevCol, extendSel: shift);
			} else {
				if { cursorLine > 0 } then {
					local Int is prevLen: rawLines:get(index: cursorLine - 1):length();
					moveCursor(line: cursorLine - 1, col: prevLen, extendSel: shift);
				}
			}
			return true;
		}
		if { key == KeyCode:RIGHT } then {
			local String is curLineText: rawLines:get(index: cursorLine);
			local Int is curLen: curLineText:length();
			if { cursorCol < curLen } then {
				local Int is nextCol: TextEditUtil:shared:nextRuneBytePos(text: curLineText, bytePos: cursorCol);
				moveCursor(line: cursorLine, col: nextCol, extendSel: shift);
			} else {
				if { cursorLine + 1 < rawLines:length() } then {
					moveCursor(line: cursorLine + 1, col: 0, extendSel: shift);
				}
			}
			return true;
		}
		if { key == KeyCode:UP } then {
			moveCursor(line: cursorLine - 1, col: cursorCol, extendSel: shift);
			return true;
		}
		if { key == KeyCode:DOWN } then {
			moveCursor(line: cursorLine + 1, col: cursorCol, extendSel: shift);
			return true;
		}
		if { key == KeyCode:HOME } then {
			moveCursor(line: cursorLine, col: 0, extendSel: shift);
			return true;
		}
		if { key == KeyCode:END } then {
			moveCursor(line: cursorLine, col: rawLines:get(index: cursorLine):length(), extendSel: shift);
			return true;
		}
		if { KeyCode:isEnter(key: key) } then {
			replaceSelection(replacement: "\n");
			return true;
		}
		if { key == KeyCode:TAB } then {
			replaceSelection(replacement: '    ');
			return true;
		}
		if { key == KeyCode:BACKSPACE } then {
			if { hasNonEmptySelection() } then { replaceSelection(replacement: ''); return true; }
			if { cursorCol > 0 } then {
				selAnchorLine: cursorLine;
				selAnchorCol: TextEditUtil:shared:prevRuneBytePos(text: rawLines:get(index: cursorLine), bytePos: cursorCol);
				hasSelection: true;
				replaceSelection(replacement: '', editKind: 2);
				return true;
			}
			if { cursorLine > 0 } then {
				selAnchorLine: cursorLine - 1;
				selAnchorCol: rawLines:get(index: cursorLine - 1):length();
				hasSelection: true;
				replaceSelection(replacement: '', editKind: 2);
				return true;
			}
			return true;
		}
		if { key == KeyCode:DELETE } then {
			if { hasNonEmptySelection() } then { replaceSelection(replacement: ''); return true; }
			local String is curLineText: rawLines:get(index: cursorLine);
			local Int is curLen: curLineText:length();
			if { cursorCol < curLen } then {
				selAnchorLine: cursorLine;
				selAnchorCol: TextEditUtil:shared:nextRuneBytePos(text: curLineText, bytePos: cursorCol);
				hasSelection: true;
				replaceSelection(replacement: '', editKind: 3);
				return true;
			}
			if { cursorLine + 1 < rawLines:length() } then {
				selAnchorLine: cursorLine + 1;
				selAnchorCol: 0;
				hasSelection: true;
				replaceSelection(replacement: '', editKind: 3);
				return true;
			}
			return true;
		}
		return false;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			return handleDrag(x: pe:x, y: pe:y);
		}
		if { pe:kind == 2 && pe:isLeftButton() } then {
			if { pe:pressed } then {
				return handlePress(x: pe:x, y: pe:y, mods: pe:mods);
			} else {
				return handleRelease();
			}
		}
		if { pe:kind == 2 && pe:isRightButton() && !pe:pressed && isPointClippedVisible(x: pe:x, y: pe:y) } then {
			setFocused(next: true);
			if { defaultContextMenu } then {
				local Boolean is hasSel: hasNonEmptySelection();
				local Boolean is writable: !readOnly:current();
				MenuContext:openEditShared(
					x: pe:x,
					y: pe:y,
					onCut: local Function(){ cutSelection(); },
					onCopy: local Function(){ copySelection(); },
					onPaste: local Function(){ pasteText(); },
					onSelectAll: local Function(){ selectAll(); },
					canCut: hasSel && writable,
					canCopy: hasSel,
					canPaste: writable && hasClipboardText(),
					canSelectAll: rawLines:length() > 1 || (rawLines:length() == 1 && rawLines:get(index: 0):length() > 0)
				);
			} else {
				local Function is cb: onRightClickMenu;
				cb(pe:x, pe:y);
			}
			return true;
		}
		if { pe:kind == 4 } then {
			if { pe:pressed } then {
				local Boolean is handled: handleKey(key: pe:key, mods: pe:mods);
				if { handled } then {
					keyRepeat:onKeyDown(key: pe:key, mods: pe:mods, nowMs: Time:monotonicMs());
				}
				return handled;
			} else {
				keyRepeat:onKeyUp(key: pe:key);
				return false;
			}
		}
		if { pe:kind == 5 && focused && !readOnly:current() } then {
			local Boolean is inserted: insertCodePoint(codepoint: pe:codepoint, mods: pe:mods);
			if { inserted } then {
				keyRepeat:onCharDown(codepoint: pe:codepoint, mods: pe:mods, nowMs: Time:monotonicMs());
			}
			return inserted;
		}
		return false;
	}

	local Function of Boolean is insertCodePoint(Int is codepoint, Int is mods){
		if { !focused || readOnly:current() } then { return false; }
		if { (mods & 2) != 0 || (mods & 4) != 0 || (mods & 8) != 0 } then { return false; }
		if { codepoint < 32 } then { return false; }
		local String is ch: String:fromCodePoint(code: codepoint);
		if { ch == '' } then { return false; }
		local Int is editKind: if({ hasNonEmptySelection() }, { 0 }, { 1 });
		replaceSelection(replacement: ch, editKind: editKind);
		return true;
	}

	## Renders one display line of text; subclasses (e.g. [CodeEditorView]) can override for syntax highlighting.
	Function is paintLineText(DrawContext is ctx, Int is x, Int is y, String is lineStr, Int is rLine, Int is rStart, Int is fpx){
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		ctx:drawText(x: x, y: y, text: lineStr, color: fg, pixelHeight: fpx, mono: monoCached, tintColorEmoji: tintColorEmojiCached);
	}

	## Measures pixel X offset at [col] on [lineStr]; subclasses can override to match styled text width.
	Function of Int is measureLinePrefix(DrawContext is ctx, String is lineStr, Int is col, Int is fpx){
		if { col <= 0 || lineStr == '' } then { return 0; }
		local Int is target: if({ col > lineStr:length() }, { lineStr:length() }, { col });
		return ctx:measureTextWidth(text: lineStr:substring(start: 0, end: target), pixelHeight: fpx, mono: monoCached);
	}

	local Function is paintGutterRow(
		DrawContext is ctx,
		Int is gi,
		Int is gly,
		Int is halfExtra,
		Int is hlH,
		Int is linePx,
		Int is minX,
		Int is gw,
		Int is fpx,
		Int is fg,
		Int is muted
	){
		local Int is gRawLine: dispRawLine:get(index: gi);
		local Int is bi: 0;
		while { bi < gutterBgStarts:length() } {
			if { gRawLine >= gutterBgStarts:get(index: bi) && gRawLine <= gutterBgEnds:get(index: bi) } then {
				ctx:fillRoundRectStyled(x: minX, y: gly - halfExtra, w: gw - linePx, h: hlH, radius: 0, fill: gutterBgFills:get(index: bi));
			}
			bi: bi + 1;
		}
		local Int is ri: 0;
		while { ri < gutterBarStarts:length() } {
			if { gRawLine >= gutterBarStarts:get(index: ri) && gRawLine <= gutterBarEnds:get(index: ri) } then {
				local Int is barW: px(pt: gutterBarWidthsPt:get(index: ri) * activeTheme:sizes:uiScaleFactor);
				if { barW < 1 } then { barW: 1; }
				ctx:fillRoundRectStyled(x: minX + gw - linePx - barW, y: gly - halfExtra, w: barW, h: hlH, radius: 0, fill: gutterBarFills:get(index: ri));
			}
			ri: ri + 1;
		}
		if { dispRawStart:get(index: gi) == 0 } then {
			local Int is ii: 0;
			while { ii < gutterIconLines:length() } {
				if { gutterIconLines:get(index: ii) == gRawLine } then {
					local Int is ix: minX + px(pt: 4.0 * activeTheme:sizes:uiScaleFactor);
					local Int is itint: gutterIconColors:get(index: ii);
					SvgRenderer:shared:draw(
						ctx: ctx, svgSrc: gutterIconSvgs:get(index: ii), x: ix, y: gly,
						widthPx: fpx, heightPx: fpx, tintColor: if({ itint != 0 }, { itint }, { fg }), useTint: true
					);
				}
				ii: ii + 1;
			}
			local String is numStr: '' . (gRawLine + 1);
			local Int is nw: ctx:measureTextWidth(text: numStr, pixelHeight: fpx);
			local Int is nx: minX + gw - px(pt: 8.0 * activeTheme:sizes:uiScaleFactor) - nw;
			ctx:drawText(x: nx, y: gly, text: numStr, color: muted, pixelHeight: fpx);
		}
	}

	local Function is paintGutter(
		DrawContext is ctx,
		Int is firstIdx,
		Int is lastIdx,
		Int is padPx,
		Int is rowH,
		Int is halfExtra,
		Int is hlH,
		Int is minX,
		Int is minY,
		Int is maxY,
		Int is gw,
		Int is fpx,
		Int is fg,
		Int is muted,
		Int is gutterLine
	){
		local Int is linePx: px(pt: 1.0 * activeTheme:sizes:uiScaleFactor);
		if { linePx < 1 } then { linePx: 1; }
		if { showGutterBgCached } then {
			ctx:fillRoundRectStyled(x: minX, y: minY, w: gw, h: maxY - minY, radius: 0, fill: gutterMaterial:resolvedBackground():fill);
		}
		local Int is gi: firstIdx;
		while { gi <= lastIdx } {
			local Int is gly: bounds:y + padPx + gi * rowH;
			if { gly + rowH >= minY && gly - 1 <= maxY } then {
				paintGutterRow(ctx: ctx, gi: gi, gly: gly, halfExtra: halfExtra, hlH: hlH, linePx: linePx, minX: minX, gw: gw, fpx: fpx, fg: fg, muted: muted);
			}
			gi: gi + 1;
		}
		ctx:fillRect(x: minX + gw - linePx, y: minY, w: linePx, h: maxY - minY, color: gutterLine);
	}

	local Function is paintLineSelection(
		DrawContext is ctx,
		String is lineStr,
		Int is rLine,
		Int is rStart,
		Int is rEnd,
		Int is sl,
		Int is sc,
		Int is el,
		Int is ec,
		Int is textStartX,
		Int is ly,
		Int is halfExtra,
		Int is hlH,
		Int is fpx,
		Int is selCol
	){
		local Int is segS: 0;
		local Int is segE: lineStr:length();
		if { rLine == sl && sc > rStart } then { segS: sc - rStart; }
		if { rLine == el && ec < rEnd } then { segE: ec - rStart; }
		if { segS < 0 } then { segS: 0; }
		if { segE > lineStr:length() } then { segE: lineStr:length(); }
		if { segE <= segS && !(rLine < el && segE == lineStr:length() && segS <= lineStr:length()) } then { return; }
		local Int is hx1: textStartX + measureLinePrefix(ctx: ctx, lineStr: lineStr, col: segS, fpx: fpx);
		local Int is hx2: textStartX + measureLinePrefix(ctx: ctx, lineStr: lineStr, col: segE, fpx: fpx);
		if { rLine < el && segE == lineStr:length() } then { hx2: hx2 + fpx / 2; }
		if { hx2 > hx1 } then { ctx:fillRect(x: hx1, y: ly - halfExtra, w: hx2 - hx1, h: hlH, color: selCol); }
	}

	local Function is paintDragDropCaret(
		DrawContext is ctx,
		Int is i,
		Int is count,
		String is lineStr,
		Int is rLine,
		Int is rStart,
		Int is rEnd,
		Int is textStartX,
		Int is ly,
		Int is fpx,
		Int is minX,
		Int is gw,
		Int is accArgb
	){
		if { !draggingSelection || !didDragSelectionMove || rLine != dragDropLine || dragDropCol < rStart || dragDropCol > rEnd } then { return; }
		local Boolean is isLastDropSeg: (i + 1 >= count) || (dispRawLine:get(index: i + 1) != rLine);
		if { dragDropCol >= rEnd && !isLastDropSeg } then { return; }
		local Int is dcx: textStartX + measureLinePrefix(ctx: ctx, lineStr: lineStr, col: dragDropCol - rStart, fpx: fpx);
		if { dcx < minX + gw } then { return; }
		local Int is dropW: px(pt: 2.0 * activeTheme:sizes:uiScaleFactor);
		if { dropW < 2 } then { dropW: 2; }
		ctx:fillRect(x: dcx, y: ly, w: dropW, h: fpx, color: accArgb);
	}

	local Function is paintEmptyGutter(DrawContext is ctx, Int is minX, Int is minY, Int is maxY, Int is gw, Int is gutterLine){
		if { !lineNumsCached || gw <= 0 } then { return; }
		local Int is linePx: px(pt: 1.0 * activeTheme:sizes:uiScaleFactor);
		if { linePx < 1 } then { linePx: 1; }
		if { showGutterBgCached } then {
			ctx:fillRoundRectStyled(x: minX, y: minY, w: gw, h: maxY - minY, radius: 0, fill: gutterMaterial:resolvedBackground():fill);
		}
		ctx:fillRect(x: minX + gw - linePx, y: minY, w: linePx, h: maxY - minY, color: gutterLine);
	}

	local Function is paintInlineHighlightsForLine(
		DrawContext is ctx,
		String is lineStr,
		Int is rLine,
		Int is rStart,
		Int is rEnd,
		Int is textStartX,
		Int is ly,
		Int is halfExtra,
		Int is hlH,
		Int is fpx
	){
		local Int is hli: 0;
		while { hli < inlineHlStartLines:length() } {
			local Int is hsl: inlineHlStartLines:get(index: hli);
			local Int is hel: inlineHlEndLines:get(index: hli);
			if { rLine >= hsl && rLine <= hel } then {
				local Int is hsc: inlineHlStartCols:get(index: hli);
				local Int is hec: inlineHlEndCols:get(index: hli);
				local Int is segS: 0;
				local Int is segE: lineStr:length();
				if { rLine == hsl && hsc > rStart } then { segS: hsc - rStart; }
				if { rLine == hel && hec < rEnd } then { segE: hec - rStart; }
				if { segS < 0 } then { segS: 0; }
				if { segE > lineStr:length() } then { segE: lineStr:length(); }
				if { segE > segS } then {
					local Int is hx1: textStartX + measureLinePrefix(ctx: ctx, lineStr: lineStr, col: segS, fpx: fpx);
					local Int is hx2: textStartX + measureLinePrefix(ctx: ctx, lineStr: lineStr, col: segE, fpx: fpx);
					if { hx2 > hx1 } then {
						ctx:fillRect(x: hx1, y: ly - halfExtra, w: hx2 - hx1, h: hlH, color: inlineHlColors:get(index: hli));
					}
				}
			}
			hli++;
		}
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		syncFabricTheme(theme: activeTheme);
		local Int is fpx: fontPx();
		local Int is gapPx: gapPxVal();
		local Int is padPx: padPxVal();
		local Int is rowH: rowHeightPx(fpx: fpx, gapPx: gapPx);
		local Int is textH: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is extraPx: if({ rowH > textH }, { rowH - textH }, { 0 });
		local Int is halfExtra: extraPx / 2;
		local Int is hlH: textH + extraPx;
		local Float is basePt: activeTheme:sizes:baseTextPt;
		local Float is caretScale: (fpx as Float) / (if({ basePt > 0.0 }, { basePt }, { 10.0 }));
		local Int is gw: gutterWidthPx(fpx: fpx);
		local Int is textStartX: bounds:x + gw + padPx;

		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 150):toArgb();
		local Int is selCol: activeTheme:accent:background:fill:baseColorA():withAlphaByte(a: 70):toArgb();
		local Int is accArgb: activeTheme:accent:background:fill:baseColorA():toArgb();
		local Int is gutterLine: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 45):toArgb();

		local Int is minY: if({ ctx:hasClip }, { ctx:clipY }, { bounds:y });
		local Int is maxY: if({ ctx:hasClip }, { ctx:clipY + ctx:clipH }, { bounds:y + bounds:height });
		local Int is minX: if({ ctx:hasClip }, { ctx:clipX }, { bounds:x });
		local Int is maxX: if({ ctx:hasClip }, { ctx:clipX + ctx:clipW }, { bounds:x + bounds:width });

		if { showBgCached } then {
			ctx:fillRoundRectStyled(x: minX, y: minY, w: maxX - minX, h: maxY - minY, radius: 0, fill: activeTheme:surface:resolvedBackground():fill);
		}

		local Int is count: dispLines:length();
		if { count <= 0 || rowH <= 0 } then {
			paintEmptyGutter(ctx: ctx, minX: minX, minY: minY, maxY: maxY, gw: gw, gutterLine: gutterLine);
			return;
		}

		local Int is firstIdx: (minY - (bounds:y + padPx)) / rowH;
		if { firstIdx < 0 } then { firstIdx: 0; }
		local Int is lastIdx: ((maxY - (bounds:y + padPx)) / rowH) + 1;
		if { lastIdx >= count } then { lastIdx: count - 1; }

		local Boolean is hasSel: hasNonEmptySelection();
		local Int is sl: 0;
		local Int is sc: 0;
		local Int is el: 0;
		local Int is ec: 0;
		if { hasSel } then {
			local Array of Int is r: orderedSelection();
			sl: r:get(index: 0);
			sc: r:get(index: 1);
			el: r:get(index: 2);
			ec: r:get(index: 3);
		}

		local Int is i: firstIdx;
		while { i <= lastIdx } {
			local Int is ly: bounds:y + padPx + i * rowH;
			if { ly - halfExtra + hlH >= minY && ly - halfExtra <= maxY } then {
				local String is lineStr: dispLines:get(index: i);
				local Int is rLine: dispRawLine:get(index: i);
				local Int is rStart: dispRawStart:get(index: i);
				local Int is rEnd: rStart + lineStr:length();

				# Full-width line background tints
				paintLineBgTints(ctx: ctx, rLine: rLine, minX: minX, maxX: maxX, gw: gw, ly: ly, halfExtra: halfExtra, hlH: hlH);

				# Inline character-span highlights
				paintInlineHighlightsForLine(
					ctx: ctx, lineStr: lineStr, rLine: rLine, rStart: rStart, rEnd: rEnd,
					textStartX: textStartX, ly: ly, halfExtra: halfExtra, hlH: hlH, fpx: fpx
				);

				if { hasSel && rLine >= sl && rLine <= el } then {
					paintLineSelection(
						ctx: ctx, lineStr: lineStr, rLine: rLine, rStart: rStart, rEnd: rEnd,
						sl: sl, sc: sc, el: el, ec: ec, textStartX: textStartX, ly: ly,
						halfExtra: halfExtra, hlH: hlH, fpx: fpx, selCol: selCol
					);
				}

				if { lineStr != '' } then {
					paintLineText(ctx: ctx, x: textStartX, y: ly, lineStr: lineStr, rLine: rLine, rStart: rStart, fpx: fpx);
				}

				if { focused && rLine == cursorLine && cursorCol >= rStart && cursorCol <= rEnd } then {
					paintLineCaret(
						ctx: ctx, i: i, count: count, lineStr: lineStr, rLine: rLine, rStart: rStart, rEnd: rEnd,
						textStartX: textStartX, ly: ly, halfExtra: halfExtra, hlH: hlH, minX: minX, gw: gw, fpx: fpx, caretScale: caretScale
					);
				}

				paintDragDropCaret(
					ctx: ctx, i: i, count: count, lineStr: lineStr, rLine: rLine, rStart: rStart, rEnd: rEnd,
					textStartX: textStartX, ly: ly, fpx: fpx, minX: minX, gw: gw, accArgb: accArgb
				);
			}
			i: i + 1;
		}

		if { lineNumsCached && gw > 0 } then {
			paintGutter(
				ctx: ctx, firstIdx: firstIdx, lastIdx: lastIdx, padPx: padPx, rowH: rowH,
				halfExtra: halfExtra, hlH: hlH, minX: minX, minY: minY, maxY: maxY,
				gw: gw, fpx: fpx, fg: fg, muted: muted, gutterLine: gutterLine
			);
		}
	}

	local Function is paintLineBgTints(
		DrawContext is ctx, Int is rLine, Int is minX, Int is maxX,
		Int is gw, Int is ly, Int is halfExtra, Int is hlH
	){
		local Int is lbi: 0;
		while { lbi < lineBgStarts:length() } {
			if { rLine >= lineBgStarts:get(index: lbi) && rLine <= lineBgEnds:get(index: lbi) } then {
				local Int is bgW: maxX - (minX + gw);
				if { bgW > 0 } then {
					ctx:fillRect(x: minX + gw, y: ly - halfExtra, w: bgW, h: hlH, color: lineBgColors:get(index: lbi));
				}
			}
			lbi++;
		}
	}

	local Function is paintLineCaret(
		DrawContext is ctx, Int is i, Int is count, String is lineStr,
		Int is rLine, Int is rStart, Int is rEnd, Int is textStartX,
		Int is ly, Int is halfExtra, Int is hlH, Int is minX, Int is gw,
		Int is fpx, Float is caretScale
	){
		local Boolean is isLastSegForLine: (i + 1 >= count) || (dispRawLine:get(index: i + 1) != rLine);
		if { cursorCol < rEnd || isLastSegForLine } then {
			local Int is localCol: cursorCol - rStart;
			local Int is cx: textStartX + measureLinePrefix(ctx: ctx, lineStr: lineStr, col: localCol, fpx: fpx);
			if { cx >= minX + gw } then {
				caret:paintAt(ctx: ctx, x: cx, y: ly - halfExtra, h: hlH, theme: activeTheme, scaleFactor: caretScale);
			}
		}
	}
}
