#! Package base:mold:shader
#! Structured SPIR-V 1.0 module builder with automatic SSA IDs, word counts, section ordering, and validation.

## Safe SPIR-V 1.0 emitter with 5 logical sections, type/constant deduplication, and self-validation.
Class is SpirvModule{
	replace [String] is namespace: ['base', 'mold', 'shader'];

	merge [[String]] is using: [
		['base', 'mold', SpirvBuilder],
		['base', 'mold', 'shader', SpvVal],
		['base', 'struct', [Array, Map]],
		['base', 'sys', CStructBuf],
		['base', 'sys', 'vulkan', VkPipelines]
	];

	held Int is STAGE_VERTEX: 0;
	held Int is STAGE_FRAGMENT: 4;

	held Int is STORAGE_INPUT: 1;
	held Int is STORAGE_OUTPUT: 3;
	held Int is STORAGE_PUSH_CONSTANT: 9;

	Boolean is isFragment: false;
	local Int is nextId: 1;
	local Array of Int is secDecor: Array();
	local Array of Int is secTypes: Array();
	local Array of Int is secGlobals: Array();
	local Array of Int is secBody: Array();
	local Array of Int is interfaceIds: Array();
	local Map of Int is typeCache: Map();
	local Map of Int is constCache: Map();
	local CStructBuf is f32Scratch: (bytes: 4);

	## Allocates and returns a fresh SPIR-V SSA identifier.
	Function of Int is allocId(){
		local Int is id: nextId;
		nextId: nextId + 1;
		return id;
	}

	## Emits a SPIR-V instruction with automatic word count into [sec].
	Function is emitTo(Array of Int is sec, Int is op, [Int] is args){
		local Int is count: args:length() + 1;
		sec:add(item: (count << 16) | op);
		times args:length() { (Int is i)
			sec:add(item: args:get(index: i));
		}
	}

	## Emits an instruction into the function body section and returns a typed [SpvVal].
	Function of SpvVal is emitBodyVal(Int is op, Int is resTy, [Int] is operands){
		local Int is id: allocId();
		local Int is count: operands:length() + 3;
		secBody:add(item: (count << 16) | op);
		secBody:add(item: resTy);
		secBody:add(item: id);
		times operands:length() { (Int is i)
			secBody:add(item: operands:get(index: i));
		}
		return SpvVal(id: id, typeId: resTy);
	}

	## Emits a void instruction (such as `OpStore`) into the function body section.
	Function is emitBodyVoid(Int is op, [Int] is args){
		emitTo(sec: secBody, op: op, args: args);
	}

	## Returns (or emits and caches) `OpTypeVoid`.
	Function of Int is tyVoid(){
		if { typeCache:has(key: 'void') } then { return typeCache:get(key: 'void', default: 0); }
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 19, args: [id]);
		typeCache:set(key: 'void', value: id);
		return id;
	}

	## Returns (or emits and caches) `OpTypeBool`.
	Function of Int is tyBool(){
		if { typeCache:has(key: 'bool') } then { return typeCache:get(key: 'bool', default: 0); }
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 20, args: [id]);
		typeCache:set(key: 'bool', value: id);
		return id;
	}

	## Returns (or emits and caches) signed 32-bit `OpTypeInt`.
	Function of Int is tyInt32(){
		if { typeCache:has(key: 'i32') } then { return typeCache:get(key: 'i32', default: 0); }
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 21, args: [id, 32, 1]);
		typeCache:set(key: 'i32', value: id);
		return id;
	}

	## Returns (or emits and caches) 32-bit `OpTypeFloat`.
	Function of Int is tyFloat32(){
		if { typeCache:has(key: 'f32') } then { return typeCache:get(key: 'f32', default: 0); }
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 22, args: [id, 32]);
		typeCache:set(key: 'f32', value: id);
		return id;
	}

	## Returns (or emits and caches) `vec<count>` of 32-bit floats.
	Function of Int is tyVec(Int is count){
		local String is k: "vec{{count}}";
		if { typeCache:has(key: k) } then { return typeCache:get(key: k, default: 0); }
		local Int is fTy: tyFloat32();
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 23, args: [id, fTy, count]);
		typeCache:set(key: k, value: id);
		return id;
	}

	## Returns (or emits and caches) `vec2`.
	Function of Int is tyVec2(){ return tyVec(count: 2); }

	## Returns (or emits and caches) `vec3`.
	Function of Int is tyVec3(){ return tyVec(count: 3); }

	## Returns (or emits and caches) `vec4`.
	Function of Int is tyVec4(){ return tyVec(count: 4); }

	## Returns (or emits and caches) `mat4` (4 columns of `vec4`).
	Function of Int is tyMat4(){
		if { typeCache:has(key: 'mat4') } then { return typeCache:get(key: 'mat4', default: 0); }
		local Int is v4: tyVec4();
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 24, args: [id, v4, 4]);
		typeCache:set(key: 'mat4', value: id);
		return id;
	}

	## Returns (or emits and caches) `OpTypePointer` for [storage] and [elemTy].
	Function of Int is tyPtr(Int is storage, Int is elemTy){
		local String is k: "ptr_{{storage}}_{{elemTy}}";
		if { typeCache:has(key: k) } then { return typeCache:get(key: k, default: 0); }
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 32, args: [id, storage, elemTy]);
		typeCache:set(key: k, value: id);
		return id;
	}

	## Returns (or emits and caches) a 32-bit float constant [val].
	Function of SpvVal is constF32(Float is val){
		CStructBuf:packF32At(dstAddr: f32Scratch:addr(), byteOffset: 0, val: val);
		local Int is bits: f32Scratch:getU32(offset: 0);
		local String is k: "f_{{bits}}";
		local Int is fTy: tyFloat32();
		if { constCache:has(key: k) } then {
			return SpvVal(id: constCache:get(key: k, default: 0), typeId: fTy);
		}
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 43, args: [fTy, id, bits]);
		constCache:set(key: k, value: id);
		return SpvVal(id: id, typeId: fTy);
	}

	## Returns (or emits and caches) a 32-bit signed integer constant [val].
	Function of SpvVal is constI32(Int is val){
		local String is k: "i_{{val}}";
		local Int is iTy: tyInt32();
		if { constCache:has(key: k) } then {
			return SpvVal(id: constCache:get(key: k, default: 0), typeId: iTy);
		}
		local Int is id: allocId();
		emitTo(sec: secTypes, op: 43, args: [iTy, id, val]);
		constCache:set(key: k, value: id);
		return SpvVal(id: id, typeId: iTy);
	}

	## Declares a stage `Input` variable at `layout(location = loc)` and registers it on the entry point.
	Function of SpvVal is addInput(Int is loc, Int is elemTy){
		local Int is pTy: tyPtr(storage: SpirvModule:STORAGE_INPUT, elemTy: elemTy);
		local Int is varId: allocId();
		emitTo(sec: secDecor, op: 71, args: [varId, 30, loc]);
		emitTo(sec: secGlobals, op: 59, args: [pTy, varId, SpirvModule:STORAGE_INPUT]);
		interfaceIds:add(item: varId);
		return SpvVal(id: varId, typeId: elemTy);
	}

	## Declares a stage `Output` variable at `layout(location = loc)` and registers it on the entry point.
	Function of SpvVal is addOutput(Int is loc, Int is elemTy){
		local Int is pTy: tyPtr(storage: SpirvModule:STORAGE_OUTPUT, elemTy: elemTy);
		local Int is varId: allocId();
		emitTo(sec: secDecor, op: 71, args: [varId, 30, loc]);
		emitTo(sec: secGlobals, op: 59, args: [pTy, varId, SpirvModule:STORAGE_OUTPUT]);
		interfaceIds:add(item: varId);
		return SpvVal(id: varId, typeId: elemTy);
	}

	## Declares a BuiltIn variable (e.g. `Position = 0`) and registers it on the entry point.
	Function of SpvVal is addBuiltIn(Int is builtIn, Int is storage, Int is elemTy){
		local Int is pTy: tyPtr(storage: storage, elemTy: elemTy);
		local Int is varId: allocId();
		emitTo(sec: secDecor, op: 71, args: [varId, 11, builtIn]);
		emitTo(sec: secGlobals, op: 59, args: [pTy, varId, storage]);
		interfaceIds:add(item: varId);
		return SpvVal(id: varId, typeId: elemTy);
	}

	## Declares a `PushConstant` block struct with member types [memberTypes] at byte [offsets].
	Function of Int is addPushConstantBlock([Int] is memberTypes, [Int] is offsets){
		local Int is stId: allocId();
		local Int is stCount: memberTypes:length() + 2;
		secTypes:add(item: (stCount << 16) | 30);
		secTypes:add(item: stId);
		times memberTypes:length() { (Int is i)
			secTypes:add(item: memberTypes:get(index: i));
		}
		emitTo(sec: secDecor, op: 71, args: [stId, 2]);
		local Int is mat4Ty: if({ typeCache:has(key: 'mat4') }, { typeCache:get(key: 'mat4', default: -1) }, { -1 });
		times memberTypes:length() { (Int is i)
			local Int is mTy: memberTypes:get(index: i);
			local Int is off: offsets:get(index: i);
			emitTo(sec: secDecor, op: 72, args: [stId, i, 35, off]);
			if { mTy == mat4Ty } then {
				emitTo(sec: secDecor, op: 72, args: [stId, i, 5]);
				emitTo(sec: secDecor, op: 72, args: [stId, i, 7, 16]);
			}
		}
		local Int is pTy: tyPtr(storage: SpirvModule:STORAGE_PUSH_CONSTANT, elemTy: stId);
		local Int is varId: allocId();
		emitTo(sec: secGlobals, op: 59, args: [pTy, varId, SpirvModule:STORAGE_PUSH_CONSTANT]);
		return varId;
	}

	## Assembles, validates via [VkPipelines:isValidSpirv], and materializes into a [SpirvBuilder].
	Function of SpirvBuilder is build(){
		local Int is vTy: tyVoid();
		local Int is fnTy: allocId();
		emitTo(sec: secTypes, op: 33, args: [fnTy, vTy]);
		local Int is mainId: allocId();
		local Int is entryLbl: allocId();

		local SpirvBuilder is out: ();
		out:emitHeader(bound: nextId);
		# OpCapability Shader, OpMemoryModel Logical GLSL450
		out:emitOp1(op: 17, a: 1);
		out:emitOp2(op: 14, a: 0, b: 1);
		# OpEntryPoint <stage> %main "main" <interfaceIds...>
		local Int is stage: if({ isFragment }, { SpirvModule:STAGE_FRAGMENT }, { SpirvModule:STAGE_VERTEX });
		local Array of Int is epArgs: Array([stage, mainId, SpirvBuilder:MAIN_STR_WORD, 0]);
		times interfaceIds:length() { (Int is i)
			epArgs:add(item: interfaceIds:get(index: i));
		}
		out:emitOp(op: 15, args: epArgs);
		if { isFragment } then {
			out:emitOp2(op: 16, a: mainId, b: 7);
		}
		times secDecor:length() { (Int is i) out:emitWord(w: secDecor:get(index: i)); }
		times secTypes:length() { (Int is i) out:emitWord(w: secTypes:get(index: i)); }
		times secGlobals:length() { (Int is i) out:emitWord(w: secGlobals:get(index: i)); }
		out:emitOp4(op: 54, a: vTy, b: mainId, c: 0, d: fnTy);
		out:emitOp1(op: 248, a: entryLbl);
		times secBody:length() { (Int is i) out:emitWord(w: secBody:get(index: i)); }
		out:emitWord(w: (1 << 16) | 253);
		out:emitWord(w: (1 << 16) | 56);
		out:materialize();
		if { !VkPipelines:isValidSpirv(codePtr: out:wordsAddr(), codeBytes: out:byteLength()) } then {
			out:dispose();
		}
		return out;
	}
}
