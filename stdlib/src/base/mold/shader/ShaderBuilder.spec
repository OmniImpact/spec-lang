#! Package base:mold:shader
#! Ergonomic high-level shader DSL layered over [SpirvModule] for safe Vulkan vertex and fragment shaders.

## Declarative shader builder providing typed I/O, push constants, and vector/scalar math over [SpirvModule].
Class is ShaderBuilder{
	replace [String] is namespace: ['base', 'mold', 'shader'];

	merge [[String]] is using: [
		['base', 'mold', SpirvBuilder],
		['base', 'mold', 'shader', [SpirvModule, SpvVal]]
	];

	SpirvModule is mod: ();

	## Creates a vertex (`isFragment: false`) or fragment (`isFragment: true`) shader builder.
	replace Function is init(Boolean is isFragment: false){
		mod: SpirvModule(isFragment: isFragment);
	}

	## Declares a `layout(location = loc) in vec3` variable.
	Function of SpvVal is inVec3(Int is loc){ return mod:addInput(loc: loc, elemTy: mod:tyVec3()); }

	## Declares a `layout(location = loc) in vec4` variable.
	Function of SpvVal is inVec4(Int is loc){ return mod:addInput(loc: loc, elemTy: mod:tyVec4()); }

	## Declares a `layout(location = loc) out vec3` variable.
	Function of SpvVal is outVec3(Int is loc){ return mod:addOutput(loc: loc, elemTy: mod:tyVec3()); }

	## Declares a `layout(location = loc) out vec4` variable.
	Function of SpvVal is outVec4(Int is loc){ return mod:addOutput(loc: loc, elemTy: mod:tyVec4()); }

	## Declares `gl_Position` (`BuiltIn Position`, `Output vec4`).
	Function of SpvVal is outPosition(){
		return mod:addBuiltIn(builtIn: 0, storage: SpirvModule:STORAGE_OUTPUT, elemTy: mod:tyVec4());
	}

	## Declares a push-constant block struct and returns its variable ID.
	Function of Int is pushBlock([Int] is memberTypes, [Int] is offsets){
		return mod:addPushConstantBlock(memberTypes: memberTypes, offsets: offsets);
	}

	## Loads member [index] of type [elemTy] from push-constant block [blockId].
	Function of SpvVal is loadPush(Int is blockId, Int is index, Int is elemTy){
		local SpvVal is idxC: mod:constI32(val: index);
		local Int is pTy: mod:tyPtr(storage: SpirvModule:STORAGE_PUSH_CONSTANT, elemTy: elemTy);
		local SpvVal is ptr: mod:emitBodyVal(op: 65, resTy: pTy, operands: [blockId, idxC:id]);
		return mod:emitBodyVal(op: 61, resTy: elemTy, operands: [ptr:id]);
	}

	## Loads the current value of variable [varVal].
	Function of SpvVal is load(SpvVal is varVal){
		return mod:emitBodyVal(op: 61, resTy: varVal:typeId, operands: [varVal:id]);
	}

	## Stores [value] into output variable [varVal].
	Function is store(SpvVal is varVal, SpvVal is value){
		mod:emitBodyVoid(op: 62, args: [varVal:id, value:id]);
	}

	## Emits a 32-bit float constant [val].
	Function of SpvVal is f32(Float is val){ return mod:constF32(val: val); }

	## Extracts scalar component [idx] (`0..3`) from vector [v].
	Function of SpvVal is extract(SpvVal is v, Int is idx){
		return mod:emitBodyVal(op: 81, resTy: mod:tyFloat32(), operands: [v:id, idx]);
	}

	## Swizzles `.xyz` from a `vec4` into a `vec3`.
	Function of SpvVal is xyz(SpvVal is v4){
		return mod:emitBodyVal(op: 79, resTy: mod:tyVec3(), operands: [v4:id, v4:id, 0, 1, 2]);
	}

	## Constructs `vec4(v3, w)` from a `vec3` and scalar `f32`.
	Function of SpvVal is vec4From3(SpvVal is v3, SpvVal is w){
		local SpvVal is x: extract(v: v3, idx: 0);
		local SpvVal is y: extract(v: v3, idx: 1);
		local SpvVal is z: extract(v: v3, idx: 2);
		return mod:emitBodyVal(op: 80, resTy: mod:tyVec4(), operands: [x:id, y:id, z:id, w:id]);
	}

	## Floating-point addition `a + b` (scalar or matching vector).
	Function of SpvVal is add(SpvVal is a, SpvVal is b){
		return mod:emitBodyVal(op: 129, resTy: a:typeId, operands: [a:id, b:id]);
	}

	## Floating-point subtraction `a - b` (scalar or matching vector).
	Function of SpvVal is sub(SpvVal is a, SpvVal is b){
		return mod:emitBodyVal(op: 131, resTy: a:typeId, operands: [a:id, b:id]);
	}

	## Floating-point multiplication `a * b` (scalar or matching vector).
	Function of SpvVal is mul(SpvVal is a, SpvVal is b){
		return mod:emitBodyVal(op: 133, resTy: a:typeId, operands: [a:id, b:id]);
	}

	## Floating-point negation `-a`.
	Function of SpvVal is neg(SpvVal is a){
		return mod:emitBodyVal(op: 127, resTy: a:typeId, operands: [a:id]);
	}

	## Vector dot product `dot(a, b)`.
	Function of SpvVal is dot(SpvVal is a, SpvVal is b){
		return mod:emitBodyVal(op: 148, resTy: mod:tyFloat32(), operands: [a:id, b:id]);
	}

	## Matrix-vector multiplication `m * v` (`mat4 * vec4 -> vec4`).
	Function of SpvVal is mat4Mul(SpvVal is m, SpvVal is v){
		return mod:emitBodyVal(op: 145, resTy: mod:tyVec4(), operands: [m:id, v:id]);
	}

	## Ordered less-than comparison `a < b`.
	Function of SpvVal is lt(SpvVal is a, SpvVal is b){
		return mod:emitBodyVal(op: 184, resTy: mod:tyBool(), operands: [a:id, b:id]);
	}

	## Conditional select `cond ? tVal : fVal`.
	Function of SpvVal is select(SpvVal is cond, SpvVal is tVal, SpvVal is fVal){
		return mod:emitBodyVal(op: 169, resTy: tVal:typeId, operands: [cond:id, tVal:id, fVal:id]);
	}

	## Clamps scalar [x] to at least [minVal] (`max(x, minVal)`).
	Function of SpvVal is maxF32(SpvVal is x, SpvVal is minVal){
		return select(cond: lt(a: x, b: minVal), tVal: minVal, fVal: x);
	}

	## Cubic Hermite smoothstep `t * t * (3.0 - 2.0 * t)` for [t] in `[0, 1]`.
	Function of SpvVal is smoothstep01(SpvVal is t){
		local SpvVal is t2: mul(a: t, b: t);
		local SpvVal is twoT: mul(a: f32(val: 2.0), b: t);
		local SpvVal is factor: sub(a: f32(val: 3.0), b: twoT);
		return mul(a: t2, b: factor);
	}

	## Builds and validates the SPIR-V module, returning a materialized [SpirvBuilder].
	Function of SpirvBuilder is build(){
		return mod:build();
	}
}
