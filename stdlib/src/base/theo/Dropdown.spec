#! Package base:theo
#! Dropdown selector widget that opens a [ListView] menu inside a [Frame]-hosted [Overlay] anchored below itself.

Class of Widget is Dropdown{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind, Frame, Overlay, Surface, Panel, ListView, TheoColor]],
		['base', 'signal', [BoolEmitter, IntEmitter, ListEmitter, TextEmitter]]
	];

	[String] is options: [];
	Int is selectedIdx: 0;
	Int is width: 0;
	FocusTarget is focusTarget: FocusTarget();
	Function is onSelect: local Function(String is _val){};
	Boolean is hovered: false;
	[Frame] is hostFrames: [];
	[Overlay] is menuOverlays: [];
	[ListView] is menuLists: [];
	local Function is syncSelectedOut: local Function(Int is _idx, String is _val){};

	local Function of Int is computeMenuWidth(Int is maxW){
		local Int is best: 10;
		local Int is i: 0;
		while { i < options:length() } {
			# Panel border (2) + ListView "  " prefix (2) + trailing space (1) = 5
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

	local Function is initCommon(
		Frame is host,
		Int | IntEmitter is selectedIdx,
		String | TextEmitter is selected,
		Int is width,
		FocusTarget is focusTarget,
		Function is onSelect,
		Boolean | BoolEmitter is visible
	){
		:selectedIdx: TheoBind:int(owner: :, prop: selectedIdx, slot: 'selectedIdx', onUpdate: local Function(Int is next){
			:selectedIdx: next;
			invalidate();
		});
		local String is selName: TheoBind:text(owner: :, prop: selected, slot: 'selected', onUpdate: local Function(String is nextName){
			selectByName(name: nextName);
		});
		match(on: selectedIdx, when: [
			Int: local Function(Int is _i){},
			IntEmitter: local Function(IntEmitter is em){
				syncSelectedOut: local Function(Int is idx, String is _val){
					runMuted(action: { em:emit(value: idx); });
				};
			}
		]);
		match(on: selected, when: [
			String: local Function(String is _s){},
			TextEmitter: local Function(TextEmitter is em){
				local Function is prevSync: syncSelectedOut;
				syncSelectedOut: local Function(Int is idx, String is val){
					prevSync(idx, val);
					runMuted(action: { em:emit(value: val); });
				};
			}
		]);
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		:width: width;
		:focusTarget: focusTarget;
		:onSelect: onSelect;
		hovered: false;
		hostFrames: [host];

		if { selName != '' } then {
			local Int is si: 0;
			while { si < options:length() } {
				if { options:get(index: si) == selName } then {
					:selectedIdx: si;
				}
				si: si + 1;
			}
		}

		local FocusTarget is listFocus: FocusTarget(initial: true);
		local ListView is lv: ListView(
			items: options,
			focusTarget: listFocus,
			onActivate: local Function(String is chosen){
				selectByName(name: chosen);
				closeMenu();
			}
		);
		if { :selectedIdx >= 0 && :selectedIdx < options:length() } then {
			lv:selectedIdx: :selectedIdx;
		}
		menuLists: [lv];

		local Widget is box: Panel(
			border: true,
			padX: 0,
			padY: 0,
			child: lv
		);
		local Surface is surf: Surface(
			child: box
		);
		local Overlay is ov: Overlay(
			closeOnEsc: true,
			closeOnBackdrop: true,
			content: surf
		);
		menuOverlays: [ov];
		host:addOverlay(overlay: ov);
	}

	## Initializes a new [Dropdown] instance with [host] and static [options] and static or reactive [selectedIdx], [selected], and [visible].
	replace Function is init(
		Frame is host,
		[String] is options: [],
		Int | IntEmitter is selectedIdx: 0,
		String | TextEmitter is selected: '',
		Int is width: 0,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onSelect: local Function(String is _val){},
		Boolean | BoolEmitter is visible: true
	){
		:options: options;
		initCommon(host: host, selectedIdx: selectedIdx, selected: selected, width: width, focusTarget: focusTarget, onSelect: onSelect, visible: visible);
	}

	## Creates a [Dropdown] bound to a reactive `ListEmitter of String` [options].
	held Function of Dropdown is fromEmitter(
		Frame is host,
		ListEmitter of String is options,
		Int | IntEmitter is selectedIdx: 0,
		String | TextEmitter is selected: '',
		Int is width: 0,
		FocusTarget is focusTarget: FocusTarget(),
		Function is onSelect: local Function(String is _val){},
		Boolean | BoolEmitter is visible: true
	){
		local Dropdown is dd: Dropdown(
			host: host,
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

	## Executes open menu.
	Function is openMenu(){
		if { hostFrames:length() == 0 || menuOverlays:length() == 0 } then { return; }
		local Overlay is ov: menuOverlays:get(index: 0);
		if { menuLists:length() > 0 } then {
			menuLists:get(index: 0):selectedIdx: selectedIdx;
		}
		hostFrames:get(index: 0):showOverlay(overlay: ov, anchor: :);
	}

	## Executes close menu.
	Function is closeMenu(){
		if { hostFrames:length() == 0 || menuOverlays:length() == 0 } then { return; }
		hostFrames:get(index: 0):closeOverlay(overlay: menuOverlays:get(index: 0));
	}

	## Returns `true` when is open.
	Function of Boolean is isOpen(){
		if { menuOverlays:length() == 0 } then { return false; }
		return menuOverlays:get(index: 0):open;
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
		if { menuOverlays:length() > 0 } then {
			local Overlay is ov: menuOverlays:get(index: 0);
			local Int is menuW: computeMenuWidth(maxW: 80);
			if { w > menuW } then { menuW: w; }
			local Int is menuH: options:length() + 2;
			if { menuH < 3 } then { menuH: 3; }
			local Int is mx: x;
			local Int is my: y + h;
			local Int is hostW: if({ hostFrames:length() > 0 && hostFrames:get(index: 0):boxW > 0 }, { hostFrames:get(index: 0):boxW }, { 80 });
			local Int is hostH: if({ hostFrames:length() > 0 && hostFrames:get(index: 0):boxH > 0 }, { hostFrames:get(index: 0):boxH }, { 24 });
			if { mx + menuW > hostW } then { mx: hostW - menuW; }
			if { mx < 0 } then { mx: 0; }
			if { my + menuH > hostH } then {
				if { y - menuH >= 0 } then { my: y - menuH; } else { my: hostH - menuH; }
			}
			if { my < 0 } then { my: 0; }
			ov:content:layout(x: mx, y: my, w: menuW, h: menuH);
		}
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		local Boolean is foc: focusTarget:focused;
		local TheoColor is useFg: if({ foc }, { activeTheme:buttonFocusFg }, { if({ hovered }, { activeTheme:buttonHoverFg }, { activeTheme:buttonFg }) });
		local TheoColor is useBg: if({ foc }, { activeTheme:buttonFocusBg }, { if({ hovered }, { activeTheme:buttonHoverBg }, { activeTheme:buttonBg }) });
		local String is val: selectedValue();
		local String is arrow: if({ isOpen() }, { '▲' }, { '▾' });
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

	## Detaches host-frame and menu-overlay references to break reference cycles on teardown.
	Function is detach(){
		disposeBindings();
		hostFrames: [];
		menuOverlays: [];
		menuLists: [];
		onSelect: local Function(String is _val){};
	}
}
