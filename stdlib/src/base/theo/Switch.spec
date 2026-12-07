#! Package base:theo
#! Focusable boolean toggle switch widget with optional label and keyboard/mouse activation.

Class of Widget is Switch{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind, TheoColor]],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	String is label: '';
	Boolean is checked: false;
	FocusTarget is focusTarget: FocusTarget();
	Function is onChange: local Function(Boolean is _checked){};
	Boolean is hovered: false;
	local Function is syncCheckedOut: local Function(Boolean is _next){};

	## Initializes a new [Switch] instance with static or reactive [label], [checked], and [visible].
	replace Function is init(
		String | TextEmitter is label: '',
		Boolean | BoolEmitter is checked: false,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onChange: local Function(Boolean is _checked){},
		Boolean | BoolEmitter is visible: true
	){
		:label: TheoBind:text(owner: :, prop: label, slot: 'label', onUpdate: local Function(String is next){
			:label: next;
			invalidate();
		});
		:checked: TheoBind:bool(owner: :, prop: checked, slot: 'checked', onUpdate: local Function(Boolean is next){
			if { :checked != next } then {
				:checked: next;
				invalidate();
			}
		});
		match(on: checked, when: [
			Boolean: local Function(Boolean is _b){},
			BoolEmitter: local Function(BoolEmitter is em){
				syncCheckedOut: local Function(Boolean is next){
					runMuted(action: { em:emit(value: next); });
				};
			}
		]);
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		:focusTarget: focusTarget;
		:onChange: onChange;
		hovered: false;
	}

	## Executes toggle.
	Function is toggle(){
		checked: !checked;
		local Function is syncFn: syncCheckedOut;
		syncFn(checked);
		onChange(checked);
		invalidate();
	}

	## Sets checked using [next].
	Function is setChecked(Boolean is next){
		if { checked == next } then { return; }
		checked: next;
		local Function is syncFn: syncCheckedOut;
		syncFn(checked);
		onChange(checked);
		invalidate();
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		local Int is w: 5;
		if { label != '' } then {
			w: label:runeCount() + 6;
		}
		if { w > maxW } then { return maxW; }
		return w;
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ 1 }

	local Function is paintTrack(TheoBuffer is buf, Int is tx, Int is ty, String is track, TheoColor is useFg, TheoColor is useBg, Boolean is bold){
		buf:setCell(x: tx, y: ty, ch: '▐', fg: useBg, bg: TheoColor:none());
		buf:drawText(x: tx + 1, y: ty, text: track, fg: useFg, bg: useBg, bold: bold);
		buf:setCell(x: tx + 4, y: ty, ch: '▌', fg: useBg, bg: TheoColor:none());
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		local Boolean is foc: focusTarget:focused;
		local TheoColor is useFg: if({ foc }, { activeTheme:buttonFocusFg }, { if({ hovered }, { activeTheme:buttonHoverFg }, { activeTheme:buttonFg }) });
		local TheoColor is useBg: if({ foc }, { activeTheme:buttonFocusBg }, { if({ hovered }, { activeTheme:buttonHoverBg }, { activeTheme:buttonBg }) });
		local String is track: if({ checked }, { '  ●' }, { '○  ' });
		local Boolean is bold: foc || hovered;

		if { label == '' } then {
			if { boxW >= 5 } then {
				paintTrack(buf: buf, tx: boxX, ty: boxY, track: track, useFg: useFg, useBg: useBg, bold: bold);
			} else {
				buf:drawText(x: boxX, y: boxY, text: track, fg: useFg, bg: useBg, bold: bold);
			}
			return;
		}

		local Int is maxLabel: boxW - 6;
		local String is shown: if({ maxLabel > 0 }, {
			if({ label:runeCount() > maxLabel }, { label:sliceRunes(start: 0, end: maxLabel) }, { label })
		}, { '' });
		if { shown != '' } then {
			buf:drawText(x: boxX, y: boxY, text: shown, fg: activeTheme:foreground, bg: TheoColor:none(), bold: bold);
			local Int is tx: boxX + shown:runeCount() + 1;
			if { tx + 5 <= boxX + boxW } then {
				paintTrack(buf: buf, tx: tx, ty: boxY, track: track, useFg: useFg, useBg: useBg, bold: bold);
			}
		} else {
			if { boxW >= 5 } then {
				paintTrack(buf: buf, tx: boxX, ty: boxY, track: track, useFg: useFg, useBg: useBg, bold: bold);
			}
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
			toggle();
			return true;
		}
		return false;
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !focusTarget:focused } then { return false; }
		if { event:isEnter() || event:key == ' ' } then {
			toggle();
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
