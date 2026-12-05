#! Package base:compiler:llvm
#! Lowers match(on: ..., when: [...], default: ...) expressions to Spec IR.

Class of CallLowerer is MatchCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	replace [[String]] is using: [
		['base', 'compiler', 'llvm', CallLowerer],
		['base', 'compiler', 'llvm', IrBuilder],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'ast', Statement],
		['base', 'compiler', 'ast', Parameter],
		['base', 'compiler', 'ast', SemType],
		['base', 'compiler', 'ast', Type],
		['base', 'compiler', 'ast', CallData],
		['base', 'compiler', 'ast', NamedArg],
		['base', 'compiler', 'ir', IrType],
		['base', 'compiler', 'ir', IrInst],
		['base', 'compiler', 'ir', IrBlock],
		['base', 'compiler', 'ir', IrStruct],
		['base', 'struct', Array],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'MatchCallLowerer';
	}

	replace Function of Int is order(){
		return 15;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		if({ call:name != 'match' }, { return false; });
		local Boolean is isMapLit: false;
		times(count: call:args:length(), worker: local Function(Int is i){
			local NamedArg is na: call:args:get(index: i);
			if({ na:name == 'when' || (na:name == '' && i == 1) }, {
				match(on: na:value, when: [
					Expression:MapLit: local Function([Expression] is _ks, [Expression] is _vs){
						isMapLit: true;
					}
				], default: {});
			});
		});
		return isMapLit;
	}

	local Function of Boolean is isElseKey(Expression is key){
		return match(on: key, when: [
			Expression:Ident: local Function of Boolean(String is nm){ return nm == 'else'; }
		], default: { return false; });
	}

	local Function of Boolean is storeLastStmt(IrBuilder is b, Statement is st, String is resSlot, IrType is resTy){
		local Boolean is stored: false;
		match(on: st, when: [
			Statement:Return: local Function(Expression is re, Boolean is hr){
				if({ hr }, {
					local String is rv: b:lowerExpr(expr: re);
					b:emit(inst: IrInst:Store(slot: resSlot, val: rv, ty: resTy));
				});
				stored: true;
			},
			Statement:Expr: local Function(Expression is es){
				local String is ev: b:lowerExpr(expr: es);
				b:emit(inst: IrInst:Store(slot: resSlot, val: ev, ty: resTy));
				stored: true;
			}
		], default: {});
		return stored;
	}

	local Function is lowerArmBody(IrBuilder is b, Expression is armExpr, String is resSlot, IrType is resTy, Boolean is hasResult, String is endLbl){
		local String is prevRetSlot: b:inlineReturnSlot;
		local String is prevRetEnd: b:inlineReturnEndLbl;
		local IrType is prevRetTy: b:inlineReturnTy;
		if({ hasResult }, {
			b:inlineReturnSlot: resSlot;
			b:inlineReturnEndLbl: endLbl;
			b:inlineReturnTy: resTy;
		});
		local Boolean is handledAnon: false;
		match(on: armExpr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				handledAnon: true;
				local Int is i: 0;
				while({ i < bd:length() && !b:blkTerminated }, {
					local Statement is st: bd:get(index: i);
					local Boolean is isLast: i == (bd:length() - 1);
					if({ hasResult && isLast }, {
						if({ !:storeLastStmt(b: b, st: st, resSlot: resSlot, resTy: resTy) }, {
							b:lowerStmts(stmts: [st]);
						});
					}, {
						b:lowerStmts(stmts: [st]);
					});
					i++;
				});
			}
		], default: {});
		if({ !handledAnon }, {
			local String is v: b:lowerExpr(expr: armExpr);
			if({ hasResult }, {
				b:emit(inst: IrInst:Store(slot: resSlot, val: v, ty: resTy));
			});
		});
		b:inlineReturnSlot: prevRetSlot;
		b:inlineReturnEndLbl: prevRetEnd;
		b:inlineReturnTy: prevRetTy;
		if({ !b:blkTerminated }, {
			b:terminate(inst: IrInst:Br(target: endLbl));
		});
	}

	local Function of String is emitKeyMatchCond(IrBuilder is b, Expression is onExpr, String is subjVal, IrType is subjTy, Expression is k){
		local Boolean is isArrKey: false;
		local [Expression] is arrItems: [];
		match(on: k, when: [
			Expression:ArrayLit: local Function([Expression] is items){
				isArrKey: true;
				arrItems: items;
			}
		], default: {});
		if({ isArrKey }, {
			if({ arrItems:length() == 0 }, {
				local String is fTmp: b:nextTmp();
				b:emit(inst: IrInst:ConstBool(dst: fTmp, value: false));
				return fTmp;
			});
			local String is accCond: :emitKeyMatchCond(b: b, onExpr: onExpr, subjVal: subjVal, subjTy: subjTy, k: arrItems:get(index: 0));
			range(start: 1, end: arrItems:length(), worker: local Function(Int is ai){
				local String is nxtCond: :emitKeyMatchCond(b: b, onExpr: onExpr, subjVal: subjVal, subjTy: subjTy, k: arrItems:get(index: ai));
				local String is orTmp: b:nextTmp();
				b:emit(inst: IrInst:BinOp(dst: orTmp, op: '||', lhs: accCond, rhs: nxtCond, ty: IrType:I1));
				accCond: orTmp;
			});
			return accCond;
		});

		local String is variantStruct: '';
		match(on: k, when: [
			Expression:Path: local Function([String] is segs){
				local String is joined: '';
				times(count: segs:length(), worker: local Function(Int is si){
					if({ si > 0 }, { joined: joined . '_'; });
					joined: joined . segs:get(index: si);
				});
				if({ joined != '' && b:mod:findStruct(name: joined):name != '' }, {
					variantStruct: joined;
				});
				# Generic enums: the key names the TEMPLATE's variant
				# ('Box2:Full') while the subject is a spec instantiation
				# ('Box2__Float'). Resolve the variant struct through the
				# subject's spec class so dispatch and payload binding hit
				# the concrete layout.
				local String is onKey: onExpr:getSemType():toKey();
				if({ segs:length() >= 2 && b:specBaseMap:has(key: onKey) }, {
					local String is alt: onKey . '_' . segs:get(index: segs:length() - 1);
					if({ b:mod:findStruct(name: alt):name != '' }, {
						variantStruct: alt;
					});
				});
			}
		], default: {});
		if({ variantStruct != '' }, {
			local String is vSlot: b:nextTmp();
			b:emit(inst: IrInst:Alloca(slot: vSlot, ty: IrType:I1));
			local String is falseConst: b:nextTmp();
			b:emit(inst: IrInst:ConstBool(dst: falseConst, value: false));
			b:emit(inst: IrInst:Store(slot: vSlot, val: falseConst, ty: IrType:I1));
			local String is nonNull: b:nextTmp();
			b:emit(inst: IrInst:Cmp(dst: nonNull, op: '!=', lhs: subjVal, rhs: 'null', ty: IrType:Ptr));
			local String is chkLbl: b:nextLabel(prefix: 'var_chk');
			local String is doneLbl: b:nextLabel(prefix: 'var_done');
			b:terminate(inst: IrInst:CondBr(cond: nonNull, thenLabel: chkLbl, elseLabel: doneLbl));
			local IrBlock is chkBlk: b:curFn:addBlock(label: chkLbl);
			b:switchBlock(blk: chkBlk);
			local String is tnAddr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: tnAddr, objPtr: subjVal, structName: variantStruct, fieldIndex: 0));
			local String is tnVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: tnVal, slot: tnAddr, ty: IrType:Ptr));
			local String is expTn: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: expTn, globalName: '.typename.' . variantStruct));
			local String is vCond: b:nextTmp();
			b:emit(inst: IrInst:Cmp(dst: vCond, op: '==', lhs: tnVal, rhs: expTn, ty: IrType:Ptr));
			b:emit(inst: IrInst:Store(slot: vSlot, val: vCond, ty: IrType:I1));
			b:terminate(inst: IrInst:Br(target: doneLbl));
			local IrBlock is doneBlk: b:curFn:addBlock(label: doneLbl);
			b:switchBlock(blk: doneBlk);
			local String is resCond: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: resCond, slot: vSlot, ty: IrType:I1));
			return resCond;
		});

		local String is kVal: '';
		local Boolean is resolvedEnumIdent: false;
		local String is subjStruct: b:cStructName(qname: onExpr:getSemType():baseName());
		match(on: k, when: [
			Expression:Ident: local Function(String is kn){
				if({ !b:localSlots:has(key: kn) && subjStruct != '' && b:heldFields:has(key: subjStruct . ':' . kn) }, {
					kVal: b:nextTmp();
					b:emit(inst: IrInst:IrCall(dst: kVal, hasDst: true, retType: IrType:Ptr, callee: subjStruct . '_' . kn . '__ensure', argTypes: [], args: []));
					b:emitClaimPool(val: kVal);
					resolvedEnumIdent: true;
				});
			}
		], default: {});
		if({ !resolvedEnumIdent }, {
			kVal: b:lowerExpr(expr: k);
		});
		local String is condVal: b:nextTmp();
		if({ subjTy == IrType:Ptr && (onExpr:getSemType():isStringLike() || k:getSemType():isStringLike()) }, {
			b:emit(inst: IrInst:IrCall(dst: condVal, hasDst: true, retType: IrType:I1, callee: 'Str_stringEquals', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: ['null', subjVal, kVal]));
		}, {
			if({ subjTy == IrType:Ptr && kVal == '0' }, {
				b:addError(msg: 'Invalid zero/void match key compared against pointer subject.');
				kVal: 'null';
			});
			b:emit(inst: IrInst:Cmp(dst: condVal, op: '==', lhs: subjVal, rhs: kVal, ty: subjTy));
		});
		return condVal;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		local Boolean is hasOn: false;
		local Expression is onExpr: Expression:Unknown;
		local Boolean is hasWhen: false;
		local Expression is whenExpr: Expression:Unknown;
		local Boolean is hasElse: false;
		local Expression is elseExpr: Expression:Unknown;

		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is na: call:args:get(index: ai);
			if({ na:name == 'on' }, { hasOn: true; onExpr: na:value; });
			if({ na:name == 'when' }, { hasWhen: true; whenExpr: na:value; });
			if({ na:name == 'default' }, { hasElse: true; elseExpr: na:value; });
		});

		local IrType is resTy: b:irTypeForSem(st: expr:getSemType());
		local Boolean is hasResult: resTy != IrType:Void;
		local String is resSlot: '';
		if({ hasResult }, {
			resSlot: '%match_res_' . (b:nextTmp());
			resSlot: '%match_res_' . (b:tmpCounter as String);
			b:emit(inst: IrInst:Alloca(slot: resSlot, ty: resTy));
			local String is initDef: b:emitDefaultVal(ty: resTy);
			b:emit(inst: IrInst:Store(slot: resSlot, val: initDef, ty: resTy));
		});

		local String is subjVal: '0';
		local IrType is subjTy: IrType:I64;
		if({ hasOn }, {
			subjVal: b:lowerExpr(expr: onExpr);
			subjTy: b:irTypeForSem(st: onExpr:getSemType());
			if({ subjTy == IrType:Void }, { subjTy: IrType:I64; });
		});

		local String is endLbl: b:nextLabel(prefix: 'match_end');
		local [Expression] is keys: [];
		local [Expression] is vals: [];
		if({ hasWhen }, {
			match(on: whenExpr, when: [
				Expression:MapLit: local Function([Expression] is ks, [Expression] is vs){
					keys: ks;
					vals: vs;
				}
			], default: {});
		});

		if({ hasOn && onExpr:getSemType():isUnion() }, {
			b:ensureSpecUnionStruct();
			local [SemType] is uMems: onExpr:getSemType():unionMembers();
			local String is tagSlot: b:nextTmp();
			b:emit(inst: IrInst:Alloca(slot: tagSlot, ty: IrType:I64));
			local String is negOne: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: negOne, value: -1));
			b:emit(inst: IrInst:Store(slot: tagSlot, val: negOne, ty: IrType:I64));
			local String is nonNullU: b:nextTmp();
			b:emit(inst: IrInst:Cmp(dst: nonNullU, op: '!=', lhs: subjVal, rhs: 'null', ty: IrType:Ptr));
			local String is ldTagLbl: b:nextLabel(prefix: 'utag_ld');
			local String is gotTagLbl: b:nextLabel(prefix: 'utag_done');
			b:terminate(inst: IrInst:CondBr(cond: nonNullU, thenLabel: ldTagLbl, elseLabel: gotTagLbl));
			local IrBlock is ldTagBlk: b:curFn:addBlock(label: ldTagLbl);
			b:switchBlock(blk: ldTagBlk);
			local String is tagPtrU: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: tagPtrU, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 2));
			local String is loadedTag: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: loadedTag, slot: tagPtrU, ty: IrType:I64));
			b:emit(inst: IrInst:Store(slot: tagSlot, val: loadedTag, ty: IrType:I64));
			b:terminate(inst: IrInst:Br(target: gotTagLbl));
			local IrBlock is gotTagBlk: b:curFn:addBlock(label: gotTagLbl);
			b:switchBlock(blk: gotTagBlk);
			local String is uTagVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: uTagVal, slot: tagSlot, ty: IrType:I64));

			times(count: keys:length(), worker: local Function(Int is ki){
				local Expression is k: keys:get(index: ki);
				local Expression is v: vals:get(index: ki);
				if({ :isElseKey(key: k) }, {
					hasElse: true;
					elseExpr: v;
				}, {
					local String is keyTypeName: match(on: k, when: [
						Expression:Ident: local Function of String(String is kn){ return kn; },
						Expression:Path: local Function of String([String] is segs){
							local String is joined: '';
							times(count: segs:length(), worker: local Function(Int is si){
								if({ si > 0 }, { joined: joined . ':'; });
								joined: joined . segs:get(index: si);
							});
							return joined;
						},
						else: { '' }
					]);
					local Int is uIdx: -1;
					local SemType is memSem: SemType:Empty;
					local Int is mi: 0;
					while({ uIdx < 0 && mi < uMems:length() }, {
						local SemType is cm: uMems:get(index: mi);
						if({ cm:baseName() == keyTypeName || cm:toKey() == keyTypeName || cm:leafName() == keyTypeName || cm:leafName():startsWith(prefix: keyTypeName . '__') }, {
							uIdx: mi;
							memSem: cm;
						});
						mi++;
					});
					local String is expTag: b:nextTmp();
					b:emit(inst: IrInst:ConstInt(dst: expTag, value: uIdx));
					local String is condVal: b:nextTmp();
					b:emit(inst: IrInst:Cmp(dst: condVal, op: '==', lhs: uTagVal, rhs: expTag, ty: IrType:I64));
					local String is armLbl: b:nextLabel(prefix: 'umatch_arm');
					local String is nextLbl: b:nextLabel(prefix: 'umatch_next');
					b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: armLbl, elseLabel: nextLbl));

					local IrBlock is armBlk: b:curFn:addBlock(label: armLbl);
					b:switchBlock(blk: armBlk);
					b:pushScope();
					if({ uIdx >= 0 }, {
						match(on: v, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is _bd){
								if({ ps:length() >= 1 }, {
									local Parameter is p: ps:get(index: 0);
									local IrType is pty: b:irTypeForSem(st: memSem);
									if({ pty == IrType:Void }, { pty: IrType:Ptr; });
									local String is pVal: '';
									if({ pty == IrType:Ptr }, {
										local String is fPtr: b:nextTmp();
										b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 5));
										pVal: b:nextTmp();
										b:emit(inst: IrInst:Load(dst: pVal, slot: fPtr, ty: IrType:Ptr));
									}, {
										if({ pty == IrType:F64 || pty == IrType:F32 }, {
											local String is fPtr: b:nextTmp();
											b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 4));
											local String is rawF: b:nextTmp();
											b:emit(inst: IrInst:Load(dst: rawF, slot: fPtr, ty: IrType:F64));
											pVal: b:castIfNeeded(val: rawF, fromTy: IrType:F64, toTy: pty);
										}, {
											local String is fPtr: b:nextTmp();
											b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 3));
											local String is rawI: b:nextTmp();
											b:emit(inst: IrInst:Load(dst: rawI, slot: fPtr, ty: IrType:I64));
											pVal: b:castIfNeeded(val: rawI, fromTy: IrType:I64, toTy: pty);
										});
									});
									local String is pSlot: '%arm_' . p:name . '_' . (b:nextTmp());
									pSlot: '%arm_' . p:name . '_' . (b:tmpCounter as String);
									local Boolean is pIsArc: b:isArcTypeSem(st: memSem);
									local Boolean is pBoxed: b:capturedNames:has(key: p:name);
									local String is pSpecTy: if({ p:paramType:name != '' }, { p:paramType:name }, { memSem:baseName() });
									b:bindLocal(name: p:name, slot: pSlot, ty: pty, isArc: pIsArc, specType: pSpecTy, isBoxed: pBoxed);
									if({ pBoxed }, {
										b:emit(inst: IrInst:Alloca(slot: pSlot, ty: IrType:Ptr));
										local String is boxPtr: b:emitNewBox(initVal: pVal, ty: pty, isArc: pIsArc);
										b:emit(inst: IrInst:Store(slot: pSlot, val: boxPtr, ty: IrType:Ptr));
									}, {
										b:emit(inst: IrInst:Alloca(slot: pSlot, ty: pty));
										b:emit(inst: IrInst:Store(slot: pSlot, val: pVal, ty: pty));
									});
								});
							}
						], default: {});
					});
					:lowerArmBody(b: b, armExpr: v, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
					b:popScope();

					local IrBlock is nextBlk: b:curFn:addBlock(label: nextLbl);
					b:switchBlock(blk: nextBlk);
				});
			});

			if({ hasElse }, {
				b:pushScope();
				:lowerArmBody(b: b, armExpr: elseExpr, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
				b:popScope();
			}, {
				if({ !b:blkTerminated }, {
					b:terminate(inst: IrInst:Br(target: endLbl));
				});
			});

			local IrBlock is endBlkU: b:curFn:addBlock(label: endLbl);
			b:switchBlock(blk: endBlkU);
			if({ hasResult }, {
				local String is outValU: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: outValU, slot: resSlot, ty: resTy));
				return outValU;
			});
			return '0';
		});

		times(count: keys:length(), worker: local Function(Int is ki){
			local Expression is k: keys:get(index: ki);
			local Expression is v: vals:get(index: ki);
			if({ :isElseKey(key: k) }, {
				hasElse: true;
				elseExpr: v;
			}, {
				local String is condVal: '0';
				local String is variantStruct: '';
				if({ hasOn }, {
					match(on: k, when: [
						Expression:Path: local Function([String] is segs){
							local String is joined: '';
							times(count: segs:length(), worker: local Function(Int is si){
								if({ si > 0 }, { joined: joined . '_'; });
								joined: joined . segs:get(index: si);
							});
							if({ joined != '' && b:mod:findStruct(name: joined):name != '' }, {
								variantStruct: joined;
							});
						}
					], default: {});
					condVal: :emitKeyMatchCond(b: b, onExpr: onExpr, subjVal: subjVal, subjTy: subjTy, k: k);
				}, {
					local Boolean is unwrapped: false;
					match(on: k, when: [
						Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is kbd){
							unwrapped: true;
							b:pushScope();
							if({ kbd:length() > 0 }, {
								local Int is kbi: 0;
								while({ kbi < (kbd:length() - 1) && !b:blkTerminated }, {
									b:lowerStmt(stmt: kbd:get(index: kbi));
									kbi++;
								});
								if({ !b:blkTerminated }, {
									local Statement is ks: kbd:get(index: kbd:length() - 1);
									match(on: ks, when: [
										Statement:Return: local Function(Expression is re, Boolean is hr){
											if({ hr }, { condVal: b:lowerExpr(expr: re); });
										},
										Statement:Expr: local Function(Expression is es){
											condVal: b:lowerExpr(expr: es);
										}
									], default: {});
								});
							});
							b:popScope();
						}
					], default: {});
					if({ !unwrapped }, {
						condVal: b:lowerExpr(expr: k);
					});
				});
				local String is armLbl: b:nextLabel(prefix: 'match_arm');
				local String is nextLbl: b:nextLabel(prefix: 'match_next');
				b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: armLbl, elseLabel: nextLbl));

				local IrBlock is armBlk: b:curFn:addBlock(label: armLbl);
				b:switchBlock(blk: armBlk);
				b:pushScope();
				if({ variantStruct != '' }, {
					local IrStruct is vst: b:mod:findStruct(name: variantStruct);
					match(on: v, when: [
						Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is _bd){
							times(count: ps:length(), worker: local Function(Int is pi){
								local Parameter is p: ps:get(index: pi);
								local IrType is pty: b:irTypeFor(specType: p:paramType:name);
								if({ pty == IrType:Void }, { pty: IrType:Ptr; });
								local Int is fidx: vst:fieldIndex(name: p:name);
								if({ fidx < 0 }, {
									fidx: vst:fieldNames:length() - ps:length() + pi;
								});
								local String is fPtr: b:nextTmp();
								b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: variantStruct, fieldIndex: fidx));
								local String is pVal: b:nextTmp();
								b:emit(inst: IrInst:Load(dst: pVal, slot: fPtr, ty: pty));
								local String is pSlot: '%arm_' . p:name . '_' . (b:nextTmp());
								pSlot: '%arm_' . p:name . '_' . (b:tmpCounter as String);
								local Boolean is pIsArc: b:isArcTypeNode(t: p:paramType);
								local Boolean is pBoxed: b:capturedNames:has(key: p:name);
								b:bindLocal(name: p:name, slot: pSlot, ty: pty, isArc: pIsArc, specType: p:paramType:name, isBoxed: pBoxed);
								if({ pBoxed }, {
									b:emit(inst: IrInst:Alloca(slot: pSlot, ty: IrType:Ptr));
									local String is boxPtr: b:emitNewBox(initVal: pVal, ty: pty, isArc: pIsArc);
									b:emit(inst: IrInst:Store(slot: pSlot, val: boxPtr, ty: IrType:Ptr));
								}, {
									b:emit(inst: IrInst:Alloca(slot: pSlot, ty: pty));
									b:emit(inst: IrInst:Store(slot: pSlot, val: pVal, ty: pty));
								});
							});
						}
					], default: {});
				});
				:lowerArmBody(b: b, armExpr: v, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
				b:popScope();

				local IrBlock is nextBlk: b:curFn:addBlock(label: nextLbl);
				b:switchBlock(blk: nextBlk);
			});
		});

		if({ hasElse }, {
			b:pushScope();
			:lowerArmBody(b: b, armExpr: elseExpr, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
			b:popScope();
		}, {
			if({ !b:blkTerminated }, {
				b:terminate(inst: IrInst:Br(target: endLbl));
			});
		});

		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
		if({ hasResult }, {
			local String is outVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: outVal, slot: resSlot, ty: resTy));
			return outVal;
		});
		return '0';
	}
}
