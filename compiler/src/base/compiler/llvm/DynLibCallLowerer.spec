#! Package base:compiler:llvm
#! Lowers base:sys:DynLib and base:sysinternal:DynLib calls directly to LLVM IR
#! indirect C-ABI calls with zero trampoline or boxing overhead.

Class of SysinternalCallLowerer is DynLibCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [SysinternalCallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [Expression, CallData, NamedArg, SemType]],
		['base', 'compiler', 'ir', [IrInst, IrType]]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'DynLibCallLowerer';
	}

	replace Function of Int is order(){
		return 42;
	}

	local Function of Int is parseCallArity(Str is methodName, Str is prefix){
		if { !methodName:startsWith(prefix: prefix) } then { return -1; }
		local String is tail: methodName:substring(start: prefix:length(), end: methodName:length());
		return match(on: tail, when: [
			'0': { 0 },
			'1': { 1 },
			'2': { 2 },
			'3': { 3 },
			'4': { 4 },
			'5': { 5 },
			'6': { 6 },
			'7': { 7 },
			'8': { 8 },
			'9': { 9 },
			'10': { 10 },
			else: { -1 }
		]);
	}

	local Function of Boolean is isTypedCallName(Str is nm){
		return nm == 'callI64' || nm == 'callI32' || nm == 'callU32'
			|| nm == 'callI16' || nm == 'callU16'
			|| nm == 'callI8' || nm == 'callU8'
			|| nm == 'callF64' || nm == 'callF32'
			|| nm == 'callPtr' || nm == 'callVoid';
	}

	local Function of Boolean is isVarCallName(Str is nm){
		return nm == 'callVarI32' || nm == 'callVarI64' || nm == 'callVarVoid';
	}

	local Function of Boolean is isPublicDynLibTarget(CallData is call){
		if { call:bareProvider == 'DynLib' || call:bareProvider == 'base:sys:DynLib' } then { return true; }
		local SemType is tSem: call:target:getSemType();
		local String is tBase: tSem:baseName();
		if { tBase == 'DynLib' || tBase == 'base:sys:DynLib' } then { return true; }
		local Boolean is matched: false;
		match call:target when [
			Expression:Ident: local Function(String is tn){
				if { tn == 'DynLib' } then { matched: true; }
			},
			Expression:Path: local Function([String] is segs){
				local Int is n: segs:length();
				if { n >= 2 && segs:get(index: n - 1) == 'DynLib' && segs:get(index: n - 2) == 'sys' } then {
					matched: true;
				}
			}
		] default {}
		return matched;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		if { isTypedCallName(nm: call:name) && (isPublicDynLibTarget(call: call) || isFloorTarget(call: call, domain: 'DynLib')) } then {
			return call:args:length() >= 1;
		}
		if { isVarCallName(nm: call:name) && (isPublicDynLibTarget(call: call) || isFloorTarget(call: call, domain: 'DynLib')) } then {
			return call:args:length() >= 2;
		}
		if { !isFloorTarget(call: call, domain: 'DynLib') } then { return false; }
		if { call:name == 'init' || call:name == 'osLastErrno' || call:name == 'osLastErrorCstr' } then { return true; }
		if { call:name == 'open' || call:name == 'close' } then { return call:args:length() >= 1; }
		if { call:name == 'sym' } then { return call:args:length() >= 2; }
		local Int is a64: parseCallArity(methodName: call:name, prefix: 'callI64_');
		if { a64 >= 0 } then { return call:args:length() >= a64 + 1; }
		local Int is a32: parseCallArity(methodName: call:name, prefix: 'callI32_');
		if { a32 >= 0 } then { return call:args:length() >= a32 + 1; }
		local Int is av: parseCallArity(methodName: call:name, prefix: 'callVoid_');
		if { av >= 0 } then { return call:args:length() >= av + 1; }
		return false;
	}

	local Function of String is lowerIndirectCall(IrBuilder is b, CallData is call, Str is kind, IrType is retTy, Int is arity){
		local [IrType] is argTypes: [IrType:I64];
		local String is fnVal: lowerNamedArg(b: b, call: call, argName: 'fnPtr', posIdx: 0, defVal: '0');
		if { b:debugMode } then {
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_dynlib_check_fn_i64', argTypes: [IrType:I64], args: [fnVal]));
		}
		local [String] is args: [fnVal];
		local Int is k: 0;
		while { k < arity } {
			argTypes:push(item: IrType:I64);
			args:push(item: lowerNamedArg(b: b, call: call, argName: "a{{k}}", posIdx: k + 1, defVal: '0'));
			k++;
		}
		return emitSysCall(b: b, retType: retTy, callee: "__spec_dynlib_call_{{kind}}_{{arity}}", argTypes: argTypes, args: args);
	}

	local Function of String is lowerTypedCall(IrBuilder is b, CallData is call){
		local Int is fnIdx: -1;
		local Int is i: 0;
		while { i < call:args:length() && fnIdx < 0 } {
			if { call:args:get(index: i):name == 'fnPtr' } then { fnIdx: i; }
			i++;
		}
		if { fnIdx < 0 } then { fnIdx: 0; }
		local Expression is fnExpr: call:args:get(index: fnIdx):value;
		local String is fnAddrVal: b:lowerExpr(expr: fnExpr);
		local IrType is fnAddrTy: b:irTypeForSem(st: fnExpr:getSemType());
		local String is fnPtrVal: fnAddrVal;
		if { fnAddrTy != IrType:Ptr } then {
			fnPtrVal: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: fnPtrVal, val: fnAddrVal, fromType: fnAddrTy, toType: IrType:Ptr));
		}
		if { b:debugMode } then {
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_dynlib_check_fn', argTypes: [IrType:Ptr], args: [fnPtrVal]));
		}

		local [IrType] is argTypes: [];
		local [String] is argVals: [];
		times call:args:length() { (Int is ai)
			if { ai != fnIdx } then {
				local NamedArg is na: call:args:get(index: ai);
				local String is av: b:lowerExpr(expr: na:value);
				local IrType is aty: b:irTypeForSem(st: na:value:getSemType());
				if { aty == IrType:I1 } then {
					local String is bVal: b:nextTmp();
					b:emit(inst: IrInst:IrCastU(dst: bVal, val: av, fromType: IrType:I1, toType: IrType:I8));
					argTypes:push(item: IrType:I8);
					argVals:push(item: bVal);
				} else {
					argTypes:push(item: aty);
					argVals:push(item: av);
				}
			}
		}

		local Str is nm: call:name;
		if { nm == 'callVoid' } then {
			b:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: fnPtrVal, argTypes: argTypes, args: argVals));
			return '0';
		}

		local IrType is rawRetTy: IrType:I64;
		local Boolean is extendSigned: false;
		local Boolean is extendUnsigned: false;
		if { nm == 'callI32' } then { rawRetTy: IrType:I32; extendSigned: true; }
		if { nm == 'callU32' } then { rawRetTy: IrType:I32; extendUnsigned: true; }
		if { nm == 'callI16' } then { rawRetTy: IrType:I16; extendSigned: true; }
		if { nm == 'callU16' } then { rawRetTy: IrType:I16; extendUnsigned: true; }
		if { nm == 'callI8' } then { rawRetTy: IrType:I8; extendSigned: true; }
		if { nm == 'callU8' } then { rawRetTy: IrType:I8; extendUnsigned: true; }
		if { nm == 'callF64' } then { rawRetTy: IrType:F64; }
		if { nm == 'callF32' } then { rawRetTy: IrType:F32; }
		if { nm == 'callPtr' } then { rawRetTy: IrType:Ptr; }

		local String is rawDst: b:nextTmp();
		b:emit(inst: IrInst:IndirectCall(dst: rawDst, hasDst: true, retType: rawRetTy, fnPtr: fnPtrVal, argTypes: argTypes, args: argVals));
		if { extendSigned } then {
			local String is extS: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: extS, val: rawDst, fromType: rawRetTy, toType: IrType:I64));
			return extS;
		}
		if { extendUnsigned } then {
			local String is extU: b:nextTmp();
			b:emit(inst: IrInst:IrCastU(dst: extU, val: rawDst, fromType: rawRetTy, toType: IrType:I64));
			return extU;
		}
		return rawDst;
	}

	local Function of String is lowerVarTypedCall(IrBuilder is b, CallData is call){
		local Int is fnIdx: -1;
		local Int is fcIdx: -1;
		times call:args:length() { (Int is ai)
			local String is an: call:args:get(index: ai):name;
			if { an == 'fnPtr' && fnIdx < 0 } then { fnIdx: ai; }
			if { an == 'fixedCount' && fcIdx < 0 } then { fcIdx: ai; }
		}
		if { fnIdx < 0 } then { fnIdx: 0; }
		if { fcIdx < 0 } then { fcIdx: if({ fnIdx == 0 }, { 1 }, { 0 }); }

		local Expression is fnExpr: call:args:get(index: fnIdx):value;
		local String is fnAddrVal: b:lowerExpr(expr: fnExpr);
		local IrType is fnAddrTy: b:irTypeForSem(st: fnExpr:getSemType());
		local String is fnPtrVal: fnAddrVal;
		if { fnAddrTy != IrType:Ptr } then {
			fnPtrVal: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: fnPtrVal, val: fnAddrVal, fromType: fnAddrTy, toType: IrType:Ptr));
		}
		if { b:debugMode } then {
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_dynlib_check_fn', argTypes: [IrType:Ptr], args: [fnPtrVal]));
		}

		local Int is fixedCount: 0;
		local Expression is fcExpr: call:args:get(index: fcIdx):value;
		match fcExpr when [
			Expression:NumberLit: local Function(Int is v, String is t){
				fixedCount: if({ t != '' }, { t as Int }, { v });
			}
		] default {}

		local [IrType] is fixedTypes: [];
		local [IrType] is argTypes: [];
		local [String] is argVals: [];
		local Int is cArgPos: 0;
		times call:args:length() { (Int is ai)
			if { ai != fnIdx && ai != fcIdx } then {
				local NamedArg is na: call:args:get(index: ai);
				local String is av: b:lowerExpr(expr: na:value);
				local IrType is aty: b:irTypeForSem(st: na:value:getSemType());
				local Boolean is isVarTail: cArgPos >= fixedCount;
				if { isVarTail } then {
					if { aty == IrType:F32 } then {
						local String is dVal: b:nextTmp();
						b:emit(inst: IrInst:IrCast(dst: dVal, val: av, fromType: IrType:F32, toType: IrType:F64));
						argTypes:push(item: IrType:F64);
						argVals:push(item: dVal);
					} else if { aty == IrType:I1 || aty == IrType:I8 || aty == IrType:I16 } then {
						local String is iVal: b:nextTmp();
						if { aty == IrType:I1 } then {
							b:emit(inst: IrInst:IrCastU(dst: iVal, val: av, fromType: IrType:I1, toType: IrType:I32));
						} else {
							b:emit(inst: IrInst:IrCast(dst: iVal, val: av, fromType: aty, toType: IrType:I32));
						}
						argTypes:push(item: IrType:I32);
						argVals:push(item: iVal);
					} else {
						argTypes:push(item: aty);
						argVals:push(item: av);
					}
				} else {
					if { aty == IrType:I1 } then {
						local String is bVal: b:nextTmp();
						b:emit(inst: IrInst:IrCastU(dst: bVal, val: av, fromType: IrType:I1, toType: IrType:I8));
						fixedTypes:push(item: IrType:I8);
						argTypes:push(item: IrType:I8);
						argVals:push(item: bVal);
					} else {
						fixedTypes:push(item: aty);
						argTypes:push(item: aty);
						argVals:push(item: av);
					}
				}
				cArgPos++;
			}
		}

		local Str is nm: call:name;
		if { nm == 'callVarVoid' } then {
			b:emit(inst: IrInst:IndirectCallVariadic(
				dst: '', hasDst: false, retType: IrType:Void, fnPtr: fnPtrVal,
				fixedTypes: fixedTypes, argTypes: argTypes, args: argVals
			));
			return '0';
		}
		if { nm == 'callVarI32' } then {
			local String is rawDst: b:nextTmp();
			b:emit(inst: IrInst:IndirectCallVariadic(
				dst: rawDst, hasDst: true, retType: IrType:I32, fnPtr: fnPtrVal,
				fixedTypes: fixedTypes, argTypes: argTypes, args: argVals
			));
			local String is extS: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: extS, val: rawDst, fromType: IrType:I32, toType: IrType:I64));
			return extS;
		}
		local String is dst64: b:nextTmp();
		b:emit(inst: IrInst:IndirectCallVariadic(
			dst: dst64, hasDst: true, retType: IrType:I64, fnPtr: fnPtrVal,
			fixedTypes: fixedTypes, argTypes: argTypes, args: argVals
		));
		return dst64;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		if { isTypedCallName(nm: call:name) && (isPublicDynLibTarget(call: call) || isFloorTarget(call: call, domain: 'DynLib')) } then {
			return lowerTypedCall(b: b, call: call);
		}
		if { isVarCallName(nm: call:name) && (isPublicDynLibTarget(call: call) || isFloorTarget(call: call, domain: 'DynLib')) } then {
			return lowerVarTypedCall(b: b, call: call);
		}
		if { call:name == 'init' } then { return 'null'; }
		if { call:name == 'open' } then {
			local String is p: lowerNamedArg(b: b, call: call, argName: 'pathCstr', posIdx: 0, defVal: '0');
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_dynlib_open', argTypes: [IrType:I64], args: [p]);
		}
		if { call:name == 'sym' } then {
			local String is h: lowerNamedArg(b: b, call: call, argName: 'handle', posIdx: 0, defVal: '0');
			local String is n: lowerNamedArg(b: b, call: call, argName: 'nameCstr', posIdx: 1, defVal: '0');
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_dynlib_sym', argTypes: [IrType:I64, IrType:I64], args: [h, n]);
		}
		if { call:name == 'close' } then {
			local String is h: lowerNamedArg(b: b, call: call, argName: 'handle', posIdx: 0, defVal: '0');
			return emitSysCall(b: b, retType: IrType:Void, callee: 'spec_pal_dynlib_close', argTypes: [IrType:I64], args: [h]);
		}
		if { call:name == 'osLastErrno' } then {
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_os_last_errno', argTypes: [], args: []);
		}
		if { call:name == 'osLastErrorCstr' } then {
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_os_last_error_cstr', argTypes: [], args: []);
		}
		local Int is a64: parseCallArity(methodName: call:name, prefix: 'callI64_');
		if { a64 >= 0 } then {
			return lowerIndirectCall(b: b, call: call, kind: 'i64', retTy: IrType:I64, arity: a64);
		}
		local Int is a32: parseCallArity(methodName: call:name, prefix: 'callI32_');
		if { a32 >= 0 } then {
			return lowerIndirectCall(b: b, call: call, kind: 'i32', retTy: IrType:I64, arity: a32);
		}
		local Int is av: parseCallArity(methodName: call:name, prefix: 'callVoid_');
		if { av >= 0 } then {
			return lowerIndirectCall(b: b, call: call, kind: 'void', retTy: IrType:Void, arity: av);
		}
		return '0';
	}
}
