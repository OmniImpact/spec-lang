#! Package base:scrap
#! Multi-line text editor with selection, undo/redo, clipboard/word shortcuts, vertical scrolling, and blinking caret.

Class of Node is TextArea{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode, KeyMod]],
		['base', 'fabric', [DrawContext]],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [KeyRepeatState, MenuContext, ParsedEvent, ScrollPhysics, TextCursor, TextEditOp, UndoHistory, TextEditUtil]]
	];

	String is text: '';
	String is placeholder: '';

	## Returns the semantic accessibility role (`TEXT_AREA`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:TEXT_AREA; }

	## Returns the tooltip or placeholder as this text area's accessibility label.
	replace Function of String is accessibleLabel(){ return if({ tooltip != '' }, { tooltip }, { placeholder }); }
	Int is minLines: 4;
	Float is minWidthPt: 220.0;
	Float is heightPt: 84.0;
	Int is cursor: 0;
	Int is selAnchor: 0;
	Int is scrollY: 0;
	Int is maxScrollY: 0;
	local ScrollPhysics is scrollPhys: ();
	Boolean is focused: false;
	Boolean is hovered: false;
	Boolean is borderless: false;
	Boolean is borderEffect: true;
	Function is onChange: local Function(String is next){};

	TextCursor is caret: ();
	KeyRepeatState is keyRepeat: ();
	Boolean is caretVisible: true;
	local Int is lastClickMs: 0;
	local Int is clickStreak: 0;
	local Int is lastClickPos: -1;
	local Boolean is selectingDrag: false;
	local Time is clock: ();
	UndoHistory is history: (maxSteps: 100);

	## Initializes a new [TextArea] instance with [text], [placeholder], [minLines], [minWidthPt], ....
	replace Function is init(
		String is text: '',
		String is placeholder: '',
		Int is minLines: 4,
		Float is minWidthPt: 220.0,
		Float is heightPt: 84.0,
		Boolean is borderless: false,
		Boolean is borderEffect: true,
		String is tooltip: '',
		Function is onChange: local Function(String is next){}
	){
		:text: text;
		:placeholder: placeholder;
		:minLines: minLines;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:borderless: borderless;
		:borderEffect: borderEffect;
		:tooltip: tooltip;
		cursor: text:length();
		selAnchor: cursor;
		:onChange: onChange;
		history: UndoHistory(maxSteps: 100);
	}

	## Returns `true` when has selection.
	Function of Boolean is hasSelection(){ return selAnchor != cursor; }
	## Computes/returns sel start (`Int`).
	Function of Int is selStart(){ return if({ selAnchor < cursor }, { selAnchor }, { cursor }); }
	## Computes/returns sel end (`Int`).
	Function of Int is selEnd(){ return if({ selAnchor > cursor }, { selAnchor }, { cursor }); }
	## Executes clear selection.
	Function is clearSelection(){ selAnchor: cursor; }

	local Function is resetCaretBlink(){
		caret:resetBlink();
		caretVisible: caret:visibleBlink;
	}

	## Executes select all.
	Function is selectAll(){
		selAnchor: 0;
		cursor: text:length();
		resetCaretBlink();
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
			keyRepeat:clear();
			caret:clearFocus();
		}
		caretVisible: caret:visibleBlink;
	}

	## Sets text using [next].
	Function is setText(String is next){
		text: next;
		cursor: Math:clamp(val: cursor, minVal: 0, maxVal: text:length());
		cursor: TextEditUtil:shared:snapToRuneStart(text: text, bytePos: cursor);
		selAnchor: cursor;
	}

	local Function of Int is fontPx(){
		local Int is px: :px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is lineHeightPx(){
		local Int is fpx: fontPx();
		return DrawContext:measureHeight(pixelHeight: fpx) + px(pt: activeTheme:sizes:compactControlPaddingPt * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Array of String is splitLines(){
		local Array of String is out: Array();
		local Int is n: text:length();
		local Int is start: 0;
		local Int is i: 0;
		local String is nl: '':fromCharCode(code: 10);
		while { i < n } {
			if { text:substring(start: i, end: i + 1) == nl } then {
				out:add(item: text:substring(start: start, end: i));
				start: i + 1;
			}
			i: i + 1;
		}
		out:add(item: text:substring(start: start, end: n));
		return out;
	}

	local Function of Array of Int is lineStartOffsets(){
		local Array of Int is out: Array();
		out:add(item: 0);
		local Int is n: text:length();
		local Int is i: 0;
		local String is nl: '':fromCharCode(code: 10);
		while { i < n } {
			if { text:substring(start: i, end: i + 1) == nl } then {
				out:add(item: i + 1);
			}
			i: i + 1;
		}
		return out;
	}

	local Function of Int is cursorLineIndex(Array of Int is starts){
		local Int is i: starts:length() - 1;
		while { i > 0 } {
			if { cursor >= starts:get(index: i) } then { return i; }
			i: i - 1;
		}
		return 0;
	}

	local Function of Int is lineOfOffset(Int is offset){
		local Int is ln: 0;
		local Int is lim: Math:clamp(val: offset, minVal: 0, maxVal: text:length());
		local Int is i: 0;
		while { i < lim } {
			if { text:byteAt(index: i, default: 0) == 10 } then { ln: ln + 1; }
			i: i + 1;
		}
		return ln;
	}

	local Function is updateMaxScroll(Int is boundsH){
		local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
		local Int is lh: lineHeightPx();
		local Int is contentH: splitLines():length() * lh;
		local Int is viewH: boundsH - (pad * 2);
		local Int is ms: contentH - viewH;
		maxScrollY: if({ ms > 0 }, { ms }, { 0 });
		if { scrollY > maxScrollY } then { scrollY: maxScrollY; }
		if { scrollY < 0 } then { scrollY: 0; }
	}

	local Function is ensureCursorVisible(){
		updateMaxScroll(boundsH: bounds:height);
		local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
		local Int is lh: lineHeightPx();
		local Int is viewH: bounds:height - (pad * 2);
		if { viewH <= 0 } then { return; }
		local Array of Int is starts: lineStartOffsets();
		local Int is li: cursorLineIndex(starts: starts);
		local Int is topY: li * lh;
		local Int is botY: topY + lh;
		if { topY < scrollY } then { scrollY: topY; }
		if { botY > scrollY + viewH } then { scrollY: botY - viewH; }
		if { scrollY < 0 } then { scrollY: 0; }
	}

	local Function is applyEdit(Int is start, Int is end, String is inserted, Int is kind){
		local Int is s0: Math:clamp(val: start, minVal: 0, maxVal: text:length());
		local Int is s1: Math:clamp(val: end, minVal: s0, maxVal: text:length());
		local String is deleted: text:substring(start: s0, end: s1);
		if { deleted == '' && inserted == '' } then { return; }
		local Int is prevCur: cursor;
		local Int is prevAnc: selAnchor;
		local Int is ln: lineOfOffset(offset: s0);
		text: text:substring(start: 0, end: s0) . inserted . text:substring(start: s1, end: text:length());
		cursor: s0 + inserted:length();
		selAnchor: cursor;
		history:record(op: TextEditOp(
			offset: s0,
			line: ln,
			deletedText: deleted,
			insertedText: inserted,
			kind: kind,
			beforeCursor: prevCur,
			beforeAnchor: prevAnc,
			afterCursor: cursor,
			afterAnchor: selAnchor
		));
	}

	local Function is notifyEdited(){
		resetCaretBlink();
		ensureCursorVisible();
		onChange(text);
	}

	## Returns `true` when can undo.
	Function of Boolean is canUndo(){ return history:canUndo(); }
	## Returns `true` when can redo.
	Function of Boolean is canRedo(){ return history:canRedo(); }

	## Performs undo, returning `true` on success.
	Function of Boolean is undo(){
		if { !history:canUndo() } then { return false; }
		local TextEditOp is op: history:stepUndo();
		local Int is s0: Math:clamp(val: op:offset, minVal: 0, maxVal: text:length());
		local Int is s1: Math:clamp(val: s0 + op:insertedText:length(), minVal: s0, maxVal: text:length());
		text: text:substring(start: 0, end: s0) . op:deletedText . text:substring(start: s1, end: text:length());
		cursor: Math:clamp(val: op:beforeCursor, minVal: 0, maxVal: text:length());
		selAnchor: Math:clamp(val: op:beforeAnchor, minVal: 0, maxVal: text:length());
		notifyEdited();
		return true;
	}

	## Performs redo, returning `true` on success.
	Function of Boolean is redo(){
		if { !history:canRedo() } then { return false; }
		local TextEditOp is op: history:stepRedo();
		local Int is s0: Math:clamp(val: op:offset, minVal: 0, maxVal: text:length());
		local Int is s1: Math:clamp(val: s0 + op:deletedText:length(), minVal: s0, maxVal: text:length());
		text: text:substring(start: 0, end: s0) . op:insertedText . text:substring(start: s1, end: text:length());
		cursor: Math:clamp(val: op:afterCursor, minVal: 0, maxVal: text:length());
		selAnchor: Math:clamp(val: op:afterAnchor, minVal: 0, maxVal: text:length());
		notifyEdited();
		return true;
	}

	## Executes copy selection.
	Function is copySelection(){
		if { !hasSelection() } then { return; }
		local String is sel: text:substring(start: selStart(), end: selEnd());
		if { sel != '' } then { TextEditUtil:shared:writeClipboard(text: sel); }
	}

	## Executes cut selection.
	Function is cutSelection(){
		if { !hasSelection() } then { return; }
		copySelection();
		applyEdit(start: selStart(), end: selEnd(), inserted: '', kind: 0);
		notifyEdited();
	}

	## Executes paste text.
	Function is pasteText(){
		local String is clip: TextEditUtil:shared:readClipboard();
		if { clip == '' } then { return; }
		local Int is s0: if({ hasSelection() }, { selStart() }, { cursor });
		local Int is s1: if({ hasSelection() }, { selEnd() }, { cursor });
		applyEdit(start: s0, end: s1, inserted: clip, kind: 0);
		notifyEdited();
	}

	local Function of Int is posAtPoint(Int is x, Int is y){
		local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
		local Int is lh: lineHeightPx();
		local Int is fpx: fontPx();
		local Int is relY: y - (bounds:y + pad) + scrollY;
		local Array of String is lines: splitLines();
		local Array of Int is starts: lineStartOffsets();
		local Int is li: if({ lh > 0 }, { relY / lh }, { 0 });
		if { li < 0 } then { li: 0; }
		if { li >= lines:length() } then { li: lines:length() - 1; }
		local String is ln: lines:get(index: li);
		local Int is relX: x - (bounds:x + pad);
		local Int is bestCol: 0;
		if { relX > 0 && ln:length() > 0 } then {
			local Int is bestDist: relX;
			local Int is c: TextEditUtil:shared:nextRuneBytePos(text: ln, bytePos: 0);
			while { c <= ln:length() } {
				local Int is w: DrawContext:measureWidth(text: ln:substring(start: 0, end: c), pixelHeight: fpx);
				local Int is d: if({ w >= relX }, { w - relX }, { relX - w });
				if { d <= bestDist } then {
					bestDist: d;
					bestCol: c;
				}
				if { c >= ln:length() } then {
					c: ln:length() + 1;
				} else {
					c: TextEditUtil:shared:nextRuneBytePos(text: ln, bytePos: c);
				}
			}
		}
		return starts:get(index: li) + bestCol;
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is baseActive: anim:step(nowMs: nowMs);
		local Boolean is blinkActive: caret:stepBlink(nowMs: nowMs, active: focused);
		local Boolean is repActive: if({ keyRepeat:active }, {
			keyRepeat:step(
				nowMs: nowMs,
				delayMs: activeTheme:sizes:keyRepeatDelayMs,
				intervalMs: activeTheme:sizes:keyRepeatIntervalMs,
				onRepeatKey: local Function(Int is k, Int is m){
					handleKeyDown(key: k, mods: m);
				},
				onRepeatChar: local Function(Int is cp, Int is m){
					insertCodePoint(codepoint: cp, mods: m);
				}
			)
		}, { false });
		caretVisible: caret:visibleBlink;
		return baseActive || blinkActive || repActive;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { px(pt: minWidthPt * uiSf) });
		local Int is linesH: minLines * lineHeightPx() + (pad * 2);
		local Int is h: if({ heightPt > 0.0 }, { px(pt: heightPt * uiSf) }, { linesH });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		updateMaxScroll(boundsH: bounds:height);
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		if { !borderless } then {
			local EffectConfig is fx: blendInteractiveEffect(effects: activeTheme:effects, active: focused);
			activeTheme:surface:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx, borderEffect: borderEffect);
		}

		local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is clipX: bounds:x + pad;
		local Int is clipY: bounds:y + pad;
		local Int is clipW: bounds:width - (pad * 2);
		local Int is clipH: bounds:height - (pad * 2);
		if { clipW <= 2 || clipH <= 2 } then { return; }

		local Int is ph: fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is lh: lineHeightPx();
		local Int is yOff: (lh - th) / 2;
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:edge:color:toArgb();

		ctx:setClip(x: clipX, y: clipY, w: clipW, h: clipH);
		if { text == '' && !focused && placeholder != '' } then {
			ctx:drawText(x: clipX, y: clipY + yOff, text: placeholder, color: muted, pixelHeight: ph);
		} else {
			local Array of String is lines: splitLines();
			local Array of Int is starts: lineStartOffsets();
			local Int is curLine: cursorLineIndex(starts: starts);
			local Int is curCol: cursor - starts:get(index: curLine);
			local Int is i: 0;
			while { i < lines:length() } {
				local Int is ly: clipY + (i * lh) - scrollY;
				if { ly + lh > clipY && ly < clipY + clipH } then {
					local String is ln: lines:get(index: i);
					if { focused && hasSelection() } then {
						paintLineSelection(ctx: ctx, ln: ln, lineStart: starts:get(index: i), clipX: clipX, ly: ly, lh: lh, ph: ph, sf: sf);
					}
					if { ln != '' } then {
						ctx:drawText(x: clipX, y: ly + yOff, text: ln, color: fg, pixelHeight: ph);
					}
					if { focused && i == curLine } then {
						local Int is cc: if({ curCol > ln:length() }, { ln:length() }, { curCol });
						local String is pre: ln:substring(start: 0, end: cc);
						local Int is cw: if({ pre != '' }, { DrawContext:measureWidth(text: pre, pixelHeight: ph) }, { 0 });
						local Int is cx: clipX + cw;
						if { cx >= clipX && cx < clipX + clipW } then {
							caret:paintAt(ctx: ctx, x: cx, y: ly + yOff - 1, h: ph + 2, theme: activeTheme, scaleFactor: sf);
						}
					}
				}
				i: i + 1;
			}

			if { maxScrollY > 0 } then {
				local Int is barW: px(pt: (activeTheme:sizes:compactScrollbarSizePt * 0.45) * uiSf);
				if { barW < 3 } then { barW: 3; }
				local Int is contentH: lines:length() * lh;
				local Int is thumbH: (clipH * clipH) / contentH;
				if { thumbH < 14 } then { thumbH: 14; }
				if { thumbH > clipH } then { thumbH: clipH; }
				local Int is trackH: clipH - thumbH;
				local Int is thumbY: clipY + ((scrollY * trackH) / maxScrollY);
				ctx:fillRect(x: clipX + clipW - barW, y: thumbY, w: barW, h: thumbH, color: muted);
			}
		}
		ctx:clearClip();
	}

	local Function is paintLineSelection(DrawContext is ctx, String is ln, Int is lineStart, Int is clipX, Int is ly, Int is lh, Int is ph, Float is sf){
		local Int is lineEnd: lineStart + ln:length();
		local Int is s0: selStart();
		local Int is s1: selEnd();
		local Int is ov0: if({ s0 > lineStart }, { s0 }, { lineStart });
		local Int is ov1: if({ s1 < lineEnd }, { s1 }, { lineEnd });
		if { ov1 > ov0 } then {
			local Int is c0: ov0 - lineStart;
			local Int is c1: ov1 - lineStart;
			local Int is x0: if({ c0 > 0 }, { DrawContext:measureWidth(text: ln:substring(start: 0, end: c0), pixelHeight: ph) }, { 0 });
			local Int is x1: DrawContext:measureWidth(text: ln:substring(start: 0, end: c1), pixelHeight: ph);
			if { x1 > x0 } then {
				activeTheme:highlight:render(ctx: ctx, x: clipX + x0, y: ly + 1, w: x1 - x0, h: lh - 2, scaleFactor: sf);
			}
		}
	}

	local Function is moveCursor(Int is nextPos, Boolean is extendSel){
		cursor: Math:clamp(val: nextPos, minVal: 0, maxVal: text:length());
		if { !extendSel } then { clearSelection(); }
		resetCaretBlink();
		ensureCursorVisible();
	}

	local Function of Boolean is handleRightClickMenu(ParsedEvent is pe){
		setFocused(next: true);
		local Boolean is hasSel: hasSelection();
		local Boolean is hasClip: TextEditUtil:shared:readClipboard() != '';
		MenuContext:openEditShared(
			x: pe:x, y: pe:y,
			onCut: local Function(){ cutSelection(); },
			onCopy: local Function(){ copySelection(); },
			onPaste: local Function(){ pasteText(); },
			onSelectAll: local Function(){ selectAll(); },
			canCut: hasSel, canCopy: hasSel, canPaste: hasClip, canSelectAll: text:length() > 0
		);
		return true;
	}

	local Function of Boolean is handleNavKey(Int is key, Boolean is shift){
		if { key == KeyCode:LEFT } then {
			if { !shift && hasSelection() } then {
				moveCursor(nextPos: selStart(), extendSel: false);
			} else {
				moveCursor(nextPos: TextEditUtil:shared:prevRuneBytePos(text: text, bytePos: cursor), extendSel: shift);
			}
			return true;
		}
		if { key == KeyCode:RIGHT } then {
			if { !shift && hasSelection() } then {
				moveCursor(nextPos: selEnd(), extendSel: false);
			} else {
				moveCursor(nextPos: TextEditUtil:shared:nextRuneBytePos(text: text, bytePos: cursor), extendSel: shift);
			}
			return true;
		}
		local Array of String is lines: splitLines();
		local Array of Int is starts: lineStartOffsets();
		local Int is li: cursorLineIndex(starts: starts);
		local Int is col: cursor - starts:get(index: li);
		if { key == KeyCode:UP } then {
			if { li > 0 } then {
				local String is prevLine: lines:get(index: li - 1);
				local Int is prevLen: prevLine:length();
				local Int is nc: if({ col < prevLen }, { TextEditUtil:shared:snapToRuneStart(text: prevLine, bytePos: col) }, { prevLen });
				moveCursor(nextPos: starts:get(index: li - 1) + nc, extendSel: shift);
			}
			return true;
		}
		if { key == KeyCode:DOWN } then {
			if { li + 1 < lines:length() } then {
				local String is nextLine: lines:get(index: li + 1);
				local Int is nextLen: nextLine:length();
				local Int is nc: if({ col < nextLen }, { TextEditUtil:shared:snapToRuneStart(text: nextLine, bytePos: col) }, { nextLen });
				moveCursor(nextPos: starts:get(index: li + 1) + nc, extendSel: shift);
			}
			return true;
		}
		if { key == KeyCode:HOME } then { moveCursor(nextPos: starts:get(index: li), extendSel: shift); return true; }
		if { key == KeyCode:END } then { moveCursor(nextPos: starts:get(index: li) + lines:get(index: li):length(), extendSel: shift); return true; }
		return false;
	}

	local Function of Boolean is handleCtrlKey(Int is key, Boolean is shift){
		if { key == 97 || key == 65 || key == 1 } then { selectAll(); return true; }
		if { key == 99 || key == 67 || key == 3 } then { copySelection(); return true; }
		if { key == 120 || key == 88 || key == 24 } then { cutSelection(); return true; }
		if { key == 118 || key == 86 || key == 22 } then { pasteText(); return true; }
		if { key == 122 || key == 90 || key == 26 } then {
			if { shift } then { redo(); } else { undo(); }
			return true;
		}
		if { key == 121 || key == 89 || key == 25 } then { redo(); return true; }
		if { key == KeyCode:LEFT } then {
			moveCursor(nextPos: TextEditUtil:shared:wordLeftPos(text: text, pos: cursor), extendSel: shift);
			return true;
		}
		if { key == KeyCode:RIGHT } then {
			moveCursor(nextPos: TextEditUtil:shared:wordRightPos(text: text, pos: cursor), extendSel: shift);
			return true;
		}
		if { key == KeyCode:BACKSPACE } then {
			if { hasSelection() } then {
				applyEdit(start: selStart(), end: selEnd(), inserted: '', kind: 0);
				notifyEdited();
			} else {
				local Int is wl: TextEditUtil:shared:wordLeftPos(text: text, pos: cursor);
				if { wl < cursor } then {
					applyEdit(start: wl, end: cursor, inserted: '', kind: 0);
					notifyEdited();
				}
			}
			return true;
		}
		if { key == KeyCode:DELETE } then {
			if { hasSelection() } then {
				applyEdit(start: selStart(), end: selEnd(), inserted: '', kind: 0);
				notifyEdited();
			} else {
				local Int is wr: TextEditUtil:shared:wordRightPos(text: text, pos: cursor);
				if { wr > cursor } then {
					applyEdit(start: cursor, end: wr, inserted: '', kind: 0);
					notifyEdited();
				}
			}
			return true;
		}
		return false;
	}

	local Function of Boolean is handleLeftMouseDown(ParsedEvent is pe){
		local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
		setFocused(next: inside);
		if { !inside } then { return false; }
		local Int is clickPos: posAtPoint(x: pe:x, y: pe:y);
		local Int is nowMs: clock:monotonicMs();
		local Int is dist: if({ clickPos >= lastClickPos }, { clickPos - lastClickPos }, { lastClickPos - clickPos });
		if { lastClickMs > 0 && (nowMs - lastClickMs) <= 450 && dist <= 2 } then {
			clickStreak: clickStreak + 1;
			if { clickStreak > 3 } then { clickStreak: 1; }
		} else {
			clickStreak: 1;
		}
		lastClickMs: nowMs;
		lastClickPos: clickPos;
		if { clickStreak == 2 } then {
			selAnchor: TextEditUtil:shared:wordStartAt(text: text, pos: clickPos);
			cursor: TextEditUtil:shared:wordEndAt(text: text, pos: clickPos);
		} else { if { clickStreak == 3 } then {
			local Array of String is lines: splitLines();
			local Array of Int is starts: lineStartOffsets();
			cursor: clickPos;
			local Int is li: cursorLineIndex(starts: starts);
			selAnchor: starts:get(index: li);
			cursor: starts:get(index: li) + lines:get(index: li):length();
		} else {
			cursor: clickPos;
			selAnchor: clickPos;
			selectingDrag: true;
		} }
		resetCaretBlink();
		return true;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
			if { inside != hovered } then {
				hovered: inside;
				anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 100);
			}
			if { selectingDrag } then {
				local Int is pos: posAtPoint(x: pe:x, y: pe:y);
				if { pos != cursor } then {
					cursor: pos;
					resetCaretBlink();
					ensureCursorVisible();
				}
				return true;
			}
			return false;
		}

		if { pe:kind == 3 && hovered && maxScrollY > 0 } then {
			local Int is prevY: scrollY;
			local Int is nowMs: clock:monotonicMs();
			if { pe:precise } then {
				local Int is stepDelta: scrollPhys:applyPrecise(delta: pe:delta, nowMs: nowMs);
				scrollY: Math:clamp(val: scrollY + stepDelta, minVal: 0, maxVal: maxScrollY);
			} else {
				local Int is step: lineHeightPx() * 2;
				scrollY: scrollPhys:applyWheel(currentPos: scrollY, rawDelta: pe:delta * step, maxScroll: maxScrollY, nowMs: nowMs, smooth: false);
			}
			return scrollY != prevY;
		}

		if { pe:kind == 2 && pe:isLeftButton() } then {
			if { pe:pressed } then {
				return handleLeftMouseDown(pe: pe);
			} else {
				if { selectingDrag } then {
					selectingDrag: false;
					return true;
				}
			}
		}
		if { pe:kind == 2 && pe:isRightButton() && !pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			return handleRightClickMenu(pe: pe);
		}
		if { !focused } then { return false; }

		if { pe:kind == 5 && pe:codepoint >= 32 } then {
			local Boolean is inserted: insertCodePoint(codepoint: pe:codepoint, mods: pe:mods);
			if { inserted } then {
				keyRepeat:onCharDown(codepoint: pe:codepoint, mods: pe:mods, nowMs: clock:monotonicMs());
			}
			return inserted;
		}

		if { pe:kind == 4 } then {
			if { pe:pressed } then {
				local Boolean is handled: handleKeyDown(key: pe:key, mods: pe:mods);
				if { handled } then {
					keyRepeat:onKeyDown(key: pe:key, mods: pe:mods, nowMs: clock:monotonicMs());
				}
				return handled;
			} else {
				keyRepeat:onKeyUp(key: pe:key);
				return false;
			}
		}
		return false;
	}

	local Function of Boolean is insertCodePoint(Int is codepoint, Int is mods){
		if { !focused || codepoint < 32 } then { return false; }
		if { KeyMod:hasCtrl(mods: mods) || KeyMod:hasAlt(mods: mods) } then { return false; }
		local String is ch: String:fromCodePoint(code: codepoint);
		if { ch == '' } then { return false; }
		local Int is s0: if({ hasSelection() }, { selStart() }, { cursor });
		local Int is s1: if({ hasSelection() }, { selEnd() }, { cursor });
		local Int is editKind: if({ s1 > s0 }, { 0 }, { 1 });
		applyEdit(start: s0, end: s1, inserted: ch, kind: editKind);
		notifyEdited();
		return true;
	}

	local Function of Boolean is handleKeyDown(Int is key, Int is mods){
		if { !focused } then { return false; }
		local Boolean is ctrl: KeyMod:hasCtrl(mods: mods);
		local Boolean is shift: KeyMod:hasShift(mods: mods);
		if { ctrl } then {
			return handleCtrlKey(key: key, shift: shift);
		}

		if { KeyCode:isEnter(key: key) } then {
			local String is nl: '':fromCharCode(code: 10);
			local Int is s0: if({ hasSelection() }, { selStart() }, { cursor });
			local Int is s1: if({ hasSelection() }, { selEnd() }, { cursor });
			applyEdit(start: s0, end: s1, inserted: nl, kind: 0);
			notifyEdited();
			return true;
		}
		if { key == KeyCode:BACKSPACE || key == KeyCode:DELETE } then {
			if { hasSelection() } then {
				applyEdit(start: selStart(), end: selEnd(), inserted: '', kind: 0);
				notifyEdited();
				return true;
			}
			if { key == KeyCode:BACKSPACE && cursor > 0 } then {
				local Int is prevPos: TextEditUtil:shared:prevRuneBytePos(text: text, bytePos: cursor);
				applyEdit(start: prevPos, end: cursor, inserted: '', kind: 2);
				notifyEdited();
			} else { if { key == KeyCode:DELETE && cursor < text:length() } then {
				local Int is nextPos: TextEditUtil:shared:nextRuneBytePos(text: text, bytePos: cursor);
				applyEdit(start: cursor, end: nextPos, inserted: '', kind: 3);
				notifyEdited();
			} }
			return true;
		}
		return handleNavKey(key: key, shift: shift);
	}
}
