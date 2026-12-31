#! Package base:suit
#! Multi-threaded 3-layer application runner:
#! - Main thread: OS event polling/forwarding, Layer 2/3 coordination, final composition & present.
#! - Secondary UI thread: drains [InputQueue], renders Layer 1 2D UI, and publishes double-buffered frames.

Class is SuitApp{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'sys', as Defer()],
		['base', 'sys', [Bundle, SpinLock, Window]],
		['base', 'sys', as Thread()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, PatchWorkerPool, PixelCanvas]],
		['base', 'fabric', 'svg', [SvgAsset, SvgRenderer]],
		['base', 'suit', [
			SuitWindow, SuitSecondaryWindow, SuitCanvas, SuitClipboard, SuitClipboardBridge, SuitAppState,
			ISuitMenuBar, ISuitDialog, InputEvent, KeyCode, KeyMod, MouseButton, Theme, SuitView,
			FocusNav, InputQueue, LayerBuffer, LayerCompositor,
			CursorKind, CursorRegistry, ICursor
		]],
		['base', 'suit', 'layout', [Node, Rect, Constraints, Scale]]
	];

	String is title: 'Suit';
	Int is width: 0;
	Int is height: 0;
	Int is minWidth: 0;
	Int is minHeight: 0;
	Float is screenWidthRatio: 0.0;
	Float is screenHeightRatio: 0.0;
	Boolean is centerOnOpen: false;
	Float is scaleFactor: 1.0;
	Boolean is decorated: true;
	Boolean is transparent: false;
	Boolean is useVulkan: false;
	String is iconSvg: '';
	SvgAsset is iconAsset: ();
	Int is targetFps: 0;
	Int is patchWorkers: 2;

	LayerCompositor is compositor: ();
	InputQueue is inputQueue: ();

	Function is onInput: local Function(InputEvent is ev){};
	Function is onBeforeRenderUi: local Function(Int is _w, Int is _h, Float is _scale){};
	Function is onAfterArrangeUi: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _scale){};
	Function is onRenderUi: local Function(SuitCanvas is canvas, Int is w, Int is h, Float is scale){};
	Function is onRenderVulkan: local Function(LayerBuffer is layer, Int is w, Int is h, Int is nowMs){};
	Function is onRenderOverlay: local Function(SuitCanvas is canvas, Int is w, Int is h, Float is fps, Int is frameUs){};
	Boolean is hasOverlay: false;
	Boolean is hasVulkan: false;
	Boolean is keyboardNav: true;
	Boolean is interceptClose: false;
	Function of Boolean is onCloseRequest: local Function of Boolean(){ true };

	local SuitAppState is state: ();
	local SuitClipboardBridge is clipboard: ();
	local Node is rootNode: ();
	local Boolean is hasRoot: false;
	local Theme is activeTheme: ();
	local Boolean is hasTheme: false;
	local [ISuitMenuBar] is activeMenuBarSlot: [];
	local DrawContext is defaultDrawCtx: (canvas: SuitCanvas:EMPTY);
	local Array of ISuitDialog is dialogs: Array();
	local SpinLock is dialogLock: ();
	local Boolean is hasPendingDialogTheme: false;
	local Theme is pendingDialogTheme: ();
	local SpinLock is secondaryLock: ();
	local Array of SuitSecondaryWindow is secondaryWindows: Array();
	local Array of SuitSecondaryWindow is pendingOpenSecondary: Array();
	local Array of SuitSecondaryWindow is pendingCloseSecondary: Array();
	local Float is appliedScale: 0.0;
	local |Int| is detectedRefreshFps: 60;
	local Int is windowThreadId: 0;
	local SuitWindow is activeWin: ();
	local Boolean is hasActiveWin: false;
	local Boolean is inputConsumed: false;
	local Boolean is pinchGestureActive: false;
	local [SuitView] is activeViewSlot: [];
	CursorRegistry is cursors: ();
	local Int is lastSoftCurX: -999999;
	local Int is lastSoftCurY: -999999;
	local Int is lastSoftCurId: -1;
	local Boolean is lastAppliedSoft: false;

	## Initializes a new [SuitApp] instance with [title], [width], [height], [minWidth], ....
	replace Function is init(
		String is title: 'Suit',
		Int is width: 0,
		Int is height: 0,
		Int is minWidth: 0,
		Int is minHeight: 0,
		Float is screenWidthRatio: 0.0,
		Float is screenHeightRatio: 0.0,
		Boolean is centerOnOpen: false,
		Boolean is decorated: true,
		Boolean is transparent: false,
		Boolean is useVulkan: false,
		String | SvgAsset is iconSvg: '',
		Int is targetFps: 0,
		Int is patchWorkers: 2,
		Boolean is interceptClose: false,
		Function of Boolean is onCloseRequest: local Function of Boolean(){ true }
	){
		:title: title;
		:width: width;
		:height: height;
		:minWidth: minWidth;
		:minHeight: minHeight;
		:screenWidthRatio: screenWidthRatio;
		:screenHeightRatio: screenHeightRatio;
		:centerOnOpen: centerOnOpen;
		:decorated: decorated;
		:transparent: transparent;
		:useVulkan: useVulkan;
		iconAsset: SvgAsset:from(svg: iconSvg);
		:iconSvg: iconAsset:svgSrc;
		:targetFps: targetFps;
		:patchWorkers: if({ patchWorkers < 1 }, { 1 }, { patchWorkers });
		:interceptClose: interceptClose;
		:onCloseRequest: onCloseRequest;
		Window():setPhysicalDpi(enabled: Bundle():physicalPixelDimensions());
		compositor: LayerCompositor();
		inputQueue: InputQueue();
		state: SuitAppState(width: width, height: height, scale: scaleFactor, targetFps: targetFps);
		clipboard: SuitClipboardBridge();
		onInput: local Function(InputEvent is ev){
			dispatchRootInput(ev: ev);
		};
		onRenderUi: local Function(SuitCanvas is canvas, Int is w, Int is h, Float is scale){
			renderDefaultUi(canvas: canvas, w: w, h: h, scale: scale);
		};
	}

	## Binds [SuitClipboard:shared] so text widgets route OS clipboard reads and writes through this app.
	Function is bindClipboard(){
		local SuitApp is selfRef: :;
		local SuitClipboard is clip: SuitClipboard:shared;
		clip:osWrite: local Function(String is txt){
			selfRef:setClipboard(text: txt);
		};
		clip:osRead: local Function of String(){
			return selfRef:getClipboard();
		};
	}

	## Unbinds [SuitClipboard:shared] back to no-op callbacks when this app is no longer active.
	Function is unbindClipboard(){
		local SuitClipboard is clip: SuitClipboard:shared;
		clip:osWrite: local Function(String is _txt){};
		clip:osRead: local Function of String(){ return ''; };
	}

	## Pops the next queued OS clipboard write if one is pending, otherwise returns [default].
	Function of String is pollClipboardWrite(String is default: '__CLIP_NONE__'){
		return clipboard:pollWrite(default: default);
	}

	## Marks the current input event as consumed by an application-level `onInput` handler
	## so [SuitApp] does not re-dispatch it to [MenuBar] shortcuts.
	Function is markInputHandled(){
		inputConsumed: true;
	}

	## Dispatches [ev] to the attached root [Node] (overlays first) and requests a UI redraw if handled.
	Function of Boolean is dispatchRootInput(InputEvent is ev){
		if { !hasRoot } then { return false; }
		Node:pushDispatchRoot(root: rootNode);
		Defer:push(action: { Node:popDispatchRoot(); });
		if { rootNode:onOverlayEvent(ev: ev) || rootNode:onEvent(ev: ev) } then {
			inputConsumed: true;
			requestUiRedraw();
			return true;
		}
		return false;
	}

	## Default Layer 1 UI pass: syncs [ISuitMenuBar] viewport, paints [Theme] background, measures/arranges/paints root & overlays.
	Function is renderDefaultUi(SuitCanvas is canvas, Int is w, Int is h, Float is scale){
		if { activeMenuBarSlot:length() > 0 } then {
			activeMenuBarSlot:get(index: 0):setViewportSize(width: w, height: h);
		}
		onBeforeRenderUi(w, h, scale);
		defaultDrawCtx:rebind(canvas: canvas);
		if { transparent } then {
			canvas:clear(color: 0);
		} else if { hasTheme } then {
			activeTheme:background:render(ctx: defaultDrawCtx, x: 0, y: 0, w: w, h: h, scaleFactor: scale);
		}
		if { hasRoot } then {
			rootNode:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
			rootNode:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));
			onAfterArrangeUi(defaultDrawCtx, w, h, scale);
			rootNode:paint(ctx: defaultDrawCtx);
			rootNode:paintOverlay(ctx: defaultDrawCtx);
		}
	}

	## Attaches a root [Node] whose DPI [Scale] is managed automatically by [SuitApp]
	## (keeping `ThemeSizes:uiScaleFactor = 1.0` as the user zoom multiplier).
	Function of SuitApp is setRoot(Node is root){
		rootNode: root;
		hasRoot: true;
		appliedScale: 0.0;
		if { hasTheme } then { root:applyTheme(theme: activeTheme); }
		local SuitApp is selfRef: :;
		root:setOnInvalidate(fn: { selfRef:requestUiRedraw(); });
		requestUiRedraw();
		return :;
	}

	local Function is teardownActiveView(){
		if { activeViewSlot:length() > 0 } then {
			local SuitView is prev: activeViewSlot:get(index: 0);
			prev:onHide();
			prev:onDestroy();
			activeViewSlot:clear();
		}
	}

	## Attaches a [SuitView], driving its `onCreate`, `onShow`, `onHide`, and `onDestroy` lifecycle hooks.
	Function of SuitApp is setRootView(SuitView is view){
		teardownActiveView();
		activeViewSlot:push(item: view);
		view:onAttach(app: :);
		local Node is built: view:onCreate();
		view:dialogs():each(action: local Function(ISuitDialog is dlg){
			addDialog(dlg: dlg);
		});
		setRoot(root: built);
		view:onShow();
		return :;
	}

	## Registers the active [Theme] used by [renderDefaultUi] and propagates it to the root node and dialogs.
	Function is setTheme(Theme is theme, Boolean is markLayoutDirty: false){
		activeTheme: theme;
		hasTheme: true;
		if { hasRoot } then {
			rootNode:applyTheme(theme: theme);
			if { markLayoutDirty } then { rootNode:markLayoutDirty(); }
		}
		if { !hasActiveWin || Thread:currentId() == windowThreadId } then {
			dialogLock:lock();
			dialogs:each(action: local Function(ISuitDialog is dlg){
				dlg:applyTheme(theme: theme);
			});
			dialogLock:unlock();
			secondaryLock:lock();
			secondaryWindows:each(action: local Function(SuitSecondaryWindow is sec){
				sec:applyTheme(theme: theme);
			});
			pendingOpenSecondary:each(action: local Function(SuitSecondaryWindow is sec){
				sec:applyTheme(theme: theme);
			});
			secondaryLock:unlock();
		} else {
			dialogLock:lock();
			hasPendingDialogTheme: true;
			pendingDialogTheme: theme;
			dialogLock:unlock();
		}
		requestUiRedraw();
	}

	## Registers the application [ISuitMenuBar] for macOS OS menu bar delegation and global shortcut dispatch.
	Function is setMenuBar(ISuitMenuBar is menuBar){
		activeMenuBarSlot: [menuBar];
	}

	## Opens and registers a secondary window pumped in-process by this [SuitApp].
	Function of SuitSecondaryWindow is openSecondaryWindow(
		String is title,
		Int is width,
		Int is height,
		Boolean is decorated: true,
		Boolean is transparent: false,
		Node is root,
		Function of Boolean is onCloseRequest: local Function of Boolean(){ true }
	){
		local SuitSecondaryWindow is sec: (
			title: title,
			width: width,
			height: height,
			decorated: decorated,
			transparent: transparent,
			iconAsset: iconAsset,
			rootNode: root,
			activeTheme: activeTheme,
			hasTheme: hasTheme,
			onCloseRequest: onCloseRequest
		);
		if { !hasActiveWin || Thread:currentId() == windowThreadId } then {
			sec:open();
			secondaryLock:lock();
			secondaryWindows:add(item: sec);
			secondaryLock:unlock();
		} else {
			secondaryLock:lock();
			pendingOpenSecondary:add(item: sec);
			secondaryLock:unlock();
			local Int is waitMs: 0;
			while { !sec:openDone && isRunning() && waitMs < 2000 } {
				Time:sleepMs(ms: 1);
				waitMs: waitMs + 1;
			}
		}
		return sec;
	}

	## Closes and removes a previously opened [SuitSecondaryWindow].
	Function is closeSecondaryWindow(SuitSecondaryWindow is sec){
		if { !hasActiveWin || Thread:currentId() == windowThreadId } then {
			sec:close();
			secondaryLock:lock();
			local Int is i: 0;
			while { i < secondaryWindows:length() } {
				if { secondaryWindows:get(index: i) is sec } then {
					secondaryWindows:removeAt(index: i, default: SuitSecondaryWindow());
					secondaryLock:unlock();
					return;
				}
				i: i + 1;
			}
			secondaryLock:unlock();
			return;
		}
		secondaryLock:lock();
		pendingCloseSecondary:add(item: sec);
		secondaryLock:unlock();
	}

	local Function is pumpSecondaryWindows(){
		local Array of SuitSecondaryWindow is toOpen: Array();
		local Array of SuitSecondaryWindow is toClose: Array();
		secondaryLock:lock();
		while { pendingOpenSecondary:length() > 0 } {
			toOpen:add(item: pendingOpenSecondary:get(index: 0));
			pendingOpenSecondary:removeAt(index: 0, default: SuitSecondaryWindow());
		}
		while { pendingCloseSecondary:length() > 0 } {
			toClose:add(item: pendingCloseSecondary:get(index: 0));
			pendingCloseSecondary:removeAt(index: 0, default: SuitSecondaryWindow());
		}
		secondaryLock:unlock();

		local Int is oi: 0;
		while { oi < toOpen:length() } {
			local SuitSecondaryWindow is oSec: toOpen:get(index: oi);
			if { hasTheme } then { oSec:applyTheme(theme: activeTheme); }
			oSec:open();
			secondaryLock:lock();
			secondaryWindows:add(item: oSec);
			secondaryLock:unlock();
			oi: oi + 1;
		}
		local Int is ci: 0;
		while { ci < toClose:length() } {
			local SuitSecondaryWindow is cSec: toClose:get(index: ci);
			cSec:close();
			secondaryLock:lock();
			local Int is si: 0;
			while { si < secondaryWindows:length() } {
				if { secondaryWindows:get(index: si) is cSec } then {
					secondaryWindows:removeAt(index: si, default: SuitSecondaryWindow());
					si: secondaryWindows:length();
				} else {
					si: si + 1;
				}
			}
			secondaryLock:unlock();
			ci: ci + 1;
		}

		local Int is i: 0;
		while { i < secondaryWindows:length() } {
			local SuitSecondaryWindow is sec: secondaryWindows:get(index: i);
			sec:pump();
			if { !sec:isOpen() } then {
				secondaryLock:lock();
				secondaryWindows:removeAt(index: i, default: SuitSecondaryWindow());
				secondaryLock:unlock();
			} else {
				i: i + 1;
			}
		}
	}

	## Registers a non-blocking secondary [ISuitDialog] to be polled and ticked on the main thread.
	Function is addDialog(ISuitDialog is dlg){
		if { hasTheme } then { dlg:applyTheme(theme: activeTheme); }
		if { !iconAsset:isEmpty() } then { dlg:setIconAsset(asset: iconAsset); }
		dialogLock:lock();
		dialogs:add(item: dlg);
		dialogLock:unlock();
	}

	## Updates the OS window title.
	Function is setTitle(String is nextTitle){
		title: nextTitle;
		if { hasActiveWin } then {
			activeWin:setTitle(title: nextTitle);
		}
	}

	## Requests an interactive OS window move on the active window (for borderless dragging).
	Function is startWindowMove(){
		if { hasActiveWin } then {
			activeWin:startMove();
		}
	}

	## Requests a Layer 1 UI re-render on the secondary UI thread.
	Function is requestUiRedraw(){
		state:markUiDirty();
	}

	## Sets the target UI framerate cap (`0` = monitor refresh rate, falling back to `60` fps).
	Function is setTargetFps(Int is fps){
		targetFps: if({ fps > 0 }, { fps }, { 0 });
		state:setTargetFps(fps: fps);
	}

	## Last measured Layer 1 UI render duration in microseconds.
	Function of Int is lastUiRenderUs(){
		return state:lastUiRenderUs();
	}

	## Last published Layer 1 frame generation.
	Function of Int is lastUiGen(){
		return state:lastUiGen();
	}

	## Registers a custom [ICursor] (SVG, bitmap, or animated) and returns its ID (`>= 100`) for [Node:cursorAt].
	Function of Int is registerCursor(ICursor is cursor){
		return cursors:register(cursor: cursor);
	}

	## Unregisters a previously registered custom cursor [id].
	Function is unregisterCursor(Int is id){
		cursors:unregister(id: id);
	}

	## Hides the mouse cursor over this application window.
	Function is hideCursor(){
		state:setCursorVisible(visible: false);
	}

	## Shows the mouse cursor over this application window.
	Function is showCursor(){
		state:setCursorVisible(visible: true);
	}

	## Sets mouse cursor visibility over this application window.
	Function is setCursorVisible(Boolean is visible){
		state:setCursorVisible(visible: visible);
	}

	## Returns `true` when the mouse cursor is visible.
	Function of Boolean is isCursorVisible(){
		return state:isCursorVisible();
	}

	## Forces [cursorId] across the window (overriding `Node:cursorAt`) until [clearCursorOverride] is called.
	Function is setCursorOverride(Int is cursorId){
		state:setCursorOverride(id: cursorId);
	}

	## Clears any active cursor override, returning to `Node:cursorAt` hit-testing.
	Function is clearCursorOverride(){
		state:clearCursorOverride();
	}

	## Stops the running event/UI loops cleanly.
	Function is stop(){
		state:stop();
	}

	local Function of Boolean is isRunning(){
		return state:isRunning();
	}

	local Function of Boolean is shouldSuppressPinchAxis(InputEvent is ev){
		local Boolean is suppress: false;
		match ev when [
			InputEvent:PointerPinch: local Function(Int is phase, Int is _s, Int is _dx, Int is _dy){
				pinchGestureActive: phase != 2;
			},
			InputEvent:PointerAxis: local Function(Int is _a, Int is _d, Boolean is _p){
				if { pinchGestureActive } then { suppress: true; }
			},
			else: {}
		]
		return suppress;
	}

	local Function is dispatchUiEvent(InputEvent is ev){
		local Boolean is overlayWasOpen: false;
		if { hasRoot } then {
			overlayWasOpen: rootNode:hasOpenOverlay();
			if { !overlayWasOpen } then {
				match ev when [
					InputEvent:PointerButton: local Function(Int is button, Boolean is pressed, Int is x, Int is y){
						if { keyboardNav && pressed && (button == 1 || button == MouseButton:LEFT:value()) } then {
							if { FocusNav:shared:syncClick(root: rootNode, x: x, y: y) } then { requestUiRedraw(); }
						}
					},
					else: {}
				]
			}
		}
		inputConsumed: false;
		onInput(ev);
		if { hasRoot } then {
			match ev when [
				InputEvent:PointerEnter: local Function(Boolean is entered, Int is x, Int is y){
					local Int is curShape: 0;
					if { entered } then {
						curShape: rootNode:cursorOverlayAt(x: x, y: y);
						if { curShape == 0 } then { curShape: rootNode:cursorAt(x: x, y: y); }
					} else {
						local Boolean is _ignored: rootNode:onEvent(ev: InputEvent:PointerMotion(x: -100000, y: -100000));
						requestUiRedraw();
					}
					state:setTargetCursor(shape: curShape, force: true);
				},
				InputEvent:PointerMotion: local Function(Int is x, Int is y){
					local Int is curShape: rootNode:cursorOverlayAt(x: x, y: y);
					if { curShape == 0 } then { curShape: rootNode:cursorAt(x: x, y: y); }
					state:setTargetCursor(shape: curShape);
				},
				InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
					if { !inputConsumed && keyboardNav && pressed && key == KeyCode:TAB } then {
						if { FocusNav:shared:stepTab(root: rootNode, reverse: KeyMod:hasShift(mods: mods)) } then {
							requestUiRedraw();
						}
					}
					local Boolean is hasMenu: activeMenuBarSlot:length() > 0;
					local Boolean is menuAlreadyHandled: if({ pressed && hasMenu }, { activeMenuBarSlot:get(index: 0):consumeHandledInOnEvent() }, { false });
					if { !inputConsumed && !menuAlreadyHandled && keyboardNav && pressed && hasMenu &&
						(KeyMod:hasCtrl(mods: mods) || KeyMod:hasAlt(mods: mods) || KeyMod:hasSuper(mods: mods)) } then {
						if { activeMenuBarSlot:get(index: 0):handleShortcut(key: key, mods: mods) } then {
							requestUiRedraw();
						}
					}
				},
				else: local Function(){
					local Int is _noop: 0;
				}
			]
		}
	}

	local Function of Int is effectiveCapFps(){
		local Int is capFps: state:getTargetFps();
		if { capFps > 0 } then { return capFps; }
		local Int is det: detectedRefreshFps:get();
		return if({ det > 0 }, { det }, { 60 });
	}

	local Function is syncDetectedRefreshFps(SuitWindow is win){
		local Int is hz: win:screenRefreshRateHz();
		if { hz >= 30 && hz <= 240 } then {
			detectedRefreshFps:set(value: hz);
			Node:displayRefreshFps:set(value: hz);
		}
	}

	local Function is uiWorkerLoop(){
		local Array of InputEvent is batch: Array();
		local Int is lastIdleAnimMs: Time:monotonicMs();
		local Boolean is wasAnimating: false;
		while { isRunning() } {
			batch:clear();
			inputQueue:drain(out: batch);
			local Boolean is hadInput: batch:length() > 0;
			local Int is i: 0;
			while { i < batch:length() } {
				local InputEvent is ev: batch:get(index: i, default: InputEvent:None);
				if { !shouldSuppressPinchAxis(ev: ev) } then {
					dispatchUiEvent(ev: ev);
				}
				i: i + 1;
			}

			local Boolean is svgReady: SvgRenderer:shared:drainCompleted();
			local Boolean is patchReady: PatchWorkerPool:shared:drainCompleted();
			local Boolean is dirty: state:consumeUiDirty() || hadInput || svgReady || patchReady;
			local Int is w: 0;
			local Int is h: 0;
			local Float is sc: 1.0;
			state:withViewport(action: local Function(Int is vw, Int is vh, Float is vsc){
				w: vw;
				h: vh;
				sc: vsc;
			});

			if { dirty && w > 0 && h > 0 } then {
				if { hasRoot && sc != appliedScale } then {
					appliedScale: sc;
					rootNode:setScale(scale: Scale(factor: sc));
				}
				local Int is t0: Time:monotonicUs();
				local SuitCanvas is back: compositor:uiLayer:acquireBack(width: w, height: h);
				onRenderUi(back, w, h, sc);
				local Int is gen: compositor:uiLayer:publish(x: 0, y: 0);
				local Int is elapsedUs: Time:monotonicUs() - t0;
				local Boolean is animating: false;
				if { hasRoot } then {
					animating: rootNode:stepAnimations(nowMs: Time:monotonicMs());
				}
				local Boolean is needNextFrame: animating || wasAnimating;
				wasAnimating: animating;
				state:recordUiFrame(elapsedUs: elapsedUs, gen: gen, animating: needNextFrame);
				local Int is capFps: effectiveCapFps();
				if { animating && capFps > 0 } then {
					local Int is sleepUs: (1000000 / capFps) - elapsedUs;
					if { sleepUs > 500 } then { Time:sleepUs(us: sleepUs); }
				}
			} else {
				local Int is nowMs: Time:monotonicMs();
				if { hasRoot && nowMs - lastIdleAnimMs >= 16 } then {
					lastIdleAnimMs: nowMs;
					local Boolean is stepActive: rootNode:stepAnimations(nowMs: nowMs);
					if { stepActive || wasAnimating } then {
						wasAnimating: stepActive;
						state:markUiDirty();
					}
				}
				Time:sleepMs(ms: 8);
			}
		}
	}

	## Writes [text] to the OS clipboard, marshalling to the window thread when called from the UI thread.
	Function is setClipboard(String is text){
		if { hasActiveWin && Thread:currentId() == windowThreadId } then {
			activeWin:setClipboard(text: text);
			return;
		}
		clipboard:enqueueWrite(text: text);
	}

	## Returns the current OS clipboard text from the window thread without locking.
	Function of String is getClipboard(){
		if { !isRunning() || !hasActiveWin } then { return ''; }
		if { Thread:currentId() == windowThreadId } then {
			return activeWin:getClipboard();
		}
		local SuitApp is selfRef: :;
		return clipboard:requestRead(isRunning: local Function of Boolean(){
			return selfRef:isRunning() && selfRef:hasActiveWin;
		});
	}

	## Executes run with [durationMs].
	local Function is configureInitialWindow(SuitWindow is win){
		if { interceptClose } then { win:setInterceptClose(enabled: true); }
		if { screenWidthRatio > 0.0 || screenHeightRatio > 0.0 } then {
			local Int is sw: win:screenWidth();
			local Int is sh: win:screenHeight();
			local Int is rw: if({ screenWidthRatio > 0.0 && sw > 0 }, { ((sw as Float) * screenWidthRatio) as Int }, { win:width() });
			local Int is rh: if({ screenHeightRatio > 0.0 && sh > 0 }, { ((sh as Float) * screenHeightRatio) as Int }, { win:height() });
			if { minWidth > 0 && rw < minWidth } then { rw: minWidth; }
			if { minHeight > 0 && rh < minHeight } then { rh: minHeight; }
			local Int is dw: rw - win:width();
			local Int is dh: rh - win:height();
			if { dw < 0 } then { dw: -dw; }
			if { dh < 0 } then { dh: -dh; }
			if { dw > 8 || dh > 8 } then {
				win:setSize(width: rw, height: rh);
			}
		}
		if { centerOnOpen } then { win:center(); }
		if { minWidth > 0 || minHeight > 0 } then {
			win:setMinSize(minW: minWidth, minH: minHeight);
		}
		win:setIconAsset(asset: iconAsset);
	}

	local Function is pumpEventsAndDialogs(SuitWindow is win, Int is nowMs){
		KeyMod:shared:setCurrentMods(mods: win:mods());
		local Boolean is polling: true;
		local Int is drained: 0;
		while { polling && drained < 512 } {
			local InputEvent is ev: win:pollEvent();
			if { ev:ordinal() == 0 } then {
				polling: false;
			} else {
				inputQueue:push(ev: ev);
				drained: drained + 1;
			}
		}
		if { activeMenuBarSlot:length() > 0 && win:supportsOsMenuBar() } then {
			local ISuitMenuBar is menuBar: activeMenuBarSlot:get(index: 0);
			local Int is actUid: win:pollMenuAction();
			while { actUid > 0 } {
				if { menuBar:handleOsMenuAction(uid: actUid) } then { requestUiRedraw(); }
				actUid: win:pollMenuAction();
			}
			menuBar:syncOsMenuStates(win: win, appTitle: title);
		}
		local Boolean is applyDlgTheme: false;
		local Theme is nextDlgTheme: ();
		local [ISuitDialog] is dlgSnap: [];
		dialogLock:lock();
		if { hasPendingDialogTheme } then {
			applyDlgTheme: true;
			nextDlgTheme: pendingDialogTheme;
			hasPendingDialogTheme: false;
		}
		times dialogs:length() { (Int is si)
			dlgSnap:push(item: dialogs:get(index: si));
		}
		dialogLock:unlock();
		local Float is curWinSc: win:scaleFactor();
		times dlgSnap:length() { (Int is di)
			local ISuitDialog is dlg: dlgSnap:get(index: di);
			if { applyDlgTheme } then { dlg:applyTheme(theme: nextDlgTheme); }
			dlg:syncScaleIfOpening(scaleFactor: curWinSc);
			local Boolean is _ticked: dlg:tick(nowMs: nowMs);
			local Boolean is _polled: dlg:poll();
		}
		if { applyDlgTheme } then {
			secondaryLock:lock();
			Defer:push(action: { secondaryLock:unlock(); });
			secondaryWindows:each(action: local Function(SuitSecondaryWindow is sec){
				sec:applyTheme(theme: nextDlgTheme);
			});
			pendingOpenSecondary:each(action: local Function(SuitSecondaryWindow is sec){
				sec:applyTheme(theme: nextDlgTheme);
			});
		}
		clipboard:pumpOnWindowThread(win: win);
	}

	local Function of Int is renderAppFrame(
		SuitWindow is win,
		SuitCanvas is presentCanvas,
		Int is nowMs,
		Int is lastFrameUs,
		Float is smoothFps,
		Int is lastAppliedCursor
	){
		local Int is curW: win:width();
		local Int is curH: win:height();
		local Float is curSc: win:scaleFactor();
		local Int is wantCur: state:getTargetCursor();
		local Boolean is forceCur: state:consumeCursorDirty();
		if { state:updateViewport(width: curW, height: curH, scale: curSc) } then {
			scaleFactor: curSc;
		}
		local Boolean is curVis: state:isCursorVisible();
		local Boolean is softActive: false;
		local Int is softAddr: 0;
		local Int is softW: 0;
		local Int is softH: 0;
		local Int is softHotX: 0;
		local Int is softHotY: 0;
		local Boolean is softDirty: false;
		if { !curVis } then {
			if { lastAppliedCursor != CursorKind:HIDDEN:value() || forceCur } then {
				win:setCursor(kind: CursorKind:HIDDEN:value());
			}
			lastAppliedSoft: false;
		} else if { wantCur >= 100 } then {
			local [Int] is curMeta: [];
			if { cursors:resolve(id: wantCur, scale: curSc, nowMs: nowMs, forceStep: false, outMeta: curMeta) && curMeta:length() >= 8 } then {
				local Boolean is isSoft: curMeta:get(index: 0, default: 0) != 0;
				local Int is hx: curMeta:get(index: 1, default: 0);
				local Int is hy: curMeta:get(index: 2, default: 0);
				local Boolean is frameDirty: curMeta:get(index: 3, default: 0) != 0;
				local Int is cAddr: curMeta:get(index: 5, default: 0);
				local Int is cw: curMeta:get(index: 6, default: 0);
				local Int is ch: curMeta:get(index: 7, default: 0);
				if { isSoft } then {
					if { !lastAppliedSoft || lastAppliedCursor != CursorKind:HIDDEN:value() || forceCur } then {
						win:setCursor(kind: CursorKind:HIDDEN:value());
					}
					lastAppliedSoft: true;
					softActive: true;
					softAddr: cAddr;
					softW: cw;
					softH: ch;
					softHotX: hx;
					softHotY: hy;
					softDirty: frameDirty || lastSoftCurId != wantCur;
				} else {
					lastAppliedSoft: false;
					if { wantCur != lastAppliedCursor || forceCur || frameDirty } then {
						win:setCustomCursorRaw(pixelsAddr: cAddr, width: cw, height: ch, hotX: hx, hotY: hy);
					}
				}
			} else if { wantCur != lastAppliedCursor || forceCur } then {
				lastAppliedSoft: false;
				win:setCursor(kind: CursorKind:DEFAULT:value());
			}
		} else if { wantCur != lastAppliedCursor || forceCur } then {
			lastAppliedSoft: false;
			win:setCursor(kind: wantCur);
		} else {
			lastAppliedSoft: false;
		}
		if { curW <= 0 || curH <= 0 } then { return lastFrameUs; }
		presentCanvas:resize(width: curW, height: curH);
		if { hasVulkan } then {
			compositor:vulkanLayer:visible: true;
			onRenderVulkan(compositor:vulkanLayer, curW, curH, nowMs);
		} else {
			if { compositor:vulkanLayer:hasBuffers() } then { compositor:vulkanLayer:dispose(); }
		}
		local Int is nowUs: Time:monotonicUs();
		local Int is dtUs: nowUs - lastFrameUs;
		if { hasOverlay } then {
			compositor:overlayLayer:visible: true;
			local SuitCanvas is ovBack: compositor:overlayLayer:acquireBack(width: 0, height: 0);
			onRenderOverlay(ovBack, curW, curH, smoothFps, dtUs);
			compositor:overlayLayer:publish();
		} else {
			if { compositor:overlayLayer:hasBuffers() } then { compositor:overlayLayer:dispose(); }
		}
		local Int is ptrX: win:pointerX();
		local Int is ptrY: win:pointerY();
		local Boolean is softMoved: softActive && (ptrX != lastSoftCurX || ptrY != lastSoftCurY || softDirty);
		local Boolean is needComposite: softActive && (softMoved || lastSoftCurId != -1);
		if { compositor:composite(target: presentCanvas, force: needComposite) || softMoved } then {
			if { softActive && softAddr != 0 && softW > 0 && softH > 0 } then {
				local PixelCanvas is wrapPx: (width: 0, height: 0);
				wrapPx:width: presentCanvas:width;
				wrapPx:height: presentCanvas:height;
				wrapPx:pixelsPtr: presentCanvas:pixelsAddr();
				local DrawContext is curCtx: (canvas: wrapPx);
				curCtx:blitArgb(dstX: ptrX - softHotX, dstY: ptrY - softHotY, srcAddr: softAddr, srcW: softW, srcH: softH);
				wrapPx:pixelsPtr: 0;
				lastSoftCurX: ptrX;
				lastSoftCurY: ptrY;
				lastSoftCurId: wantCur;
			} else {
				lastSoftCurId: -1;
			}
			win:present(canvas: presentCanvas);
		}
		return nowUs;
	}

	local Function is runWithWorkers(Function() is mainLoop){
		local >>SuitApp<< is appQ: ();
		appQ:push(item: :);
		local SvgRenderer is svgShared: SvgRenderer:shared;
		local >>SvgRenderer<< is svgQ: ();
		svgQ:push(item: svgShared);
		local PatchWorkerPool is patchShared: PatchWorkerPool:shared;
		local SuitApp is selfRef: :;
		patchShared:setOnResultReady(cb: local Function(){
			selfRef:requestUiRedraw();
		});
		local >>PatchWorkerPool<< is patchQ: ();
		local Int is pWorkers: if({ patchWorkers < 1 }, { 1 }, { patchWorkers });
		times pWorkers { (Int is _i) patchQ:push(item: patchShared); }
		ThreadScope:open(onError: local Function of Boolean(Any is e){ return false; }, body: local Function(ThreadScope is scope){
			svgShared:enableAsync(enabled: true);
			patchShared:enableAsync(enabled: true);
			local Task of Void is svgTask: scope:spawn(task: local Function(){
				svgQ:pop(default: SvgRenderer()):workerLoop();
			});
			local [Task of Void] is patchTasks: [];
			times pWorkers { (Int is _i)
				patchTasks:push(item: scope:spawn(task: local Function(){
					patchQ:pop(default: PatchWorkerPool()):workerLoop();
				}));
			}
			local Task of Void is uiTask: scope:spawn(task: local Function(){
				appQ:pop(default: SuitApp()):uiWorkerLoop();
			});

			mainLoop();

			stop();
			uiTask:await();
			teardownActiveView();
			if { hasRoot } then {
				rootNode:dispose();
				hasRoot: false;
			}
			svgShared:stopWorker();
			svgTask:await();
			svgShared:enableAsync(enabled: false);
			patchShared:stopWorkers(workerCount: pWorkers);
			times patchTasks:length() { (Int is pi)
				patchTasks:get(index: pi):await();
			}
			patchShared:setOnResultReady(cb: local Function(){});
			patchShared:enableAsync(enabled: false);
		});
	}

	## Runs the full windowed loop: main thread handles OS events + composition/present,
	## secondary UI thread handles [InputQueue] + Layer 1 rendering.
	Function is run(Int is durationMs: 0){
		local Int is openW: if({ screenWidthRatio > 0.0 }, { -((screenWidthRatio * 1000.0) as Int) }, { width });
		local Int is openH: if({ screenHeightRatio > 0.0 }, { -((screenHeightRatio * 1000.0) as Int) }, { height });
		local SuitWindow is win: (
			title: title,
			width: openW,
			height: openH,
			decorated: decorated,
			useVulkan: useVulkan
		);
		if { !win:open() } then { return; }
		windowThreadId: Thread:currentId();
		activeWin: win;
		hasActiveWin: true;
		bindClipboard();
		configureInitialWindow(win: win);
		syncDetectedRefreshFps(win: win);

		if { activeMenuBarSlot:length() > 0 && win:supportsOsMenuBar() } then {
			activeMenuBarSlot:get(index: 0):syncToOsMenuBar(win: win, appTitle: title);
		}

		local Int is initW: win:width();
		local Int is initH: win:height();
		local Float is initSc: win:scaleFactor();
		scaleFactor: initSc;
		state:beginRun(width: initW, height: initH, scale: initSc);

		local SuitCanvas is presentCanvas: (width: initW, height: initH);
		if { transparent } then {
			presentCanvas:clear(color: 0);
		} else {
			presentCanvas:clear(color: (255 << 24) | (24 << 16) | (24 << 8) | 28);
		}
		win:present(canvas: presentCanvas);

		local Int is startMs: Time:monotonicMs();
		local Int is lastFrameUs: Time:monotonicUs();
		local Float is smoothFps: 60.0;
		local Int is lastAppliedCursor: 0;

		runWithWorkers(mainLoop: local Function(){
			while { isRunning() && win:isOpen() } {
				local Int is nowMs: Time:monotonicMs();
				if { durationMs > 0 && (nowMs - startMs) >= durationMs } then {
					stop();
				} else {
					if { !win:pollTimeout(timeoutMs: 8) } then {
						stop();
					} else {
						if { win:consumeCloseRequested() } then {
							local Function of Boolean is closeCb: onCloseRequest;
							if { closeCb() } then { stop(); }
						} else {
							pumpEventsAndDialogs(win: win, nowMs: nowMs);
							pumpSecondaryWindows();
							syncDetectedRefreshFps(win: win);

							local Int is capFps: effectiveCapFps();
							local Int is minFrameUs: if({ capFps > 0 }, { 1000000 / capFps }, { 16667 });
							local Int is preNowUs: Time:monotonicUs();
							if { preNowUs - lastFrameUs >= minFrameUs } then {
								local Int is nextFrameUs: renderAppFrame(
									win: win,
									presentCanvas: presentCanvas,
									nowMs: nowMs,
									lastFrameUs: lastFrameUs,
									smoothFps: smoothFps,
									lastAppliedCursor: lastAppliedCursor
								);
								local Int is dtUs: nextFrameUs - lastFrameUs;
								lastFrameUs: nextFrameUs;
								if { dtUs > 0 } then {
									local Float is instFps: 1000000.0 / (dtUs as Float);
									smoothFps: (smoothFps * 0.9) + (instFps * 0.1);
								}
								if { !state:isCursorVisible() || lastAppliedSoft } then {
									lastAppliedCursor: CursorKind:HIDDEN:value();
								} else {
									lastAppliedCursor: state:getTargetCursor();
								}
							}
						}
					}
				}
			}
		});

		local Int is siEnd: 0;
		while { siEnd < secondaryWindows:length() } {
			secondaryWindows:get(index: siEnd):close();
			siEnd: siEnd + 1;
		}
		secondaryWindows:clear();
		local Int is diEnd: 0;
		while { diEnd < dialogs:length() } {
			dialogs:get(index: diEnd):dispose();
			diEnd: diEnd + 1;
		}
		presentCanvas:dispose();
		compositor:dispose();
		hasActiveWin: false;
		windowThreadId: 0;
		unbindClipboard();
		win:close();
		win:destroy();
		teardownActiveView();
	}

	## Headless multi-threaded execution for CI/unit tests: exercises [InputQueue], UI thread,
	## optional Layer 2/3 hooks, and [LayerCompositor] without requiring a window server.
	Function of Int is runHeadless(Int is durationMs: 80){
		local Int is hw: if({ width > 0 }, { width }, { 800 });
		local Int is hh: if({ height > 0 }, { height }, { 600 });
		state:beginRun(width: hw, height: hh, scale: scaleFactor);

		local SuitCanvas is presentCanvas: (width: hw, height: hh);
		local Int is composites: 0;
		local Int is startMs: Time:monotonicMs();

		local Int is maxWaitMs: if({ durationMs > 0 }, { if({ durationMs < 5000 }, { 5000 }, { durationMs }) }, { 0 });
		runWithWorkers(mainLoop: local Function(){
			while { isRunning() } {
				local Int is nowMs: Time:monotonicMs();
				local Int is elapsedMs: nowMs - startMs;
				local Boolean is uiReady: compositor:uiLayer:hasBuffers();
				if { elapsedMs >= durationMs && ((composites > 0 && uiReady) || elapsedMs >= maxWaitMs) } then {
					stop();
				} else {
					if { hasVulkan } then {
						compositor:vulkanLayer:visible: true;
						onRenderVulkan(compositor:vulkanLayer, hw, hh, nowMs);
					}
					if { hasOverlay } then {
						compositor:overlayLayer:visible: true;
						local SuitCanvas is ovBack: compositor:overlayLayer:acquireBack(width: 160, height: 40);
						onRenderOverlay(ovBack, hw, hh, 60.0, 16667);
						compositor:overlayLayer:publish(x: 16, y: 16);
					}
					if { compositor:composite(target: presentCanvas) } then {
						composites: composites + 1;
					}
					Time:sleepMs(ms: 4);
				}
			}
		});

		presentCanvas:dispose();
		teardownActiveView();
		return composites;
	}
}
