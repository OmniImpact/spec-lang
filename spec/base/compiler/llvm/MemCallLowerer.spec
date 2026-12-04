#! Package base:compiler:llvm
#! Lowers base:sysinternal:Mem and base:sys:Mem calls directly to LLVM IR intrinsics.

Class of SysinternalCallLowerer is MemCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	replace [[String]] is using: [
		['base', 'compiler', 'llvm', SysinternalCallLowerer],
		['base', 'compiler', 'llvm', IrBuilder],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'ast', CallData],
		['base', 'compiler', 'ast', NamedArg],
		['base', 'compiler', 'ir', IrType],
		['base', 'compiler', 'ir', IrInst],
		['base', 'sys', as Conditional()]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'MemCallLowerer';
	}

	replace Function of Int is order(){
		return 41;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		if({ !:isFloorTarget(call: call, domain: 'Mem') }, { return false; });
		local Int is argc: call:args:length();
		local Boolean is ok: false;
		match(on: call:name, when: [
			['init', 'classRegistryAddr', 'classRegistryCount', 'heldRegistryAddr', 'visitRegistryAddr', 'visitRegistryCount', 'arcPruneStateAddr', 'slabAlloc', 'isMultithreaded']: { ok: true; },
			['alloc', 'free', 'slabFree', 'vmAlloc', 'cstrLen', 'objToAddr', 'addrToObj', 'scalarToAny', 'retainAddr', 'releaseAddr', 'claimPoolAddr', 'internStr', 'panic', 'floatToBits', 'bitsToFloat', 'atomicLoadI32', 'atomicLoadI64', 'callConstruct', 'cstrToStr', 'typeNameOf', 'tlsGetI64']: { ok: true; },
			['realloc', 'vmFree', 'strFromBytes', 'loadI64', 'loadI32', 'loadU32', 'loadS32', 'loadByte', 'loadPtr', 'loadF64', 'atomicStoreI32', 'atomicAddI32', 'atomicSubI32', 'atomicStoreI64', 'atomicAddI64', 'callDestroy', 'callVisitArc', 'callVisitCb', 'tlsSetI64', 'randomBytes']: { ok: argc >= 2; },
			['copy', 'move', 'set', 'cmp', 'vmRealloc', 'storeI64', 'storeI32', 'storeByte', 'storePtr', 'storeF64', 'atomicCasI64', 'callVisit']: { ok: argc >= 3; }
		]);
		return ok;
	}

	local Function of String is lowerArgAsPtr(IrBuilder is b, CallData is call, String is argName, Int is posIdx){
		local Int is i: 0;
		local Boolean is found: false;
		local Expression is valExpr: Expression:Unknown;
		while({ i < call:args:length() && !found }, {
			local NamedArg is na: call:args:get(index: i);
			if({ na:name == argName }, {
				valExpr: na:value;
				found: true;
			});
			i++;
		});
		if({ !found && posIdx >= 0 && posIdx < call:args:length() }, {
			local NamedArg is pna: call:args:get(index: posIdx);
			valExpr: pna:value;
			found: true;
		});
		if({ !found }, { return 'null'; });
		local String is raw: b:lowerExpr(expr: valExpr);
		local IrType is fromTy: b:irTypeForSem(st: valExpr:getSemType());
		return b:castIfNeeded(val: raw, fromTy: fromTy, toTy: IrType:Ptr);
	}

	local Function of Boolean is isInternalMemCall(IrBuilder is b, CallData is call){
		if({ call:bareProvider:endsWith(suffix: ':sysinternal:Mem') }, { return true; });
		local Array of String is ns: b:currentClassInfo:namespaceSegments();
		if({ ns:length() >= 2 && ns:get(index: 0) == 'base' && ns:get(index: 1) == 'sysinternal' }, { return true; });
		local Boolean is isPathInternal: false;
		match(on: call:target, when: [
			Expression:Path: local Function([String] is segs){
				local Int is n: segs:length();
				if({ n >= 2 && segs:get(index: n - 1) == 'Mem' && segs:get(index: n - 2) == 'sysinternal' }, {
					isPathInternal: true;
				});
			},
			else: {}
		]);
		return isPathInternal;
	}

	local Function is emitCheckPtr(IrBuilder is b, Boolean is isInt, String is p){
		if({ !isInt }, {
			:emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_check_ptr', argTypes: [IrType:I64], args: [p]);
		});
	}

	local Function is emitCheckPtrNz(IrBuilder is b, Boolean is isInt, String is p, String is bytes){
		if({ !isInt }, {
			:emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_check_ptr_nz', argTypes: [IrType:I64, IrType:I64], args: [p, bytes]);
		});
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		local String is res: '0';
		local Boolean is isInt: :isInternalMemCall(b: b, call: call);
		match(on: call:name, when: [
			'init': { res: 'null'; },
			'alloc': {
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_alloc', argTypes: [IrType:I64], args: [n]);
			},
			'realloc': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 1, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_realloc', argTypes: [IrType:I64, IrType:I64], args: [p, n]);
			},
			'free': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_free', argTypes: [IrType:I64], args: [p]);
			},
			'slabAlloc': {
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_slab_alloc', argTypes: [], args: []);
			},
			'slabFree': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_slab_free', argTypes: [IrType:I64], args: [p]);
			},
			'vmAlloc': {
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_vm_alloc', argTypes: [IrType:I64], args: [n]);
			},
			'vmFree': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 1, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_vm_free', argTypes: [IrType:I64, IrType:I64], args: [p, n]);
			},
			'vmRealloc': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is o: :lowerNamedArg(b: b, call: call, argName: 'oldBytes', posIdx: 1, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'newBytes', posIdx: 2, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_vm_realloc', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [p, o, n]);
			},
			'isMultithreaded': {
				res: :emitSysCall(b: b, retType: IrType:I1, callee: '__spec_mem_is_multithreaded', argTypes: [], args: []);
			},
			'randomBytes': {
				local String is d: :lowerNamedArg(b: b, call: call, argName: 'dstAddr', posIdx: 0, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'len', posIdx: 1, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_random_bytes', argTypes: [IrType:I64, IrType:I64], args: [d, n]);
			},
			'copy': {
				local String is d: :lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is s: :lowerNamedArg(b: b, call: call, argName: 'src', posIdx: 1, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 2, defVal: '0');
				:emitCheckPtrNz(b: b, isInt: isInt, p: d, bytes: n);
				:emitCheckPtrNz(b: b, isInt: isInt, p: s, bytes: n);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_copy', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, s, n]);
			},
			'move': {
				local String is d: :lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is s: :lowerNamedArg(b: b, call: call, argName: 'src', posIdx: 1, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 2, defVal: '0');
				:emitCheckPtrNz(b: b, isInt: isInt, p: d, bytes: n);
				:emitCheckPtrNz(b: b, isInt: isInt, p: s, bytes: n);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_move', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, s, n]);
			},
			'set': {
				local String is d: :lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'byteVal', posIdx: 1, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 2, defVal: '0');
				:emitCheckPtrNz(b: b, isInt: isInt, p: d, bytes: n);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_set', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, v, n]);
			},
			'cmp': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 0, defVal: '0');
				local String is bArg: :lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 1, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'bytes', posIdx: 2, defVal: '0');
				:emitCheckPtrNz(b: b, isInt: isInt, p: a, bytes: n);
				:emitCheckPtrNz(b: b, isInt: isInt, p: bArg, bytes: n);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_cmp', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [a, bArg, n]);
			},
			'cstrLen': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'cstrAddr', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_cstr_len', argTypes: [IrType:I64], args: [p]);
			},
			'loadI64': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_load_i64', argTypes: [IrType:I64, IrType:I64], args: [p, off]);
			},
			'storeI64': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 2, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_store_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [p, off, v]);
			},
			'loadI32': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_load_i32', argTypes: [IrType:I64, IrType:I64], args: [p, off]);
			},
			'loadU32': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_load_u32', argTypes: [IrType:I64, IrType:I64], args: [p, off]);
			},
			'loadS32': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_load_s32', argTypes: [IrType:I64, IrType:I64], args: [p, off]);
			},
			'storeI32': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 2, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_store_i32', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [p, off, v]);
			},
			'loadByte': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_load_byte', argTypes: [IrType:I64, IrType:I64], args: [p, off]);
			},
			'storeByte': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 2, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_store_byte', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [p, off, v]);
			},
			'loadPtr': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				local String is rawPtr: if({ call:args:length() >= 3 }, {
					local String is defP: :lowerArgAsPtr(b: b, call: call, argName: 'default', posIdx: 2);
					:emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_load_ptr_or', argTypes: [IrType:I64, IrType:I64, IrType:Ptr], args: [p, off, defP])
				}, {
					:emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_load_ptr', argTypes: [IrType:I64, IrType:I64], args: [p, off])
				});
				res: b:castIfNeeded(val: rawPtr, fromTy: IrType:Ptr, toTy: b:irTypeForSem(st: expr:getSemType()));
			},
			'storePtr': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				local String is vp: :lowerArgAsPtr(b: b, call: call, argName: 'val', posIdx: 2);
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_store_ptr', argTypes: [IrType:I64, IrType:I64, IrType:Ptr], args: [p, off, vp]);
			},
			'loadF64': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:F64, callee: '__spec_mem_load_f64', argTypes: [IrType:I64, IrType:I64], args: [p, off]);
			},
			'storeF64': {
				local String is p: :lowerNamedArg(b: b, call: call, argName: 'ptr', posIdx: 0, defVal: '0');
				local String is off: :lowerNamedArg(b: b, call: call, argName: 'byteOffset', posIdx: 1, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 2, defVal: '0.0');
				:emitCheckPtr(b: b, isInt: isInt, p: p);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_store_f64', argTypes: [IrType:I64, IrType:I64, IrType:F64], args: [p, off, v]);
			},
			'objToAddr': {
				local String is vp: :lowerArgAsPtr(b: b, call: call, argName: 'obj', posIdx: 0);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_obj_to_addr', argTypes: [IrType:Ptr], args: [vp]);
			},
			'addrToObj': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				local String is rawPtr: if({ call:args:length() >= 2 }, {
					local String is defP: :lowerArgAsPtr(b: b, call: call, argName: 'default', posIdx: 1);
					:emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_addr_to_obj_or', argTypes: [IrType:I64, IrType:Ptr], args: [a, defP])
				}, {
					:emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_addr_to_obj', argTypes: [IrType:I64], args: [a])
				});
				res: b:castIfNeeded(val: rawPtr, fromTy: IrType:Ptr, toTy: b:irTypeForSem(st: expr:getSemType()));
			},
			'scalarToAny': {
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 0, defVal: '0');
				local String is rawPtr: :emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_addr_to_obj', argTypes: [IrType:I64], args: [v]);
				res: b:castIfNeeded(val: rawPtr, fromTy: IrType:Ptr, toTy: b:irTypeForSem(st: expr:getSemType()));
			},
			'retainAddr': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'objAddr', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_retain_addr', argTypes: [IrType:I64], args: [a]);
			},
			'releaseAddr': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'objAddr', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_release_addr', argTypes: [IrType:I64], args: [a]);
			},
			'claimPoolAddr': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'objAddr', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_claim_pool_addr', argTypes: [IrType:I64], args: [a]);
			},
			'strFromBytes': {
				local String is src: :lowerNamedArg(b: b, call: call, argName: 'srcAddr', posIdx: 0, defVal: '0');
				local String is n: :lowerNamedArg(b: b, call: call, argName: 'len', posIdx: 1, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_str_from_bytes', argTypes: [IrType:I64, IrType:I64], args: [src, n]);
				b:emitClaimPool(val: res);
			},
			'internStr': {
				local String is sp: :lowerArgAsPtr(b: b, call: call, argName: 's', posIdx: 0);
				res: :emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_intern_str', argTypes: [IrType:Ptr], args: [sp]);
			},
			'panic': {
				local String is sp: :lowerArgAsPtr(b: b, call: call, argName: 'msg', posIdx: 0);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_panic', argTypes: [IrType:Ptr], args: [sp]);
			},
			'floatToBits': {
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 0, defVal: '0.0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_float_to_bits', argTypes: [IrType:F64], args: [v]);
			},
			'bitsToFloat': {
				local String is bits: :lowerNamedArg(b: b, call: call, argName: 'bits', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:F64, callee: '__spec_mem_bits_to_float', argTypes: [IrType:I64], args: [bits]);
			},
			'atomicLoadI32': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_atomic_load_i32', argTypes: [IrType:I64], args: [a]);
			},
			'atomicStoreI32': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_atomic_store_i32', argTypes: [IrType:I64, IrType:I64], args: [a, v]);
			},
			'atomicAddI32': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				local String is d: :lowerNamedArg(b: b, call: call, argName: 'delta', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_atomic_add_i32', argTypes: [IrType:I64, IrType:I64], args: [a, d]);
			},
			'atomicSubI32': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				local String is d: :lowerNamedArg(b: b, call: call, argName: 'delta', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_atomic_sub_i32', argTypes: [IrType:I64, IrType:I64], args: [a, d]);
			},
			'atomicLoadI64': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [a]);
			},
			'atomicStoreI64': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [a, v]);
			},
			'atomicAddI64': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				local String is d: :lowerNamedArg(b: b, call: call, argName: 'delta', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_atomic_add_i64', argTypes: [IrType:I64, IrType:I64], args: [a, d]);
			},
			'atomicCasI64': {
				local String is a: :lowerNamedArg(b: b, call: call, argName: 'addr', posIdx: 0, defVal: '0');
				local String is exp: :lowerNamedArg(b: b, call: call, argName: 'expected', posIdx: 1, defVal: '0');
				local String is des: :lowerNamedArg(b: b, call: call, argName: 'desired', posIdx: 2, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: a);
				res: :emitSysCall(b: b, retType: IrType:I1, callee: '__spec_mem_atomic_cas_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [a, exp, des]);
			},
			'callDestroy': {
				local String is fn: :lowerNamedArg(b: b, call: call, argName: 'fnPtr', posIdx: 0, defVal: '0');
				local String is obj: :lowerNamedArg(b: b, call: call, argName: 'objPtr', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: fn);
				:emitCheckPtr(b: b, isInt: isInt, p: obj);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_call_destroy', argTypes: [IrType:I64, IrType:I64], args: [fn, obj]);
			},
			'callVisit': {
				local String is fn: :lowerNamedArg(b: b, call: call, argName: 'fnPtr', posIdx: 0, defVal: '0');
				local String is obj: :lowerNamedArg(b: b, call: call, argName: 'objPtr', posIdx: 1, defVal: '0');
				local String is cb: :lowerNamedArg(b: b, call: call, argName: 'cbPtr', posIdx: 2, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: fn);
				:emitCheckPtr(b: b, isInt: isInt, p: obj);
				:emitCheckPtr(b: b, isInt: isInt, p: cb);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_call_visit', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [fn, obj, cb]);
			},
			'callVisitArc': {
				local String is fn: :lowerNamedArg(b: b, call: call, argName: 'fnPtr', posIdx: 0, defVal: '0');
				local String is obj: :lowerNamedArg(b: b, call: call, argName: 'objPtr', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: fn);
				:emitCheckPtr(b: b, isInt: isInt, p: obj);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_call_visit_arc', argTypes: [IrType:I64, IrType:I64], args: [fn, obj]);
			},
			'callVisitCb': {
				local String is cb: :lowerNamedArg(b: b, call: call, argName: 'cbPtr', posIdx: 0, defVal: '0');
				local String is ch: :lowerNamedArg(b: b, call: call, argName: 'childAddr', posIdx: 1, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: cb);
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_call_visit_cb', argTypes: [IrType:I64, IrType:I64], args: [cb, ch]);
			},
			'callConstruct': {
				local String is fn: :lowerNamedArg(b: b, call: call, argName: 'fnAddr', posIdx: 0, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: fn);
				res: :emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_call_construct', argTypes: [IrType:I64], args: [fn]);
			},
			'classRegistryAddr': {
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_class_reg_addr', argTypes: [], args: []);
			},
			'classRegistryCount': {
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_class_reg_count', argTypes: [], args: []);
			},
			'heldRegistryAddr': {
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_held_reg_addr', argTypes: [], args: []);
			},
			'visitRegistryAddr': {
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_visit_reg_addr', argTypes: [], args: []);
			},
			'visitRegistryCount': {
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_visit_reg_count', argTypes: [], args: []);
			},
			'arcPruneStateAddr': {
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_arc_prune_state_addr', argTypes: [], args: []);
			},
			'cstrToStr': {
				local String is ca: :lowerNamedArg(b: b, call: call, argName: 'cstrAddr', posIdx: 0, defVal: '0');
				:emitCheckPtr(b: b, isInt: isInt, p: ca);
				res: :emitSysCall(b: b, retType: IrType:Ptr, callee: '__spec_mem_cstr_to_str', argTypes: [IrType:I64], args: [ca]);
			},
			'typeNameOf': {
				local String is op: :lowerArgAsPtr(b: b, call: call, argName: 'obj', posIdx: 0);
				res: :emitSysCall(b: b, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [op]);
			},
			'tlsGetI64': {
				local String is sl: :lowerNamedArg(b: b, call: call, argName: 'slot', posIdx: 0, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:I64, callee: '__spec_mem_tls_get_i64', argTypes: [IrType:I64], args: [sl]);
			},
			'tlsSetI64': {
				local String is sl: :lowerNamedArg(b: b, call: call, argName: 'slot', posIdx: 0, defVal: '0');
				local String is v: :lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 1, defVal: '0');
				res: :emitSysCall(b: b, retType: IrType:Void, callee: '__spec_mem_tls_set_i64', argTypes: [IrType:I64, IrType:I64], args: [sl, v]);
			}
		]);
		return res;
	}
}
