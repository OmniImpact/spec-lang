#! Package base:sys:vulkan
#! Vulkan render pass, shader module, 3D graphics pipeline, and 2D overlay pipeline builders.

Class is VkPipelines{
	replace [String] is namespace: ['base', 'sys', 'vulkan'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as DynLib(), as Mem()]],
		['base', 'sys', 'vulkan', [VkApi, VkConsts]]
	];

	## Returns `true` if SPIR-V vertex shader at [wordsPtr] declares an Input variable at Location >= 2.
	held Function of Boolean is vertHasAttr2(Int is wordsPtr, Int is wordCount){
		if { wordsPtr == 0 || wordCount < 5 } then { return false; }
		if { Mem:loadU32(ptr: wordsPtr, byteOffset: 0) != 119734787 } then { return false; }
		local [Int] is locIds: [];
		local Int is i: 5;
		while { i < wordCount } {
			local Int is w0: Mem:loadU32(ptr: wordsPtr, byteOffset: i * 4);
			local Int is op: w0 & 65535;
			local Int is wc: w0 >> 16;
			if { wc == 0 || i + wc > wordCount } then { i: wordCount; }
			else {
				if { op == 71 && wc >= 4 } then {
					local Int is deco: Mem:loadU32(ptr: wordsPtr, byteOffset: (i + 2) * 4);
					local Int is val: Mem:loadU32(ptr: wordsPtr, byteOffset: (i + 3) * 4);
					if { deco == 30 && val >= 2 && locIds:length() < 64 } then {
						locIds:push(item: Mem:loadU32(ptr: wordsPtr, byteOffset: (i + 1) * 4));
					}
				}
				i: i + wc;
			}
		}
		if { locIds:length() == 0 } then { return false; }
		i: 5;
		while { i < wordCount } {
			local Int is w0: Mem:loadU32(ptr: wordsPtr, byteOffset: i * 4);
			local Int is op: w0 & 65535;
			local Int is wc: w0 >> 16;
			if { wc == 0 || i + wc > wordCount } then { return false; }
			if { op == 59 && wc >= 4 && Mem:loadU32(ptr: wordsPtr, byteOffset: (i + 3) * 4) == 1 } then {
				local Int is id: Mem:loadU32(ptr: wordsPtr, byteOffset: (i + 2) * 4);
				local Int is k: 0;
				while { k < locIds:length() } {
					if { locIds:get(index: k, default: -1) == id } then { return true; }
					k++;
				}
			}
			i: i + wc;
		}
		return false;
	}

	## Creates a color + depth `VkRenderPass` (with optional MSAA resolve attachment when [samples] > 1 in offscreen mode).
	held Function of Int is createRenderPass(VkApi is api, Int is dev, Int is colorFormat, Boolean is isOffscreen, Int is samples: 1){
		local Boolean is useMsaa: isOffscreen && samples > 1;
		local Int is sampBits: if({ useMsaa }, { samples }, { VkConsts:SAMPLE_COUNT_1_BIT });
		local CStructBuf is atts: (bytes: 108);
		# Attachment 0: color (size 36)
		atts:setI32(offset: 4, val: colorFormat);
		atts:setI32(offset: 8, val: sampBits);
		atts:setI32(offset: 12, val: VkConsts:ATTACHMENT_LOAD_OP_CLEAR);
		atts:setI32(offset: 16, val: if({ useMsaa }, { VkConsts:ATTACHMENT_STORE_OP_DONT_CARE }, { VkConsts:ATTACHMENT_STORE_OP_STORE }));
		atts:setI32(offset: 20, val: VkConsts:ATTACHMENT_LOAD_OP_DONT_CARE);
		atts:setI32(offset: 24, val: VkConsts:ATTACHMENT_STORE_OP_DONT_CARE);
		atts:setI32(offset: 28, val: VkConsts:IMAGE_LAYOUT_UNDEFINED);
		atts:setI32(offset: 32, val: if({ useMsaa }, { VkConsts:IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL }, {
			if({ isOffscreen }, { VkConsts:IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL }, { VkConsts:IMAGE_LAYOUT_PRESENT_SRC_KHR })
		}));
		# Attachment 1: depth (offset 36)
		atts:setI32(offset: 40, val: VkConsts:FORMAT_D32_SFLOAT);
		atts:setI32(offset: 44, val: sampBits);
		atts:setI32(offset: 48, val: VkConsts:ATTACHMENT_LOAD_OP_CLEAR);
		atts:setI32(offset: 52, val: VkConsts:ATTACHMENT_STORE_OP_DONT_CARE);
		atts:setI32(offset: 56, val: VkConsts:ATTACHMENT_LOAD_OP_DONT_CARE);
		atts:setI32(offset: 60, val: VkConsts:ATTACHMENT_STORE_OP_DONT_CARE);
		atts:setI32(offset: 64, val: VkConsts:IMAGE_LAYOUT_UNDEFINED);
		atts:setI32(offset: 68, val: VkConsts:IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL);
		# Attachment 2: resolve (offset 72, used when useMsaa is true)
		atts:setI32(offset: 76, val: colorFormat);
		atts:setI32(offset: 80, val: VkConsts:SAMPLE_COUNT_1_BIT);
		atts:setI32(offset: 84, val: VkConsts:ATTACHMENT_LOAD_OP_DONT_CARE);
		atts:setI32(offset: 88, val: VkConsts:ATTACHMENT_STORE_OP_STORE);
		atts:setI32(offset: 92, val: VkConsts:ATTACHMENT_LOAD_OP_DONT_CARE);
		atts:setI32(offset: 96, val: VkConsts:ATTACHMENT_STORE_OP_DONT_CARE);
		atts:setI32(offset: 100, val: VkConsts:IMAGE_LAYOUT_UNDEFINED);
		atts:setI32(offset: 104, val: VkConsts:IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL);

		local CStructBuf is refs: (bytes: 24);
		refs:setI32(offset: 0, val: 0);
		refs:setI32(offset: 4, val: VkConsts:IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL);
		refs:setI32(offset: 8, val: 1);
		refs:setI32(offset: 12, val: VkConsts:IMAGE_LAYOUT_DEPTH_STENCIL_ATTACHMENT_OPTIMAL);
		refs:setI32(offset: 16, val: 2);
		refs:setI32(offset: 20, val: VkConsts:IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL);

		local CStructBuf is sub: (bytes: 72);
		sub:setI32(offset: 4, val: VkConsts:PIPELINE_BIND_POINT_GRAPHICS);
		sub:setI32(offset: 24, val: 1);
		sub:setI64(offset: 32, val: refs:addr());
		if { useMsaa } then {
			sub:setI64(offset: 40, val: refs:addr() + 16);
		}
		sub:setI64(offset: 48, val: refs:addr() + 8);

		local CStructBuf is dep: (bytes: 28);
		dep:setI32(offset: 0, val: VkConsts:SUBPASS_EXTERNAL);
		dep:setI32(offset: 4, val: 0);
		local Int is stageMask: VkConsts:PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT | VkConsts:PIPELINE_STAGE_EARLY_FRAGMENT_TESTS_BIT;
		local Int is accMask: VkConsts:ACCESS_COLOR_ATTACHMENT_WRITE_BIT | VkConsts:ACCESS_DEPTH_STENCIL_ATTACHMENT_WRITE_BIT;
		dep:setI32(offset: 8, val: stageMask);
		dep:setI32(offset: 12, val: stageMask);
		dep:setI32(offset: 20, val: accMask);

		local CStructBuf is rpci: (bytes: 64);
		rpci:setI32(offset: 0, val: VkConsts:STYPE_RENDER_PASS_CREATE_INFO);
		rpci:setI32(offset: 20, val: if({ useMsaa }, { 3 }, { 2 }));
		rpci:setI64(offset: 24, val: atts:addr());
		rpci:setI32(offset: 32, val: 1);
		rpci:setI64(offset: 40, val: sub:addr());
		rpci:setI32(offset: 48, val: 1);
		rpci:setI64(offset: 56, val: dep:addr());

		local CStructBuf is outRp: (bytes: 8);
		local Int is rc: DynLib:callI32_4(fnPtr: api:createRenderPass, a0: dev, a1: rpci:addr(), a2: 0, a3: outRp:addr());
		local Int is rp: outRp:getI64(offset: 0);
		outRp:free();
		rpci:free();
		dep:free();
		sub:free();
		refs:free();
		atts:free();
		if { rc != VkConsts:SUCCESS } then {
			api:diagMessage: 'vkCreateRenderPass failed';
			return 0;
		}
		return rp;
	}

	## Creates a color-only `VkRenderPass` whose final layout transitions to `SHADER_READ_ONLY_OPTIMAL` for mask sampling.
	held Function of Int is createMaskRenderPass(VkApi is api, Int is dev, Int is colorFormat){
		local CStructBuf is att: (bytes: 36);
		att:setI32(offset: 4, val: colorFormat);
		att:setI32(offset: 8, val: VkConsts:SAMPLE_COUNT_1_BIT);
		att:setI32(offset: 12, val: VkConsts:ATTACHMENT_LOAD_OP_CLEAR);
		att:setI32(offset: 16, val: VkConsts:ATTACHMENT_STORE_OP_STORE);
		att:setI32(offset: 20, val: VkConsts:ATTACHMENT_LOAD_OP_DONT_CARE);
		att:setI32(offset: 24, val: VkConsts:ATTACHMENT_STORE_OP_DONT_CARE);
		att:setI32(offset: 28, val: VkConsts:IMAGE_LAYOUT_UNDEFINED);
		att:setI32(offset: 32, val: VkConsts:IMAGE_LAYOUT_SHADER_READ_ONLY_OPTIMAL);

		local CStructBuf is ref: (bytes: 8);
		ref:setI32(offset: 0, val: 0);
		ref:setI32(offset: 4, val: VkConsts:IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL);

		local CStructBuf is sub: (bytes: 72);
		sub:setI32(offset: 4, val: VkConsts:PIPELINE_BIND_POINT_GRAPHICS);
		sub:setI32(offset: 24, val: 1);
		sub:setI64(offset: 32, val: ref:addr());

		local CStructBuf is dep: (bytes: 28);
		dep:setI32(offset: 0, val: 0);
		dep:setI32(offset: 4, val: VkConsts:SUBPASS_EXTERNAL);
		dep:setI32(offset: 8, val: VkConsts:PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT);
		dep:setI32(offset: 12, val: VkConsts:PIPELINE_STAGE_FRAGMENT_SHADER_BIT);
		dep:setI32(offset: 16, val: VkConsts:ACCESS_COLOR_ATTACHMENT_WRITE_BIT);
		dep:setI32(offset: 20, val: VkConsts:ACCESS_SHADER_READ_BIT);

		local CStructBuf is rpci: (bytes: 64);
		rpci:setI32(offset: 0, val: VkConsts:STYPE_RENDER_PASS_CREATE_INFO);
		rpci:setI32(offset: 20, val: 1);
		rpci:setI64(offset: 24, val: att:addr());
		rpci:setI32(offset: 32, val: 1);
		rpci:setI64(offset: 40, val: sub:addr());
		rpci:setI32(offset: 48, val: 1);
		rpci:setI64(offset: 56, val: dep:addr());

		local CStructBuf is outRp: (bytes: 8);
		local Int is rc: DynLib:callI32_4(fnPtr: api:createRenderPass, a0: dev, a1: rpci:addr(), a2: 0, a3: outRp:addr());
		local Int is rp: outRp:getI64(offset: 0);
		outRp:free();
		rpci:free();
		dep:free();
		sub:free();
		ref:free();
		att:free();
		if { rc != VkConsts:SUCCESS } then { return 0; }
		return rp;
	}

	## Validates SPIR-V header (magic, bound, schema) and instruction word-count framing before passing to Vulkan drivers.
	held Function of Boolean is isValidSpirv(Int is codePtr, Int is codeBytes){
		if { codePtr == 0 || codeBytes < 20 || (codeBytes % 4) != 0 } then { return false; }
		if { Mem:loadU32(ptr: codePtr, byteOffset: 0) != 119734787 } then { return false; }
		if { Mem:loadU32(ptr: codePtr, byteOffset: 12) == 0 } then { return false; }
		if { Mem:loadU32(ptr: codePtr, byteOffset: 16) != 0 } then { return false; }
		local Int is wcTotal: codeBytes / 4;
		local Int is pos: 5;
		local Boolean is hasEntry: false;
		local Int is fnDepth: 0;
		local Int is fnCount: 0;
		while { pos < wcTotal } {
			local Int is w0: Mem:loadU32(ptr: codePtr, byteOffset: pos * 4);
			local Int is wc: w0 >> 16;
			local Int is op: w0 & 65535;
			if { wc == 0 || op == 0 || pos + wc > wcTotal } then { return false; }
			if { op == 15 } then { hasEntry: true; }
			if { op == 54 } then { fnDepth: fnDepth + 1; fnCount: fnCount + 1; }
			if { op == 56 } then {
				fnDepth: fnDepth - 1;
				if { fnDepth < 0 } then { return false; }
			}
			pos: pos + wc;
		}
		return pos == wcTotal && hasEntry && fnCount > 0 && fnDepth == 0;
	}

	## Creates a `VkShaderModule` from SPIR-V bytecode at [codePtr] ([codeBytes] bytes).
	held Function of Int is createShaderModule(VkApi is api, Int is dev, Int is codePtr, Int is codeBytes){
		if { !VkPipelines:isValidSpirv(codePtr: codePtr, codeBytes: codeBytes) } then {
			api:diagMessage: 'Invalid SPIR-V bytecode rejected before vkCreateShaderModule';
			return 0;
		}
		local CStructBuf is smci: (bytes: 40);
		smci:setI32(offset: 0, val: VkConsts:STYPE_SHADER_MODULE_CREATE_INFO);
		smci:setI64(offset: 24, val: codeBytes);
		smci:setI64(offset: 32, val: codePtr);
		local CStructBuf is outMod: (bytes: 8);
		local Int is rc: DynLib:callI32_4(fnPtr: api:createShaderMod, a0: dev, a1: smci:addr(), a2: 0, a3: outMod:addr());
		smci:free();
		local Int is mod: outMod:getI64(offset: 0);
		outMod:free();
		if { rc != VkConsts:SUCCESS } then {
			api:diagMessage: 'vkCreateShaderModule failed';
			return 0;
		}
		return mod;
	}

	local held Function is fillVertexInput(CStructBuf is vbind, CStructBuf is vattrs, CStructBuf is vi, Int is mode){
		local Int is stride: match [
			{ mode == 2 }: { 16 },
			{ mode == 1 }: { 36 },
			{ mode == 6 }: { 28 },
			else:          { 24 }
		];
		vbind:setI32(offset: 4, val: stride);
		local Int is attrCount: if({ mode == 1 }, { 3 }, { 2 });
		local Int is fmt0: if({ mode == 2 }, { VkConsts:FORMAT_R32G32_SFLOAT }, { VkConsts:FORMAT_R32G32B32_SFLOAT });
		local Int is fmt1: if({ mode == 6 }, { VkConsts:FORMAT_R32G32B32A32_SFLOAT }, { fmt0 });
		local Int is off1: if({ mode == 2 }, { 8 }, { 12 });
		vattrs:setI32(offset: 0, val: 0);
		vattrs:setI32(offset: 8, val: fmt0);
		vattrs:setI32(offset: 12, val: 0);
		vattrs:setI32(offset: 16, val: 1);
		vattrs:setI32(offset: 24, val: fmt1);
		vattrs:setI32(offset: 28, val: off1);
		if { mode == 1 } then {
			vattrs:setI32(offset: 32, val: 2);
			vattrs:setI32(offset: 40, val: VkConsts:FORMAT_R32G32B32_SFLOAT);
			vattrs:setI32(offset: 44, val: 24);
		}
		vi:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO);
		vi:setI32(offset: 20, val: 1);
		vi:setI64(offset: 24, val: vbind:addr());
		vi:setI32(offset: 32, val: attrCount);
		vi:setI64(offset: 40, val: vattrs:addr());
	}

	## Creates a graphics pipeline: `0`=3D opaque, `1`=3D 3-attr, `2`=2D overlay, `3`=3D depth lines, `4`=3D overlay lines, `5`=3D mask triangles.
	held Function of Int is createGraphicsPipeline(
		VkApi is api,
		Int is dev,
		Int is renderPass,
		Int is pipeLayout,
		Int is vertMod,
		Int is fragMod,
		Int is mode,
		Int is samples: 1
	){
		local Int is mainStr: CStructBuf:allocCStr(s: 'main');
		local CStructBuf is stages: (bytes: 96);
		stages:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_SHADER_STAGE_CREATE_INFO);
		stages:setI32(offset: 20, val: VkConsts:SHADER_STAGE_VERTEX_BIT);
		stages:setI64(offset: 24, val: vertMod);
		stages:setI64(offset: 32, val: mainStr);
		stages:setI32(offset: 48, val: VkConsts:STYPE_PIPELINE_SHADER_STAGE_CREATE_INFO);
		stages:setI32(offset: 68, val: VkConsts:SHADER_STAGE_FRAGMENT_BIT);
		stages:setI64(offset: 72, val: fragMod);
		stages:setI64(offset: 80, val: mainStr);

		local CStructBuf is vbind: (bytes: 12);
		local CStructBuf is vattrs: (bytes: 48);
		local CStructBuf is vi: (bytes: 48);
		VkPipelines:fillVertexInput(vbind: vbind, vattrs: vattrs, vi: vi, mode: mode);

		local CStructBuf is ia: (bytes: 32);
		ia:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO);
		ia:setI32(offset: 20, val: if({ mode == 3 || mode == 4 || mode == 7 || mode == 8 }, {
			VkConsts:PRIMITIVE_TOPOLOGY_LINE_LIST
		}, {
			VkConsts:PRIMITIVE_TOPOLOGY_TRIANGLE_LIST
		}));

		local CStructBuf is vp: (bytes: 48);
		vp:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO);
		vp:setI32(offset: 20, val: 1);
		vp:setI32(offset: 32, val: 1);

		local CStructBuf is rs: (bytes: 64);
		rs:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO);
		rs:setI32(offset: 28, val: VkConsts:POLYGON_MODE_FILL);
		if { mode == 0 || mode == 1 || mode == 5 || mode == 6 } then {
			rs:setI32(offset: 32, val: VkConsts:CULL_MODE_BACK_BIT);
			rs:setI32(offset: 36, val: VkConsts:FRONT_FACE_COUNTER_CLOCKWISE);
		}
		rs:setF32(offset: 56, val: 1.0);

		local CStructBuf is ms: (bytes: 48);
		ms:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO);
		ms:setI32(offset: 20, val: if({ samples > 1 }, { samples }, { VkConsts:SAMPLE_COUNT_1_BIT }));

		local CStructBuf is ds: (bytes: 104);
		ds:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_DEPTH_STENCIL_STATE_CREATE_INFO);
		if { mode == 0 || mode == 1 || mode == 3 } then {
			ds:setI32(offset: 20, val: VkConsts:TRUE);
			ds:setI32(offset: 24, val: VkConsts:TRUE);
			ds:setI32(offset: 28, val: VkConsts:COMPARE_OP_LESS);
		} else if { mode == 6 } then {
			ds:setI32(offset: 20, val: VkConsts:TRUE);
			ds:setI32(offset: 24, val: VkConsts:FALSE);
			ds:setI32(offset: 28, val: VkConsts:COMPARE_OP_LESS);
		} else if { mode == 7 } then {
			ds:setI32(offset: 20, val: VkConsts:TRUE);
			ds:setI32(offset: 24, val: VkConsts:FALSE);
			ds:setI32(offset: 28, val: VkConsts:COMPARE_OP_LESS_OR_EQUAL);
		} else if { mode == 8 } then {
			ds:setI32(offset: 20, val: VkConsts:TRUE);
			ds:setI32(offset: 24, val: VkConsts:FALSE);
			ds:setI32(offset: 28, val: VkConsts:COMPARE_OP_GREATER);
		}

		local CStructBuf is cba: (bytes: 32);
		if { mode == 2 || mode == 4 || mode == 6 || mode == 7 || mode == 8 } then {
			cba:setI32(offset: 0, val: VkConsts:TRUE);
			cba:setI32(offset: 4, val: VkConsts:BLEND_FACTOR_SRC_ALPHA);
			cba:setI32(offset: 8, val: VkConsts:BLEND_FACTOR_ONE_MINUS_SRC_ALPHA);
			cba:setI32(offset: 12, val: VkConsts:BLEND_OP_ADD);
			cba:setI32(offset: 16, val: VkConsts:BLEND_FACTOR_SRC_ALPHA);
			cba:setI32(offset: 20, val: VkConsts:BLEND_FACTOR_ONE_MINUS_SRC_ALPHA);
			cba:setI32(offset: 24, val: VkConsts:BLEND_OP_ADD);
		}
		cba:setI32(offset: 28, val: 15);
		local CStructBuf is cb: (bytes: 56);
		cb:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO);
		cb:setI32(offset: 28, val: 1);
		cb:setI64(offset: 32, val: cba:addr());

		local CStructBuf is dynArr: (bytes: 8);
		dynArr:setI32(offset: 0, val: VkConsts:DYNAMIC_STATE_VIEWPORT);
		dynArr:setI32(offset: 4, val: VkConsts:DYNAMIC_STATE_SCISSOR);
		local CStructBuf is dyn: (bytes: 32);
		dyn:setI32(offset: 0, val: VkConsts:STYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO);
		dyn:setI32(offset: 20, val: 2);
		dyn:setI64(offset: 24, val: dynArr:addr());

		local CStructBuf is gpci: (bytes: 144);
		gpci:setI32(offset: 0, val: VkConsts:STYPE_GRAPHICS_PIPELINE_CREATE_INFO);
		gpci:setI32(offset: 20, val: 2);
		gpci:setI64(offset: 24, val: stages:addr());
		gpci:setI64(offset: 32, val: vi:addr());
		gpci:setI64(offset: 40, val: ia:addr());
		gpci:setI64(offset: 56, val: vp:addr());
		gpci:setI64(offset: 64, val: rs:addr());
		gpci:setI64(offset: 72, val: ms:addr());
		gpci:setI64(offset: 80, val: ds:addr());
		gpci:setI64(offset: 88, val: cb:addr());
		gpci:setI64(offset: 96, val: dyn:addr());
		gpci:setI64(offset: 104, val: pipeLayout);
		gpci:setI64(offset: 112, val: renderPass);

		local CStructBuf is outPipe: (bytes: 8);
		local Int is rc: DynLib:callI32_6(fnPtr: api:createGfxPipes, a0: dev, a1: 0, a2: 1, a3: gpci:addr(), a4: 0, a5: outPipe:addr());
		local Int is pipe: outPipe:getI64(offset: 0);
		outPipe:free();
		gpci:free();
		dyn:free();
		dynArr:free();
		cb:free();
		cba:free();
		ds:free();
		ms:free();
		rs:free();
		vp:free();
		ia:free();
		vi:free();
		vattrs:free();
		vbind:free();
		stages:free();
		Mem:free(ptr: mainStr);
		if { rc != VkConsts:SUCCESS } then { return 0; }
		return pipe;
	}
}
