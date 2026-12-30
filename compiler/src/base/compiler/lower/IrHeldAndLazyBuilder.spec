#! Package base:compiler:lower
#! Extracted helper class for IrBuilder (IrHeldAndLazyBuilder).

Class is IrHeldAndLazyBuilder{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type, SemType, Statement, Expression, CallData]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrFunction, IrStruct]],
		['base', 'struct', [Array, Map, as Sort()]]
	];

	IrBuilder is b;

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	local Function is emitHeldInitBody(String is sname, Member is m, IrType is hty, String is valGlob){
		if { !m:hasInit } then { return; }
		local [String] is savedMap: b:pushMapHintsFromType(t: m:memberType);
		local String is iv: b:lowerExpr(expr: m:initExpr);
		b:restoreMapHints(saved: savedMap);
		if { iv == '' } then {
			if { hty == IrType:Ptr } then {
				b:addError(msg: "Held field initializer for {{sname}}:{{m:name}} lowered to empty value.");
			}
			iv: b:emitDefaultVal(ty: hty);
		}
		local SemType is hInitSem: m:initExpr:getSemType();
		if { m:memberType:isAtomic() && !hInitSem:isAtomic() && !hInitSem:isAny() && !hInitSem:isEmpty() && m:memberType:params:length() >= 1 } then {
			local IrType is vty: b:irTypeForSem(st: hInitSem);
			iv: b:emitAtomicCellNew(
				scalarVal: iv,
				fromTy: vty,
				scalarSem: SemTypes:fromAstType(t: m:memberType:params:get(index: 0))
			);
		}
		if { m:memberType:isLocked() && !hInitSem:isLocked() && !hInitSem:isAny() && !hInitSem:isEmpty() } then {
			iv: b:emitLockedNew(val: iv, fromTy: b:irTypeForSem(st: hInitSem));
		}
		if { hty == IrType:Ptr && iv != 'null' } then {
			b:emit(inst: IrInst:Retain(val: iv));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'spec_rt_mark_immortal', argTypes: [IrType:Ptr], args: [iv]
			));
		}
		b:emit(inst: IrInst:Store(slot: valGlob, val: iv, ty: hty));
	}

	Function is buildHeldEnsure(String is sname, Member is m){
		local IrType is hty: b:irTypeForNode(t: m:memberType);
		if { hty == IrType:Void } then { hty: IrType:Ptr; }
		local String is fnName: "{{sname}}_{{m:name}}__ensure";
		local IrFunction is fn: (name: fnName, retType: hty);
		fn:sourceFile: b:currentSourceFile;
		fn:line: m:line;
		b:currentLine: m:line;
		b:currentMethod: "{{m:name}}__ensure";
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:localSlots: Map();
		b:localTypes: Map();
		b:localIsArc: Map();
		b:localSemTypes: Map();
		b:boxedLocals: Map();
		b:capturedNames: Map();
		b:byValCapturedNames: Map();
		b:nonEscapingMutatedNames: Map();
		b:ownedSlots: [];
		local Type is retTypeNodeM: b:methodReturnTypeNode(mt: m:memberType);
		b:curFnRetIsArc: b:isArcTypeNode(t: retTypeNodeM);
		b:curFnRetSem: SemTypes:fromAstType(t: retTypeNodeM);
		b:localSemTypes: Map();
		b:emitPoolEnter();

		local String is valGlob: "@.held_val.{{sname}}.{{m:name}}";
		local String is initGlob: "@.held_init.{{sname}}.{{m:name}}";
		local String is stateAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: stateAddr, val: initGlob, fromType: IrType:Ptr, toType: IrType:I64));
		local String is zeroVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zeroVal, value: 0));
		local String is oneVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: oneVal, value: 1));
		local String is twoVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: twoVal, value: 2));

		local String is fastState: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: fastState, hasDst: true, retType: IrType:I64,
			callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]
		));
		local String is isReady: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: isReady, op: '==', lhs: fastState, rhs: twoVal, ty: IrType:I64));

		local String is casLbl: b:nextLabel(prefix: 'held_cas');
		local String is initLbl: b:nextLabel(prefix: 'held_init');
		local String is waitLbl: b:nextLabel(prefix: 'held_wait');
		local String is doneLbl: b:nextLabel(prefix: 'held_done');
		b:terminate(inst: IrInst:CondBr(cond: isReady, thenLabel: doneLbl, elseLabel: casLbl));

		local IrBlock is casBlk: fn:addBlock(label: casLbl);
		b:switchBlock(blk: casBlk);
		local String is wonCas: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: wonCas, hasDst: true, retType: IrType:I1,
			callee: '__spec_mem_atomic_cas_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [stateAddr, zeroVal, oneVal]
		));
		b:terminate(inst: IrInst:CondBr(cond: wonCas, thenLabel: initLbl, elseLabel: waitLbl));

		local IrBlock is initBlk: fn:addBlock(label: initLbl);
		b:switchBlock(blk: initBlk);
		emitHeldInitBody(sname: sname, m: m, hty: hty, valGlob: valGlob);
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoVal]
		));
		b:terminate(inst: IrInst:Br(target: doneLbl));

		local IrBlock is waitBlk: fn:addBlock(label: waitLbl);
		b:switchBlock(blk: waitBlk);
		local String is waitState: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: waitState, hasDst: true, retType: IrType:I64,
			callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]
		));
		local String is waitDone: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: waitDone, op: '==', lhs: waitState, rhs: twoVal, ty: IrType:I64));
		b:terminate(inst: IrInst:CondBr(cond: waitDone, thenLabel: doneLbl, elseLabel: waitLbl));

		local IrBlock is doneBlk: fn:addBlock(label: doneLbl);
		b:switchBlock(blk: doneBlk);
		local String is res: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: res, slot: valGlob, ty: hty));
		if { hty == IrType:Ptr } then {
			b:emit(inst: IrInst:Retain(val: res));
		}
		b:emitPoolExit();
		b:curPoolMark: '';
		b:terminate(inst: IrInst:Ret(hasVal: true, val: res, ty: hty));
		b:mod:addFunction(fn: fn);
	}

	Function is buildLazyFieldEnsure(ClassInfo is cls, String is sname, Member is m){
		local IrStruct is st: b:mod:findStruct(name: sname);
		local Int is valIdx: st:fieldIndex(name: m:name);
		local Int is stateIdx: st:fieldIndex(name: '_lazy_state_' . m:name);
		if { valIdx < 0 || stateIdx < 0 } then { return; }
		local IrType is fty: st:fieldTypes:get(index: valIdx);
		local Boolean is fIsArc: st:fieldIsArc:get(index: valIdx);
		local String is fnName: "{{sname}}_{{m:name}}__lazy_init";
		local IrFunction is fn: (name: fnName, retType: fty);
		fn:sourceFile: cls:sourceFile;
		fn:line: m:line;
		b:currentLine: m:line;
		b:currentMethod: "{{m:name}}__lazy_init";
		fn:addParam(name: '%self', ty: IrType:Ptr);

		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:localSlots: Map();
		b:localTypes: Map();
		b:localIsArc: Map();
		b:localSemTypes: Map();
		b:boxedLocals: Map();
		b:capturedNames: Map();
		b:byValCapturedNames: Map();
		b:nonEscapingMutatedNames: Map();
		b:ownedSlots: [];
		b:resetScopes();

		local Map of Boolean is decls: Map();
		b:collectDeclNamesInExpr(expr: m:initExpr, decls: decls);
		b:collectAllAnonCapturesInExpr(expr: m:initExpr, decls: decls, out: b:capturedNames);
		b:curFnRetIsArc: false;
		b:curFnUsesDefer: false;
		b:curFnDeferExitRan: false;
		b:emitPoolEnter();

		b:localSlots:set(key: ':', value: '%self_slot');
		b:localTypes:set(key: ':', value: IrType:Ptr);
		b:localIsArc:set(key: ':', value: !b:isUnmanagedClass);
		b:localSemTypes:set(key: ':', value: SemTypes:named(name: sname));
		b:emit(inst: IrInst:Alloca(slot: '%self_slot', ty: IrType:Ptr));
		b:emit(inst: IrInst:Store(slot: '%self_slot', val: '%self', ty: IrType:Ptr));

		local String is valPtr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: valPtr, objPtr: '%self', structName: sname, fieldIndex: valIdx));
		local String is statePtr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: statePtr, objPtr: '%self', structName: sname, fieldIndex: stateIdx));
		local String is stateAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: stateAddr, val: statePtr, fromType: IrType:Ptr, toType: IrType:I64));

		local String is zeroVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zeroVal, value: 0));
		local String is oneVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: oneVal, value: 1));
		local String is twoVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: twoVal, value: 2));

		local String is wonCas: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: wonCas, hasDst: true, retType: IrType:I1,
			callee: '__spec_mem_atomic_cas_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [stateAddr, zeroVal, oneVal]
		));

		local String is evalLbl: b:nextLabel(prefix: 'lazy_eval');
		local String is waitLbl: b:nextLabel(prefix: 'lazy_wait');
		local String is doneLbl: b:nextLabel(prefix: 'lazy_done');
		b:terminate(inst: IrInst:CondBr(cond: wonCas, thenLabel: evalLbl, elseLabel: waitLbl));

		local IrBlock is evalBlk: fn:addBlock(label: evalLbl);
		b:switchBlock(blk: evalBlk);
		emitLazyEvalBlock(sname: sname, m: m, valPtr: valPtr, stateAddr: stateAddr, twoVal: twoVal, fty: fty, fIsArc: fIsArc, doneLbl: doneLbl);

		local IrBlock is waitBlk: fn:addBlock(label: waitLbl);
		b:switchBlock(blk: waitBlk);
		local String is curState: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: curState, hasDst: true, retType: IrType:I64,
			callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]
		));
		local String is isDone: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: isDone, op: '==', lhs: curState, rhs: twoVal, ty: IrType:I64));
		b:terminate(inst: IrInst:CondBr(cond: isDone, thenLabel: doneLbl, elseLabel: waitLbl));

		local IrBlock is doneBlk: fn:addBlock(label: doneLbl);
		b:switchBlock(blk: doneBlk);
		local String is res: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: res, slot: valPtr, ty: fty));
		b:emitReleaseOwnedLocals();
		b:emitPoolExit();
		b:curPoolMark: '';
		b:terminate(inst: IrInst:Ret(hasVal: true, val: res, ty: fty));
		b:mod:addFunction(fn: fn);
	}

	local Function is emitLazyEvalBlock(
		String is sname,
		Member is m,
		String is valPtr,
		String is stateAddr,
		String is twoVal,
		IrType is fty,
		Boolean is fIsArc,
		String is doneLbl
	){
		local String is resetSlot: "%lazy_reset_addr_{{b:tmpCounter}}";
		b:emit(inst: IrInst:Alloca(slot: resetSlot, ty: IrType:I64));
		b:emit(inst: IrInst:Store(slot: resetSlot, val: stateAddr, ty: IrType:I64));
		b:curLazyStateResetSlot: resetSlot;
		local [String] is savedMap: b:pushMapHintsFromType(t: m:memberType);
		local String is iv: lowerLazyBodyVal(blkExpr: getLazyBodyExpr(expr: m:initExpr), expectedTy: fty);
		b:restoreMapHints(saved: savedMap);
		if { iv == '' } then {
			if { fty == IrType:Ptr } then {
				b:addError(msg: "Lazy field initializer for {{sname}}:{{m:name}} lowered to empty value.");
			}
			iv: b:emitDefaultVal(ty: fty);
		}
		b:curLazyStateResetSlot: '';
		if { fIsArc && iv != '' && iv != 'null' } then {
			b:emit(inst: IrInst:Retain(val: iv));
		}
		b:emit(inst: IrInst:Store(slot: valPtr, val: iv, ty: fty));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoVal]
		));
		b:terminate(inst: IrInst:Br(target: doneLbl));
	}

	Function of String is findParentMethodImpl(String is clsName, String is methodName, String is suffix){
		local Map of Boolean is visited: Map();
		return findParentMethodImplVisited(clsName: clsName, methodName: methodName, suffix: suffix, visited: visited);
	}

	local Function of String is findParentMethodImplVisited(String is clsName, String is methodName, String is suffix, Map of Boolean is visited){
		local String is lookupKey: clsName;
		if { !b:clsMap:has(key: lookupKey) && b:structToQName:has(key: lookupKey) } then {
			lookupKey: b:structToQName:get(key: lookupKey, default: lookupKey);
		}
		if { !b:clsMap:has(key: lookupKey) || visited:has(key: lookupKey) } then { return ''; }
		visited:set(key: lookupKey, value: true);
		local ClassInfo is cls: b:clsMap:get(key: lookupKey, default: ClassInfo(name: '', baseClass: '', members: []));
		local String is selfKey: b:fullClassKey(cls: cls);
		visited:set(key: selfKey, value: true);
		local String is found: '';
		local Int is bi: 0;
		while { found == '' && bi < cls:baseClasses:length() } {
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bname, clsMap: b:clsMap);
			local String is bkey: b:fullClassKey(cls: bcls);
			if { bcls:name != '' && bkey != selfKey && !visited:has(key: bkey) } then {
				local Int is mi: 0;
				while { found == '' && mi < bcls:members:length() } {
					local Member is m: bcls:members:get(index: mi);
					if { m:kind == MemberKind:METHOD && m:name == methodName && !m:hasModifier(kw: Keyword:HELD) } then {
						found: "{{b:irStructNameForClass(cls: bcls)}}_{{methodName}}{{suffix}}";
					}
					mi++;
				}
				if { found == '' } then {
					found: findParentMethodImplVisited(clsName: bkey, methodName: methodName, suffix: suffix, visited: visited);
				}
			}
			bi++;
		}
		if { found == '' && cls:baseClasses:length() == 0 && cls:name != 'Class' && cls:name != 'Any' && b:clsMap:has(key: 'Class') } then {
			local ClassInfo is rootCls: b:clsMap:get(key: 'Class', default: ClassInfo(name: '', baseClass: '', members: []));
			local Int is rmi: 0;
			while { found == '' && rmi < rootCls:members:length() } {
				local Member is rm: rootCls:members:get(index: rmi);
				if { rm:kind == MemberKind:METHOD && rm:name == methodName && !rm:hasModifier(kw: Keyword:HELD) } then {
					found: "{{b:irStructNameForClass(cls: rootCls)}}_{{methodName}}{{suffix}}";
				}
				rmi++;
			}
		}
		return found;
	}

	Function of String is findHeldResolver(String is clsName){
		local String is qn: '' . clsName;
		if { b:clsQNameMap:has(key: clsName) } then {
			qn: b:clsQNameMap:get(key: clsName, default: '');
		}
		local String is sn: b:cStructName(qname: qn);
		if { b:heldResolvers:has(key: sn) } then {
			return b:heldResolvers:get(key: sn, default: '');
		}
		if { !b:clsMap:has(key: qn) } then { return ''; }
		local ClassInfo is cls: b:clsMap:get(key: qn, default: ClassInfo(name: '', baseClass: '', members: []));
		local String is found: '';
		local Int is bi: 0;
		while { found == '' && bi < cls:baseClasses:length() } {
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bname, clsMap: b:clsMap);
			if { b:fullClassKey(cls: bcls) != b:fullClassKey(cls: cls) } then {
				found: findHeldResolver(clsName: b:irStructNameForClass(cls: bcls));
			}
			bi++;
		}
		return found;
	}

	Function is buildHeldResolvers(Map of Boolean is seenFns){
		local Array of String is rKeys: b:heldResolverRetTypes:keys();
		Sort:sortStrings(values: rKeys);
		times rKeys:length() { (Int is ri)
			local String is rSym: rKeys:get(index: ri, default: '');
			if { seenFns:has(key: "{{rSym}}_resolveHeld") } then {
				local Type is retTypeNode: b:heldResolverRetTypes:get(key: rSym, default: Type:EMPTY);
				local IrType is resTy: b:irTypeForNode(t: retTypeNode);
				if { resTy == IrType:Void } then { resTy: IrType:Ptr; }
				local Boolean is resArc: b:isArcTypeNode(t: retTypeNode);
				buildHeldMissingFn(rSym: rSym, resTy: resTy);
				buildHeldResolveWrapper(rSym: rSym, resTy: resTy, resArc: resArc);
			}
		}
	}

	local Function is buildHeldMissingFn(String is rSym, IrType is resTy){
		# 1. Missing callback: static void* missing(void* env)
		local IrFunction is missFn: (name: rSym . '_held_missing_fn', retType: resTy);
		missFn:addParam(name: '%env', ty: IrType:Ptr);
		local IrBlock is mEntry: missFn:addBlock(label: 'entry');
		b:curFn: missFn;
		b:switchBlock(blk: mEntry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:curPoolMark: '';
		local Int is pPreId: b:mod:internStringLiteral(value: "No held member '");
		local String is pPre: b:nextTmp();
		b:emit(inst: IrInst:ConstString(dst: pPre, strId: pPreId));
		local String is pMid: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: pMid, hasDst: true, retType: IrType:Ptr,
			callee: 'spec_string_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [pPre, '%env']
		));
		local Int is pSufId: b:mod:internStringLiteral(value: "' on " . rSym);
		local String is pSuf: b:nextTmp();
		b:emit(inst: IrInst:ConstString(dst: pSuf, strId: pSufId));
		local String is pMsg: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: pMsg, hasDst: true, retType: IrType:Ptr,
			callee: 'spec_string_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [pMid, pSuf]
		));
		local String is pCstr: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: pCstr, hasDst: true, retType: IrType:Ptr,
			callee: 'spec_buf_to_cstring', argTypes: [IrType:Ptr], args: [pMsg]
		));
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_panic', argTypes: [IrType:Ptr], args: [pCstr]));
		local String is mDef: b:emitDefaultVal(ty: resTy);
		b:terminate(inst: IrInst:Ret(hasVal: true, val: mDef, ty: resTy));
		b:mod:addFunction(fn: missFn);
	}

	local Function is buildHeldResolveWrapper(String is rSym, IrType is resTy, Boolean is resArc){
		# 2. Cache global + resolver wrapper: rSym_held_resolve(ptr %p_name)
		local String is cacheGlob: '.held_cache.' . rSym;
		b:mod:addGlobal(name: cacheGlob, ty: IrType:Ptr, initVal: 'null');
		local IrFunction is fn: (name: rSym . '_held_resolve', retType: resTy);
		fn:addParam(name: '%p_name', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:localSlots: Map();
		b:localTypes: Map();
		b:localIsArc: Map();
		b:localSemTypes: Map();
		b:boxedLocals: Map();
		b:capturedNames: Map();
		b:byValCapturedNames: Map();
		b:nonEscapingMutatedNames: Map();
		b:ownedSlots: [];
		b:curFnRetIsArc: resArc;
		b:emitPoolEnter();

		local String is cache0: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: cache0, slot: '@' . cacheGlob, ty: IrType:Ptr));
		local String is needInit: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: needInit, op: '==', lhs: cache0, rhs: 'null', ty: IrType:Ptr));
		local String is mkLbl: b:nextLabel(prefix: 'hcache_mk');
		local String is chkLbl: b:nextLabel(prefix: 'hcache_chk');
		b:terminate(inst: IrInst:CondBr(cond: needInit, thenLabel: mkLbl, elseLabel: chkLbl));

		local IrBlock is mkBlk: fn:addBlock(label: mkLbl);
		b:switchBlock(blk: mkBlk);
		local String is kk: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: kk, value: 0));
		local String is vk: b:nextTmp();
		local Int is vkVal: 0;
		if { resArc } then { vkVal: 1; }
		b:emit(inst: IrInst:ConstInt(dst: vk, value: vkVal));
		local String is newMap: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: newMap, structName: 'Map', destroyFn: b:destroyFnFor(structName: 'Map')));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'Map_init', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [newMap, kk, vk]
		));
		b:emit(inst: IrInst:Store(slot: '@' . cacheGlob, val: newMap, ty: IrType:Ptr));
		b:terminate(inst: IrInst:Br(target: chkLbl));

		local IrBlock is chkBlk: fn:addBlock(label: chkLbl);
		b:switchBlock(blk: chkBlk);
		local String is cache1: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: cache1, slot: '@' . cacheGlob, ty: IrType:Ptr));
		local String is hasKey: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: hasKey, hasDst: true, retType: IrType:I1,
			callee: 'Map_has', argTypes: [IrType:Ptr, IrType:Ptr], args: [cache1, '%p_name']
		));
		local String is hitLbl: b:nextLabel(prefix: 'hcache_hit');
		local String is missLbl: b:nextLabel(prefix: 'hcache_miss');
		b:terminate(inst: IrInst:CondBr(cond: hasKey, thenLabel: hitLbl, elseLabel: missLbl));

		local IrBlock is hitBlk: fn:addBlock(label: hitLbl);
		b:switchBlock(blk: hitBlk);
		local String is hitRaw: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: hitRaw, hasDst: true, retType: IrType:Ptr,
			callee: 'Map_get', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [cache1, '%p_name', 'null']
		));
		local String is hitVal: b:castIfNeeded(val: hitRaw, fromTy: IrType:Ptr, toTy: resTy);
		if { resArc && hitVal != 'null' } then { b:emit(inst: IrInst:Retain(val: hitVal)); }
		b:emitPoolExit();
		b:terminate(inst: IrInst:Ret(hasVal: true, val: hitVal, ty: resTy));

		local IrBlock is missBlk: fn:addBlock(label: missLbl);
		b:switchBlock(blk: missBlk);
		local String is missFnPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: missFnPtr, globalName: rSym . '_held_missing_fn'));
		local String is clos: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: clos, hasDst: true, retType: IrType:Ptr,
			callee: 'spec_rt_closure_new', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [missFnPtr, '%p_name', 'null']
		));
		b:emitClaimPool(val: clos);
		local String is resolved: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: resolved, hasDst: true, retType: resTy,
			callee: rSym . '_resolveHeld', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%p_name', clos]
		));
		local String is setRaw: b:castIfNeeded(val: resolved, fromTy: resTy, toTy: IrType:Ptr);
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'Map_set', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [cache1, '%p_name', setRaw]
		));
		if { resArc && resolved != 'null' } then { b:emit(inst: IrInst:Retain(val: resolved)); }
		b:emitPoolExit();
		b:curPoolMark: '';
		b:terminate(inst: IrInst:Ret(hasVal: true, val: resolved, ty: resTy));
		b:mod:addFunction(fn: fn);
	}

	Function of Boolean is isLazyCallExpr(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:Call: local Function(CallData is call){
				if { call:args:length() >= 1 } then {
					local Boolean is isBuiltinLazy: true;
					if { b:clsMap:has(key: 'Lazy') } then {
						local ClassInfo is lcls: b:clsMap:get(key: 'Lazy', default: ClassInfo(name: '', baseClass: '', members: []));
						local String is lns: lcls:namespaceJoined();
						isBuiltinLazy: lns == '' || lcls:isSysinternal() || lns == 'base:sys';
					}
					local Boolean is isLazyProv: call:bareProvider:endsWith(suffix: ':sysinternal:Lazy')
						|| call:bareProvider == 'base:sys:Lazy'
						|| (call:bareProvider == 'Lazy' && isBuiltinLazy);
					local Boolean is isLazyTarget: call:target:getSemType():baseName() == 'Lazy' && isBuiltinLazy;
					if { call:name == 'lazy' && (isLazyProv || isLazyTarget) } then {
						res: true;
					}
					if { call:name == 'eval' } then {
						match call:target when [
							Expression:Path: local Function([String] is segs){
								local Int is n: segs:length();
								if { n >= 2 && segs:get(index: n - 1) == 'Lazy' && segs:get(index: n - 2) == 'sysinternal' } then {
									res: true;
								}
							}
						] default {}
					}
				}
			}
		] default {}
		return res;
	}

	Function of Expression is getLazyBodyExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:Call: local Function of Expression(CallData is call){
				if { call:args:length() > 0 } then {
					return call:args:get(index: 0):value;
				}
				return Expression:Unknown;
			},
			else: { Expression:Unknown }
		]);
	}

	Function of String is lowerLazyBodyVal(Expression is blkExpr, IrType is expectedTy){
		local IrType is resTy: expectedTy;
		if { resTy == IrType:Void } then { resTy: IrType:Ptr; }
		local String is _rtmp: b:nextTmp();
		local String is resSlot: "%lazy_res_{{b:tmpCounter}}";
		b:emit(inst: IrInst:Alloca(slot: resSlot, ty: resTy));
		local String is defVal: b:emitDefaultVal(ty: resTy);
		b:emit(inst: IrInst:Store(slot: resSlot, val: defVal, ty: resTy));
		local String is endLbl: b:nextLabel(prefix: 'lazy_body_end');

		local String is prevRetSlot: b:inlineReturnSlot;
		local String is prevRetEnd: b:inlineReturnEndLbl;
		local IrType is prevRetTy: b:inlineReturnTy;
		b:inlineReturnSlot: resSlot;
		b:inlineReturnEndLbl: endLbl;
		b:inlineReturnTy: resTy;

		match blkExpr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				b:pushScope();
				local Int is lastIdx: bd:length() - 1;
				local Int is i: 0;
				while { i < lastIdx && !b:blkTerminated } {
					b:lowerStmt(stmt: bd:get(index: i));
					i++;
				}
				if { lastIdx >= 0 && !b:blkTerminated } then {
					local Statement is lastStmt: bd:get(index: lastIdx);
					match lastStmt when [
						Statement:Expr: local Function(Expression is es){
							local IrType is ety: b:irTypeForSem(st: es:getSemType());
							local String is ev: b:lowerExpr(expr: es);
							ev: b:castIfNeeded(val: ev, fromTy: ety, toTy: resTy);
							if { ev != '' } then {
								b:emit(inst: IrInst:Store(slot: resSlot, val: ev, ty: resTy));
							}
						},
						Statement:Return: local Function(Expression is re, Boolean is hr){
							if { hr } then {
								local IrType is rty: b:irTypeForSem(st: re:getSemType());
								local String is rv: b:lowerExpr(expr: re);
								rv: b:castIfNeeded(val: rv, fromTy: rty, toTy: resTy);
								if { rv != '' } then {
									b:emit(inst: IrInst:Store(slot: resSlot, val: rv, ty: resTy));
								}
							}
						}
					] default {
						b:lowerStmt(stmt: lastStmt);
					}
				}
				b:popScope();
			}
		] default {
			local String is cObj: b:lowerExpr(expr: blkExpr);
			local String is fnPtrAddr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 0));
			local String is fnPtrVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
			local String is envPtrAddr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 1));
			local String is envVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
			local String is callDst: b:nextTmp();
			b:emit(inst: IrInst:IndirectCall(dst: callDst, hasDst: true, retType: resTy, fnPtr: fnPtrVal, argTypes: [IrType:Ptr], args: [envVal]));
			b:emit(inst: IrInst:Store(slot: resSlot, val: callDst, ty: resTy));
		}

		b:inlineReturnSlot: prevRetSlot;
		b:inlineReturnEndLbl: prevRetEnd;
		b:inlineReturnTy: prevRetTy;

		if { !b:blkTerminated } then {
			b:terminate(inst: IrInst:Br(target: endLbl));
		}
		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:switchBlock(blk: endBlk);
		local String is finalVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: finalVal, slot: resSlot, ty: resTy));
		return finalVal;
	}

	Function is emitMarkLazyFieldDone(String is objPtr, String is sname, IrStruct is st, String is fieldName){
		local Int is stateIdx: st:fieldIndex(name: '_lazy_state_' . fieldName);
		if { stateIdx >= 0 } then {
			local String is statePtr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: statePtr, objPtr: objPtr, structName: sname, fieldIndex: stateIdx));
			local String is stateAddr: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: stateAddr, val: statePtr, fromType: IrType:Ptr, toType: IrType:I64));
			local String is twoV: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoV]
			));
		}
	}

}
