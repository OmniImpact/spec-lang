#! Package base:sys:vulkan
#! Cohesive Vulkan vertex/index GPU buffer pair with upload and teardown lifecycle.

## Owns one Vulkan mesh slot (vertex buffer/memory, optional index buffer/memory, and draw count).
Class is VkMeshSlot{
	replace [String] is namespace: ['base', 'sys', 'vulkan'];

	merge [[String]] is using: [
		['base', 'sys', as DynLib()],
		['base', 'sys', 'vulkan', [VkApi, VkConsts, VkResources]]
	];

	Int is vBuf: 0;
	Int is vMem: 0;
	Int is iBuf: 0;
	Int is iMem: 0;
	Int is indexCount: 0;
	Int is vertCount: 0;

	local held Function of Int is destroyHandle(Int is fnPtr, Int is device, Int is handle){
		if { handle != 0 } then {
			DynLib:callVoid_3(fnPtr: fnPtr, a0: device, a1: handle, a2: 0);
		}
		return 0;
	}

	## Destroys any GPU buffers/memories owned by this slot and resets counts to zero.
	Function is destroy(VkApi is api, Int is device){
		if { device != 0 } then {
			vBuf: VkMeshSlot:destroyHandle(fnPtr: api:destroyBuf, device: device, handle: vBuf);
			vMem: VkMeshSlot:destroyHandle(fnPtr: api:freeMem, device: device, handle: vMem);
			iBuf: VkMeshSlot:destroyHandle(fnPtr: api:destroyBuf, device: device, handle: iBuf);
			iMem: VkMeshSlot:destroyHandle(fnPtr: api:freeMem, device: device, handle: iMem);
		} else {
			vBuf: 0; vMem: 0; iBuf: 0; iMem: 0;
		}
		indexCount: 0;
		vertCount: 0;
	}

	## Waits idle, frees previous GPU buffers, and uploads a new indexed mesh (pass `0` to clear).
	Function of Boolean is uploadIndexed(
		VkApi is api, Int is phys, Int is device,
		Int is vertPtr, Int is vertBytes, Int is idxPtr, Int is idxBytes, Int is idxCount
	){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		destroy(api: api, device: device);
		if { vertPtr == 0 || vertBytes <= 0 || idxPtr == 0 || idxBytes <= 0 || idxCount <= 0 } then { return true; }
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		vBuf: vb:get(index: 0, default: 0);
		vMem: vb:get(index: 1, default: 0);
		local [Int] is ib: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: idxBytes, usage: VkConsts:BUFFER_USAGE_INDEX_BUFFER_BIT, dataPtr: idxPtr
		);
		if { ib:length() < 2 } then {
			destroy(api: api, device: device);
			return false;
		}
		iBuf: ib:get(index: 0, default: 0);
		iMem: ib:get(index: 1, default: 0);
		indexCount: idxCount;
		return true;
	}

	## Waits idle, frees previous GPU buffers, and uploads a non-indexed vertex buffer (pass `0` to clear).
	Function of Boolean is uploadVertices(
		VkApi is api, Int is phys, Int is device,
		Int is vertPtr, Int is vertBytes, Int is count
	){
		if { device == 0 } then { api:diagMessage: 'Invalid Vulkan handle'; return false; }
		DynLib:callI32_1(fnPtr: api:devWaitIdle, a0: device);
		destroy(api: api, device: device);
		if { vertPtr == 0 || vertBytes <= 0 || count <= 0 } then { return true; }
		local [Int] is vb: VkResources:createBuffer(
			api: api, phys: phys, dev: device, size: vertBytes, usage: VkConsts:BUFFER_USAGE_VERTEX_BUFFER_BIT, dataPtr: vertPtr
		);
		if { vb:length() < 2 } then { return false; }
		vBuf: vb:get(index: 0, default: 0);
		vMem: vb:get(index: 1, default: 0);
		vertCount: count;
		return true;
	}
}
