#! Package base:theo
#! Navigable UI unit and widget host in Theo.

Class of Widget is Frame{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, Overlay, TheoBuffer, TheoRenderer, TheoTheme, KeyEvent, MouseEvent, FocusTarget]]
	];

	Boolean is built: false;
	Widget is rootWidget: Widget();
	Array of Overlay is overlays: Array();

	## Registers [overlay] with this frame (forwarding theme and dirty hooks).
	Function is addOverlay(Overlay is overlay){
		local Int is i: 0;
		while({ i < overlays:length() }, {
			if({ overlays:get(index: i) == overlay }, { return; });
			i: i + 1;
		});
		overlay:applyTheme(theme: activeTheme);
		if({ dirtyListeners:length() > 0 }, {
			overlay:bindDirty(cb: dirtyListeners:get(index: 0));
		});
		overlays:add(item: overlay);
	}

	## Opens [overlay] on top of this frame, passing [anchor] (the invoking element).
	Function is showOverlay(Overlay is overlay, Widget is anchor: Widget()){
		addOverlay(overlay: overlay);
		overlay:show(anchor: anchor);
	}

	## Closes [overlay] on this frame.
	Function is closeOverlay(Overlay is overlay){
		overlay:close();
	}

	## Unregisters [overlay] from this frame.
	Function is removeOverlay(Overlay is overlay){
		local Int is i: 0;
		while({ i < overlays:length() }, {
			if({ overlays:get(index: i) == overlay }, {
				overlays:removeAt(index: i);
				return;
			});
			i: i + 1;
		});
	}

	## True when at least one overlay on this frame is currently open.
	Function of Boolean is hasOpenOverlay(){
		local Int is i: 0;
		while({ i < overlays:length() }, {
			if({ overlays:get(index: i):open }, { return true; });
			i: i + 1;
		});
		return false;
	}

	## True when at least one blocking overlay on this frame is currently open.
	Function of Boolean is hasBlockingOverlay(){
		local Int is i: 0;
		while({ i < overlays:length() }, {
			local Overlay is ov: overlays:get(index: i);
			if({ ov:open && ov:blocking }, { return true; });
			i: i + 1;
		});
		return false;
	}

	## Override to declare this frame's widget tree.
	Function of Widget is ui(){ Widget() }

	## Override to handle keys at the frame level before child dispatch.
	Function of Boolean is onKey(KeyEvent is event){ false }

	## Handles the enter callback.
	Function is onEnter(){ return; }
	## Handles the pause callback.
	Function is onPause(){ return; }
	## Handles the resume callback.
	Function is onResume(){ return; }

	## Override to run periodic updates on the UI loop; return true to redraw.
	Function of Boolean is onTick(){ false }

	## Handles the exit callback.
	Function is onExit(){
		dispose();
	}

	## Executes ensure built.
	Function is ensureBuilt(){
		if({ !built }, {
			rootWidget: ui();
			built: true;
			rootWidget:applyTheme(theme: activeTheme);
			if({ dirtyListeners:length() > 0 }, {
				rootWidget:bindDirty(cb: dirtyListeners:get(index: 0));
			});
		});
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		if({ built }, {
			rootWidget:applyTheme(theme: theme);
		});
		local Int is i: 0;
		while({ i < overlays:length() }, {
			overlays:get(index: i):applyTheme(theme: theme);
			i: i + 1;
		});
	}

	## Executes rebuild.
	Function is rebuild(){
		if({ built }, {
			rootWidget:dispose();
		});
		built: false;
		ensureBuilt();
		invalidate();
	}

	## Executes bind dirty with [cb].
	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		if({ built }, {
			rootWidget:bindDirty(cb: cb);
		});
		local Int is i: 0;
		while({ i < overlays:length() }, {
			overlays:get(index: i):bindDirty(cb: cb);
			i: i + 1;
		});
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		ensureBuilt();
		return rootWidget:measureWidth(maxW: maxW);
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		ensureBuilt();
		return rootWidget:measureHeight(maxW: maxW, maxH: maxH);
	}

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		ensureBuilt();
		local Int is i: 0;
		while({ i < overlays:length() }, {
			overlays:get(index: i):layout(x: x, y: y, w: w, h: h);
			i: i + 1;
		});
		rootWidget:layout(x: x, y: y, w: w, h: h);
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		ensureBuilt();
		rootWidget:paint(buf: buf, renderer: renderer);
		local Int is i: 0;
		while({ i < overlays:length() }, {
			local Overlay is ov: overlays:get(index: i);
			if({ ov:open }, {
				ov:paint(buf: buf, renderer: renderer);
			});
			i: i + 1;
		});
	}

	## Override to receive [KeyAction:RELEASE] events in [onKey] (default false).
	Function of Boolean is wantsKeyRelease(){ false }

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if({ event:isRelease() }, {
			if({ wantsKeyRelease() }, {
				return onKey(event: event);
			});
			return false;
		});
		local Int is i: overlays:length() - 1;
		while({ i >= 0 }, {
			local Overlay is ov: overlays:get(index: i);
			if({ ov:open && ov:blocking }, {
				return ov:handleKey(event: event);
			});
			i: i - 1;
		});
		if({ onKey(event: event) }, {
			return true;
		});
		ensureBuilt();
		return rootWidget:handleKey(event: event);
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		local Int is i: overlays:length() - 1;
		while({ i >= 0 }, {
			local Overlay is ov: overlays:get(index: i);
			if({ ov:open && ov:blocking }, {
				return ov:handleMouse(event: event);
			});
			i: i - 1;
		});
		ensureBuilt();
		return rootWidget:handleMouse(event: event);
	}

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		local Int is i: overlays:length() - 1;
		while({ i >= 0 }, {
			local Overlay is ov: overlays:get(index: i);
			if({ ov:open && ov:blocking }, {
				ov:collectFocus(targets: targets, owners: owners);
				return;
			});
			i: i - 1;
		});
		ensureBuilt();
		rootWidget:collectFocus(targets: targets, owners: owners);
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		local Int is i: 0;
		while({ i < overlays:length() }, {
			overlays:get(index: i):dispose();
			i: i + 1;
		});
		if({ built }, {
			rootWidget:dispose();
			rootWidget: Widget();
			built: false;
		});
	}
}
