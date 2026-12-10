#! Package base:suit
#! Multi-threaded 3-layer application runner:
#! - Main thread: OS event polling/forwarding, Layer 2/3 coordination, final composition & present.
#! - Secondary UI thread: drains [InputQueue], renders Layer 1 2D UI, and publishes double-buffered frames.

Class is SuitApp{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'sys', [Bundle, SpinLock, Window]],
		['base', 'sys', as Thread()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'struct', Array],
		['base', 'fabric', DrawContext],
		['base', 'fabric', 'svg', [SvgAsset, SvgRenderer, SvgBitmap]],
		['base', 'suit', [SuitWindow, SuitCanvas, SuitClipboard, InputEvent, KeyCode, KeyMod, Theme, SuitView]],
		['base', 'suit', [FocusNav, InputQueue, LayerBuffer, LayerCompositor]],
		['base', 'suit', 'layout', [Node, Rect, Constraints, Scale]],
		['base', 'scrap', [MenuBar, Dialog]]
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
	Boolean is useVulkan: false;
	String is iconSvg: '';
	SvgAsset is iconAsset: ();
	Int is targetFps: 0;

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

	local SpinLock is stateLock: ();
	local >>String<< is clipWriteCh: ();
	local >>Boolean<< is clipReqCh: ();
	local >>String<< is clipRespCh: ();
	local Boolean is running: false;
	local Boolean is uiDirty: true;
	local Int is targetW: 1024;
	local Int is targetH: 680;
	local Float is targetScale: 1.0;
	local Node is rootNode: ();
	local Boolean is hasRoot: false;
	local Theme is activeTheme: ();
	local Boolean is hasTheme: false;
	local MenuBar is activeMenuBar: ();
	local Boolean is hasMenuBar: false;
	local DrawContext is defaultDrawCtx: (canvas: SuitCanvas:EMPTY);
	local Array of Dialog is dialogs: Array();
	local Float is appliedScale: 0.0;
	local Int is targetCursor: 0;
	local Boolean is cursorDirty: true;
	local Int is uiRenderUs: 0;
	local Int is uiRenderGen: 0;
	local Int is windowThreadId: 0;
	local SuitWindow is activeWin: ();
	local Boolean is hasActiveWin: false;
	local Boolean is inputConsumed: false;
	local [SuitView] is activeViewSlot: [];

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
		Boolean is useVulkan: false,
		String | SvgAsset is iconSvg: '',
		Int is targetFps: 0,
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
		targetW: if({ width > 0 }, { width }, { 800 });
		targetH: if({ height > 0 }, { height }, { 600 });
		:decorated: decorated;
		:useVulkan: useVulkan;
		iconAsset: SvgAsset:from(svg: iconSvg);
		:iconSvg: iconAsset:svgSrc;
		:targetFps: targetFps;
		:interceptClose: interceptClose;
		:onCloseRequest: onCloseRequest;
		Window():setPhysicalDpi(enabled: Bundle():physicalPixelDimensions());
		compositor: LayerCompositor();
		inputQueue: InputQueue();
		stateLock: SpinLock();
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
		return clipWriteCh:pop(default: default);
	}

	## Marks the current input event as consumed by an application-level `onInput` handler
	## so [SuitApp] does not re-dispatch it to [MenuBar] shortcuts.
	Function is markInputHandled(){
		inputConsumed: true;
	}

	## Dispatches [ev] to the attached root [Node] (overlays first) and requests a UI redraw if handled.
	Function of Boolean is dispatchRootInput(InputEvent is ev){
		if { !hasRoot } then { return false; }
		if { rootNode:onOverlayEvent(ev: ev) || rootNode:onEvent(ev: ev) } then {
			inputConsumed: true;
			requestUiRedraw();
			return true;
		}
		return false;
	}

	## Default Layer 1 UI pass: syncs [MenuBar] viewport, paints [Theme] background, measures/arranges/paints root & overlays.
	Function is renderDefaultUi(SuitCanvas is canvas, Int is w, Int is h, Float is scale){
		if { hasMenuBar } then {
			activeMenuBar:viewportW: w;
			activeMenuBar:viewportH: h;
		}
		onBeforeRenderUi(w, h, scale);
		defaultDrawCtx:rebind(canvas: canvas);
		if { hasTheme } then {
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
		view:dialogs():each(action: local Function(Dialog is dlg){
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
		dialogs:each(action: local Function(Dialog is dlg){
			dlg:applyTheme(theme: theme);
		});
		requestUiRedraw();
	}

	## Registers the application [MenuBar] for macOS OS menu bar delegation and global shortcut dispatch.
	Function is setMenuBar(MenuBar is menuBar){
		activeMenuBar: menuBar;
		hasMenuBar: true;
	}

	## Registers a non-blocking secondary [Dialog] to be polled and ticked on the main thread.
	Function is addDialog(Dialog is dlg){
		if { hasTheme } then { dlg:applyTheme(theme: activeTheme); }
		dialogs:add(item: dlg);
	}

	## Requests a Layer 1 UI re-render on the secondary UI thread.
	Function is requestUiRedraw(){
		stateLock:lock();
		uiDirty: true;
		stateLock:unlock();
	}

	## Sets the target UI framerate cap (`0` = unlocked).
	Function is setTargetFps(Int is fps){
		stateLock:lock();
		targetFps: if({ fps > 0 }, { fps }, { 0 });
		stateLock:unlock();
	}

	## Last measured Layer 1 UI render duration in microseconds.
	Function of Int is lastUiRenderUs(){
		stateLock:lock();
		local Int is us: uiRenderUs;
		stateLock:unlock();
		return us;
	}

	## Last published Layer 1 frame generation.
	Function of Int is lastUiGen(){
		stateLock:lock();
		local Int is g: uiRenderGen;
		stateLock:unlock();
		return g;
	}

	## Stops the running event/UI loops cleanly.
	Function is stop(){
		stateLock:lock();
		running: false;
		stateLock:unlock();
	}

	local Function of Boolean is isRunning(){
		stateLock:lock();
		local Boolean is r: running;
		stateLock:unlock();
		return r;
	}

	local Function is uiWorkerLoop(){
		local Array of InputEvent is batch: Array();
		local Int is lastIdleAnimMs: Time:monotonicMs();
		while { isRunning() } {
			batch:clear();
			inputQueue:drain(out: batch);
			local Boolean is hadInput: batch:length() > 0;
			local Int is i: 0;
			while { i < batch:length() } {
				local InputEvent is ev: batch:get(index: i, default: InputEvent:None);
				local Boolean is overlayWasOpen: false;
				if { hasRoot } then {
					overlayWasOpen: rootNode:hasOpenOverlay();
					if { !overlayWasOpen } then {
						match ev when [
							InputEvent:PointerButton: local Function(Int is button, Boolean is pressed, Int is x, Int is y){
								if { keyboardNav && pressed && (button == 1 || button == 272) } then {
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
							}
							stateLock:lock();
							targetCursor: curShape;
							cursorDirty: true;
							stateLock:unlock();
						},
						InputEvent:PointerMotion: local Function(Int is x, Int is y){
							local Int is curShape: rootNode:cursorOverlayAt(x: x, y: y);
							if { curShape == 0 } then { curShape: rootNode:cursorAt(x: x, y: y); }
							stateLock:lock();
							targetCursor: curShape;
							stateLock:unlock();
						},
						InputEvent:Key: local Function(Int is key, Boolean is pressed, Int is mods){
							if { !inputConsumed && keyboardNav && pressed && key == KeyCode:TAB } then {
								if { FocusNav:shared:stepTab(root: rootNode, reverse: KeyMod:hasShift(mods: mods)) } then {
									requestUiRedraw();
								}
							}
							local Boolean is menuAlreadyHandled: if({ pressed && hasMenuBar }, { activeMenuBar:consumeHandledInOnEvent() }, { false });
							if { !inputConsumed && !menuAlreadyHandled && keyboardNav && pressed && hasMenuBar &&
								(KeyMod:hasCtrl(mods: mods) || KeyMod:hasAlt(mods: mods) || KeyMod:hasSuper(mods: mods)) } then {
								if { activeMenuBar:handleShortcut(key: key, mods: mods) } then {
									requestUiRedraw();
								}
							}
						},
						else: local Function(){
							local Int is _noop: 0;
						}
					]
				}
				i: i + 1;
			}

			local Boolean is svgReady: SvgRenderer:shared:drainCompleted();

			stateLock:lock();
			local Boolean is dirty: uiDirty || hadInput || svgReady;
			uiDirty: false;
			local Int is w: targetW;
			local Int is h: targetH;
			local Float is sc: targetScale;
			stateLock:unlock();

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
				stateLock:lock();
				uiRenderUs: elapsedUs;
				uiRenderGen: gen;
				local Int is capFps: targetFps;
				if { animating } then { uiDirty: true; }
				stateLock:unlock();
				if { animating && capFps > 0 } then {
					local Int is sleepUs: (1000000 / capFps) - elapsedUs;
					if { sleepUs > 500 } then { Time:sleepUs(us: sleepUs); }
				}
			} else {
				local Int is nowMs: Time:monotonicMs();
				if { hasRoot && nowMs - lastIdleAnimMs >= 32 } then {
					lastIdleAnimMs: nowMs;
					if { rootNode:stepAnimations(nowMs: nowMs) } then {
						stateLock:lock();
						uiDirty: true;
						stateLock:unlock();
					}
				}
				Time:sleepMs(ms: 8);
			}
		}
	}

	## Runs the full windowed loop: main thread handles OS events + composition/present,
	## secondary UI thread handles [InputQueue] + Layer 1 rendering.
	Function is setClipboard(String is text){
		if { hasActiveWin && Thread:currentId() == windowThreadId } then {
			activeWin:setClipboard(text: text);
			return;
		}
		clipWriteCh:push(item: text);
	}

	## Returns the current OS clipboard text from the window thread without locking.
	Function of String is getClipboard(){
		if { !isRunning() || !hasActiveWin } then { return ''; }
		if { Thread:currentId() == windowThreadId } then {
			return activeWin:getClipboard();
		}
		clipReqCh:push(item: true);
		while { isRunning() && hasActiveWin } {
			local String is got: clipRespCh:pop(default: '__CLIP_NONE__');
			if { got != '__CLIP_NONE__' } then { return got; }
			Time:sleepMs(ms: 1);
		}
		return '';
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
		if { !iconAsset:isEmpty() } then {
			local Float is ws: win:scaleFactor();
			local Int is iconPx: (32.0 * ws) as Int;
			if { iconPx < 32 } then { iconPx: 32; }
			local SvgBitmap is iconBmp: SvgRenderer:shared:rasterizeAsset(asset: iconAsset, widthPx: iconPx, heightPx: iconPx);
			if { iconBmp:argbAddr != 0 } then {
				win:setIcon(pixelsAddr: iconBmp:argbAddr, width: iconBmp:width, height: iconBmp:height);
			}
		}
	}

	local Function is pumpEventsAndDialogs(SuitWindow is win, Int is nowMs){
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
		if { hasMenuBar && win:supportsOsMenuBar() } then {
			local Int is actUid: win:pollMenuAction();
			while { actUid > 0 } {
				if { activeMenuBar:handleOsMenuAction(uid: actUid) } then { requestUiRedraw(); }
				actUid: win:pollMenuAction();
			}
			activeMenuBar:syncOsMenuStates(win: win, appTitle: title);
		}
		local Int is di: 0;
		while { di < dialogs:length() } {
			local Dialog is dlg: dialogs:get(index: di);
			if { !dlg:isShown && dlg:open:current() } then {
				local Float is curWinSc: win:scaleFactor();
				if { curWinSc > 0.0 && curWinSc != dlg:scale:factor } then {
					dlg:setScale(scale: Scale(factor: curWinSc));
				}
			}
			dlg:tick(nowMs: nowMs);
			dlg:poll();
			di: di + 1;
		}
		local String is clipW: pollClipboardWrite(default: '__CLIP_NONE__');
		while { clipW != '__CLIP_NONE__' } {
			win:setClipboard(text: clipW);
			clipW: pollClipboardWrite(default: '__CLIP_NONE__');
		}
		if { clipReqCh:pop(default: false) } then {
			clipRespCh:push(item: win:getClipboard());
		}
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
		stateLock:lock();
		local Int is wantCur: targetCursor;
		local Boolean is forceCur: cursorDirty;
		cursorDirty: false;
		if { curW != targetW || curH != targetH || curSc != targetScale } then {
			targetW: curW;
			targetH: curH;
			targetScale: curSc;
			scaleFactor: curSc;
			uiDirty: true;
		}
		stateLock:unlock();
		if { wantCur != lastAppliedCursor || forceCur } then {
			win:setCursor(kind: wantCur);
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
		if { compositor:composite(target: presentCanvas) } then {
			win:present(canvas: presentCanvas);
		}
		return nowUs;
	}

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

		if { hasMenuBar && win:supportsOsMenuBar() } then {
			activeMenuBar:syncToOsMenuBar(win: win, appTitle: title);
		}

		stateLock:lock();
		targetW: win:width();
		targetH: win:height();
		targetScale: win:scaleFactor();
		scaleFactor: targetScale;
		running: true;
		uiDirty: true;
		stateLock:unlock();

		local SuitCanvas is presentCanvas: (width: targetW, height: targetH);
		presentCanvas:clear(color: (255 << 24) | (24 << 16) | (24 << 8) | 28);
		win:present(canvas: presentCanvas);

		local Int is startMs: Time:monotonicMs();
		local Int is lastFrameUs: Time:monotonicUs();
		local Float is smoothFps: 60.0;
		local Int is lastAppliedCursor: 0;

		local >>SuitApp<< is appQ: ();
		appQ:push(item: :);
		local SvgRenderer is svgShared: SvgRenderer:shared;
		local >>SvgRenderer<< is svgQ: ();
		svgQ:push(item: svgShared);
		ThreadScope:open(onError: local Function of Boolean(Any is e){ return false; }, body: local Function(ThreadScope is scope){
			svgShared:enableAsync(enabled: true);
			local Task of Void is svgTask: scope:spawn(task: local Function(){
				svgQ:pop(default: SvgRenderer()):workerLoop();
			});
			local Task of Void is uiTask: scope:spawn(task: local Function(){
				appQ:pop(default: SuitApp()):uiWorkerLoop();
			});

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

							# Propagate resize and render frame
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
							lastAppliedCursor: targetCursor;
						}
					}
				}
			}

			stop();
			uiTask:await();
			svgShared:stopWorker();
			svgTask:await();
			svgShared:enableAsync(enabled: false);
		});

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
		teardownActiveView();
	}

	## Headless multi-threaded execution for CI/unit tests: exercises [InputQueue], UI thread,
	## optional Layer 2/3 hooks, and [LayerCompositor] without requiring a window server.
	Function of Int is runHeadless(Int is durationMs: 80){
		local Int is hw: if({ width > 0 }, { width }, { 800 });
		local Int is hh: if({ height > 0 }, { height }, { 600 });
		stateLock:lock();
		targetW: hw;
		targetH: hh;
		targetScale: scaleFactor;
		running: true;
		uiDirty: true;
		stateLock:unlock();

		local SuitCanvas is presentCanvas: (width: hw, height: hh);
		local Int is composites: 0;
		local Int is startMs: Time:monotonicMs();

		local >>SuitApp<< is appQ: ();
		appQ:push(item: :);
		local SvgRenderer is svgShared: SvgRenderer:shared;
		local >>SvgRenderer<< is svgQ: ();
		svgQ:push(item: svgShared);
		ThreadScope:open(onError: local Function of Boolean(Any is e){ return false; }, body: local Function(ThreadScope is scope){
			svgShared:enableAsync(enabled: true);
			local Task of Void is svgTask: scope:spawn(task: local Function(){
				svgQ:pop(default: SvgRenderer()):workerLoop();
			});
			local Task of Void is uiTask: scope:spawn(task: local Function(){
				appQ:pop(default: SuitApp()):uiWorkerLoop();
			});

			while { isRunning() } {
				local Int is nowMs: Time:monotonicMs();
				if { (nowMs - startMs) >= durationMs } then {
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

			stop();
			uiTask:await();
			svgShared:stopWorker();
			svgTask:await();
			svgShared:enableAsync(enabled: false);
		});

		presentCanvas:dispose();
		teardownActiveView();
		return composites;
	}
}
