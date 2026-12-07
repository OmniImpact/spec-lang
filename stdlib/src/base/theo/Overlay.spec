#! Package base:theo
#! Modal overlay hosted by a [Frame] or container; receives an anchor [Widget] when shown and blocks input beneath while open.

Class of Widget is Overlay{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoTheme, TheoBuffer, TheoRenderer, KeyEvent, MouseEvent, FocusTarget]]
	];

	Widget is content;
	Widget is anchor: Widget();
	Boolean is open: false;
	Boolean is blocking: true;
	Boolean is closeOnEsc: true;
	Boolean is closeOnBackdrop: false;
	Function is onClose: {};

	## Initializes a new [Overlay] instance with [content].
	replace Function is init(
		Widget is content: Widget(),
		Boolean is blocking: true,
		Boolean is closeOnEsc: true,
		Boolean is closeOnBackdrop: false,
		Function is onClose: {}
	){
		:content: content;
		anchor: Widget();
		open: false;
		:blocking: blocking;
		:closeOnEsc: closeOnEsc;
		:closeOnBackdrop: closeOnBackdrop;
		:onClose: onClose;
	}

	## Opens this overlay, recording [anchor] (the invoking element) and focusing the overlay's first focus target if blocking.
	Function is show(Widget is anchor: Widget()){
		:anchor: anchor;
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

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		content:layout(x: x, y: y, w: w, h: h);
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !open } then { return; }
		content:paint(buf: buf, renderer: renderer);
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !open } then { return false; }
		if { !blocking } then { return false; }
		if { content:handleKey(event: event) } then {
			return true;
		}
		if { closeOnEsc && event:isEsc() } then {
			close();
		}
		return true;
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !open } then { return false; }
		if { !blocking } then { return false; }
		content:handleMouse(event: event);
		if { closeOnBackdrop && event:isLeftPress() && !content:containsPoint(x: event:x, y: event:y) } then {
			close();
		}
		return true;
	}

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !open || !blocking } then { return; }
		content:collectFocus(targets: targets, owners: owners);
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		content:dispose();
	}
}
