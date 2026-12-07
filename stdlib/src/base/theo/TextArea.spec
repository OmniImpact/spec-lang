#! Package base:theo
#! Focusable, scrollable multi-line text editing widget.

Class of Widget is TextArea{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind]],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	Array of String is lines: Array(['']);
	Int is cursorRow: 0;
	Int is cursorCol: 0;
	Int is scrollX: 0;
	Int is scrollY: 0;
	Boolean is followCursor: true;
	FocusTarget is focusTarget: FocusTarget();
	Function is onChange: local Function(String is _s){};
	Function is syncTextOut: local Function(String is _s){};

	## Initializes a new [TextArea] instance with static or reactive [value] and [visible].
	replace Function is init(
		String | TextEmitter is value: '',
		FocusTarget is focusTarget: FocusTarget(),
		Function is onChange: local Function(String is _s){},
		Boolean | BoolEmitter is visible: true
	){
		:focusTarget: focusTarget;
		:onChange: onChange;
		local String is initial: TheoBind:text(owner: :, prop: value, slot: 'value', onUpdate: local Function(String is next){
			setText(text: next);
			invalidate();
		});
		match(on: value, when: [
			String: local Function(String is _s){},
			TextEmitter: local Function(TextEmitter is em){
				syncTextOut: local Function(String is next){
					runMuted(action: { em:emit(value: next); });
				};
			}
		]);
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		setText(text: initial);
	}

	## Binds [value] reactively (two-way) after construction.
	Function is bindValue(TextEmitter is value){
		setText(text: value:current());
		syncTextOut: local Function(String is next){
			runMuted(action: { value:emit(value: next); });
		};
		trackBinding(slot: 'value', emitter: value, collector: value:collect(onEmit: local Function(String is next){
			if { !isMuted() } then {
				setText(text: next);
				invalidate();
			}
		}));
	}

	## Sets text using [text].
	Function is setText(String is text){
		if { text == '' } then {
			lines: Array(['']);
		} else {
			lines: text:split(delimiter: "\n");
			if { lines:length() == 0 } then {
				lines: Array(['']);
			}
		}
		if { cursorRow >= lines:length() } then { cursorRow: lines:length() - 1; }
		local Int is rowLen: lines:get(index: cursorRow):length();
		if { cursorCol > rowLen } then { cursorCol: rowLen; }
		onLinesChanged();
	}

	## Handles the lines changed callback.
	Function is onLinesChanged(){
		return;
	}

	## Executes paint line with [buf], [y], [lineIndex], [rawLine], ....
	Function is paintLine(TheoBuffer is buf, Int is y, Int is lineIndex, String is rawLine, Int is scrollX){
		local String is ln: rawLine:replaceAll(search: "\t", replacement: '    ');
		if { scrollX > 0 } then {
			if { scrollX < ln:length() } then {
				ln: ln:substring(start: scrollX, end: ln:length());
			} else {
				ln: '';
			}
		}
		buf:drawText(x: boxX, y: y, text: ln);
	}

	## Returns text.
	Function of String is getText(){ lines:join(separator: "\n") }

	local Function is notifyChanged(){
		onLinesChanged();
		local String is fullText: getText();
		local Function is syncFn: syncTextOut;
		syncFn(fullText);
		runMuted(action: {
			onChange(fullText);
		});
		invalidate();
	}

	local Function is clampCursor(){
		if { cursorRow < 0 } then { cursorRow: 0; }
		if { cursorRow >= lines:length() } then { cursorRow: lines:length() - 1; }
		local Int is len: lines:get(index: cursorRow):length();
		if { cursorCol < 0 } then { cursorCol: 0; }
		if { cursorCol > len } then { cursorCol: len; }
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ maxH }

	local Function of Int is visualCol(String is ln, Int is col){
		local Int is vis: 0;
		local Int is i: 0;
		local Int is n: ln:length();
		while { i < col && i < n } {
			local Int is b: ln:byteAt(index: i, default: 32);
			if { b == 9 } then {
				vis: vis + 4;
				i: i + 1;
			} else {
				local Int is step: 1;
				if { b >= 240 && b < 248 } then { step: 4; } else {
					if { b >= 224 && b < 240 } then { step: 3; } else {
						if { b >= 192 && b < 224 } then { step: 2; }
					}
				}
				vis: vis + 1;
				i: i + step;
			}
		}
		return vis;
	}

	## Computes/returns scroll offset y (`Int`).
	replace Function of Int is scrollOffsetY(){ scrollY }

	## Computes/returns scroll content h (`Int`).
	replace Function of Int is scrollContentH(){ lines:length() }

	## Computes/returns scroll viewport h (`Int`).
	replace Function of Int is scrollViewportH(){ boxH }

	## Computes/returns scroll offset x (`Int`).
	replace Function of Int is scrollOffsetX(){ scrollX }

	## Computes/returns scroll content w (`Int`).
	replace Function of Int is scrollContentW(){
		local Int is maxW: 0;
		local Int is i: 0;
		while { i < lines:length() } {
			local String is ln: lines:get(index: i);
			local Int is w: visualCol(ln: ln, col: ln:length());
			if { w > maxW } then { maxW: w; }
			i: i + 1;
		}
		return maxW;
	}

	## Computes/returns scroll viewport w (`Int`).
	replace Function of Int is scrollViewportW(){ boxW }

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		if { followCursor } then {
			if { cursorRow < scrollY } then { scrollY: cursorRow; }
			if { cursorRow >= scrollY + boxH } then { scrollY: cursorRow - boxH + 1; }
		}
		if { scrollY < 0 } then { scrollY: 0; }

		local Int is visCol: 0;
		if { focusTarget:focused } then {
			local String is curLine: lines:get(index: cursorRow);
			visCol: visualCol(ln: curLine, col: cursorCol);
			if { followCursor } then {
				if { visCol < scrollX } then { scrollX: visCol; }
				if { visCol >= scrollX + boxW } then { scrollX: visCol - boxW + 1; }
			}
			if { scrollX < 0 } then { scrollX: 0; }
		}

		local Int is r: 0;
		while { r < boxH && scrollY + r < lines:length() } {
			paintLine(buf: buf, y: boxY + r, lineIndex: scrollY + r, rawLine: lines:get(index: scrollY + r), scrollX: scrollX);
			r: r + 1;
		}
		if { focusTarget:focused } then {
			local Int is drawRow: cursorRow - scrollY;
			local Int is drawCol: visCol - scrollX;
			if { drawRow >= 0 && drawRow < boxH && drawCol >= 0 && drawCol < boxW } then {
				renderer:setCursor(visible: true, x: boxX + drawCol, y: boxY + drawRow, style: 5, color: '#ffffff');
			}
		}
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !containsPoint(x: event:x, y: event:y) } then { return false; }
		if { event:isWheelUp() } then {
			if { scrollY > 0 } then {
				scrollY: scrollY - 3;
				if { scrollY < 0 } then { scrollY: 0; }
				followCursor: false;
				invalidate();
				return true;
			}
			return false;
		}
		if { event:isWheelDown() } then {
			local Int is maxScroll: lines:length() - boxH;
			if { maxScroll < 0 } then { maxScroll: 0; }
			if { scrollY < maxScroll } then {
				scrollY: scrollY + 3;
				if { scrollY > maxScroll } then { scrollY: maxScroll; }
				followCursor: false;
				invalidate();
				return true;
			}
			return false;
		}
		if { event:isLeftPress() } then {
			focusTarget:requestFocus();
			local Int is targetRow: scrollY + (event:y - boxY);
			if { targetRow < 0 } then { targetRow: 0; }
			if { targetRow >= lines:length() } then { targetRow: lines:length() - 1; }
			local Int is targetVis: scrollX + (event:x - boxX);
			if { targetVis < 0 } then { targetVis: 0; }
			local String is ln: lines:get(index: targetRow);
			local Int is col: 0;
			local Int is vis: 0;
			local Boolean is done: false;
			while { !done && col < ln:length() && vis < targetVis } {
				local Int is step: if({ ln:charAt(index: col, default: '') == "\t" }, { 4 }, { 1 });
				if { vis + step > targetVis } then {
					done: true;
				} else {
					vis: vis + step;
					col: col + 1;
				}
			}
			cursorRow: targetRow;
			cursorCol: col;
			followCursor: true;
			invalidate();
			return true;
		}
		return false;
	}

	local Function is insertNewlineAtCursor(){
		local String is cur: lines:get(index: cursorRow);
		local String is left: cur:substring(start: 0, end: cursorCol);
		local String is right: cur:substring(start: cursorCol, end: cur:length());
		lines:set(index: cursorRow, item: left);
		local Array of String is nextLines: Array();
		local Int is i: 0;
		while { i < lines:length() } {
			nextLines:add(item: lines:get(index: i));
			if { i == cursorRow } then {
				nextLines:add(item: right);
			}
			i: i + 1;
		}
		lines: nextLines;
		cursorRow: cursorRow + 1;
		cursorCol: 0;
		notifyChanged();
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !focusTarget:focused } then { return false; }
		followCursor: true;
		if { event:isUp() } then {
			if { cursorRow > 0 } then { cursorRow: cursorRow - 1; clampCursor(); invalidate(); }
			return true;
		}
		if { event:isDown() } then {
			if { cursorRow + 1 < lines:length() } then { cursorRow: cursorRow + 1; clampCursor(); invalidate(); }
			return true;
		}
		if { event:isLeft() } then {
			if { cursorCol > 0 } then {
				cursorCol: cursorCol - 1;
			} else {
				if { cursorRow > 0 } then {
					cursorRow: cursorRow - 1;
					cursorCol: lines:get(index: cursorRow):length();
				}
			}
			invalidate();
			return true;
		}
		if { event:isRight() } then {
			local Int is len: lines:get(index: cursorRow):length();
			if { cursorCol < len } then {
				cursorCol: cursorCol + 1;
			} else {
				if { cursorRow + 1 < lines:length() } then {
					cursorRow: cursorRow + 1;
					cursorCol: 0;
				}
			}
			invalidate();
			return true;
		}
		if { event:isHome() } then {
			cursorCol: 0;
			invalidate();
			return true;
		}
		if { event:isEnd() } then {
			cursorCol: lines:get(index: cursorRow):length();
			invalidate();
			return true;
		}
		if { event:isEnter() } then {
			insertNewlineAtCursor();
			return true;
		}
		if { event:isBackspace() } then {
			if { cursorCol > 0 } then {
				local String is cur: lines:get(index: cursorRow);
				local String is left: cur:substring(start: 0, end: cursorCol - 1);
				local String is right: cur:substring(start: cursorCol, end: cur:length());
				lines:set(index: cursorRow, item: "{{left}}{{right}}");
				cursorCol: cursorCol - 1;
				notifyChanged();
			} else {
				if { cursorRow > 0 } then {
					local String is prev: lines:get(index: cursorRow - 1);
					local String is cur: lines:get(index: cursorRow);
					local Int is joinCol: prev:length();
					lines:set(index: cursorRow - 1, item: "{{prev}}{{cur}}");
					lines:removeAt(index: cursorRow);
					cursorRow: cursorRow - 1;
					cursorCol: joinCol;
					notifyChanged();
				}
			}
			return true;
		}
		if { event:isDelete() } then {
			local String is cur: lines:get(index: cursorRow);
			if { cursorCol < cur:length() } then {
				local String is left: cur:substring(start: 0, end: cursorCol);
				local String is right: cur:substring(start: cursorCol + 1, end: cur:length());
				lines:set(index: cursorRow, item: "{{left}}{{right}}");
				notifyChanged();
			} else {
				if { cursorRow + 1 < lines:length() } then {
					local String is nextLn: lines:get(index: cursorRow + 1);
					lines:set(index: cursorRow, item: "{{cur}}{{nextLn}}");
					lines:removeAt(index: cursorRow + 1);
					notifyChanged();
				}
			}
			return true;
		}
		if { event:isTab() } then {
			local String is cur: lines:get(index: cursorRow);
			local String is left: cur:substring(start: 0, end: cursorCol);
			local String is right: cur:substring(start: cursorCol, end: cur:length());
			lines:set(index: cursorRow, item: "{{left}}\t{{right}}");
			cursorCol: cursorCol + 1;
			notifyChanged();
			return true;
		}
		if { event:isChar() && !event:ctrl && !event:alt } then {
			local String is cur: lines:get(index: cursorRow);
			local String is left: cur:substring(start: 0, end: cursorCol);
			local String is right: cur:substring(start: cursorCol, end: cur:length());
			lines:set(index: cursorRow, item: "{{left}}{{event:key}}{{right}}");
			cursorCol: cursorCol + event:key:length();
			notifyChanged();
			return true;
		}
		return false;
	}

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		targets:add(item: focusTarget);
		owners:add(item: :);
	}
}
