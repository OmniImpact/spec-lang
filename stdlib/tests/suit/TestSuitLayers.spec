#! specunit: suite

Class of SpecUnitTest is TestSuitLayers{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'suit', [SuitCanvas, InputEvent]],
		['base', 'suit', [InputQueue, LayerBuffer, LayerCompositor, SuitApp]]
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
		local Int is composites: app:runHeadless(durationMs: 60);
		Assert:isTrue(uiCount >= 1);
		Assert:isTrue(vkCount >= 1);
		Assert:isTrue(ovCount >= 1);
		Assert:isTrue(composites >= 1);
		app:compositor:dispose();
	}
}
