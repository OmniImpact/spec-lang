#! Package base:compiler:llvm
#! Lowers loop calls (while, repeat, until, loop) and inline structural loop methods to Spec IR.

Class is LoopCallLowererHelper{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [ControlFlowCallLowerer, IrBuilder, InlineScopeSnapshot]],
		['base', 'compiler', 'ast', [ClassInfo, Member, Expression, Statement, Parameter, Type, CallData, NamedArg]],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock]],
		['base', 'struct', [Array, Map]]
	];

	ControlFlowCallLowerer is cf: ControlFlowCallLowerer();

	local Function of Boolean is stmtsAssignOuterUnboxedArcLocal(IrBuilder is b, [Statement] is stmts){
		local Int is i: 0;
		while({ i < stmts:length() }, {
			local Boolean is hit: false;
			match(on: stmts:get(index: i), when: [
				Statement:Assign: local Function(Expression is t, Expression is v){
					match(on: t, when: [
						Expression:Ident: local Function(String is nm){
							if({ b:localSlots:has(key: nm) && b:localIsArc:get(key: nm, default: false) && !b:boxedLocals:has(key: nm) }, {
								hit: true;
							});
						}
					], default: {});
					if({ !hit && exprAssignsOuterUnboxedArcLocal(b: b, expr: v) }, { hit: true; });
				},
				Statement:VarDecl: local Function([String] is _mods, Type is _vt, String is _vn, Expression is ve, Boolean is hasInit){
					if({ hasInit && exprAssignsOuterUnboxedArcLocal(b: b, expr: ve) }, { hit: true; });
				},
				Statement:Return: local Function(Expression is re, Boolean is hasRet){
					if({ hasRet && exprAssignsOuterUnboxedArcLocal(b: b, expr: re) }, { hit: true; });
				},
				Statement:Expr: local Function(Expression is ee){
					if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: ee) }, { hit: true; });
				}
			], default: {});
			if({ hit }, { return true; });
			i++;
		});
		return false;
	}

	local Function of Boolean is exprAssignsOuterUnboxedArcLocal(IrBuilder is b, Expression is expr){
		local Boolean is hit: false;
		match(on: expr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				if({ stmtsAssignOuterUnboxedArcLocal(b: b, stmts: bd) }, { hit: true; });
			},
			Expression:Call: local Function(CallData is cd){
				if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: cd:target) }, { hit: true; });
				local Int is ai: 0;
				while({ !hit && ai < cd:args:length() }, {
					if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: cd:args:get(index: ai):value) }, { hit: true; });
					ai++;
				});
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: l) || exprAssignsOuterUnboxedArcLocal(b: b, expr: r) }, { hit: true; });
			},
			Expression:Unary: local Function(String is _op, Expression is e){
				if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: e) }, { hit: true; });
			},
			Expression:FieldAccess: local Function(Expression is o, String is _fn){
				if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: o) }, { hit: true; });
			},
			Expression:Index: local Function(Expression is o, Expression is ix){
				if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: o) || exprAssignsOuterUnboxedArcLocal(b: b, expr: ix) }, { hit: true; });
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while({ !hit && ii < items:length() }, {
					if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: items:get(index: ii)) }, { hit: true; });
					ii++;
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				local Int is mi: 0;
				while({ !hit && mi < keys:length() }, {
					if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: keys:get(index: mi)) }, { hit: true; });
					mi++;
				});
				mi: 0;
				while({ !hit && mi < vals:length() }, {
					if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: vals:get(index: mi)) }, { hit: true; });
					mi++;
				});
			},
			Expression:Cast: local Function(Expression is e, String is _ty, [Expression] is _args){
				if({ exprAssignsOuterUnboxedArcLocal(b: b, expr: e) }, { hit: true; });
			}
		], default: {});
		return hit;
	}

	local Function is lowerLoopBody(IrBuilder is b, Expression is bodyExpr, String is contLbl, String is breakLbl){
		local String is iterMark: '';
		if({ b:curPoolMark != '' && !b:inInlineLoopCallee && !exprAssignsOuterUnboxedArcLocal(b: b, expr: bodyExpr) }, {
			iterMark: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: iterMark, hasDst: true, retType: IrType:I64, callee: 'spec_pool_frame', argTypes: [], args: []));
		});
		local Boolean is returnsBool: false;
		match(on: bodyExpr, when: [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				if({ rt:name == 'Boolean' }, {
					returnsBool: true;
				});
			}
		], default: {});
		if({ returnsBool }, {
			local String is _lrtmp: b:nextTmp();
			local String is loopRetSlot: "%loop_ret_{{b:tmpCounter}}";
			local String is loopRetEnd: b:nextLabel(prefix: 'loop_ret');
			b:emit(inst: IrInst:Alloca(slot: loopRetSlot, ty: IrType:I1));
			b:emit(inst: IrInst:Store(slot: loopRetSlot, val: '1', ty: IrType:I1));
			local String is prevRetSlot: b:inlineReturnSlot;
			local String is prevRetEnd: b:inlineReturnEndLbl;
			local IrType is prevRetTy: b:inlineReturnTy;
			b:inlineReturnSlot: loopRetSlot;
			b:inlineReturnEndLbl: loopRetEnd;
			b:inlineReturnTy: IrType:I1;
			local String is contVal: cf:lowerBlockExprVal(b: b, blkExpr: bodyExpr, expectedTy: IrType:I1);
			b:inlineReturnSlot: prevRetSlot;
			b:inlineReturnEndLbl: prevRetEnd;
			b:inlineReturnTy: prevRetTy;
			if({ !b:blkTerminated }, {
				if({ contVal != '' }, {
					b:emit(inst: IrInst:Store(slot: loopRetSlot, val: contVal, ty: IrType:I1));
				});
				b:terminate(inst: IrInst:Br(target: loopRetEnd));
			});
			local IrBlock is retBlk: b:curFn:addBlock(label: loopRetEnd);
			b:switchBlock(blk: retBlk);
			if({ iterMark != '' }, {
				b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [iterMark]));
			});
			local String is finalCont: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: finalCont, slot: loopRetSlot, ty: IrType:I1));
			b:terminate(inst: IrInst:CondBr(cond: finalCont, thenLabel: contLbl, elseLabel: breakLbl));
		}, {
			cf:lowerBlockExpr(b: b, blkExpr: bodyExpr);
			if({ !b:blkTerminated }, {
				if({ iterMark != '' }, {
					b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [iterMark]));
				});
				b:terminate(inst: IrInst:Br(target: contLbl));
			});
		});
	}

	Function is lowerWhileCall(IrBuilder is b, CallData is call){
		local Boolean is hasVars: false;
		local Boolean is hasEval: false;
		local Boolean is hasIter: false;
		local NamedArg is arg0: call:args:get(index: 0);
		local NamedArg is arg1: call:args:get(index: 1);
		local Expression is varsExpr: arg0:value;
		local Expression is evalExpr: arg0:value;
		local Expression is iterExpr: arg1:value;
		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is na: call:args:get(index: ai);
			if({ na:name == 'evaluate' }, { evalExpr: na:value; hasEval: true; });
			if({ na:name == 'iterate' || na:name == 'iteration' }, { iterExpr: na:value; hasIter: true; });
			if({ na:name == 'vars' || na:name == 'state' }, { varsExpr: na:value; hasVars: true; });
		});
		if({ !hasEval && call:args:length() >= 3 }, {
			evalExpr: arg1:value;
			hasEval: true;
		});
		if({ !hasIter && call:args:length() >= 3 }, {
			local NamedArg is arg2: call:args:get(index: 2);
			iterExpr: arg2:value;
			hasIter: true;
		});
		if({ !hasVars && call:args:length() >= 3 }, {
			varsExpr: arg0:value;
			hasVars: true;
		});
		b:pushScope();
		if({ hasVars }, {
			match(on: varsExpr, when: [
				Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
					times(count: ps:length(), worker: local Function(Int is pi){
						local Parameter is p: ps:get(index: pi);
						local IrType is pty: b:irTypeFor(specType: p:paramType:name);
						local Boolean is pArc: b:isArcTypeNode(t: p:paramType);
						local String is _wtmp: b:nextTmp();
						local String is slot: "%wvar_{{p:name}}_{{b:tmpCounter}}";
						local Boolean is pBoxed: b:capturedNames:has(key: p:name);
						b:bindLocal(name: p:name, slot: slot, ty: pty, isArc: pArc, specType: p:paramType:name, isBoxed: pBoxed);
						local Boolean is pInEntry: b:curBlk:label == 'entry';
						if({ pBoxed }, {
							b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
						}, {
							b:emit(inst: IrInst:Alloca(slot: slot, ty: pty));
						});
						local String is val: b:emitDefaultVal(ty: pty);
						if({ p:hasDefault }, {
							val: b:lowerExpr(expr: p:defaultExpr);
							local IrType is vty: b:irTypeForSem(st: p:defaultExpr:getSemType());
							val: b:castIfNeeded(val: val, fromTy: vty, toTy: pty);
							if({ val == '' }, { val: b:emitDefaultVal(ty: pty); });
						});
						if({ pBoxed }, {
							local String is boxPtr: b:emitNewBox(initVal: val, ty: pty, isArc: pArc);
							b:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
						}, {
							b:emit(inst: IrInst:Store(slot: slot, val: val, ty: pty));
						});
					});
					if({ bd:length() > 0 }, {
						b:lowerStmts(stmts: bd);
					});
				}
			], default: {});
		});

		local String is hdrLbl: b:nextLabel(prefix: 'while_hdr');
		local String is bodyLbl: b:nextLabel(prefix: 'while_body');
		local String is endLbl: b:nextLabel(prefix: 'while_end');

		b:terminate(inst: IrInst:Br(target: hdrLbl));

		local IrBlock is hdrBlk: b:curFn:addBlock(label: hdrLbl);
		b:switchBlock(blk: hdrBlk);
		local String is condVal: cf:lowerCondExpr(b: b, condExpr: evalExpr);
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: bodyLbl, elseLabel: endLbl));

		local IrBlock is bodyBlk: b:curFn:addBlock(label: bodyLbl);
		b:switchBlock(blk: bodyBlk);
		lowerLoopBody(b: b, bodyExpr: iterExpr, contLbl: hdrLbl, breakLbl: endLbl);

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
		b:popScope();
	}

	Function is lowerRepeatCall(IrBuilder is b, CallData is call){
		local NamedArg is na0: call:args:get(index: 0);
		local NamedArg is na1: call:args:get(index: 1);
		local Expression is countExpr: na0:value;
		local Expression is workerExpr: na1:value;
		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is na: call:args:get(index: ai);
			if({ na:name == 'count' }, { countExpr: na:value; });
			if({ na:name == 'worker' }, { workerExpr: na:value; });
		});

		local String is countVal: b:lowerExpr(expr: countExpr);
		local String is _dtmp: b:nextTmp();
		local String is doneSlot: "%rep_done_{{b:tmpCounter}}";
		b:emit(inst: IrInst:Alloca(slot: doneSlot, ty: IrType:I64));
		b:emit(inst: IrInst:Store(slot: doneSlot, val: '0', ty: IrType:I64));

		local String is hdrLbl: b:nextLabel(prefix: 'rep_hdr');
		local String is bodyLbl: b:nextLabel(prefix: 'rep_body');
		local String is stepLbl: b:nextLabel(prefix: 'rep_step');
		local String is endLbl: b:nextLabel(prefix: 'rep_end');

		b:terminate(inst: IrInst:Br(target: hdrLbl));

		local IrBlock is hdrBlk: b:curFn:addBlock(label: hdrLbl);
		b:switchBlock(blk: hdrBlk);
		local String is curDone: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: curDone, slot: doneSlot, ty: IrType:I64));
		local String is condVal: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: condVal, op: '<', lhs: curDone, rhs: countVal, ty: IrType:I64));
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: bodyLbl, elseLabel: endLbl));

		local IrBlock is bodyBlk: b:curFn:addBlock(label: bodyLbl);
		b:switchBlock(blk: bodyBlk);
		lowerLoopBody(b: b, bodyExpr: workerExpr, contLbl: stepLbl, breakLbl: endLbl);

		local IrBlock is stepBlk: b:curFn:addBlock(label: stepLbl);
		b:switchBlock(blk: stepBlk);
		local String is dLoad: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: dLoad, slot: doneSlot, ty: IrType:I64));
		local String is dNext: b:nextTmp();
		b:emit(inst: IrInst:BinOp(dst: dNext, op: '+', lhs: dLoad, rhs: '1', ty: IrType:I64));
		b:emit(inst: IrInst:Store(slot: doneSlot, val: dNext, ty: IrType:I64));
		b:terminate(inst: IrInst:Br(target: hdrLbl));

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
	}

	Function is lowerUntilCall(IrBuilder is b, CallData is call){
		local NamedArg is na0: call:args:get(index: 0);
		local NamedArg is na1: call:args:get(index: 1);
		local Expression is evalExpr: na0:value;
		local Expression is iterExpr: na1:value;
		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is na: call:args:get(index: ai);
			if({ na:name == 'evaluate' }, { evalExpr: na:value; });
			if({ na:name == 'iteration' || na:name == 'iterate' }, { iterExpr: na:value; });
		});

		local String is bodyLbl: b:nextLabel(prefix: 'until_body');
		local String is evalLbl: b:nextLabel(prefix: 'until_eval');
		local String is endLbl: b:nextLabel(prefix: 'until_end');

		b:terminate(inst: IrInst:Br(target: bodyLbl));

		local IrBlock is bodyBlk: b:curFn:addBlock(label: bodyLbl);
		b:switchBlock(blk: bodyBlk);
		lowerLoopBody(b: b, bodyExpr: iterExpr, contLbl: evalLbl, breakLbl: endLbl);

		local IrBlock is evalBlk: b:curFn:addBlock(label: evalLbl);
		b:switchBlock(blk: evalBlk);
		local String is condVal: cf:lowerCondExpr(b: b, condExpr: evalExpr);
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: endLbl, elseLabel: bodyLbl));

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
	}

	Function is lowerLoopCall(IrBuilder is b, CallData is call){
		local NamedArg is firstArg: call:args:get(index: 0);
		local Expression is varsExpr: firstArg:value;
		local Expression is evalExpr: firstArg:value;
		local Expression is iterExpr: firstArg:value;
		local Boolean is hasVars: false;
		local Boolean is hasEval: false;
		local Boolean is hasIter: false;
		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is na: call:args:get(index: ai);
			if({ na:name == 'vars' || na:name == 'state' }, {
				varsExpr: na:value;
				hasVars: true;
			});
			if({ na:name == 'evaluate' }, {
				evalExpr: na:value;
				hasEval: true;
			});
			if({ na:name == 'iterate' || na:name == 'iteration' }, {
				iterExpr: na:value;
				hasIter: true;
			});
		});
		if({ !hasVars && call:args:length() >= 3 }, {
			local NamedArg is na0: call:args:get(index: 0);
			varsExpr: na0:value;
			hasVars: true;
		});
		if({ !hasEval }, {
			if({ call:args:length() >= 3 }, {
				local NamedArg is na1: call:args:get(index: 1);
				evalExpr: na1:value;
			}, {
				local NamedArg is na0: call:args:get(index: 0);
				evalExpr: na0:value;
			});
		});
		if({ !hasIter }, {
			if({ call:args:length() >= 3 }, {
				local NamedArg is na2: call:args:get(index: 2);
				iterExpr: na2:value;
			}, {
				local NamedArg is na1: call:args:get(index: 1);
				iterExpr: na1:value;
			});
		});

		b:pushScope();
		if({ hasVars }, {
			match(on: varsExpr, when: [
				Expression:AnonFn: local Function(Type is rt, [Parameter] is params, [Statement] is bd){
					times(count: params:length(), worker: local Function(Int is pi){
						local Parameter is p: params:get(index: pi);
						local IrType is vty: b:irTypeFor(specType: p:paramType:name);
						local String is _vtmp: b:nextTmp();
						local String is slot: "%lvar_{{p:name}}_{{b:tmpCounter}}";
						local Boolean is vArc: b:isArcTypeNode(t: p:paramType);
						local Boolean is vBoxed: b:capturedNames:has(key: p:name);
						local Boolean is vInEntry: b:curBlk:label == 'entry';
						b:bindLocal(name: p:name, slot: slot, ty: vty, isArc: vArc, specType: p:paramType:name, isBoxed: vBoxed);
						if({ vBoxed }, {
							b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
						}, {
							b:emit(inst: IrInst:Alloca(slot: slot, ty: vty));
						});
						local String is ival: b:emitDefaultVal(ty: vty);
						if({ p:hasDefault }, {
							local IrType is ity: b:irTypeForSem(st: p:defaultExpr:getSemType());
							ival: b:lowerExpr(expr: p:defaultExpr);
							ival: b:castIfNeeded(val: ival, fromTy: ity, toTy: vty);
						});
						if({ vBoxed }, {
							local String is boxPtr: b:emitNewBox(initVal: ival, ty: vty, isArc: vArc);
							b:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
						}, {
							b:emit(inst: IrInst:Store(slot: slot, val: ival, ty: vty));
						});
					});
				}
			], default: {});
		});

		local String is hdrLbl: b:nextLabel(prefix: 'loop_hdr');
		local String is bodyLbl: b:nextLabel(prefix: 'loop_body');
		local String is endLbl: b:nextLabel(prefix: 'loop_end');

		b:terminate(inst: IrInst:Br(target: hdrLbl));

		local IrBlock is hdrBlk: b:curFn:addBlock(label: hdrLbl);
		b:switchBlock(blk: hdrBlk);
		local String is condVal: cf:lowerCondExpr(b: b, condExpr: evalExpr);
		b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: bodyLbl, elseLabel: endLbl));

		local IrBlock is bodyBlk: b:curFn:addBlock(label: bodyLbl);
		b:switchBlock(blk: bodyBlk);
		lowerLoopBody(b: b, bodyExpr: iterExpr, contLbl: hdrLbl, breakLbl: endLbl);

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
		b:popScope();
	}

	## Lowers a value-yielding inlined closure body in the caller's already-pushed
	## scope, evaluating the final statement as the yielded value when present.
	local Function of String is lowerInlineAnonBodyVal(IrBuilder is b, [Statement] is bd, IrType is expectedTy){
		local String is resVal: '';
		if({ expectedTy != IrType:Void && bd:length() > 0 }, {
			local Int is lastIdx: bd:length() - 1;
			while([Int is i: 0], { i < lastIdx && !b:blkTerminated }, {
				b:lowerStmt(stmt: bd:get(index: i));
				i++;
			});
			if({ !b:blkTerminated }, {
				local Statement is lastStmt: bd:get(index: lastIdx);
				match(on: lastStmt, when: [
					Statement:Expr: local Function(Expression is es){
						local IrType is ety: b:irTypeForSem(st: es:getSemType());
						if({ ety == IrType:Void }, {
							b:lowerStmt(stmt: lastStmt);
						}, {
							local String is ev: b:lowerExpr(expr: es);
							resVal: b:castIfNeeded(val: ev, fromTy: ety, toTy: expectedTy);
						});
					},
					Statement:Return: local Function(Expression is re, Boolean is hr){
						if({ hr }, {
							local IrType is rty: b:irTypeForSem(st: re:getSemType());
							local String is rv: b:lowerExpr(expr: re);
							resVal: b:castIfNeeded(val: rv, fromTy: rty, toTy: expectedTy);
						}, {
							b:lowerStmt(stmt: lastStmt);
						});
					}
				], default: {
					b:lowerStmt(stmt: lastStmt);
				});
			});
		}, {
			b:lowerStmts(stmts: bd);
		});
		return resVal;
	}

	## Structurally inlines any [Loops] method whose `Function`-typed parameters
	## are supplied as inline closure literals: evaluates non-closure arguments in
	## the caller's scope, lowers the callee's AST body in an isolated hygienic
	## scope, and expands invocations of its `Function` parameters inline in the
	## caller's lexical scope (zero closure allocation).
	local Function is evalInlineLoopArgs(
		IrBuilder is b,
		CallData is call,
		Member is m,
		Boolean is allPos,
		Map of String to Expression is fnParams,
		[String] is bindNames,
		[String] is bindVals,
		[IrType] is bindTys,
		[Boolean] is bindArcs,
		[String] is bindSpecs
	){
		times(count: m:params:length(), worker: local Function(Int is pi){
			local Parameter is p: m:params:get(index: pi);
			local Boolean is hasArg: false;
			local Expression is argExpr: Expression:Unknown;
			if({ allPos }, {
				if({ pi < call:args:length() }, {
					hasArg: true;
					argExpr: call:args:get(index: pi):value;
				});
			}, {
				while([Int is ai: 0], { !hasArg && ai < call:args:length() }, {
					local NamedArg is na: call:args:get(index: ai);
					if({ na:name == p:name }, {
						hasArg: true;
						argExpr: na:value;
					});
					ai++;
				});
			});
			if({ p:paramType:name == 'Function' }, {
				fnParams:set(key: p:name, value: argExpr);
			}, {
				local Expression is srcExpr: if({ hasArg }, { argExpr }, { p:defaultExpr });
				local String is val: b:lowerExpr(expr: srcExpr);
				local IrType is pty: b:irTypeForNode(t: p:paramType);
				local IrType is valTy: b:irTypeForSem(st: srcExpr:getSemType());
				val: b:castIfNeeded(val: val, fromTy: valTy, toTy: pty);
				local String is pSpec: if({ p:paramType:name != '' && p:paramType:name != 'Any' }, { p:paramType:name }, { srcExpr:getSemType():toKey() });
				bindNames:push(item: p:name);
				bindVals:push(item: val);
				bindTys:push(item: pty);
				bindArcs:push(item: b:isArcTypeNode(t: p:paramType));
				bindSpecs:push(item: pSpec);
			});
		});
	}

	Function of String is lowerStructuralLoopCall(IrBuilder is b, Expression is expr, CallData is call, Member is m){
		local Int is wantIdx: if({ call:overloadIndex >= 0 }, { call:overloadIndex }, { 0 });
		local String is clsName: b:resolveInlineTargetClass(call: call);
		local ClassInfo is targetCls: b:clsMap:get(key: clsName, default: ClassInfo:EMPTY);
		local Boolean is hasRecv: clsName != 'Loops' && clsName != 'Conditional' && !call:isBareCall;
		local String is mKey: "{{clsName}}:{{m:name}}#{{wantIdx}}";

		local String is recvVal: '';
		if({ hasRecv }, { recvVal: b:lowerExpr(expr: call:target); });

		local Boolean is allPos: true;
		while([Int is ai: 0], { allPos && ai < call:args:length() }, {
			if({ call:args:get(index: ai):name != '' }, { allPos: false; });
			ai++;
		});

		local Map of String to Expression is fnParams: Map();
		local [String] is bindNames: [];
		local [String] is bindVals: [];
		local [IrType] is bindTys: [];
		local [Boolean] is bindArcs: [];
		local [String] is bindSpecs: [];
		evalInlineLoopArgs(
			b: b, call: call, m: m, allPos: allPos, fnParams: fnParams,
			bindNames: bindNames, bindVals: bindVals, bindTys: bindTys, bindArcs: bindArcs, bindSpecs: bindSpecs
		);

		# 2. Snapshot caller's lexical scope and any outer inline-loop state.
		local InlineScopeSnapshot is prevCallerSnap: InlineScopeSnapshot:captureCaller(b: b);
		local InlineScopeSnapshot is callerSnap: InlineScopeSnapshot:captureActive(b: b);

		# 3. Install caller snapshot and a clean lexical scope for the callee body.
		callerSnap:restoreCaller(b: b);
		InlineScopeSnapshot:clearActiveScope(b: b);
		b:inlineFnParams: fnParams;
		b:inInlineLoopCallee: true;
		local Map of String to Boolean is calleeActive: Map();
		local Array of String is caKeys: callerSnap:activeMethods:keys();
		times(count: caKeys:length(), worker: local Function(Int is ki){
			calleeActive:set(key: caKeys:get(index: ki, default: ''), value: true);
		});
		calleeActive:set(key: mKey, value: true);
		b:inlineActiveMethods: calleeActive;

		# 4. Bind receiver (if any) and non-Function parameters into the callee's clean scope.
		if({ hasRecv }, {
			b:currentClass: clsName;
			b:currentClassInfo: targetCls;
		});
		b:pushScope();
		if({ hasRecv }, {
			local String is _stmp: b:nextTmp();
			local String is selfSlot: "%ilp_self_{{b:tmpCounter}}";
			b:bindLocal(name: ':', slot: selfSlot, ty: IrType:Ptr, isArc: false, specType: clsName, isBoxed: false);
			b:emit(inst: IrInst:Alloca(slot: selfSlot, ty: IrType:Ptr));
			b:emit(inst: IrInst:Store(slot: selfSlot, val: recvVal, ty: IrType:Ptr));
		});
		times(count: bindNames:length(), worker: local Function(Int is bi){
			local String is bn: bindNames:get(index: bi);
			local String is bv: bindVals:get(index: bi);
			local IrType is bty: bindTys:get(index: bi);
			local Boolean is barc: bindArcs:get(index: bi);
			local String is bspec: bindSpecs:get(index: bi);
			local String is _btmp: b:nextTmp();
			local String is slot: "%ilp_{{bn}}_{{b:tmpCounter}}";
			b:bindLocal(name: bn, slot: slot, ty: bty, isArc: barc, specType: bspec, isBoxed: false);
			b:emit(inst: IrInst:Alloca(slot: slot, ty: bty));
			b:emit(inst: IrInst:Store(slot: slot, val: bv, ty: bty));
		});

		# 5. Lower the callee's body with an inline return target so any `return`
		#    in the loop method exits the inlined loop rather than the caller.
		local IrType is retTy: b:irTypeForSem(st: expr:getSemType());
		local String is endLbl: b:nextLabel(prefix: 'iloop_end');
		local String is resSlot: '';
		if({ retTy != IrType:Void }, {
			local String is _rtmp: b:nextTmp();
			resSlot: "%iloop_res_{{b:tmpCounter}}";
			b:emit(inst: IrInst:Alloca(slot: resSlot, ty: retTy));
			b:emit(inst: IrInst:Store(slot: resSlot, val: b:emitDefaultVal(ty: retTy), ty: retTy));
		});
		local String is prevRetSlot: b:inlineReturnSlot;
		local String is prevRetEnd: b:inlineReturnEndLbl;
		local IrType is prevRetTy: b:inlineReturnTy;
		b:inlineReturnSlot: resSlot;
		b:inlineReturnEndLbl: endLbl;
		b:inlineReturnTy: retTy;

		b:lowerStmts(stmts: m:body);
		if({ !b:blkTerminated }, {
			b:terminate(inst: IrInst:Br(target: endLbl));
		});

		b:inlineReturnSlot: prevRetSlot;
		b:inlineReturnEndLbl: prevRetEnd;
		b:inlineReturnTy: prevRetTy;

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
		local String is outVal: '0';
		if({ retTy != IrType:Void }, {
			outVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: outVal, slot: resSlot, ty: retTy));
		});

		b:popScope();

		# 6. Restore caller's lexical scope and outer inline-loop state.
		callerSnap:restoreActive(b: b);
		prevCallerSnap:restoreCaller(b: b);

		return outVal;
	}

	## Expands an invocation of an inlined `Function` parameter (e.g. `worker(idx)`
	## or `action(list:get(index: idx))`) inside an inlined [Loops] body: evaluates
	## arguments in the callee's scope, then switches to the caller's lexical scope
	## to bind the closure's parameters and lower its body inline.
	Function of String is lowerInlineFnParamCall(IrBuilder is b, Expression is expr, CallData is call){
		# 1. Evaluate call arguments in the callee's scope.
		local [String] is argNames: [];
		local [String] is argVals: [];
		local [IrType] is argTys: [];
		local [String] is argSpecs: [];
		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is na: call:args:get(index: ai);
			local String is av: b:lowerExpr(expr: na:value);
			argNames:push(item: na:name);
			argVals:push(item: av);
			argTys:push(item: b:irTypeForSem(st: na:value:getSemType()));
			argSpecs:push(item: na:value:getSemType():toKey());
		});
		return lowerInlineFnParamWithRet(
			b: b, fnName: call:name,
			argNames: argNames, argVals: argVals, argTys: argTys, argSpecs: argSpecs,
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
		[String] is argSpecs,
		IrType is retTy,
		Boolean is isAnyRet
	){
		local Expression is fnExpr: b:inlineFnParams:get(key: fnName, default: Expression:Unknown);

		# 2. Save callee scope and switch to caller's lexical scope.
		local InlineScopeSnapshot is calleeSnap: InlineScopeSnapshot:captureActive(b: b);
		InlineScopeSnapshot:captureCaller(b: b):restoreActive(b: b);

		# 3. Bind the closure's parameters and lower its body in the caller's scope.
		local String is resVal: '0';
		match(on: fnExpr, when: [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				b:pushScope();
				local Map of String to Boolean is paramCaptured: b:computeCapturedParamNames(params: ps, stmts: bd);
				times(count: ps:length(), worker: local Function(Int is pi){
					local Parameter is p: ps:get(index: pi);
					local Int is matchIdx: -1;
					while([Int is aj: 0], { matchIdx < 0 && aj < argNames:length() }, {
						if({ argNames:get(index: aj) == p:name }, { matchIdx: aj; });
						aj++;
					});
					if({ matchIdx < 0 && pi < argVals:length() }, { matchIdx: pi; });
					if({ matchIdx >= 0 }, {
						local String is av: argVals:get(index: matchIdx);
						local IrType is aty: argTys:get(index: matchIdx);
						local String is aspec: argSpecs:get(index: matchIdx);
						local Boolean is hasDeclTy: p:paramType:name != '' && p:paramType:name != 'Any';
						local IrType is pty: if({ hasDeclTy }, { b:irTypeForNode(t: p:paramType) }, { aty });
						local String is pSpec: if({ hasDeclTy }, { p:paramType:name }, { aspec });
						local Boolean is pArc: if({ hasDeclTy }, { b:isArcTypeNode(t: p:paramType) }, { pty == IrType:Ptr });
						local Boolean is pBoxed: paramCaptured:has(key: p:name);
						local String is boundVal: b:castIfNeeded(val: av, fromTy: aty, toTy: pty);
						local String is _ptmp: b:nextTmp();
						local String is slot: "%lidx_{{p:name}}_{{b:tmpCounter}}";
						b:bindLocal(name: p:name, slot: slot, ty: pty, isArc: pArc, specType: pSpec, isBoxed: pBoxed);
						if({ pBoxed }, {
							b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
							local String is boxPtr: b:emitNewBox(initVal: boundVal, ty: pty, isArc: pArc);
							b:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
						}, {
							b:emit(inst: IrInst:Alloca(slot: slot, ty: pty));
							b:emit(inst: IrInst:Store(slot: slot, val: boundVal, ty: pty));
						});
					});
				});

				local IrType is effRetTy: retTy;
				if({ isAnyRet && (rt:name == '' || rt:name == 'Void') }, {
					effRetTy: IrType:Void;
				});
				local String is fnEndLbl: b:nextLabel(prefix: 'inlfn_end');
				local String is prevRetSlot: b:inlineReturnSlot;
				local String is prevRetEnd: b:inlineReturnEndLbl;
				local IrType is prevRetTy: b:inlineReturnTy;
				if({ effRetTy != IrType:Void }, {
					local String is _ftmp: b:nextTmp();
					local String is fnResSlot: "%inlfn_res_{{b:tmpCounter}}";
					b:emit(inst: IrInst:Alloca(slot: fnResSlot, ty: effRetTy));
					b:emit(inst: IrInst:Store(slot: fnResSlot, val: b:emitDefaultVal(ty: effRetTy), ty: effRetTy));
					b:inlineReturnSlot: fnResSlot;
					b:inlineReturnEndLbl: fnEndLbl;
					b:inlineReturnTy: effRetTy;
					local String is yielded: lowerInlineAnonBodyVal(b: b, bd: bd, expectedTy: effRetTy);
					if({ !b:blkTerminated }, {
						if({ yielded != '' }, {
							b:emit(inst: IrInst:Store(slot: fnResSlot, val: yielded, ty: effRetTy));
						});
						b:terminate(inst: IrInst:Br(target: fnEndLbl));
					});
					b:inlineReturnSlot: prevRetSlot;
					b:inlineReturnEndLbl: prevRetEnd;
					b:inlineReturnTy: prevRetTy;
					local IrBlock is fnEndBlk: b:curFn:addBlock(label: fnEndLbl);
					b:switchBlock(blk: fnEndBlk);
					resVal: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: resVal, slot: fnResSlot, ty: effRetTy));
				}, {
					b:inlineReturnSlot: '';
					b:inlineReturnEndLbl: fnEndLbl;
					b:inlineReturnTy: IrType:Void;
					b:lowerStmts(stmts: bd);
					if({ !b:blkTerminated }, {
						b:terminate(inst: IrInst:Br(target: fnEndLbl));
					});
					b:inlineReturnSlot: prevRetSlot;
					b:inlineReturnEndLbl: prevRetEnd;
					b:inlineReturnTy: prevRetTy;
					local IrBlock is fnEndBlk: b:curFn:addBlock(label: fnEndLbl);
					b:switchBlock(blk: fnEndBlk);
					if({ retTy == IrType:Ptr }, { resVal: 'null'; });
				});
				b:popScope();
			}
		], default: {});

		# 4. Restore callee scope.
		calleeSnap:restoreActive(b: b);

		return resVal;
	}
}
