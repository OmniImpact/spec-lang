#! Package base:sys:vulkan
#! Dynamic Vulkan loader and function pointer table backed by `base:sys:DynLib`.

Class is VkApi{
	replace [String] is namespace: ['base', 'sys', 'vulkan'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Process()]]
	];

	Int is lib: 0;
	Int is getInstProc: 0;
	Int is getDevProc: 0;
	Int is createInstance: 0;
	Int is destroyInstance: 0;
	Int is createSurface: 0;
	Int is destroySurface: 0;
	Int is enumPhysDevs: 0;
	Int is getQfProps: 0;
	Int is getSurfSupport: 0;
	Int is getMemProps: 0;
	Int is getSurfCaps: 0;
	Int is getSurfFmts: 0;
	Int is createDevice: 0;
	Int is destroyDevice: 0;
	Int is getDevQueue: 0;
	Int is devWaitIdle: 0;
	Int is createSwapchain: 0;
	Int is destroySwapchain: 0;
	Int is getSwapImages: 0;
	Int is acquireNextImg: 0;
	Int is queuePresent: 0;
	Int is createImgView: 0;
	Int is destroyImgView: 0;
	Int is createImg: 0;
	Int is destroyImg: 0;
	Int is getImgMemReqs: 0;
	Int is allocMem: 0;
	Int is freeMem: 0;
	Int is bindImgMem: 0;
	Int is createBuf: 0;
	Int is destroyBuf: 0;
	Int is getBufMemReqs: 0;
	Int is bindBufMem: 0;
	Int is mapMem: 0;
	Int is unmapMem: 0;
	Int is createRenderPass: 0;
	Int is destroyRenderPass: 0;
	Int is createShaderMod: 0;
	Int is destroyShaderMod: 0;
	Int is createPipeLayout: 0;
	Int is destroyPipeLayout: 0;
	Int is createGfxPipes: 0;
	Int is destroyPipe: 0;
	Int is createFb: 0;
	Int is destroyFb: 0;
	Int is createCmdPool: 0;
	Int is destroyCmdPool: 0;
	Int is allocCmdBufs: 0;
	Int is resetCmdBuf: 0;
	Int is beginCmdBuf: 0;
	Int is endCmdBuf: 0;
	Int is cmdBeginRp: 0;
	Int is cmdEndRp: 0;
	Int is cmdBindPipe: 0;
	Int is cmdSetVp: 0;
	Int is cmdSetScissor: 0;
	Int is cmdBindVBufs: 0;
	Int is cmdBindIBuf: 0;
	Int is cmdPushConsts: 0;
	Int is cmdDrawIdx: 0;
	Int is createSem: 0;
	Int is destroySem: 0;
	Int is createFence: 0;
	Int is destroyFence: 0;
	Int is waitFences: 0;
	Int is resetFences: 0;
	Int is queueSubmit: 0;
	Int is createSampler: 0;
	Int is destroySampler: 0;
	Int is createDescLayout: 0;
	Int is destroyDescLayout: 0;
	Int is createDescPool: 0;
	Int is destroyDescPool: 0;
	Int is allocDescSets: 0;
	Int is updateDescSets: 0;
	Int is cmdBindDescSets: 0;
	Int is cmdDraw: 0;
	Int is cmdBarrier: 0;
	Int is cmdCopyBufToImg: 0;
	Int is cmdCopyImgToBuf: 0;
	Int is enumInstExts: 0;
	Int is enumDevExts: 0;
	String is diagMessage: '';

	## Opens the platform Vulkan loader library and resolves `vkCreateInstance`.
	Function of Boolean is loadLoader(){
		local String is os: Process:osName();
		match os when [
			'windows': { lib: DynLib:open(path: 'vulkan-1.dll'); },
			'macos': {
				lib: DynLib:open(path: 'libvulkan.1.dylib');
				if { lib == 0 } then { lib: DynLib:open(path: '/opt/homebrew/lib/libvulkan.1.dylib'); }
				if { lib == 0 } then { lib: DynLib:open(path: '/usr/local/lib/libvulkan.1.dylib'); }
				if { lib == 0 } then { lib: DynLib:open(path: 'libMoltenVK.dylib'); }
			}
		] default {
			lib: DynLib:open(path: 'libvulkan.so.1');
			if { lib == 0 } then { lib: DynLib:open(path: 'libvulkan.so'); }
		}
		if { lib == 0 } then {
			diagMessage: 'Failed to load Vulkan loader';
			return false;
		}
		getInstProc: DynLib:sym(handle: lib, name: 'vkGetInstanceProcAddr');
		if { getInstProc == 0 } then {
			:close();
			diagMessage: 'vkGetInstanceProcAddr not found';
			return false;
		}
		createInstance: resolveInst(inst: 0, name: 'vkCreateInstance');
		enumInstExts: resolveInst(inst: 0, name: 'vkEnumerateInstanceExtensionProperties');
		if { createInstance == 0 } then {
			:close();
			diagMessage: 'vkCreateInstance not found';
			return false;
		}
		return true;
	}

	## Resolves an instance-level Vulkan function pointer.
	Function of Int is resolveInst(Int is inst, String is name){
		if { getInstProc == 0 } then { return 0; }
		local Int is cstr: CStructBuf:allocCStr(s: name);
		if { cstr == 0 } then { return 0; }
		local Int is p: DynLib:callI64_2(fnPtr: getInstProc, a0: inst, a1: cstr);
		Mem:free(ptr: cstr);
		return p;
	}

	## Resolves a device-level Vulkan function pointer.
	Function of Int is resolveDev(Int is dev, String is name){
		if { getDevProc == 0 } then { return 0; }
		local Int is cstr: CStructBuf:allocCStr(s: name);
		if { cstr == 0 } then { return 0; }
		local Int is p: DynLib:callI64_2(fnPtr: getDevProc, a0: dev, a1: cstr);
		Mem:free(ptr: cstr);
		return p;
	}

	local Function of Int is reqInst(Int is inst, String is name, Boolean is optional){
		local Int is p: resolveInst(inst: inst, name: name);
		if { p == 0 && !optional && diagMessage == '' } then {
			diagMessage: "Missing Vulkan proc: {{name}}";
		}
		return p;
	}

	## Resolves all instance-level Vulkan entrypoints.
	Function of Boolean is loadInstanceProcs(Int is inst, Boolean is isOffscreen){
		diagMessage: '';
		local String is os: Process:osName();
		destroyInstance: reqInst(inst: inst, name: 'vkDestroyInstance', optional: false);
		local String is surfFn: match(on: os, when: [
			'windows': { 'vkCreateWin32SurfaceKHR' },
			'macos':   { 'vkCreateMetalSurfaceEXT' },
			else:      { 'vkCreateWaylandSurfaceKHR' }
		]);
		createSurface: reqInst(inst: inst, name: surfFn, optional: isOffscreen);
		destroySurface: reqInst(inst: inst, name: 'vkDestroySurfaceKHR', optional: isOffscreen);
		enumPhysDevs: reqInst(inst: inst, name: 'vkEnumeratePhysicalDevices', optional: false);
		getQfProps: reqInst(inst: inst, name: 'vkGetPhysicalDeviceQueueFamilyProperties', optional: false);
		getSurfSupport: reqInst(inst: inst, name: 'vkGetPhysicalDeviceSurfaceSupportKHR', optional: isOffscreen);
		getMemProps: reqInst(inst: inst, name: 'vkGetPhysicalDeviceMemoryProperties', optional: false);
		getSurfCaps: reqInst(inst: inst, name: 'vkGetPhysicalDeviceSurfaceCapabilitiesKHR', optional: isOffscreen);
		getSurfFmts: reqInst(inst: inst, name: 'vkGetPhysicalDeviceSurfaceFormatsKHR', optional: isOffscreen);
		createDevice: reqInst(inst: inst, name: 'vkCreateDevice', optional: false);
		destroyDevice: reqInst(inst: inst, name: 'vkDestroyDevice', optional: false);
		getDevQueue: reqInst(inst: inst, name: 'vkGetDeviceQueue', optional: false);
		devWaitIdle: reqInst(inst: inst, name: 'vkDeviceWaitIdle', optional: false);
		createSwapchain: reqInst(inst: inst, name: 'vkCreateSwapchainKHR', optional: isOffscreen);
		destroySwapchain: reqInst(inst: inst, name: 'vkDestroySwapchainKHR', optional: isOffscreen);
		getSwapImages: reqInst(inst: inst, name: 'vkGetSwapchainImagesKHR', optional: isOffscreen);
		acquireNextImg: reqInst(inst: inst, name: 'vkAcquireNextImageKHR', optional: isOffscreen);
		queuePresent: reqInst(inst: inst, name: 'vkQueuePresentKHR', optional: isOffscreen);
		enumDevExts: resolveInst(inst: inst, name: 'vkEnumerateDeviceExtensionProperties');
		loadCoreProcs(inst: inst);
		return diagMessage == '';
	}

	local Function is loadCoreProcs(Int is inst){
		createImgView: reqInst(inst: inst, name: 'vkCreateImageView', optional: false);
		destroyImgView: reqInst(inst: inst, name: 'vkDestroyImageView', optional: false);
		createImg: reqInst(inst: inst, name: 'vkCreateImage', optional: false);
		destroyImg: reqInst(inst: inst, name: 'vkDestroyImage', optional: false);
		getImgMemReqs: reqInst(inst: inst, name: 'vkGetImageMemoryRequirements', optional: false);
		allocMem: reqInst(inst: inst, name: 'vkAllocateMemory', optional: false);
		freeMem: reqInst(inst: inst, name: 'vkFreeMemory', optional: false);
		bindImgMem: reqInst(inst: inst, name: 'vkBindImageMemory', optional: false);
		createBuf: reqInst(inst: inst, name: 'vkCreateBuffer', optional: false);
		destroyBuf: reqInst(inst: inst, name: 'vkDestroyBuffer', optional: false);
		getBufMemReqs: reqInst(inst: inst, name: 'vkGetBufferMemoryRequirements', optional: false);
		bindBufMem: reqInst(inst: inst, name: 'vkBindBufferMemory', optional: false);
		mapMem: reqInst(inst: inst, name: 'vkMapMemory', optional: false);
		unmapMem: reqInst(inst: inst, name: 'vkUnmapMemory', optional: false);
		createRenderPass: reqInst(inst: inst, name: 'vkCreateRenderPass', optional: false);
		destroyRenderPass: reqInst(inst: inst, name: 'vkDestroyRenderPass', optional: false);
		createShaderMod: reqInst(inst: inst, name: 'vkCreateShaderModule', optional: false);
		destroyShaderMod: reqInst(inst: inst, name: 'vkDestroyShaderModule', optional: false);
		createPipeLayout: reqInst(inst: inst, name: 'vkCreatePipelineLayout', optional: false);
		destroyPipeLayout: reqInst(inst: inst, name: 'vkDestroyPipelineLayout', optional: false);
		createGfxPipes: reqInst(inst: inst, name: 'vkCreateGraphicsPipelines', optional: false);
		destroyPipe: reqInst(inst: inst, name: 'vkDestroyPipeline', optional: false);
		createFb: reqInst(inst: inst, name: 'vkCreateFramebuffer', optional: false);
		destroyFb: reqInst(inst: inst, name: 'vkDestroyFramebuffer', optional: false);
		createCmdPool: reqInst(inst: inst, name: 'vkCreateCommandPool', optional: false);
		destroyCmdPool: reqInst(inst: inst, name: 'vkDestroyCommandPool', optional: false);
		allocCmdBufs: reqInst(inst: inst, name: 'vkAllocateCommandBuffers', optional: false);
		resetCmdBuf: reqInst(inst: inst, name: 'vkResetCommandBuffer', optional: false);
		beginCmdBuf: reqInst(inst: inst, name: 'vkBeginCommandBuffer', optional: false);
		endCmdBuf: reqInst(inst: inst, name: 'vkEndCommandBuffer', optional: false);
		cmdBeginRp: reqInst(inst: inst, name: 'vkCmdBeginRenderPass', optional: false);
		cmdEndRp: reqInst(inst: inst, name: 'vkCmdEndRenderPass', optional: false);
		cmdBindPipe: reqInst(inst: inst, name: 'vkCmdBindPipeline', optional: false);
		cmdSetVp: reqInst(inst: inst, name: 'vkCmdSetViewport', optional: false);
		cmdSetScissor: reqInst(inst: inst, name: 'vkCmdSetScissor', optional: false);
		cmdBindVBufs: reqInst(inst: inst, name: 'vkCmdBindVertexBuffers', optional: false);
		cmdBindIBuf: reqInst(inst: inst, name: 'vkCmdBindIndexBuffer', optional: false);
		cmdPushConsts: reqInst(inst: inst, name: 'vkCmdPushConstants', optional: false);
		cmdDrawIdx: reqInst(inst: inst, name: 'vkCmdDrawIndexed', optional: false);
		createSem: reqInst(inst: inst, name: 'vkCreateSemaphore', optional: false);
		destroySem: reqInst(inst: inst, name: 'vkDestroySemaphore', optional: false);
		createFence: reqInst(inst: inst, name: 'vkCreateFence', optional: false);
		destroyFence: reqInst(inst: inst, name: 'vkDestroyFence', optional: false);
		waitFences: reqInst(inst: inst, name: 'vkWaitForFences', optional: false);
		resetFences: reqInst(inst: inst, name: 'vkResetFences', optional: false);
		queueSubmit: reqInst(inst: inst, name: 'vkQueueSubmit', optional: false);
		getDevProc: reqInst(inst: inst, name: 'vkGetDeviceProcAddr', optional: false);
		createSampler: reqInst(inst: inst, name: 'vkCreateSampler', optional: false);
		destroySampler: reqInst(inst: inst, name: 'vkDestroySampler', optional: false);
		createDescLayout: reqInst(inst: inst, name: 'vkCreateDescriptorSetLayout', optional: false);
		destroyDescLayout: reqInst(inst: inst, name: 'vkDestroyDescriptorSetLayout', optional: false);
		createDescPool: reqInst(inst: inst, name: 'vkCreateDescriptorPool', optional: false);
		destroyDescPool: reqInst(inst: inst, name: 'vkDestroyDescriptorPool', optional: false);
		allocDescSets: reqInst(inst: inst, name: 'vkAllocateDescriptorSets', optional: false);
		updateDescSets: reqInst(inst: inst, name: 'vkUpdateDescriptorSets', optional: false);
		cmdBindDescSets: reqInst(inst: inst, name: 'vkCmdBindDescriptorSets', optional: false);
		cmdDraw: reqInst(inst: inst, name: 'vkCmdDraw', optional: false);
		cmdBarrier: reqInst(inst: inst, name: 'vkCmdPipelineBarrier', optional: false);
		cmdCopyBufToImg: reqInst(inst: inst, name: 'vkCmdCopyBufferToImage', optional: false);
		cmdCopyImgToBuf: reqInst(inst: inst, name: 'vkCmdCopyImageToBuffer', optional: false);
	}

	## Upgrades hot device/swapchain procs via `vkGetDeviceProcAddr`.
	Function is loadDeviceProcs(Int is dev){
		if { getDevProc == 0 } then { return; }
		local Int is p: resolveDev(dev: dev, name: 'vkCreateSwapchainKHR');
		if { p != 0 } then { createSwapchain: p; }
		p: resolveDev(dev: dev, name: 'vkDestroySwapchainKHR');
		if { p != 0 } then { destroySwapchain: p; }
		p: resolveDev(dev: dev, name: 'vkGetSwapchainImagesKHR');
		if { p != 0 } then { getSwapImages: p; }
		p: resolveDev(dev: dev, name: 'vkAcquireNextImageKHR');
		if { p != 0 } then { acquireNextImg: p; }
		p: resolveDev(dev: dev, name: 'vkQueuePresentKHR');
		if { p != 0 } then { queuePresent: p; }
		p: resolveDev(dev: dev, name: 'vkDeviceWaitIdle');
		if { p != 0 } then { devWaitIdle: p; }
	}

	## Unloads the Vulkan loader library.
	Function is close(){
		if { lib != 0 } then {
			DynLib:close(handle: lib);
			lib: 0;
		}
	}
}
