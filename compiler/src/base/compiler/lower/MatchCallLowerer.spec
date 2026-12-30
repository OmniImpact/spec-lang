#! Package base:compiler:lower
#! Lowers match(on: ..., when: [...], default: ...) expressions to Spec IR.

Class of CallLowerer is MatchCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [CallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [Expression, Statement, Parameter, SemType, Type, CallData, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrStruct]],
		['base', 'struct', Array]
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
		if { call:name != 'match' } then { return false; }
		local Boolean is isMapLit: false;
		times call:args:length() { (Int is i)
			local NamedArg is na: call:args:get(index: i);
			if { na:name == 'when' || (na:name == '' && ((call:args:length() == 1 && i == 0) || (call:args:length() >= 2 && i == 1))) } then {
				match na:value when [
					Expression:MapLit: local Function([Expression] is _ks, [Expression] is _vs){
						isMapLit: true;
					}
				] default {}
			}
		}
		return isMapLit;
	}

	local Function of Boolean is isElseKey(Expression is key){
		return match(on: key, when: [
			Expression:Ident: local Function of Boolean(String is nm){ return nm == 'else'; }
		], default: { return false; });
	}

	local Function of Boolean is storeLastStmt(IrBuilder is b, Statement is st, String is resSlot, IrType is resTy){
		local Boolean is stored: false;
		match st when [
			Statement:Return: local Function(Expression is re, Boolean is hr){
				if { hr } then {
					local String is rv: b:lowerExpr(expr: re);
					b:emit(inst: IrInst:Store(slot: resSlot, val: rv, ty: resTy));
				}
				stored: true;
			},
			Statement:Expr: local Function(Expression is es){
				local String is ev: b:lowerExpr(expr: es);
				b:emit(inst: IrInst:Store(slot: resSlot, val: ev, ty: resTy));
				stored: true;
			}
		] default {}
		return stored;
	}

	local Function is lowerArmBody(IrBuilder is b, Expression is armExpr, String is resSlot, IrType is resTy, Boolean is hasResult, String is endLbl){
		local String is prevRetSlot: b:inlineReturnSlot;
		local String is prevRetEnd: b:inlineReturnEndLbl;
		local IrType is prevRetTy: b:inlineReturnTy;
		if { hasResult } then {
			b:inlineReturnSlot: resSlot;
			b:inlineReturnEndLbl: endLbl;
			b:inlineReturnTy: resTy;
		}
		local Boolean is handledAnon: false;
		match armExpr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				handledAnon: true;
				local Int is i: 0;
				while { i < bd:length() && !b:blkTerminated } {
					local Statement is st: bd:get(index: i);
					local Boolean is isLast: i == (bd:length() - 1);
					if { hasResult && isLast } then {
						if { !storeLastStmt(b: b, st: st, resSlot: resSlot, resTy: resTy) } then {
							b:lowerStmts(stmts: [st]);
						}
					} else {
						b:lowerStmts(stmts: [st]);
					}
					i++;
				}
			}
		] default {}
		if { !handledAnon } then {
			local String is v: b:lowerExpr(expr: armExpr);
			if { hasResult } then {
				b:emit(inst: IrInst:Store(slot: resSlot, val: v, ty: resTy));
			}
		}
		b:inlineReturnSlot: prevRetSlot;
		b:inlineReturnEndLbl: prevRetEnd;
		b:inlineReturnTy: prevRetTy;
		if { !b:blkTerminated } then {
			b:terminate(inst: IrInst:Br(target: endLbl));
		}
	}

	local Function of String is emitKeyMatchCond(IrBuilder is b, Expression is onExpr, String is subjVal, IrType is subjTy, Expression is k){
		local Boolean is isArrKey: false;
		local [Expression] is arrItems: [];
		match k when [
			Expression:ArrayLit: local Function([Expression] is items){
				isArrKey: true;
				arrItems: items;
			}
		] default {}
		if { isArrKey } then {
			if { arrItems:length() == 0 } then {
				local String is fTmp: b:nextTmp();
				b:emit(inst: IrInst:ConstBool(dst: fTmp, value: false));
				return fTmp;
			}
			local String is accCond: emitKeyMatchCond(b: b, onExpr: onExpr, subjVal: subjVal, subjTy: subjTy, k: arrItems:get(index: 0));
			range 1 arrItems:length() { (Int is ai)
				local String is nxtCond: emitKeyMatchCond(b: b, onExpr: onExpr, subjVal: subjVal, subjTy: subjTy, k: arrItems:get(index: ai));
				local String is orTmp: b:nextTmp();
				b:emit(inst: IrInst:BinOp(dst: orTmp, op: '||', lhs: accCond, rhs: nxtCond, ty: IrType:I1));
				accCond: orTmp;
			}
			return accCond;
		}

		local String is variantStruct: '';
		match k when [
			Expression:Path: local Function([String] is segs){
				local String is joined: Array(segs):join(separator: '_');
				if { joined != '' && b:mod:findStruct(name: joined):name != '' } then {
					variantStruct: joined;
				}
				local String is onKey: onExpr:getSemType():toKey();
				if { segs:length() >= 2 && b:specBaseMap:has(key: onKey) } then {
					local String is alt: "{{onKey}}_{{segs:get(index: segs:length() - 1)}}";
					if { b:mod:findStruct(name: alt):name != '' } then {
						variantStruct: alt;
					}
				}
			}
		] default {}
		if { variantStruct != '' } then {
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
		}

		local String is kVal: '';
		local Boolean is resolvedEnumIdent: false;
		local String is subjStruct: b:cStructName(qname: onExpr:getSemType():baseName());
		match k when [
			Expression:Ident: local Function(String is kn){
				if { !b:localSlots:has(key: kn) && subjStruct != '' && b:heldFields:has(key: subjStruct . ':' . kn) } then {
					kVal: b:nextTmp();
					b:emit(inst: IrInst:IrCall(
						dst: kVal,
						hasDst: true,
						retType: IrType:Ptr,
						callee: "{{subjStruct}}_{{kn}}__ensure",
						argTypes: [],
						args: []
					));
					b:emitClaimPool(val: kVal);
					resolvedEnumIdent: true;
				}
			}
		] default {}
		if { !resolvedEnumIdent } then {
			kVal: b:lowerExpr(expr: k);
		}
		local String is condVal: b:nextTmp();
		local String is eqCallee: if({ subjTy == IrType:Ptr }, {
			local String is ec: b:resolveCoreContractCallee(st: onExpr:getSemType(), ifaceName: 'Equatable', methodName: 'isEqual');
			if({ ec != '' }, { ec }, { b:resolveCoreContractCallee(st: k:getSemType(), ifaceName: 'Equatable', methodName: 'isEqual') })
		}, { '' });
		if { eqCallee != '' } then {
			return b:emitEquatableCompare(callee: eqCallee, l: subjVal, r: kVal, dst: condVal, invert: false);
		} else {
			if { subjTy == IrType:Ptr && kVal == '0' } then {
				b:addError(msg: 'Invalid zero/void match key compared against pointer subject.');
				kVal: 'null';
			}
			b:emit(inst: IrInst:Cmp(dst: condVal, op: '==', lhs: subjVal, rhs: kVal, ty: subjTy));
		}
		return condVal;
	}

	local Function is bindUnionArmParam(IrBuilder is b, String is subjVal, SemType is memSem, Expression is v){
		match v when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is _bd){
				if { ps:length() < 1 } then { return; }
				local Parameter is p: ps:get(index: 0);
				local IrType is pty: b:irTypeForSem(st: memSem);
				if { pty == IrType:Void } then { pty: IrType:Ptr; }
				local String is pVal: '';
				if { pty == IrType:Ptr } then {
					local String is fPtr: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 5));
					pVal: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: pVal, slot: fPtr, ty: IrType:Ptr));
				} else {
					if { pty == IrType:F64 || pty == IrType:F32 } then {
						local String is fPtr: b:nextTmp();
						b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 4));
						local String is rawF: b:nextTmp();
						b:emit(inst: IrInst:Load(dst: rawF, slot: fPtr, ty: IrType:F64));
						pVal: b:castIfNeeded(val: rawF, fromTy: IrType:F64, toTy: pty);
					} else {
						local String is fPtr: b:nextTmp();
						b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 3));
						local String is rawI: b:nextTmp();
						b:emit(inst: IrInst:Load(dst: rawI, slot: fPtr, ty: IrType:I64));
						pVal: b:castIfNeeded(val: rawI, fromTy: IrType:I64, toTy: pty);
					}
				}
				b:nextTmp();
				local String is pSlot: "%arm_{{p:name}}_{{b:tmpCounter}}";
				local Boolean is pIsArc: b:isArcTypeSem(st: memSem);
				local Boolean is pBoxed: b:shouldBoxLocal(name: p:name, isArc: pIsArc);
				local SemType is pSemTy: if({ p:paramType:name != '' }, { SemTypes:fromAstType(t: p:paramType) }, { memSem });
				b:bindLocal(name: p:name, slot: pSlot, ty: pty, isArc: pIsArc, semType: pSemTy, isBoxed: pBoxed);
				if { pBoxed } then {
					b:emit(inst: IrInst:Alloca(slot: pSlot, ty: IrType:Ptr));
					local String is boxPtr: b:emitNewBox(initVal: pVal, ty: pty, isArc: pIsArc);
					b:emit(inst: IrInst:Store(slot: pSlot, val: boxPtr, ty: IrType:Ptr));
				} else {
					b:emit(inst: IrInst:Alloca(slot: pSlot, ty: pty));
					b:emit(inst: IrInst:Store(slot: pSlot, val: pVal, ty: pty));
				}
			}
		] default {}
	}

	local Function of String is lowerUnionMatch(
		IrBuilder is b,
		Expression is onExpr,
		String is subjVal,
		[Expression] is keys,
		[Expression] is vals,
		Boolean is hasElseIn,
		Expression is elseExprIn,
		String is resSlot,
		IrType is resTy,
		Boolean is hasResult,
		String is endLbl
	){
		local Boolean is hasElse: hasElseIn;
		local Expression is elseExpr: elseExprIn;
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
		b:switchBlock(blk: b:curFn:addBlock(label: ldTagLbl));
		local String is tagPtrU: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: tagPtrU, objPtr: subjVal, structName: 'SpecUnion', fieldIndex: 2));
		local String is loadedTag: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: loadedTag, slot: tagPtrU, ty: IrType:I64));
		b:emit(inst: IrInst:Store(slot: tagSlot, val: loadedTag, ty: IrType:I64));
		b:terminate(inst: IrInst:Br(target: gotTagLbl));
		b:switchBlock(blk: b:curFn:addBlock(label: gotTagLbl));
		local String is uTagVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: uTagVal, slot: tagSlot, ty: IrType:I64));

		times keys:length() { (Int is ki)
			local Expression is k: keys:get(index: ki);
			local Expression is v: vals:get(index: ki);
			if { isElseKey(key: k) } then {
				hasElse: true;
				elseExpr: v;
			} else {
				local String is keyTypeName: match(on: k, when: [
					Expression:Ident: local Function of String(String is kn){ return kn; },
					Expression:Path: local Function of String([String] is segs){ return Array(segs):join(separator: ':'); },
					else: { '' }
				]);
				local Int is uIdx: -1;
				local SemType is memSem: SemType:Empty;
				local Int is mi: 0;
				while { uIdx < 0 && mi < uMems:length() } {
					local SemType is cm: uMems:get(index: mi);
					local Boolean is hitMem: cm:baseName() == keyTypeName || cm:toKey() == keyTypeName
						|| cm:leafName() == keyTypeName || cm:leafName():startsWith(prefix: "{{keyTypeName}}__");
					if { hitMem } then {
						uIdx: mi;
						memSem: cm;
					}
					mi++;
				}
				local String is expTag: b:nextTmp();
				b:emit(inst: IrInst:ConstInt(dst: expTag, value: uIdx));
				local String is condVal: b:nextTmp();
				b:emit(inst: IrInst:Cmp(dst: condVal, op: '==', lhs: uTagVal, rhs: expTag, ty: IrType:I64));
				local String is armLbl: b:nextLabel(prefix: 'umatch_arm');
				local String is nextLbl: b:nextLabel(prefix: 'umatch_next');
				b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: armLbl, elseLabel: nextLbl));
				b:switchBlock(blk: b:curFn:addBlock(label: armLbl));
				b:pushScope();
				if { uIdx >= 0 } then { bindUnionArmParam(b: b, subjVal: subjVal, memSem: memSem, v: v); }
				lowerArmBody(b: b, armExpr: v, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
				b:popScope();
				b:switchBlock(blk: b:curFn:addBlock(label: nextLbl));
			}
		}
		if { hasElse } then {
			b:pushScope();
			lowerArmBody(b: b, armExpr: elseExpr, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
			b:popScope();
		} else {
			if { !b:blkTerminated } then { b:terminate(inst: IrInst:Br(target: endLbl)); }
		}
		b:switchBlock(blk: b:curFn:addBlock(label: endLbl));
		if { hasResult } then {
			local String is outValU: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: outValU, slot: resSlot, ty: resTy));
			return outValU;
		}
		return '0';
	}

	local Function is bindVariantArmParams(IrBuilder is b, String is variantStruct, String is subjVal, Expression is v){
		local IrStruct is vst: b:mod:findStruct(name: variantStruct);
		if { vst:name == '' } then {
			b:addError(msg: "Variant struct '{{variantStruct}}' not found while binding match arm.");
			return;
		}
		match v when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is _bd){
				times ps:length() { (Int is pi)
					local Parameter is p: ps:get(index: pi);
					local IrType is pty: b:irTypeForNode(t: p:paramType);
					if { pty == IrType:Void } then { pty: IrType:Ptr; }
					local Int is fidx: vst:fieldIndex(name: p:name);
					if { fidx < 0 } then { fidx: vst:fieldNames:length() - ps:length() + pi; }
					if { fidx < 0 } then {
						b:addError(msg: "Variant field '{{p:name}}' out of range on '{{variantStruct}}'.");
						return;
					}
					local String is fPtr: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: subjVal, structName: variantStruct, fieldIndex: fidx));
					local String is pVal: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: pVal, slot: fPtr, ty: pty));
					b:nextTmp();
					local String is pSlot: "%arm_{{p:name}}_{{b:tmpCounter}}";
					local Boolean is pIsArc: b:isArcTypeNode(t: p:paramType);
					local Boolean is pBoxed: b:shouldBoxLocal(name: p:name, isArc: pIsArc);
					b:bindLocal(name: p:name, slot: pSlot, ty: pty, isArc: pIsArc, semType: SemTypes:fromAstType(t: p:paramType), isBoxed: pBoxed);
					if { pBoxed } then {
						b:emit(inst: IrInst:Alloca(slot: pSlot, ty: IrType:Ptr));
						local String is boxPtr: b:emitNewBox(initVal: pVal, ty: pty, isArc: pIsArc);
						b:emit(inst: IrInst:Store(slot: pSlot, val: boxPtr, ty: IrType:Ptr));
					} else {
						b:emit(inst: IrInst:Alloca(slot: pSlot, ty: pty));
						b:emit(inst: IrInst:Store(slot: pSlot, val: pVal, ty: pty));
					}
				}
			}
		] default {}
	}

	local Function of String is lowerPredicateMatchCond(IrBuilder is b, Expression is k){
		local String is condVal: '0';
		local Boolean is unwrapped: false;
		match k when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is kbd){
				unwrapped: true;
				b:pushScope();
				if { kbd:length() > 0 } then {
					local Int is kbi: 0;
					while { kbi < (kbd:length() - 1) && !b:blkTerminated } {
						b:lowerStmt(stmt: kbd:get(index: kbi));
						kbi++;
					}
					if { !b:blkTerminated } then {
						local Statement is ks: kbd:get(index: kbd:length() - 1);
						match ks when [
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
			}
		] default {}
		return if({ unwrapped }, { condVal }, { b:lowerExpr(expr: k) });
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		local Boolean is hasOn: false;
		local Expression is onExpr: Expression:Unknown;
		local Boolean is hasWhen: false;
		local Expression is whenExpr: Expression:Unknown;
		local Boolean is hasElse: false;
		local Expression is elseExpr: Expression:Unknown;

		times call:args:length() { (Int is ai)
			local NamedArg is na: call:args:get(index: ai);
			if { na:name == 'on' } then { hasOn: true; onExpr: na:value; }
			if { na:name == 'when' } then { hasWhen: true; whenExpr: na:value; }
			if { na:name == 'default' } then { hasElse: true; elseExpr: na:value; }
		}
		if { !hasWhen && !hasOn && call:args:length() >= 1 } then {
			if { call:args:length() == 1 } then {
				hasWhen: true;
				whenExpr: call:args:get(index: 0):value;
			} else {
				hasOn: true;
				onExpr: call:args:get(index: 0):value;
				hasWhen: true;
				whenExpr: call:args:get(index: 1):value;
				if { call:args:length() >= 3 } then {
					hasElse: true;
					elseExpr: call:args:get(index: 2):value;
				}
			}
		}

		local IrType is resTy: b:irTypeForSem(st: expr:getSemType());
		local Boolean is hasResult: resTy != IrType:Void;
		local String is resSlot: '';
		if { hasResult } then {
			b:nextTmp();
			resSlot: "%match_res_{{b:tmpCounter}}";
			b:emit(inst: IrInst:Alloca(slot: resSlot, ty: resTy));
			local String is initDef: b:emitDefaultVal(ty: resTy);
			b:emit(inst: IrInst:Store(slot: resSlot, val: initDef, ty: resTy));
		}

		local String is subjVal: '0';
		local IrType is subjTy: IrType:I64;
		if { hasOn } then {
			subjVal: b:lowerExpr(expr: onExpr);
			subjTy: b:irTypeForSem(st: onExpr:getSemType());
			if { subjTy == IrType:Void } then { subjTy: IrType:I64; }
		}

		local String is endLbl: b:nextLabel(prefix: 'match_end');
		local [Expression] is keys: [];
		local [Expression] is vals: [];
		if { hasWhen } then {
			match whenExpr when [
				Expression:MapLit: local Function([Expression] is ks, [Expression] is vs){
					keys: ks;
					vals: vs;
				}
			] default {}
		}

		if { hasOn && onExpr:getSemType():isUnion() } then {
			return lowerUnionMatch(
				b: b, onExpr: onExpr, subjVal: subjVal, keys: keys, vals: vals,
				hasElseIn: hasElse, elseExprIn: elseExpr, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl
			);
		}

		times keys:length() { (Int is ki)
			local Expression is k: keys:get(index: ki);
			local Expression is v: vals:get(index: ki);
			if { isElseKey(key: k) } then {
				hasElse: true;
				elseExpr: v;
			} else {
				local String is condVal: '0';
				local String is variantStruct: '';
				if { hasOn } then {
					match k when [
						Expression:Path: local Function([String] is segs){
							local String is joined: Array(segs):join(separator: '_');
							if { joined != '' && b:mod:findStruct(name: joined):name != '' } then { variantStruct: joined; }
						}
					] default {}
					condVal: emitKeyMatchCond(b: b, onExpr: onExpr, subjVal: subjVal, subjTy: subjTy, k: k);
				} else {
					condVal: lowerPredicateMatchCond(b: b, k: k);
				}
				local String is armLbl: b:nextLabel(prefix: 'match_arm');
				local String is nextLbl: b:nextLabel(prefix: 'match_next');
				b:terminate(inst: IrInst:CondBr(cond: condVal, thenLabel: armLbl, elseLabel: nextLbl));
				b:switchBlock(blk: b:curFn:addBlock(label: armLbl));
				b:pushScope();
				if { variantStruct != '' } then {
					bindVariantArmParams(b: b, variantStruct: variantStruct, subjVal: subjVal, v: v);
				}
				lowerArmBody(b: b, armExpr: v, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
				b:popScope();
				b:switchBlock(blk: b:curFn:addBlock(label: nextLbl));
			}
		}

		if { hasElse } then {
			b:pushScope();
			lowerArmBody(b: b, armExpr: elseExpr, resSlot: resSlot, resTy: resTy, hasResult: hasResult, endLbl: endLbl);
			b:popScope();
		} else {
			if { !b:blkTerminated } then { b:terminate(inst: IrInst:Br(target: endLbl)); }
		}
		b:switchBlock(blk: b:curFn:addBlock(label: endLbl));
		if { hasResult } then {
			local String is outVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: outVal, slot: resSlot, ty: resTy));
			return outVal;
		}
		return '0';
	}
}
