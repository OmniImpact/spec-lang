#! Package base:compiler:llvm
#! Lowers loop calls (while, repeat, until, loop) and inline structural loop methods to Spec IR.

Class is LoopCallLowererHelper{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [ControlFlowCallLowerer, IrBuilder, InlineScopeSnapshot]],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Expression, Statement, Parameter, Type, SemType, CallData, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrInst]],
		['base', 'struct', Map]
	];

	ControlFlowCallLowerer is cf: ();

	local Function of Boolean is stmtsAssignOuterUnboxedArcLocal(IrBuilder is b, [Statement] is stmts){
		local Int is i: 0;
		while { i < stmts:length() } {
			local Boolean is hit: false;
			match stmts:get(index: i) when [
				Statement:Assign: local Function(Expression is t, Expression is v){
					match t when [
						Expression:Ident: local Function(String is nm){
							if { b:localSlots:has(key: nm) && b:localIsArc:get(key: nm, default: false) && !b:boxedLocals:has(key: nm) } then {
								hit: true;
							}
						}
					] default {}
					if { !hit && exprAssignsOuterUnboxedArcLocal(b: b, expr: v) } then { hit: true; }
				},
				Statement:VarDecl: local Function([String] is _mods, Type is _vt, String is _vn, Expression is ve, Boolean is hasInit){
					if { hasInit && exprAssignsOuterUnboxedArcLocal(b: b, expr: ve) } then { hit: true; }
				},
				Statement:Return: local Function(Expression is re, Boolean is hasRet){
					if { hasRet && exprAssignsOuterUnboxedArcLocal(b: b, expr: re) } then { hit: true; }
				},
				Statement:Expr: local Function(Expression is ee){
					if { exprAssignsOuterUnboxedArcLocal(b: b, expr: ee) } then { hit: true; }
				}
			] default {}
			if { hit } then { return true; }
			i++;
		}
		return false;
	}

	local Function of Boolean is exprAssignsOuterUnboxedArcLocal(IrBuilder is b, Expression is expr){
		local Boolean is hit: false;
		match expr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				if { stmtsAssignOuterUnboxedArcLocal(b: b, stmts: bd) } then { hit: true; }
			},
			Expression:Call: local Function(CallData is cd){
				if { exprAssignsOuterUnboxedArcLocal(b: b, expr: cd:target) } then { hit: true; }
				local Int is ai: 0;
				while { !hit && ai < cd:args:length() } {
					if { exprAssignsOuterUnboxedArcLocal(b: b, expr: cd:args:get(index: ai):value) } then { hit: true; }
					ai++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				if { exprAssignsOuterUnboxedArcLocal(b: b, expr: l) || exprAssignsOuterUnboxedArcLocal(b: b, expr: r) } then { hit: true; }
			},
			Expression:Unary: local Function(String is _op, Expression is e){
				if { exprAssignsOuterUnboxedArcLocal(b: b, expr: e) } then { hit: true; }
			},
			Expression:FieldAccess: local Function(Expression is o, String is _fn){
				if { exprAssignsOuterUnboxedArcLocal(b: b, expr: o) } then { hit: true; }
			},
			Expression:Index: local Function(Expression is o, Expression is ix){
				if { exprAssignsOuterUnboxedArcLocal(b: b, expr: o) || exprAssignsOuterUnboxedArcLocal(b: b, expr: ix) } then { hit: true; }
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { !hit && ii < items:length() } {
					if { exprAssignsOuterUnboxedArcLocal(b: b, expr: items:get(index: ii)) } then { hit: true; }
					ii++;
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				local Int is mi: 0;
				while { !hit && mi < keys:length() } {
					if { exprAssignsOuterUnboxedArcLocal(b: b, expr: keys:get(index: mi)) } then { hit: true; }
					mi++;
				}
				mi: 0;
				while { !hit && mi < vals:length() } {
					if { exprAssignsOuterUnboxedArcLocal(b: b, expr: vals:get(index: mi)) } then { hit: true; }
					mi++;
				}
			},
			Expression:Cast: local Function(Expression is e, String is _ty, [Expression] is _args){
				if { exprAssignsOuterUnboxedArcLocal(b: b, expr: e) } then { hit: true; }
			}
		] default {}
		return hit;
	}

	## Collects the declared parameter names at [paramPos] for [methodName] from
	## the loaded `Loops` provider (and its `sysinternal` floor), so stdlib
	## parameter renames flow automatically into lowering without hardcoded names.
	local Function of [String] is loopParamNames(IrBuilder is b, String is methodName, Int is paramPos){
		local [String] is out: [];
		local [ClassInfo] is sources: [
			b:clsMap:get(key: 'Loops', default: ClassInfo:EMPTY),
			b:sysinternalClasses:get(key: 'Loops', default: ClassInfo:EMPTY)
		];
		times sources:length() { (Int is si)
			local ClassInfo is cls: sources:get(index: si);
			times cls:members:length() { (Int is mi)
				local Member is mem: cls:members:get(index: mi);
				if { mem:kind == MemberKind:METHOD && mem:name == methodName && paramPos < mem:params:length() } then {
					out:push(item: mem:params:get(index: paramPos):name);
				}
			}
		}
		return out;
	}

	## Finds the index of the first argument whose name matches any entry in [names],
	## or returns -1 if none matched.
	local Function of Int is findNamedArgIndex(CallData is call, [String] is names){
		local Int is ai: 0;
		while { ai < call:args:length() } {
			local String is aname: call:args:get(index: ai):name;
			if { aname != '' } then {
				local Int is ni: 0;
				while { ni < names:length() } {
					if { aname == names:get(index: ni) } then { return ai; }
					ni++;
				}
			}
			ai++;
		}
		return -1;
	}

	## Resolves a call argument by the stdlib-declared parameter names at [paramPos]
	## for [methodName], falling back to positional [fallbackIdx].
	local Function of Expression is resolveLoopArgExpr(IrBuilder is b, CallData is call, String is methodName, Int is paramPos, Int is fallbackIdx){
		local [String] is names: loopParamNames(b: b, methodName: methodName, paramPos: paramPos);
		local Int is idx: findNamedArgIndex(call: call, names: names);
		if { idx >= 0 } then { return call:args:get(index: idx):value; }
		return call:args:get(index: fallbackIdx):value;
	}

	## Returns true when [cls] declares any non-held instance fields (excluding
	## loader metadata slots `using`, `namespace`, and `castable`).
	local Function of Boolean is classHasInstanceFields(ClassInfo is cls){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' } then {
				local Boolean is isHeld: false;
				local Int is ki: 0;
				while { ki < m:modifiers:length() } {
					if { m:modifiers:get(index: ki) == 'held' } then { isHeld: true; }
					ki++;
				}
				if { !isHeld } then { return true; }
			}
			mi++;
		}
		return false;
	}

	## Returns true when [call:target] evaluates an instance receiver rather than
	## a bare call or a stateless provider class-name reference.
	local Function of Boolean is hasInstanceReceiver(IrBuilder is b, CallData is call, ClassInfo is targetCls){
		if { call:isBareCall } then { return false; }
		if { classHasInstanceFields(cls: targetCls) } then { return true; }
		return match(on: call:target, when: [
			Expression:Unknown: local Function of Boolean(){ return false; },
			Expression:Ident: local Function of Boolean(String is tn){
				if { tn == ':' || b:localSlots:has(key: tn) } then { return true; }
				return !b:clsMap:has(key: tn) && !b:sysinternalClasses:has(key: tn);
			},
			Expression:Path: local Function of Boolean([String] is segs){
				if { segs:length() == 0 } then { return false; }
				local String is head: segs:get(index: 0);
				if { head == ':' || b:localSlots:has(key: head) } then { return true; }
				return false;
			},
			else: { true }
		]);
	}

	## Binds a single local variable (boxed or unboxed) and stores its initial value.
	local Function is bindLocalSlot(
		IrBuilder is b,
		String is name,
		String is slotPrefix,
		IrType is ty,
		Boolean is isArc,
		SemType is semType,
		Boolean is isBoxed,
		String is initVal
	){
		local String is slot: b:nextSlot(prefix: slotPrefix);
		b:bindLocal(name: name, slot: slot, ty: ty, isArc: isArc, semType: semType, isBoxed: isBoxed);
		if { isBoxed } then {
			local String is boxPtr: b:emitNewBox(initVal: initVal, ty: ty, isArc: isArc);
			b:emitAllocaInit(slot: slot, ty: IrType:Ptr, val: boxPtr);
		} else {
			b:emitAllocaInit(slot: slot, ty: ty, val: initVal);
		}
	}

	local Function is lowerLoopBody(IrBuilder is b, Expression is bodyExpr, String is contLbl, String is breakLbl){
		local String is iterMark: '';
		if { b:curPoolMark != '' && !b:inInlineLoopCallee && !exprAssignsOuterUnboxedArcLocal(b: b, expr: bodyExpr) } then {
			iterMark: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: iterMark, hasDst: true, retType: IrType:I64, callee: 'spec_pool_frame', argTypes: [], args: []));
		}
		local Boolean is returnsBool: false;
		match bodyExpr when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is _ps, [Statement] is _bd){
				if { b:irTypeForNode(t: rt) == IrType:I1 } then {
					returnsBool: true;
				}
			}
		] default {}
		if { returnsBool } then {
			local String is loopRetSlot: b:nextSlot(prefix: 'loop_ret');
			local String is loopRetEnd: b:nextLabel(prefix: 'loop_ret');
			b:emitAllocaInit(slot: loopRetSlot, ty: IrType:I1, val: '1');
			local String is contVal: '';
			b:withLoopTargets(contLbl: contLbl, breakLbl: breakLbl, iterMark: iterMark, body: {
				b:withInlineReturn(slot: loopRetSlot, endLbl: loopRetEnd, retTy: IrType:I1, body: {
					contVal: cf:lowerBlockExprVal(b: b, blkExpr: bodyExpr, expectedTy: IrType:I1);
				});
			});
			if { !b:blkTerminated } then {
				if { contVal != '' } then {
					b:emit(inst: IrInst:Store(slot: loopRetSlot, val: contVal, ty: IrType:I1));
				}
				b:terminate(inst: IrInst:Br(target: loopRetEnd));
			}
			b:enterBlock(label: loopRetEnd);
			if { iterMark != '' } then {
				b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [iterMark]));
			}
			local String is finalCont: b:emitLoadSlot(slot: loopRetSlot, ty: IrType:I1);
			b:terminate(inst: IrInst:CondBr(cond: finalCont, thenLabel: contLbl, elseLabel: breakLbl));
		} else {
			b:withLoopTargets(contLbl: contLbl, breakLbl: breakLbl, iterMark: iterMark, body: {
				cf:lowerBlockExpr(b: b, blkExpr: bodyExpr);
			});
			if { !b:blkTerminated } then {
				if { iterMark != '' } then {
					b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [iterMark]));
				}
				b:terminate(inst: IrInst:Br(target: contLbl));
			}
		}
	}

	Function is lowerWhileCall(IrBuilder is b, CallData is call){
		local Expression is evalExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'while', paramPos: 0, fallbackIdx: 0);
		local Expression is iterExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'while', paramPos: 1, fallbackIdx: 1);

		local String is hdrLbl: b:nextLabel(prefix: 'while_hdr');
		local String is bodyLbl: b:nextLabel(prefix: 'while_body');
		local String is endLbl: b:nextLabel(prefix: 'while_end');

		b:terminate(inst: IrInst:Br(target: hdrLbl));

		b:enterBlock(label: hdrLbl);
		local String is condVal: cf:lowerCondExpr(b: b, condExpr: evalExpr);
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: bodyLbl, elseLabel: endLbl));

		b:enterBlock(label: bodyLbl);
		lowerLoopBody(b: b, bodyExpr: iterExpr, contLbl: hdrLbl, breakLbl: endLbl);

		b:enterBlock(label: endLbl);
	}

	Function is lowerRepeatCall(IrBuilder is b, CallData is call){
		local Expression is countExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'repeat', paramPos: 0, fallbackIdx: 0);
		local Expression is workerExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'repeat', paramPos: 1, fallbackIdx: 1);

		local String is countVal: b:lowerExpr(expr: countExpr);
		local String is doneSlot: b:nextSlot(prefix: 'rep_done');
		b:emitAllocaInit(slot: doneSlot, ty: IrType:I64, val: '0');

		local String is hdrLbl: b:nextLabel(prefix: 'rep_hdr');
		local String is bodyLbl: b:nextLabel(prefix: 'rep_body');
		local String is stepLbl: b:nextLabel(prefix: 'rep_step');
		local String is endLbl: b:nextLabel(prefix: 'rep_end');

		b:terminate(inst: IrInst:Br(target: hdrLbl));

		b:enterBlock(label: hdrLbl);
		local String is curDone: b:emitLoadSlot(slot: doneSlot, ty: IrType:I64);
		local String is condVal: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: condVal, op: '<', lhs: curDone, rhs: countVal, ty: IrType:I64));
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: bodyLbl, elseLabel: endLbl));

		b:enterBlock(label: bodyLbl);
		lowerLoopBody(b: b, bodyExpr: workerExpr, contLbl: stepLbl, breakLbl: endLbl);

		b:enterBlock(label: stepLbl);
		local String is dLoad: b:emitLoadSlot(slot: doneSlot, ty: IrType:I64);
		local String is dNext: b:nextTmp();
		b:emit(inst: IrInst:BinOp(dst: dNext, op: '+', lhs: dLoad, rhs: '1', ty: IrType:I64));
		b:emit(inst: IrInst:Store(slot: doneSlot, val: dNext, ty: IrType:I64));
		b:terminate(inst: IrInst:Br(target: hdrLbl));

		b:enterBlock(label: endLbl);
	}

	## Inlines `each list { (T is item) ... }` generically for any `[T]` with zero allocation.
	Function is lowerEachCall(IrBuilder is b, CallData is call){
		local Expression is listExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'each', paramPos: 0, fallbackIdx: 0);
		local Expression is actionExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'each', paramPos: 1, fallbackIdx: 1);

		local String is listVal: b:lowerExpr(expr: listExpr);
		local SemType is listSem: listExpr:getSemType():unwrapReadOnly();
		local SemType is elemSem: listSem:elemType();
		local IrType is elemTy: b:irTypeForSem(st: elemSem);
		if { elemTy == IrType:Void } then { elemTy: IrType:Ptr; }

		local String is listStruct: b:cStructName(qname: listSem:toKey());
		local String is lenCallee: "{{listStruct}}_length";
		if { !b:methodRetTypes:has(key: lenCallee) } then { lenCallee: 'List_length'; }
		local String is getCallee: "{{listStruct}}_get";
		if { !b:methodRetTypes:has(key: getCallee) } then { getCallee: 'List_get'; }
		local IrType is getRetTy: b:methodRetTypes:get(key: getCallee, default: IrType:Ptr);

		local String is lenVal: b:nextTmp();
		b:emit(inst: IrInst:IrCall(dst: lenVal, hasDst: true, retType: IrType:I64, callee: lenCallee, argTypes: [IrType:Ptr], args: [listVal]));

		local String is idxSlot: b:nextSlot(prefix: 'each_idx');
		b:emitAllocaInit(slot: idxSlot, ty: IrType:I64, val: '0');

		local String is hdrLbl: b:nextLabel(prefix: 'each_hdr');
		local String is bodyLbl: b:nextLabel(prefix: 'each_body');
		local String is stepLbl: b:nextLabel(prefix: 'each_step');
		local String is endLbl: b:nextLabel(prefix: 'each_end');

		b:terminate(inst: IrInst:Br(target: hdrLbl));

		b:enterBlock(label: hdrLbl);
		local String is curIdx: b:emitLoadSlot(slot: idxSlot, ty: IrType:I64);
		local String is condVal: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: condVal, op: '<', lhs: curIdx, rhs: lenVal, ty: IrType:I64));
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: bodyLbl, elseLabel: endLbl));

		b:enterBlock(label: bodyLbl);
		local String is iterMark: '';
		if { b:curPoolMark != '' && !b:inInlineLoopCallee && !exprAssignsOuterUnboxedArcLocal(b: b, expr: actionExpr) } then {
			iterMark: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: iterMark, hasDst: true, retType: IrType:I64, callee: 'spec_pool_frame', argTypes: [], args: []));
		}
		local String is rawElem: b:nextTmp();
		b:emit(inst: IrInst:IrCall(dst: rawElem, hasDst: true, retType: getRetTy, callee: getCallee, argTypes: [IrType:Ptr, IrType:I64], args: [listVal, curIdx]));
		local String is elemVal: b:castIfNeeded(val: rawElem, fromTy: getRetTy, toTy: elemTy);

		match actionExpr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is bd){
				b:pushScope();
				if { ps:length() > 0 } then {
					local Parameter is p0: ps:get(index: 0);
					local Map of Boolean is pCap: b:computeCapturedParamNames(params: ps, stmts: bd);
					local Boolean is hasDecl: p0:paramType:name != '' && p0:paramType:name != 'Any';
					local IrType is pTy: if({ hasDecl }, { b:irTypeForNode(t: p0:paramType) }, { elemTy });
					local SemType is pSem: if({ hasDecl }, { SemTypes:fromAstType(t: p0:paramType) }, { elemSem });
					local Boolean is pArc: if({ hasDecl }, { b:isArcTypeNode(t: p0:paramType) }, { pTy == IrType:Ptr });
					local String is bVal: b:castIfNeeded(val: elemVal, fromTy: elemTy, toTy: pTy);
					bindLocalSlot(
						b: b, name: p0:name, slotPrefix: "each_{{p0:name}}",
						ty: pTy, isArc: pArc, semType: pSem,
						isBoxed: pCap:has(key: p0:name), initVal: bVal
					);
				}
				b:withInlineReturn(slot: '', endLbl: stepLbl, retTy: IrType:Void, body: {
					b:withLoopTargets(contLbl: stepLbl, breakLbl: endLbl, iterMark: iterMark, body: {
						b:lowerStmts(stmts: bd);
					});
				});
				b:popScope();
			}
		] default {}

		if { !b:blkTerminated } then {
			if { iterMark != '' } then {
				b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [iterMark]));
			}
			b:terminate(inst: IrInst:Br(target: stepLbl));
		}

		b:enterBlock(label: stepLbl);
		local String is iLoad: b:emitLoadSlot(slot: idxSlot, ty: IrType:I64);
		local String is iNext: b:nextTmp();
		b:emit(inst: IrInst:BinOp(dst: iNext, op: '+', lhs: iLoad, rhs: '1', ty: IrType:I64));
		b:emit(inst: IrInst:Store(slot: idxSlot, val: iNext, ty: IrType:I64));
		b:terminate(inst: IrInst:Br(target: hdrLbl));

		b:enterBlock(label: endLbl);
	}

	Function is lowerUntilCall(IrBuilder is b, CallData is call){
		local Expression is evalExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'until', paramPos: 0, fallbackIdx: 0);
		local Expression is iterExpr: resolveLoopArgExpr(b: b, call: call, methodName: 'until', paramPos: 1, fallbackIdx: 1);

		local String is bodyLbl: b:nextLabel(prefix: 'until_body');
		local String is evalLbl: b:nextLabel(prefix: 'until_eval');
		local String is endLbl: b:nextLabel(prefix: 'until_end');

		b:terminate(inst: IrInst:Br(target: bodyLbl));

		b:enterBlock(label: bodyLbl);
		lowerLoopBody(b: b, bodyExpr: iterExpr, contLbl: evalLbl, breakLbl: endLbl);

		b:enterBlock(label: evalLbl);
		local String is condVal: cf:lowerCondExpr(b: b, condExpr: evalExpr);
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: endLbl, elseLabel: bodyLbl));

		b:enterBlock(label: endLbl);
	}

	## Evaluates non-closure arguments of a structurally-inlined call in the caller's
	## scope and collects closure-typed arguments into [fnParams].
	local Function is evalInlineLoopArgs(
		IrBuilder is b,
		CallData is call,
		Member is m,
		Boolean is allPos,
		Map of Expression is fnParams,
		[String] is bindNames,
		[String] is bindVals,
		[IrType] is bindTys,
		[Boolean] is bindArcs,
		[SemType] is bindSems
	){
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			local Boolean is hasArg: false;
			local Expression is argExpr: Expression:Unknown;
			if { allPos } then {
				if { pi < call:args:length() } then {
					hasArg: true;
					argExpr: call:args:get(index: pi):value;
				}
			} else {
				local Int is matchIdx: findNamedArgIndex(call: call, names: [p:name]);
				if { matchIdx >= 0 } then {
					hasArg: true;
					argExpr: call:args:get(index: matchIdx):value;
				}
			}
			if { p:paramType:name == 'Function' } then {
				fnParams:set(key: p:name, value: argExpr);
			} else {
				local Expression is srcExpr: if({ hasArg }, { argExpr }, { p:defaultExpr });
				local String is val: b:lowerExpr(expr: srcExpr);
				local IrType is pty: b:irTypeForNode(t: p:paramType);
				local IrType is valTy: b:irTypeForSem(st: srcExpr:getSemType());
				val: b:castIfNeeded(val: val, fromTy: valTy, toTy: pty);
				local SemType is pSem: if({ p:paramType:name != '' && p:paramType:name != 'Any' }, { SemTypes:fromAstType(t: p:paramType) }, { srcExpr:getSemType() });
				bindNames:push(item: p:name);
				bindVals:push(item: val);
				bindTys:push(item: pty);
				bindArcs:push(item: b:isArcTypeNode(t: p:paramType));
				bindSems:push(item: pSem);
			}
		}
	}

	## Structurally inlines any method whose `Function`-typed parameters are supplied
	## as inline closure literals: evaluates non-closure arguments in the caller's
	## scope, lowers the callee's AST body in an isolated hygienic scope, and expands
	## invocations of its `Function` parameters inline in the caller's lexical scope.
	Function of String is lowerStructuralLoopCall(IrBuilder is b, Expression is expr, CallData is call, Member is m){
		local Int is wantIdx: if({ call:overloadIndex >= 0 }, { call:overloadIndex }, { 0 });
		local String is clsName: b:resolveInlineTargetClass(call: call);
		if { clsName == '' } then { clsName: b:resolveCallerReturnTargetClass(call: call); }
		local ClassInfo is targetCls: b:clsMap:get(key: clsName, default: ClassInfo:EMPTY);
		local Boolean is hasRecv: hasInstanceReceiver(b: b, call: call, targetCls: targetCls);
		local String is mKey: "{{clsName}}:{{m:name}}#{{wantIdx}}";

		local String is recvVal: '';
		if { hasRecv } then { recvVal: b:lowerExpr(expr: call:target); }

		local Boolean is allPos: true;
		local Int is ai: 0;
		while { allPos && ai < call:args:length() } {
			if { call:args:get(index: ai):name != '' } then { allPos: false; }
			ai++;
		}

		local Map of Expression is fnParams: Map();
		local [String] is bindNames: [];
		local [String] is bindVals: [];
		local [IrType] is bindTys: [];
		local [Boolean] is bindArcs: [];
		local [SemType] is bindSems: [];
		evalInlineLoopArgs(
			b: b, call: call, m: m, allPos: allPos, fnParams: fnParams,
			bindNames: bindNames, bindVals: bindVals, bindTys: bindTys, bindArcs: bindArcs, bindSems: bindSems
		);

		local String is outVal: '0';
		InlineScopeSnapshot:inCalleeScope(
			b: b, fnParams: fnParams, activeKey: mKey,
			hasRecv: hasRecv, clsName: clsName, clsInfo: targetCls,
			body: {
				if { hasRecv } then {
					bindLocalSlot(
						b: b, name: ':', slotPrefix: 'ilp_self',
						ty: IrType:Ptr, isArc: false, semType: SemTypes:named(name: clsName), isBoxed: false, initVal: recvVal
					);
				}
				times bindNames:length() { (Int is bi)
					local String is bn: bindNames:get(index: bi);
					bindLocalSlot(
						b: b, name: bn, slotPrefix: "ilp_{{bn}}",
						ty: bindTys:get(index: bi), isArc: bindArcs:get(index: bi),
						semType: bindSems:get(index: bi), isBoxed: false, initVal: bindVals:get(index: bi)
					);
				}

				local IrType is retTy: b:irTypeForSem(st: expr:getSemType());
				local String is endLbl: b:nextLabel(prefix: 'iloop_end');
				local String is resSlot: '';
				if { retTy != IrType:Void } then {
					resSlot: b:nextSlot(prefix: 'iloop_res');
					b:emitAllocaInit(slot: resSlot, ty: retTy, val: b:emitDefaultVal(ty: retTy));
				}

				b:withInlineReturn(slot: resSlot, endLbl: endLbl, retTy: retTy, body: {
					b:lowerStmts(stmts: m:body);
					if { !b:blkTerminated } then {
						b:terminate(inst: IrInst:Br(target: endLbl));
					}
				});

				b:enterBlock(label: endLbl);
				if { retTy != IrType:Void } then {
					outVal: b:emitLoadSlot(slot: resSlot, ty: retTy);
				}
			}
		);

		return outVal;
	}

	## Expands an invocation of an inlined `Function` parameter inside an inlined
	## callee body: evaluates arguments in the callee's scope, then switches to the
	## caller's lexical scope to bind the closure's parameters and lower its body.
	Function of String is lowerInlineFnParamCall(IrBuilder is b, Expression is expr, CallData is call){
		local [String] is argNames: [];
		local [String] is argVals: [];
		local [IrType] is argTys: [];
		local [SemType] is argSems: [];
		times call:args:length() { (Int is ai)
			local NamedArg is na: call:args:get(index: ai);
			argNames:push(item: na:name);
			argVals:push(item: b:lowerExpr(expr: na:value));
			argTys:push(item: b:irTypeForSem(st: na:value:getSemType()));
			argSems:push(item: na:value:getSemType());
		}
		return lowerInlineFnParamWithRet(
			b: b, fnName: call:name,
			argNames: argNames, argVals: argVals, argTys: argTys, argSems: argSems,
			retTy: b:irTypeForSem(st: expr:getSemType()),
			isAnyRet: expr:getSemType():isAny()
		);
	}

	Function of String is lowerInlineFnParamWithRet(
		IrBuilder is b,
		String is fnName,
		[String] is argNames,
		[String] is argVals,
		[IrType] is argTys,
		[SemType] is argSems,
		IrType is retTy,
		Boolean is isAnyRet
	){
		local Expression is fnExpr: b:inlineFnParams:get(key: fnName, default: Expression:Unknown);
		local String is resVal: '0';

		InlineScopeSnapshot:inCallerScope(b: b, body: {
			match fnExpr when [
				Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
					b:pushScope();
					local Map of Boolean is paramCaptured: b:computeCapturedParamNames(params: ps, stmts: bd);
					times ps:length() { (Int is pi)
						local Parameter is p: ps:get(index: pi);
						local Int is matchIdx: -1;
						local Int is aj: 0;
						while { matchIdx < 0 && aj < argNames:length() } {
							if { argNames:get(index: aj) == p:name } then { matchIdx: aj; }
							aj++;
						}
						if { matchIdx < 0 && pi < argVals:length() } then { matchIdx: pi; }
						if { matchIdx >= 0 } then {
							local String is av: argVals:get(index: matchIdx);
							local IrType is aty: argTys:get(index: matchIdx);
							local SemType is asem: argSems:get(index: matchIdx);
							local Boolean is hasDeclTy: p:paramType:name != '' && p:paramType:name != 'Any';
							local IrType is pty: if({ hasDeclTy }, { b:irTypeForNode(t: p:paramType) }, { aty });
							local SemType is pSem: if({ hasDeclTy }, { SemTypes:fromAstType(t: p:paramType) }, { asem });
							local Boolean is pArc: if({ hasDeclTy }, { b:isArcTypeNode(t: p:paramType) }, { pty == IrType:Ptr });
							local String is boundVal: b:castIfNeeded(val: av, fromTy: aty, toTy: pty);
							bindLocalSlot(
								b: b, name: p:name, slotPrefix: "lidx_{{p:name}}",
								ty: pty, isArc: pArc, semType: pSem,
								isBoxed: paramCaptured:has(key: p:name), initVal: boundVal
							);
						}
					}

					local IrType is effRetTy: retTy;
					if { isAnyRet && (rt:name == '' || b:irTypeForNode(t: rt) == IrType:Void) } then {
						effRetTy: IrType:Void;
					}
					local String is fnEndLbl: b:nextLabel(prefix: 'inlfn_end');
					local String is effContLbl: if({ b:loopBreakLbl != '' }, { fnEndLbl }, { b:loopContLbl });
					b:withLoopTargets(contLbl: effContLbl, breakLbl: b:loopBreakLbl, iterMark: b:loopIterMark, body: {
						if { effRetTy != IrType:Void } then {
							local String is fnResSlot: b:nextSlot(prefix: 'inlfn_res');
							b:emitAllocaInit(slot: fnResSlot, ty: effRetTy, val: b:emitDefaultVal(ty: effRetTy));
							b:withInlineReturn(slot: fnResSlot, endLbl: fnEndLbl, retTy: effRetTy, body: {
								local String is yielded: cf:lowerAnonBodyVal(b: b, bd: bd, expectedTy: effRetTy);
								if { !b:blkTerminated } then {
									if { yielded != '' } then {
										b:emit(inst: IrInst:Store(slot: fnResSlot, val: yielded, ty: effRetTy));
									}
									b:terminate(inst: IrInst:Br(target: fnEndLbl));
								}
							});
							b:enterBlock(label: fnEndLbl);
							resVal: b:emitLoadSlot(slot: fnResSlot, ty: effRetTy);
						} else {
							b:withInlineReturn(slot: '', endLbl: fnEndLbl, retTy: IrType:Void, body: {
								b:lowerStmts(stmts: bd);
								if { !b:blkTerminated } then {
									b:terminate(inst: IrInst:Br(target: fnEndLbl));
								}
							});
							b:enterBlock(label: fnEndLbl);
							if { retTy == IrType:Ptr } then { resVal: 'null'; }
						}
					});
					b:popScope();
				}
			] default {}
		});

		return resVal;
	}
}
