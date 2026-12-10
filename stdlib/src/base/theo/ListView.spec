#! Package base:theo
#! Focusable, scrollable list widget with Up/Down selection and Enter activation.

Class of Widget is ListView{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind, TheoColor]],
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, StringListEmitter]]
	];

	[String] is items: [];
	Int is selectedIdx: 0;
	Int is scrollY: 0;
	FocusTarget is focusTarget: ();
	TheoColor is fg: TheoColor:none();
	TheoColor is selectedFg: TheoColor:none();
	TheoColor is selectedBg: TheoColor:none();
	Function is onActivate: local Function(String is _item){};
	Function is onSelectChange: local Function(String is _item){};

	local Function of [String] is arrayToList(Array of String is arr){
		local [String] is out: [];
		arr:each(action: local Function(String is item){
			out:push(item: item);
		});
		return out;
	}

	local Function is initCommon(
		Int | IntEmitter is selectedIdx,
		FocusTarget is focusTarget,
		Function is onActivate,
		Function is onSelectChange,
		TheoColor is fg,
		TheoColor is selectedFg,
		TheoColor is selectedBg,
		Boolean | BoolEmitter is visible
	){
		:selectedIdx: TheoBind:int(owner: :, prop: selectedIdx, slot: 'selectedIdx', onUpdate: local Function(Int is next){
			:selectedIdx: next;
			invalidate();
		});
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		scrollY: 0;
		:focusTarget: focusTarget;
		:onActivate: onActivate;
		:onSelectChange: onSelectChange;
		:fg: fg;
		:selectedFg: selectedFg;
		:selectedBg: selectedBg;
	}

	## Initializes a new [ListView] instance with static or reactive [items], [selectedIdx], and [visible].
	replace Function is init(
		[String] | StringListEmitter is items: [],
		Int | IntEmitter is selectedIdx: 0,
		FocusTarget is focusTarget: (),
		Function is onActivate: local Function(String is _item){},
		Function is onSelectChange: local Function(String is _item){},
		TheoColor is fg: TheoColor:none(),
		TheoColor is selectedFg: TheoColor:none(),
		TheoColor is selectedBg: TheoColor:none(),
		Boolean | BoolEmitter is visible: true
	){
		:items: TheoBind:stringList(owner: :, prop: items, slot: 'items', onUpdate: local Function([String] is next){
			setItems(nextItems: next);
		});
		initCommon(
			selectedIdx: selectedIdx,
			focusTarget: focusTarget,
			onActivate: onActivate,
			onSelectChange: onSelectChange,
			fg: fg,
			selectedFg: selectedFg,
			selectedBg: selectedBg,
			visible: visible
		);
	}

	## Creates a [ListView] bound to a reactive `ListEmitter of String` [items].
	held Function of ListView is fromEmitter(
		ListEmitter of String is items,
		Int | IntEmitter is selectedIdx: 0,
		FocusTarget is focusTarget: (),
		Function is onActivate: local Function(String is _item){},
		Function is onSelectChange: local Function(String is _item){},
		TheoColor is fg: TheoColor:none(),
		TheoColor is selectedFg: TheoColor:none(),
		TheoColor is selectedBg: TheoColor:none(),
		Boolean | BoolEmitter is visible: true
	){
		local ListView is lv: (
			items: items:current(),
			selectedIdx: selectedIdx,
			focusTarget: focusTarget,
			onActivate: onActivate,
			onSelectChange: onSelectChange,
			fg: fg,
			selectedFg: selectedFg,
			selectedBg: selectedBg,
			visible: visible
		);
		lv:trackBinding(slot: 'items', emitter: items, collector: items:collect(onEmit: {
			lv:setItems(nextItems: items:current());
		}));
		return lv;
	}

	## Creates a [ListView] from a static `Array of String` [items].
	held Function of ListView is fromArray(
		Array of String is items,
		Int | IntEmitter is selectedIdx: 0,
		FocusTarget is focusTarget: (),
		Function is onActivate: local Function(String is _item){},
		Function is onSelectChange: local Function(String is _item){},
		TheoColor is fg: TheoColor:none(),
		TheoColor is selectedFg: TheoColor:none(),
		TheoColor is selectedBg: TheoColor:none(),
		Boolean | BoolEmitter is visible: true
	){
		local [String] is listItems: [];
		items:each(action: local Function(String is item){
			listItems:push(item: item);
		});
		return ListView(
			items: listItems,
			selectedIdx: selectedIdx,
			focusTarget: focusTarget,
			onActivate: onActivate,
			onSelectChange: onSelectChange,
			fg: fg,
			selectedFg: selectedFg,
			selectedBg: selectedBg,
			visible: visible
		);
	}

	## Executes bind items with [items].
	Function is bindItems(ListEmitter of String is items){
		setItems(nextItems: items:current());
		trackBinding(slot: 'items', emitter: items, collector: items:collect(onEmit: {
			setItems(nextItems: items:current());
		}));
	}

	## Executes bind on activate with [cb].
	Function is bindOnActivate(Function is cb){
		onActivate: cb;
	}

	## Executes bind on select change with [cb].
	Function is bindOnSelectChange(Function is cb){
		onSelectChange: cb;
	}

	## Sets items using [nextItems].
	Function is setItems(Array of String is nextItems){
		items: arrayToList(arr: nextItems);
		selectedIdx: 0;
		scrollY: 0;
		invalidate();
	}

	## Sets items using [nextItems].
	Function is setItems([String] is nextItems){
		items: nextItems;
		selectedIdx: 0;
		scrollY: 0;
		invalidate();
	}

	## Computes/returns selected item (`String`).
	Function of String is selectedItem(){
		if { selectedIdx >= 0 && selectedIdx < items:length() } then {
			return items:get(index: selectedIdx);
		}
		return '';
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ maxH }

	## Computes/returns scroll offset y (`Int`).
	replace Function of Int is scrollOffsetY(){ scrollY }

	## Computes/returns scroll content h (`Int`).
	replace Function of Int is scrollContentH(){ items:length() }

	## Computes/returns scroll viewport h (`Int`).
	replace Function of Int is scrollViewportH(){ boxH }

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		if { selectedIdx < scrollY } then { scrollY: selectedIdx; }
		if { selectedIdx >= scrollY + boxH } then { scrollY: selectedIdx - boxH + 1; }
		if { scrollY < 0 } then { scrollY: 0; }

		local TheoColor is effFg: if({ fg:isSet() }, { fg }, { activeTheme:foreground });
		local TheoColor is effSelFg: if({ selectedFg:isSet() }, { selectedFg }, { activeTheme:buttonFocusFg });
		local TheoColor is effSelBg: if({ selectedBg:isSet() }, { selectedBg }, { activeTheme:buttonFocusBg });
		local Int is r: 0;
		while { r < boxH && scrollY + r < items:length() } {
			local Int is idx: scrollY + r;
			local String is item: items:get(index: idx);
			if { idx == selectedIdx && focusTarget:focused } then {
				buf:fillRect(x: boxX, y: boxY + r, w: boxW, h: 1, fg: effSelFg, bg: effSelBg);
				buf:drawText(x: boxX, y: boxY + r, text: "  {{item}}", fg: effSelFg, bg: effSelBg, bold: true);
			} else {
				if { idx == selectedIdx } then {
					buf:drawText(x: boxX, y: boxY + r, text: "> {{item}}", fg: effFg, bold: true);
				} else {
					buf:drawText(x: boxX, y: boxY + r, text: "  {{item}}", fg: effFg);
				}
			}
			r: r + 1;
		}
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !containsPoint(x: event:x, y: event:y) } then { return false; }
		if { items:length() == 0 } then { return false; }
		if { event:isWheelUp() } then {
			if { scrollY > 0 } then {
				scrollY: scrollY - 1;
				invalidate();
				return true;
			}
			return false;
		}
		if { event:isWheelDown() } then {
			local Int is maxScroll: items:length() - boxH;
			if { maxScroll < 0 } then { maxScroll: 0; }
			if { scrollY < maxScroll } then {
				scrollY: scrollY + 1;
				invalidate();
				return true;
			}
			return false;
		}
		if { event:isLeftPress() } then {
			focusTarget:requestFocus();
			local Int is idx: scrollY + (event:y - boxY);
			if { idx >= 0 && idx < items:length() } then {
				if { idx == selectedIdx } then {
					onActivate(selectedItem());
				} else {
					selectedIdx: idx;
					onSelectChange(selectedItem());
				}
				invalidate();
			}
			return true;
		}
		return false;
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !focusTarget:focused } then { return false; }
		if { items:length() == 0 } then { return false; }
		if { event:isUp() } then {
			if { selectedIdx > 0 } then {
				selectedIdx: selectedIdx - 1;
				onSelectChange(selectedItem());
				invalidate();
			}
			return true;
		}
		if { event:isDown() } then {
			if { selectedIdx + 1 < items:length() } then {
				selectedIdx: selectedIdx + 1;
				onSelectChange(selectedItem());
				invalidate();
			}
			return true;
		}
		if { event:isEnter() && !event:isRepeat() } then {
			onActivate(selectedItem());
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
