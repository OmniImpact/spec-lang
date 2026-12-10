#! Package base:theo
#! Base layout and painting node for all Theo UI widgets and containers.

Class is Widget{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [TheoBuffer, TheoRenderer, TheoTheme, KeyEvent, MouseEvent, FocusTarget]],
		['base', 'signal', [Emitter, Collector, SignalBag]]
	];

	Int is boxX: 0;
	Int is boxY: 0;
	Int is boxW: 0;
	Int is boxH: 0;
	Boolean is visible: true;
	TheoTheme is activeTheme: ();
	Array of Function is dirtyListeners: Array();
	SignalBag is signalBag: ();
	Boolean is suppressSync: false;

	## Updates visibility state and requests redraw when changed.
	Function is setVisible(Boolean is next){
		if { visible == next } then { return; }
		visible: next;
		invalidate();
	}

	## Applies [theme] styling tokens to this node and its subtree.
	Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
	}

	## Executes bind dirty with [cb].
	Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
	}

	## Executes invalidate.
	Function is invalidate(){
		if { dirtyListeners:length() > 0 } then {
			local Function is fn: dirtyListeners:get(index: 0);
			fn();
		}
	}

	## Computes/returns measure width (`Int`) from [maxW].
	Function of Int is measureWidth(Int is maxW){ maxW }

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	Function of Int is measureHeight(Int is maxW, Int is maxH){ 1 }

	## Computes/returns scroll offset y (`Int`).
	Function of Int is scrollOffsetY(){ 0 }

	## Computes/returns scroll content h (`Int`).
	Function of Int is scrollContentH(){ 0 }

	## Computes/returns scroll viewport h (`Int`).
	Function of Int is scrollViewportH(){ boxH }

	## Computes/returns scroll offset x (`Int`).
	Function of Int is scrollOffsetX(){ 0 }

	## Computes/returns scroll content w (`Int`).
	Function of Int is scrollContentW(){ 0 }

	## Computes/returns scroll viewport w (`Int`).
	Function of Int is scrollViewportW(){ boxW }

	## Computes/returns flex weight (`Float`).
	Function of Float is flexWeight(){ 0.0 }

	## Executes layout with [x], [y], [w], [h].
	Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
	}

	## Executes paint with [buf], [renderer].
	Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		return;
	}

	## Performs contains point ([x], [y]), returning `true` on success.
	Function of Boolean is containsPoint(Int is x, Int is y){ x >= boxX && x < boxX + boxW && y >= boxY && y < boxY + boxH }

	## Performs handle mouse ([event]), returning `true` on success.
	Function of Boolean is handleMouse(MouseEvent is event){ false }

	## Performs handle key ([event]), returning `true` on success.
	Function of Boolean is handleKey(KeyEvent is event){ false }

	## Executes collect focus with [targets], [owners].
	Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		return;
	}

	## Returns `true` when this widget or a descendant has any open overlay (blocking or non-blocking).
	Function of Boolean is hasOpenOverlay(){ hasBlockingOverlay() }

	## Returns `true` when this widget or a descendant has an active blocking overlay.
	Function of Boolean is hasBlockingOverlay(){ false }

	## Paints any active floating overlays (popups, tooltips, modals) over the full screen.
	Function is paintOverlay(TheoBuffer is buf, TheoRenderer is renderer, Int is screenW, Int is screenH){
		return;
	}

	## Routes [event] to active overlays before normal widget dispatch.
	Function of Boolean is handleOverlayKey(KeyEvent is event){ false }

	## Routes [event] to active overlays before normal widget dispatch.
	Function of Boolean is handleOverlayMouse(MouseEvent is event){ false }

	## Collects focus targets from active blocking overlays.
	Function is collectOverlayFocus(Array of FocusTarget is targets, Array of Widget is owners){
		return;
	}

	## Executes track binding with [slot], [emitter], [collector].
	Function is trackBinding(String is slot, Emitter is emitter, Collector is collector){
		signalBag:track(slot: slot, emitter: emitter, collector: collector);
	}

	## Executes dispose bindings.
	Function is disposeBindings(){
		signalBag:clear();
	}

	## Executes run muted with [action].
	Function is runMuted(Function is action){
		suppressSync: true;
		action();
		suppressSync: false;
	}

	## Returns `true` when is muted.
	Function of Boolean is isMuted(){ suppressSync }

	## Releases native/retained resources owned by this instance.
	Function is dispose(){
		disposeBindings();
	}
}
