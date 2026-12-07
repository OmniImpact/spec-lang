#! Package base:compiler:llvm
#! Lowers control-flow calls (if, while) to Spec IR.

Class of CallLowerer is ControlFlowCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [CallLowerer, IrBuilder, LoopCallLowererHelper]],
		['base', 'compiler', 'ast', [Member, Expression, Statement, Parameter, Type, CallData, NamedArg]],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock]]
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
		match(on: call:target, when: [
			Expression:Path: local Function([String] is segs){
				local Int is n: segs:length();
				if { n >= 2 && segs:get(index: n - 1) == 'Conditional' && segs:get(index: n - 2) == 'sysinternal' } then {
					ok: true;
				}
			}
		], default: {});
		return ok;
	}

	local Function of Boolean is isSysLoopsTarget(CallData is call){
		if { call:bareProvider:endsWith(suffix: ':sysinternal:Loops') } then { return true; }
		local Boolean is ok: false;
		match(on: call:target, when: [
			Expression:Path: local Function([String] is segs){
				local Int is n: segs:length();
				if { n >= 2 && segs:get(index: n - 1) == 'Loops' && segs:get(index: n - 2) == 'sysinternal' } then {
					ok: true;
				}
			}
		], default: {});
		return ok;
	}

	local Function of Boolean is isBareOrConditionalTarget(CallData is call){
		if { isSysConditionalTarget(call: call) } then { return true; }
		if { call:bareProvider == 'Conditional' || call:bareProvider:endsWith(suffix: ':Conditional') } then { return true; }
		local Boolean is ok: false;
		match(on: call:target, when: [
			Expression:Unknown: local Function(){ ok: true; },
			Expression:Ident: local Function(String is tn){
				if { tn == 'Conditional' || tn == '' || (tn == ':' && call:bareProvider == '') } then { ok: true; }
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 && segs:get(index: segs:length() - 1) == 'Conditional' } then { ok: true; }
			}
		], default: {});
		return ok;
	}

	local Function of Boolean is isBareOrLoopsTarget(CallData is call){
		if { isSysLoopsTarget(call: call) } then { return true; }
		if { call:bareProvider == 'Loops' || call:bareProvider:endsWith(suffix: ':Loops') } then { return true; }
		local Boolean is ok: false;
		match(on: call:target, when: [
			Expression:Unknown: local Function(){
				if { call:bareProvider == '' } then { ok: true; }
			},
			Expression:Ident: local Function(String is tn){
				if { tn == 'Loops' || tn == '' || (tn == ':' && call:bareProvider == '') } then { ok: true; }
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 && segs:get(index: segs:length() - 1) == 'Loops' } then { ok: true; }
			},
			Expression:FieldAccess: local Function(Expression is obj, String is mem){
				if { mem == 'Loops' } then { ok: true; }
			}
		], default: {});
		return ok;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		local String is nm: call:name;
		if { b:inInlineLoopCallee && call:isBareCall && b:inlineFnParams:has(key: nm) } then {
			return true;
		}
		if { nm == 'init' } then {
			local Boolean is isCf: false;
			match(on: call:target, when: [
				Expression:Path: local Function([String] is segs){
					local Int is n: segs:length();
					if { n >= 2 && segs:get(index: n - 2) == 'sysinternal' && (segs:get(index: n - 1) == 'Conditional' || segs:get(index: n - 1) == 'Loops') } then {
						isCf: true;
					}
				}
			], default: {});
			return isCf;
		}
		if { nm == 'branch' && call:args:length() >= 2 } then { return isSysConditionalTarget(call: call); }
		if { nm == 'if' && call:args:length() >= 2 } then {
			return isBareOrConditionalTarget(call: call) && isAnonArg(b: b, call: call, idx: 0) && isAnonArg(b: b, call: call, idx: 1);
		}
		if { nm == 'while' && call:args:length() >= 2 } then {
			if { isSysLoopsTarget(call: call) } then { return true; }
			local Int is nArgs: call:args:length();
			return isBareOrLoopsTarget(call: call) && isAnonArg(b: b, call: call, idx: nArgs - 2) && isAnonArg(b: b, call: call, idx: nArgs - 1);
		}
		if { nm == 'repeat' && call:args:length() == 2 } then {
			return isBareOrLoopsTarget(call: call) && isAnonArg(b: b, call: call, idx: 1);
		}
		if { nm == 'until' && call:args:length() == 2 } then {
			return isBareOrLoopsTarget(call: call) && isAnonArg(b: b, call: call, idx: 0) && isAnonArg(b: b, call: call, idx: 1);
		}
		if { nm == 'loop' && call:args:length() >= 2 } then {
			local Int is nArgs: call:args:length();
			return isBareOrLoopsTarget(call: call) && isAnonArg(b: b, call: call, idx: nArgs - 2) && isAnonArg(b: b, call: call, idx: nArgs - 1);
		}
		if { nm == 'try' && call:args:length() == 2 } then {
			return isBareOrConditionalTarget(call: call) && isAnonArg(b: b, call: call, idx: 0) && isAnonArg(b: b, call: call, idx: 1);
		}
		if { b:resolveInlineLoopMember(call: call):name != '' } then {
			return true;
		}
		return false;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		local String is nm: call:name;
		if { b:inInlineLoopCallee && call:isBareCall && b:inlineFnParams:has(key: nm) } then {
			return LoopCallLowererHelper(cf: :):lowerInlineFnParamCall(b: b, expr: expr, call: call);
		}
		return match(on: nm, when: [
			'init': {
				# The Conditional/Loops floor init binds the runtime branch
				# primitive; LoopControl constructions flow through the normal
				# generic-init path (the class is a real ARC class).
				'null'
			},
			['if', 'branch']: { lowerIfCall(b: b, expr: expr, call: call) },
			'while': {
				LoopCallLowererHelper(cf: :):lowerWhileCall(b: b, call: call);
				'0'
			},
			'repeat': {
				LoopCallLowererHelper(cf: :):lowerRepeatCall(b: b, call: call);
				'0'
			},
			'until': {
				LoopCallLowererHelper(cf: :):lowerUntilCall(b: b, call: call);
				'0'
			},
			'loop': {
				LoopCallLowererHelper(cf: :):lowerLoopCall(b: b, call: call);
				'0'
			},
			'try': { lowerTryCall(b: b, expr: expr, call: call) },
			else: {
				local Member is inlM: b:resolveInlineLoopMember(call: call);
				if({ inlM:name != '' }, {
					LoopCallLowererHelper(cf: :):lowerStructuralLoopCall(b: b, expr: expr, call: call, m: inlM)
				}, {
					'0'
				})
			}
		]);
	}

	Function of String is lowerCondExpr(IrBuilder is b, Expression is condExpr){
		local String is condVal: '0';
		local Boolean is handled: false;
		match(on: condExpr, when: [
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
						match(on: bs, when: [
							Statement:Return: local Function(Expression is re, Boolean is hr){
								if { hr } then { condVal: b:lowerExpr(expr: re); }
							},
							Statement:Expr: local Function(Expression is es){
								condVal: b:lowerExpr(expr: es);
							}
						], default: {});
					}
				}
				b:popScope();
			},
			Expression:Ident: local Function(String is idNm){
				if { b:inInlineLoopCallee && b:inlineFnParams:has(key: idNm) } then {
					handled: true;
					condVal: LoopCallLowererHelper(cf: :):lowerInlineFnParamWithRet(
						b: b, fnName: idNm,
						argNames: [], argVals: [], argTys: [], argSpecs: [],
						retTy: IrType:I1, isAnyRet: false
					);
				}
			}
		], default: {});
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
		match(on: blkExpr, when: [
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
						argNames: [], argVals: [], argTys: [], argSpecs: [],
						retTy: IrType:Void, isAnyRet: false
					);
				}
			}
		], default: {});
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

	Function of String is lowerBlockExprVal(IrBuilder is b, Expression is blkExpr, IrType is expectedTy){
		local String is resVal: '';
		local Boolean is handled: false;
		match(on: blkExpr, when: [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				handled: true;
				b:pushScope();
				if { expectedTy != IrType:Void && bd:length() > 0 } then {
					local Int is lastIdx: bd:length() - 1;
					times lastIdx { (Int is i)
						b:lowerStmt(stmt: bd:get(index: i));
					}
					local Statement is lastStmt: bd:get(index: lastIdx);
					match(on: lastStmt, when: [
						Statement:Expr: local Function(Expression is es){
							local IrType is ety: b:irTypeForSem(st: es:getSemType());
							local String is ev: b:lowerExpr(expr: es);
							resVal: b:castIfNeeded(val: ev, fromTy: ety, toTy: expectedTy);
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
					], default: {
						b:lowerStmt(stmt: lastStmt);
					});
				} else {
					b:lowerStmts(stmts: bd);
				}
				b:popScope();
			},
			Expression:Ident: local Function(String is idNm){
				if { b:inInlineLoopCallee && b:inlineFnParams:has(key: idNm) } then {
					handled: true;
					resVal: LoopCallLowererHelper(cf: :):lowerInlineFnParamWithRet(
						b: b, fnName: idNm,
						argNames: [], argVals: [], argTys: [], argSpecs: [],
						retTy: expectedTy, isAnyRet: false
					);
				}
			}
		], default: {});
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
			match(on: na:name, when: [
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
			]);
		}
		local IrType is resTy: b:irTypeForSem(st: expr:getSemType());
		local Boolean is yieldVal: resTy != IrType:Void && hasElse;
		local String is resSlot: '';
		if { yieldVal } then {
			local String is _rtmp: b:nextTmp();
			resSlot: "%if_res_{{b:tmpCounter}}";
			b:emit(inst: IrInst:Alloca(slot: resSlot, ty: resTy));
		}

		local String is condVal: lowerCondExpr(b: b, condExpr: condNa:value);
		local String is thenLbl: b:nextLabel(prefix: 'if_then');
		local String is elseLbl: b:nextLabel(prefix: 'if_else');
		local String is endLbl: b:nextLabel(prefix: 'if_end');
		if { !hasElse } then { elseLbl: endLbl; }

		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: thenLbl, elseLabel: elseLbl));

		local IrBlock is thenBlk: b:curFn:addBlock(label: thenLbl);
		b:switchBlock(blk: thenBlk);
		if { yieldVal } then {
			local String is prevRetSlot: b:inlineReturnSlot;
			local String is prevRetEnd: b:inlineReturnEndLbl;
			local IrType is prevRetTy: b:inlineReturnTy;
			b:inlineReturnSlot: resSlot;
			b:inlineReturnEndLbl: endLbl;
			b:inlineReturnTy: resTy;
			local String is tv: lowerBlockExprVal(b: b, blkExpr: thenNa:value, expectedTy: resTy);
			b:inlineReturnSlot: prevRetSlot;
			b:inlineReturnEndLbl: prevRetEnd;
			b:inlineReturnTy: prevRetTy;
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
			local IrBlock is elseBlk: b:curFn:addBlock(label: elseLbl);
			b:switchBlock(blk: elseBlk);
			if { yieldVal } then {
				local String is prevRetSlot2: b:inlineReturnSlot;
				local String is prevRetEnd2: b:inlineReturnEndLbl;
				local IrType is prevRetTy2: b:inlineReturnTy;
				b:inlineReturnSlot: resSlot;
				b:inlineReturnEndLbl: endLbl;
				b:inlineReturnTy: resTy;
				local String is ev: lowerBlockExprVal(b: b, blkExpr: elseNa:value, expectedTy: resTy);
				b:inlineReturnSlot: prevRetSlot2;
				b:inlineReturnEndLbl: prevRetEnd2;
				b:inlineReturnTy: prevRetTy2;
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

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
		if { hasFinally } then {
			lowerBlockExpr(b: b, blkExpr: finallyNa:value);
		}
		if { yieldVal } then {
			local String is outVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: outVal, slot: resSlot, ty: resTy));
			return outVal;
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
		local String is prevRetSlot: b:inlineReturnSlot;
		local String is prevRetEnd: b:inlineReturnEndLbl;
		local IrType is prevRetTy: b:inlineReturnTy;
		b:curInlineCatchLbl: catchLbl;
		if { yieldVal } then {
			b:inlineReturnSlot: resSlot;
			b:inlineReturnEndLbl: endLbl;
			b:inlineReturnTy: resTy;
		}
		local String is bodyVal: lowerBlockExprVal(b: b, blkExpr: bodyNa:value, expectedTy: resTy);
		b:curInlineCatchLbl: savedCatch;
		if { yieldVal } then {
			b:inlineReturnSlot: prevRetSlot;
			b:inlineReturnEndLbl: prevRetEnd;
			b:inlineReturnTy: prevRetTy;
		}
		if { !b:blkTerminated } then {
			if { yieldVal && bodyVal != '' } then {
				b:emit(inst: IrInst:Store(slot: resSlot, val: bodyVal, ty: resTy));
			}
			local String is fifteenVal: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: fifteenVal, value: 15));
			local String is pendAddr: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: pendAddr, hasDst: true, retType: IrType:I64, callee: '__spec_mem_tls_get_i64', argTypes: [IrType:I64], args: [fifteenVal]));
			local String is zeroAddr: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: zeroAddr, value: 0));
			local String is noPend: b:nextTmp();
			b:emit(inst: IrInst:Cmp(dst: noPend, op: '==', lhs: pendAddr, rhs: zeroAddr, ty: IrType:I64));
			b:terminate(inst: IrInst:CondBr(cond: noPend, thenLabel: endLbl, elseLabel: catchLbl));
		}

		local IrBlock is catchBlk: b:curFn:addBlock(label: catchLbl);
		b:switchBlock(blk: catchBlk);
		local String is errAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCall(dst: errAddr, hasDst: true, retType: IrType:I64, callee: 'Pool_takePendingError', argTypes: [IrType:Ptr], args: ['null']));
		local String is errPtr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: errPtr, val: errAddr, fromType: IrType:I64, toType: IrType:Ptr));
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Ptr, callee: 'spec_claim_pool', argTypes: [IrType:Ptr], args: [errPtr]));
		match(on: guardNa:value, when: [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				if { ps:length() > 0 } then {
					local Parameter is p: ps:get(index: 0);
					local String is slot: b:nextTmp();
					b:bindLocal(name: p:name, slot: slot, ty: IrType:Ptr, isArc: true, specType: 'SpecError', isBoxed: false);
					b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
					b:emit(inst: IrInst:Store(slot: slot, val: errPtr, ty: IrType:Ptr));
				}
			}
		], default: {});
		if { yieldVal } then {
			b:inlineReturnSlot: resSlot;
			b:inlineReturnEndLbl: endLbl;
			b:inlineReturnTy: resTy;
		}
		local String is guardVal: lowerBlockExprVal(b: b, blkExpr: guardNa:value, expectedTy: resTy);
		if { yieldVal } then {
			b:inlineReturnSlot: prevRetSlot;
			b:inlineReturnEndLbl: prevRetEnd;
			b:inlineReturnTy: prevRetTy;
		}
		if { !b:blkTerminated } then {
			if { yieldVal && guardVal != '' } then {
				b:emit(inst: IrInst:Store(slot: resSlot, val: guardVal, ty: resTy));
			}
			b:terminate(inst: IrInst:Br(target: endLbl));
		}

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
		if { yieldVal } then {
			local String is rv: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: rv, slot: resSlot, ty: resTy));
			return rv;
		}
		return '0';
	}

}
