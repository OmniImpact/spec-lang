#! Package base:theo
#! Container widget that centers a single [child] horizontally and vertically.

Class of Widget is Center{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoTheme, TheoBuffer, TheoRenderer, KeyEvent, MouseEvent, FocusTarget]]
	];

	Widget is child;

	## Initializes a new [Center] instance with [child].
	replace Function is init(Widget is child: Widget()){
		:child: child;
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
	replace Function of Int is measureWidth(Int is maxW){ child:measureWidth(maxW: maxW) }

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ child:measureHeight(maxW: maxW, maxH: maxH) }

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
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
		child:paint(buf: buf, renderer: renderer);
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){ child:handleKey(event: event) }

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){ child:handleMouse(event: event) }

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		child:collectFocus(targets: targets, owners: owners);
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		child:dispose();
	}
}
