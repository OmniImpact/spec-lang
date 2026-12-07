#! Package base:theo
#! Hover tooltip wrapper that displays a bordered box on a specified side of [child] via a non-blocking [Overlay].

Class of Widget is Tooltip{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, Frame, Overlay, Surface, Panel, TextLine, TooltipSide, FocusTarget, KeyEvent, MouseEvent, TheoBuffer, TheoRenderer, TheoTheme]]
	];

	Widget is child;
	String is text: '';
	TooltipSide is side: TooltipSide:TOP;
	[Frame] is hostFrames: [];
	[Overlay] is tipOverlays: [];

	## Initializes a new [Tooltip] instance with [host], [child].
	replace Function is init(
		Frame is host,
		Widget is child: Widget(),
		String is text: '',
		TooltipSide is side: TooltipSide:TOP
	){
		:child: child;
		:text: text;
		:side: side;
		hostFrames: [host];

		local Widget is box: Surface(
			child: Panel(
				border: true,
				padX: 1,
				padY: 0,
				child: TextLine(value: text)
			)
		);
		local Overlay is ov: Overlay(
			blocking: false,
			closeOnEsc: false,
			closeOnBackdrop: false,
			content: box
		);
		tipOverlays: [ov];
		host:addOverlay(overlay: ov);
	}

	## Executes show.
	Function is show(){
		if { hostFrames:length() == 0 || tipOverlays:length() == 0 } then { return; }
		local Overlay is ov: tipOverlays:get(index: 0);
		if { !ov:open } then {
			hostFrames:get(index: 0):showOverlay(overlay: ov, anchor: child);
		}
	}

	## Executes hide.
	Function is hide(){
		if { hostFrames:length() == 0 || tipOverlays:length() == 0 } then { return; }
		local Overlay is ov: tipOverlays:get(index: 0);
		if { ov:open } then {
			hostFrames:get(index: 0):closeOverlay(overlay: ov);
		}
	}

	## Returns `true` when is showing.
	Function of Boolean is isShowing(){
		if { tipOverlays:length() == 0 } then { return false; }
		return tipOverlays:get(index: 0):open;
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
		child:layout(x: x, y: y, w: w, h: h);

		if { tipOverlays:length() > 0 } then {
			local Overlay is ov: tipOverlays:get(index: 0);
			local Int is tipW: text:runeCount() + 4;
			local Int is tipH: 3;
			local Int is hostW: if({ hostFrames:length() > 0 && hostFrames:get(index: 0):boxW > 0 }, { hostFrames:get(index: 0):boxW }, { 80 });
			local Int is hostH: if({ hostFrames:length() > 0 && hostFrames:get(index: 0):boxH > 0 }, { hostFrames:get(index: 0):boxH }, { 24 });
			local Int is tx: x + (w - tipW) / 2;
			local Int is ty: y - tipH;
			if { side == TooltipSide:BOTTOM } then {
				ty: y + h;
			}
			if { side == TooltipSide:LEFT } then {
				tx: x - tipW - 1;
				ty: y + (h - tipH) / 2;
			}
			if { side == TooltipSide:RIGHT } then {
				tx: x + w + 1;
				ty: y + (h - tipH) / 2;
			}
			if { tx + tipW > hostW } then { tx: hostW - tipW; }
			if { tx < 0 } then { tx: 0; }
			if { ty + tipH > hostH } then { ty: hostH - tipH; }
			if { ty < 0 } then { ty: 0; }
			ov:content:layout(x: tx, y: ty, w: tipW, h: tipH);
		}
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		child:paint(buf: buf, renderer: renderer);
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){ child:handleKey(event: event) }

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { event:isMove() } then {
			local Boolean is inside: containsPoint(x: event:x, y: event:y);
			local Boolean is handled: child:handleMouse(event: event);
			if { inside } then {
				if { !isShowing() } then {
					show();
					return true;
				}
			} else {
				if { isShowing() } then {
					hide();
					return true;
				}
			}
			return handled;
		}
		return child:handleMouse(event: event);
	}

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		child:collectFocus(targets: targets, owners: owners);
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		if { hostFrames:length() > 0 && tipOverlays:length() > 0 } then {
			local Overlay is ov: tipOverlays:get(index: 0);
			ov:close();
			hostFrames:get(index: 0):removeOverlay(overlay: ov);
			ov:dispose();
		}
		child:dispose();
	}
}
