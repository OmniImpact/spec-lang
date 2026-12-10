#! Package base:theo
#! Container widget that centers a single [child] horizontally and vertically.

Class of Widget is Center{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'theo', [Widget, TheoBind, TheoTheme, TheoBuffer, TheoRenderer, KeyEvent, MouseEvent, FocusTarget]]
	];

	Widget is child;

	## Initializes a new [Center] instance with [child] and static or reactive [visible].
	replace Function is init(
		Widget is child: (),
		Boolean | BoolEmitter is visible: true
	){
		:child: child;
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		child:applyTheme(theme: theme);
	}

	## Executes bind dirty with [cb].
	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		child:bindDirty(cb: cb);
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		if { !visible || !child:visible } then { return 0; }
		return child:measureWidth(maxW: maxW);
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		if { !visible || !child:visible } then { return 0; }
		return child:measureHeight(maxW: maxW, maxH: maxH);
	}

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		if { !visible || !child:visible } then { return; }
		local Int is cw: child:measureWidth(maxW: w);
		if { cw > w } then { cw: w; }
		if { cw < 0 } then { cw: 0; }
		local Int is ch: child:measureHeight(maxW: cw, maxH: h);
		if { ch > h } then { ch: h; }
		if { ch < 0 } then { ch: 0; }
		local Int is cx: x + (w - cw) / 2;
		local Int is cy: y + (h - ch) / 2;
		child:layout(x: cx, y: cy, w: cw, h: ch);
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !visible || !child:visible } then { return; }
		child:paint(buf: buf, renderer: renderer);
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !visible || !child:visible } then { return false; }
		return child:handleKey(event: event);
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !visible || !child:visible } then { return false; }
		return child:handleMouse(event: event);
	}

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !visible || !child:visible } then { return; }
		child:collectFocus(targets: targets, owners: owners);
	}

	## Returns `true` when [child] has an open overlay.
	replace Function of Boolean is hasOpenOverlay(){
		if { !visible || !child:visible } then { return false; }
		return child:hasOpenOverlay();
	}

	## Returns `true` when [child] has an active blocking overlay.
	replace Function of Boolean is hasBlockingOverlay(){
		if { !visible || !child:visible } then { return false; }
		return child:hasBlockingOverlay();
	}

	## Paints any active overlays from [child].
	replace Function is paintOverlay(TheoBuffer is buf, TheoRenderer is renderer, Int is screenW, Int is screenH){
		if { !visible || !child:visible } then { return; }
		child:paintOverlay(buf: buf, renderer: renderer, screenW: screenW, screenH: screenH);
	}

	## Routes [event] to active overlays in [child].
	replace Function of Boolean is handleOverlayKey(KeyEvent is event){
		if { !visible || !child:visible } then { return false; }
		return child:handleOverlayKey(event: event);
	}

	## Routes [event] to active overlays in [child].
	replace Function of Boolean is handleOverlayMouse(MouseEvent is event){
		if { !visible || !child:visible } then { return false; }
		return child:handleOverlayMouse(event: event);
	}

	## Collects focus targets from active overlays in [child].
	replace Function is collectOverlayFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !visible || !child:visible } then { return; }
		child:collectOverlayFocus(targets: targets, owners: owners);
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		child:dispose();
	}
}
