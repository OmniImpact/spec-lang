#! Package base:theo
#! Modal overlay that can be declared inline in a widget tree or hosted by a [Frame],
#! supporting reactive [open] binding via [BoolEmitter].

Class of Widget is Overlay{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'theo', [Widget, TheoBind, TheoTheme, TheoBuffer, TheoRenderer, KeyEvent, MouseEvent, FocusTarget]]
	];

	Widget is content;
	Widget is anchor: ();
	FocusTarget is restoreFocus: ();
	Boolean is hasRestoreFocus: false;
	Boolean is open: false;
	Boolean is blocking: true;
	Boolean is closeOnEsc: true;
	Boolean is closeOnBackdrop: false;
	Function is onClose: {};

	## Initializes a new [Overlay] instance with [content] and static or reactive [open].
	replace Function is init(
		Widget is content: (),
		Boolean | BoolEmitter is open: false,
		Boolean is blocking: true,
		Boolean is closeOnEsc: true,
		Boolean is closeOnBackdrop: false,
		FocusTarget is restoreFocus: (),
		Function is onClose: {}
	){
		:content: content;
		anchor: Widget();
		:restoreFocus: restoreFocus;
		hasRestoreFocus: true;
		:blocking: blocking;
		:closeOnEsc: closeOnEsc;
		:closeOnBackdrop: closeOnBackdrop;
		:onClose: onClose;
		:open: TheoBind:bool(owner: :, prop: open, slot: 'open', onUpdate: local Function(Boolean is next){
			if { next } then {
				show();
			} else {
				close();
			}
		});
	}

	## Opens this overlay, recording [anchor] (the invoking element) and focusing the overlay's first focus target if blocking.
	Function is show(Widget is anchor: ()){
		:anchor: anchor;
		if { open } then { return; }
		open: true;
		if { blocking } then {
			local Array of FocusTarget is fts: Array();
			local Array of Widget is fws: Array();
			content:collectFocus(targets: fts, owners: fws);
			if { fts:length() > 0 } then {
				fts:get(index: 0):requestFocus();
			}
		}
		invalidate();
	}

	## Closes this overlay and restores focus to [anchor] if blocking and [anchor] has a [FocusTarget].
	Function is close(){
		if { !open } then { return; }
		open: false;
		if { blocking } then {
			local Array of FocusTarget is fts: Array();
			local Array of Widget is fws: Array();
			anchor:collectFocus(targets: fts, owners: fws);
			if { fts:length() > 0 } then {
				fts:get(index: 0):requestFocus();
			} else {
				if { hasRestoreFocus } then {
					restoreFocus:requestFocus();
				}
			}
		}
		onClose();
		invalidate();
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		content:applyTheme(theme: theme);
	}

	## Executes bind dirty with [cb].
	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		content:bindDirty(cb: cb);
	}

	## Inline overlays occupy zero space in normal container layout.
	replace Function of Int is measureWidth(Int is maxW){ 0 }

	## Inline overlays occupy zero height in normal container layout.
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ 0 }

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		content:layout(x: x, y: y, w: w, h: h);
	}

	## Inline overlays paint during [paintOverlay], not the base pass.
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		return;
	}

	## Returns `true` when this overlay is open.
	replace Function of Boolean is hasOpenOverlay(){ open }

	## Returns `true` when this overlay is open and blocking.
	replace Function of Boolean is hasBlockingOverlay(){
		return open && blocking;
	}

	## Paints this overlay across the full screen during the overlay pass.
	replace Function is paintOverlay(TheoBuffer is buf, TheoRenderer is renderer, Int is screenW, Int is screenH){
		if { !open } then { return; }
		content:layout(x: 0, y: 0, w: screenW, h: screenH);
		content:paint(buf: buf, renderer: renderer);
		content:paintOverlay(buf: buf, renderer: renderer, screenW: screenW, screenH: screenH);
	}

	## Inline overlays handle input during [handleOverlayKey], not the base pass.
	replace Function of Boolean is handleKey(KeyEvent is event){ false }

	## Routes [event] during the overlay key pass.
	replace Function of Boolean is handleOverlayKey(KeyEvent is event){
		if { !open } then { return false; }
		if { !blocking } then { return false; }
		if { content:handleKey(event: event) } then {
			return true;
		}
		if { closeOnEsc && event:isEsc() } then {
			close();
			return true;
		}
		return true;
	}

	## Inline overlays handle input during [handleOverlayMouse], not the base pass.
	replace Function of Boolean is handleMouse(MouseEvent is event){ false }

	## Routes [event] during the overlay mouse pass.
	replace Function of Boolean is handleOverlayMouse(MouseEvent is event){
		if { !open } then { return false; }
		if { !blocking } then { return false; }
		if { content:handleMouse(event: event) } then {
			return true;
		}
		if { closeOnBackdrop && event:isLeftPress() } then {
			close();
			return true;
		}
		return true;
	}

	## Inline overlays collect focus during [collectOverlayFocus], not the base pass.
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		return;
	}

	## Collects focus targets during the overlay focus pass.
	replace Function is collectOverlayFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !open || !blocking } then { return; }
		content:collectFocus(targets: targets, owners: owners);
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		content:dispose();
	}
}
