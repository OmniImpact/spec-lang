#! specunit: suite

Class of SpecUnitTest is TestSuitLayers{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'suit', [
			SuitCanvas, InputEvent, InputQueue, LayerBuffer, LayerCompositor,
			SuitApp, SuitAppState, SuitClipboardBridge, FocusNav, Theme
		]],
		['base', 'suit', 'layout', [Node, Rect]]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'layout'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testInputQueueFifoAndDrain(){
		local InputQueue is q: ();
		q:push(ev: InputEvent:PointerMotion(x: 10, y: 20));
		q:push(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 30, y: 40));
		Assert:areEqualInt(2, q:length());

		local Array of InputEvent is out: Array();
		q:drain(out: out);
		Assert:areEqualInt(2, out:length());
		Assert:areEqualInt(0, q:length());
	}

	Function is testLayerBufferSwapAndThreeLayerComposition(){
		local LayerCompositor is comp: ();
		local SuitCanvas is target: (width: 20, height: 20);
		target:clear(color: 0);

		# Layer 1: solid blue (0xFF0000FF)
		local SuitCanvas is uiBack: comp:uiLayer:acquireBack(width: 20, height: 20);
		uiBack:clear(color: (255 << 24) | 255);
		Assert:areEqualInt(1, comp:uiLayer:publish(x: 0, y: 0));

		# Layer 2: solid green (0xFF00FF00) at (4, 4) size 10x10
		comp:vulkanLayer:visible: true;
		local SuitCanvas is vkBack: comp:vulkanLayer:acquireBack(width: 10, height: 10);
		vkBack:clear(color: (255 << 24) | (255 << 8));
		comp:vulkanLayer:publish(x: 4, y: 4);

		# Layer 3: red pixel (0xFFFF0000) at (6, 6) over Layer 2, transparent elsewhere
		comp:overlayLayer:visible: true;
		local SuitCanvas is ovBack: comp:overlayLayer:acquireBack(width: 4, height: 4);
		ovBack:clear(color: 0);
		ovBack:setPixel(x: 0, y: 0, color: (255 << 24) | (255 << 16));
		comp:overlayLayer:publish(x: 6, y: 6);

		Assert:isTrue(comp:composite(target: target));
		# Second composite with no changes should short-circuit
		Assert:isFalse(comp:composite(target: target));

		local Int is px: target:pixelsAddr();
		# (1, 1) -> Layer 1 blue
		Assert:areEqualInt((255 << 24) | 255, Mem:loadI32(ptr: px, byteOffset: (1 * 20 + 1) * 4));
		# (5, 5) -> Layer 2 green (Layer 3 transparent at (5,5) since ov is at (6,6))
		Assert:areEqualInt((255 << 24) | (255 << 8), Mem:loadI32(ptr: px, byteOffset: (5 * 20 + 5) * 4));
		# (6, 6) -> Layer 3 red over Layer 2
		Assert:areEqualInt((255 << 24) | (255 << 16), Mem:loadI32(ptr: px, byteOffset: (6 * 20 + 6) * 4));
		# (7, 7) -> Layer 3 alpha=0 preserves Layer 2 green
		Assert:areEqualInt((255 << 24) | (255 << 8), Mem:loadI32(ptr: px, byteOffset: (7 * 20 + 7) * 4));

		target:dispose();
		comp:dispose();
	}

	Function is testVulkanLayerReacquireAfterDispose(){
		local LayerCompositor is comp: ();
		local SuitCanvas is target: (width: 100, height: 80);
		target:clear(color: 0);

		# Simulate starting on a non-Vulkan route where vulkanLayer is disposed on frame 1
		comp:vulkanLayer:dispose();
		Assert:isFalse(comp:vulkanLayer:hasBuffers());

		# Switch to Vulkan route: acquireBack + DrawContext:rebind + publish + composite
		comp:vulkanLayer:visible: true;
		local SuitCanvas is back: comp:vulkanLayer:acquireBack(width: 60, height: 40);
		back:clear(color: (255 << 24) | (18 << 16) | (22 << 8) | 32);
		comp:vulkanLayer:publish(x: 10, y: 20);
		Assert:isTrue(comp:composite(target: target));
		local Int is px: target:pixelsAddr();
		Assert:areEqualInt((255 << 24) | (18 << 16) | (22 << 8) | 32, Mem:loadI32(ptr: px, byteOffset: (25 * 100 + 15) * 4));

		target:dispose();
		comp:dispose();
	}

	Function is testSuitAppHeadlessMultiThreadLoop(){
		local SuitApp is app: (width: 120, height: 80);
		app:hasVulkan: true;
		app:hasOverlay: true;
		local Int is uiCount: 0;
		local Int is vkCount: 0;
		local Int is ovCount: 0;
		app:onRenderUi: local Function(SuitCanvas is c, Int is w, Int is h, Float is s){
			c:clear(color: (255 << 24) | (30 << 16) | (30 << 8) | 30);
			uiCount: uiCount + 1;
		};
		app:onRenderVulkan: local Function(LayerBuffer is layer, Int is w, Int is h, Int is nowMs){
			local SuitCanvas is b: layer:acquireBack(width: 40, height: 40);
			b:clear(color: (255 << 24) | (18 << 16) | (22 << 8) | 32);
			layer:publish(x: 10, y: 10);
			vkCount: vkCount + 1;
		};
		app:onRenderOverlay: local Function(SuitCanvas is c, Int is w, Int is h, Float is fps, Int is dt){
			c:clear(color: (200 << 24) | (255 << 8));
			ovCount: ovCount + 1;
		};
		local Int is composites: app:runHeadless(durationMs: 250);
		Assert:isTrue(uiCount >= 1);
		Assert:isTrue(vkCount >= 1);
		Assert:isTrue(ovCount >= 1);
		Assert:isTrue(composites >= 1);
		app:compositor:dispose();
	}

	Function is testInputQueueCoalescesMotionAndAxis(){
		local InputQueue is q: ();
		q:push(ev: InputEvent:PointerMotion(x: 1, y: 2));
		q:push(ev: InputEvent:PointerMotion(x: 10, y: 20));
		Assert:areEqualInt(1, q:length());

		q:push(ev: InputEvent:PointerAxis(axis: 0, delta: 3, precise: true));
		q:push(ev: InputEvent:PointerAxis(axis: 1, delta: 5, precise: true));
		q:push(ev: InputEvent:PointerAxis(axis: 0, delta: 4, precise: true));
		Assert:areEqualInt(3, q:length());

		local Array of InputEvent is out: Array();
		q:drain(out: out);
		Assert:areEqualInt(3, out:length());
		local Int is mx: 0;
		local Int is my: 0;
		match out:get(index: 0, default: InputEvent:None) when [
			InputEvent:PointerMotion: local Function(Int is x, Int is y){
				mx: x;
				my: y;
			},
			else: {}
		]
		Assert:areEqualInt(10, mx);
		Assert:areEqualInt(20, my);

		local Int is axis0Delta: 0;
		match out:get(index: 1, default: InputEvent:None) when [
			InputEvent:PointerAxis: local Function(Int is _a, Int is d, Boolean is _p){
				axis0Delta: d;
			},
			else: {}
		]
		Assert:areEqualInt(7, axis0Delta);
	}

	Function is testSuitAppStateAtomicsAndViewport(){
		local SuitAppState is st: (width: 640, height: 480, scale: 1.5, targetFps: 60);
		Assert:isFalse(st:isRunning());
		Assert:areEqualInt(60, st:getTargetFps());

		st:beginRun(width: 800, height: 600, scale: 2.0);
		Assert:isTrue(st:isRunning());
		Assert:isTrue(st:consumeUiDirty());
		Assert:isFalse(st:consumeUiDirty());

		Assert:isFalse(st:updateViewport(width: 800, height: 600, scale: 2.0));
		Assert:isTrue(st:updateViewport(width: 1024, height: 768, scale: 2.0));
		Assert:isTrue(st:consumeUiDirty());

		local Int is snapW: 0;
		local Int is snapH: 0;
		local Float is snapSc: 0.0;
		st:withViewport(action: local Function(Int is w, Int is h, Float is sc){
			snapW: w;
			snapH: h;
			snapSc: sc;
		});
		Assert:areEqualInt(1024, snapW);
		Assert:areEqualInt(768, snapH);
		Assert:isTrue(snapSc == 2.0);

		st:setTargetCursor(shape: 3, force: true);
		Assert:areEqualInt(3, st:getTargetCursor());
		Assert:isTrue(st:consumeCursorDirty());
		Assert:isFalse(st:consumeCursorDirty());

		st:recordUiFrame(elapsedUs: 1234, gen: 9, animating: true);
		Assert:areEqualInt(1234, st:lastUiRenderUs());
		Assert:areEqualInt(9, st:lastUiGen());
		Assert:isTrue(st:consumeUiDirty());

		st:stop();
		Assert:isFalse(st:isRunning());
	}

	Function is testSuitClipboardBridgeQueue(){
		local SuitClipboardBridge is br: ();
		Assert:areEqualString('EMPTY', br:pollWrite(default: 'EMPTY'));

		# Empty string write must be distinguishable from an empty queue
		br:enqueueWrite(text: '');
		br:enqueueWrite(text: 'hello');
		Assert:areEqualString('', br:pollWrite(default: 'EMPTY'));
		Assert:areEqualString('hello', br:pollWrite(default: 'EMPTY'));
		Assert:areEqualString('EMPTY', br:pollWrite(default: 'EMPTY'));
	}

	Function is testSuitAppInterfaceHooksWithoutScrap(){
		local MockSuitMenuBar is menu: ();
		local MockSuitDialog is dlg: ();
		local SuitApp is app: (width: 320, height: 200);
		app:setMenuBar(menuBar: menu);
		app:addDialog(dlg: dlg);
		app:setTheme(theme: Theme());
		Assert:areEqualInt(1, dlg:themeCount);

		local SuitCanvas is c: (width: 320, height: 200);
		app:renderDefaultUi(canvas: c, w: 320, h: 200, scale: 1.0);
		Assert:areEqualInt(320, menu:lastW);
		Assert:areEqualInt(200, menu:lastH);
		c:dispose();
		app:compositor:dispose();
	}

	Function is testNodeSinglePassInvalidateAndClippedVisibility(){
		local Node is root: ();
		local Node is mid: ();
		local Node is leaf: ();
		root:bounds: Rect(x: 0, y: 0, width: 100, height: 100);
		mid:bounds: Rect(x: 10, y: 10, width: 40, height: 40);
		leaf:bounds: Rect(x: 10, y: 10, width: 80, height: 80);
		mid:setParent(parent: root);
		leaf:setParent(parent: mid);

		root:layoutDirty: false;
		mid:layoutDirty: false;
		leaf:layoutDirty: false;
		local Int is invCalls: 0;
		root:setOnInvalidate(fn: { invCalls: invCalls + 1; });

		leaf:invalidate();
		Assert:isTrue(leaf:layoutDirty);
		Assert:isTrue(mid:layoutDirty);
		Assert:isTrue(root:layoutDirty);
		Assert:areEqualInt(1, invCalls);

		# Point (25, 25) is inside mid (10..50); point (70, 25) is clipped by mid
		Assert:isTrue(leaf:isPointClippedVisible(x: 25, y: 25));
		Assert:isFalse(leaf:isPointClippedVisible(x: 70, y: 25));
	}

	Function is testNodeOnEventClipsPressButAllowsReleaseAndMotion(){
		local Node is clipParent: ();
		clipParent:bounds: Rect(x: 0, y: 0, width: 50, height: 50);
		clipParent:clipChildren: true;
		local RecordingNode is child: ();
		child:bounds: Rect(x: 0, y: 0, width: 100, height: 50);
		clipParent:children:add(item: child);
		child:setParent(parent: clipParent);

		# Press outside clipParent (x=75) is blocked
		Assert:isFalse(clipParent:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 75, y: 10)));
		Assert:areEqualInt(0, child:pressCount);

		# Press inside clipParent (x=25) succeeds
		Assert:isTrue(clipParent:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: true, x: 25, y: 10)));
		Assert:areEqualInt(1, child:pressCount);

		# Motion and release outside clipParent still propagate for active drags
		Assert:isTrue(clipParent:onEvent(ev: InputEvent:PointerMotion(x: 80, y: 10)));
		Assert:isTrue(clipParent:onEvent(ev: InputEvent:PointerButton(button: 1, pressed: false, x: 80, y: 10)));
		Assert:areEqualInt(1, child:motionCount);
		Assert:areEqualInt(1, child:releaseCount);
	}

	Function is testFocusNavTopmostClickAndOverlayTabGuard(){
		local Node is root: ();
		root:bounds: Rect(x: 0, y: 0, width: 200, height: 200);
		local FocusableBox is bottom: ();
		bottom:bounds: Rect(x: 10, y: 10, width: 100, height: 100);
		local FocusableBox is top: ();
		top:bounds: Rect(x: 10, y: 10, width: 100, height: 100);
		local FocusableBox is transparentTop: ();
		transparentTop:bounds: Rect(x: 10, y: 10, width: 100, height: 100);
		transparentTop:pointerTransparent: true;
		root:children:add(item: bottom);
		bottom:setParent(parent: root);
		root:children:add(item: top);
		top:setParent(parent: root);
		root:children:add(item: transparentTop);
		transparentTop:setParent(parent: root);

		# Clicking overlapping region must focus ONLY topmost non-pointerTransparent node
		Assert:isTrue(FocusNav:shared:syncClick(root: root, x: 50, y: 50));
		Assert:isFalse(bottom:focused);
		Assert:isTrue(top:focused);
		Assert:isFalse(transparentTop:focused);

		# When an overlay is open, stepTab must not move focus behind the overlay
		local OverlayFlagNode is ov: ();
		ov:overlayOpen: true;
		root:children:add(item: ov);
		ov:setParent(parent: root);
		Assert:isFalse(FocusNav:shared:stepTab(root: root, reverse: false));
		Assert:isTrue(top:focused);

		# Closing overlay allows Tab traversal again
		ov:overlayOpen: false;
		Assert:isTrue(FocusNav:shared:stepTab(root: root, reverse: false));
	}

	Function is testNodeEnsureVisibleCycleSafe(){
		local Node is a: ();
		local Node is b: ();
		a:setParent(parent: b);
		b:setParent(parent: a);
		a:notifyParentEnsureVisible(targetBounds: Rect(x: 0, y: 0, width: 10, height: 10));
		a:clearParent();
		b:clearParent();
		Assert:isTrue(true);
	}

	Function is testLayerBufferSemiTransparentAlphaBlendExact(){
		local LayerBuffer is layer: (width: 2, height: 2, transparent: true);
		local SuitCanvas is dst: (width: 2, height: 2);
		# Destination: opaque rgb(40, 80, 200)
		dst:clear(color: (255 << 24) | (40 << 16) | (80 << 8) | 200);
		# Source: alpha=128, rgb(200, 100, 50)
		local SuitCanvas is back: layer:acquireBack(width: 2, height: 2);
		back:clear(color: (128 << 24) | (200 << 16) | (100 << 8) | 50);
		layer:publish();
		layer:compositeInto(dst: dst);

		local Int is px: Mem:loadI32(ptr: dst:pixelsAddr(), byteOffset: 0);
		Assert:areEqualInt((200 * 128 + 40 * 127 + 127) / 255, (px >> 16) & 255);
		Assert:areEqualInt((100 * 128 + 80 * 127 + 127) / 255, (px >> 8) & 255);
		Assert:areEqualInt((50 * 128 + 200 * 127 + 127) / 255, px & 255);
		dst:dispose();
		layer:dispose();
	}
}

