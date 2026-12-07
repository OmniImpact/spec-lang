#! Package base:theo
#! Single-line focusable text input widget.

Class of Widget is TextInput{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind, TheoColor]],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	String is text: '';
	String is placeholder: '';
	Int is cursor: 0;
	Int is width: 0;
	FocusTarget is focusTarget: FocusTarget();
	TheoColor is fg: TheoColor:none();
	TheoColor is placeholderFg: TheoColor:none();
	Function is onChange: local Function(String is _s){};
	Function is onSubmit: local Function(String is _s){};
	local Function is syncTextOut: local Function(String is _s){};

	## Initializes a new [TextInput] instance with static or reactive [value], [placeholder], and [visible].
	replace Function is init(
		String | TextEmitter is value: '',
		String | TextEmitter is placeholder: '',
		Int is width: 0,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onChange: local Function(String is _s){},
		Function is onSubmit: local Function(String is _s){},
		TheoColor is fg: TheoColor:none(),
		TheoColor is placeholderFg: TheoColor:none(),
		Boolean | BoolEmitter is visible: true
	){
		text: TheoBind:text(owner: :, prop: value, slot: 'value', onUpdate: local Function(String is next){
			setText(value: next);
		});
		match(on: value, when: [
			String: local Function(String is _s){},
			TextEmitter: local Function(TextEmitter is em){
				syncTextOut: local Function(String is next){
					runMuted(action: { em:emit(value: next); });
				};
			}
		]);
		:placeholder: TheoBind:text(owner: :, prop: placeholder, slot: 'placeholder', onUpdate: local Function(String is next){
			:placeholder: next;
			invalidate();
		});
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		:width: width;
		cursor: text:length();
		:focusTarget: focusTarget;
		:onChange: onChange;
		:onSubmit: onSubmit;
		:fg: fg;
		:placeholderFg: placeholderFg;
	}

	## Binds [value] reactively (two-way) after construction.
	Function is bindValue(TextEmitter is value){
		setText(value: value:current());
		syncTextOut: local Function(String is next){
			runMuted(action: { value:emit(value: next); });
		};
		trackBinding(slot: 'value', emitter: value, collector: value:collect(onEmit: local Function(String is next){
			if { !isMuted() } then {
				setText(value: next);
			}
		}));
	}

	local Function is notifyChanged(){
		local Function is syncFn: syncTextOut;
		syncFn(text);
		runMuted(action: {
			onChange(text);
		});
		invalidate();
	}

	## Executes bind on change with [cb].
	Function is bindOnChange(Function is cb){
		onChange: cb;
	}

	## Executes bind on submit with [cb].
	Function is bindOnSubmit(Function is cb){
		onSubmit: cb;
	}

	## Sets text using [value].
	Function is setText(String is value){
		text: value;
		cursor: value:length();
		invalidate();
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		if { width > 0 } then {
			if { width > maxW } then { return maxW; }
			return width;
		}
		return maxW;
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ 1 }

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		local TheoColor is effFg: if({ fg:isSet() }, { fg }, { activeTheme:titleColor });
		local TheoColor is effPlaceholderFg: if({ placeholderFg:isSet() }, { placeholderFg }, { activeTheme:mutedColor });
		if { text:length() == 0 && placeholder:length() > 0 } then {
			buf:drawText(x: boxX, y: boxY, text: placeholder, fg: effPlaceholderFg);
		} else {
			buf:drawText(x: boxX, y: boxY, text: text, fg: effFg);
		}
		if { focusTarget:focused } then {
			local Int is cx: cursor;
			if { cx >= boxW } then { cx: boxW - 1; }
			renderer:setCursor(visible: true, x: boxX + cx, y: boxY);
		}
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { event:isLeftPress() && containsPoint(x: event:x, y: event:y) } then {
			focusTarget:requestFocus();
			local Int is targetCol: event:x - boxX;
			if { targetCol < 0 } then { targetCol: 0; }
			if { targetCol > text:length() } then { targetCol: text:length(); }
			cursor: targetCol;
			invalidate();
			return true;
		}
		return false;
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !focusTarget:focused } then { return false; }
		if { event:isEnter() } then {
			onSubmit(text);
			return true;
		}
		if { event:isLeft() } then {
			if { cursor > 0 } then { cursor: cursor - 1; invalidate(); }
			return true;
		}
		if { event:isRight() } then {
			if { cursor < text:length() } then { cursor: cursor + 1; invalidate(); }
			return true;
		}
		if { event:isHome() } then {
			cursor: 0;
			invalidate();
			return true;
		}
		if { event:isEnd() } then {
			cursor: text:length();
			invalidate();
			return true;
		}
		if { event:isBackspace() } then {
			if { cursor > 0 } then {
				local String is left: text:substring(start: 0, end: cursor - 1);
				local String is right: text:substring(start: cursor, end: text:length());
				text: "{{left}}{{right}}";
				cursor: cursor - 1;
				notifyChanged();
			}
			return true;
		}
		if { event:isDelete() } then {
			if { cursor < text:length() } then {
				local String is left: text:substring(start: 0, end: cursor);
				local String is right: text:substring(start: cursor + 1, end: text:length());
				text: "{{left}}{{right}}";
				notifyChanged();
			}
			return true;
		}
		if { event:isChar() && !event:ctrl && !event:alt } then {
			local String is left: text:substring(start: 0, end: cursor);
			local String is right: text:substring(start: cursor, end: text:length());
			text: "{{left}}{{event:key}}{{right}}";
			cursor: cursor + event:key:length();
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
