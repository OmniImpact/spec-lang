#! Package base:compiler:llvm
#! Extracted helper class for IrBuilder (IrClosureAndCallLowerer).

Class is IrClosureAndCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [IrBuilder, CallLowerer]],
		['base', 'compiler', 'ast', [ClassInfo, Parameter, Primitive, Type, SemType, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrFunction, IrStruct]],
		['base', 'struct', [Array, Map]]
	];

	IrBuilder is b;

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	Function of String is lowerAnonFn(Type is returnType, [Parameter] is params, [Statement] is body){
		b:anonCounter: b:anonCounter + 1;
		local Int is anonId: b:anonCounter;
		local String is fnName: "__anon_{{anonId}}";
		local Type is retTypeNode: returnType;
		local IrType is retTy: b:irTypeForNode(t: returnType);
		if({ returnType:name == 'Function' }, {
			if({ returnType:params:length() > 0 }, {
				local Type is rt: returnType:params:get(index: 0);
				retTy: b:irTypeForNode(t: rt);
				retTypeNode: rt;
			}, {
				retTy: IrType:Void;
				retTypeNode: Type(name: '');
			});
		});

		local Array of String is captures: collectAnonCaptures(params: params, body: body);
		local String is envStructName: "__env_{{anonId}}";
		if({ captures:length() > 0 }, {
			local IrStruct is envSt: IrStruct(name: envStructName);
			envSt:addField(name: '_type_name', ty: IrType:Ptr);
			envSt:addField(name: '_vtable', ty: IrType:Ptr);
			times(count: captures:length(), worker: local Function(Int is ci){
				envSt:addField(name: captures:get(index: ci, default: ''), ty: IrType:Ptr);
			});
			b:mod:addStruct(s: envSt);
		});

		# Save outer method builder state
		local IrFunction is savedFn: b:curFn;
		local IrBlock is savedBlk: b:curBlk;
		local Boolean is savedTerm: b:blkTerminated;
		local Int is savedTmp: b:tmpCounter;
		local Int is savedLbl: b:lblCounter;
		local Map of String to String is savedSlots: b:localSlots;
		local Map of String to IrType is savedTypes: b:localTypes;
		local Map of String to Boolean is savedIsArc: b:localIsArc;
		local Map of String to String is savedSpecTypes: b:localSpecTypes;
		local Map of String to Boolean is savedBoxed: b:boxedLocals;
		local Map of String to Boolean is savedCaptured: b:capturedNames;
		local Map of String to String is savedLazyStateSlots: b:lazyLocalStateSlots;
		local Map of String to Expression is savedLazyExprs: b:lazyLocalExprs;
		local [String] is savedOwned: b:ownedSlots;
		local [String] is savedScopeVars: b:scopeVarStack;
		local [String] is savedScopeOldSlots: b:scopeOldSlotStack;
		local [IrType] is savedScopeOldTypes: b:scopeOldTypeStack;
		local [Boolean] is savedScopeOldArcs: b:scopeOldArcStack;
		local [String] is savedScopeOldSpecs: b:scopeOldSpecTypeStack;
		local [Boolean] is savedScopeOldBoxed: b:scopeOldBoxedStack;
		local [String] is savedScopeOldLazyStates: b:scopeOldLazyStateStack;
		local [Expression] is savedScopeOldLazyExprs: b:scopeOldLazyExprStack;
		local [Int] is savedScopeMarks: b:scopeMarkStack;
		local String is savedPoolMark: b:curPoolMark;
		local Boolean is savedRetIsArc: b:curFnRetIsArc;
		local SemType is savedRetSem: b:curFnRetSem;
		local Map of String to SemType is savedLocalSemTypes: b:localSemTypes;
		local String is savedErrCallee: b:curFnErrHandlerCallee;
		local String is savedErrSlot: b:curFnErrPushedSlot;
		local Boolean is savedUsesDefer: b:curFnUsesDefer;
		local Boolean is savedDeferExitRan: b:curFnDeferExitRan;
		local String is savedInlineCatch: b:curInlineCatchLbl;
		local String is savedInlineRetSlot: b:inlineReturnSlot;
		local String is savedInlineRetEnd: b:inlineReturnEndLbl;
		local IrType is savedInlineRetTy: b:inlineReturnTy;

		emitAnonFnBody(
			fnName: fnName, envStructName: envStructName, srcFile: savedFn:sourceFile,
			retTypeNode: retTypeNode, retTy: retTy, params: params, body: body, captures: captures,
			savedTypes: savedTypes, savedIsArc: savedIsArc, savedSpecTypes: savedSpecTypes, savedBoxed: savedBoxed
		);
		local String is destroyName: envStructName . '_destroy';
		if({ captures:length() > 0 }, {
			emitAnonEnvHelpers(
				envStructName: envStructName, destroyName: destroyName, srcFile: savedFn:sourceFile,
				captures: captures, savedIsArc: savedIsArc, savedBoxed: savedBoxed
			);
		});

		# Restore outer method builder state
		b:curFn: savedFn;
		b:curBlk: savedBlk;
		b:blkTerminated: savedTerm;
		b:tmpCounter: savedTmp;
		b:lblCounter: savedLbl;
		b:localSlots: savedSlots;
		b:localTypes: savedTypes;
		b:localIsArc: savedIsArc;
		b:localSpecTypes: savedSpecTypes;
		b:boxedLocals: savedBoxed;
		b:capturedNames: savedCaptured;
		b:lazyLocalStateSlots: savedLazyStateSlots;
		b:lazyLocalExprs: savedLazyExprs;
		b:ownedSlots: savedOwned;
		b:scopeVarStack: savedScopeVars;
		b:scopeOldSlotStack: savedScopeOldSlots;
		b:scopeOldTypeStack: savedScopeOldTypes;
		b:scopeOldArcStack: savedScopeOldArcs;
		b:scopeOldSpecTypeStack: savedScopeOldSpecs;
		b:scopeOldBoxedStack: savedScopeOldBoxed;
		b:scopeOldLazyStateStack: savedScopeOldLazyStates;
		b:scopeOldLazyExprStack: savedScopeOldLazyExprs;
		b:scopeMarkStack: savedScopeMarks;
		b:curPoolMark: savedPoolMark;
		b:curFnRetIsArc: savedRetIsArc;
		b:curFnRetSem: savedRetSem;
		b:localSemTypes: savedLocalSemTypes;
		b:curFnErrHandlerCallee: savedErrCallee;
		b:curFnErrPushedSlot: savedErrSlot;
		b:curFnUsesDefer: savedUsesDefer;
		b:curFnDeferExitRan: savedDeferExitRan;
		b:curInlineCatchLbl: savedInlineCatch;
		b:inlineReturnSlot: savedInlineRetSlot;
		b:inlineReturnEndLbl: savedInlineRetEnd;
		b:inlineReturnTy: savedInlineRetTy;

		return emitAnonClosureAlloc(
			fnName: fnName, envStructName: envStructName, destroyName: destroyName,
			captures: captures, params: params
		);
	}

	local Function of Array of String is collectAnonCaptures([Parameter] is params, [Statement] is body){
		local Map of String to Boolean is bound: Map();
		times(count: params:length(), worker: local Function(Int is bpi){
			bound:set(key: params:get(index: bpi):name, value: true);
		});
		local Map of String to Boolean is outerKeys: Map();
		local Array of String is lsKeys: b:localSlots:keys();
		times(count: lsKeys:length(), worker: local Function(Int is lki){
			outerKeys:set(key: lsKeys:get(index: lki, default: ''), value: true);
		});
		local Array of String is captures: Array();
		b:collectFreeInStmts(stmts: body, bound: bound, outerSlots: outerKeys, seen: Map(), out: captures);
		return captures;
	}

	local Function is bindAnonParams([Parameter] is params){
		local Int is pi: 0;
		while({ pi < params:length() }, {
			local Parameter is p: params:get(index: pi);
			local IrType is pty: b:irTypeFor(specType: p:paramType:name);
			local Boolean is pArc: b:isArcTypeNode(t: p:paramType);
			local String is slot: '%slot_' . p:name;
			b:localSlots:set(key: p:name, value: slot);
			b:localTypes:set(key: p:name, value: pty);
			b:localIsArc:set(key: p:name, value: pArc);
			b:localSpecTypes:set(key: p:name, value: p:paramType:name);
			if({ p:paramType:isUnion() }, {
				b:localSemTypes:set(key: p:name, value: SemTypes:fromAstType(t: p:paramType));
			});
			if({ b:capturedNames:has(key: p:name) }, {
				b:boxedLocals:set(key: p:name, value: true);
				b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
				local String is boxPtr: b:emitNewBox(initVal: '%p_' . p:name, ty: pty, isArc: pArc);
				b:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
			}, {
				b:emit(inst: IrInst:Alloca(slot: slot, ty: pty));
				b:emit(inst: IrInst:Store(slot: slot, val: '%p_' . p:name, ty: pty));
			});
			pi++;
		});
	}

	local Function is emitAnonFnBody(
		String is fnName,
		String is envStructName,
		String is srcFile,
		Type is retTypeNode,
		IrType is retTy,
		[Parameter] is params,
		[Statement] is body,
		Array of String is captures,
		Map of String to IrType is savedTypes,
		Map of String to Boolean is savedIsArc,
		Map of String to String is savedSpecTypes,
		Map of String to Boolean is savedBoxed
	){
		b:curFnErrHandlerCallee: '';
		b:curFnErrPushedSlot: '';
		b:curInlineCatchLbl: '';
		b:inlineReturnSlot: '';
		b:inlineReturnEndLbl: '';
		b:inlineReturnTy: IrType:Void;
		b:curFnRetSem: SemTypes:fromAstType(t: retTypeNode);
		b:localSemTypes: Map();

		local IrFunction is fn: IrFunction(name: fnName, retType: retTy);
		fn:sourceFile: srcFile;
		fn:line: b:currentLine;
		fn:addParam(name: '%env', ty: IrType:Ptr);
		local Int is pi: 0;
		while({ pi < params:length() }, {
			local Parameter is p: params:get(index: pi);
			fn:addParam(name: '%p_' . p:name, ty: b:irTypeFor(specType: p:paramType:name));
			pi++;
		});

		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:localSlots: Map();
		b:localTypes: Map();
		b:localIsArc: Map();
		b:localSpecTypes: Map();
		b:boxedLocals: Map();
		b:capturedNames: Map();
		b:ownedSlots: [];
		b:resetScopes();

		local Map of String to Boolean is decls: Map();
		times(count: params:length(), worker: local Function(Int is dpi){
			decls:set(key: params:get(index: dpi):name, value: true);
		});
		b:collectDeclNamesInStmts(stmts: body, decls: decls);
		b:collectAllAnonCapturesInStmts(stmts: body, decls: decls, out: b:capturedNames);
		b:curFnRetIsArc: b:isArcTypeNode(t: retTypeNode);
		b:emitPoolEnter();
		b:emitDeferFrameEnter(bodyStmts: body);

		# Unpack captured variables from %env into local slots
		times(count: captures:length(), worker: local Function(Int is uci){
			local String is cname: captures:get(index: uci, default: '');
			local IrType is cty: savedTypes:get(key: cname, default: IrType:I64);
			local Boolean is cArc: savedIsArc:get(key: cname, default: false);
			local String is fPtr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: '%env', structName: envStructName, fieldIndex: uci + 2));
			local String is loaded: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: loaded, slot: fPtr, ty: IrType:Ptr));
			b:localTypes:set(key: cname, value: cty);
			b:localIsArc:set(key: cname, value: cArc);
			b:localSpecTypes:set(key: cname, value: savedSpecTypes:get(key: cname, default: ''));
			if({ cname == ':' }, {
				local String is capSlot: '%cap__recv';
				b:localSlots:set(key: cname, value: capSlot);
				b:emit(inst: IrInst:Alloca(slot: capSlot, ty: cty));
				b:emit(inst: IrInst:Store(slot: capSlot, val: loaded, ty: cty));
			}, {
				if({ savedBoxed:has(key: cname) }, {
					local String is capSlot: '%cap_' . cname;
					b:localSlots:set(key: cname, value: capSlot);
					b:boxedLocals:set(key: cname, value: true);
					b:emit(inst: IrInst:Alloca(slot: capSlot, ty: IrType:Ptr));
					b:emit(inst: IrInst:Store(slot: capSlot, val: loaded, ty: IrType:Ptr));
				}, {
					b:localSlots:set(key: cname, value: loaded);
				});
			});
		});

		bindAnonParams(params: params);

		b:lowerFnBody(stmts: body, retTy: retTy);
		if({ !b:blkTerminated }, {
			b:emitReleaseOwnedLocals();
			b:emitPoolExit();
			if({ retTy == IrType:Void }, {
				b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			}, {
				local String is defVal: b:emitDefaultVal(ty: retTy);
				b:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: retTy));
			});
		});
		b:curPoolMark: '';
		b:mod:addFunction(fn: fn);
	}

	local Function is emitAnonEnvHelpers(
		String is envStructName,
		String is destroyName,
		String is srcFile,
		Array of String is captures,
		Map of String to Boolean is savedIsArc,
		Map of String to Boolean is savedBoxed
	){
		local IrFunction is dFn: IrFunction(name: destroyName, retType: IrType:Void);
		dFn:sourceFile: srcFile;
		dFn:line: b:currentLine;
		dFn:addParam(name: '%env', ty: IrType:Ptr);
		local IrBlock is dEntry: dFn:addBlock(label: 'entry');
		b:curFn: dFn;
		b:switchBlock(blk: dEntry);
		b:tmpCounter: 0;
		times(count: captures:length(), worker: local Function(Int is dci){
			local String is cname: captures:get(index: dci, default: '');
			local Boolean is cArc: savedIsArc:get(key: cname, default: false);
			if({ (cname == ':' && cArc) || savedBoxed:has(key: cname) }, {
				local String is dfPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: dfPtr, objPtr: '%env', structName: envStructName, fieldIndex: dci + 2));
				local String is dVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: dVal, slot: dfPtr, ty: IrType:Ptr));
				b:emit(inst: IrInst:Release(val: dVal));
			});
		});
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_release', argTypes: [IrType:Ptr], args: ['%env']));
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: dFn);

		local String is visitName: envStructName . '_visit';
		local IrFunction is vFn: IrFunction(name: visitName, retType: IrType:Void);
		vFn:sourceFile: srcFile;
		vFn:line: b:currentLine;
		vFn:addParam(name: '%env', ty: IrType:Ptr);
		vFn:addParam(name: '%cb', ty: IrType:Ptr);
		local IrBlock is vEntry: vFn:addBlock(label: 'entry');
		b:curFn: vFn;
		b:switchBlock(blk: vEntry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		times(count: captures:length(), worker: local Function(Int is vci){
			local String is cname: captures:get(index: vci, default: '');
			local Boolean is cArc: savedIsArc:get(key: cname, default: false);
			if({ (cname == ':' && cArc) || savedBoxed:has(key: cname) }, {
				local String is vfPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: vfPtr, objPtr: '%env', structName: envStructName, fieldIndex: vci + 2));
				local String is vVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: vVal, slot: vfPtr, ty: IrType:Ptr));
				local String is vAddr: b:nextTmp();
				b:emit(inst: IrInst:IrCast(dst: vAddr, val: vVal, fromType: IrType:Ptr, toType: IrType:I64));
				local String is vNz: b:nextTmp();
				b:emit(inst: IrInst:Cmp(dst: vNz, op: '!=', lhs: vAddr, rhs: '0', ty: IrType:I64));
				local String is vCallLbl: b:nextLabel(prefix: 'cvis_call');
				local String is vNextLbl: b:nextLabel(prefix: 'cvis_next');
				b:terminate(inst: IrInst:CondBr(cond: vNz, thenLabel: vCallLbl, elseLabel: vNextLbl));
				local IrBlock is vCallBlk: vFn:addBlock(label: vCallLbl);
				b:switchBlock(blk: vCallBlk);
				b:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%cb', argTypes: [IrType:I64], args: [vAddr]));
				b:terminate(inst: IrInst:Br(target: vNextLbl));
				local IrBlock is vNextBlk: vFn:addBlock(label: vNextLbl);
				b:switchBlock(blk: vNextBlk);
			});
		});
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: vFn);
		b:mod:addVisitEntry(destroyFn: destroyName, visitFn: visitName);
	}

	local Function of String is emitAnonClosureAlloc(
		String is fnName,
		String is envStructName,
		String is destroyName,
		Array of String is captures,
		[Parameter] is params
	){
		local String is envVal: 'null';
		local String is destroyPtr: 'null';
		if({ captures:length() > 0 }, {
			envVal: b:nextTmp();
			b:emit(inst: IrInst:AllocObj(dst: envVal, structName: envStructName, destroyFn: 'null'));
			times(count: captures:length(), worker: local Function(Int is oci){
				local String is cname: captures:get(index: oci, default: '');
				local String is oSlot: b:localSlots:get(key: cname, default: '');
				local IrType is oTy: b:localTypes:get(key: cname, default: IrType:I64);
				local Boolean is oArc: b:localIsArc:get(key: cname, default: false);
				if({ b:lazyLocalStateSlots:has(key: cname) }, {
					local String is _ensuredLazy: b:emitLoadLocal(name: cname, ty: oTy);
				});
				local String is dstPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: dstPtr, objPtr: envVal, structName: envStructName, fieldIndex: oci + 2));
				if({ cname == ':' || b:boxedLocals:has(key: cname) }, {
					local String is oVal: b:nextTmp();
					local IrType is loadTy: if({ cname == ':' }, { oTy }, { IrType:Ptr });
					b:emit(inst: IrInst:Load(dst: oVal, slot: oSlot, ty: loadTy));
					if({ oArc || b:boxedLocals:has(key: cname) }, {
						b:emit(inst: IrInst:Retain(val: oVal));
					});
					b:emit(inst: IrInst:Store(slot: dstPtr, val: oVal, ty: IrType:Ptr));
				}, {
					b:emit(inst: IrInst:Store(slot: dstPtr, val: oSlot, ty: IrType:Ptr));
				});
			});
			destroyPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: destroyPtr, globalName: destroyName));
		});

		local String is fnPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: fnPtr, globalName: fnName));
		local Int is reqArity: 0;
		times(count: params:length(), worker: local Function(Int is api){
			if({ !params:get(index: api):hasDefault }, { reqArity++; });
		});
		local String is arityV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: arityV, value: reqArity));
		local String is clsTmp: b:nextTmp();
		local [IrType] is cT: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I64];
		local [String] is cV: [fnPtr, envVal, destroyPtr, arityV];
		b:emit(inst: IrInst:IrCall(dst: clsTmp, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_closure_new_arity', argTypes: cT, args: cV));
		b:emitClaimPool(val: clsTmp);
		return clsTmp;
	}

	local Function of String is emitClosureCall(String is cObj, Expression is expr, CallData is call){
		local String is passedArityV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: passedArityV, value: call:args:length()));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'spec_rt_check_closure_arity', argTypes: [IrType:Ptr, IrType:I64], args: [cObj, passedArityV]
		));
		local String is fnPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 0));
		local String is fnPtrVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
		local String is envPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 1));
		local String is envVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
		local IrType is cRetTy: b:irTypeForSem(st: expr:getSemType());
		local [IrType] is cArgT: [IrType:Ptr];
		local [String] is cArgV: [envVal];
		local Int is cai: 0;
		while({ cai < call:args:length() }, {
			local NamedArg is cna: call:args:get(index: cai);
			local Expression is cav: cna:value;
			local IrType is caty: b:irTypeForSem(st: cav:getSemType());
			if({ caty == IrType:Void }, {
				caty: match(on: cav, when: [
					Expression:StringLit: local Function of IrType(String is s){ return IrType:Ptr; },
					Expression:ArrayLit: local Function of IrType([Expression] is items){ return IrType:Ptr; },
					Expression:MapLit: local Function of IrType([Expression] is keys, [Expression] is vals){ return IrType:Ptr; },
					Expression:AnonFn: local Function of IrType(Type is retT, [Parameter] is ps, [Statement] is bs){ return IrType:Ptr; },
					Expression:FloatLit: local Function of IrType(String is t){ return IrType:F64; },
					Expression:BoolLit: local Function of IrType(Boolean is b){ return IrType:I1; },
					else: { IrType:I64 }
				]);
			});
			cArgT:push(item: caty);
			cArgV:push(item: b:lowerExpr(expr: cav));
			cai++;
		});
		local Boolean is cHasDst: cRetTy != IrType:Void;
		local String is cDst: '';
		if({ cHasDst }, { cDst: b:nextTmp(); });
		b:emit(inst: IrInst:IndirectCall(dst: cDst, hasDst: cHasDst, retType: cRetTy, fnPtr: fnPtrVal, argTypes: cArgT, args: cArgV));
		b:emitCheckUnwindAfterCall(callee: '__indirect__');
		return cDst;
	}

	local Function of Boolean is isPathWithReceiver([String] is segs){
		if({ segs:length() < 2 }, { return false; });
		local String is s0: segs:get(index: 0);
		local String is s1: segs:get(index: 1);
		if({ s0 == ':' || b:localSlots:has(key: s0) }, { return true; });
		if({ b:heldFields:has(key: "{{b:currentClass}}:{{s0}}") || b:heldFields:has(key: "{{s0}}:{{s1}}") }, { return true; });
		return b:localSlots:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: s0) >= 0;
	}

	local Function of String is tryLowerSpecialOrClosureCall(Expression is expr, CallData is call){
		local String is nm: call:name;
		if({ nm == 'toBase' && call:target:getSemType():primitive() == Primitive:INT }, {
			local String is iv: b:lowerExpr(expr: call:target);
			local String is baseV: '10';
			local String is digV: '0';
			if({ call:args:length() >= 1 }, {
				local NamedArg is na0: call:args:get(index: 0);
				if({ na0:name == 'digits' }, { digV: b:lowerExpr(expr: na0:value); }, { baseV: b:lowerExpr(expr: na0:value); });
			});
			if({ call:args:length() >= 2 }, {
				local NamedArg is na1: call:args:get(index: 1);
				if({ na1:name == 'base' }, { baseV: b:lowerExpr(expr: na1:value); }, { digV: b:lowerExpr(expr: na1:value); });
			});
			local String is dst: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: dst, hasDst: true, retType: IrType:Ptr,
				callee: 'Str_intToBase', argTypes: [IrType:Ptr, IrType:I64, IrType:I64, IrType:I64],
				args: ['null', iv, baseV, digV]
			));
			return dst;
		});
		if({ b:isLazyCallExpr(expr: expr) }, {
			local IrType is lTy: b:irTypeForSem(st: expr:getSemType());
			return b:lowerLazyBodyVal(blkExpr: b:getLazyBodyExpr(expr: expr), expectedTy: lTy);
		});
		if({ nm == 'raiseError' && call:args:length() == 1 && b:clsQNameMap:has(key: 'Pool') }, {
			local NamedArg is rArg0: call:args:get(index: 0);
			local String is errObj: b:lowerExpr(expr: rArg0:value);
			local String is errAddr: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: errAddr, val: errObj, fromType: IrType:Ptr, toType: IrType:I64));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Pool_raisePendingError', argTypes: [IrType:Ptr, IrType:I64], args: ['null', errAddr]
			));
			if({ b:curInlineCatchLbl != '' }, {
				b:terminate(inst: IrInst:Br(target: b:curInlineCatchLbl));
				return '0';
			});
			b:emitUnwindCurrentFrame(recordFrame: false);
			return '0';
		});
		# Pluggable call lowerers (control flow, String, Array, Map, etc.)
		local Int is cli: 0;
		while({ cli < b:callLowerers:length() }, {
			local CallLowerer is cl: b:callLowerers:get(index: cli);
			if({ cl:matches(b: b, expr: expr, call: call) }, {
				return cl:lower(b: b, expr: expr, call: call);
			});
			cli++;
		});
		# Closure local variable call: fn(...)
		if({ call:isBareCall && b:localSlots:has(key: nm) && b:localTypes:get(key: nm, default: IrType:I64) == IrType:Ptr }, {
			local String is cObj: b:emitLoadLocal(name: nm, ty: IrType:Ptr);
			return emitClosureCall(cObj: cObj, expr: expr, call: call);
		});
		local String is recvType: call:target:getSemType():baseName();
		local Boolean is targetIsSelfCall: call:isBareCall || match(on: call:target, when: [
			Expression:Ident: local Function of Boolean(String is tname){ return tname == ':'; },
			else: { false }
		]);
		if({ targetIsSelfCall && b:localSlots:has(key: ':') && b:fieldSpecTypes:get(key: "{{b:currentClass}}:{{nm}}", default: '') == 'Function' }, {
			local IrStruct is curSt: b:mod:findStruct(name: b:currentClass);
			local Int is cfIdx: curSt:fieldIndex(name: nm);
			if({ cfIdx >= 0 }, {
				local String is selfObj: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
				local String is cfPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: cfPtr, objPtr: selfObj, structName: b:currentClass, fieldIndex: cfIdx));
				local String is cObj: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: cObj, slot: cfPtr, ty: IrType:Ptr));
				return emitClosureCall(cObj: cObj, expr: expr, call: call);
			});
		});
		if({ !targetIsSelfCall && recvType != '' }, {
			local String is recvStName: b:cStructName(qname: recvType);
			if({ b:fieldSpecTypes:get(key: "{{recvStName}}:{{nm}}", default: '') == 'Function' }, {
				local IrStruct is recvSt: b:mod:findStruct(name: recvStName);
				local Int is rfIdx: recvSt:fieldIndex(name: nm);
				if({ rfIdx >= 0 }, {
					local String is recvObj: b:lowerExpr(expr: call:target);
					local String is rfPtr: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: rfPtr, objPtr: recvObj, structName: recvStName, fieldIndex: rfIdx));
					local String is cObj: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: cObj, slot: rfPtr, ty: IrType:Ptr));
					return emitClosureCall(cObj: cObj, expr: expr, call: call);
				});
			});
		});
		return '__UNHANDLED__';
	}

	local Function of String is lowerConstructorCall(
		Expression is expr,
		CallData is call,
		String is pathCName,
		String is pathWithNm,
		Boolean is isVariantCtor,
		[IrType] is argTypes,
		[String] is argVals
	){
		local String is clsName: b:currentClass;
		if({ isVariantCtor }, {
			clsName: pathWithNm;
		}, {
			if({ pathCName != '' }, { clsName: b:cStructName(qname: pathCName); });
		});
		if({ b:mod:findStruct(name: clsName):name == '' }, {
			local String is resCName: b:cStructName(qname: expr:getSemType():baseName());
			if({ resCName != '' && b:mod:findStruct(name: resCName):name != '' }, {
				clsName: resCName;
			}, {
				if({ b:currentClass != '' && b:mod:findStruct(name: "{{b:currentClass}}_{{clsName}}"):name != '' }, {
					clsName: "{{b:currentClass}}_{{clsName}}";
				});
			});
		});
		local String is obj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: obj, structName: clsName, destroyFn: b:destroyFnFor(structName: clsName)));
		argTypes:push(item: IrType:Ptr);
		argVals:push(item: obj);
		local String is ctorSuf: if({ call:overloadIndex > 0 }, { "_{{(call:overloadIndex + 1)}}" }, { '' });
		local String is ctorKey: "{{clsName}}_init{{ctorSuf}}";
		if({ !b:methodParams:has(key: ctorKey) }, {
			local String is qLookup: clsName;
			local String is exprBase: expr:getSemType():baseName();
			if({ exprBase != '' && b:clsMap:has(key: exprBase) }, {
				qLookup: exprBase;
			});
			local String is parentInit: b:findParentMethodImpl(clsName: qLookup, methodName: 'init', suffix: ctorSuf);
			if({ parentInit != '' }, {
				if({ !b:methodParams:has(key: clsName . '_init') && b:mod:findStruct(name: clsName):name != '' }, {
					b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: clsName . '_init', argTypes: [IrType:Ptr], args: [obj]));
				});
				ctorKey: parentInit;
			}, {
				if({ call:args:length() == 0 && b:mod:findStruct(name: clsName):name != '' }, {
					ctorKey: clsName . '_init';
				});
			});
		});
		if({ b:variadicFieldInitFns:has(key: ctorKey) }, {
			emitUnwrappedFieldAssigns(obj: obj, structName: clsName, callArgs: call:args);
			b:emitClaimPool(val: obj);
			return obj;
		});
		local Expression is prevCtorCallExpr: b:currentCallExpr;
		b:currentCallExpr: expr;
		lowerCallArgs(fnKey: ctorKey, callArgs: call:args, argTypes: argTypes, argVals: argVals);
		b:currentCallExpr: prevCtorCallExpr;
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: ctorKey, argTypes: argTypes, args: argVals));
		b:emitCheckUnwindAfterCall(callee: ctorKey);
		b:emitClaimPool(val: obj);
		return obj;
	}

	local Function of String is resolveCollidingRecvStruct(Expression is target, String is recvType, String is recvStruct){
		local String is res: recvStruct;
		match(on: target, when: [
			Expression:FieldAccess: local Function(Expression is objExpr, String is _mem){
				local String is objBase: objExpr:getSemType():baseName();
				local String is objKey: if({ objBase != '' }, { b:cStructName(qname: objBase) }, { '' });
				if({ objKey != '' && !b:clsMap:has(key: objKey) && b:structToQName:has(key: objKey) }, {
					objKey: b:structToQName:get(key: objKey, default: objKey);
				});
				if({ objKey == '' || !b:clsMap:has(key: objKey) }, {
					match(on: objExpr, when: [
						Expression:FieldAccess: local Function(Expression is innerObj, String is _im){
							local String is innerBase: innerObj:getSemType():baseName();
							if({ innerBase != '' }, { objKey: b:cStructName(qname: innerBase); });
						},
						Expression:Path: local Function([String] is segs){
							if({ segs:length() >= 2 }, {
								local String is rname: segs:get(index: 0);
								if({ b:localSpecTypes:has(key: rname) }, {
									objKey: b:cStructName(qname: b:localSpecTypes:get(key: rname, default: ''));
								}, {
									objKey: b:currentClass;
								});
							});
						}
					], default: {});
					if({ objKey != '' && !b:clsMap:has(key: objKey) && b:structToQName:has(key: objKey) }, {
						objKey: b:structToQName:get(key: objKey, default: objKey);
					});
				});
				if({ b:clsMap:has(key: objKey) }, {
					local ClassInfo is objCls: b:clsMap:get(key: objKey, default: ClassInfo(name: '', baseClass: '', members: []));
					local String is resolvedRecv: b:resolveCollidingInScope(scopeCls: objCls, bareName: recvType);
					if({ resolvedRecv != '' }, { res: resolvedRecv; });
				});
			},
			Expression:Path: local Function([String] is segments){
				if({ segments:length() >= 2 }, {
					local String is rootName: segments:get(index: 0);
					local String is curKey: b:currentClass;
					if({ b:localSpecTypes:has(key: rootName) }, {
						curKey: b:cStructName(qname: b:localSpecTypes:get(key: rootName, default: ''));
					});
					if({ !b:clsMap:has(key: curKey) && b:structToQName:has(key: curKey) }, {
						curKey: b:structToQName:get(key: curKey, default: curKey);
					});
					if({ b:clsMap:has(key: curKey) }, {
						local ClassInfo is rootCls: b:clsMap:get(key: curKey, default: ClassInfo(name: '', baseClass: '', members: []));
						local String is resolvedRecv: b:resolveCollidingInScope(scopeCls: rootCls, bareName: recvType);
						if({ resolvedRecv != '' }, { res: resolvedRecv; });
					});
				});
			}
		], default: {});
		return res;
	}

	local Function of String is emitVtableOrDirectCall(
		Int is vslot,
		String is recvStruct,
		String is dirCallee,
		IrType is callRetTy,
		IrType is retTy,
		[IrType] is argTypes,
		[String] is argVals
	){
		local Boolean is hasDst: callRetTy != IrType:Void;
		local String is dst: '';
		if({ hasDst }, { dst: b:nextTmp(); });
		if({ vslot >= 0 }, {
			local String is recvPtr: if({ argVals:length() > 0 }, { argVals:get(index: 0) }, { 'null' });
			if({ recvPtr == 'null' }, {
				b:emit(inst: IrInst:IrCall(dst: dst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
				b:emitCheckUnwindAfterCall(callee: dirCallee);
			}, {
				local String is resSlot: '';
				if({ hasDst }, {
					resSlot: b:nextTmp();
					b:emit(inst: IrInst:Alloca(slot: resSlot, ty: callRetTy));
				});
				local String is isNonNull: b:nextTmp();
				b:emit(inst: IrInst:Cmp(dst: isNonNull, op: '!=', lhs: recvPtr, rhs: 'null', ty: IrType:Ptr));
				local String is vtLbl: b:nextLabel(prefix: 'vt_call');
				local String is dirLbl: b:nextLabel(prefix: 'dir_call');
				local String is endLbl: b:nextLabel(prefix: 'vt_end');
				b:terminate(inst: IrInst:CondBr(cond: isNonNull, thenLabel: vtLbl, elseLabel: dirLbl));

				local IrBlock is vtBlk: b:curFn:addBlock(label: vtLbl);
				b:switchBlock(blk: vtBlk);
				local String is vtPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: recvPtr, structName: recvStruct, fieldIndex: 1));
				local String is vtBase: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: vtBase, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is slotPtr: b:nextTmp();
				b:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: vslot));
				local String is fnPtr: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
				local String is vtDst: '';
				if({ hasDst }, { vtDst: b:nextTmp(); });
				b:emit(inst: IrInst:IndirectCall(dst: vtDst, hasDst: hasDst, retType: callRetTy, fnPtr: fnPtr, argTypes: argTypes, args: argVals));
				if({ hasDst }, {
					b:emit(inst: IrInst:Store(slot: resSlot, val: vtDst, ty: callRetTy));
				});
				b:terminate(inst: IrInst:Br(target: endLbl));

				local IrBlock is dirBlk: b:curFn:addBlock(label: dirLbl);
				b:switchBlock(blk: dirBlk);
				local String is dirDst: '';
				if({ hasDst }, { dirDst: b:nextTmp(); });
				b:emit(inst: IrInst:IrCall(dst: dirDst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
				if({ hasDst }, {
					b:emit(inst: IrInst:Store(slot: resSlot, val: dirDst, ty: callRetTy));
				});
				b:terminate(inst: IrInst:Br(target: endLbl));

				local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
				b:switchBlock(blk: endBlk);
				if({ hasDst }, {
					b:emit(inst: IrInst:Load(dst: dst, slot: resSlot, ty: callRetTy));
				});
				b:emitCheckUnwindAfterCall(callee: dirCallee);
			});
		}, {
			b:emit(inst: IrInst:IrCall(dst: dst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
			b:emitCheckUnwindAfterCall(callee: dirCallee);
		});
		if({ callRetTy != retTy && hasDst }, {
			dst: b:castIfNeeded(val: dst, fromTy: callRetTy, toTy: retTy);
		});
		return dst;
	}

	Function of String is lowerCall(Expression is expr, CallData is call){
		local String is specialRes: tryLowerSpecialOrClosureCall(expr: expr, call: call);
		if({ specialRes != '__UNHANDLED__' }, { return specialRes; });

		local String is nm: call:name;
		local String is recvType: call:target:getSemType():baseName();
		local IrType is retTy: b:irTypeForSem(st: expr:getSemType());
		local [IrType] is argTypes: [];
		local [String] is argVals: [];

		local String is calleeName: match(on: call:target, when: [
			Expression:Ident: local Function of String(String is tname){
				if({ tname != ':' && b:localSlots:has(key: tname) && recvType != '' }, {
					return "{{b:cStructName(qname: recvType)}}_{{nm}}";
				});
				local Boolean is isSelfField: b:localSlots:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: tname) >= 0;
				if({ tname != ':' && !b:localSlots:has(key: tname) && isSelfField && recvType != '' }, {
					return "{{b:cStructName(qname: recvType)}}_{{nm}}";
				});
				if({ tname != ':' && !b:localSlots:has(key: tname) }, {
					return "{{b:cStructName(qname: tname)}}_{{nm}}";
				});
				return "{{b:currentClass}}_{{nm}}";
			},
			Expression:Path: local Function of String([String] is segs){
				if({ isPathWithReceiver(segs: segs) && recvType != '' }, {
					return "{{b:cStructName(qname: recvType)}}_{{nm}}";
				});
				if({ segs:length() > 0 }, {
					return segs:get(index: segs:length() - 1) . '_' . nm;
				});
				return "{{b:currentClass}}_{{nm}}";
			}
		], default: {
			if({ recvType != '' }, { return "{{b:cStructName(qname: recvType)}}_{{nm}}"; });
			return "{{b:currentClass}}_{{nm}}";
		});

		# Receiver: ':' or local variable, else static class Path (or held field receiver)
		local Boolean is hasRecv: match(on: call:target, when: [
			Expression:Ident: local Function of Boolean(String is tname){
				local Boolean is isSelfField: b:localSlots:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: tname) >= 0;
				if({ tname == ':' || b:localSlots:has(key: tname) || isSelfField }, {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: b:lowerExpr(expr: call:target));
					return true;
				});
				return false;
			},
			Expression:Path: local Function of Boolean([String] is segs){
				if({ isPathWithReceiver(segs: segs) }, {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: b:lowerExpr(expr: call:target));
					return true;
				});
				return false;
			}
		], default: {
			argTypes:push(item: IrType:Ptr);
			argVals:push(item: b:lowerExpr(expr: call:target));
			return true;
		});

		local String is staticTargetName: '';
		if({ !hasRecv }, {
			local String is pathCName: '';
			local String is pathWithNm: '';
			match(on: call:target, when: [
				Expression:Ident: local Function(String is tname){
					if({ tname != ':' && !b:localSlots:has(key: tname) }, {
						pathCName: tname;
						pathWithNm: "{{tname}}_{{nm}}";
					});
				},
				Expression:Path: local Function([String] is segs){
					pathCName: Array(segs):join(separator: '_');
					if({ pathCName != '' }, { pathWithNm: "{{pathCName}}_{{nm}}"; });
				}
			], default: {});
			staticTargetName: pathCName;
			local Boolean is isVariantCtor: (pathWithNm != '') && (b:mod:findStruct(name: pathWithNm):name != '');
			if({ nm == 'init' || isVariantCtor }, {
				return lowerConstructorCall(
					expr: expr, call: call, pathCName: pathCName, pathWithNm: pathWithNm,
					isVariantCtor: isVariantCtor, argTypes: argTypes, argVals: argVals
				);
			});
		});

		if({ call:bareProvider != '' }, {
			local String is provStruct: b:cStructName(qname: call:bareProvider);
			if({ b:mod:findStruct(name: provStruct):name != '' }, {
				local String is provObj: emitImportFieldOrAlloc(provStruct: provStruct, rawName: call:bareProvider);
				argTypes: [IrType:Ptr];
				argVals: [provObj];
				hasRecv: true;
				recvType: call:bareProvider;
				calleeName: "{{provStruct}}_{{nm}}";
			});
		});

		if({ !hasRecv && !b:heldMethods:has(key: calleeName) }, {
			local String is provStruct: '';
			if({ staticTargetName != '' }, {
				provStruct: b:cStructName(qname: staticTargetName);
				if({ b:mod:findStruct(name: provStruct):name == '' && b:clsQNameMap:has(key: staticTargetName) }, {
					provStruct: b:cStructName(qname: b:clsQNameMap:get(key: staticTargetName, default: staticTargetName));
				});
			});
			if({ provStruct != '' && b:mod:findStruct(name: provStruct):name != '' }, {
				local String is provObj: emitImportFieldOrAlloc(provStruct: provStruct, rawName: staticTargetName);
				argTypes:push(item: IrType:Ptr);
				argVals:push(item: provObj);
			}, {
				argTypes:push(item: IrType:Ptr);
				argVals:push(item: 'null');
			});
		});

		return dispatchResolvedCall(
			expr: expr, call: call, nm: nm, calleeName: calleeName, hasRecv: hasRecv,
			recvType: recvType, staticTargetName: staticTargetName, retTy: retTy,
			argTypes: argTypes, argVals: argVals
		);
	}

	local Function of String is dispatchResolvedCall(
		Expression is expr,
		CallData is call,
		String is nm,
		String is calleeName,
		Boolean is hasRecv,
		String is recvType,
		String is staticTargetName,
		IrType is retTy,
		[IrType] is argTypes,
		[String] is argVals
	){
		local String is fullCallee: calleeName;
		if({ call:overloadIndex > 0 }, {
			fullCallee: "{{fullCallee}}_{{(call:overloadIndex + 1)}}";
		});
		local Int is vslot: -1;
		local String is dirCallee: fullCallee;
		local String is recvStruct: b:currentClass;
		local String is ovSuf: if({ call:overloadIndex > 0 }, { "_{{(call:overloadIndex + 1)}}" }, { '' });
		if({ !hasRecv && staticTargetName != '' && !b:heldMethods:has(key: fullCallee) && !b:methodParams:has(key: dirCallee) }, {
			local String is stStruct: b:cStructName(qname: staticTargetName);
			if({ b:mod:findStruct(name: stStruct):name == '' && b:clsQNameMap:has(key: staticTargetName) }, {
				stStruct: b:cStructName(qname: b:clsQNameMap:get(key: staticTargetName, default: staticTargetName));
			});
			local String is parentStFn: b:findParentMethodImpl(clsName: stStruct, methodName: nm, suffix: ovSuf);
			if({ parentStFn != 'null' && parentStFn != '' }, {
				dirCallee: parentStFn;
			});
		});
		if({ hasRecv && nm != 'init' && nm != 'destroy' && !b:heldMethods:has(key: fullCallee) }, {
			local Boolean is isSelfTarget: match(on: call:target, when: [
				Expression:Ident: local Function of Boolean(String is tname){ return tname == ':'; },
				else: { false }
			]);
			if({ (!isSelfTarget || call:bareProvider != '') && recvType != '' }, {
				recvStruct: b:cStructName(qname: recvType);
				if({ b:mod:findStruct(name: recvStruct):name == '' && b:clsQNameMap:has(key: recvType) }, {
					recvStruct: b:cStructName(qname: b:clsQNameMap:get(key: recvType, default: recvType));
				});
				if({ b:mod:findStruct(name: recvStruct):name == '' && b:collidingNames:has(key: recvType) }, {
					recvStruct: resolveCollidingRecvStruct(target: call:target, recvType: recvType, recvStruct: recvStruct);
				});
			});
			local String is recvBase: b:specBaseMap:get(key: recvStruct, default: '');
			if({ recvBase == '' }, { recvBase: b:specBaseMap:get(key: recvType, default: ''); });
			local Boolean is finalContainerRecv: recvBase == 'Map' || recvBase == 'Array';
			local Boolean is isBuiltinRecv: recvStruct == 'String' || recvStruct == 'Str' || recvStruct == 'Array'
				|| recvStruct == 'Map' || recvStruct == 'Math' || recvStruct == 'List';
			if({ !isBuiltinRecv && !finalContainerRecv }, {
				local IrStruct is rst: b:mod:findStruct(name: recvStruct);
				local String is vkey: if({ call:overloadIndex > 0 }, { "{{nm}}_{{(call:overloadIndex + 1)}}" }, { nm });
				vslot: rst:vtableSlot(mname: vkey);
				if({ vslot >= 0 && vslot < rst:vtableFns:length() }, {
					local String is vtFn: rst:vtableFns:get(index: vslot);
					if({ vtFn != '' && vtFn != 'null' }, { dirCallee: vtFn; });
				}, {
					if({ !b:methodParams:has(key: dirCallee) }, {
						local String is directRecvFn: "{{recvStruct}}_{{nm}}{{ovSuf}}";
						if({ b:methodParams:has(key: directRecvFn) }, {
							dirCallee: directRecvFn;
						}, {
							local String is parentFn: b:findParentMethodImpl(clsName: recvStruct, methodName: nm, suffix: ovSuf);
							if({ parentFn != 'null' && parentFn != '' }, { dirCallee: parentFn; });
						});
					});
				});
			}, {
				if({ !b:methodParams:has(key: dirCallee) }, {
					local String is parentFn: b:findParentMethodImpl(clsName: recvStruct, methodName: nm, suffix: ovSuf);
					if({ parentFn != 'null' && parentFn != '' }, { dirCallee: parentFn; });
				});
			});
		});

		local Expression is prevCallExpr: b:currentCallExpr;
		b:currentCallExpr: expr;
		lowerCallArgs(fnKey: dirCallee, callArgs: call:args, argTypes: argTypes, argVals: argVals);
		b:currentCallExpr: prevCallExpr;

		local IrType is callRetTy: retTy;
		if({ b:methodRetTypes:has(key: dirCallee) }, {
			callRetTy: b:methodRetTypes:get(key: dirCallee, default: retTy);
		});
		return emitVtableOrDirectCall(
			vslot: vslot, recvStruct: recvStruct, dirCallee: dirCallee,
			callRetTy: callRetTy, retTy: retTy, argTypes: argTypes, argVals: argVals
		);
	}

	local Function of String is emitImportFieldOrAlloc(String is provStruct, String is rawName){
		if({ b:mod:findStruct(name: provStruct):fieldNames:length() <= 2 }, {
			return 'null';
		});
		if({ b:clsMap:has(key: provStruct) }, {
			local ClassInfo is pcls: b:clsMap:get(key: provStruct, default: ClassInfo(name: '', baseClass: '', members: []));
			if({ b:bindings:isSysinternal(cls: pcls) }, {
				return 'null';
			});
		});
		if({ b:currentClass != '' && b:localSlots:has(key: ':') }, {
			local IrStruct is curSt: b:mod:findStruct(name: b:currentClass);
			local Int is impIdx: curSt:fieldIndex(name: '_import_' . provStruct);
			if({ impIdx < 0 && rawName != '' }, {
				impIdx: curSt:fieldIndex(name: '_import_' . rawName);
			});
			if({ impIdx >= 0 }, {
				local String is selfPtr: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
				local String is fPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: selfPtr, structName: b:currentClass, fieldIndex: impIdx));
				local String is fVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fVal, slot: fPtr, ty: IrType:Ptr));
				return fVal;
			});
		});
		local String is provObj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: provObj, structName: provStruct, destroyFn: b:destroyFnFor(structName: provStruct)));
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: provStruct . '_init', argTypes: [IrType:Ptr], args: [provObj]));
		b:emitClaimPool(val: provObj);
		return provObj;
	}

	Function of Boolean is stmtsCallMethod([Statement] is stmts, String is methodName){
		local Int is si: 0;
		while({ si < stmts:length() }, {
			local Boolean is hit: match(on: stmts:get(index: si), when: [
				Statement:Expr: local Function of Boolean(Expression is e){ return exprCallsMethod(expr: e, methodName: methodName); },
				Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is _n, Expression is initE, Boolean is hasI){
					return if({ hasI }, { exprCallsMethod(expr: initE, methodName: methodName) }, { false });
				},
				Statement:Assign: local Function of Boolean(Expression is _t, Expression is v){ return exprCallsMethod(expr: v, methodName: methodName); },
				Statement:Return: local Function of Boolean(Expression is e, Boolean is hasE){
					return if({ hasE }, { exprCallsMethod(expr: e, methodName: methodName) }, { false });
				},
				else: { false }
			]);
			if({ hit }, { return true; });
			si++;
		});
		return false;
	}

	local Function of Boolean is exprCallsMethod(Expression is expr, String is methodName){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				if({ cd:name == methodName }, { return true; });
				if({ exprCallsMethod(expr: cd:target, methodName: methodName) }, { return true; });
				local Int is ai: 0;
				while({ ai < cd:args:length() }, {
					if({ exprCallsMethod(expr: cd:args:get(index: ai):value, methodName: methodName) }, { return true; });
					ai++;
				});
				return false;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				return stmtsCallMethod(stmts: bd, methodName: methodName);
			},
			else: { false }
		]);
	}

	local Function is emitUnwrappedFieldAssigns(String is obj, String is structName, [NamedArg] is callArgs){
		if({ callArgs:length() == 0 }, { return; });
		local IrStruct is st: b:mod:findStruct(name: structName);
		if({ st:name == '' }, { return; });
		local Int is ai: 0;
		while({ ai < callArgs:length() }, {
			local NamedArg is na: callArgs:get(index: ai);
			if({ na:name != '' }, {
				local Int is fidx: st:fieldIndex(name: na:name);
				if({ fidx >= 2 }, {
					local String is fSpec: b:fieldSpecTypes:get(key: "{{structName}}:{{na:name}}", default: '');
					local SemType is argSem: na:value:getSemType();
					local String is argSpec: argSem:toKey();
					local String is fBase: b:baseTypeName(t: fSpec);
					local String is aBase: argSem:baseName();
					local Boolean is isAnonVal: match(on: na:value, when: [
						Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
						else: { false }
					]);
					local Boolean is baseMatch: fBase != '' && aBase != '' && (fBase == aBase || fBase:startsWith(prefix: aBase . '__'));
					local Boolean is fnMatch: fBase == 'Function' && (isAnonVal || argSem:isFunction());
					if({ fSpec == argSpec || baseMatch || fnMatch }, {
						local IrType is fty: st:fieldTypes:get(index: fidx);
						local IrType is aty: b:irTypeForSem(st: argSem);
						if({ aty == IrType:Void }, { aty: fty; });
						local String is val: b:lowerExpr(expr: na:value);
						if({ aty != fty }, {
							val: b:castIfNeeded(val: val, fromTy: aty, toTy: fty);
						});
						local String is fPtr: b:nextTmp();
						b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: obj, structName: structName, fieldIndex: fidx));
						if({ st:fieldIsArc:get(index: fidx) }, {
							b:emit(inst: IrInst:Retain(val: val));
							local String is oldVal: b:nextTmp();
							b:emit(inst: IrInst:Load(dst: oldVal, slot: fPtr, ty: IrType:Ptr));
							b:emitClaimPool(val: oldVal);
						});
						b:emit(inst: IrInst:Store(slot: fPtr, val: val, ty: fty));
					});
				});
			});
			ai++;
		});
	}

	Function is lowerCallArgs(String is fnKey, [NamedArg] is callArgs, [IrType] is argTypes, [String] is argVals){
		local Expression is callExprForDefaults: b:currentCallExpr;
		if({ !b:methodParams:has(key: fnKey) }, {
			local Int is ai: 0;
			local String is calleeMask: b:methodParamPtrMask:get(key: fnKey, default: '');
			while({ ai < callArgs:length() }, {
				local NamedArg is na2: callArgs:get(index: ai);
				local Expression is av: na2:value;
				local IrType is aty: b:irTypeForSem(st: av:getSemType());
				if({ aty == IrType:Void }, { aty: IrType:I64; });
				local String is aval: b:lowerExpr(expr: av);
				if({ ai < calleeMask:length() && calleeMask:charAt(index: ai, default: '0') == '1' }, {
					if({ aty != IrType:Ptr }, {
						aval: b:castIfNeeded(val: aval, fromTy: aty, toTy: IrType:Ptr);
						aty: IrType:Ptr;
					});
				});
				argTypes:push(item: aty);
				argVals:push(item: aval);
				ai++;
			});
			return;
		});
		local [Parameter] is emptyParams: [];
		local [Parameter] is params: b:methodParams:get(key: fnKey, default: emptyParams);
		local Int is pi: 0;
		while({ pi < params:length() }, {
			local Parameter is p: params:get(index: pi);
			if({ p:isVariadic }, {
				lowerVariadicArg(p: p, pi: pi, params: params, callArgs: callArgs, argTypes: argTypes, argVals: argVals);
			}, {
				lowerSingleCallArg(
					fnKey: fnKey, p: p, pi: pi, params: params, callArgs: callArgs,
					callExprForDefaults: callExprForDefaults, argTypes: argTypes, argVals: argVals
				);
			});
			pi++;
		});
	}

	local Function is lowerVariadicArg(
		Parameter is p,
		Int is pi,
		[Parameter] is params,
		[NamedArg] is callArgs,
		[IrType] is argTypes,
		[String] is argVals
	){
		if({ p:paramType:name == 'Array' || b:specBaseMap:get(key: p:paramType:name, default: '') == 'Array' }, {
			local [Expression] is vItems: [];
			while([Int is vi: pi], { vi < callArgs:length() }, {
				local NamedArg is vna: callArgs:get(index: vi);
				if({ vna:name == '' }, {
					vItems:push(item: vna:value);
				});
				vi++;
			});
			local Expression is arrExpr: Expression:ArrayLit(items: vItems);
			arrExpr:setSemType(st: SemTypes:fromAstType(t: p:paramType));
			argTypes:push(item: IrType:Ptr);
			argVals:push(item: b:lowerExpr(expr: arrExpr));
			return;
		});
		if({ callArgs:length() == pi + 1 }, {
			local NamedArg is lastNa: callArgs:get(index: pi);
			if({ lastNa:name == '' || lastNa:name == p:name }, {
				local SemType is lSem: lastNa:value:getSemType();
				local Boolean is isMapExpr: lSem:isMap() || b:isMapRecvType(specType: lSem:baseName());
				if({ !isMapExpr }, {
					match(on: lastNa:value, when: [
						Expression:Ident: local Function(String is idName){
							isMapExpr: b:isMapRecvType(specType: b:localSpecTypes:get(key: idName, default: ''));
						},
						else: {}
					]);
				});
				if({ isMapExpr }, {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: b:lowerExpr(expr: lastNa:value));
					return;
				});
			});
		});
		local Map of String to Boolean is fixedNames: Map();
		times(count: pi, worker: local Function(Int is fni){
			fixedNames:set(key: params:get(index: fni):name, value: true);
		});
		local [Expression] is vKeys: [];
		local [Expression] is vVals: [];
		times(count: callArgs:length(), worker: local Function(Int is vi){
			local NamedArg is vna: callArgs:get(index: vi);
			if({ vna:name != '' && !fixedNames:has(key: vna:name) }, {
				local Expression is kExpr: Expression:StringLit(value: vna:name);
				kExpr:setSemType(st: SemTypes:STRING);
				vKeys:push(item: kExpr);
				vVals:push(item: vna:value);
			});
		});
		local Expression is mapExpr: Expression:MapLit(keys: vKeys, values: vVals);
		mapExpr:setSemType(st: SemTypes:fromAstType(t: p:paramType));
		argTypes:push(item: IrType:Ptr);
		argVals:push(item: b:lowerExpr(expr: mapExpr));
	}

	local Function of IrType is inferFallbackArgType(Expression is e, IrType is fallback){
		return match(on: e, when: [
			Expression:StringLit: local Function of IrType(String is _s){ return IrType:Ptr; },
			Expression:ArrayLit: local Function of IrType([Expression] is _items){ return IrType:Ptr; },
			Expression:MapLit: local Function of IrType([Expression] is _keys, [Expression] is _vals){ return IrType:Ptr; },
			Expression:AnonFn: local Function of IrType(Type is _retT, [Parameter] is _ps, [Statement] is _bs){ return IrType:Ptr; },
			Expression:FloatLit: local Function of IrType(String is _t){ return IrType:F64; },
			Expression:BoolLit: local Function of IrType(Boolean is _b){ return IrType:I1; },
			Expression:NumberLit: local Function of IrType(Int is _i, String is _t){ return IrType:I64; },
			else: { fallback }
		]);
	}

	local Function is lowerSingleCallArg(
		String is fnKey,
		Parameter is p,
		Int is pi,
		[Parameter] is params,
		[NamedArg] is callArgs,
		Expression is callExprForDefaults,
		[IrType] is argTypes,
		[String] is argVals
	){
		local IrType is pty: b:irTypeFor(specType: p:paramType:name);
		if({ pty == IrType:Void }, { pty: IrType:Ptr; });
		local Boolean is found: false;
		local Int is ai: 0;
		local NamedArg is matched: NamedArg(name: '', value: Expression:Unknown);
		while({ ai < callArgs:length() && !found }, {
			local NamedArg is na: callArgs:get(index: ai);
			if({ na:name == p:name || (na:name == '' && ai == pi) }, {
				matched: na;
				found: true;
			});
			ai++;
		});
		if({ !found && pi < callArgs:length() }, {
			local NamedArg is posNa: callArgs:get(index: pi);
			local Boolean is matchesOtherParam: false;
			if({ posNa:name != '' }, {
				local Int is opi: 0;
				while({ opi < params:length() && !matchesOtherParam }, {
					if({ params:get(index: opi):name == posNa:name }, { matchesOtherParam: true; });
					opi++;
				});
			});
			if({ !matchesOtherParam }, {
				matched: posNa;
				found: true;
			});
		});
		local String is aval: '';
		local IrType is aty: pty;
		if({ found }, {
			local Expression is av: matched:value;
			aty: b:irTypeForSem(st: av:getSemType());
			if({ aty == IrType:Void }, { aty: inferFallbackArgType(e: av, fallback: pty); });
			aval: b:lowerExpr(expr: av);
			if({ p:paramType:isUnion() }, {
				aval: b:emitPackUnionIfNeeded(val: aval, valTy: aty, srcSem: av:getSemType(), targetSem: SemTypes:fromAstType(t: p:paramType));
				aty: IrType:Ptr;
			});
		}, {
			if({ p:hasDefault }, {
				b:currentCallExpr: callExprForDefaults;
				aty: b:irTypeForSem(st: p:defaultExpr:getSemType());
				if({ aty == IrType:Void }, { aty: inferFallbackArgType(e: p:defaultExpr, fallback: pty); });
				local ClassInfo is savedDefCls: b:currentClassInfo;
				if({ b:methodOwnerCls:has(key: fnKey) }, {
					b:currentClassInfo: b:methodOwnerCls:get(key: fnKey, default: savedDefCls);
				});
				aval: b:lowerExpr(expr: p:defaultExpr);
				b:currentClassInfo: savedDefCls;
				if({ p:paramType:isUnion() }, {
					aval: b:emitPackUnionIfNeeded(val: aval, valTy: aty, srcSem: p:defaultExpr:getSemType(), targetSem: SemTypes:fromAstType(t: p:paramType));
					aty: IrType:Ptr;
				});
			}, {
				if({ pty == IrType:Ptr && p:paramType:name != 'Function' }, {
					b:addError(msg: "Missing required pointer argument '{{p:name}}'.");
				});
				aval: b:emitDefaultVal(ty: pty);
				aty: pty;
			});
		});
		if({ aty != pty }, {
			aval: b:castIfNeeded(val: aval, fromTy: aty, toTy: pty);
		});
		argTypes:push(item: pty);
		argVals:push(item: aval);
	}

}