Class of Node is RecordingNode{
	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'suit', 'layout', Node]
	];

	Int is pressCount: 0;
	Int is releaseCount: 0;
	Int is motionCount: 0;

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local Boolean is hit: false;
		match ev when [
			InputEvent:PointerButton: local Function(Int is _b, Boolean is pressed, Int is _x, Int is _y){
				if { pressed } then { pressCount: pressCount + 1; } else { releaseCount: releaseCount + 1; }
				hit: true;
			},
			InputEvent:PointerMotion: local Function(Int is _x, Int is _y){
				motionCount: motionCount + 1;
				hit: true;
			},
			else: {}
		]
		return hit;
	}
}

Class of Node is FocusableBox{
	merge [[String]] is using: [
		['base', 'suit', 'layout', Node]
	];

	Boolean is focused: false;

	replace Function of Boolean is canFocus(){ true }
	replace Function of Boolean is isFocused(){ focused }
	replace Function is setFocused(Boolean is next){ focused: next; }
}

Class of Node is OverlayFlagNode{
	merge [[String]] is using: [
		['base', 'suit', 'layout', Node]
	];

	Boolean is overlayOpen: false;

	replace Function of Boolean is hasOpenOverlay(){ overlayOpen }
}

Class of ISuitMenuBar is MockSuitMenuBar{
	merge [[String]] is using: [
		['base', 'suit', [ISuitMenuBar, SuitWindow]]
	];

	Int is lastW: 0;
	Int is lastH: 0;

	replace Function is setViewportSize(Int is width, Int is height){
		lastW: width;
		lastH: height;
	}

	replace Function of Boolean is consumeHandledInOnEvent(){ false }
	replace Function of Boolean is handleShortcut(Int is key, Int is mods){ false }
	replace Function is syncToOsMenuBar(SuitWindow is win, String is appTitle){}
	replace Function of Boolean is handleOsMenuAction(Int is uid){ false }
	replace Function is syncOsMenuStates(SuitWindow is win, String is appTitle){}
}

Class of ISuitDialog is MockSuitDialog{
	merge [[String]] is using: [
		['base', 'fabric', 'svg', SvgAsset],
		['base', 'suit', [ISuitDialog, Theme]]
	];

	Int is themeCount: 0;

	replace Function is applyTheme(Theme is theme){
		themeCount: themeCount + 1;
	}

	replace Function is setIconAsset(SvgAsset is _asset){}

	replace Function is syncScaleIfOpening(Float is scaleFactor){}
	replace Function of Boolean is tick(Int is nowMs){ false }
	replace Function of Boolean is poll(){ false }
	replace Function is dispose(){}
}
