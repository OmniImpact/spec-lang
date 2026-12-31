#! Package base:sys:vulkan
#! Vulkan memory, buffer, image, image-view, framebuffer, swapchain, and offscreen resource helpers.

Class is VkResources{
	replace [String] is namespace: ['base', 'sys', 'vulkan'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sys', 'vulkan', [VkApi, VkConsts]]
	];

	## Finds a memory type index matching [typeFilter] and [props], or `-1`.
	held Function of Int is findMemoryType(VkApi is api, Int is phys, Int is typeFilter, Int is props){
		local CStructBuf is mp: (bytes: 520);
		DynLib:callVoid_2(fnPtr: api:getMemProps, a0: phys, a1: mp:addr());
		local Int is count: mp:getU32(offset: 0);
		local Int is i: 0;
		local Int is found: -1;
		while { i < count && found < 0 } {
			local Int is pf: mp:getU32(offset: 4 + i * 8);
			if { ((typeFilter & (1 << i)) != 0) && ((pf & props) == props) } then {
				found: i;
			}
			i++;
		}
		mp:free();
		return found;
	}

	## Creates a host-visible/coherent Vulkan buffer and optionally uploads [dataPtr] ([size] bytes).
	## Returns `[bufHandle, memHandle]` on success, or empty `[]`.
	held Function of [Int] is createBuffer(
		VkApi is api,
		Int is phys,
		Int is dev,
		Int is size,
		Int is usage,
		Int is dataPtr
	){
		local CStructBuf is bci: (bytes: 56);
		bci:setI32(offset: 0, val: VkConsts:STYPE_BUFFER_CREATE_INFO);
		bci:setI64(offset: 24, val: size);
		bci:setI32(offset: 32, val: usage);
		bci:setI32(offset: 36, val: VkConsts:SHARING_MODE_EXCLUSIVE);
		local CStructBuf is outBuf: (bytes: 8);
		local Int is rc: DynLib:callI32_4(fnPtr: api:createBuf, a0: dev, a1: bci:addr(), a2: 0, a3: outBuf:addr());
		bci:free();
		local Int is buf: outBuf:getI64(offset: 0);
		outBuf:free();
		if { rc != VkConsts:SUCCESS || buf == 0 } then {
			api:diagMessage: 'vkCreateBuffer failed';
			return [];
		}
		local CStructBuf is req: (bytes: 24);
		DynLib:callVoid_3(fnPtr: api:getBufMemReqs, a0: dev, a1: buf, a2: req:addr());
		local Int is reqSize: req:getI64(offset: 0);
		local Int is reqBits: req:getU32(offset: 16);
		req:free();
		local Int is hostFlags: VkConsts:MEMORY_PROPERTY_HOST_VISIBLE_BIT | VkConsts:MEMORY_PROPERTY_HOST_COHERENT_BIT;
		local Int is mt: VkResources:findMemoryType(api: api, phys: phys, typeFilter: reqBits, props: hostFlags);
		if { mt < 0 } then {
			DynLib:callVoid_3(fnPtr: api:destroyBuf, a0: dev, a1: buf, a2: 0);
			api:diagMessage: 'No host-visible memory type';
			return [];
		}
		local CStructBuf is mai: (bytes: 32);
		mai:setI32(offset: 0, val: VkConsts:STYPE_MEMORY_ALLOCATE_INFO);
		mai:setI64(offset: 16, val: reqSize);
		mai:setI32(offset: 24, val: mt);
		local CStructBuf is outMem: (bytes: 8);
		local Int is rcMem: DynLib:callI32_4(fnPtr: api:allocMem, a0: dev, a1: mai:addr(), a2: 0, a3: outMem:addr());
		mai:free();
		local Int is mem: outMem:getI64(offset: 0);
		outMem:free();
		if { rcMem != VkConsts:SUCCESS || mem == 0 } then {
			DynLib:callVoid_3(fnPtr: api:destroyBuf, a0: dev, a1: buf, a2: 0);
			api:diagMessage: 'vkAllocateMemory(buffer) failed';
			return [];
		}
		if { DynLib:callI32_4(fnPtr: api:bindBufMem, a0: dev, a1: buf, a2: mem, a3: 0) != VkConsts:SUCCESS } then {
			DynLib:callVoid_3(fnPtr: api:destroyBuf, a0: dev, a1: buf, a2: 0);
			DynLib:callVoid_3(fnPtr: api:freeMem, a0: dev, a1: mem, a2: 0);
			api:diagMessage: 'vkBindBufferMemory failed';
			return [];
		}
		if { dataPtr != 0 && size > 0 } then {
			local CStructBuf is mapOut: (bytes: 8);
			local Int is rcMap: DynLib:callI32_6(fnPtr: api:mapMem, a0: dev, a1: mem, a2: 0, a3: size, a4: 0, a5: mapOut:addr());
			local Int is mapped: mapOut:getI64(offset: 0);
			mapOut:free();
			if { rcMap != VkConsts:SUCCESS || mapped == 0 } then {
				DynLib:callVoid_3(fnPtr: api:destroyBuf, a0: dev, a1: buf, a2: 0);
				DynLib:callVoid_3(fnPtr: api:freeMem, a0: dev, a1: mem, a2: 0);
				api:diagMessage: 'vkMapMemory failed';
				return [];
			}
			Mem:copy(dst: mapped, src: dataPtr, bytes: size);
			DynLib:callVoid_2(fnPtr: api:unmapMem, a0: dev, a1: mem);
		}
		return [buf, mem];
	}

	## Creates a 2D optimal device-local image + memory + image view.
	## Returns `[img, mem, view]` or empty `[]`.
	held Function of [Int] is createImage2D(
		VkApi is api,
		Int is phys,
		Int is dev,
		Int is w,
		Int is h,
		Int is format,
		Int is usage,
		Int is aspectMask,
		Int is samples: 1
	){
		local CStructBuf is ici: (bytes: 88);
		ici:setI32(offset: 0, val: VkConsts:STYPE_IMAGE_CREATE_INFO);
		ici:setI32(offset: 20, val: VkConsts:IMAGE_TYPE_2D);
		ici:setI32(offset: 24, val: format);
		ici:setI32(offset: 28, val: w);
		ici:setI32(offset: 32, val: h);
		ici:setI32(offset: 36, val: 1);
		ici:setI32(offset: 40, val: 1);
		ici:setI32(offset: 44, val: 1);
		ici:setI32(offset: 48, val: if({ samples > 1 }, { samples }, { VkConsts:SAMPLE_COUNT_1_BIT }));
		ici:setI32(offset: 52, val: VkConsts:IMAGE_TILING_OPTIMAL);
		ici:setI32(offset: 56, val: usage);
		ici:setI32(offset: 60, val: VkConsts:SHARING_MODE_EXCLUSIVE);
		ici:setI32(offset: 80, val: VkConsts:IMAGE_LAYOUT_UNDEFINED);
		local CStructBuf is outImg: (bytes: 8);
		local Int is rcImg: DynLib:callI32_4(fnPtr: api:createImg, a0: dev, a1: ici:addr(), a2: 0, a3: outImg:addr());
		ici:free();
		local Int is img: outImg:getI64(offset: 0);
		outImg:free();
		if { rcImg != VkConsts:SUCCESS || img == 0 } then {
			api:diagMessage: 'vkCreateImage failed';
			return [];
		}
		local CStructBuf is req: (bytes: 24);
		DynLib:callVoid_3(fnPtr: api:getImgMemReqs, a0: dev, a1: img, a2: req:addr());
		local Int is reqSize: req:getI64(offset: 0);
		local Int is reqBits: req:getU32(offset: 16);
		req:free();
		local Int is mt: VkResources:findMemoryType(api: api, phys: phys, typeFilter: reqBits, props: VkConsts:MEMORY_PROPERTY_DEVICE_LOCAL_BIT);
		if { mt < 0 } then {
			DynLib:callVoid_3(fnPtr: api:destroyImg, a0: dev, a1: img, a2: 0);
			api:diagMessage: 'No device-local memory for image';
			return [];
		}
		local CStructBuf is mai: (bytes: 32);
		mai:setI32(offset: 0, val: VkConsts:STYPE_MEMORY_ALLOCATE_INFO);
		mai:setI64(offset: 16, val: reqSize);
		mai:setI32(offset: 24, val: mt);
		local CStructBuf is outMem: (bytes: 8);
		local Int is rcMem: DynLib:callI32_4(fnPtr: api:allocMem, a0: dev, a1: mai:addr(), a2: 0, a3: outMem:addr());
		mai:free();
		local Int is mem: outMem:getI64(offset: 0);
		outMem:free();
		if { rcMem != VkConsts:SUCCESS || mem == 0 } then {
			DynLib:callVoid_3(fnPtr: api:destroyImg, a0: dev, a1: img, a2: 0);
			api:diagMessage: 'vkAllocateMemory(image) failed';
			return [];
		}
		if { DynLib:callI32_4(fnPtr: api:bindImgMem, a0: dev, a1: img, a2: mem, a3: 0) != VkConsts:SUCCESS } then {
			DynLib:callVoid_3(fnPtr: api:destroyImg, a0: dev, a1: img, a2: 0);
			DynLib:callVoid_3(fnPtr: api:freeMem, a0: dev, a1: mem, a2: 0);
			api:diagMessage: 'vkBindImageMemory failed';
			return [];
		}
		local Int is view: VkResources:createImageView2D(api: api, dev: dev, img: img, format: format, aspectMask: aspectMask);
		if { view == 0 } then {
			DynLib:callVoid_3(fnPtr: api:destroyImg, a0: dev, a1: img, a2: 0);
			DynLib:callVoid_3(fnPtr: api:freeMem, a0: dev, a1: mem, a2: 0);
			return [];
		}
		return [img, mem, view];
	}

	## Creates a 2D `VkImageView` for [img] with [format] and [aspectMask].
	held Function of Int is createImageView2D(VkApi is api, Int is dev, Int is img, Int is format, Int is aspectMask){
		local CStructBuf is vci: (bytes: 80);
		vci:setI32(offset: 0, val: VkConsts:STYPE_IMAGE_VIEW_CREATE_INFO);
		vci:setI64(offset: 24, val: img);
		vci:setI32(offset: 32, val: VkConsts:IMAGE_VIEW_TYPE_2D);
		vci:setI32(offset: 36, val: format);
		vci:setI32(offset: 56, val: aspectMask);
		vci:setI32(offset: 64, val: 1);
		vci:setI32(offset: 72, val: 1);
		local CStructBuf is outView: (bytes: 8);
		local Int is rc: DynLib:callI32_4(fnPtr: api:createImgView, a0: dev, a1: vci:addr(), a2: 0, a3: outView:addr());
		vci:free();
		local Int is view: outView:getI64(offset: 0);
		outView:free();
		if { rc != VkConsts:SUCCESS } then {
			api:diagMessage: 'vkCreateImageView failed';
			return 0;
		}
		return view;
	}

	## Creates a 1-, 2-, or 3-attachment `VkFramebuffer` (color, optional depth, optional MSAA resolve).
	held Function of Int is createFramebuffer(
		VkApi is api,
		Int is dev,
		Int is renderPass,
		Int is colorView,
		Int is depthView,
		Int is w,
		Int is h,
		Int is resolveView: 0
	){
		local CStructBuf is atts: (bytes: 24);
		atts:setI64(offset: 0, val: colorView);
		atts:setI64(offset: 8, val: depthView);
		atts:setI64(offset: 16, val: resolveView);
		local Int is attCount: if({ resolveView != 0 }, { 3 }, { if({ depthView != 0 }, { 2 }, { 1 }) });
		local CStructBuf is fci: (bytes: 64);
		fci:setI32(offset: 0, val: VkConsts:STYPE_FRAMEBUFFER_CREATE_INFO);
		fci:setI64(offset: 24, val: renderPass);
		fci:setI32(offset: 32, val: attCount);
		fci:setI64(offset: 40, val: atts:addr());
		fci:setI32(offset: 48, val: w);
		fci:setI32(offset: 52, val: h);
		fci:setI32(offset: 56, val: 1);
		local CStructBuf is outFb: (bytes: 8);
		local Int is rc: DynLib:callI32_4(fnPtr: api:createFb, a0: dev, a1: fci:addr(), a2: 0, a3: outFb:addr());
		fci:free();
		atts:free();
		local Int is fb: outFb:getI64(offset: 0);
		outFb:free();
		if { rc != VkConsts:SUCCESS } then {
			api:diagMessage: 'vkCreateFramebuffer failed';
			return 0;
		}
		return fb;
	}
}
