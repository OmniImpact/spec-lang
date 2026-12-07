#! Package base:theo
#! Focusable push button widget with background highlight and optional Ctrl+letter shortcut.

Class of Widget is Button{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind, ShortcutKey, TheoColor]],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	String is label: '';
	ShortcutKey is shortcut: ShortcutKey:none();
	Int is width: 0;
	Int is padX: 0;
	Int is padY: 0;
	FocusTarget is focusTarget: FocusTarget();
	TheoColor is fg: TheoColor:none();
	TheoColor is bg: TheoColor:none();
	TheoColor is focusFg: TheoColor:none();
	TheoColor is focusBg: TheoColor:none();
	TheoColor is hoverFg: TheoColor:none();
	TheoColor is hoverBg: TheoColor:none();
	Boolean is hovered: false;
	Function is onClick: {};

	replace Function is init(
		String | TextEmitter is label,
		Function is onClick: {},
		FocusTarget is focusTarget: FocusTarget(),
		ShortcutKey is shortcut: ShortcutKey:none(),
		String is shortcutKey: '',
		Int is width: 0,
		Int is padX: 0,
		Int is padY: 0,
		TheoColor is fg: TheoColor:none(),
		TheoColor is bg: TheoColor:none(),
		TheoColor is focusFg: TheoColor:none(),
		TheoColor is focusBg: TheoColor:none(),
		TheoColor is hoverFg: TheoColor:none(),
		TheoColor is hoverBg: TheoColor:none(),
		Boolean | BoolEmitter is visible: true
	){
		:label: TheoBind:text(owner: :, prop: label, slot: 'label', onUpdate: local Function(String is next){
			:label: next;
			invalidate();
		});
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		:shortcut: if({ shortcut:isSet() }, { shortcut }, { if({ shortcutKey != '' }, { ShortcutKey:ctrl(key: shortcutKey) }, { ShortcutKey:none() }) });
		:width: width;
		:padX: padX;
		:padY: padY;
		:onClick: onClick;
		:focusTarget: focusTarget;
		:fg: fg;
		:bg: bg;
		:focusFg: focusFg;
		:focusBg: focusBg;
		:hoverFg: hoverFg;
		:hoverBg: hoverBg;
		hovered: false;
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		if { width > 0 } then {
			if { width > maxW } then { return maxW; }
			return width;
		}
		local Int is w: label:runeCount() + (padX * 2);
		if { w > maxW } then { return maxW; }
		return w;
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		local Int is h: 1 + (padY * 2);
		if { h > maxH } then { return maxH; }
		return h;
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		local Boolean is foc: focusTarget:focused;
		local TheoColor is effFg: if({ fg:isSet() }, { fg }, { activeTheme:buttonFg });
		local TheoColor is effBg: if({ bg:isSet() }, { bg }, { activeTheme:buttonBg });
		local TheoColor is effFocusFg: if({ focusFg:isSet() }, { focusFg }, { activeTheme:buttonFocusFg });
		local TheoColor is effFocusBg: if({ focusBg:isSet() }, { focusBg }, { activeTheme:buttonFocusBg });
		local TheoColor is effHoverFg: if({ hoverFg:isSet() }, { hoverFg }, { activeTheme:buttonHoverFg });
		local TheoColor is effHoverBg: if({ hoverBg:isSet() }, { hoverBg }, { activeTheme:buttonHoverBg });
		local TheoColor is useFg: if({ foc }, { effFocusFg }, { if({ hovered }, { effHoverFg }, { effFg }) });
		local TheoColor is useBg: if({ foc }, { effFocusBg }, { if({ hovered }, { effHoverBg }, { effBg }) });
		local Boolean is underlinedShortcut: false;
		local Int is n: label:runeCount();
		local Int is padLeft: 0;
		if { boxW > n } then {
			padLeft: (boxW - n) / 2;
		}
		local Int is textRow: boxY + (boxH - 1) / 2;
		local Int is row: 0;
		while { row < boxH } {
			local Int is py: boxY + row;
			local Int is col: 0;
			while { col < boxW } {
				local String is ch: ' ';
				local Boolean is under: false;
				if { py == textRow } then {
					local Int is li: col - padLeft;
					if { li >= 0 && li < n } then {
						ch: label:runeAt(runeIndex: li, default: ' ');
						if { !underlinedShortcut && shortcut:matchesChar(ch: ch) } then {
							under: true;
							underlinedShortcut: true;
						}
					}
				}
				buf:setCell(x: boxX + col, y: py, ch: ch, fg: useFg, bg: useBg, bold: foc || hovered, underline: under);
				col: col + 1;
			}
			row: row + 1;
		}
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		local Boolean is inside: containsPoint(x: event:x, y: event:y);
		if { event:isMove() } then {
			if { hovered != inside } then {
				hovered: inside;
				focusTarget:setHovered(next: inside);
				return true;
			}
			return false;
		}
		if { event:isLeftPress() && inside } then {
			focusTarget:requestFocus();
			onClick();
			return true;
		}
		return false;
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { shortcut:matches(event: event) } then {
			onClick();
			return true;
		}
		if { !focusTarget:focused } then { return false; }
		if { event:isEnter() || (event:isChar() && event:key == ' ') } then {
			onClick();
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
