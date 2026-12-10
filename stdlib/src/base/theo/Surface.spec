#! Package base:theo
#! Solid-background container surface for widgets and overlays.

Class of Widget is Surface{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'theo', [Widget, TheoBind, TheoColor, TheoTheme, TheoBuffer, TheoRenderer, KeyEvent, MouseEvent, FocusTarget]]
	];

	Widget is child;
	TheoColor is background: TheoColor:none();
	TheoColor is foreground: TheoColor:none();
	Int is width: 0;
	Int is height: 0;
	Int is padX: 0;
	Int is padY: 0;

	## Initializes a new [Surface] instance with [child] and static or reactive [visible].
	replace Function is init(
		Widget is child: (),
		TheoColor is background: TheoColor:none(),
		TheoColor is foreground: TheoColor:none(),
		Int is width: 0,
		Int is height: 0,
		Int is padX: 0,
		Int is padY: 0,
		Boolean | BoolEmitter is visible: true
	){
		:child: child;
		:background: background;
		:foreground: foreground;
		:width: width;
		:height: height;
		:padX: padX;
		:padY: padY;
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
		if { !visible } then { return 0; }
		local Int is w: width;
		if { w <= 0 } then {
			w: child:measureWidth(maxW: maxW - padX * 2) + padX * 2;
		}
		if { w > maxW } then { return maxW; }
		if { w < 0 } then { return 0; }
		return w;
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		if { !visible } then { return 0; }
		local Int is h: height;
		if { h <= 0 } then {
			local Int is cw: measureWidth(maxW: maxW) - padX * 2;
			if { cw < 0 } then { cw: 0; }
			h: child:measureHeight(maxW: cw, maxH: maxH - padY * 2) + padY * 2;
		}
		if { h > maxH } then { return maxH; }
		if { h < 0 } then { return 0; }
		return h;
	}

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		if { !visible } then { return; }
		local Int is innerW: w - padX * 2;
		local Int is innerH: h - padY * 2;
		if { innerW < 0 } then { innerW: 0; }
		if { innerH < 0 } then { innerH: 0; }
		child:layout(x: x + padX, y: y + padY, w: innerW, h: innerH);
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !visible || boxW <= 0 || boxH <= 0 } then { return; }
		local TheoColor is effBg: if({ background:isSet() }, { background }, { activeTheme:surfaceBg });
		local TheoColor is effFg: if({ foreground:isSet() }, { foreground }, { activeTheme:foreground });
		buf:fillRect(x: boxX, y: boxY, w: boxW, h: boxH, fg: effFg, bg: effBg);
		if { child:visible } then {
			child:paint(buf: buf, renderer: renderer);
		}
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
