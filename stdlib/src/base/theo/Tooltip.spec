#! Package base:theo
#! Hover tooltip wrapper that renders a floating bordered box during the overlay pass,
#! requiring no [Frame] host reference and creating no reference cycles.

Class of Widget is Tooltip{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'theo', [Widget, TheoBind, Surface, Panel, TextLine, TooltipSide, FocusTarget, KeyEvent, MouseEvent, TheoBuffer, TheoRenderer, TheoTheme]]
	];

	Widget is child;
	String is text: '';
	TooltipSide is side: TooltipSide:TOP;
	Boolean is showing: false;
	[Surface] is tipBoxes: [];
	[TextLine] is tipLines: [];

	## Initializes a new [Tooltip] wrapping [child] with static or reactive [text] and [visible].
	replace Function is init(
		Widget is child: (),
		String | TextEmitter is text: '',
		TooltipSide is side: TooltipSide:TOP,
		Boolean | BoolEmitter is visible: true
	){
		:child: child;
		:side: side;
		showing: false;
		local TextLine is line: (value: '');
		tipLines: [line];
		:text: TheoBind:text(owner: :, prop: text, slot: 'text', onUpdate: local Function(String is next){
			:text: next;
			if { tipLines:length() > 0 } then {
				tipLines:get(index: 0):textValue: next;
			}
			invalidate();
		});
		line:textValue: :text;
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		local Surface is box: (
			child: Panel(
				border: true,
				padX: 1,
				padY: 0,
				child: line
			)
		);
		tipBoxes: [box];
	}

	## Shows the tooltip overlay.
	Function is show(){
		if { showing } then { return; }
		showing: true;
		invalidate();
	}

	## Hides the tooltip overlay.
	Function is hide(){
		if { !showing } then { return; }
		showing: false;
		invalidate();
	}

	## Returns `true` when the tooltip is currently shown.
	Function of Boolean is isShowing(){ showing }

	## Applies [theme] styling tokens to this node, its child, and the tooltip box.
	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		child:applyTheme(theme: theme);
		if { tipBoxes:length() > 0 } then {
			tipBoxes:get(index: 0):applyTheme(theme: theme);
		}
	}

	## Executes bind dirty with [cb].
	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		child:bindDirty(cb: cb);
		if { tipBoxes:length() > 0 } then {
			tipBoxes:get(index: 0):bindDirty(cb: cb);
		}
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		if { !visible } then { return 0; }
		return child:measureWidth(maxW: maxW);
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		if { !visible } then { return 0; }
		return child:measureHeight(maxW: maxW, maxH: maxH);
	}

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		if { !visible } then { return; }
		child:layout(x: x, y: y, w: w, h: h);
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !visible } then { return; }
		child:paint(buf: buf, renderer: renderer);
	}

	## Paints any child overlays and this tooltip when shown.
	replace Function is paintOverlay(TheoBuffer is buf, TheoRenderer is renderer, Int is screenW, Int is screenH){
		if { !visible } then { return; }
		child:paintOverlay(buf: buf, renderer: renderer, screenW: screenW, screenH: screenH);
		if { !showing || tipBoxes:length() == 0 || text == '' } then { return; }
		local Int is tipW: text:runeCount() + 4;
		local Int is tipH: 3;
		local Int is tx: boxX + (boxW - tipW) / 2;
		local Int is ty: boxY - tipH;
		if { side == TooltipSide:BOTTOM } then {
			ty: boxY + boxH;
		}
		if { side == TooltipSide:LEFT } then {
			tx: boxX - tipW - 1;
			ty: boxY + (boxH - tipH) / 2;
		}
		if { side == TooltipSide:RIGHT } then {
			tx: boxX + boxW + 1;
			ty: boxY + (boxH - tipH) / 2;
		}
		if { tx + tipW > screenW } then { tx: screenW - tipW; }
		if { tx < 0 } then { tx: 0; }
		if { ty + tipH > screenH } then { ty: screenH - tipH; }
		if { ty < 0 } then { ty: 0; }
		local Surface is box: tipBoxes:get(index: 0);
		box:layout(x: tx, y: ty, w: tipW, h: tipH);
		box:paint(buf: buf, renderer: renderer);
	}

	## Returns `true` when this tooltip is shown or [child] has an open overlay.
	replace Function of Boolean is hasOpenOverlay(){
		if { !visible } then { return false; }
		return showing || child:hasOpenOverlay();
	}

	## Returns `true` when [child] has an active blocking overlay.
	replace Function of Boolean is hasBlockingOverlay(){
		if { !visible } then { return false; }
		return child:hasBlockingOverlay();
	}

	## Routes [event] to active overlays in [child].
	replace Function of Boolean is handleOverlayKey(KeyEvent is event){
		if { !visible } then { return false; }
		return child:handleOverlayKey(event: event);
	}

	## Routes [event] to active overlays in [child].
	replace Function of Boolean is handleOverlayMouse(MouseEvent is event){
		if { !visible } then { return false; }
		return child:handleOverlayMouse(event: event);
	}

	## Collects focus targets from active overlays in [child].
	replace Function is collectOverlayFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !visible } then { return; }
		child:collectOverlayFocus(targets: targets, owners: owners);
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !visible } then { return false; }
		return child:handleKey(event: event);
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !visible } then { return false; }
		if { event:isMove() } then {
			local Boolean is inside: containsPoint(x: event:x, y: event:y);
			local Boolean is handled: child:handleMouse(event: event);
			if { inside } then {
				if { !showing } then {
					show();
					return true;
				}
			} else {
				if { showing } then {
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
		if { !visible } then { return; }
		child:collectFocus(targets: targets, owners: owners);
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		if { tipBoxes:length() > 0 } then {
			tipBoxes:get(index: 0):dispose();
		}
		tipBoxes: [];
		tipLines: [];
		child:dispose();
	}
}
