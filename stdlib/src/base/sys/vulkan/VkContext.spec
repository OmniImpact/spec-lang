#! Package base:sys:vulkan
#! Pure-Spec Vulkan rendering context (WSI swapchain + headless offscreen + 2D overlay).

Class is VkContext{
	replace [String] is namespace: ['base', 'sys', 'vulkan'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem(), as Process()]],
		['base', 'sys', 'vulkan', [VkApi, VkConsts, VkPipelines, VkResources]]
	];

	VkApi is api: ();
	Boolean is active: false;
	Boolean is isOffscreen: false;
	Int is instance: 0;
	Int is surface: 0;
	Int is phys: 0;
	Int is queueFamily: 0;
	Int is device: 0;
	Int is queue: 0;
	Int is colorFormat: 44;
	Int is colorSpace: 0;
	Int is extentW: 0;
	Int is extentH: 0;
	Int is swapchain: 0;
	[Int] is swapImages: [];
	[Int] is swapViews: [];
	[Int] is framebuffers: [];
	Int is depthImage: 0;
	Int is depthMem: 0;
	Int is depthView: 0;
	Int is renderPass: 0;
	Int is vertMod: 0;
	Int is fragMod: 0;
	Int is pipeLayout: 0;
	Int is pipeline: 0;
	Int is blendPipeline: 0;
	Int is linePipeline: 0;
	Int is overlayLinePipeline: 0;
	Int is overlayLineFragMod: 0;
	Int is transPipeline: 0;
	Int is transVertMod: 0;
	Int is transFragMod: 0;
	Int is gridVisPipeline: 0;
	Int is gridOccPipeline: 0;
	Int is gridVertMod: 0;
	Int is gridFragMod: 0;
	CStructBuf is gridParams: (bytes: 64);
	Float is gridAlphaBase: 0.75;
	Float is gridOccludedScale: 0.28;
	Float is overlayLineAlpha: 1.0;
	Int is msaaSamples: 1;
	Int is offMsaaImg: 0;
	Int is offMsaaMem: 0;
	Int is offMsaaView: 0;
	Int is cmdPool: 0;
	[Int] is cmdBufs: [0, 0];
	[Int] is imgAvailSems: [0, 0];
	[Int] is renderDoneSems: [0, 0];
	[Int] is inFlightFences: [0, 0];
	Int is curFrame: 0;
	Int is vertexBuf: 0;
	Int is vertexMem: 0;
	Int is indexBuf: 0;
	Int is indexMem: 0;
	Int is indexCount: 0;
	Int is blendVBuf: 0;
	Int is blendVMem: 0;
	Int is blendIBuf: 0;
	Int is blendIMem: 0;
	Int is blendIndexCount: 0;
	Int is transVBuf: 0;
	Int is transVMem: 0;
	Int is transIBuf: 0;
	Int is transIMem: 0;
	Int is transIndexCount: 0;
	Int is lineVBuf: 0;
	Int is lineVMem: 0;
	Int is lineVertCount: 0;
	Int is overlayLineVBuf: 0;
	Int is overlayLineVMem: 0;
	Int is overlayLineVertCount: 0;
	Int is selVBuf: 0;
	Int is selVMem: 0;
	Int is selIBuf: 0;
	Int is selIMem: 0;
	Int is selIndexCount: 0;
	Float is selR: 0.31;
	Float is selG: 0.61;
	Float is selB: 0.98;
	Float is selA: 1.0;
	Float is selRadiusPx: 1.8;
	Int is maskRenderPass: 0;
	Int is maskPipeline: 0;
	Int is offMaskImg: 0;
	Int is offMaskMem: 0;
	Int is offMaskView: 0;
	Int is offMaskFb: 0;
	Int is edgeVertMod: 0;
	Int is edgeFragMod: 0;
	Int is edgeDescLayout: 0;
	Int is edgeDescPool: 0;
	Int is edgeDescSet: 0;
	Int is edgeSampler: 0;
	Int is edgePipeLayout: 0;
	Int is edgePipeline: 0;
	Int is edgeQuadBuf: 0;
	Int is edgeQuadMem: 0;
	Int is offColorImg: 0;
	Int is offColorMem: 0;
	Int is offColorView: 0;
	Int is offFb: 0;
	Int is offReadBuf: 0;
	Int is offReadMem: 0;
	Int is offW: 0;
	Int is offH: 0;
	Int is offOutPtr: 0;
	Int is overlayVertMod: 0;
	Int is overlayFragMod: 0;
	Int is overlayDescLayout: 0;
	Int is overlayDescPool: 0;
	Int is overlayDescSet: 0;
	Int is overlaySampler: 0;
	Int is overlayPipeLayout: 0;
	Int is overlayPipeline: 0;
	Int is overlayVBuf: 0;
	Int is overlayVMem: 0;
	Int is overlayImg: 0;
	Int is overlayMem: 0;
	Int is overlayView: 0;
	Int is overlayImgW: 0;
	Int is overlayImgH: 0;
	Int is overlayImgLayout: 0;
	[Int] is overlayStageBufs: [0, 0];
	[Int] is overlayStageMems: [0, 0];
	Int is overlayCpuBuf: 0;
	Int is overlayCpuBytes: 0;
	Int is overlayW: 0;
	Int is overlayH: 0;
	Boolean is overlayDirty: false;
	Boolean is overlayReady: false;
	Int is vpX: 0;
	Int is vpY: 0;
	Int is vpW: 0;
	Int is vpH: 0;
	Float is clearR: 0.08;
	Float is clearG: 0.09;
	Float is clearB: 0.13;
	Float is clearA: 1.0;
	# Pre-allocated scratch buffer (512 bytes) reused on every frame (zero per-frame heap allocs).
	CStructBuf is frameScratch: ();

	## Returns the last error message from this context.
	Function of String is lastError(){
		return api:diagMessage;
	}

	local Function of Int is destroyObj(Int is fnPtr, Int is handle){
		if { handle != 0 } then {
			DynLib:callVoid_3(fnPtr: fnPtr, a0: device, a1: handle, a2: 0);
		}
		return 0;
	}

	local Function of Boolean is createInstanceAndSurface(Int is displayHandle, Int is surfaceHandle){
		local String is os: Process:osName();
		local Int is appName: CStructBuf:allocCStr(s: 'SpecSuitShape3D');
		local Int is engName: CStructBuf:allocCStr(s: 'SpecSuit');
		local CStructBuf is app: (bytes: 48);
		app:setI32(offset: 0, val: VkConsts:STYPE_APPLICATION_INFO);
		app:setI64(offset: 16, val: appName);
		app:setI32(offset: 24, val: 1);
		app:setI64(offset: 32, val: engName);
		app:setI32(offset: 40, val: 1);
		app:setI32(offset: 44, val: VkConsts:API_VERSION_1_0);

		local Int is e0: CStructBuf:allocCStr(s: 'VK_KHR_surface');
		local String is platExt: match(on: os, when: [
			'windows': { 'VK_KHR_win32_surface' },
			'macos':   { 'VK_EXT_metal_surface' },
			else:      { 'VK_KHR_wayland_surface' }
		]);
		local Int is e1: CStructBuf:allocCStr(s: platExt);
		local Int is ePort: CStructBuf:allocCStr(s: 'VK_KHR_portability_enumeration');
		local CStructBuf is exts: (bytes: 24);
		local Int is extCount: 0;
		local Int is instFlags: 0;
		if { !isOffscreen } then {
			exts:setI64(offset: 0, val: e0);
			exts:setI64(offset: 8, val: e1);
			extCount: 2;
		}
		if { os == 'macos' && api:enumInstExts != 0 } then {
			exts:setI64(offset: extCount * 8, val: ePort);
			extCount: extCount + 1;
			instFlags: 1;
		}
		local CStructBuf is ici: (bytes: 64);
		ici:setI32(offset: 0, val: VkConsts:STYPE_INSTANCE_CREATE_INFO);
		ici:setI32(offset: 16, val: instFlags);
		ici:setI64(offset: 24, val: app:addr());
		ici:setI32(offset: 48, val: extCount);
		ici:setI64(offset: 56, val: if({ extCount > 0 }, { exts:addr() }, { 0 }));
		local CStructBuf is outInst: (bytes: 8);
		local Int is rc: DynLib:callI32_3(fnPtr: api:createInstance, a0: ici:addr(), a1: 0, a2: outInst:addr());
		instance: outInst:getI64(offset: 0);
		outInst:free();
		ici:free();
		exts:free();
		app:free();
		Mem:free(ptr: appName);
		Mem:free(ptr: engName);
		Mem:free(ptr: e0);
		Mem:free(ptr: e1);
		Mem:free(ptr: ePort);
		if { rc != VkConsts:SUCCESS || instance == 0 } then {
			api:diagMessage: 'vkCreateInstance failed';
			return false;
		}
		if { !api:loadInstanceProcs(inst: instance, isOffscreen: isOffscreen) } then { return false; }
		if { !isOffscreen } then {
			local CStructBuf is sci: (bytes: 40);
			match os when [
				'windows': {
					sci:setI32(offset: 0, val: VkConsts:STYPE_WIN32_SURFACE_CREATE_INFO_KHR);
					sci:setI64(offset: 24, val: displayHandle);
					sci:setI64(offset: 32, val: surfaceHandle);
				},
				'macos': {
					sci:setI32(offset: 0, val: VkConsts:STYPE_METAL_SURFACE_CREATE_INFO_EXT);
					sci:setI64(offset: 24, val: surfaceHandle);
				}
			] default {
				sci:setI32(offset: 0, val: VkConsts:STYPE_WAYLAND_SURFACE_CREATE_INFO_KHR);
				sci:setI64(offset: 24, val: displayHandle);
				sci:setI64(offset: 32, val: surfaceHandle);
			}
			local CStructBuf is outSurf: (bytes: 8);
			local Int is rcSurf: DynLib:callI32_4(fnPtr: api:createSurface, a0: instance, a1: sci:addr(), a2: 0, a3: outSurf:addr());
			surface: outSurf:getI64(offset: 0);
			outSurf:free();
			sci:free();
			if { rcSurf != VkConsts:SUCCESS || surface == 0 } then {
				api:diagMessage: 'vkCreateSurfaceKHR failed';
				return false;
			}
		}
		return true;
	}

	local Function of Boolean is pickPhysicalAndCreateDevice(){
		local CStructBuf is cntBuf: (bytes: 8);
		DynLib:callI32_3(fnPtr: api:enumPhysDevs, a0: instance, a1: cntBuf:addr(), a2: 0);
		local Int is devCount: cntBuf:getU32(offset: 0);
		if { devCount <= 0 } then {
			cntBuf:free();
			api:diagMessage: 'No Vulkan physical devices found';
			return false;
		}
		local CStructBuf is devs: (bytes: devCount * 8);
		DynLib:callI32_3(fnPtr: api:enumPhysDevs, a0: instance, a1: cntBuf:addr(), a2: devs:addr());
		local Boolean is found: false;
		local Int is d: 0;
		while { d < devCount && !found } {
			local Int is pdev: devs:getI64(offset: d * 8);
			cntBuf:setI32(offset: 0, val: 0);
			DynLib:callVoid_3(fnPtr: api:getQfProps, a0: pdev, a1: cntBuf:addr(), a2: 0);
			local Int is qfCount: cntBuf:getU32(offset: 0);
			if { qfCount > 0 } then {
				local CStructBuf is qfs: (bytes: qfCount * 24);
				DynLib:callVoid_3(fnPtr: api:getQfProps, a0: pdev, a1: cntBuf:addr(), a2: qfs:addr());
				local Int is q: 0;
				while { q < qfCount && !found } {
					local Int is qFlags: qfs:getU32(offset: q * 24);
					local Int is presOk: 1;
					if { !isOffscreen } then {
						cntBuf:setI32(offset: 4, val: 0);
						DynLib:callI32_4(fnPtr: api:getSurfSupport, a0: pdev, a1: q, a2: surface, a3: cntBuf:addr() + 4);
						presOk: cntBuf:getU32(offset: 4);
					}
					if { ((qFlags & VkConsts:QUEUE_GRAPHICS_BIT) != 0) && presOk != 0 } then {
						phys: pdev;
						queueFamily: q;
						found: true;
					}
					q++;
				}
				qfs:free();
			}
			d++;
		}
		devs:free();
		cntBuf:free();
		if { !found } then {
			api:diagMessage: 'No physical device with graphics + present queue';
			return false;
		}

		local CStructBuf is prio: (bytes: 4);
		prio:setF32(offset: 0, val: 1.0);
		local CStructBuf is dqci: (bytes: 40);
		dqci:setI32(offset: 0, val: VkConsts:STYPE_DEVICE_QUEUE_CREATE_INFO);
		dqci:setI32(offset: 20, val: queueFamily);
		dqci:setI32(offset: 24, val: 1);
		dqci:setI64(offset: 32, val: prio:addr());

		local Int is swapExt: CStructBuf:allocCStr(s: 'VK_KHR_swapchain');
		local CStructBuf is devExts: (bytes: 16);
		local Int is devExtCount: 0;
		if { !isOffscreen } then {
			devExts:setI64(offset: 0, val: swapExt);
			devExtCount: 1;
		}
		local CStructBuf is dci: (bytes: 72);
		dci:setI32(offset: 0, val: VkConsts:STYPE_DEVICE_CREATE_INFO);
		dci:setI32(offset: 20, val: 1);
		dci:setI64(offset: 24, val: dqci:addr());
		dci:setI32(offset: 48, val: devExtCount);
		dci:setI64(offset: 56, val: if({ devExtCount > 0 }, { devExts:addr() }, { 0 }));
		local CStructBuf is outDev: (bytes: 8);
		local Int is rcDev: DynLib:callI32_4(fnPtr: api:createDevice, a0: phys, a1: dci:addr(), a2: 0, a3: outDev:addr());
		device: outDev:getI64(offset: 0);
		outDev:free();
		dci:free();
		devExts:free();
		Mem:free(ptr: swapExt);
		dqci:free();
		prio:free();
		if { rcDev != VkConsts:SUCCESS || device == 0 } then {
			api:diagMessage: 'vkCreateDevice failed';
			return false;
		}
		api:loadDeviceProcs(dev: device);
		local CStructBuf is outQ: (bytes: 8);
		DynLib:callVoid_4(fnPtr: api:getDevQueue, a0: device, a1: queueFamily, a2: 0, a3: outQ:addr());
		queue: outQ:getI64(offset: 0);
		outQ:free();

		colorFormat: VkConsts:FORMAT_B8G8R8A8_UNORM;
		colorSpace: VkConsts:COLOR_SPACE_SRGB_NONLINEAR_KHR;
		if { !isOffscreen } then {
			local CStructBuf is fc: (bytes: 4);
			DynLib:callI32_4(fnPtr: api:getSurfFmts, a0: phys, a1: surface, a2: fc:addr(), a3: 0);
			local Int is nFmt: fc:getU32(offset: 0);
			if { nFmt > 0 } then {
				local CStructBuf is fmts: (bytes: nFmt * 8);
				DynLib:callI32_4(fnPtr: api:getSurfFmts, a0: phys, a1: surface, a2: fc:addr(), a3: fmts:addr());
				colorFormat: fmts:getU32(offset: 0);
				colorSpace: fmts:getU32(offset: 4);
				local Int is fi: 0;
				while { fi < nFmt } {
					local Int is f0: fmts:getU32(offset: fi * 8);
					local Int is cs0: fmts:getU32(offset: fi * 8 + 4);
					if { f0 == VkConsts:FORMAT_B8G8R8A8_SRGB && cs0 == VkConsts:COLOR_SPACE_SRGB_NONLINEAR_KHR } then {
						colorFormat: f0;
						colorSpace: cs0;
						fi: nFmt;
					} else { fi++; }
				}
				fmts:free();
			}
			fc:free();
		}
		return true;
	}

	local Function is destroySwapchainAttachments(){
		if { device == 0 } then { return; }
		times framebuffers:length() { (Int is i)
			destroyObj(fnPtr: api:destroyFb, handle: framebuffers:get(index: i, default: 0));
		}
		framebuffers: [];
		times swapViews:length() { (Int is i)
			destroyObj(fnPtr: api:destroyImgView, handle: swapViews:get(index: i, default: 0));
		}
		swapViews: [];
		swapImages: [];
		depthView: destroyObj(fnPtr: api:destroyImgView, handle: depthView);
		depthImage: destroyObj(fnPtr: api:destroyImg, handle: depthImage);
		depthMem: destroyObj(fnPtr: api:freeMem, handle: depthMem);
	}

	local Function of Boolean is createSwapchainResources(Int is reqW, Int is reqH){
		local Int is oldSc: swapchain;
		if { oldSc != 0 } then {
			destroySwapchainAttachments();
			swapchain: 0;
		}
		local CStructBuf is caps: (bytes: 52);
		local Int is rcCaps: DynLib:callI32_3(fnPtr: api:getSurfCaps, a0: phys, a1: surface, a2: caps:addr());
		if { rcCaps != VkConsts:SUCCESS } then {
			caps:free();
			if { oldSc != 0 } then { DynLib:callVoid_3(fnPtr: api:destroySwapchain, a0: device, a1: oldSc, a2: 0); }
			api:diagMessage: 'vkGetPhysicalDeviceSurfaceCapabilitiesKHR failed';
			return false;
		}
		local Int is curW: caps:getU32(offset: 8);
		local Int is curH: caps:getU32(offset: 12);
		local Int is minW: caps:getU32(offset: 16);
		local Int is minH: caps:getU32(offset: 20);
		local Int is maxW: caps:getU32(offset: 24);
		local Int is maxH: caps:getU32(offset: 28);
		local Int is minImg: caps:getU32(offset: 0) + 1;
		local Int is maxImg: caps:getU32(offset: 4);
		local Int is preTx: caps:getU32(offset: 40);
		caps:free();
		if { maxImg > 0 && minImg > maxImg } then { minImg: maxImg; }
		if { curW != 4294967295 } then {
			extentW: curW;
			extentH: curH;
		} else {
			extentW: if({ reqW > 0 }, { reqW }, { 800 });
			extentH: if({ reqH > 0 }, { reqH }, { 600 });
			if { extentW < minW } then { extentW: minW; }
			if { extentW > maxW } then { extentW: maxW; }
			if { extentH < minH } then { extentH: minH; }
			if { extentH > maxH } then { extentH: maxH; }
		}
		if { extentW <= 0 } then { extentW: if({ reqW > 0 }, { reqW }, { 1 }); }
		if { extentH <= 0 } then { extentH: if({ reqH > 0 }, { reqH }, { 1 }); }
		if { preTx == 0 } then { preTx: VkConsts:SURFACE_TRANSFORM_IDENTITY_BIT_KHR; }

		local CStructBuf is sci: (bytes: 104);
		sci:setI32(offset: 0, val: VkConsts:STYPE_SWAPCHAIN_CREATE_INFO_KHR);
		sci:setI64(offset: 24, val: surface);
		sci:setI32(offset: 32, val: minImg);
		sci:setI32(offset: 36, val: colorFormat);
		sci:setI32(offset: 40, val: colorSpace);
		sci:setI32(offset: 44, val: extentW);
		sci:setI32(offset: 48, val: extentH);
		sci:setI32(offset: 52, val: 1);
		sci:setI32(offset: 56, val: VkConsts:IMAGE_USAGE_COLOR_ATTACHMENT_BIT);
		sci:setI32(offset: 60, val: VkConsts:SHARING_MODE_EXCLUSIVE);
		sci:setI32(offset: 80, val: preTx);
		sci:setI32(offset: 84, val: VkConsts:COMPOSITE_ALPHA_OPAQUE_BIT_KHR);
		sci:setI32(offset: 88, val: VkConsts:PRESENT_MODE_FIFO_KHR);
		sci:setI32(offset: 92, val: VkConsts:TRUE);
		sci:setI64(offset: 96, val: oldSc);
		local CStructBuf is outSc: (bytes: 8);
		local Int is rcSc: DynLib:callI32_4(fnPtr: api:createSwapchain, a0: device, a1: sci:addr(), a2: 0, a3: outSc:addr());
		swapchain: outSc:getI64(offset: 0);
		outSc:free();
		sci:free();
		if { oldSc != 0 } then { DynLib:callVoid_3(fnPtr: api:destroySwapchain, a0: device, a1: oldSc, a2: 0); }
		if { rcSc != VkConsts:SUCCESS || swapchain == 0 } then {
			api:diagMessage: 'vkCreateSwapchainKHR failed';
			return false;
		}

		local CStructBuf is cntBuf: (bytes: 4);
		DynLib:callI32_4(fnPtr: api:getSwapImages, a0: device, a1: swapchain, a2: cntBuf:addr(), a3: 0);
		local Int is cnt: cntBuf:getU32(offset: 0);
		if { cnt <= 0 } then {
			cntBuf:free();
			api:diagMessage: 'Swapchain returned 0 images';
			return false;
		}
		local CStructBuf is imgsBuf: (bytes: cnt * 8);
		DynLib:callI32_4(fnPtr: api:getSwapImages, a0: device, a1: swapchain, a2: cntBuf:addr(), a3: imgsBuf:addr());
		cntBuf:free();
		local Int is i: 0;
		while { i < cnt } {
			local Int is img: imgsBuf:getI64(offset: i * 8);
			swapImages:push(item: img);
			local Int is vw: VkResources:createImageView2D(api: api, dev: device, img: img, format: colorFormat, aspectMask: VkConsts:IMAGE_ASPECT_COLOR_BIT);
			if { vw == 0 } then { imgsBuf:free(); return false; }
			swapViews:push(item: vw);
			i++;
		}
		imgsBuf:free();

		local [Int] is depthRes: VkResources:createImage2D(
			api: api, phys: phys, dev: device, w: extentW, h: extentH,
			format: VkConsts:FORMAT_D32_SFLOAT,
			usage: VkConsts:IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,
			aspectMask: VkConsts:IMAGE_ASPECT_DEPTH_BIT
		);
		if { depthRes:length() < 3 } then { return false; }
		depthImage: depthRes:get(index: 0, default: 0);
		depthMem: depthRes:get(index: 1, default: 0);
		depthView: depthRes:get(index: 2, default: 0);

		i: 0;
		while { i < cnt } {
			local Int is fb: VkResources:createFramebuffer(
				api: api, dev: device, renderPass: renderPass,
				colorView: swapViews:get(index: i, default: 0), depthView: depthView, w: extentW, h: extentH
			);
			if { fb == 0 } then { return false; }
			framebuffers:push(item: fb);
			i++;
		}
		return true;
	}

	local Function of Boolean is createCmdAndSync(){
		local CStructBuf is cpci: (bytes: 24);
		cpci:setI32(offset: 0, val: VkConsts:STYPE_COMMAND_POOL_CREATE_INFO);
		cpci:setI32(offset: 16, val: VkConsts:COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT);
		cpci:setI32(offset: 20, val: queueFamily);
		local CStructBuf is outPool: (bytes: 8);
		local Int is rcPool: DynLib:callI32_4(fnPtr: api:createCmdPool, a0: device, a1: cpci:addr(), a2: 0, a3: outPool:addr());
		cmdPool: outPool:getI64(offset: 0);
		outPool:free();
		cpci:free();
		if { rcPool != VkConsts:SUCCESS || cmdPool == 0 } then {
			api:diagMessage: 'vkCreateCommandPool failed';
			return false;
		}
		local CStructBuf is cbai: (bytes: 32);
		cbai:setI32(offset: 0, val: VkConsts:STYPE_COMMAND_BUFFER_ALLOCATE_INFO);
		cbai:setI64(offset: 16, val: cmdPool);
		cbai:setI32(offset: 24, val: VkConsts:COMMAND_BUFFER_LEVEL_PRIMARY);
		cbai:setI32(offset: 28, val: 2);
		local CStructBuf is outCb: (bytes: 16);
		local Int is rcCb: DynLib:callI32_3(fnPtr: api:allocCmdBufs, a0: device, a1: cbai:addr(), a2: outCb:addr());
		cmdBufs:set(index: 0, item: outCb:getI64(offset: 0));
		cmdBufs:set(index: 1, item: outCb:getI64(offset: 8));
		outCb:free();
		cbai:free();
		if { rcCb != VkConsts:SUCCESS } then {
			api:diagMessage: 'vkAllocateCommandBuffers failed';
			return false;
		}
		local CStructBuf is sci: (bytes: 24);
		sci:setI32(offset: 0, val: VkConsts:STYPE_SEMAPHORE_CREATE_INFO);
		local CStructBuf is fci: (bytes: 24);
		fci:setI32(offset: 0, val: VkConsts:STYPE_FENCE_CREATE_INFO);
		fci:setI32(offset: 16, val: VkConsts:FENCE_CREATE_SIGNALED_BIT);
		local CStructBuf is outH: (bytes: 24);
		local Int is f: 0;
		while { f < 2 } {
			local Int is r1: DynLib:callI32_4(fnPtr: api:createSem, a0: device, a1: sci:addr(), a2: 0, a3: outH:addr());
			local Int is r2: DynLib:callI32_4(fnPtr: api:createSem, a0: device, a1: sci:addr(), a2: 0, a3: outH:addr() + 8);
			local Int is r3: DynLib:callI32_4(fnPtr: api:createFence, a0: device, a1: fci:addr(), a2: 0, a3: outH:addr() + 16);
			imgAvailSems:set(index: f, item: outH:getI64(offset: 0));
			renderDoneSems:set(index: f, item: outH:getI64(offset: 8));
			inFlightFences:set(index: f, item: outH:getI64(offset: 16));
			if { r1 != VkConsts:SUCCESS || r2 != VkConsts:SUCCESS || r3 != VkConsts:SUCCESS } then {
				outH:free();
				fci:free();
				sci:free();
				api:diagMessage: 'Failed to create sync primitives';
				return false;
			}
			f++;
		}
		outH:free();
		fci:free();
		sci:free();
		return true;
	}

	## Creates a Vulkan context (WSI if [displayHandle]/[surfaceHandle] are non-zero, else offscreen).
	Function of Boolean is create(
		Int is displayHandle,
		Int is surfaceHandle,
		Int is width,
		Int is height,
		Int is vertSpvPtr,
		Int is vertSpvBytes,
		Int is fragSpvPtr,
		Int is fragSpvBytes,
		Int is samples: 1
	){
		if { active } then { destroy(); }
		api:diagMessage: '';
		isOffscreen: (displayHandle == 0 && surfaceHandle == 0);
		msaaSamples: if({ isOffscreen && samples >= 4 }, { VkConsts:SAMPLE_COUNT_4_BIT }, { VkConsts:SAMPLE_COUNT_1_BIT });
		if { !isOffscreen && (displayHandle == 0 || surfaceHandle == 0) } then {
			api:diagMessage: 'Null display or surface handle';
			return false;
		}
		if { vertSpvPtr == 0 || vertSpvBytes <= 0 || fragSpvPtr == 0 || fragSpvBytes <= 0 } then {
			api:diagMessage: 'Invalid SPIR-V shader buffer';
			return false;
		}
		if { !api:loadLoader() } then { return false; }
		if { !createInstanceAndSurface(displayHandle: displayHandle, surfaceHandle: surfaceHandle) } then { destroy(); return false; }
		if { !pickPhysicalAndCreateDevice() } then { destroy(); return false; }
		renderPass: VkPipelines:createRenderPass(api: api, dev: device, colorFormat: colorFormat, isOffscreen: isOffscreen, samples: msaaSamples);
		if { renderPass == 0 } then { destroy(); return false; }
		if { !isOffscreen && !createSwapchainResources(reqW: width, reqH: height) } then { destroy(); return false; }
		vertMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: vertSpvPtr, codeBytes: vertSpvBytes);
		fragMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: fragSpvPtr, codeBytes: fragSpvBytes);
		if { vertMod == 0 || fragMod == 0 } then { destroy(); return false; }

		local CStructBuf is pcr: (bytes: 12);
		pcr:setI32(offset: 0, val: VkConsts:SHADER_STAGE_VERTEX_BIT | VkConsts:SHADER_STAGE_FRAGMENT_BIT);
		pcr:setI32(offset: 8, val: 128);
		local CStructBuf is plci: (bytes: 48);
		plci:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_LAYOUT_CREATE_INFO);
		plci:setI32(offset: 32, val: 1);
		plci:setI64(offset: 40, val: pcr:addr());
		local CStructBuf is outPl: (bytes: 8);
		local Int is rcPl: DynLib:callI32_4(fnPtr: api:createPipeLayout, a0: device, a1: plci:addr(), a2: 0, a3: outPl:addr());
		pipeLayout: outPl:getI64(offset: 0);
		outPl:free();
		plci:free();
		pcr:free();
		if { rcPl != VkConsts:SUCCESS || pipeLayout == 0 } then {
			api:diagMessage: 'vkCreatePipelineLayout failed';
			destroy();
			return false;
		}

		local Boolean is hasAttr2: VkPipelines:vertHasAttr2(wordsPtr: vertSpvPtr, wordCount: vertSpvBytes / 4);
		if { !isOffscreen || !hasAttr2 } then {
			pipeline: VkPipelines:createGraphicsPipeline(
				api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
				vertMod: vertMod, fragMod: fragMod, mode: 0, samples: msaaSamples
			);
			if { !hasAttr2 } then {
				linePipeline: VkPipelines:createGraphicsPipeline(
					api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
					vertMod: vertMod, fragMod: fragMod, mode: 3, samples: msaaSamples
				);
				overlayLinePipeline: VkPipelines:createGraphicsPipeline(
					api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
					vertMod: vertMod, fragMod: fragMod, mode: 4, samples: msaaSamples
				);
			}
			if { pipeline == 0 && !isOffscreen } then {
				api:diagMessage: 'vkCreateGraphicsPipelines failed';
				destroy();
				return false;
			}
		}
		if { isOffscreen && hasAttr2 } then {
			blendPipeline: VkPipelines:createGraphicsPipeline(
				api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
				vertMod: vertMod, fragMod: fragMod, mode: 1, samples: msaaSamples
			);
		}
		if { pipeline == 0 && blendPipeline == 0 } then {
			api:diagMessage: 'vkCreateGraphicsPipelines failed';
			destroy();
			return false;
		}
		if { !createCmdAndSync() } then { destroy(); return false; }
		frameScratch: CStructBuf(bytes: 512);
		gridParams: CStructBuf(bytes: 64);
		if { frameScratch:addr() == 0 || gridParams:addr() == 0 } then { destroy(); return false; }
		active: true;
		return true;
	}

	## Configures the 2D overlay pipeline and fullscreen quad vertex buffer.
	Function of Boolean is setOverlayPipeline(
		Int is vertSpvPtr, Int is vertSpvBytes, Int is fragSpvPtr, Int is fragSpvBytes, Int is quadPtr, Int is quadBytes
	){
		if { device == 0 || renderPass == 0 || vertSpvPtr == 0 || vertSpvBytes <= 0 || fragSpvPtr == 0 || fragSpvBytes <= 0 || quadPtr == 0 || quadBytes <= 0 } then {
			return false;
		}
		overlayVBuf: destroyObj(fnPtr: api:destroyBuf, handle: overlayVBuf);
		overlayVMem: destroyObj(fnPtr: api:freeMem, handle: overlayVMem);
		overlayPipeline: destroyObj(fnPtr: api:destroyPipe, handle: overlayPipeline);
		overlayPipeLayout: destroyObj(fnPtr: api:destroyPipeLayout, handle: overlayPipeLayout);
		overlaySampler: destroyObj(fnPtr: api:destroySampler, handle: overlaySampler);
		overlayDescPool: destroyObj(fnPtr: api:destroyDescPool, handle: overlayDescPool);
		overlayDescLayout: destroyObj(fnPtr: api:destroyDescLayout, handle: overlayDescLayout);
		overlayFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: overlayFragMod);
		overlayVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: overlayVertMod);
		overlayDescSet: 0;

		overlayVertMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: vertSpvPtr, codeBytes: vertSpvBytes);
		overlayFragMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: fragSpvPtr, codeBytes: fragSpvBytes);
		if { overlayVertMod == 0 || overlayFragMod == 0 } then { return false; }

		local CStructBuf is dslb: (bytes: 24);
		dslb:setI32(offset: 4, val: VkConsts:DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER);
		dslb:setI32(offset: 8, val: 1);
		dslb:setI32(offset: 12, val: VkConsts:SHADER_STAGE_FRAGMENT_BIT);
		local CStructBuf is dslci: (bytes: 32);
		dslci:setI32(offset: 0, val: VkConsts:STYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO);
		dslci:setI32(offset: 20, val: 1);
		dslci:setI64(offset: 24, val: dslb:addr());
		local CStructBuf is outH: (bytes: 8);
		local Int is rc1: DynLib:callI32_4(fnPtr: api:createDescLayout, a0: device, a1: dslci:addr(), a2: 0, a3: outH:addr());
		dslci:free();
		dslb:free();
		if { rc1 != VkConsts:SUCCESS } then { outH:free(); return false; }
		overlayDescLayout: outH:getI64(offset: 0);

		local CStructBuf is dps: (bytes: 8);
		dps:setI32(offset: 0, val: VkConsts:DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER);
		dps:setI32(offset: 4, val: 1);
		local CStructBuf is dpci: (bytes: 40);
		dpci:setI32(offset: 0, val: VkConsts:STYPE_DESCRIPTOR_POOL_CREATE_INFO);
		dpci:setI32(offset: 20, val: 1);
		dpci:setI32(offset: 24, val: 1);
		dpci:setI64(offset: 32, val: dps:addr());
		outH:zero();
		local Int is rc2: DynLib:callI32_4(fnPtr: api:createDescPool, a0: device, a1: dpci:addr(), a2: 0, a3: outH:addr());
		dpci:free();
		dps:free();
		if { rc2 != VkConsts:SUCCESS } then { outH:free(); return false; }
		overlayDescPool: outH:getI64(offset: 0);

		local CStructBuf is setLayoutPtr: (bytes: 8);
		setLayoutPtr:setI64(offset: 0, val: overlayDescLayout);
		local CStructBuf is dsai: (bytes: 40);
		dsai:setI32(offset: 0, val: VkConsts:STYPE_DESCRIPTOR_SET_ALLOCATE_INFO);
		dsai:setI64(offset: 16, val: overlayDescPool);
		dsai:setI32(offset: 24, val: 1);
		dsai:setI64(offset: 32, val: setLayoutPtr:addr());
		outH:zero();
		local Int is rc3: DynLib:callI32_3(fnPtr: api:allocDescSets, a0: device, a1: dsai:addr(), a2: outH:addr());
		dsai:free();
		if { rc3 != VkConsts:SUCCESS } then { setLayoutPtr:free(); outH:free(); return false; }
		overlayDescSet: outH:getI64(offset: 0);

		local CStructBuf is smci: (bytes: 80);
		smci:setI32(offset: 0, val: VkConsts:STYPE_SAMPLER_CREATE_INFO);
		smci:setI32(offset: 20, val: VkConsts:FILTER_LINEAR);
		smci:setI32(offset: 24, val: VkConsts:FILTER_LINEAR);
		smci:setI32(offset: 32, val: VkConsts:SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
		smci:setI32(offset: 36, val: VkConsts:SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
		smci:setI32(offset: 40, val: VkConsts:SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
		outH:zero();
		local Int is rc4: DynLib:callI32_4(fnPtr: api:createSampler, a0: device, a1: smci:addr(), a2: 0, a3: outH:addr());
		smci:free();
		if { rc4 != VkConsts:SUCCESS } then { setLayoutPtr:free(); outH:free(); return false; }
		overlaySampler: outH:getI64(offset: 0);

		local CStructBuf is oplci: (bytes: 48);
		oplci:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_LAYOUT_CREATE_INFO);
		oplci:setI32(offset: 20, val: 1);
		oplci:setI64(offset: 24, val: setLayoutPtr:addr());
		outH:zero();
		local Int is rc5: DynLib:callI32_4(fnPtr: api:createPipeLayout, a0: device, a1: oplci:addr(), a2: 0, a3: outH:addr());
		oplci:free();
		setLayoutPtr:free();
		if { rc5 != VkConsts:SUCCESS } then { outH:free(); return false; }
		overlayPipeLayout: outH:getI64(offset: 0);
		outH:free();

		overlayPipeline: VkPipelines:createGraphicsPipeline(
			api: api, dev: device, renderPass: renderPass, pipeLayout: overlayPipeLayout,
			vertMod: overlayVertMod, fragMod: overlayFragMod, mode: 2
		);
		if { overlayPipeline == 0 } then { return false; }
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: quadBytes,
			usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: quadPtr
		);
		if { vb:length() < 2 } then { return false; }
		overlayVBuf: vb:get(index: 0, default: 0);
		overlayVMem: vb:get(index: 1, default: 0);
		return true;
	}

	## Uploads vertex and index buffers for the primary mesh (negative [idxCount] uploads the blend mesh).
	Function of Boolean is setMesh(Int is vertPtr, Int is vertBytes, Int is idxPtr, Int is idxBytes, Int is idxCount){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		if { idxCount < 0 } then {
			return setBlendMesh(vertPtr: vertPtr, vertBytes: vertBytes, idxPtr: idxPtr, idxBytes: idxBytes, idxCount: 0 - idxCount);
		}
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		vertexBuf: destroyObj(fnPtr: api:destroyBuf, handle: vertexBuf);
		vertexMem: destroyObj(fnPtr: api:freeMem, handle: vertexMem);
		indexBuf: destroyObj(fnPtr: api:destroyBuf, handle: indexBuf);
		indexMem: destroyObj(fnPtr: api:freeMem, handle: indexMem);
		indexCount: 0;
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		vertexBuf: vb:get(index: 0, default: 0);
		vertexMem: vb:get(index: 1, default: 0);
		local [Int] is ib: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: idxBytes, usage: VkConsts:BUFFER_USAGE_INDEX_BUFFER_BIT, dataPtr: idxPtr
		);
		if { ib:length() < 2 } then { return false; }
		indexBuf: ib:get(index: 0, default: 0);
		indexMem: ib:get(index: 1, default: 0);
		indexCount: idxCount;
		return true;
	}

	## Uploads vertex and index buffers for the secondary translucent blend mesh.
	Function of Boolean is setBlendMesh(Int is vertPtr, Int is vertBytes, Int is idxPtr, Int is idxBytes, Int is idxCount){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		blendVBuf: destroyObj(fnPtr: api:destroyBuf, handle: blendVBuf);
		blendVMem: destroyObj(fnPtr: api:freeMem, handle: blendVMem);
		blendIBuf: destroyObj(fnPtr: api:destroyBuf, handle: blendIBuf);
		blendIMem: destroyObj(fnPtr: api:freeMem, handle: blendIMem);
		blendIndexCount: 0;
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		blendVBuf: vb:get(index: 0, default: 0);
		blendVMem: vb:get(index: 1, default: 0);
		local [Int] is ib: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: idxBytes, usage: VkConsts:BUFFER_USAGE_INDEX_BUFFER_BIT, dataPtr: idxPtr
		);
		if { ib:length() < 2 } then { return false; }
		blendIBuf: ib:get(index: 0, default: 0);
		blendIMem: ib:get(index: 1, default: 0);
		blendIndexCount: idxCount;
		return true;
	}

	## Uploads a 24-byte/vertex (`xyz + rgb`) vertex buffer for 3D line-list rendering (pass `0` to clear).
	Function of Boolean is setLines(Int is vertPtr, Int is vertBytes, Int is vertCount){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		lineVBuf: destroyObj(fnPtr: api:destroyBuf, handle: lineVBuf);
		lineVMem: destroyObj(fnPtr: api:freeMem, handle: lineVMem);
		lineVertCount: 0;
		if { vertPtr == 0 || vertBytes <= 0 || vertCount <= 0 } then { return true; }
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		lineVBuf: vb:get(index: 0, default: 0);
		lineVMem: vb:get(index: 1, default: 0);
		lineVertCount: vertCount;
		return true;
	}

	## Uploads a 24-byte/vertex (`xyz + rgb`) vertex buffer for always-on-top 3D overlay lines (pass `0` to clear).
	Function of Boolean is setOverlayLines(Int is vertPtr, Int is vertBytes, Int is vertCount){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		overlayLineVBuf: destroyObj(fnPtr: api:destroyBuf, handle: overlayLineVBuf);
		overlayLineVMem: destroyObj(fnPtr: api:freeMem, handle: overlayLineVMem);
		overlayLineVertCount: 0;
		if { vertPtr == 0 || vertBytes <= 0 || vertCount <= 0 } then { return true; }
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		overlayLineVBuf: vb:get(index: 0, default: 0);
		overlayLineVMem: vb:get(index: 1, default: 0);
		overlayLineVertCount: vertCount;
		return true;
	}

	## Sets the alpha opacity (`0.0..1.0`) for always-on-top overlay lines when an alpha fragment shader is active.
	Function of Boolean is setOverlayLineAlpha(Float is alpha){
		overlayLineAlpha: if({ alpha < 0.0 }, { 0.0 }, { if({ alpha > 1.0 }, { 1.0 }, { alpha }) });
		return true;
	}

	## Replaces the overlay line fragment shader (e.g. `ShaderPresets:colorAlpha()`) to support translucent grid opacity.
	Function of Boolean is setOverlayLineShader(Int is fragSpvPtr, Int is fragSpvBytes){
		if { device == 0 || renderPass == 0 || vertMod == 0 || pipeLayout == 0 || fragSpvPtr == 0 || fragSpvBytes <= 0 } then {
			return false;
		}
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		overlayLinePipeline: destroyObj(fnPtr: api:destroyPipe, handle: overlayLinePipeline);
		overlayLineFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: overlayLineFragMod);
		overlayLineFragMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: fragSpvPtr, codeBytes: fragSpvBytes);
		if { overlayLineFragMod == 0 } then { return false; }
		overlayLinePipeline: VkPipelines:createGraphicsPipeline(
			api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
			vertMod: vertMod, fragMod: overlayLineFragMod, mode: 4, samples: msaaSamples
		);
		return overlayLinePipeline != 0;
	}

	## Configures the 3D alpha-blended translucent triangle pipeline (`xyz + rgba`, 28 bytes/vertex).
	Function of Boolean is setTranslucentPipeline(Int is vertSpvPtr, Int is vertSpvBytes, Int is fragSpvPtr, Int is fragSpvBytes){
		if { device == 0 || renderPass == 0 || pipeLayout == 0 || vertSpvPtr == 0 || fragSpvPtr == 0 } then { return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		transPipeline: destroyObj(fnPtr: api:destroyPipe, handle: transPipeline);
		transVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: transVertMod);
		transFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: transFragMod);
		transVertMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: vertSpvPtr, codeBytes: vertSpvBytes);
		transFragMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: fragSpvPtr, codeBytes: fragSpvBytes);
		if { transVertMod == 0 || transFragMod == 0 } then { return false; }
		transPipeline: VkPipelines:createGraphicsPipeline(
			api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
			vertMod: transVertMod, fragMod: transFragMod, mode: 6, samples: msaaSamples
		);
		return transPipeline != 0;
	}

	## Configures the two-pass 3D falloff-grid line pipelines (visible `LESS_OR_EQUAL` + occluded show-through `GREATER`).
	Function of Boolean is setGridFalloffPipeline(Int is vertSpvPtr, Int is vertSpvBytes, Int is fragSpvPtr, Int is fragSpvBytes){
		if { device == 0 || renderPass == 0 || pipeLayout == 0 || vertSpvPtr == 0 || fragSpvPtr == 0 } then { return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		gridVisPipeline: destroyObj(fnPtr: api:destroyPipe, handle: gridVisPipeline);
		gridOccPipeline: destroyObj(fnPtr: api:destroyPipe, handle: gridOccPipeline);
		gridVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridVertMod);
		gridFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridFragMod);
		gridVertMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: vertSpvPtr, codeBytes: vertSpvBytes);
		gridFragMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: fragSpvPtr, codeBytes: fragSpvBytes);
		if { gridVertMod == 0 || gridFragMod == 0 } then {
			gridVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridVertMod);
			gridFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridFragMod);
			return false;
		}
		gridVisPipeline: VkPipelines:createGraphicsPipeline(
			api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
			vertMod: gridVertMod, fragMod: gridFragMod, mode: 7, samples: msaaSamples
		);
		gridOccPipeline: VkPipelines:createGraphicsPipeline(
			api: api, dev: device, renderPass: renderPass, pipeLayout: pipeLayout,
			vertMod: gridVertMod, fragMod: gridFragMod, mode: 8, samples: msaaSamples
		);
		if { gridVisPipeline == 0 || gridOccPipeline == 0 } then {
			gridVisPipeline: destroyObj(fnPtr: api:destroyPipe, handle: gridVisPipeline);
			gridOccPipeline: destroyObj(fnPtr: api:destroyPipe, handle: gridOccPipeline);
			gridVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridVertMod);
			gridFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridFragMod);
			return false;
		}
		return true;
	}

	## Updates the 3D falloff-grid fragment shader push-constant parameters.
	Function is setGridFalloffParams(
		Float is eyeX, Float is eyeY, Float is eyeZ, Float is bandDepth,
		Float is fwdX, Float is fwdY, Float is fwdZ, Float is invNear,
		Float is focusX, Float is focusY, Float is focusZ, Float is invFar,
		Float is alphaScale, Float is invRadSq, Float is occludedScale: 0.28
	){
		gridParams:setF32(offset: 0, val: eyeX);
		gridParams:setF32(offset: 4, val: eyeY);
		gridParams:setF32(offset: 8, val: eyeZ);
		gridParams:setF32(offset: 12, val: bandDepth);
		gridParams:setF32(offset: 16, val: fwdX);
		gridParams:setF32(offset: 20, val: fwdY);
		gridParams:setF32(offset: 24, val: fwdZ);
		gridParams:setF32(offset: 28, val: invNear);
		gridParams:setF32(offset: 32, val: focusX);
		gridParams:setF32(offset: 36, val: focusY);
		gridParams:setF32(offset: 40, val: focusZ);
		gridParams:setF32(offset: 44, val: invFar);
		gridParams:setF32(offset: 48, val: alphaScale);
		gridParams:setF32(offset: 52, val: invRadSq);
		gridParams:setF32(offset: 56, val: 0.0);
		gridParams:setF32(offset: 60, val: 0.0);
		gridAlphaBase: alphaScale;
		gridOccludedScale: occludedScale;
	}

	## Uploads 28-byte/vertex (`xyz + rgba`) vertex and uint16 index buffers for alpha-blended 3D triangles (pass `0` to clear).
	Function of Boolean is setTranslucentMesh(Int is vertPtr, Int is vertBytes, Int is idxPtr, Int is idxBytes, Int is idxCount){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		transVBuf: destroyObj(fnPtr: api:destroyBuf, handle: transVBuf);
		transVMem: destroyObj(fnPtr: api:freeMem, handle: transVMem);
		transIBuf: destroyObj(fnPtr: api:destroyBuf, handle: transIBuf);
		transIMem: destroyObj(fnPtr: api:freeMem, handle: transIMem);
		transIndexCount: 0;
		if { vertPtr == 0 || vertBytes <= 0 || idxPtr == 0 || idxBytes <= 0 || idxCount <= 0 } then { return true; }
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		transVBuf: vb:get(index: 0, default: 0);
		transVMem: vb:get(index: 1, default: 0);
		local [Int] is ib: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: idxBytes, usage: VkConsts:BUFFER_USAGE_INDEX_BUFFER_BIT, dataPtr: idxPtr
		);
		if { ib:length() < 2 } then { return false; }
		transIBuf: ib:get(index: 0, default: 0);
		transIMem: ib:get(index: 1, default: 0);
		transIndexCount: idxCount;
		return true;
	}

	## Uploads vertex and index buffers for selected-object GPU silhouette masking (pass `0` to clear).
	Function of Boolean is setSelectionMesh(Int is vertPtr, Int is vertBytes, Int is idxPtr, Int is idxBytes, Int is idxCount){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		selVBuf: destroyObj(fnPtr: api:destroyBuf, handle: selVBuf);
		selVMem: destroyObj(fnPtr: api:freeMem, handle: selVMem);
		selIBuf: destroyObj(fnPtr: api:destroyBuf, handle: selIBuf);
		selIMem: destroyObj(fnPtr: api:freeMem, handle: selIMem);
		selIndexCount: 0;
		if { vertPtr == 0 || vertBytes <= 0 || idxPtr == 0 || idxBytes <= 0 || idxCount <= 0 } then { return true; }
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		selVBuf: vb:get(index: 0, default: 0);
		selVMem: vb:get(index: 1, default: 0);
		local [Int] is ib: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: idxBytes, usage: VkConsts:BUFFER_USAGE_INDEX_BUFFER_BIT, dataPtr: idxPtr
		);
		if { ib:length() < 2 } then { return false; }
		selIBuf: ib:get(index: 0, default: 0);
		selIMem: ib:get(index: 1, default: 0);
		selIndexCount: idxCount;
		return true;
	}

	## Configures the RGBA accent color and pixel radius for the GPU selection outer-edge outline pass.
	Function of Boolean is setSelectionOutline(Float is r, Float is g, Float is b, Float is a: 1.0, Float is radiusPx: 1.8){
		selR: r;
		selG: g;
		selB: b;
		selA: a;
		selRadiusPx: if({ radiusPx > 0.25 }, { radiusPx }, { 1.8 });
		return true;
	}

	local Function is updateEdgeDescriptor(){
		if { device == 0 || edgeDescSet == 0 || edgeSampler == 0 || offMaskView == 0 } then { return; }
		local CStructBuf is dii: (bytes: 24);
		dii:setI64(offset: 0, val: edgeSampler);
		dii:setI64(offset: 8, val: offMaskView);
		dii:setI32(offset: 16, val: VkConsts:IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
		local CStructBuf is wds: (bytes: 64);
		wds:setI32(offset: 0, val: VkConsts:STYPE_WRITE_DESCRIPTOR_SET);
		wds:setI64(offset: 16, val: edgeDescSet);
		wds:setI32(offset: 32, val: 1);
		wds:setI32(offset: 36, val: VkConsts:DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER);
		wds:setI64(offset: 40, val: dii:addr());
		DynLib:callVoid_5(fnPtr: api:updateDescSets, a0: device, a1: 1, a2: wds:addr(), a3: 0, a4: 0);
		wds:free();
		dii:free();
	}

	local Function of Boolean is ensureMaskTarget(Int is w, Int is h){
		if { maskRenderPass == 0 || w <= 0 || h <= 0 } then { return true; }
		offMaskFb: destroyObj(fnPtr: api:destroyFb, handle: offMaskFb);
		offMaskView: destroyObj(fnPtr: api:destroyImgView, handle: offMaskView);
		offMaskImg: destroyObj(fnPtr: api:destroyImg, handle: offMaskImg);
		offMaskMem: destroyObj(fnPtr: api:freeMem, handle: offMaskMem);
		local [Int] is mRes: VkResources:createImage2D(
			api: api, phys: phys, dev: device, w: w, h: h, format: colorFormat,
			usage: VkConsts:IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VkConsts:IMAGE_USAGE_SAMPLED_BIT,
			aspectMask: VkConsts:IMAGE_ASPECT_COLOR_BIT
		);
		if { mRes:length() < 3 } then { return false; }
		offMaskImg: mRes:get(index: 0, default: 0);
		offMaskMem: mRes:get(index: 1, default: 0);
		offMaskView: mRes:get(index: 2, default: 0);
		offMaskFb: VkResources:createFramebuffer(api: api, dev: device, renderPass: maskRenderPass, colorView: offMaskView, depthView: 0, w: w, h: h);
		if { offMaskFb == 0 } then { return false; }
		updateEdgeDescriptor();
		return true;
	}

	local Function is destroyEdgePipelineResources(){
		edgeQuadBuf: destroyObj(fnPtr: api:destroyBuf, handle: edgeQuadBuf);
		edgeQuadMem: destroyObj(fnPtr: api:freeMem, handle: edgeQuadMem);
		edgePipeline: destroyObj(fnPtr: api:destroyPipe, handle: edgePipeline);
		edgePipeLayout: destroyObj(fnPtr: api:destroyPipeLayout, handle: edgePipeLayout);
		edgeSampler: destroyObj(fnPtr: api:destroySampler, handle: edgeSampler);
		edgeDescPool: destroyObj(fnPtr: api:destroyDescPool, handle: edgeDescPool);
		edgeDescLayout: destroyObj(fnPtr: api:destroyDescLayout, handle: edgeDescLayout);
		edgeFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: edgeFragMod);
		edgeVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: edgeVertMod);
		edgeDescSet: 0;
		maskPipeline: destroyObj(fnPtr: api:destroyPipe, handle: maskPipeline);
		offMaskFb: destroyObj(fnPtr: api:destroyFb, handle: offMaskFb);
		offMaskView: destroyObj(fnPtr: api:destroyImgView, handle: offMaskView);
		offMaskImg: destroyObj(fnPtr: api:destroyImg, handle: offMaskImg);
		offMaskMem: destroyObj(fnPtr: api:freeMem, handle: offMaskMem);
		maskRenderPass: destroyObj(fnPtr: api:destroyRenderPass, handle: maskRenderPass);
	}

	local Function of Boolean is createEdgeDescriptors(){
		local CStructBuf is dslb: (bytes: 24);
		dslb:setI32(offset: 4, val: VkConsts:DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER);
		dslb:setI32(offset: 8, val: 1);
		dslb:setI32(offset: 12, val: VkConsts:SHADER_STAGE_FRAGMENT_BIT);
		local CStructBuf is dslci: (bytes: 32);
		dslci:setI32(offset: 0, val: VkConsts:STYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO);
		dslci:setI32(offset: 20, val: 1);
		dslci:setI64(offset: 24, val: dslb:addr());
		local CStructBuf is outH: (bytes: 8);
		local Int is rc1: DynLib:callI32_4(fnPtr: api:createDescLayout, a0: device, a1: dslci:addr(), a2: 0, a3: outH:addr());
		dslci:free();
		dslb:free();
		if { rc1 != VkConsts:SUCCESS } then { outH:free(); return false; }
		edgeDescLayout: outH:getI64(offset: 0);

		local CStructBuf is dps: (bytes: 8);
		dps:setI32(offset: 0, val: VkConsts:DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER);
		dps:setI32(offset: 4, val: 1);
		local CStructBuf is dpci: (bytes: 40);
		dpci:setI32(offset: 0, val: VkConsts:STYPE_DESCRIPTOR_POOL_CREATE_INFO);
		dpci:setI32(offset: 20, val: 1);
		dpci:setI32(offset: 24, val: 1);
		dpci:setI64(offset: 32, val: dps:addr());
		outH:zero();
		local Int is rc2: DynLib:callI32_4(fnPtr: api:createDescPool, a0: device, a1: dpci:addr(), a2: 0, a3: outH:addr());
		dpci:free();
		dps:free();
		if { rc2 != VkConsts:SUCCESS } then { outH:free(); return false; }
		edgeDescPool: outH:getI64(offset: 0);

		local CStructBuf is setLayoutPtr: (bytes: 8);
		setLayoutPtr:setI64(offset: 0, val: edgeDescLayout);
		local CStructBuf is dsai: (bytes: 40);
		dsai:setI32(offset: 0, val: VkConsts:STYPE_DESCRIPTOR_SET_ALLOCATE_INFO);
		dsai:setI64(offset: 16, val: edgeDescPool);
		dsai:setI32(offset: 24, val: 1);
		dsai:setI64(offset: 32, val: setLayoutPtr:addr());
		outH:zero();
		local Int is rc3: DynLib:callI32_3(fnPtr: api:allocDescSets, a0: device, a1: dsai:addr(), a2: outH:addr());
		dsai:free();
		if { rc3 != VkConsts:SUCCESS } then { setLayoutPtr:free(); outH:free(); return false; }
		edgeDescSet: outH:getI64(offset: 0);

		local CStructBuf is smci: (bytes: 80);
		smci:setI32(offset: 0, val: VkConsts:STYPE_SAMPLER_CREATE_INFO);
		smci:setI32(offset: 20, val: VkConsts:FILTER_LINEAR);
		smci:setI32(offset: 24, val: VkConsts:FILTER_LINEAR);
		smci:setI32(offset: 32, val: VkConsts:SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
		smci:setI32(offset: 36, val: VkConsts:SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
		smci:setI32(offset: 40, val: VkConsts:SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
		outH:zero();
		local Int is rc4: DynLib:callI32_4(fnPtr: api:createSampler, a0: device, a1: smci:addr(), a2: 0, a3: outH:addr());
		smci:free();
		if { rc4 != VkConsts:SUCCESS } then { setLayoutPtr:free(); outH:free(); return false; }
		edgeSampler: outH:getI64(offset: 0);

		local CStructBuf is pcr: (bytes: 12);
		pcr:setI32(offset: 0, val: VkConsts:SHADER_STAGE_FRAGMENT_BIT);
		pcr:setI32(offset: 4, val: 0);
		pcr:setI32(offset: 8, val: 32);
		local CStructBuf is eplci: (bytes: 48);
		eplci:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_LAYOUT_CREATE_INFO);
		eplci:setI32(offset: 20, val: 1);
		eplci:setI64(offset: 24, val: setLayoutPtr:addr());
		eplci:setI32(offset: 32, val: 1);
		eplci:setI64(offset: 40, val: pcr:addr());
		outH:zero();
		local Int is rc5: DynLib:callI32_4(fnPtr: api:createPipeLayout, a0: device, a1: eplci:addr(), a2: 0, a3: outH:addr());
		eplci:free();
		pcr:free();
		setLayoutPtr:free();
		if { rc5 != VkConsts:SUCCESS } then { outH:free(); return false; }
		edgePipeLayout: outH:getI64(offset: 0);
		outH:free();
		return true;
	}

	## Configures the GPU selection mask pass and fullscreen outer-edge outline shader pipeline.
	Function of Boolean is setEdgeOutlinePipeline(Int is vertSpvPtr, Int is vertSpvBytes, Int is fragSpvPtr, Int is fragSpvBytes){
		if { device == 0 || renderPass == 0 || vertMod == 0 || fragMod == 0 || pipeLayout == 0 } then { return false; }
		if { vertSpvPtr == 0 || vertSpvBytes <= 0 || fragSpvPtr == 0 || fragSpvBytes <= 0 } then { return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		destroyEdgePipelineResources();

		maskRenderPass: VkPipelines:createMaskRenderPass(api: api, dev: device, colorFormat: colorFormat);
		if { maskRenderPass == 0 } then { return false; }
		maskPipeline: VkPipelines:createGraphicsPipeline(
			api: api, dev: device, renderPass: maskRenderPass, pipeLayout: pipeLayout,
			vertMod: vertMod, fragMod: fragMod, mode: 5
		);
		if { maskPipeline == 0 } then { destroyEdgePipelineResources(); return false; }

		edgeVertMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: vertSpvPtr, codeBytes: vertSpvBytes);
		edgeFragMod: VkPipelines:createShaderModule(api: api, dev: device, codePtr: fragSpvPtr, codeBytes: fragSpvBytes);
		if { edgeVertMod == 0 || edgeFragMod == 0 } then { destroyEdgePipelineResources(); return false; }
		if { !createEdgeDescriptors() } then { destroyEdgePipelineResources(); return false; }

		edgePipeline: VkPipelines:createGraphicsPipeline(
			api: api, dev: device, renderPass: renderPass, pipeLayout: edgePipeLayout,
			vertMod: edgeVertMod, fragMod: edgeFragMod, mode: 2, samples: msaaSamples
		);
		if { edgePipeline == 0 } then { destroyEdgePipelineResources(); return false; }

		local CStructBuf is q: (bytes: 96);
		q:setF32(offset: 0, val: -1.0); q:setF32(offset: 4, val: -1.0); q:setF32(offset: 8, val: 0.0); q:setF32(offset: 12, val: 0.0);
		q:setF32(offset: 16, val: 1.0); q:setF32(offset: 20, val: -1.0); q:setF32(offset: 24, val: 1.0); q:setF32(offset: 28, val: 0.0);
		q:setF32(offset: 32, val: 1.0); q:setF32(offset: 36, val: 1.0); q:setF32(offset: 40, val: 1.0); q:setF32(offset: 44, val: 1.0);
		q:setF32(offset: 48, val: -1.0); q:setF32(offset: 52, val: -1.0); q:setF32(offset: 56, val: 0.0); q:setF32(offset: 60, val: 0.0);
		q:setF32(offset: 64, val: 1.0); q:setF32(offset: 68, val: 1.0); q:setF32(offset: 72, val: 1.0); q:setF32(offset: 76, val: 1.0);
		q:setF32(offset: 80, val: -1.0); q:setF32(offset: 84, val: 1.0); q:setF32(offset: 88, val: 0.0); q:setF32(offset: 92, val: 1.0);
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: 96, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: q:addr()
		);
		q:free();
		if { vb:length() < 2 } then { destroyEdgePipelineResources(); return false; }
		edgeQuadBuf: vb:get(index: 0, default: 0);
		edgeQuadMem: vb:get(index: 1, default: 0);
		if { offW > 0 && offH > 0 } then {
			if { !ensureMaskTarget(w: offW, h: offH) } then { destroyEdgePipelineResources(); return false; }
		}
		return true;
	}

	## Sets clear color.
	Function of Boolean is setClearColor(Float is r, Float is g, Float is b, Float is a){
		clearR: r;
		clearG: g;
		clearB: b;
		clearA: a;
		return true;
	}

	## Sets constrained 3D viewport/scissor.
	Function of Boolean is setViewport(Int is x, Int is y, Int is w, Int is h){
		vpX: x;
		vpY: y;
		vpW: if({ w > 0 }, { w }, { 0 });
		vpH: if({ h > 0 }, { h }, { 0 });
		return true;
	}

	## Stages an ARGB8888 2D overlay (or sets offscreen readback destination pointer).
	Function of Boolean is setOverlay(Int is pixelsAddr, Int is w, Int is h){
		if { device == 0 || pixelsAddr == 0 || w <= 0 || h <= 0 } then { return false; }
		if { isOffscreen } then {
			offOutPtr: pixelsAddr;
			return true;
		}
		if { overlayDescSet == 0 } then { return false; }
		local Int is needed: w * h * 4;
		if { needed > overlayCpuBytes } then {
			local Int is next: Mem:realloc(ptr: overlayCpuBuf, bytes: needed);
			if { next == 0 } then { return false; }
			overlayCpuBuf: next;
			overlayCpuBytes: needed;
		}
		Mem:copy(dst: overlayCpuBuf, src: pixelsAddr, bytes: needed);
		overlayW: w;
		overlayH: h;
		overlayDirty: true;
		overlayReady: true;
		return true;
	}

	local Function of Boolean is ensureOverlayResources(Int is w, Int is h){
		if { overlayImg != 0 && overlayImgW == w && overlayImgH == h } then { return true; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		overlayView: destroyObj(fnPtr: api:destroyImgView, handle: overlayView);
		overlayImg: destroyObj(fnPtr: api:destroyImg, handle: overlayImg);
		overlayMem: destroyObj(fnPtr: api:freeMem, handle: overlayMem);
		times 2 { (Int is f)
			overlayStageBufs:set(index: f, item: destroyObj(fnPtr: api:destroyBuf, handle: overlayStageBufs:get(index: f, default: 0)));
			overlayStageMems:set(index: f, item: destroyObj(fnPtr: api:freeMem, handle: overlayStageMems:get(index: f, default: 0)));
		}
		local Int is byteSize: w * h * 4;
		local Int is f: 0;
		while { f < 2 } {
			local [Int] is st: VkResources:createBuffer(
				api: api, phys: phys, dev: device, size: byteSize, usage: VkConsts:BUFFER_USAGE_TRANSFER_SRC_BIT, dataPtr: 0
			);
			if { st:length() < 2 } then { return false; }
			overlayStageBufs:set(index: f, item: st:get(index: 0, default: 0));
			overlayStageMems:set(index: f, item: st:get(index: 1, default: 0));
			f++;
		}
		local [Int] is imgRes: VkResources:createImage2D(
			api: api, phys: phys, dev: device, w: w, h: h, format: colorFormat,
			usage: VkConsts:IMAGE_USAGE_TRANSFER_DST_BIT | VkConsts:IMAGE_USAGE_SAMPLED_BIT,
			aspectMask: VkConsts:IMAGE_ASPECT_COLOR_BIT
		);
		if { imgRes:length() < 3 } then { return false; }
		overlayImg: imgRes:get(index: 0, default: 0);
		overlayMem: imgRes:get(index: 1, default: 0);
		overlayView: imgRes:get(index: 2, default: 0);

		local CStructBuf is dii: (bytes: 24);
		dii:setI64(offset: 0, val: overlaySampler);
		dii:setI64(offset: 8, val: overlayView);
		dii:setI32(offset: 16, val: VkConsts:IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
		local CStructBuf is wds: (bytes: 64);
		wds:setI32(offset: 0, val: VkConsts:STYPE_WRITE_DESCRIPTOR_SET);
		wds:setI64(offset: 16, val: overlayDescSet);
		wds:setI32(offset: 32, val: 1);
		wds:setI32(offset: 36, val: VkConsts:DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER);
		wds:setI64(offset: 40, val: dii:addr());
		DynLib:callVoid_5(fnPtr: api:updateDescSets, a0: device, a1: 1, a2: wds:addr(), a3: 0, a4: 0);
		wds:free();
		dii:free();
		overlayImgW: w;
		overlayImgH: h;
		overlayImgLayout: VkConsts:IMAGE_LAYOUT_UNDEFINED;
		return true;
	}

	local Function of Boolean is ensureOffscreenResources(Int is w, Int is h){
		if { offFb != 0 && offW == w && offH == h } then { return true; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		offFb: destroyObj(fnPtr: api:destroyFb, handle: offFb);
		offColorView: destroyObj(fnPtr: api:destroyImgView, handle: offColorView);
		offColorImg: destroyObj(fnPtr: api:destroyImg, handle: offColorImg);
		offColorMem: destroyObj(fnPtr: api:freeMem, handle: offColorMem);
		offMsaaView: destroyObj(fnPtr: api:destroyImgView, handle: offMsaaView);
		offMsaaImg: destroyObj(fnPtr: api:destroyImg, handle: offMsaaImg);
		offMsaaMem: destroyObj(fnPtr: api:freeMem, handle: offMsaaMem);
		offReadBuf: destroyObj(fnPtr: api:destroyBuf, handle: offReadBuf);
		offReadMem: destroyObj(fnPtr: api:freeMem, handle: offReadMem);
		depthView: destroyObj(fnPtr: api:destroyImgView, handle: depthView);
		depthImage: destroyObj(fnPtr: api:destroyImg, handle: depthImage);
		depthMem: destroyObj(fnPtr: api:freeMem, handle: depthMem);

		local [Int] is colRes: VkResources:createImage2D(
			api: api, phys: phys, dev: device, w: w, h: h, format: colorFormat,
			usage: VkConsts:IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VkConsts:IMAGE_USAGE_TRANSFER_SRC_BIT,
			aspectMask: VkConsts:IMAGE_ASPECT_COLOR_BIT, samples: 1
		);
		if { colRes:length() < 3 } then { return false; }
		offColorImg: colRes:get(index: 0, default: 0);
		offColorMem: colRes:get(index: 1, default: 0);
		offColorView: colRes:get(index: 2, default: 0);

		local [Int] is depRes: VkResources:createImage2D(
			api: api, phys: phys, dev: device, w: w, h: h, format: VkConsts:FORMAT_D32_SFLOAT,
			usage: VkConsts:IMAGE_USAGE_DEPTH_STENCIL_ATTACHMENT_BIT,
			aspectMask: VkConsts:IMAGE_ASPECT_DEPTH_BIT, samples: msaaSamples
		);
		if { depRes:length() < 3 } then { return false; }
		depthImage: depRes:get(index: 0, default: 0);
		depthMem: depRes:get(index: 1, default: 0);
		depthView: depRes:get(index: 2, default: 0);

		if { msaaSamples > 1 } then {
			local [Int] is msaaRes: VkResources:createImage2D(
				api: api, phys: phys, dev: device, w: w, h: h, format: colorFormat,
				usage: VkConsts:IMAGE_USAGE_COLOR_ATTACHMENT_BIT,
				aspectMask: VkConsts:IMAGE_ASPECT_COLOR_BIT, samples: msaaSamples
			);
			if { msaaRes:length() < 3 } then { return false; }
			offMsaaImg: msaaRes:get(index: 0, default: 0);
			offMsaaMem: msaaRes:get(index: 1, default: 0);
			offMsaaView: msaaRes:get(index: 2, default: 0);
			offFb: VkResources:createFramebuffer(
				api: api, dev: device, renderPass: renderPass,
				colorView: offMsaaView, depthView: depthView, w: w, h: h, resolveView: offColorView
			);
		} else {
			offFb: VkResources:createFramebuffer(
				api: api, dev: device, renderPass: renderPass,
				colorView: offColorView, depthView: depthView, w: w, h: h
			);
		}
		if { offFb == 0 } then { return false; }
		local [Int] is rb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: w * h * 4, usage: VkConsts:BUFFER_USAGE_TRANSFER_DST_BIT, dataPtr: 0
		);
		if { rb:length() < 2 } then { return false; }
		offReadBuf: rb:get(index: 0, default: 0);
		offReadMem: rb:get(index: 1, default: 0);
		if { !ensureMaskTarget(w: w, h: h) } then { return false; }
		offW: w;
		offH: h;
		return true;
	}

	local Function is recordOverlayUpload(Int is cmd, Int is f){
		local Int is stageMem: overlayStageMems:get(index: f, default: 0);
		local Int is stageBuf: overlayStageBufs:get(index: f, default: 0);
		if { !overlayDirty || overlayCpuBuf == 0 || overlayImg == 0 || stageMem == 0 } then { return; }
		local Int is byteSize: overlayW * overlayH * 4;
		local Int is sc: frameScratch:addr();
		Mem:storeI64(ptr: sc, byteOffset: 0, val: 0);
		if { DynLib:callI32_6(fnPtr: api:mapMem, a0: device, a1: stageMem, a2: 0, a3: byteSize, a4: 0, a5: sc) != VkConsts:SUCCESS } then {
			return;
		}
		local Int is mapped: Mem:loadI64(ptr: sc, byteOffset: 0);
		Mem:copy(dst: mapped, src: overlayCpuBuf, bytes: byteSize);
		DynLib:callVoid_2(fnPtr: api:unmapMem, a0: device, a1: stageMem);

		# Barrier 1 (72 bytes at offset 0)
		frameScratch:zero();
		local Boolean is wasRead: overlayImgLayout == VkConsts:IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
		frameScratch:setI32(offset: 0, val: VkConsts:STYPE_IMAGE_MEMORY_BARRIER);
		frameScratch:setI32(offset: 16, val: if({ wasRead }, { VkConsts:ACCESS_SHADER_READ_BIT }, { 0 }));
		frameScratch:setI32(offset: 20, val: VkConsts:ACCESS_TRANSFER_WRITE_BIT);
		frameScratch:setI32(offset: 24, val: overlayImgLayout);
		frameScratch:setI32(offset: 28, val: VkConsts:IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL);
		frameScratch:setI32(offset: 32, val: VkConsts:QUEUE_FAMILY_IGNORED);
		frameScratch:setI32(offset: 36, val: VkConsts:QUEUE_FAMILY_IGNORED);
		frameScratch:setI64(offset: 40, val: overlayImg);
		frameScratch:setI32(offset: 48, val: VkConsts:IMAGE_ASPECT_COLOR_BIT);
		frameScratch:setI32(offset: 56, val: 1);
		frameScratch:setI32(offset: 64, val: 1);
		local Int is srcStage: if({ wasRead }, { VkConsts:PIPELINE_STAGE_FRAGMENT_SHADER_BIT }, { VkConsts:PIPELINE_STAGE_TOP_OF_PIPE_BIT });
		DynLib:callVoid_10(fnPtr: api:cmdBarrier, a0: cmd, a1: srcStage, a2: VkConsts:PIPELINE_STAGE_TRANSFER_BIT, a3: 0, a4: 0, a5: 0, a6: 0, a7: 0, a8: 1, a9: sc);

		# Copy region (56 bytes at offset 80)
		frameScratch:setI32(offset: 96, val: VkConsts:IMAGE_ASPECT_COLOR_BIT);
		frameScratch:setI32(offset: 108, val: 1);
		frameScratch:setI32(offset: 124, val: overlayW);
		frameScratch:setI32(offset: 128, val: overlayH);
		frameScratch:setI32(offset: 132, val: 1);
		DynLib:callVoid_6(fnPtr: api:cmdCopyBufToImg, a0: cmd, a1: stageBuf, a2: overlayImg, a3: VkConsts:IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, a4: 1, a5: sc + 80);

		# Barrier 2 (reuse offset 0)
		frameScratch:setI32(offset: 16, val: VkConsts:ACCESS_TRANSFER_WRITE_BIT);
		frameScratch:setI32(offset: 20, val: VkConsts:ACCESS_SHADER_READ_BIT);
		frameScratch:setI32(offset: 24, val: VkConsts:IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL);
		frameScratch:setI32(offset: 28, val: VkConsts:IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);
		DynLib:callVoid_10(
			fnPtr: api:cmdBarrier, a0: cmd, a1: VkConsts:PIPELINE_STAGE_TRANSFER_BIT,
			a2: VkConsts:PIPELINE_STAGE_FRAGMENT_SHADER_BIT, a3: 0, a4: 0, a5: 0, a6: 0, a7: 0, a8: 1, a9: sc
		);
		overlayImgLayout: VkConsts:IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL;
		overlayDirty: false;
	}

	## Renders a frame (either WSI present or offscreen readback).
	Function of Boolean is render(Int is mvpPtr, Int is w, Int is h){
		if { device == 0 } then { return false; }
		if { isOffscreen } then {
			return renderToPixels(mvpPtr: mvpPtr, outBgraPtr: offOutPtr, w: w, h: h);
		}
		if { swapchain == 0 } then { return false; }
		if { w > 0 && h > 0 && (w != extentW || h != extentH) } then {
			DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
			if { !createSwapchainResources(reqW: w, reqH: h) } then { return false; }
		}
		local Int is f: curFrame & 1;
		local Int is cmd: cmdBufs:get(index: f, default: 0);
		local Int is fence: inFlightFences:get(index: f, default: 0);
		local Int is imgSem: imgAvailSems:get(index: f, default: 0);
		local Int is doneSem: renderDoneSems:get(index: f, default: 0);
		local Int is sc: frameScratch:addr();
		frameScratch:setI64(offset: 0, val: fence);
		DynLib:callI32_5(fnPtr: api:waitFences, a0: device, a1: 1, a2: sc, a3: VkConsts:TRUE, a4: VkConsts:UINT64_MAX);
		frameScratch:setI32(offset: 8, val: 0);
		local Int is acq: DynLib:callI32_6(fnPtr: api:acquireNextImg, a0: device, a1: swapchain, a2: VkConsts:UINT64_MAX, a3: imgSem, a4: 0, a5: sc + 8);
		local Int is imgIdx: frameScratch:getU32(offset: 8);
		if { acq == VkConsts:ERROR_OUT_OF_DATE_KHR } then {
			DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
			return createSwapchainResources(reqW: w, reqH: h);
		}
		if { acq != VkConsts:SUCCESS && acq != VkConsts:SUBOPTIMAL_KHR } then {
			api:diagMessage: 'vkAcquireNextImageKHR failed';
			return false;
		}
		if { overlayDirty && overlayCpuBuf != 0 && overlayW > 0 && overlayH > 0 } then {
			if { !ensureOverlayResources(w: overlayW, h: overlayH) } then { return false; }
		}
		frameScratch:setI64(offset: 0, val: fence);
		DynLib:callI32_3(fnPtr: api:resetFences, a0: device, a1: 1, a2: sc);
		DynLib:callI32_2(fnPtr: api:resetCmdBuf, a0: cmd, a1: 0);
		frameScratch:zero();
		frameScratch:setI32(offset: 0, val: VkConsts:STYPE_COMMAND_BUFFER_BEGIN_INFO);
		DynLib:callI32_2(fnPtr: api:beginCmdBuf, a0: cmd, a1: sc);

		recordOverlayUpload(cmd: cmd, f: f);
		recordWsiPass(cmd: cmd, imgIdx: imgIdx, mvpPtr: mvpPtr);
		DynLib:callI32_1(fnPtr: api:endCmdBuf, a0: cmd);

		# SubmitInfo (72 bytes at 0), semaphores/cmd/stage/swapchain/imgIdx at 80..128
		frameScratch:zero();
		frameScratch:setI64(offset: 80, val: imgSem);
		frameScratch:setI32(offset: 88, val: VkConsts:PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
		frameScratch:setI64(offset: 96, val: cmd);
		frameScratch:setI64(offset: 104, val: doneSem);
		frameScratch:setI64(offset: 112, val: swapchain);
		frameScratch:setI32(offset: 120, val: imgIdx);
		frameScratch:setI32(offset: 0, val: VkConsts:STYPE_SUBMIT_INFO);
		frameScratch:setI32(offset: 16, val: 1);
		frameScratch:setI64(offset: 24, val: sc + 80);
		frameScratch:setI64(offset: 32, val: sc + 88);
		frameScratch:setI32(offset: 40, val: 1);
		frameScratch:setI64(offset: 48, val: sc + 96);
		frameScratch:setI32(offset: 56, val: 1);
		frameScratch:setI64(offset: 64, val: sc + 104);
		if { DynLib:callI32_4(fnPtr: api:queueSubmit, a0: queue, a1: 1, a2: sc, a3: fence) != VkConsts:SUCCESS } then {
			api:diagMessage: 'vkQueueSubmit failed';
			return false;
		}
		# PresentInfoKHR (64 bytes at 128)
		frameScratch:setI32(offset: 128, val: VkConsts:STYPE_PRESENT_INFO_KHR);
		frameScratch:setI32(offset: 144, val: 1);
		frameScratch:setI64(offset: 152, val: sc + 104);
		frameScratch:setI32(offset: 160, val: 1);
		frameScratch:setI64(offset: 168, val: sc + 112);
		frameScratch:setI64(offset: 176, val: sc + 120);
		local Int is pres: DynLib:callI32_2(fnPtr: api:queuePresent, a0: queue, a1: sc + 128);
		curFrame: (f + 1) & 1;
		if { pres == VkConsts:ERROR_OUT_OF_DATE_KHR || pres == VkConsts:SUBOPTIMAL_KHR } then {
			DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
			return createSwapchainResources(reqW: w, reqH: h);
		}
		return true;
	}

	local Function is recordWsiPass(Int is cmd, Int is imgIdx, Int is mvpPtr){
		local Int is sc: frameScratch:addr();
		frameScratch:zero();
		# Clears (32 bytes at 0), RenderPassBeginInfo (64 bytes at 32)
		frameScratch:setF32(offset: 0, val: clearR);
		frameScratch:setF32(offset: 4, val: clearG);
		frameScratch:setF32(offset: 8, val: clearB);
		frameScratch:setF32(offset: 12, val: clearA);
		frameScratch:setF32(offset: 16, val: 1.0);
		frameScratch:setI32(offset: 32, val: VkConsts:STYPE_RENDER_PASS_BEGIN_INFO);
		frameScratch:setI64(offset: 48, val: renderPass);
		frameScratch:setI64(offset: 56, val: framebuffers:get(index: imgIdx, default: 0));
		frameScratch:setI32(offset: 72, val: extentW);
		frameScratch:setI32(offset: 76, val: extentH);
		frameScratch:setI32(offset: 80, val: 2);
		frameScratch:setI64(offset: 88, val: sc);
		DynLib:callVoid_3(fnPtr: api:cmdBeginRp, a0: cmd, a1: sc + 32, a2: VkConsts:SUBPASS_CONTENTS_INLINE);
		DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: pipeline);

		local Int is sx: 0;
		local Int is sy: 0;
		local Int is sw: extentW;
		local Int is sh: extentH;
		if { vpW > 0 && vpH > 0 } then {
			sx: if({ vpX < 0 }, { 0 }, { vpX });
			sy: if({ vpY < 0 }, { 0 }, { vpY });
			sw: vpW;
			sh: vpH;
			if { sx >= extentW } then { sx: 0; }
			if { sy >= extentH } then { sy: 0; }
			if { sx + sw > extentW } then { sw: extentW - sx; }
			if { sy + sh > extentH } then { sh: extentH - sy; }
		}
		# Viewport (24 bytes at 96), Scissor (16 bytes at 120)
		frameScratch:setF32(offset: 96, val: sx as Float);
		frameScratch:setF32(offset: 100, val: sy as Float);
		frameScratch:setF32(offset: 104, val: sw as Float);
		frameScratch:setF32(offset: 108, val: sh as Float);
		frameScratch:setF32(offset: 112, val: 0.0);
		frameScratch:setF32(offset: 116, val: 1.0);
		frameScratch:setI32(offset: 120, val: sx);
		frameScratch:setI32(offset: 124, val: sy);
		frameScratch:setI32(offset: 128, val: sw);
		frameScratch:setI32(offset: 132, val: sh);
		DynLib:callVoid_4(fnPtr: api:cmdSetVp, a0: cmd, a1: 0, a2: 1, a3: sc + 96);
		DynLib:callVoid_4(fnPtr: api:cmdSetScissor, a0: cmd, a1: 0, a2: 1, a3: sc + 120);
		if { mvpPtr != 0 } then {
			local Int is stg: VkConsts:SHADER_STAGE_VERTEX_BIT | VkConsts:SHADER_STAGE_FRAGMENT_BIT;
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 64, a5: mvpPtr);
		}
		if { vertexBuf != 0 && indexBuf != 0 && indexCount > 0 } then {
			frameScratch:setI64(offset: 144, val: vertexBuf);
			frameScratch:setI64(offset: 152, val: 0);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_4(fnPtr: api:cmdBindIBuf, a0: cmd, a1: indexBuf, a2: 0, a3: VkConsts:INDEX_TYPE_UINT16);
			DynLib:callVoid_6(fnPtr: api:cmdDrawIdx, a0: cmd, a1: indexCount, a2: 1, a3: 0, a4: 0, a5: 0);
		}
		if { linePipeline != 0 && lineVBuf != 0 && lineVertCount > 0 && mvpPtr != 0 } then {
			frameScratch:setI64(offset: 144, val: lineVBuf);
			frameScratch:setI64(offset: 152, val: 0);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: linePipeline);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: lineVertCount, a2: 1, a3: 0, a4: 0);
		}
		if { overlayLinePipeline != 0 && overlayLineVBuf != 0 && overlayLineVertCount > 0 && mvpPtr != 0 } then {
			frameScratch:setI64(offset: 144, val: overlayLineVBuf);
			frameScratch:setI64(offset: 152, val: 0);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: overlayLinePipeline);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: overlayLineVertCount, a2: 1, a3: 0, a4: 0);
		}
		if { overlayReady && overlayImg != 0 && overlayPipeline != 0 && overlayVBuf != 0 && overlayDescSet != 0 } then {
			frameScratch:setF32(offset: 96, val: 0.0);
			frameScratch:setF32(offset: 100, val: 0.0);
			frameScratch:setF32(offset: 104, val: extentW as Float);
			frameScratch:setF32(offset: 108, val: extentH as Float);
			frameScratch:setI32(offset: 120, val: 0);
			frameScratch:setI32(offset: 124, val: 0);
			frameScratch:setI32(offset: 128, val: extentW);
			frameScratch:setI32(offset: 132, val: extentH);
			DynLib:callVoid_4(fnPtr: api:cmdSetVp, a0: cmd, a1: 0, a2: 1, a3: sc + 96);
			DynLib:callVoid_4(fnPtr: api:cmdSetScissor, a0: cmd, a1: 0, a2: 1, a3: sc + 120);
			frameScratch:setI64(offset: 144, val: overlayVBuf);
			frameScratch:setI64(offset: 152, val: 0);
			frameScratch:setI64(offset: 160, val: overlayDescSet);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: overlayPipeline);
			DynLib:callVoid_8(
				fnPtr: api:cmdBindDescSets, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS,
				a2: overlayPipeLayout, a3: 0, a4: 1, a5: sc + 160, a6: 0, a7: 0
			);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: 6, a2: 1, a3: 0, a4: 0);
		}
		DynLib:callVoid_1(fnPtr: api:cmdEndRp, a0: cmd);
	}

	local Function is recordMaskPass(Int is cmd, Int is mvpPtr, Int is w, Int is h){
		local Int is sc: frameScratch:addr();
		frameScratch:zero();
		frameScratch:setI32(offset: 32, val: VkConsts:STYPE_RENDER_PASS_BEGIN_INFO);
		frameScratch:setI64(offset: 48, val: maskRenderPass);
		frameScratch:setI64(offset: 56, val: offMaskFb);
		frameScratch:setI32(offset: 72, val: w);
		frameScratch:setI32(offset: 76, val: h);
		frameScratch:setI32(offset: 80, val: 1);
		frameScratch:setI64(offset: 88, val: sc);
		DynLib:callVoid_3(fnPtr: api:cmdBeginRp, a0: cmd, a1: sc + 32, a2: VkConsts:SUBPASS_CONTENTS_INLINE);

		frameScratch:setF32(offset: 96, val: 0.0);
		frameScratch:setF32(offset: 100, val: 0.0);
		frameScratch:setF32(offset: 104, val: w as Float);
		frameScratch:setF32(offset: 108, val: h as Float);
		frameScratch:setF32(offset: 112, val: 0.0);
		frameScratch:setF32(offset: 116, val: 1.0);
		frameScratch:setI32(offset: 128, val: w);
		frameScratch:setI32(offset: 132, val: h);
		DynLib:callVoid_4(fnPtr: api:cmdSetVp, a0: cmd, a1: 0, a2: 1, a3: sc + 96);
		DynLib:callVoid_4(fnPtr: api:cmdSetScissor, a0: cmd, a1: 0, a2: 1, a3: sc + 120);

		local Int is stg: VkConsts:SHADER_STAGE_VERTEX_BIT | VkConsts:SHADER_STAGE_FRAGMENT_BIT;
		frameScratch:setI64(offset: 144, val: selVBuf);
		frameScratch:setI64(offset: 152, val: 0);
		DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: maskPipeline);
		DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
		DynLib:callVoid_4(fnPtr: api:cmdBindIBuf, a0: cmd, a1: selIBuf, a2: 0, a3: VkConsts:INDEX_TYPE_UINT16);
		DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 128, a5: mvpPtr);
		DynLib:callVoid_6(fnPtr: api:cmdDrawIdx, a0: cmd, a1: selIndexCount, a2: 1, a3: 0, a4: 0, a5: 0);
		DynLib:callVoid_1(fnPtr: api:cmdEndRp, a0: cmd);
	}

	local Function is recordEdgeOutlinePass(Int is cmd, Int is w, Int is h){
		local Int is sc: frameScratch:addr();
		frameScratch:setI64(offset: 144, val: edgeQuadBuf);
		frameScratch:setI64(offset: 152, val: 0);
		frameScratch:setI64(offset: 160, val: edgeDescSet);
		frameScratch:setF32(offset: 224, val: selR);
		frameScratch:setF32(offset: 228, val: selG);
		frameScratch:setF32(offset: 232, val: selB);
		frameScratch:setF32(offset: 236, val: selA);
		frameScratch:setF32(offset: 240, val: selRadiusPx / (w as Float));
		frameScratch:setF32(offset: 244, val: selRadiusPx / (h as Float));
		frameScratch:setF32(offset: 248, val: 0.0);
		frameScratch:setF32(offset: 252, val: 0.0);
		DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: edgePipeline);
		DynLib:callVoid_8(
			fnPtr: api:cmdBindDescSets, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS,
			a2: edgePipeLayout, a3: 0, a4: 1, a5: sc + 160, a6: 0, a7: 0
		);
		DynLib:callVoid_6(
			fnPtr: api:cmdPushConsts, a0: cmd, a1: edgePipeLayout,
			a2: VkConsts:SHADER_STAGE_FRAGMENT_BIT, a3: 0, a4: 32, a5: sc + 224
		);
		DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
		DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: 6, a2: 1, a3: 0, a4: 0);
	}

	## Renders an offscreen frame and copies BGRA8 pixels to [outBgraPtr].
	Function of Boolean is renderToPixels(Int is mvpPtr, Int is outBgraPtr, Int is w, Int is h){
		if { device == 0 || !isOffscreen || outBgraPtr == 0 || w <= 0 || h <= 0 } then { return false; }
		if { !ensureOffscreenResources(w: w, h: h) } then { return false; }
		local Int is cmd: cmdBufs:get(index: 0, default: 0);
		local Int is fence: inFlightFences:get(index: 0, default: 0);
		local Int is sc: frameScratch:addr();
		frameScratch:setI64(offset: 0, val: fence);
		DynLib:callI32_5(fnPtr: api:waitFences, a0: device, a1: 1, a2: sc, a3: VkConsts:TRUE, a4: VkConsts:UINT64_MAX);
		DynLib:callI32_3(fnPtr: api:resetFences, a0: device, a1: 1, a2: sc);
		DynLib:callI32_2(fnPtr: api:resetCmdBuf, a0: cmd, a1: 0);
		frameScratch:zero();
		frameScratch:setI32(offset: 0, val: VkConsts:STYPE_COMMAND_BUFFER_BEGIN_INFO);
		DynLib:callI32_2(fnPtr: api:beginCmdBuf, a0: cmd, a1: sc);

		local Boolean is hasEdgePass: selIndexCount > 0 && maskRenderPass != 0 && maskPipeline != 0 &&
			offMaskFb != 0 && edgePipeline != 0 && edgeDescSet != 0 && edgeQuadBuf != 0 &&
			selVBuf != 0 && selIBuf != 0 && mvpPtr != 0;
		if { hasEdgePass } then {
			recordMaskPass(cmd: cmd, mvpPtr: mvpPtr, w: w, h: h);
		}

		frameScratch:zero();
		frameScratch:setF32(offset: 0, val: clearR);
		frameScratch:setF32(offset: 4, val: clearG);
		frameScratch:setF32(offset: 8, val: clearB);
		frameScratch:setF32(offset: 12, val: clearA);
		frameScratch:setF32(offset: 16, val: 1.0);
		frameScratch:setI32(offset: 32, val: VkConsts:STYPE_RENDER_PASS_BEGIN_INFO);
		frameScratch:setI64(offset: 48, val: renderPass);
		frameScratch:setI64(offset: 56, val: offFb);
		frameScratch:setI32(offset: 72, val: w);
		frameScratch:setI32(offset: 76, val: h);
		frameScratch:setI32(offset: 80, val: 2);
		frameScratch:setI64(offset: 88, val: sc);
		DynLib:callVoid_3(fnPtr: api:cmdBeginRp, a0: cmd, a1: sc + 32, a2: VkConsts:SUBPASS_CONTENTS_INLINE);

		frameScratch:setF32(offset: 96, val: 0.0);
		frameScratch:setF32(offset: 100, val: 0.0);
		frameScratch:setF32(offset: 104, val: w as Float);
		frameScratch:setF32(offset: 108, val: h as Float);
		frameScratch:setF32(offset: 112, val: 0.0);
		frameScratch:setF32(offset: 116, val: 1.0);
		frameScratch:setI32(offset: 128, val: w);
		frameScratch:setI32(offset: 132, val: h);
		DynLib:callVoid_4(fnPtr: api:cmdSetVp, a0: cmd, a1: 0, a2: 1, a3: sc + 96);
		DynLib:callVoid_4(fnPtr: api:cmdSetScissor, a0: cmd, a1: 0, a2: 1, a3: sc + 120);

		local Int is stg: VkConsts:SHADER_STAGE_VERTEX_BIT | VkConsts:SHADER_STAGE_FRAGMENT_BIT;
		local Int is activePipe: if({ blendPipeline != 0 && (blendIndexCount > 0 || pipeline == 0) }, { blendPipeline }, { pipeline });
		if { vertexBuf != 0 && indexBuf != 0 && indexCount > 0 && mvpPtr != 0 } then {
			frameScratch:setI64(offset: 144, val: vertexBuf);
			frameScratch:setI64(offset: 152, val: 0);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: activePipe);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_4(fnPtr: api:cmdBindIBuf, a0: cmd, a1: indexBuf, a2: 0, a3: VkConsts:INDEX_TYPE_UINT16);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 128, a5: mvpPtr);
			DynLib:callVoid_6(fnPtr: api:cmdDrawIdx, a0: cmd, a1: indexCount, a2: 1, a3: 0, a4: 0, a5: 0);
		}
		if { blendPipeline != 0 && blendVBuf != 0 && blendIBuf != 0 && blendIndexCount > 0 && mvpPtr != 0 } then {
			frameScratch:setI64(offset: 144, val: blendVBuf);
			frameScratch:setI64(offset: 152, val: 0);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: blendPipeline);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_4(fnPtr: api:cmdBindIBuf, a0: cmd, a1: blendIBuf, a2: 0, a3: VkConsts:INDEX_TYPE_UINT16);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 128, a5: mvpPtr);
			DynLib:callVoid_6(fnPtr: api:cmdDrawIdx, a0: cmd, a1: blendIndexCount, a2: 1, a3: 0, a4: 0, a5: 0);
		}
		if { transPipeline != 0 && transVBuf != 0 && transIBuf != 0 && transIndexCount > 0 && mvpPtr != 0 } then {
			frameScratch:setI64(offset: 144, val: transVBuf);
			frameScratch:setI64(offset: 152, val: 0);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: transPipeline);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_4(fnPtr: api:cmdBindIBuf, a0: cmd, a1: transIBuf, a2: 0, a3: VkConsts:INDEX_TYPE_UINT16);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 64, a5: mvpPtr);
			DynLib:callVoid_6(fnPtr: api:cmdDrawIdx, a0: cmd, a1: transIndexCount, a2: 1, a3: 0, a4: 0, a5: 0);
		}
		if { linePipeline != 0 && lineVBuf != 0 && lineVertCount > 0 && mvpPtr != 0 } then {
			frameScratch:setI64(offset: 144, val: lineVBuf);
			frameScratch:setI64(offset: 152, val: 0);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: linePipeline);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 128, a5: mvpPtr);
			DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: lineVertCount, a2: 1, a3: 0, a4: 0);
		}
		if { hasEdgePass } then {
			recordEdgeOutlinePass(cmd: cmd, w: w, h: h);
		}
		recordOverlayLinesOffscreen(cmd: cmd, sc: sc, stg: stg, mvpPtr: mvpPtr);
		DynLib:callVoid_1(fnPtr: api:cmdEndRp, a0: cmd);

		# BufferImageCopy (56 bytes at 160)
		frameScratch:zero();
		frameScratch:setI32(offset: 176, val: VkConsts:IMAGE_ASPECT_COLOR_BIT);
		frameScratch:setI32(offset: 188, val: 1);
		frameScratch:setI32(offset: 204, val: w);
		frameScratch:setI32(offset: 208, val: h);
		frameScratch:setI32(offset: 212, val: 1);
		DynLib:callVoid_6(fnPtr: api:cmdCopyImgToBuf, a0: cmd, a1: offColorImg, a2: VkConsts:IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, a3: offReadBuf, a4: 1, a5: sc + 160);
		DynLib:callI32_1(fnPtr: api:endCmdBuf, a0: cmd);

		frameScratch:zero();
		frameScratch:setI64(offset: 80, val: cmd);
		frameScratch:setI32(offset: 0, val: VkConsts:STYPE_SUBMIT_INFO);
		frameScratch:setI32(offset: 40, val: 1);
		frameScratch:setI64(offset: 48, val: sc + 80);
		if { DynLib:callI32_4(fnPtr: api:queueSubmit, a0: queue, a1: 1, a2: sc, a3: fence) != VkConsts:SUCCESS } then { return false; }
		frameScratch:setI64(offset: 0, val: fence);
		DynLib:callI32_5(fnPtr: api:waitFences, a0: device, a1: 1, a2: sc, a3: VkConsts:TRUE, a4: VkConsts:UINT64_MAX);

		local Int is rbytes: w * h * 4;
		frameScratch:setI64(offset: 0, val: 0);
		if { DynLib:callI32_6(fnPtr: api:mapMem, a0: device, a1: offReadMem, a2: 0, a3: rbytes, a4: 0, a5: sc) != VkConsts:SUCCESS } then { return false; }
		Mem:copy(dst: outBgraPtr, src: frameScratch:getI64(offset: 0), bytes: rbytes);
		DynLib:callVoid_2(fnPtr: api:unmapMem, a0: device, a1: offReadMem);
		return true;
	}

	local Function is recordOverlayLinesOffscreen(Int is cmd, Int is sc, Int is stg, Int is mvpPtr){
		if { overlayLineVBuf == 0 || overlayLineVertCount <= 0 || mvpPtr == 0 } then { return; }
		frameScratch:setI64(offset: 144, val: overlayLineVBuf);
		frameScratch:setI64(offset: 152, val: 0);
		if { gridVisPipeline != 0 && gridOccPipeline != 0 } then {
			local Int is gpAddr: gridParams:addr();
			gridParams:setF32(offset: 48, val: gridAlphaBase);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: gridVisPipeline);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 64, a5: mvpPtr);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 64, a4: 64, a5: gpAddr);
			DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: overlayLineVertCount, a2: 1, a3: 0, a4: 0);

			gridParams:setF32(offset: 48, val: gridAlphaBase * gridOccludedScale);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: gridOccPipeline);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 64, a4: 64, a5: gpAddr);
			DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: overlayLineVertCount, a2: 1, a3: 0, a4: 0);
			gridParams:setF32(offset: 48, val: gridAlphaBase);
		} else if { overlayLinePipeline != 0 } then {
			frameScratch:setF32(offset: 224, val: overlayLineAlpha);
			DynLib:callVoid_3(fnPtr: api:cmdBindPipe, a0: cmd, a1: VkConsts:PIPELINE_BIND_POINT_GRAPHICS, a2: overlayLinePipeline);
			DynLib:callVoid_5(fnPtr: api:cmdBindVBufs, a0: cmd, a1: 0, a2: 1, a3: sc + 144, a4: sc + 152);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 0, a4: 64, a5: mvpPtr);
			DynLib:callVoid_6(fnPtr: api:cmdPushConsts, a0: cmd, a1: pipeLayout, a2: stg, a3: 64, a4: 4, a5: sc + 224);
			DynLib:callVoid_5(fnPtr: api:cmdDraw, a0: cmd, a1: overlayLineVertCount, a2: 1, a3: 0, a4: 0);
		}
	}

	## Destroys all Vulkan GPU objects, scratch buffers, and loader handle.
	Function is destroy(){
		frameScratch:free();
		gridParams:free();
		if { overlayCpuBuf != 0 } then { Mem:free(ptr: overlayCpuBuf); overlayCpuBuf: 0; overlayCpuBytes: 0; }
		if { device != 0 } then {
			DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
			destroyOverlayAndBuffers();
			times 2 { (Int is f)
				inFlightFences:set(index: f, item: destroyObj(fnPtr: api:destroyFence, handle: inFlightFences:get(index: f, default: 0)));
				renderDoneSems:set(index: f, item: destroyObj(fnPtr: api:destroySem, handle: renderDoneSems:get(index: f, default: 0)));
				imgAvailSems:set(index: f, item: destroyObj(fnPtr: api:destroySem, handle: imgAvailSems:get(index: f, default: 0)));
			}
			cmdPool: destroyObj(fnPtr: api:destroyCmdPool, handle: cmdPool);
			gridVisPipeline: destroyObj(fnPtr: api:destroyPipe, handle: gridVisPipeline);
			gridOccPipeline: destroyObj(fnPtr: api:destroyPipe, handle: gridOccPipeline);
			gridVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridVertMod);
			gridFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: gridFragMod);
			overlayLinePipeline: destroyObj(fnPtr: api:destroyPipe, handle: overlayLinePipeline);
			overlayLineFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: overlayLineFragMod);
			linePipeline: destroyObj(fnPtr: api:destroyPipe, handle: linePipeline);
			blendPipeline: destroyObj(fnPtr: api:destroyPipe, handle: blendPipeline);
			pipeline: destroyObj(fnPtr: api:destroyPipe, handle: pipeline);
			pipeLayout: destroyObj(fnPtr: api:destroyPipeLayout, handle: pipeLayout);
			fragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: fragMod);
			vertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: vertMod);
			destroySwapchainAttachments();
			swapchain: destroyObj(fnPtr: api:destroySwapchain, handle: swapchain);
			renderPass: destroyObj(fnPtr: api:destroyRenderPass, handle: renderPass);
			DynLib:callVoid_2(fnPtr: api:destroyDevice, a0: device, a1: 0);
			device: 0;
		}
		if { surface != 0 && instance != 0 } then { DynLib:callVoid_3(fnPtr: api:destroySurface, a0: instance, a1: surface, a2: 0); surface: 0; }
		if { instance != 0 } then { DynLib:callVoid_2(fnPtr: api:destroyInstance, a0: instance, a1: 0); instance: 0; }
		api:close();
		indexCount: 0;
		blendIndexCount: 0;
		lineVertCount: 0;
		overlayLineVertCount: 0;
		selIndexCount: 0;
		curFrame: 0;
		offW: 0;
		offH: 0;
		overlayImgW: 0;
		overlayImgH: 0;
		overlayW: 0;
		overlayH: 0;
		overlayDirty: false;
		overlayReady: false;
		overlayDescSet: 0;
		active: false;
	}

	local Function is destroyOverlayAndBuffers(){
		overlayView: destroyObj(fnPtr: api:destroyImgView, handle: overlayView);
		overlayImg: destroyObj(fnPtr: api:destroyImg, handle: overlayImg);
		overlayMem: destroyObj(fnPtr: api:freeMem, handle: overlayMem);
		times 2 { (Int is f)
			overlayStageBufs:set(index: f, item: destroyObj(fnPtr: api:destroyBuf, handle: overlayStageBufs:get(index: f, default: 0)));
			overlayStageMems:set(index: f, item: destroyObj(fnPtr: api:freeMem, handle: overlayStageMems:get(index: f, default: 0)));
		}
		overlayVBuf: destroyObj(fnPtr: api:destroyBuf, handle: overlayVBuf);
		overlayVMem: destroyObj(fnPtr: api:freeMem, handle: overlayVMem);
		overlayPipeline: destroyObj(fnPtr: api:destroyPipe, handle: overlayPipeline);
		overlayPipeLayout: destroyObj(fnPtr: api:destroyPipeLayout, handle: overlayPipeLayout);
		overlaySampler: destroyObj(fnPtr: api:destroySampler, handle: overlaySampler);
		overlayDescPool: destroyObj(fnPtr: api:destroyDescPool, handle: overlayDescPool);
		overlayDescLayout: destroyObj(fnPtr: api:destroyDescLayout, handle: overlayDescLayout);
		overlayFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: overlayFragMod);
		overlayVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: overlayVertMod);
		vertexBuf: destroyObj(fnPtr: api:destroyBuf, handle: vertexBuf);
		vertexMem: destroyObj(fnPtr: api:freeMem, handle: vertexMem);
		indexBuf: destroyObj(fnPtr: api:destroyBuf, handle: indexBuf);
		indexMem: destroyObj(fnPtr: api:freeMem, handle: indexMem);
		blendVBuf: destroyObj(fnPtr: api:destroyBuf, handle: blendVBuf);
		blendVMem: destroyObj(fnPtr: api:freeMem, handle: blendVMem);
		blendIBuf: destroyObj(fnPtr: api:destroyBuf, handle: blendIBuf);
		blendIMem: destroyObj(fnPtr: api:freeMem, handle: blendIMem);
		transPipeline: destroyObj(fnPtr: api:destroyPipe, handle: transPipeline);
		transVertMod: destroyObj(fnPtr: api:destroyShaderMod, handle: transVertMod);
		transFragMod: destroyObj(fnPtr: api:destroyShaderMod, handle: transFragMod);
		transVBuf: destroyObj(fnPtr: api:destroyBuf, handle: transVBuf);
		transVMem: destroyObj(fnPtr: api:freeMem, handle: transVMem);
		transIBuf: destroyObj(fnPtr: api:destroyBuf, handle: transIBuf);
		transIMem: destroyObj(fnPtr: api:freeMem, handle: transIMem);
		transIndexCount: 0;
		lineVBuf: destroyObj(fnPtr: api:destroyBuf, handle: lineVBuf);
		lineVMem: destroyObj(fnPtr: api:freeMem, handle: lineVMem);
		overlayLineVBuf: destroyObj(fnPtr: api:destroyBuf, handle: overlayLineVBuf);
		overlayLineVMem: destroyObj(fnPtr: api:freeMem, handle: overlayLineVMem);
		selVBuf: destroyObj(fnPtr: api:destroyBuf, handle: selVBuf);
		selVMem: destroyObj(fnPtr: api:freeMem, handle: selVMem);
		selIBuf: destroyObj(fnPtr: api:destroyBuf, handle: selIBuf);
		selIMem: destroyObj(fnPtr: api:freeMem, handle: selIMem);
		destroyEdgePipelineResources();
		offFb: destroyObj(fnPtr: api:destroyFb, handle: offFb);
		offColorView: destroyObj(fnPtr: api:destroyImgView, handle: offColorView);
		offColorImg: destroyObj(fnPtr: api:destroyImg, handle: offColorImg);
		offColorMem: destroyObj(fnPtr: api:freeMem, handle: offColorMem);
		offMsaaView: destroyObj(fnPtr: api:destroyImgView, handle: offMsaaView);
		offMsaaImg: destroyObj(fnPtr: api:destroyImg, handle: offMsaaImg);
		offMsaaMem: destroyObj(fnPtr: api:freeMem, handle: offMsaaMem);
		offReadBuf: destroyObj(fnPtr: api:destroyBuf, handle: offReadBuf);
		offReadMem: destroyObj(fnPtr: api:freeMem, handle: offReadMem);
	}
}
