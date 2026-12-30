#! Package base:compiler:lower
#! Lowers base:sys:DynLib and base:sysinternal:DynLib calls directly to LLVM IR
#! indirect C-ABI calls with zero trampoline or boxing overhead.

Class of SysinternalCallLowerer is DynLibCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [CAbiStructClassifier, SysinternalCallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [ClassInfo, Expression, CallData, Member, MemberKind, NamedArg, SemType]],
		['base', 'compiler', 'ir', [IrInst, IrType, RuntimeSymbols]]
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

	local Function of Boolean is isStructCallName(Str is nm){
		return nm == 'callSret' || nm == 'callStruct';
	}

	local Function of String is scalarIrTypeToLlvm(IrType is ty){
		return match(on: ty, when: [
			IrType:Void: { 'void' },
			IrType:I1: { 'i8' },
			IrType:I8: { 'i8' },
			IrType:I16: { 'i16' },
			IrType:I32: { 'i32' },
			IrType:I64: { 'i64' },
			IrType:I128: { 'i128' },
			IrType:F32: { 'float' },
			IrType:F64: { 'double' },
			IrType:Ptr: { 'ptr' }
		]);
	}

	local Function of Int is resolveConstInt(IrBuilder is b, Expression is expr){
		local Int is res: 0;
		match expr when [
			Expression:NumberLit: local Function(Int is v, String is t){
				res: if({ t != '' }, { t as Int }, { v });
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() >= 2 } then {
					local String is clsNm: segs:get(index: segs:length() - 2, default: '');
					local String is fldNm: segs:get(index: segs:length() - 1, default: '');
					if { b:clsMap:has(key: clsNm) } then {
						local ClassInfo is ci: b:clsMap:get(key: clsNm, default: ClassInfo:EMPTY);
						times ci:members:length() { (Int is mi)
							local Member is m: ci:members:get(index: mi);
							if { m:kind == MemberKind:FIELD && m:name == fldNm && m:hasInit } then {
								match m:initExpr when [
									Expression:NumberLit: local Function(Int is v, String is t){
										res: if({ t != '' }, { t as Int }, { v });
									}
								] default {}
							}
						}
					}
				}
			}
		] default {}
		return res;
	}

	local Function of String is resolveConstString(IrBuilder is b, Expression is expr){
		local String is res: '';
		match expr when [
			Expression:StringLit: local Function(String is v){ res: v; },
			Expression:Path: local Function([String] is segs){
				if { segs:length() >= 2 } then {
					local String is clsNm: segs:get(index: segs:length() - 2, default: '');
					local String is fldNm: segs:get(index: segs:length() - 1, default: '');
					if { b:clsMap:has(key: clsNm) } then {
						local ClassInfo is ci: b:clsMap:get(key: clsNm, default: ClassInfo:EMPTY);
						times ci:members:length() { (Int is mi)
							local Member is m: ci:members:get(index: mi);
							if { m:kind == MemberKind:FIELD && m:name == fldNm && m:hasInit } then {
								match m:initExpr when [
									Expression:StringLit: local Function(String is v){ res: v; }
								] default {}
							}
						}
					}
				}
			}
		] default {}
		return res;
	}

	local Function of Boolean is isStructArgExpr(Expression is expr){
		local Boolean is hit: false;
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { (cd:name == 'byVal' || cd:name == 'structVal') && (isPublicDynLibTarget(call: cd) || isFloorTarget(call: cd, domain: 'DynLib')) } then {
					hit: true;
				}
			}
		] default {}
		return hit;
	}

	local Function of Boolean is hasAnyStructArg(CallData is call, Int is skipIdx){
		local Boolean is found: false;
		times call:args:length() { (Int is ai)
			if { ai != skipIdx && isStructArgExpr(expr: call:args:get(index: ai):value) } then {
				found: true;
			}
		}
		return found;
	}

	local Function of String is lowerIntOrPtrAsPtr(IrBuilder is b, Expression is expr){
		local String is rawVal: b:lowerExpr(expr: expr);
		local IrType is rawTy: b:irTypeForSem(st: expr:getSemType());
		if { rawTy == IrType:Ptr } then { return rawVal; }
		local String is ptrVal: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: ptrVal, val: rawVal, fromType: rawTy, toType: IrType:Ptr));
		return ptrVal;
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
		if { isStructCallName(nm: call:name) && (isPublicDynLibTarget(call: call) || isFloorTarget(call: call, domain: 'DynLib')) } then {
			return call:args:length() >= 3;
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

	local Function of String is lowerAbiCall(
		IrBuilder is b,
		CallData is call,
		Int is fnIdx,
		String is retAbi,
		String is retOutPtr,
		Int is skipIdx1,
		Int is skipIdx2
	){
		local String is fnPtrVal: lowerIntOrPtrAsPtr(b: b, expr: call:args:get(index: fnIdx):value);
		if { b:debugMode } then {
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_dynlib_check_fn', argTypes: [IrType:Ptr], args: [fnPtrVal]));
		}
		local String is os: b:effectiveTargetOs();
		local String is arch: CAbiStructClassifier:hostArch();
		local [String] is argAbis: [];
		local [String] is argVals: [];
		times call:args:length() { (Int is ai)
			if { ai != fnIdx && ai != skipIdx1 && ai != skipIdx2 } then {
				local Expression is valExpr: call:args:get(index: ai):value;
				if { isStructArgExpr(expr: valExpr) } then {
					match valExpr when [
						Expression:Call: local Function(CallData is sc){
							local Expression is ptrExpr: sc:args:get(index: 0):value;
							local Expression is specExpr: sc:args:get(index: 1):value;
							times sc:args:length() { (Int is si)
								local String is sn: sc:args:get(index: si):name;
								if { sn == 'ptr' } then { ptrExpr: sc:args:get(index: si):value; }
								if { sn == 'size' || sn == 'layout' } then { specExpr: sc:args:get(index: si):value; }
							}
							local String is pVal: lowerIntOrPtrAsPtr(b: b, expr: ptrExpr);
							local String is desc: '';
							if { sc:name == 'byVal' } then {
								local Int is sz: resolveConstInt(b: b, expr: specExpr);
								desc: CAbiStructClassifier:classifyLarge(size: sz, isReturn: false, targetOs: os, targetArch: arch);
							} else {
								local String is lay: resolveConstString(b: b, expr: specExpr);
								desc: CAbiStructClassifier:classifyLayout(layout: lay, isReturn: false, targetOs: os, targetArch: arch);
							}
							argAbis:push(item: desc);
							argVals:push(item: pVal);
						}
					] default {}
				} else {
					local String is av: b:lowerExpr(expr: valExpr);
					local IrType is aty: b:irTypeForSem(st: valExpr:getSemType());
					if { aty == IrType:I1 } then {
						local String is bVal: b:nextTmp();
						b:emit(inst: IrInst:IrCastU(dst: bVal, val: av, fromType: IrType:I1, toType: IrType:I8));
						argAbis:push(item: 'i8');
						argVals:push(item: bVal);
					} else {
						argAbis:push(item: scalarIrTypeToLlvm(ty: aty));
						argVals:push(item: av);
					}
				}
			}
		}

		if { retAbi == 'void' || retAbi:startsWith(prefix: 'sret:') || retAbi:startsWith(prefix: 'reg:') } then {
			b:emit(inst: IrInst:IndirectCallAbi(
				dst: '', hasDst: false, retAbi: retAbi, retOutPtr: retOutPtr,
				fnPtr: fnPtrVal, argAbis: argAbis, args: argVals
			));
			return '0';
		}

		local String is rawDst: b:nextTmp();
		b:emit(inst: IrInst:IndirectCallAbi(
			dst: rawDst, hasDst: true, retAbi: retAbi, retOutPtr: '',
			fnPtr: fnPtrVal, argAbis: argAbis, args: argVals
		));
		return rawDst;
	}

	local Function of String is lowerStructReturnCall(IrBuilder is b, CallData is call){
		local Int is fnIdx: 0;
		local Int is outIdx: 1;
		local Int is specIdx: 2;
		times call:args:length() { (Int is ai)
			local String is an: call:args:get(index: ai):name;
			if { an == 'fnPtr' } then { fnIdx: ai; }
			if { an == 'outPtr' } then { outIdx: ai; }
			if { an == 'size' || an == 'layout' } then { specIdx: ai; }
		}
		local String is outPtrVal: lowerIntOrPtrAsPtr(b: b, expr: call:args:get(index: outIdx):value);
		local String is os: b:effectiveTargetOs();
		local String is arch: CAbiStructClassifier:hostArch();
		local String is retAbi: '';
		if { call:name == 'callSret' } then {
			local Int is sz: resolveConstInt(b: b, expr: call:args:get(index: specIdx):value);
			retAbi: CAbiStructClassifier:classifyLarge(size: sz, isReturn: true, targetOs: os, targetArch: arch);
		} else {
			local String is lay: resolveConstString(b: b, expr: call:args:get(index: specIdx):value);
			retAbi: CAbiStructClassifier:classifyLayout(layout: lay, isReturn: true, targetOs: os, targetArch: arch);
		}
		return lowerAbiCall(b: b, call: call, fnIdx: fnIdx, retAbi: retAbi, retOutPtr: outPtrVal, skipIdx1: outIdx, skipIdx2: specIdx);
	}

	local Function of String is lowerTypedCall(IrBuilder is b, CallData is call){
		local Int is fnIdx: -1;
		local Int is i: 0;
		while { i < call:args:length() && fnIdx < 0 } {
			if { call:args:get(index: i):name == 'fnPtr' } then { fnIdx: i; }
			i++;
		}
		if { fnIdx < 0 } then { fnIdx: 0; }
		if { hasAnyStructArg(call: call, skipIdx: fnIdx) } then {
			local Str is nm0: call:name;
			if { nm0 == 'callVoid' } then {
				return lowerAbiCall(b: b, call: call, fnIdx: fnIdx, retAbi: 'void', retOutPtr: '', skipIdx1: -1, skipIdx2: -1);
			}
			local IrType is rawRetTy0: IrType:I64;
			local Boolean is extS0: false;
			local Boolean is extU0: false;
			if { nm0 == 'callI32' } then { rawRetTy0: IrType:I32; extS0: true; }
			if { nm0 == 'callU32' } then { rawRetTy0: IrType:I32; extU0: true; }
			if { nm0 == 'callI16' } then { rawRetTy0: IrType:I16; extS0: true; }
			if { nm0 == 'callU16' } then { rawRetTy0: IrType:I16; extU0: true; }
			if { nm0 == 'callI8' } then { rawRetTy0: IrType:I8; extS0: true; }
			if { nm0 == 'callU8' } then { rawRetTy0: IrType:I8; extU0: true; }
			if { nm0 == 'callF64' } then { rawRetTy0: IrType:F64; }
			if { nm0 == 'callF32' } then { rawRetTy0: IrType:F32; }
			if { nm0 == 'callPtr' } then { rawRetTy0: IrType:Ptr; }
			local String is raw0: lowerAbiCall(
				b: b, call: call, fnIdx: fnIdx, retAbi: scalarIrTypeToLlvm(ty: rawRetTy0), retOutPtr: '', skipIdx1: -1, skipIdx2: -1
			);
			if { extS0 } then {
				local String is es0: b:nextTmp();
				b:emit(inst: IrInst:IrCast(dst: es0, val: raw0, fromType: rawRetTy0, toType: IrType:I64));
				return es0;
			}
			if { extU0 } then {
				local String is eu0: b:nextTmp();
				b:emit(inst: IrInst:IrCastU(dst: eu0, val: raw0, fromType: rawRetTy0, toType: IrType:I64));
				return eu0;
			}
			return raw0;
		}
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
		if { isStructCallName(nm: call:name) && (isPublicDynLibTarget(call: call) || isFloorTarget(call: call, domain: 'DynLib')) } then {
			return lowerStructReturnCall(b: b, call: call);
		}
		if { call:name == 'init' } then { return 'null'; }
		if { call:name == 'open' } then {
			local String is p: lowerNamedArg(b: b, call: call, argName: 'pathCstr', posIdx: 0, defVal: '0');
			return emitSysCall(b: b, retType: IrType:I64, callee: RuntimeSymbols:RT_DYNLIB_OPEN, argTypes: [IrType:I64], args: [p]);
		}
		if { call:name == 'sym' } then {
			local String is h: lowerNamedArg(b: b, call: call, argName: 'handle', posIdx: 0, defVal: '0');
			local String is n: lowerNamedArg(b: b, call: call, argName: 'nameCstr', posIdx: 1, defVal: '0');
			return emitSysCall(b: b, retType: IrType:I64, callee: RuntimeSymbols:RT_DYNLIB_SYM, argTypes: [IrType:I64, IrType:I64], args: [h, n]);
		}
		if { call:name == 'close' } then {
			local String is h: lowerNamedArg(b: b, call: call, argName: 'handle', posIdx: 0, defVal: '0');
			return emitSysCall(b: b, retType: IrType:Void, callee: RuntimeSymbols:RT_DYNLIB_CLOSE, argTypes: [IrType:I64], args: [h]);
		}
		if { call:name == 'osLastErrno' } then {
			return emitSysCall(b: b, retType: IrType:I64, callee: RuntimeSymbols:RT_OS_LAST_ERRNO, argTypes: [], args: []);
		}
		if { call:name == 'osLastErrorCstr' } then {
			return emitSysCall(b: b, retType: IrType:I64, callee: RuntimeSymbols:RT_OS_LAST_ERROR_CSTR, argTypes: [], args: []);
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
