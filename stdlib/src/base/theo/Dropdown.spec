#! Package base:theo
#! Dropdown selector widget that opens a floating [ListView] menu during the overlay pass,
#! requiring no [Frame] host reference and creating no reference cycles.

Class of Widget is Dropdown{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'sys', Conditional],
		['base', 'theo', [Widget, TheoBind, Surface, Panel, ListView, TheoColor, TheoTheme, TheoBuffer, TheoRenderer, KeyEvent, MouseEvent, FocusTarget]],
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, StringListEmitter, TextEmitter]]
	];

	[String] is options: [];
	Int is selectedIdx: 0;
	Int is width: 0;
	FocusTarget is focusTarget: ();
	Function is onSelect: local Function(String is _val){};
	Boolean is hovered: false;
	Boolean is menuOpen: false;
	[Surface] is menuSurfaces: [];
	[ListView] is menuLists: [];
	local Function is syncSelectedOut: local Function(Int is _idx, String is _val){};

	local Function of Int is computeMenuWidth(Int is maxW){
		local Int is best: 10;
		local Int is i: 0;
		while { i < options:length() } {
			local Int is w: options:get(index: i):runeCount() + 5;
			if { w > best } then { best: w; }
			i: i + 1;
		}
		if { width > best } then { best: width; }
		if { best > maxW } then { return maxW; }
		return best;
	}

	local Function of Int is computeWidth(Int is maxW){
		local Int is best: width;
		if { best <= 0 } then {
			best: computeMenuWidth(maxW: maxW);
		}
		if { best > maxW } then { return maxW; }
		return best;
	}

	local Function is positionMenu(Int is screenW, Int is screenH){
		if { menuSurfaces:length() == 0 } then { return; }
		local Int is menuW: computeMenuWidth(maxW: screenW);
		if { boxW > menuW } then { menuW: boxW; }
		local Int is menuH: options:length() + 2;
		if { menuH < 3 } then { menuH: 3; }
		local Int is mx: boxX;
		local Int is my: boxY + boxH;
		if { mx + menuW > screenW } then { mx: screenW - menuW; }
		if { mx < 0 } then { mx: 0; }
		if { my + menuH > screenH } then {
			if { boxY - menuH >= 0 } then { my: boxY - menuH; } else { my: screenH - menuH; }
		}
		if { my < 0 } then { my: 0; }
		menuSurfaces:get(index: 0):layout(x: mx, y: my, w: menuW, h: menuH);
	}

	## Initializes a new [Dropdown] with static or reactive [options], [selectedIdx], [selected], and [visible].
	replace Function is init(
		[String] | StringListEmitter is options: [],
		Int | IntEmitter is selectedIdx: 0,
		String | TextEmitter is selected: '',
		Int is width: 0,
		FocusTarget is focusTarget: (),
		Function is onSelect: local Function(String is _val){},
		Boolean | BoolEmitter is visible: true
	){
		:options: TheoBind:stringList(owner: :, prop: options, slot: 'options', onUpdate: local Function([String] is next){
			:options: next;
			if { menuLists:length() > 0 } then {
				menuLists:get(index: 0):setItems(nextItems: next);
			}
			invalidate();
		});
		:selectedIdx: TheoBind:int(owner: :, prop: selectedIdx, slot: 'selectedIdx', onUpdate: local Function(Int is next){
			:selectedIdx: next;
			invalidate();
		});
		local String is selName: TheoBind:text(owner: :, prop: selected, slot: 'selected', onUpdate: local Function(String is nextName){
			selectByName(name: nextName);
		});
		match selectedIdx when [
			Int: local Function(Int is _i){},
			IntEmitter: local Function(IntEmitter is em){
				syncSelectedOut: local Function(Int is idx, String is _val){
					runMuted(action: { em:emit(value: idx); });
				};
			}
		]
		match selected when [
			String: local Function(String is _s){},
			TextEmitter: local Function(TextEmitter is em){
				local Function is prevSync: syncSelectedOut;
				syncSelectedOut: local Function(Int is idx, String is val){
					prevSync(idx, val);
					runMuted(action: { em:emit(value: val); });
				};
			}
		]
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		:width: width;
		:focusTarget: focusTarget;
		:onSelect: onSelect;
		hovered: false;
		menuOpen: false;

		if { selName != '' } then {
			local Int is si: 0;
			while { si < :options:length() } {
				if { :options:get(index: si) == selName } then {
					:selectedIdx: si;
				}
				si: si + 1;
			}
		}

		local FocusTarget is listFocus: (initial: true);
		local ListView is lv: (
			items: :options,
			focusTarget: listFocus,
			onActivate: local Function(String is chosen){
				selectByName(name: chosen);
				closeMenu();
			}
		);
		if { :selectedIdx >= 0 && :selectedIdx < :options:length() } then {
			lv:selectedIdx: :selectedIdx;
		}
		menuLists: [lv];

		local Surface is surf: (
			child: Panel(
				border: true,
				padX: 0,
				padY: 0,
				child: lv
			)
		);
		menuSurfaces: [surf];
	}

	## Creates a [Dropdown] bound to a reactive `ListEmitter of String` [options].
	held Function of Dropdown is fromEmitter(
		ListEmitter of String is options,
		Int | IntEmitter is selectedIdx: 0,
		String | TextEmitter is selected: '',
		Int is width: 0,
		FocusTarget is focusTarget: (),
		Function is onSelect: local Function(String is _val){},
		Boolean | BoolEmitter is visible: true
	){
		local Dropdown is dd: (
			options: options:current(),
			selectedIdx: selectedIdx,
			selected: selected,
			width: width,
			focusTarget: focusTarget,
			onSelect: onSelect,
			visible: visible
		);
		dd:trackBinding(slot: 'options', emitter: options, collector: options:collect(onEmit: {
			dd:options: options:current();
			Conditional:if({ dd:menuLists:length() > 0 }, {
				dd:menuLists:get(index: 0):setItems(nextItems: options:current());
			});
			dd:invalidate();
		}));
		return dd;
	}

	## Computes/returns selected value (`String`).
	Function of String is selectedValue(){
		if { selectedIdx >= 0 && selectedIdx < options:length() } then {
			return options:get(index: selectedIdx);
		}
		return '';
	}

	## Executes select by name with [name].
	Function is selectByName(String is name){
		local Int is i: 0;
		while { i < options:length() } {
			if { options:get(index: i) == name } then {
				selectedIdx: i;
				local Function is syncFn: syncSelectedOut;
				syncFn(i, name);
				onSelect(name);
				invalidate();
				return;
			}
			i: i + 1;
		}
	}

	## Opens the dropdown popup menu.
	Function is openMenu(){
		if { menuOpen } then { return; }
		menuOpen: true;
		if { menuLists:length() > 0 } then {
			local ListView is lv: menuLists:get(index: 0);
			lv:selectedIdx: selectedIdx;
			lv:focusTarget:requestFocus();
		}
		invalidate();
	}

	## Closes the dropdown popup menu and restores focus to this dropdown.
	Function is closeMenu(){
		if { !menuOpen } then { return; }
		menuOpen: false;
		focusTarget:requestFocus();
		invalidate();
	}

	## Returns `true` when the dropdown menu is open.
	Function of Boolean is isOpen(){ menuOpen }

	## Applies [theme] styling tokens to this node and its popup menu.
	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		if { menuSurfaces:length() > 0 } then {
			menuSurfaces:get(index: 0):applyTheme(theme: theme);
		}
	}

	## Executes bind dirty with [cb].
	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		if { menuSurfaces:length() > 0 } then {
			menuSurfaces:get(index: 0):bindDirty(cb: cb);
		}
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){ computeWidth(maxW: maxW) }

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ 1 }

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !visible || boxW <= 0 || boxH <= 0 } then { return; }
		local Boolean is foc: focusTarget:focused;
		local TheoColor is useFg: if({ foc }, { activeTheme:buttonFocusFg }, { if({ hovered }, { activeTheme:buttonHoverFg }, { activeTheme:buttonFg }) });
		local TheoColor is useBg: if({ foc }, { activeTheme:buttonFocusBg }, { if({ hovered }, { activeTheme:buttonHoverBg }, { activeTheme:buttonBg }) });
		local String is val: selectedValue();
		local String is arrow: if({ menuOpen }, { '▲' }, { '▾' });
		local Int is innerW: boxW - 2;
		if { innerW < 1 } then { innerW: 1; }
		local Int is maxChars: if({ innerW > 2 }, { innerW - 2 }, { 0 });
		local String is shown: if({ maxChars == 0 }, { '' }, { if({ val:runeCount() > maxChars }, { val:sliceRunes(start: 0, end: maxChars) }, { val }) });
		buf:fillRect(x: boxX, y: boxY, w: boxW, h: 1, fg: useFg, bg: useBg);
		if { shown != '' } then {
			buf:drawText(x: boxX + 1, y: boxY, text: shown, fg: useFg, bg: useBg, bold: foc || hovered);
		}
		if { boxW >= 2 } then {
			buf:drawText(x: boxX + boxW - 2, y: boxY, text: arrow, fg: useFg, bg: useBg, bold: foc || hovered);
		}
	}

	## Returns `true` when the popup menu is open and blocking input.
	replace Function of Boolean is hasBlockingOverlay(){ menuOpen }

	## Paints the popup menu during the overlay pass.
	replace Function is paintOverlay(TheoBuffer is buf, TheoRenderer is renderer, Int is screenW, Int is screenH){
		if { !menuOpen || menuSurfaces:length() == 0 } then { return; }
		positionMenu(screenW: screenW, screenH: screenH);
		menuSurfaces:get(index: 0):paint(buf: buf, renderer: renderer);
	}

	## Routes [event] to the open popup menu.
	replace Function of Boolean is handleOverlayKey(KeyEvent is event){
		if { !menuOpen || menuSurfaces:length() == 0 } then { return false; }
		if { menuSurfaces:get(index: 0):handleKey(event: event) } then {
			return true;
		}
		if { event:isEsc() } then {
			closeMenu();
			return true;
		}
		return true;
	}

	## Routes [event] to the open popup menu (closing on backdrop click).
	replace Function of Boolean is handleOverlayMouse(MouseEvent is event){
		if { !menuOpen || menuSurfaces:length() == 0 } then { return false; }
		local Surface is surf: menuSurfaces:get(index: 0);
		if { surf:handleMouse(event: event) } then {
			return true;
		}
		if { event:isLeftPress() && !surf:containsPoint(x: event:x, y: event:y) } then {
			closeMenu();
			return true;
		}
		return true;
	}

	## Collects focus targets for the open popup menu.
	replace Function is collectOverlayFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !menuOpen || menuSurfaces:length() == 0 } then { return; }
		menuSurfaces:get(index: 0):collectFocus(targets: targets, owners: owners);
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
			openMenu();
			return true;
		}
		return false;
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !focusTarget:focused || event:isRepeat() } then { return false; }
		if { event:isEnter() || event:key == ' ' || event:isDown() || event:isUp() } then {
			openMenu();
			return true;
		}
		return false;
	}

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		targets:add(item: focusTarget);
		owners:add(item: :);
	}

	## Releases bindings and popup resources.
	replace Function is dispose(){
		disposeBindings();
		if { menuSurfaces:length() > 0 } then {
			menuSurfaces:get(index: 0):dispose();
		}
		menuSurfaces: [];
		menuLists: [];
		onSelect: local Function(String is _val){};
	}
}
