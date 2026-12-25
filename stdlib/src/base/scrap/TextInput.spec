#! Package base:scrap
#! Single-line text input supporting selection, undo/redo, clipboard/word shortcuts, horizontal scroll, and blinking caret.

Class of Node is TextInput{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'math', as Math()],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode, KeyMod]],
		['base', 'fabric', [DrawContext]],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [KeyRepeatState, MenuContext, ParsedEvent, TextCursor, TextEditOp, UndoHistory, TextEditUtil]]
	];

	String is text: '';
	String is placeholder: '';

	## Returns the semantic accessibility role (`TEXT_INPUT`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:TEXT_INPUT; }

	## Returns the placeholder or tooltip as this input's accessibility label.
	replace Function of String is accessibleLabel(){ return if({ tooltip != '' }, { tooltip }, { placeholder }); }
	String is suffix: '';
	Int is cursor: 0;
	Int is selAnchor: 0;
	Int is scrollX: 0;
	Boolean is focused: false;
	Boolean is hovered: false;
	Boolean is clearable: false;
	Boolean is borderless: false;
	Boolean is borderEffect: true;
	Boolean is submitOnBlur: false;
	Float is minWidthPt: 0.0;
	Float is maxWidthPt: 0.0;
	Float is heightPt: 0.0;
	Function is onChange: local Function(String is next){};
	Function is onSubmit: local Function(String is val){};
	Function is onUp: local Function(){};
	Function is onDown: local Function(){};

	TextCursor is caret: ();
	KeyRepeatState is keyRepeat: ();
	Boolean is caretVisible: true;
	local Int is lastClickMs: 0;
	local Int is clickStreak: 0;
	local Int is lastClickPos: -1;
	local Boolean is selectingDrag: false;
	local Boolean is clearHovered: false;
	local Time is clock: ();
	UndoHistory is history: (maxSteps: 40);

	## Initializes a new [TextInput] instance with [text], [placeholder], [suffix], [clearable], ....
	replace Function is init(
		String is text: '',
		String is placeholder: '',
		String is suffix: '',
		Boolean is clearable: false,
		Boolean is borderless: false,
		Boolean is borderEffect: true,
		Boolean is submitOnBlur: false,
		Boolean is enabled: true,
		Float is minWidthPt: 0.0,
		Float is maxWidthPt: 0.0,
		Float is heightPt: 0.0,
		String is tooltip: '',
		Function is onChange: local Function(String is next){},
		Function is onSubmit: local Function(String is val){},
		Function is onUp: local Function(){},
		Function is onDown: local Function(){}
	){
		:text: text;
		:placeholder: placeholder;
		:suffix: suffix;
		:clearable: clearable;
		:borderless: borderless;
		:borderEffect: borderEffect;
		:submitOnBlur: submitOnBlur;
		:enabled: enabled;
		:minWidthPt: minWidthPt;
		:maxWidthPt: maxWidthPt;
		:heightPt: heightPt;
		:tooltip: tooltip;
		cursor: text:length();
		selAnchor: cursor;
		:onChange: onChange;
		:onSubmit: onSubmit;
		:onUp: onUp;
		:onDown: onDown;
		history: UndoHistory(maxSteps: 40);
	}

	local Function of String is stripSuffix(String is s){
		if { suffix == '' } then { return s; }
		local Int is sl: s:length();
		local Int is fl: suffix:length();
		if { sl >= fl && s:substring(start: sl - fl, end: sl) == suffix } then {
			return s:substring(start: 0, end: sl - fl);
		}
		return s;
	}

	local Function of String is ensureSuffix(String is s){
		if { suffix == '' || s == '' } then { return s; }
		local Int is sl: s:length();
		local Int is fl: suffix:length();
		if { sl >= fl && s:substring(start: sl - fl, end: sl) == suffix } then { return s; }
		return s . suffix;
	}

	## Returns `true` when has selection.
	Function of Boolean is hasSelection(){
		return selAnchor != cursor;
	}

	## Computes/returns sel start (`Int`).
	Function of Int is selStart(){
		return if({ selAnchor < cursor }, { selAnchor }, { cursor });
	}

	## Computes/returns sel end (`Int`).
	Function of Int is selEnd(){
		return if({ selAnchor > cursor }, { selAnchor }, { cursor });
	}

	## Executes clear selection.
	Function is clearSelection(){
		selAnchor: cursor;
	}

	## Executes select all.
	Function is selectAll(){
		selAnchor: 0;
		cursor: text:length();
		resetCaretBlink();
	}

	local Function is resetCaretBlink(){
		caret:resetBlink();
		caretVisible: caret:visibleBlink;
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return enabled; }

	## Sets enabled using [next].
	replace Function is setEnabled(Boolean is next){
		if { enabled != next } then {
			enabled: next;
			if { !next } then {
				setFocused(next: false);
				hovered: false;
			}
			markLayoutDirty();
		}
	}
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }

	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){
		if { focused != next } then {
			focused: next;
			if { next } then {
				resetCaretBlink();
				text: stripSuffix(s: text);
				cursor: text:length();
				selAnchor: cursor;
			} else {
				keyRepeat:clear();
				caret:clearFocus();
				caretVisible: false;
				selectingDrag: false;
				if { submitOnBlur } then { onSubmit(text); }
				text: ensureSuffix(s: text);
				cursor: 0;
				selAnchor: 0;
				scrollX: 0;
			}
		}
	}

	## Sets text using [next].
	Function is setText(String is next){
		local String is val: if({ focused }, { stripSuffix(s: next) }, { next });
		text: val;
		if { cursor > text:length() } then { cursor: text:length(); }
		if { cursor < 0 } then { cursor: 0; }
		cursor: TextEditUtil:shared:snapToRuneStart(text: text, bytePos: cursor);
		selAnchor: cursor;
	}

	local Function is applyEdit(Int is start, Int is end, String is inserted, Int is kind){
		local Int is s0: Math:clamp(val: start, minVal: 0, maxVal: text:length());
		local Int is s1: Math:clamp(val: end, minVal: s0, maxVal: text:length());
		local String is deleted: text:substring(start: s0, end: s1);
		if { deleted == '' && inserted == '' } then { return; }
		local Int is prevCur: cursor;
		local Int is prevAnc: selAnchor;
		text: text:substring(start: 0, end: s0) . inserted . text:substring(start: s1, end: text:length());
		cursor: s0 + inserted:length();
		selAnchor: cursor;
		history:record(op: TextEditOp(
			offset: s0,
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

	local Function of Boolean is clearBtnVisible(){
		return clearable && text != '';
	}

	local Function of Rect is clearBtnRect(){
		if { !clearBtnVisible() || bounds:width <= 0 || bounds:height <= 0 } then { return Rect(); }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is sz: px(pt: (activeTheme:sizes:baseTextPt + activeTheme:sizes:compactControlPaddingPt * 2.0) * uiSf);
		local Int is h: if({ bounds:height > 4 }, { bounds:height - 4 }, { bounds:height });
		return Rect(x: bounds:x + bounds:width - sz - 2, y: bounds:y + ((bounds:height - h) / 2), width: sz, height: h);
	}

	local Function of Int is textStartX(){
		return bounds:x + px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Int is textEndX(){
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
		if { clearBtnVisible() } then {
			return clearBtnRect():x - px(pt: activeTheme:sizes:compactControlPaddingPt * activeTheme:sizes:uiScaleFactor);
		}
		return bounds:x + bounds:width - padX;
	}

	local Function of Int is fontPx(){
		local Int is px: :px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is hitTestX(Int is x){
		local Int is fpx: fontPx();
		local Int is relX: (x - textStartX()) + scrollX;
		local Int is best: 0;
		if { relX > 0 && text:length() > 0 } then {
			local Int is bestDist: relX;
			local Int is i: TextEditUtil:shared:nextRuneBytePos(text: text, bytePos: 0);
			while { i <= text:length() } {
				local Int is w: DrawContext:measureWidth(text: text:substring(start: 0, end: i), pixelHeight: fpx);
				local Int is d: if({ w >= relX }, { w - relX }, { relX - w });
				if { d <= bestDist } then {
					bestDist: d;
					best: i;
				}
				if { i >= text:length() } then {
					i: text:length() + 1;
				} else {
					i: TextEditUtil:shared:nextRuneBytePos(text: text, bytePos: i);
				}
			}
		}
		return best;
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
		local Int is ph: fontPx();
		local Int is h: if({ heightPt > 0.0 }, {
			px(pt: heightPt * uiSf)
		}, {
			DrawContext:measureHeight(pixelHeight: ph) + px(pt: activeTheme:sizes:controlPaddingPt * 2.0 * uiSf)
		});
		local Int is minW: px(pt: (if({ minWidthPt > 0.0 }, { minWidthPt }, { 180.0 })) * uiSf);
		local Int is w: if({ c:isBoundedW() && !borderless }, { c:maxW }, { minW });
		if { maxWidthPt > 0.0 } then {
			local Int is capW: px(pt: maxWidthPt * uiSf);
			if { w > capW } then { w: capW; }
		}
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		if { !borderless } then {
			local EffectConfig is fx: blendInteractiveEffect(effects: activeTheme:effects, active: focused);
			activeTheme:surface:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx, borderEffect: borderEffect);
		}

		local Int is ph: fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is ty: bounds:y + ((bounds:height - th) / 2);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:edge:color:toArgb();

		if { clearBtnVisible() } then {
			local Rect is cr: clearBtnRect();
			local Float is cx: (cr:x as Float) + ((cr:width as Float) * 0.5);
			local Float is cy: (cr:y as Float) + ((cr:height as Float) * 0.5);
			local Float is arm: 3.5 * uiSf;
			if { arm < 3.0 } then { arm: 3.0; }
			local Float is thick: 1.2 * uiSf;
			if { thick < 1.1 } then { thick: 1.1; }
			local Int is col: if({ clearHovered }, { fg }, { muted });
			ctx:drawLineF(x0: cx - arm, y0: cy - arm, x1: cx + arm, y1: cy + arm, color: col, thickness: thick);
			ctx:drawLineF(x0: cx + arm, y0: cy - arm, x1: cx - arm, y1: cy + arm, color: col, thickness: thick);
		}

		local Int is txStart: textStartX();
		local Int is txEnd: textEndX();
		local Int is clipW: txEnd - txStart;
		if { clipW <= 2 } then { return; }

		ctx:setClip(x: txStart, y: bounds:y + 1, w: clipW, h: bounds:height - 2);
		if { text == '' && !focused && placeholder != '' } then {
			ctx:drawText(x: txStart, y: ty, text: placeholder, color: muted, pixelHeight: ph);
		} else {
			local Int is cPos: Math:clamp(val: cursor, minVal: 0, maxVal: text:length());
			local Int is caretOff: if({ focused && cPos > 0 }, {
				DrawContext:measureWidth(text: text:substring(start: 0, end: cPos), pixelHeight: ph)
			}, { 0 });
			local Int is caretW: caret:widthPx(theme: activeTheme, scaleFactor: sf);
			if { focused } then {
				if { caretOff - scrollX > clipW - caretW } then { scrollX: caretOff - (clipW - caretW); }
				if { caretOff - scrollX < 0 } then { scrollX: caretOff; }
				if { scrollX < 0 } then { scrollX: 0; }
			} else {
				scrollX: 0;
			}

			if { focused && hasSelection() } then {
				local Int is s0: Math:clamp(val: selStart(), minVal: 0, maxVal: text:length());
				local Int is s1: Math:clamp(val: selEnd(), minVal: s0, maxVal: text:length());
				if { s1 > s0 } then {
					local Int is sx0: if({ s0 > 0 }, { DrawContext:measureWidth(text: text:substring(start: 0, end: s0), pixelHeight: ph) }, { 0 });
					local Int is sx1: DrawContext:measureWidth(text: text:substring(start: 0, end: s1), pixelHeight: ph);
					local Int is selW: sx1 - sx0;
					if { selW > 0 } then {
						activeTheme:highlight:render(ctx: ctx, x: txStart + sx0 - scrollX, y: ty, w: selW, h: th, scaleFactor: sf);
					}
				}
			}

			if { text != '' } then {
				ctx:drawText(x: txStart - scrollX, y: ty, text: text, color: fg, pixelHeight: ph);
			}
			if { focused } then {
				caret:paintAt(ctx: ctx, x: txStart + caretOff - scrollX, y: ty - 1, h: th + 2, theme: activeTheme, scaleFactor: sf);
			}
		}
		ctx:clearClip();
	}

	local Function is moveCursor(Int is nextPos, Boolean is extendSel){
		cursor: Math:clamp(val: nextPos, minVal: 0, maxVal: text:length());
		if { !extendSel } then { clearSelection(); }
		resetCaretBlink();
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
		if { inside && clearBtnVisible() && clearBtnRect():contains(px: pe:x, py: pe:y) } then {
			setFocused(next: true);
			applyEdit(start: 0, end: text:length(), inserted: '', kind: 0);
			notifyEdited();
			return true;
		}
		setFocused(next: inside);
		if { !inside } then { return false; }
		local Int is best: hitTestX(x: pe:x);
		local Int is nowMs: clock:monotonicMs();
		local Int is dist: if({ best >= lastClickPos }, { best - lastClickPos }, { lastClickPos - best });
		if { lastClickMs > 0 && (nowMs - lastClickMs) <= 450 && dist <= 2 } then {
			clickStreak: clickStreak + 1;
			if { clickStreak > 3 } then { clickStreak: 1; }
		} else {
			clickStreak: 1;
		}
		lastClickMs: nowMs;
		lastClickPos: best;
		if { clickStreak == 2 } then {
			selAnchor: TextEditUtil:shared:wordStartAt(text: text, pos: best);
			cursor: TextEditUtil:shared:wordEndAt(text: text, pos: best);
		} else { if { clickStreak == 3 } then {
			selectAll();
		} else {
			cursor: best;
			selAnchor: best;
			selectingDrag: true;
		} }
		resetCaretBlink();
		return true;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if { !enabled } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: containsPoint(x: pe:x, y: pe:y);
			if { inside != hovered } then {
				hovered: inside;
				anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 100);
			}
			clearHovered: clearBtnVisible() && clearBtnRect():contains(px: pe:x, py: pe:y);
			if { selectingDrag } then {
				local Int is pos: hitTestX(x: pe:x);
				if { pos != cursor } then {
					cursor: pos;
					resetCaretBlink();
				}
				return true;
			}
			return false;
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
				if { handled && !KeyCode:isEnter(key: pe:key) && pe:key != KeyCode:TAB } then {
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
		if { key == KeyCode:HOME } then {
			moveCursor(nextPos: 0, extendSel: shift);
			return true;
		}
		if { key == KeyCode:END } then {
			moveCursor(nextPos: text:length(), extendSel: shift);
			return true;
		}
		if { key == KeyCode:UP } then {
			onUp();
			return true;
		}
		if { key == KeyCode:DOWN } then {
			onDown();
			return true;
		}
		if { key == KeyCode:BACKSPACE } then {
			if { hasSelection() } then {
				applyEdit(start: selStart(), end: selEnd(), inserted: '', kind: 0);
				notifyEdited();
			} else {
				if { cursor > 0 } then {
					local Int is prevPos: TextEditUtil:shared:prevRuneBytePos(text: text, bytePos: cursor);
					applyEdit(start: prevPos, end: cursor, inserted: '', kind: 2);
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
				if { cursor < text:length() } then {
					local Int is nextPos: TextEditUtil:shared:nextRuneBytePos(text: text, bytePos: cursor);
					applyEdit(start: cursor, end: nextPos, inserted: '', kind: 3);
					notifyEdited();
				}
			}
			return true;
		}
		if { KeyCode:isEnter(key: key) } then {
			onSubmit(text);
			return true;
		}
		return false;
	}
}
