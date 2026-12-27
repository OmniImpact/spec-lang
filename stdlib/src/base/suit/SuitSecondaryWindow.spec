#! Package base:suit
#! Secondary native OS window pumped in-process by [SuitApp] for multi-window applications.

## Manages a secondary [SuitWindow], layout root, and software-rendered [SuitCanvas].
Class is SuitSecondaryWindow{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', [as Time(), as Defer()]],
		['base', 'fabric', DrawContext],
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', [FocusNav, InputEvent, KeyCode, KeyMod, MouseButton, SuitCanvas, SuitWindow, Theme]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Scale]]
	];

	String is title: 'Window';
	Int is width: 400;
	Int is height: 300;
	Boolean is decorated: true;
	Boolean is transparent: false;
	Node is rootNode: ();
	Theme is activeTheme: ();
	Boolean is hasTheme: false;
	SvgAsset is iconAsset: ();
	Function of Boolean is onCloseRequest: local Function of Boolean(){ true };

	local SuitWindow is win: ();
	local SuitCanvas is presentCanvas: ();
	local DrawContext is drawCtx: (canvas: SuitCanvas:EMPTY);
	local Boolean is openFlag: false;
	Boolean is openDone: false;
	local Boolean is dirtyFlag: true;
	local Boolean is pinchGestureActive: false;
	local Float is appliedScale: 0.0;
	local Int is lastAnimMs: 0;
	local Boolean is moveLocked: false;

	## Opens the native OS window and binds invalidation to trigger redraws.
	Function of Boolean is open(){
		win: SuitWindow(title: title, width: width, height: height, decorated: decorated, useVulkan: false);
		if { !win:open() } then {
			openDone: true;
			return false;
		}
		win:setIconAsset(asset: iconAsset);
		openFlag: true;
		openDone: true;
		dirtyFlag: true;
		lastAnimMs: Time:monotonicMs();
		local Int is w: win:width();
		local Int is h: win:height();
		presentCanvas: SuitCanvas(width: if({ w > 0 }, { w }, { 1 }), height: if({ h > 0 }, { h }, { 1 }));
		local SuitSecondaryWindow is selfRef: :;
		rootNode:setOnInvalidate(fn: { selfRef:markDirty(); });
		if { hasTheme } then { rootNode:applyTheme(theme: activeTheme); }
		return true;
	}

	## Marks this secondary window dirty for repaint on the next pump tick.
	Function is markDirty(){
		dirtyFlag: true;
	}

	## Begins an interactive OS window move on the current pointer press.
	Function is startMove(){
		if { openFlag && !moveLocked } then { win:startMove(); }
	}

	## Enables or removes native border decorations on this secondary window.
	Function is setDecorated(Boolean is enabled){
		decorated: enabled;
		if { openFlag } then { win:setDecorated(enabled: enabled); }
	}

	## Pins or unpins this secondary window above normal desktop windows.
	Function is setAlwaysOnTop(Boolean is enabled){
		if { openFlag } then { win:setAlwaysOnTop(enabled: enabled); }
	}

	## Locks or unlocks interactive dragging via [startMove].
	Function is setMoveLocked(Boolean is locked){
		moveLocked: locked;
	}

	## Sets window opacity [percent] (`10..100`).
	Function is setOpacity(Int is percent){
		if { openFlag } then { win:setOpacity(percent: percent); }
	}

	## Returns `true` while this secondary window remains open.
	Function of Boolean is isOpen(){
		return openFlag && win:isOpen();
	}

	## Closes and disposes this secondary window.
	Function is close(){
		if { openFlag } then {
			openFlag: false;
			rootNode:dispose();
			win:close();
			win:destroy();
			presentCanvas:dispose();
		}
	}

	## Applies [theme] to this secondary window's background and root widget tree, scheduling a repaint.
	Function is applyTheme(Theme is theme){
		activeTheme: theme;
		hasTheme: true;
		rootNode:applyTheme(theme: theme);
		dirtyFlag: true;
	}

	## Polls window events and repaints if dirty.
	Function is pump(){
		if { !openFlag } then { return; }
		if { !win:pollTimeout(timeoutMs: 0) } then {
			local Function of Boolean is cb: onCloseRequest;
			cb();
			close();
			return;
		}
		if { win:consumeCloseRequested() } then {
			local Function of Boolean is cb: onCloseRequest;
			if { cb() } then { close(); }
			return;
		}
		local InputEvent is ev: win:pollEvent();
		if { ev != InputEvent:None } then {
			Node:pushDispatchRoot(root: rootNode);
			Defer:push(action: { Node:popDispatchRoot(); });
			while { ev != InputEvent:None } {
				local Boolean is skipScrollInPinch: false;
				local Boolean is overlayWasOpen: rootNode:hasOpenOverlay();
				match ev when [
					InputEvent:PointerButton: local Function(Int is button, Boolean is pressed, Int is x, Int is y){
						if { !overlayWasOpen && pressed && (button == 1 || button == MouseButton:LEFT:value()) } then {
							if { FocusNav:shared:syncClick(root: rootNode, x: x, y: y) } then { dirtyFlag: true; }
						}
					},
					InputEvent:PointerPinch: local Function(Int is phase, Int is _s, Int is _dx, Int is _dy){
						pinchGestureActive: phase != 2;
					},
					InputEvent:PointerAxis: local Function(Int is _a, Int is _d, Boolean is _p){
						if { pinchGestureActive } then { skipScrollInPinch: true; }
					},
					else: {}
				]
				local Boolean is inputConsumed: false;
				if { !skipScrollInPinch } then {
					inputConsumed: rootNode:onOverlayEvent(ev: ev) || rootNode:onEvent(ev: ev);
					if { inputConsumed } then { dirtyFlag: true; }
				}
				if { !inputConsumed } then {
					match ev when [
						InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
							if { pressed && key == KeyCode:TAB } then {
								if { FocusNav:shared:stepTab(root: rootNode, reverse: KeyMod:hasShift(mods: mods)) } then {
									dirtyFlag: true;
								}
							}
						},
						else: {}
					]
				}
				ev: win:pollEvent();
			}
		}
		local Int is nowMs: Time:monotonicMs();
		if { dirtyFlag || (nowMs - lastAnimMs >= 32) } then {
			lastAnimMs: nowMs;
			if { rootNode:stepAnimations(nowMs: nowMs) } then {
				dirtyFlag: true;
			}
		}
		local Int is curW: win:width();
		local Int is curH: win:height();
		local Float is curSc: win:scaleFactor();
		if { curW > 0 && curH > 0 && (curW != presentCanvas:width || curH != presentCanvas:height) } then {
			presentCanvas:resize(width: curW, height: curH);
			dirtyFlag: true;
		}
		if { dirtyFlag && curW > 0 && curH > 0 } then {
			dirtyFlag: false;
			if { curSc != appliedScale } then {
				appliedScale: curSc;
				rootNode:setScale(scale: Scale(factor: curSc));
			}
			drawCtx:rebind(canvas: presentCanvas);
			if { transparent } then {
				presentCanvas:clear(color: 0);
			} else if { hasTheme } then {
				activeTheme:background:render(ctx: drawCtx, x: 0, y: 0, w: curW, h: curH, scaleFactor: curSc);
			} else {
				presentCanvas:clear(color: (255 << 24) | (24 << 16) | (24 << 8) | 28);
			}
			rootNode:measure(c: Constraints(minW: curW, maxW: curW, minH: curH, maxH: curH));
			rootNode:arrange(bounds: Rect(x: 0, y: 0, width: curW, height: curH));
			rootNode:paint(ctx: drawCtx);
			rootNode:paintOverlay(ctx: drawCtx);
			win:present(canvas: presentCanvas);
		}
	}
}
