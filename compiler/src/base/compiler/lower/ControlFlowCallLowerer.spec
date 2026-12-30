#! Package base:compiler:lower
#! Lowers control-flow calls (if, while) to Spec IR.

Class of CallLowerer is ControlFlowCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [CallLowerer, IrBuilder, IrStmtLowerer, LoopCallLowererHelper]],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Expression, Statement, Parameter, Type, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrInst, RuntimeSymbols]]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'ControlFlowCallLowerer';
	}

	replace Function of Int is order(){
		return 10;
	}

	local Function of Boolean is isAnonArg(IrBuilder is b, CallData is call, Int is idx){
		if { idx >= call:args:length() } then { return false; }
		local NamedArg is na: call:args:get(index: idx);
		return match(on: na:value, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
			Expression:Ident: local Function of Boolean(String is idNm){
				return b:inInlineLoopCallee && b:inlineFnParams:has(key: idNm);
			},
			else: { false }
		]);
	}

	local Function of Boolean is isSysConditionalTarget(CallData is call){
		if { call:bareProvider:endsWith(suffix: ':sysinternal:Conditional') } then { return true; }
		local Boolean is ok: false;
		match call:target when [
			Expression:Path: local Function([String] is segs){
				local Int is n: segs:length();
				if { n >= 2 && segs:get(index: n - 1) == 'Conditional' && segs:get(index: n - 2) == 'sysinternal' } then {
					ok: true;
				}
			}
		] default {}
		return ok;
	}

	local Function of Boolean is isSysLoopsTarget(CallData is call){
		if { call:bareProvider:endsWith(suffix: ':sysinternal:Loops') } then { return true; }
		local Boolean is ok: false;
		match call:target when [
			Expression:Path: local Function([String] is segs){
				local Int is n: segs:length();
				if { n >= 2 && segs:get(index: n - 1) == 'Loops' && segs:get(index: n - 2) == 'sysinternal' } then {
					ok: true;
				}
			}
		] default {}
		return ok;
	}

	local Function of Boolean is isBuiltinSysName(IrBuilder is b, String is name){
		if { !b:clsMap:has(key: name) } then { return true; }
		local ClassInfo is cls: b:clsMap:get(key: name, default: ClassInfo(name: '', baseClass: '', members: []));
		local String is ns: cls:namespaceJoined();
		return ns == '' || cls:isSysinternal() || ns == 'base:sys';
	}

	local Function of Boolean is isBareOrConditionalTarget(IrBuilder is b, CallData is call){
		if { isSysConditionalTarget(call: call) } then { return true; }
		local Boolean is builtinCond: isBuiltinSysName(b: b, name: 'Conditional');
		if { call:bareProvider == 'base:sys:Conditional' || (call:bareProvider == 'Conditional' && builtinCond) } then { return true; }
		local Boolean is ok: false;
		match call:target when [
			Expression:Unknown: local Function(){ ok: true; },
			Expression:Ident: local Function(String is tn){
				if { (tn == 'Conditional' && builtinCond) || tn == '' || (tn == ':' && call:bareProvider == '') } then { ok: true; }
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 && segs:get(index: segs:length() - 1) == 'Conditional' && builtinCond } then { ok: true; }
			}
		] default {}
		return ok;
	}

	local Function of Boolean is isBareOrLoopsTarget(IrBuilder is b, CallData is call){
		if { isSysLoopsTarget(call: call) } then { return true; }
		local Boolean is builtinLoops: isBuiltinSysName(b: b, name: 'Loops');
		if { call:bareProvider == 'base:sys:Loops' || (call:bareProvider == 'Loops' && builtinLoops) } then { return true; }
		local Boolean is ok: false;
		match call:target when [
			Expression:Unknown: local Function(){
				if { call:bareProvider == '' } then { ok: true; }
			},
			Expression:Ident: local Function(String is tn){
				if { (tn == 'Loops' && builtinLoops) || tn == '' || (tn == ':' && call:bareProvider == '') } then { ok: true; }
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 && segs:get(index: segs:length() - 1) == 'Loops' && builtinLoops } then { ok: true; }
			},
			Expression:FieldAccess: local Function(Expression is obj, String is mem){
				if { mem == 'Loops' && builtinLoops } then { ok: true; }
			}
		] default {}
		return ok;
	}

	local Function of Boolean is hasRequiredFnParam(Member is m){
		local Boolean is found: false;
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			if { !p:hasDefault && p:paramType:name == 'Function' } then {
				found: true;
			}
		}
		return found;
	}

	local Function of Boolean is isProviderControlFlowMethod(IrBuilder is b, String is clsName, CallData is call){
		if { b:clsMap:has(key: clsName) } then {
			local ClassInfo is cls: b:clsMap:get(key: clsName, default: ClassInfo:EMPTY);
			local Boolean is hit: false;
			times cls:members:length() { (Int is mi)
				local Member is m: cls:members:get(index: mi);
				if { !hit && m:kind == MemberKind:METHOD && m:name == call:name && !m:hasModifier(kw: Keyword:HELD) && m:hasModifier(kw: Keyword:AS) } then {
					hit: hasRequiredFnParam(m: m);
				}
			}
			return hit;
		}
		if { call:args:length() < 2 } then { return false; }
		local Boolean is hasMapTable: false;
		times call:args:length() { (Int is ai)
			match call:args:get(index: ai):value when [
				Expression:MapLit: local Function([Expression] is _ks, [Expression] is _vs){ hasMapTable: true; },
				else: {}
			]
		}
		return !hasMapTable;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		local String is nm: call:name;
		if { b:inInlineLoopCallee && call:isBareCall && b:inlineFnParams:has(key: nm) } then {
			return true;
		}
		if { nm == 'init' } then {
			local Boolean is isCf: false;
			match call:target when [
				Expression:Path: local Function([String] is segs){
					local Int is n: segs:length();
					if { n >= 2 && segs:get(index: n - 2) == 'sysinternal' && (segs:get(index: n - 1) == 'Conditional' || segs:get(index: n - 1) == 'Loops') } then {
						isCf: true;
					}
				}
			] default {}
			return isCf;
		}
		if { nm == 'branch' && call:args:length() >= 2 } then { return isSysConditionalTarget(call: call); }
		if { nm == 'if' && call:args:length() >= 2 } then {
			if { isBareOrConditionalTarget(b: b, call: call) && isAnonArg(b: b, call: call, idx: 0) && isAnonArg(b: b, call: call, idx: 1) } then {
				return true;
			}
		}
		if { (nm == 'breakLoop' || nm == 'continueLoop') && call:args:length() == 0 && isBareOrLoopsTarget(b: b, call: call) } then {
			return true;
		}
		if { nm == 'while' && call:args:length() == 2 } then {
			local Boolean is bareWhile: isBareOrLoopsTarget(b: b, call: call)
				&& isAnonArg(b: b, call: call, idx: 0)
				&& isAnonArg(b: b, call: call, idx: 1);
			if { isSysLoopsTarget(call: call) || bareWhile } then {
				return true;
			}
		}
		if { nm == 'try' && call:args:length() == 2 } then {
			if { isBareOrConditionalTarget(b: b, call: call) && isAnonArg(b: b, call: call, idx: 0) && isAnonArg(b: b, call: call, idx: 1) } then {
				return true;
			}
		}
		if { b:isReturnCallerCall(call: call) } then {
			return true;
		}
		if { b:resolveInlineLoopMember(call: call):name != '' } then {
			return true;
		}
		if { b:resolveInlineCallerReturnMember(call: call):name != '' } then {
			return true;
		}
		local Boolean is isProviderCls: b:currentClass == 'Conditional' || b:currentClass == 'Loops';
		if { !isProviderCls } then {
			local Boolean is isCondProv: call:bareProvider == 'Conditional' || call:bareProvider:endsWith(suffix: ':Conditional') || isSysConditionalTarget(call: call);
			local Boolean is isLoopProv: call:bareProvider == 'Loops' || call:bareProvider:endsWith(suffix: ':Loops') || isSysLoopsTarget(call: call);
			local Boolean is isCondCf: isCondProv && isProviderControlFlowMethod(b: b, clsName: 'Conditional', call: call);
			local Boolean is isLoopCf: isLoopProv && isProviderControlFlowMethod(b: b, clsName: 'Loops', call: call);
			if { isCondCf || isLoopCf } then {
				b:addWarning(msg: "Control-flow call '{{nm}}' could not be inlined and fell back to a closure call.");
			}
		}
		return false;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		local String is nm: call:name;
		if { b:inInlineLoopCallee && call:isBareCall && b:inlineFnParams:has(key: nm) } then {
			return LoopCallLowererHelper(cf: :):lowerInlineFnParamCall(b: b, expr: expr, call: call);
		}
		if { b:isReturnCallerCall(call: call) } then {
			return lowerReturnCallerCall(b: b, call: call);
		}
		return match(on: nm, when: [
			'init': {
				# The Conditional/Loops floor init binds the runtime branch
				# primitive; LoopControl constructions flow through the normal
				# generic-init path (the class is a real ARC class).
				'null'
			},
			['if', 'branch']: { lowerIfCall(b: b, expr: expr, call: call) },
			'breakLoop': {
				if { b:loopBreakLbl != '' } then {
					if { b:loopIterMark != '' } then {
						b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [b:loopIterMark]));
					}
					b:terminate(inst: IrInst:Br(target: b:loopBreakLbl));
				}
				'0'
			},
			'continueLoop': {
				if { b:loopContLbl != '' } then {
					if { b:loopIterMark != '' } then {
						b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [b:loopIterMark]));
					}
					b:terminate(inst: IrInst:Br(target: b:loopContLbl));
				}
				'0'
			},
			'while': {
				LoopCallLowererHelper(cf: :):lowerWhileCall(b: b, call: call);
				'0'
			},
			'try': {
				if({ call:args:length() == 2 && isBareOrConditionalTarget(b: b, call: call) }, {
					lowerTryCall(b: b, expr: expr, call: call)
				}, {
					local Member is inlCrTry: b:resolveInlineCallerReturnMember(call: call);
					if({ inlCrTry:name != '' }, {
						LoopCallLowererHelper(cf: :):lowerStructuralLoopCall(b: b, expr: expr, call: call, m: inlCrTry)
					}, {
						'0'
					})
				})
			},
			else: {
				local Member is inlM: b:resolveInlineLoopMember(call: call);
				if({ inlM:name != '' }, {
					LoopCallLowererHelper(cf: :):lowerStructuralLoopCall(b: b, expr: expr, call: call, m: inlM)
				}, {
					local Member is inlCr: b:resolveInlineCallerReturnMember(call: call);
					if({ inlCr:name != '' }, {
						LoopCallLowererHelper(cf: :):lowerStructuralLoopCall(b: b, expr: expr, call: call, m: inlCr)
					}, {
						'0'
					})
				})
			}
		]);
	}

	Function of String is lowerCondExpr(IrBuilder is b, Expression is condExpr){
		local String is condVal: '0';
		local Boolean is handled: false;
		match condExpr when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				handled: true;
				b:pushScope();
				if { bd:length() > 0 } then {
					local Int is ci: 0;
					while { ci < (bd:length() - 1) && !b:blkTerminated } {
						b:lowerStmt(stmt: bd:get(index: ci));
						ci++;
					}
					if { !b:blkTerminated } then {
						local Statement is bs: bd:get(index: bd:length() - 1);
						match bs when [
							Statement:Return: local Function(Expression is re, Boolean is hr){
								if { hr } then { condVal: b:lowerExpr(expr: re); }
							},
							Statement:Expr: local Function(Expression is es){
								condVal: b:lowerExpr(expr: es);
							}
						] default {}
					}
				}
				b:popScope();
			},
			Expression:Ident: local Function(String is idNm){
				if { b:inInlineLoopCallee && b:inlineFnParams:has(key: idNm) } then {
					handled: true;
					condVal: LoopCallLowererHelper(cf: :):lowerInlineFnParamWithRet(
						b: b, fnName: idNm,
						argNames: [], argVals: [], argTys: [], argSems: [],
						retTy: IrType:I1, isAnyRet: false
					);
				}
			}
		] default {}
		if { !handled } then {
			local IrType is cty: b:irTypeForSem(st: condExpr:getSemType());
			if { cty == IrType:Ptr } then {
				local String is cObj: b:lowerExpr(expr: condExpr);
				local String is fnPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 0));
				local String is fnPtrVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
				local String is envPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 1));
				local String is envVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
				condVal: b:nextTmp();
				b:emit(inst: IrInst:IndirectCall(dst: condVal, hasDst: true, retType: IrType:I1, fnPtr: fnPtrVal, argTypes: [IrType:Ptr], args: [envVal]));
			} else {
				condVal: b:lowerExpr(expr: condExpr);
			}
		}
		return condVal;
	}

	Function is lowerBlockExpr(IrBuilder is b, Expression is blkExpr){
		local Boolean is handled: false;
		match blkExpr when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				handled: true;
				b:pushScope();
				b:lowerStmts(stmts: bd);
				b:popScope();
			},
			Expression:Ident: local Function(String is idNm){
				if { b:inInlineLoopCallee && b:inlineFnParams:has(key: idNm) } then {
					handled: true;
					local String is _v: LoopCallLowererHelper(cf: :):lowerInlineFnParamWithRet(
						b: b, fnName: idNm,
						argNames: [], argVals: [], argTys: [], argSems: [],
						retTy: IrType:Void, isAnyRet: false
					);
				}
			}
		] default {}
		if { !handled } then {
			local IrType is bty: b:irTypeForSem(st: blkExpr:getSemType());
			if { bty == IrType:Ptr } then {
				local String is cObj: b:lowerExpr(expr: blkExpr);
				local String is fnPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 0));
				local String is fnPtrVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
				local String is envPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 1));
				local String is envVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
				b:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: fnPtrVal, argTypes: [IrType:Ptr], args: [envVal]));
			} else {
				local String is _unused: b:lowerExpr(expr: blkExpr);
			}
		}
	}

	## Lowers a value-yielding anonymous-function body in the caller's already-pushed
	## scope, evaluating the final statement as the yielded value when present.
	Function of String is lowerAnonBodyVal(IrBuilder is b, [Statement] is bd, IrType is expectedTy){
		local String is resVal: '';
		if { expectedTy != IrType:Void && bd:length() > 0 } then {
			local Int is lastIdx: bd:length() - 1;
			local Int is i: 0;
			while { i < lastIdx && !b:blkTerminated } {
				b:lowerStmt(stmt: bd:get(index: i));
				i++;
			}
			if { !b:blkTerminated } then {
				local Statement is lastStmt: bd:get(index: lastIdx);
				match lastStmt when [
					Statement:Expr: local Function(Expression is es){
						local IrType is ety: b:irTypeForSem(st: es:getSemType());
						if { ety == IrType:Void } then {
							b:lowerStmt(stmt: lastStmt);
						} else {
							local String is ev: b:lowerExpr(expr: es);
							resVal: b:castIfNeeded(val: ev, fromTy: ety, toTy: expectedTy);
						}
					},
					Statement:Return: local Function(Expression is re, Boolean is hr){
						if { hr } then {
							local IrType is rty: b:irTypeForSem(st: re:getSemType());
							local String is rv: b:lowerExpr(expr: re);
							resVal: b:castIfNeeded(val: rv, fromTy: rty, toTy: expectedTy);
						} else {
							b:lowerStmt(stmt: lastStmt);
						}
					}
				] default {
					b:lowerStmt(stmt: lastStmt);
				}
			}
		} else {
			b:lowerStmts(stmts: bd);
		}
		return resVal;
	}

	Function of String is lowerBlockExprVal(IrBuilder is b, Expression is blkExpr, IrType is expectedTy){
		local String is resVal: '';
		local Boolean is handled: false;
		match blkExpr when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				handled: true;
				b:pushScope();
				resVal: lowerAnonBodyVal(b: b, bd: bd, expectedTy: expectedTy);
				b:popScope();
			},
			Expression:Ident: local Function(String is idNm){
				if { b:inInlineLoopCallee && b:inlineFnParams:has(key: idNm) } then {
					handled: true;
					resVal: LoopCallLowererHelper(cf: :):lowerInlineFnParamWithRet(
						b: b, fnName: idNm,
						argNames: [], argVals: [], argTys: [], argSems: [],
						retTy: expectedTy, isAnyRet: false
					);
				}
			}
		] default {}
		if { !handled } then {
			local IrType is bty: b:irTypeForSem(st: blkExpr:getSemType());
			local String is bv: b:lowerExpr(expr: blkExpr);
			if { expectedTy != IrType:Void } then {
				resVal: b:castIfNeeded(val: bv, fromTy: bty, toTy: expectedTy);
			}
		}
		return resVal;
	}

	local Function of String is lowerIfCall(IrBuilder is b, Expression is expr, CallData is call){
		local NamedArg is condNa: call:args:get(index: 0);
		local NamedArg is thenNa: call:args:get(index: 1);
		local Boolean is hasElse: false;
		local NamedArg is elseNa: thenNa;
		local Boolean is hasFinally: false;
		local NamedArg is finallyNa: thenNa;
		times call:args:length() { (Int is ai)
			local NamedArg is na: call:args:get(index: ai);
			match na:name when [
				'check': { condNa: na; },
				'then': { thenNa: na; },
				'finally': {
					hasFinally: true;
					finallyNa: na;
				},
				else: {
					if { na:name == 'else' || (na:name == '' && ai == 2) } then {
						hasElse: true;
						elseNa: na;
					}
					if { na:name == '' && ai == 3 } then {
						hasFinally: true;
						finallyNa: na;
					}
				}
			]
		}
		local IrType is resTy: b:irTypeForSem(st: expr:getSemType());
		local Boolean is yieldVal: resTy != IrType:Void && hasElse;
		local String is resSlot: '';
		if { yieldVal } then {
			resSlot: b:nextSlot(prefix: 'if_res');
			b:emit(inst: IrInst:Alloca(slot: resSlot, ty: resTy));
		}

		local String is condVal: lowerCondExpr(b: b, condExpr: condNa:value);
		local String is thenLbl: b:nextLabel(prefix: 'if_then');
		local String is elseLbl: b:nextLabel(prefix: 'if_else');
		local String is endLbl: b:nextLabel(prefix: 'if_end');
		if { !hasElse } then { elseLbl: endLbl; }

		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: thenLbl, elseLabel: elseLbl));

		b:enterBlock(label: thenLbl);
		if { yieldVal } then {
			local String is tv: '';
			b:withInlineReturn(slot: resSlot, endLbl: endLbl, retTy: resTy, body: {
				tv: lowerBlockExprVal(b: b, blkExpr: thenNa:value, expectedTy: resTy);
			});
			if { !b:blkTerminated } then {
				if { tv != '' } then {
					b:emit(inst: IrInst:Store(slot: resSlot, val: tv, ty: resTy));
				}
				b:terminate(inst: IrInst:Br(target: endLbl));
			}
		} else {
			lowerBlockExpr(b: b, blkExpr: thenNa:value);
			if { !b:blkTerminated } then {
				b:terminate(inst: IrInst:Br(target: endLbl));
			}
		}

		if { hasElse } then {
			b:enterBlock(label: elseLbl);
			if { yieldVal } then {
				local String is ev: '';
				b:withInlineReturn(slot: resSlot, endLbl: endLbl, retTy: resTy, body: {
					ev: lowerBlockExprVal(b: b, blkExpr: elseNa:value, expectedTy: resTy);
				});
				if { !b:blkTerminated } then {
					if { ev != '' } then {
						b:emit(inst: IrInst:Store(slot: resSlot, val: ev, ty: resTy));
					}
					b:terminate(inst: IrInst:Br(target: endLbl));
				}
			} else {
				lowerBlockExpr(b: b, blkExpr: elseNa:value);
				if { !b:blkTerminated } then {
					b:terminate(inst: IrInst:Br(target: endLbl));
				}
			}
		}

		b:enterBlock(label: endLbl);
		if { hasFinally } then {
			lowerBlockExpr(b: b, blkExpr: finallyNa:value);
		}
		if { yieldVal } then {
			return b:emitLoadSlot(slot: resSlot, ty: resTy);
		}
		return '0';
	}

	## `try(body, guard)` — runs the body region inline in the calling frame
	## with the frame's unwind checks retargeted to a local catch; on an
	## in-region unwind the guard runs with the consumed SpecError and its
	## value becomes the construct's value. The error reference is claimed
	## to the frame pool so every exit path (normal, guard re-raise, later
	## frame unwind) releases it exactly once.
	local Function of String is lowerTryCall(IrBuilder is b, Expression is expr, CallData is call){
		local NamedArg is bodyNa: call:args:get(index: 0);
		local NamedArg is guardNa: call:args:get(index: 1);
		times call:args:length() { (Int is nai)
			local NamedArg is na: call:args:get(index: nai);
			if { na:name == 'body' } then {
				bodyNa: na;
			} else {
				if { na:name == 'guard' } then {
					guardNa: na;
				}
			}
		}
		local IrType is resTy: b:irTypeForSem(st: expr:getSemType());
		local Boolean is yieldVal: resTy != IrType:Void;
		local String is resSlot: '';
		if { yieldVal } then {
			resSlot: b:nextTmp();
			b:emit(inst: IrInst:Alloca(slot: resSlot, ty: resTy));
		}

		local String is catchLbl: b:nextLabel(prefix: 'try_catch');
		local String is endLbl: b:nextLabel(prefix: 'try_end');

		# Body region — inline in this frame. Internal unwind checks and
		# raiseError statements branch to the local catch while the catch
		# context is set.
		local String is savedCatch: b:curInlineCatchLbl;
		b:curInlineCatchLbl: catchLbl;
		local String is bodyVal: '';
		if { yieldVal } then {
			b:withInlineReturn(slot: resSlot, endLbl: endLbl, retTy: resTy, body: {
				bodyVal: lowerBlockExprVal(b: b, blkExpr: bodyNa:value, expectedTy: resTy);
			});
		} else {
			bodyVal: lowerBlockExprVal(b: b, blkExpr: bodyNa:value, expectedTy: resTy);
		}
		b:curInlineCatchLbl: savedCatch;
		if { !b:blkTerminated } then {
			if { yieldVal && bodyVal != '' } then {
				b:emit(inst: IrInst:Store(slot: resSlot, val: bodyVal, ty: resTy));
			}
			local String is pendSlot: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: pendSlot, value: RuntimeSymbols:TLS_PENDING_ERROR));
			local String is pendAddr: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: pendAddr, hasDst: true, retType: IrType:I64,
				callee: RuntimeSymbols:MEM_TLS_GET_I64, argTypes: [IrType:I64], args: [pendSlot]
			));
			local String is zeroAddr: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: zeroAddr, value: 0));
			local String is noPend: b:nextTmp();
			b:emit(inst: IrInst:Cmp(dst: noPend, op: '==', lhs: pendAddr, rhs: zeroAddr, ty: IrType:I64));
			b:terminate(inst: IrInst:CondBr(cond: noPend, thenLabel: endLbl, elseLabel: catchLbl));
		}

		b:enterBlock(label: catchLbl);
		local String is errAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCall(dst: errAddr, hasDst: true, retType: IrType:I64, callee: 'Pool_takePendingError', argTypes: [IrType:Ptr], args: ['null']));
		local String is errPtr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: errPtr, val: errAddr, fromType: IrType:I64, toType: IrType:Ptr));
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Ptr, callee: 'spec_claim_pool', argTypes: [IrType:Ptr], args: [errPtr]));
		b:pushScope();
		match guardNa:value when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				if { ps:length() > 0 } then {
					local Parameter is p: ps:get(index: 0);
					local String is slot: b:nextTmp();
					b:bindLocal(name: p:name, slot: slot, ty: IrType:Ptr, isArc: true, semType: SemTypes:named(name: 'SpecError'), isBoxed: false);
					b:emitAllocaInit(slot: slot, ty: IrType:Ptr, val: errPtr);
				}
			}
		] default {}
		local String is guardVal: '';
		if { yieldVal } then {
			b:withInlineReturn(slot: resSlot, endLbl: endLbl, retTy: resTy, body: {
				guardVal: lowerBlockExprVal(b: b, blkExpr: guardNa:value, expectedTy: resTy);
			});
		} else {
			guardVal: lowerBlockExprVal(b: b, blkExpr: guardNa:value, expectedTy: resTy);
		}
		b:popScope();
		if { !b:blkTerminated } then {
			if { yieldVal && guardVal != '' } then {
				b:emit(inst: IrInst:Store(slot: resSlot, val: guardVal, ty: resTy));
			}
			b:terminate(inst: IrInst:Br(target: endLbl));
		}

		b:enterBlock(label: endLbl);
		if { yieldVal } then {
			return b:emitLoadSlot(slot: resSlot, ty: resTy);
		}
		return '0';
	}

	## Rewrites generic enum variant constructor targets (`Result_Int_E:Err(...)`
	## or `Maybe_Int:None`) to match the caller's concrete return specialization
	## (`Result_String_E` or `Maybe_String`) when the base generic enum matches.
	local Function of Expression is retargetCallerReturnExpr(IrBuilder is b, Expression is valExpr){
		local String is callerBase: b:curFnRetSem:baseName();
		if { callerBase == '' } then { return valExpr; }
		local String is callerOrig: b:specBaseMap:get(key: callerBase, default: callerBase);
		local Expression is out: valExpr;
		match valExpr when [
			Expression:Call: local Function(CallData is cd){
				local String is tgtName: '';
				local Boolean is tgtWasTwoSegPath: false;
				local String is pathVariant: '';
				match cd:target when [
					Expression:Ident: local Function(String is tn){ tgtName: tn; },
					Expression:Path: local Function([String] is segs){
						if { segs:length() >= 2 } then {
							local String is head: segs:get(index: 0);
							local String is headOrig: b:specBaseMap:get(key: head, default: head);
							if { headOrig == callerOrig } then {
								tgtName: head;
								tgtWasTwoSegPath: true;
								pathVariant: segs:get(index: segs:length() - 1);
							} else {
								tgtName: segs:get(index: segs:length() - 1);
							}
						} else {
							if { segs:length() > 0 } then { tgtName: segs:get(index: segs:length() - 1); }
						}
					}
				] default {}
				if { tgtName != '' && tgtName != callerBase } then {
					local String is newTgtName: '';
					local String is tgtOrig: b:specBaseMap:get(key: tgtName, default: tgtName);
					if { tgtOrig == callerOrig } then {
						newTgtName: callerBase;
					} else {
						local ClassInfo is tgtCls: b:clsMap:get(key: tgtName, default: ClassInfo:EMPTY);
						local String is tgtParent: tgtCls:baseClass;
						if { tgtParent != '' && tgtParent != callerBase } then {
							local String is parentOrig: b:specBaseMap:get(key: tgtParent, default: tgtParent);
							local String is prefix: tgtParent . '_';
							if { parentOrig == callerOrig && tgtName:startsWith(prefix: prefix) } then {
								local String is variantSuffix: tgtName:substring(start: prefix:length(), end: tgtName:length());
								local String is candName: callerBase . '_' . variantSuffix;
								if { b:clsMap:has(key: candName) } then {
									newTgtName: candName;
								}
							}
						}
					}
					if { newTgtName != '' } then {
						local Expression is newTgt: Expression:Ident(name: newTgtName);
						if { tgtWasTwoSegPath } then {
							newTgt: Expression:Path(segments: [newTgtName, pathVariant]);
						}
						newTgt:setSemType(st: b:curFnRetSem);
						local CallData is ncd: (
							target: newTgt,
							name: cd:name,
							args: cd:args
						);
						ncd:overloadIndex: cd:overloadIndex;
						local Expression is ne: Expression:Call(call: ncd);
						ne:setSemType(st: b:curFnRetSem);
						out: ne;
					}
				}
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() >= 2 } then {
					local String is head: segs:get(index: 0);
					local String is headOrig: b:specBaseMap:get(key: head, default: head);
					if { head != callerBase && headOrig == callerOrig } then {
						local [String] is nsegs: [callerBase];
						local Int is pi: 1;
						while { pi < segs:length() } {
							nsegs:push(item: segs:get(index: pi));
							pi++;
						}
						local Expression is np: Expression:Path(segments: nsegs);
						np:setSemType(st: b:curFnRetSem);
						out: np;
					}
				}
			}
		] default {}
		return out;
	}

	## Lowers `base:sysinternal:Control:returnCaller(value:)` / `Control:returnCaller(value:)`
	## by bypassing the inlined callee's return slot and emitting a direct return
	## from the enclosing caller frame (running caller Defer cleanups and ARC releases).
	local Function of String is lowerReturnCallerCall(IrBuilder is b, CallData is call){
		if { !b:inInlineLoopCallee } then {
			# Standalone non-inlined definition of a caller-returning helper;
			# all real call sites inline this body into the caller's frame.
			if { b:curFn:retType == IrType:Void } then {
				b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			} else {
				local String is defVal: b:emitDefaultVal(ty: b:curFn:retType);
				b:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: b:curFn:retType));
			}
			return '0';
		}
		local Boolean is hasVal: call:args:length() > 0;
		local Expression is valExpr: Expression:Unknown;
		if { hasVal } then {
			valExpr: retargetCallerReturnExpr(b: b, valExpr: call:args:get(index: 0):value);
		}
		local String is savedEnd: b:inlineReturnEndLbl;
		b:inlineReturnEndLbl: '';
		IrStmtLowerer(b: b):lowerReturnStmt(returnExpr: valExpr, hasReturnExpr: hasVal);
		b:inlineReturnEndLbl: savedEnd;
		return '0';
	}

}
