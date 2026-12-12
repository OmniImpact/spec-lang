#! Package base:scrap
#! Floating right-click context menu overlay backed by [MenuEntry] items.

Class of Node is MenuContext{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [MenuBar, MenuEntry, MenuEntryKind, ParsedEvent]]
	];

	held Array of MenuContext is sharedStack: Array();

	Boolean is isOpen: false;
	Boolean is isClosing: false;
	Int is posX: 0;
	Int is posY: 0;
	Int is viewportW: 1080;
	Int is viewportH: 700;
	Rect is popupRect: ();

	local Array of MenuEntry is items: Array();
	local Int is hoverIdx: -1;
	local Boolean is suppressNextRelease: false;
	local MenuBar is helper: (useOsMenuBar: false, drawChrome: false);

	## Initializes a new [MenuContext] instance.
	replace Function is init(){
		isOpen: false;
		isClosing: false;
		items: Array();
		hoverIdx: -1;
	}

	local Function is syncHelper(){
		helper:applyTheme(theme: activeTheme);
		helper:setScale(scale: activeScale);
		helper:viewportW: viewportW;
		helper:viewportH: viewportH;
	}

	## Registers this [MenuContext] as a window-level context menu target.
	Function is registerShared(){
		local Int is i: 0;
		while { i < MenuContext:sharedStack:length() } {
			if { MenuContext:sharedStack:get(index: i) == : } then { return; }
			i: i + 1;
		}
		MenuContext:sharedStack:add(item: :);
	}

	## Unregisters this [MenuContext] on disposal so closed windows do not retain stale entries.
	replace Function is onDispose(){
		local Int is i: 0;
		while { i < MenuContext:sharedStack:length() } {
			if { MenuContext:sharedStack:get(index: i) == : } then {
				MenuContext:sharedStack:removeAt(index: i);
				return;
			}
			i: i + 1;
		}
	}

	## Opens the [MenuContext] belonging to the currently dispatching window root (or the primary shared instance).
	held Function is openShared(Int is x, Int is y, Array of MenuEntry is items){
		if { MenuContext:sharedStack:length() == 0 } then { return; }
		if { Node:hasDispatchRoot() } then {
			local Node is curRoot: Node:currentDispatchRoot();
			local Int is i: MenuContext:sharedStack:length() - 1;
			while { i >= 0 } {
				local MenuContext is mc: MenuContext:sharedStack:get(index: i);
				if { mc:rootAncestor() == curRoot } then {
					mc:open(x: x, y: y, items: items);
					return;
				}
				i: i - 1;
			}
			return;
		}
		local MenuContext is mc: MenuContext:sharedStack:get(index: 0);
		mc:open(x: x, y: y, items: items);
	}

	## Opens a standard Cut / Copy / Paste / Select All context menu on the active shared [MenuContext].
	held Function is openEditShared(
		Int is x,
		Int is y,
		Function is onCut,
		Function is onCopy,
		Function is onPaste,
		Function is onSelectAll,
		Boolean is canCut: false,
		Boolean is canCopy: false,
		Boolean is canPaste: false,
		Boolean is canSelectAll: false
	){
		local Array of MenuEntry is items: Array([
			MenuEntry(label: 'Cut', shortcut: 'Ctrl+X', enabled: canCut, onSelect: onCut),
			MenuEntry(label: 'Copy', shortcut: 'Ctrl+C', enabled: canCopy, onSelect: onCopy),
			MenuEntry(label: 'Paste', shortcut: 'Ctrl+V', enabled: canPaste, onSelect: onPaste),
			MenuEntry(kind: MenuEntryKind:SEPARATOR),
			MenuEntry(label: 'Select All', shortcut: 'Ctrl+A', enabled: canSelectAll, onSelect: onSelectAll)
		]);
		MenuContext:openShared(x: x, y: y, items: items);
	}

	## Opens the context menu at ([x], [y]) with [items].
	Function is open(Int is x, Int is y, Array of MenuEntry is items){
		local Node is root: rootAncestor();
		if { root:bounds:width > 0 } then { viewportW: root:bounds:width; }
		if { root:bounds:height > 0 } then { viewportH: root:bounds:height; }
		posX: x;
		posY: y;
		:items: items;
		hoverIdx: -1;
		isClosing: false;
		isOpen: items:length() > 0;
		if { isOpen } then {
			syncHelper();
			popupRect: helper:computeMenuRect(items: :items, anchorX: posX, anchorY: posY);
			anim:opacity:animate(startVal: 0.0, endVal: 1.0, durationMs: 120);
			anim:offsetY:animate(startVal: -4.0, endVal: 0.0, durationMs: 120);
		} else {
			popupRect: Rect();
		}
		invalidate();
	}

	## Closes the context menu.
	Function is close(){
		if { !isOpen || isClosing } then { return; }
		isOpen: false;
		isClosing: true;
		hoverIdx: -1;
		anim:opacity:animateTo(target: 0.0, durationMs: 100, onComplete: Function(){
			isClosing: false;
			popupRect: Rect();
		});
		anim:offsetY:animateTo(target: -3.0, durationMs: 100);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is _noop: 0;
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { !visible } then { return false; }
		return anim:step(nowMs: nowMs);
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		registerShared();
		if { !visible || (!isOpen && !isClosing) } then { return; }
		if { items:length() == 0 } then { return; }
		local Float is alpha: anim:opacity:current;
		if { alpha <= 0.001 } then { return; }
		if { ctx:canvas:width > 0 } then { viewportW: ctx:canvas:width; }
		if { ctx:canvas:height > 0 } then { viewportH: ctx:canvas:height; }
		syncHelper();
		popupRect: helper:computeMenuRect(items: items, anchorX: posX, anchorY: posY);
		ctx:pushVisual(opacity: alpha, offsetY: anim:offsetY:current);
		helper:paintPopupList(ctx: ctx, rect: popupRect, items: items, hoverIdx: hoverIdx, activeIdx: -1);
		ctx:popVisual();
	}

	## Returns `true` when has open overlay.
	replace Function of Boolean is hasOpenOverlay(){
		return visible && isOpen;
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { !visible || !isOpen } then {
			if { suppressNextRelease && pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				suppressNextRelease: false;
				return true;
			}
			return false;
		}
		syncHelper();
		popupRect: helper:computeMenuRect(items: items, anchorX: posX, anchorY: posY);
		if { pe:kind == 4 && pe:pressed && pe:key == KeyCode:ESC } then {
			close();
			return true;
		}
		if { pe:kind == 3 } then {
			return true;
		}
		local Int is pad: px(pt: activeTheme:sizes:compactControlPaddingPt * activeTheme:sizes:uiScaleFactor);
		if { pe:kind == 1 } then {
			if { popupRect:contains(px: pe:x, py: pe:y) } then {
				local Int is idx: helper:itemIndexAtY(items: items, baseY: popupRect:y + pad, y: pe:y);
				if { idx >= 0 && idx < items:length() } then {
					local MenuEntry is it: items:get(index: idx);
					hoverIdx: if({ it:kind == MenuEntryKind:SEPARATOR || !it:enabled }, { -1 }, { idx });
				} else {
					hoverIdx: -1;
				}
				return true;
			}
			hoverIdx: -1;
			return true;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			if { popupRect:contains(px: pe:x, py: pe:y) } then {
				local Int is idx: helper:itemIndexAtY(items: items, baseY: popupRect:y + pad, y: pe:y);
				if { idx >= 0 && idx < items:length() } then {
					local MenuEntry is it: items:get(index: idx);
					if { it:kind == MenuEntryKind:SEPARATOR || !it:enabled } then { return true; }
					close();
					helper:activateEntry(entry: it, siblings: items);
					return true;
				}
				return true;
			}
		}
		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed } then {
			if { !popupRect:contains(px: pe:x, py: pe:y) } then {
				close();
				suppressNextRelease: true;
				return true;
			}
		}
		return popupRect:contains(px: pe:x, py: pe:y);
	}
}
