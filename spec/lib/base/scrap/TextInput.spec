#! Package base:scrap
#! Single-line text input supporting selection, undo/redo, clipboard/word shortcuts, horizontal scroll, and blinking caret.

Class of Node is TextInput{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'math', as Math()],
		['base', 'suit', [InputEvent, KeyCode, KeyMod]],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [MenuContext, ParsedEvent, TextCursor, TextEditOp, UndoHistory, TextEditUtil]]
	];

	String is text: '';
	String is placeholder: '';
	String is suffix: '';
	Int is cursor: 0;
	Int is selAnchor: 0;
	Int is scrollX: 0;
	Boolean is focused: false;
	Boolean is hovered: false;
	Boolean is enabled: true;
	Boolean is clearable: false;
	Boolean is borderless: false;
	Boolean is borderEffect: true;
	Boolean is submitOnBlur: false;
	Float is minWidthPt: 0.0;
	Float is heightPt: 0.0;
	Function is onChange: local Function(String is next){};
	Function is onSubmit: local Function(String is val){};
	Function is onUp: local Function(){};
	Function is onDown: local Function(){};

	TextCursor is caret: TextCursor();
	Boolean is caretVisible: true;
	local Int is lastClickMs: 0;
	local Int is clickStreak: 0;
	local Int is lastClickPos: -1;
	local Boolean is selectingDrag: false;
	local Boolean is clearHovered: false;
	local Time is clock: Time();
	UndoHistory is history: UndoHistory(maxSteps: 40);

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
		:heightPt: heightPt;
		:tooltip: tooltip;
		:cursor: text:length();
		:selAnchor: :cursor;
		:onChange: onChange;
		:onSubmit: onSubmit;
		:onUp: onUp;
		:onDown: onDown;
		:history: UndoHistory(maxSteps: 40);
	}

	local Function of String is stripSuffix(String is s){
		if({ :suffix == '' }, { return s; });
		local Int is sl: s:length();
		local Int is fl: :suffix:length();
		if({ sl >= fl && s:substring(start: sl - fl, end: sl) == :suffix }, {
			return s:substring(start: 0, end: sl - fl);
		});
		return s;
	}

	local Function of String is ensureSuffix(String is s){
		if({ :suffix == '' || s == '' }, { return s; });
		local Int is sl: s:length();
		local Int is fl: :suffix:length();
		if({ sl >= fl && s:substring(start: sl - fl, end: sl) == :suffix }, { return s; });
		return s . :suffix;
	}

	## Returns `true` when has selection.
	Function of Boolean is hasSelection(){
		return :selAnchor != :cursor;
	}

	## Computes/returns sel start (`Int`).
	Function of Int is selStart(){
		return if({ :selAnchor < :cursor }, { :selAnchor }, { :cursor });
	}

	## Computes/returns sel end (`Int`).
	Function of Int is selEnd(){
		return if({ :selAnchor > :cursor }, { :selAnchor }, { :cursor });
	}

	## Executes clear selection.
	Function is clearSelection(){
		:selAnchor: :cursor;
	}

	## Executes select all.
	Function is selectAll(){
		:selAnchor: 0;
		:cursor: :text:length();
		:resetCaretBlink();
	}

	local Function is resetCaretBlink(){
		:caret:resetBlink();
		:caretVisible: :caret:visibleBlink;
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return :enabled; }

	## Sets enabled using [next].
	Function is setEnabled(Boolean is next){
		if({ :enabled != next }, {
			:enabled: next;
			if({ !next }, {
				:focused: false;
				:hovered: false;
			});
			:markLayoutDirty();
		});
	}
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return :focused; }

	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){
		if({ :focused != next }, {
			:focused: next;
			if({ next }, {
				:resetCaretBlink();
				:text: :stripSuffix(s: :text);
				:cursor: :text:length();
				:selAnchor: :cursor;
			}, {
				:caret:clearFocus();
				:caretVisible: false;
				:selectingDrag: false;
				if({ :submitOnBlur }, { :onSubmit(:text); });
				:text: :ensureSuffix(s: :text);
				:cursor: 0;
				:selAnchor: 0;
				:scrollX: 0;
			});
		});
	}

	## Sets text using [next].
	Function is setText(String is next){
		local String is val: if({ :focused }, { :stripSuffix(s: next) }, { next });
		:text: val;
		if({ :cursor > :text:length() }, { :cursor: :text:length(); });
		if({ :cursor < 0 }, { :cursor: 0; });
		:selAnchor: :cursor;
	}

	local Function is applyEdit(Int is start, Int is end, String is inserted, Int is kind){
		local Int is s0: Math:clamp(val: start, minVal: 0, maxVal: :text:length());
		local Int is s1: Math:clamp(val: end, minVal: s0, maxVal: :text:length());
		local String is deleted: :text:substring(start: s0, end: s1);
		if({ deleted == '' && inserted == '' }, { return; });
		local Int is prevCur: :cursor;
		local Int is prevAnc: :selAnchor;
		:text: :text:substring(start: 0, end: s0) . inserted . :text:substring(start: s1, end: :text:length());
		:cursor: s0 + inserted:length();
		:selAnchor: :cursor;
		:history:record(op: TextEditOp(
			offset: s0,
			deletedText: deleted,
			insertedText: inserted,
			kind: kind,
			beforeCursor: prevCur,
			beforeAnchor: prevAnc,
			afterCursor: :cursor,
			afterAnchor: :selAnchor
		));
	}

	local Function is notifyEdited(){
		:resetCaretBlink();
		:onChange(:text);
	}

	## Returns `true` when can undo.
	Function of Boolean is canUndo(){ return :history:canUndo(); }
	## Returns `true` when can redo.
	Function of Boolean is canRedo(){ return :history:canRedo(); }

	## Performs undo, returning `true` on success.
	Function of Boolean is undo(){
		if({ !:history:canUndo() }, { return false; });
		local TextEditOp is op: :history:stepUndo();
		local Int is s0: Math:clamp(val: op:offset, minVal: 0, maxVal: :text:length());
		local Int is s1: Math:clamp(val: s0 + op:insertedText:length(), minVal: s0, maxVal: :text:length());
		:text: :text:substring(start: 0, end: s0) . op:deletedText . :text:substring(start: s1, end: :text:length());
		:cursor: Math:clamp(val: op:beforeCursor, minVal: 0, maxVal: :text:length());
		:selAnchor: Math:clamp(val: op:beforeAnchor, minVal: 0, maxVal: :text:length());
		:notifyEdited();
		return true;
	}

	## Performs redo, returning `true` on success.
	Function of Boolean is redo(){
		if({ !:history:canRedo() }, { return false; });
		local TextEditOp is op: :history:stepRedo();
		local Int is s0: Math:clamp(val: op:offset, minVal: 0, maxVal: :text:length());
		local Int is s1: Math:clamp(val: s0 + op:deletedText:length(), minVal: s0, maxVal: :text:length());
		:text: :text:substring(start: 0, end: s0) . op:insertedText . :text:substring(start: s1, end: :text:length());
		:cursor: Math:clamp(val: op:afterCursor, minVal: 0, maxVal: :text:length());
		:selAnchor: Math:clamp(val: op:afterAnchor, minVal: 0, maxVal: :text:length());
		:notifyEdited();
		return true;
	}

	## Executes copy selection.
	Function is copySelection(){
		if({ !:hasSelection() }, { return; });
		local String is sel: :text:substring(start: :selStart(), end: :selEnd());
		if({ sel != '' }, { TextEditUtil:shared:writeClipboard(text: sel); });
	}

	## Executes cut selection.
	Function is cutSelection(){
		if({ !:hasSelection() }, { return; });
		:copySelection();
		:applyEdit(start: :selStart(), end: :selEnd(), inserted: '', kind: 0);
		:notifyEdited();
	}

	## Executes paste text.
	Function is pasteText(){
		local String is clip: TextEditUtil:shared:readClipboard();
		if({ clip == '' }, { return; });
		local Int is s0: if({ :hasSelection() }, { :selStart() }, { :cursor });
		local Int is s1: if({ :hasSelection() }, { :selEnd() }, { :cursor });
		:applyEdit(start: s0, end: s1, inserted: clip, kind: 0);
		:notifyEdited();
	}

	local Function of Boolean is clearBtnVisible(){
		return :clearable && :text != '';
	}

	local Function of Rect is clearBtnRect(){
		if({ !:clearBtnVisible() || :bounds:width <= 0 || :bounds:height <= 0 }, { return Rect(); });
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is sz: :px(pt: (:activeTheme:sizes:baseTextPt + :activeTheme:sizes:compactControlPaddingPt * 2.0) * uiSf);
		local Int is h: if({ :bounds:height > 4 }, { :bounds:height - 4 }, { :bounds:height });
		return Rect(x: :bounds:x + :bounds:width - sz - 2, y: :bounds:y + ((:bounds:height - h) / 2), width: sz, height: h);
	}

	local Function of Int is textStartX(){
		return :bounds:x + :px(pt: :activeTheme:sizes:controlPaddingPt * :activeTheme:sizes:uiScaleFactor);
	}

	local Function of Int is textEndX(){
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * :activeTheme:sizes:uiScaleFactor);
		if({ :clearBtnVisible() }, {
			return :clearBtnRect():x - :px(pt: :activeTheme:sizes:compactControlPaddingPt * :activeTheme:sizes:uiScaleFactor);
		});
		return :bounds:x + :bounds:width - padX;
	}

	local Function of Int is fontPx(){
		local Int is px: :px(pt: :activeTheme:sizes:baseTextPt * :activeTheme:sizes:uiScaleFactor);
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is hitTestX(Int is x){
		local Int is fpx: :fontPx();
		local Int is relX: (x - :textStartX()) + :scrollX;
		local Int is best: 0;
		if({ relX > 0 && :text:length() > 0 }, {
			local Int is bestDist: relX;
			local Int is i: 1;
			while({ i <= :text:length() }, {
				local Int is w: DrawContext:measureWidth(text: :text:substring(start: 0, end: i), pixelHeight: fpx);
				local Int is d: if({ w >= relX }, { w - relX }, { relX - w });
				if({ d <= bestDist }, {
					bestDist: d;
					best: i;
				});
				i: i + 1;
			});
		});
		return best;
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is baseActive: :anim:step(nowMs: nowMs);
		local Boolean is blinkActive: :caret:stepBlink(nowMs: nowMs, active: :focused);
		:caretVisible: :caret:visibleBlink;
		return baseActive || blinkActive;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :fontPx();
		local Int is h: if({ :heightPt > 0.0 }, {
			:px(pt: :heightPt * uiSf)
		}, {
			DrawContext:measureHeight(pixelHeight: ph) + :px(pt: :activeTheme:sizes:controlPaddingPt * 2.0 * uiSf)
		});
		local Int is minW: :px(pt: (if({ :minWidthPt > 0.0 }, { :minWidthPt }, { 180.0 })) * uiSf);
		local Int is w: if({ c:isBoundedW() && !:borderless }, { c:maxW }, { minW });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		if({ !:borderless }, {
			local EffectConfig is fx: :blendInteractiveEffect(effects: :activeTheme:effects, active: :focused);
			:activeTheme:surface:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx, borderEffect: :borderEffect);
		});

		local Int is ph: :fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is ty: :bounds:y + ((:bounds:height - th) / 2);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: :activeTheme:foreground:edge:color:toArgb();

		if({ :clearBtnVisible() }, {
			local Rect is cr: :clearBtnRect();
			local Int is cw: DrawContext:measureWidth(text: 'x', pixelHeight: ph);
			ctx:drawText(
				x: cr:x + ((cr:width - cw) / 2),
				y: cr:y + ((cr:height - th) / 2),
				text: 'x',
				color: if({ :clearHovered }, { fg }, { muted }),
				pixelHeight: ph
			);
		});

		local Int is txStart: :textStartX();
		local Int is txEnd: :textEndX();
		local Int is clipW: txEnd - txStart;
		if({ clipW <= 2 }, { return; });

		ctx:setClip(x: txStart, y: :bounds:y + 1, w: clipW, h: :bounds:height - 2);
		if({ :text == '' && !:focused && :placeholder != '' }, {
			ctx:drawText(x: txStart, y: ty, text: :placeholder, color: muted, pixelHeight: ph);
		}, {
			local Int is cPos: Math:clamp(val: :cursor, minVal: 0, maxVal: :text:length());
			local Int is caretOff: if({ :focused && cPos > 0 }, {
				DrawContext:measureWidth(text: :text:substring(start: 0, end: cPos), pixelHeight: ph)
			}, { 0 });
			local Int is caretW: :caret:widthPx(theme: :activeTheme, scaleFactor: sf);
			if({ :focused }, {
				if({ caretOff - :scrollX > clipW - caretW }, { :scrollX: caretOff - (clipW - caretW); });
				if({ caretOff - :scrollX < 0 }, { :scrollX: caretOff; });
				if({ :scrollX < 0 }, { :scrollX: 0; });
			}, {
				:scrollX: 0;
			});

			if({ :focused && :hasSelection() }, {
				local Int is s0: Math:clamp(val: :selStart(), minVal: 0, maxVal: :text:length());
				local Int is s1: Math:clamp(val: :selEnd(), minVal: s0, maxVal: :text:length());
				if({ s1 > s0 }, {
					local Int is sx0: if({ s0 > 0 }, { DrawContext:measureWidth(text: :text:substring(start: 0, end: s0), pixelHeight: ph) }, { 0 });
					local Int is sx1: DrawContext:measureWidth(text: :text:substring(start: 0, end: s1), pixelHeight: ph);
					local Int is selW: sx1 - sx0;
					if({ selW > 0 }, {
						:activeTheme:highlight:render(ctx: ctx, x: txStart + sx0 - :scrollX, y: ty, w: selW, h: th, scaleFactor: sf);
					});
				});
			});

			if({ :text != '' }, {
				ctx:drawText(x: txStart - :scrollX, y: ty, text: :text, color: fg, pixelHeight: ph);
			});
			if({ :focused }, {
				:caret:paintAt(ctx: ctx, x: txStart + caretOff - :scrollX, y: ty - 1, h: th + 2, theme: :activeTheme, scaleFactor: sf);
			});
		});
		ctx:clearClip();
	}

	local Function is moveCursor(Int is nextPos, Boolean is extendSel){
		:cursor: Math:clamp(val: nextPos, minVal: 0, maxVal: :text:length());
		if({ !extendSel }, { :clearSelection(); });
		:resetCaretBlink();
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if({ !:enabled }, { return false; });
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
			if({ inside != :hovered }, {
				:hovered: inside;
				:anim:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 100);
			});
			:clearHovered: :clearBtnVisible() && :clearBtnRect():contains(px: pe:x, py: pe:y);
			if({ :selectingDrag }, {
				local Int is pos: :hitTestX(x: pe:x);
				if({ pos != :cursor }, {
					:cursor: pos;
					:resetCaretBlink();
				});
				return true;
			});
			return false;
		});

		if({ pe:kind == 2 && pe:isLeftButton() }, {
			if({ pe:pressed }, {
				local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
				if({ inside && :clearBtnVisible() && :clearBtnRect():contains(px: pe:x, py: pe:y) }, {
					:setFocused(next: true);
					:applyEdit(start: 0, end: :text:length(), inserted: '', kind: 0);
					:notifyEdited();
					return true;
				});
				:setFocused(next: inside);
				if({ inside }, {
					local Int is best: :hitTestX(x: pe:x);
					local Int is nowMs: :clock:monotonicMs();
					local Int is dist: if({ best >= :lastClickPos }, { best - :lastClickPos }, { :lastClickPos - best });
					if({ :lastClickMs > 0 && (nowMs - :lastClickMs) <= 450 && dist <= 2 }, {
						:clickStreak: :clickStreak + 1;
						if({ :clickStreak > 3 }, { :clickStreak: 1; });
					}, {
						:clickStreak: 1;
					});
					:lastClickMs: nowMs;
					:lastClickPos: best;
					if({ :clickStreak == 2 }, {
						:selAnchor: TextEditUtil:shared:wordStartAt(text: :text, pos: best);
						:cursor: TextEditUtil:shared:wordEndAt(text: :text, pos: best);
					}, {
						if({ :clickStreak == 3 }, {
							:selectAll();
						}, {
							:cursor: best;
							:selAnchor: best;
							:selectingDrag: true;
						});
					});
					:resetCaretBlink();
					return true;
				});
				return false;
			}, {
				if({ :selectingDrag }, {
					:selectingDrag: false;
					return true;
				});
			});
		});
		if({ pe:kind == 2 && pe:isRightButton() && !pe:pressed && :containsPoint(x: pe:x, y: pe:y) }, {
			:setFocused(next: true);
			local Boolean is hasSel: :hasSelection();
			local Boolean is hasClip: TextEditUtil:shared:readClipboard() != '';
			MenuContext:openEditShared(
				x: pe:x,
				y: pe:y,
				onCut: local Function(){ :cutSelection(); },
				onCopy: local Function(){ :copySelection(); },
				onPaste: local Function(){ :pasteText(); },
				onSelectAll: local Function(){ :selectAll(); },
				canCut: hasSel,
				canCopy: hasSel,
				canPaste: hasClip,
				canSelectAll: :text:length() > 0
			);
			return true;
		});
		if({ !:focused }, { return false; });

		if({ pe:kind == 5 && pe:codepoint >= 32 }, {
			if({ KeyMod:hasCtrl(mods: pe:mods) || KeyMod:hasAlt(mods: pe:mods) }, { return false; });
			local String is ch: '':fromCharCode(code: pe:codepoint);
			local Int is s0: if({ :hasSelection() }, { :selStart() }, { :cursor });
			local Int is s1: if({ :hasSelection() }, { :selEnd() }, { :cursor });
			local Int is editKind: if({ s1 > s0 }, { 0 }, { 1 });
			:applyEdit(start: s0, end: s1, inserted: ch, kind: editKind);
			:notifyEdited();
			return true;
		});

		if({ pe:kind == 4 && pe:pressed }, {
			local Boolean is ctrl: KeyMod:hasCtrl(mods: pe:mods);
			local Boolean is shift: KeyMod:hasShift(mods: pe:mods);
			if({ ctrl }, {
				if({ pe:key == 97 || pe:key == 65 || pe:key == 1 }, { :selectAll(); return true; });
				if({ pe:key == 99 || pe:key == 67 || pe:key == 3 }, { :copySelection(); return true; });
				if({ pe:key == 120 || pe:key == 88 || pe:key == 24 }, { :cutSelection(); return true; });
				if({ pe:key == 118 || pe:key == 86 || pe:key == 22 }, { :pasteText(); return true; });
				if({ pe:key == 122 || pe:key == 90 || pe:key == 26 }, {
					if({ shift }, { :redo(); }, { :undo(); });
					return true;
				});
				if({ pe:key == 121 || pe:key == 89 || pe:key == 25 }, { :redo(); return true; });
				if({ pe:key == KeyCode:LEFT }, {
					:moveCursor(nextPos: TextEditUtil:shared:wordLeftPos(text: :text, pos: :cursor), extendSel: shift);
					return true;
				});
				if({ pe:key == KeyCode:RIGHT }, {
					:moveCursor(nextPos: TextEditUtil:shared:wordRightPos(text: :text, pos: :cursor), extendSel: shift);
					return true;
				});
				if({ pe:key == KeyCode:BACKSPACE }, {
					if({ :hasSelection() }, {
						:applyEdit(start: :selStart(), end: :selEnd(), inserted: '', kind: 0);
						:notifyEdited();
					}, {
						local Int is wl: TextEditUtil:shared:wordLeftPos(text: :text, pos: :cursor);
						if({ wl < :cursor }, {
							:applyEdit(start: wl, end: :cursor, inserted: '', kind: 0);
							:notifyEdited();
						});
					});
					return true;
				});
				if({ pe:key == KeyCode:DELETE }, {
					if({ :hasSelection() }, {
						:applyEdit(start: :selStart(), end: :selEnd(), inserted: '', kind: 0);
						:notifyEdited();
					}, {
						local Int is wr: TextEditUtil:shared:wordRightPos(text: :text, pos: :cursor);
						if({ wr > :cursor }, {
							:applyEdit(start: :cursor, end: wr, inserted: '', kind: 0);
							:notifyEdited();
						});
					});
					return true;
				});
				return false;
			});

			if({ pe:key == KeyCode:LEFT }, {
				if({ !shift && :hasSelection() }, {
					:moveCursor(nextPos: :selStart(), extendSel: false);
				}, {
					:moveCursor(nextPos: :cursor - 1, extendSel: shift);
				});
				return true;
			});
			if({ pe:key == KeyCode:RIGHT }, {
				if({ !shift && :hasSelection() }, {
					:moveCursor(nextPos: :selEnd(), extendSel: false);
				}, {
					:moveCursor(nextPos: :cursor + 1, extendSel: shift);
				});
				return true;
			});
			if({ pe:key == KeyCode:HOME }, {
				:moveCursor(nextPos: 0, extendSel: shift);
				return true;
			});
			if({ pe:key == KeyCode:END }, {
				:moveCursor(nextPos: :text:length(), extendSel: shift);
				return true;
			});
			if({ pe:key == KeyCode:UP }, {
				:onUp();
				return true;
			});
			if({ pe:key == KeyCode:DOWN }, {
				:onDown();
				return true;
			});
			if({ pe:key == KeyCode:BACKSPACE }, {
				if({ :hasSelection() }, {
					:applyEdit(start: :selStart(), end: :selEnd(), inserted: '', kind: 0);
					:notifyEdited();
				}, {
					if({ :cursor > 0 }, {
						:applyEdit(start: :cursor - 1, end: :cursor, inserted: '', kind: 2);
						:notifyEdited();
					});
				});
				return true;
			});
			if({ pe:key == KeyCode:DELETE }, {
				if({ :hasSelection() }, {
					:applyEdit(start: :selStart(), end: :selEnd(), inserted: '', kind: 0);
					:notifyEdited();
				}, {
					if({ :cursor < :text:length() }, {
						:applyEdit(start: :cursor, end: :cursor + 1, inserted: '', kind: 3);
						:notifyEdited();
					});
				});
				return true;
			});
			if({ KeyCode:isEnter(key: pe:key) }, {
				:onSubmit(:text);
				return true;
			});
		});
		return false;
	}
}
