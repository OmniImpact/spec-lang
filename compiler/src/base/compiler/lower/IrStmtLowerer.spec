#! Package base:compiler:lower
#! Extracted helper class for IrBuilder (IrStmtLowerer).

Class is IrStmtLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [IrBuilder, PathFieldTarget]],
		['base', 'compiler', 'ast', [ClassInfo, Member, Parameter, Primitive, Type, SemType, Statement, Expression, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrFunction, IrStruct]],
		['base', 'struct', [Map]]
	];

	IrBuilder is b;

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	local Function is emitWrongOsStub(IrFunction is fn, IrType is retTy){
		local IrBlock is stubEntry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: stubEntry);
		if { retTy == IrType:Void } then {
			b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		} else {
			b:terminate(inst: IrInst:Ret(hasVal: true, val: b:emitDefaultVal(ty: retTy), ty: retTy));
		}
		b:mod:addFunction(fn: fn);
	}

	local Function is resetMethodLoweringState(IrFunction is fn, IrBlock is entry){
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
	}

	Function is buildMethod(ClassInfo is cls, Member is m, String is fnName){
		local IrType is retTy: b:methodReturnType(mt: m:memberType);
		local Boolean is isHeldMethod: m:hasModifier(kw: Keyword:HELD);
		local Boolean is isInstanceInit: m:name == 'init' && !isHeldMethod;
		local String is actualFnName: if({ isInstanceInit }, { fnName . '__body' }, { fnName });
		if { isInstanceInit } then {
			buildInitWrapper(cls: cls, m: m, fnName: fnName, bodyFnName: actualFnName);
		}
		local IrFunction is fn: (name: actualFnName, retType: retTy);
		fn:isCAbi: cls:isSysAbi() && isHeldMethod && !m:isAbstract;
		fn:sysAbiOs: cls:sysAbiTargetOs();
		fn:sourceFile: cls:sourceFile;
		fn:line: m:line;
		b:currentLine: m:line;
		b:currentMethod: m:name;
		if { !isHeldMethod } then {
			fn:addParam(name: '%self', ty: IrType:Ptr);
		}
		local Int is pi: 0;
		while { pi < m:params:length() } {
			local Parameter is p: m:params:get(index: pi);
			fn:addParam(name: '%p_' . p:name, ty: b:irTypeForNode(t: p:paramType));
			pi++;
		}

		local String is osScope: cls:osScopedNamespaceTarget();
		if { (!b:preserveAllOsBodies || cls:sysAbiTargetOs() != '') && osScope != '' && osScope != b:effectiveTargetOs() } then {
			emitWrongOsStub(fn: fn, retTy: retTy);
			return;
		}

		local IrBlock is entry: fn:addBlock(label: 'entry');
		resetMethodLoweringState(fn: fn, entry: entry);

		local Map of Boolean is decls: Map();
		times m:params:length() { (Int is dpi)
			local Parameter is dp: m:params:get(index: dpi);
			decls:set(key: dp:name, value: true);
		}
		b:collectDeclNamesInStmts(stmts: m:body, decls: decls);
		b:collectAllAnonCapturesInStmts(stmts: m:body, decls: decls, out: b:capturedNames);
		b:splitByValCaptures(stmts: m:body);
		local Type is retTypeNodeM: b:methodReturnTypeNode(mt: m:memberType);
		b:curFnRetIsArc: b:isArcTypeNode(t: retTypeNodeM);
		b:curFnRetSem: SemTypes:fromAstType(t: retTypeNodeM);
		b:localSemTypes: Map();
		b:curFnErrHandlerCallee: '';
		b:curFnErrHandlerClass: '';
		b:curFnErrPushedSlot: '';
		b:emitPoolEnter();
		b:emitDeferFrameEnter(bodyStmts: m:body);

		if { !isHeldMethod } then {
			# Bind ':' receiver into stack slot
			b:localSlots:set(key: ':', value: '%self_slot');
			b:localTypes:set(key: ':', value: IrType:Ptr);
			b:localIsArc:set(key: ':', value: !b:isUnmanagedClass);
			b:localSemTypes:set(key: ':', value: SemTypes:named(name: b:currentClass));
			b:emit(inst: IrInst:Alloca(slot: '%self_slot', ty: IrType:Ptr));
			b:emit(inst: IrInst:Store(slot: '%self_slot', val: '%self', ty: IrType:Ptr));
			fn:addDebugVar(name: 'self', slot: '%self_slot', irType: IrType:Ptr, specType: b:currentClass, argIndex: 1, line: m:line);
			if { !b:isUnmanagedClass && b:clsQNameMap:has(key: 'Pool') && m:name != 'SpecErrorHandler' && m:name != 'destroy' && m:name != 'visitArc' } then {
				local String is errCallee: b:findCustomErrorHandlerCallee(clsName: cls:qualifiedName());
				if { errCallee != '' } then {
					b:curFnErrHandlerCallee: errCallee;
					b:curFnErrHandlerClass: b:currentClass;
					b:curFnErrPushedSlot: '%err_pushed_slot';
					b:emit(inst: IrInst:Alloca(slot: '%err_pushed_slot', ty: IrType:I1));
					local String is selfAddr: b:nextTmp();
					b:emit(inst: IrInst:IrCast(dst: selfAddr, val: '%self', fromType: IrType:Ptr, toType: IrType:I64));
					local String is pushedVal: b:nextTmp();
					b:emit(inst: IrInst:IrCall(
						dst: pushedVal, hasDst: true, retType: IrType:I1,
						callee: 'Pool_pushErrorHandler', argTypes: [IrType:Ptr, IrType:I64], args: ['null', selfAddr]
					));
					b:emit(inst: IrInst:Store(slot: '%err_pushed_slot', val: pushedVal, ty: IrType:I1));
				}
			}
		}

		bindMethodParams(m: m, hasSelf: !isHeldMethod);

		local Boolean is isManagedCAbi: fn:isCAbi && cls:hasManagedCallbacks();
		local String is savedCatchLbl: b:curInlineCatchLbl;
		if { isManagedCAbi } then {
			b:curInlineCatchLbl: 'cabi_err_catch';
		}
		lowerFnBody(stmts: m:body, retTy: retTy);
		if { isManagedCAbi } then {
			b:curInlineCatchLbl: savedCatchLbl;
		}

		if { !b:blkTerminated } then {
			b:emitReleaseOwnedLocals();
			b:emitPoolExit();
			if { retTy == IrType:Void } then {
				b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			} else {
				local String is defVal: b:emitDefaultVal(ty: retTy);
				b:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: retTy));
			}
		}
		if { isManagedCAbi } then {
			emitManagedCAbiCatchBlock(fn: fn, retTy: retTy);
		}
		b:curPoolMark: '';
		b:curFnErrHandlerCallee: '';
		b:curFnErrHandlerClass: '';
		b:curFnErrPushedSlot: '';
		b:curFnUsesDefer: false;
		b:curFnDeferExitRan: false;

		b:mod:addFunction(fn: fn);
	}

	local Function is buildInitWrapper(ClassInfo is cls, Member is m, String is fnName, String is bodyFnName){
		local IrFunction is wfn: (name: fnName, retType: IrType:Void);
		wfn:sourceFile: cls:sourceFile;
		wfn:line: m:line;
		b:currentLine: m:line;
		b:currentMethod: m:name;
		wfn:addParam(name: '%self', ty: IrType:Ptr);
		local [IrType] is callArgTypes: [IrType:Ptr];
		local [String] is callArgVals: ['%self'];
		local Int is wpi: 0;
		while { wpi < m:params:length() } {
			local Parameter is wp: m:params:get(index: wpi);
			local IrType is wpTy: b:irTypeForNode(t: wp:paramType);
			local String is wpName: '%p_' . wp:name;
			wfn:addParam(name: wpName, ty: wpTy);
			callArgTypes:push(item: wpTy);
			callArgVals:push(item: wpName);
			wpi++;
		}
		local IrBlock is wentry: wfn:addBlock(label: 'entry');
		b:curFn: wfn;
		b:switchBlock(blk: wentry);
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
		b:curFnRetIsArc: false;
		b:curFnRetSem: SemTypes:fromAstType(t: b:methodReturnTypeNode(mt: m:memberType));
		b:curFnErrHandlerCallee: '';
		b:curFnErrHandlerClass: '';
		b:curFnErrPushedSlot: '';
		b:curFnUsesDefer: false;
		b:curFnDeferExitRan: false;
		b:emitPoolEnter();
		b:localSlots:set(key: ':', value: '%self_slot');
		b:localTypes:set(key: ':', value: IrType:Ptr);
		b:localIsArc:set(key: ':', value: !b:isUnmanagedClass);
		b:localSemTypes:set(key: ':', value: SemTypes:named(name: b:currentClass));
		b:emit(inst: IrInst:Alloca(slot: '%self_slot', ty: IrType:Ptr));
		b:emit(inst: IrInst:Store(slot: '%self_slot', val: '%self', ty: IrType:Ptr));
		b:emitFieldDefaults(cls: cls, seen: Map());
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: bodyFnName, argTypes: callArgTypes, args: callArgVals));
		if { !b:blkTerminated } then {
			b:emitPoolExit();
			b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		}
		b:curPoolMark: '';
		b:mod:addFunction(fn: wfn);
	}

	local Function is emitManagedCAbiCatchBlock(IrFunction is fn, IrType is retTy){
		local IrBlock is catchBlk: fn:addBlock(label: 'cabi_err_catch');
		b:switchBlock(blk: catchBlk);
		local String is errAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: errAddr, hasDst: true, retType: IrType:I64,
			callee: 'Pool_takePendingError', argTypes: [IrType:Ptr], args: ['null']
		));
		b:emitReleaseOwnedLocals();
		b:emitPoolExit();
		if { retTy == IrType:Void } then {
			b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		} else {
			local String is errDefVal: b:emitDefaultVal(ty: retTy);
			b:terminate(inst: IrInst:Ret(hasVal: true, val: errDefVal, ty: retTy));
		}
	}

	local Function is bindMethodParams(Member is m, Boolean is hasSelf: true){
		local Int is argOffset: if({ hasSelf }, { 2 }, { 1 });
		local Int is pi: 0;
		while { pi < m:params:length() } {
			local Parameter is p: m:params:get(index: pi);
			local IrType is pty: b:irTypeForNode(t: p:paramType);
			local Boolean is pArc: b:isArcTypeNode(t: p:paramType);
			local String is slot: '%slot_' . p:name;
			b:localSlots:set(key: p:name, value: slot);
			b:localTypes:set(key: p:name, value: pty);
			b:localIsArc:set(key: p:name, value: pArc);
			b:localSemTypes:set(key: p:name, value: SemTypes:fromAstType(t: p:paramType));
			local String is pInitVal: '%p_' . p:name;
			local String is pFormSn: b:cStructName(qname: p:paramType:name);
			if { pty == IrType:Ptr && b:isFormStruct(structName: pFormSn) } then {
				pInitVal: b:emitCloneFormValue(src: pInitVal, sname: pFormSn);
			}
			if { b:shouldBoxLocal(name: p:name, isArc: pArc) } then {
				b:boxedLocals:set(key: p:name, value: true);
				b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
				b:curFn:addDebugVar(name: p:name, slot: slot, irType: pty, specType: p:paramType:name, argIndex: pi + argOffset, line: m:line, isBoxed: true);
				local String is boxPtr: b:emitNewBox(initVal: pInitVal, ty: pty, isArc: pArc);
				b:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
			} else {
				b:emit(inst: IrInst:Alloca(slot: slot, ty: pty));
				b:emit(inst: IrInst:Store(slot: slot, val: pInitVal, ty: pty));
				b:curFn:addDebugVar(name: p:name, slot: slot, irType: pty, specType: p:paramType:name, argIndex: pi + argOffset, line: m:line);
			}
			pi++;
		}
	}

	Function is lowerStmts([Statement] is stmts){
		local Int is i: 0;
		while { i < stmts:length() && !b:blkTerminated } {
			lowerStmt(stmt: stmts:get(index: i));
			i++;
		}
	}

	Function is lowerFnBody([Statement] is stmts, IrType is retTy){
		local Int is n: stmts:length();
		if { retTy == IrType:Void || n == 0 } then {
			lowerStmts(stmts: stmts);
			return;
		}
		local Int is i: 0;
		while { i < n - 1 && !b:blkTerminated } {
			lowerStmt(stmt: stmts:get(index: i));
			i++;
		}
		if { !b:blkTerminated } then {
			local Statement is lastStmt: stmts:get(index: n - 1);
			local Boolean is promoted: false;
			match lastStmt when [
				Statement:Expr: local Function(Expression is exprStmt){
					local SemType is rtSem: exprStmt:getSemType();
					if { !rtSem:isEmpty() && !rtSem:isVoid() } then {
						promoted: true;
						local Statement is retStmt: Statement:Return(returnExpr: exprStmt, hasReturnExpr: true);
						retStmt:line: lastStmt:line;
						retStmt:col: lastStmt:col;
						lowerStmt(stmt: retStmt);
					}
				},
				else: {}
			]
			if { !promoted } then {
				lowerStmt(stmt: lastStmt);
			}
		}
	}

	Function is lowerStmt(Statement is stmt){
		local Int is prevLine: b:currentLine;
		local Int is prevCol: b:currentCol;
		if { stmt:line > 0 } then { b:currentLine: stmt:line; }
		if { stmt:col > 0 } then { b:currentCol: stmt:col; }
		match stmt when [
			Statement:VarDecl: local Function([String] is _modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
				lowerVarDeclStmt(varType: varType, varName: varName, initExpr: initExpr, hasInit: hasInit);
			},
			Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
				lowerAssignStmt(assignTarget: assignTarget, assignValue: assignValue);
			},
			Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
				lowerReturnStmt(returnExpr: returnExpr, hasReturnExpr: hasReturnExpr);
			},
			Statement:Forward: local Function([NamedArg] is args){
				lowerForwardStmt(args: args);
			},
			Statement:Expr: local Function(Expression is exprStmt){
				local String is _u0: b:lowerExpr(expr: exprStmt);
			}
		] default {}
		b:currentLine: prevLine;
		b:currentCol: prevCol;
	}

	local Function is lowerVarDeclStmt(Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
		local IrType is vty: b:irTypeForNode(t: varType);
		local Boolean is vIsArc: b:isArcTypeNode(t: varType);
		local String is _slotTmp: b:nextTmp();
		local String is slot: "%var_{{varName}}_{{b:tmpCounter}}";
		local Boolean is isBoxed: b:shouldBoxLocal(name: varName, isArc: vIsArc);
		b:bindLocal(name: varName, slot: slot, ty: vty, isArc: vIsArc, semType: SemTypes:fromAstType(t: varType), isBoxed: isBoxed);
		if { isBoxed } then {
			b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
			b:curFn:addDebugVar(name: varName, slot: slot, irType: vty, specType: varType:name, argIndex: 0, line: b:currentLine, isBoxed: true);
		} else {
			b:emit(inst: IrInst:Alloca(slot: slot, ty: vty));
			b:curFn:addDebugVar(name: varName, slot: slot, irType: vty, specType: varType:name, argIndex: 0, line: b:currentLine);
		}
		if { hasInit } then {
			lowerVarDeclWithInit(varType: varType, varName: varName, slot: slot, vty: vty, vIsArc: vIsArc, isBoxed: isBoxed, initExpr: initExpr);
		} else {
			lowerVarDeclDefault(varType: varType, varName: varName, slot: slot, vty: vty, vIsArc: vIsArc, isBoxed: isBoxed);
		}
	}

	local Function is lowerVarDeclWithInit(
		Type is varType,
		String is varName,
		String is slot,
		IrType is vty,
		Boolean is vIsArc,
		Boolean is isBoxed,
		Expression is initExpr
	){
		if { b:isLazyCallExpr(expr: initExpr) } then {
			local String is _stmp: b:nextTmp();
			local String is stateSlot: "%lazy_state_{{varName}}_{{b:tmpCounter}}";
			b:emit(inst: IrInst:Alloca(slot: stateSlot, ty: IrType:I64));
			local String is zeroState: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: zeroState, value: 0));
			b:emit(inst: IrInst:Store(slot: stateSlot, val: zeroState, ty: IrType:I64));
			b:lazyLocalStateSlots:set(key: varName, value: stateSlot);
			b:lazyLocalExprs:set(key: varName, value: b:getLazyBodyExpr(expr: initExpr));
			local String is lDefVal: b:emitDefaultVal(ty: vty);
			if { isBoxed } then {
				local String is lBoxPtr: b:emitNewBox(initVal: lDefVal, ty: vty, isArc: vIsArc);
				b:emit(inst: IrInst:Store(slot: slot, val: lBoxPtr, ty: IrType:Ptr));
			} else {
				b:emit(inst: IrInst:Store(slot: slot, val: lDefVal, ty: vty));
			}
			return;
		}
		if { isBoxed } then {
			local String is preDefVal: b:emitDefaultVal(ty: vty);
			local String is preBoxPtr: b:emitNewBox(initVal: preDefVal, ty: vty, isArc: vIsArc);
			b:emit(inst: IrInst:Store(slot: slot, val: preBoxPtr, ty: IrType:Ptr));
		}
		local [String] is savedMap: b:pushMapHintsFromType(t: varType);
		local String is val: b:lowerExpr(expr: initExpr);
		b:restoreMapHints(saved: savedMap);
		local IrType is initTy: b:irTypeForSem(st: initExpr:getSemType());
		local SemType is initSem: initExpr:getSemType();
		if { varType:isAtomic() && !initSem:isAtomic() && !initSem:isAny() && !initSem:isEmpty() && varType:params:length() >= 1 } then {
			local SemType is atScalar: SemTypes:fromAstType(t: varType:params:get(index: 0));
			val: b:emitAtomicCellNew(scalarVal: val, fromTy: initTy, scalarSem: atScalar);
			initTy: IrType:Ptr;
		}
		if { varType:isLocked() && !initSem:isLocked() && !initSem:isAny() && !initSem:isEmpty() } then {
			val: b:emitLockedNew(val: val, fromTy: initTy);
			initTy: IrType:Ptr;
		}
		if { varType:isUnion() } then {
			local SemType is varUnionSem: SemTypes:fromAstType(t: varType);
			b:localSemTypes:set(key: varName, value: varUnionSem);
			val: b:emitPackUnionIfNeeded(val: val, valTy: initTy, srcSem: initExpr:getSemType(), targetSem: varUnionSem);
			initTy: IrType:Ptr;
		}
		val: b:castIfNeeded(val: val, fromTy: initTy, toTy: vty);
		if { val == '' } then {
			if { vty == IrType:Ptr } then {
				b:addError(msg: "Variable initializer for '{{varName}}' lowered to empty value.");
			}
			val: b:emitDefaultVal(ty: vty);
		}
		local Boolean is isStrLitInit: false;
		match initExpr when [
			Expression:StringLit: local Function(String is _sv){ isStrLitInit: true; }
		] default {}
		if { varType:name == 'String' && isStrLitInit && val != '' && val != 'null' } then {
			local String is strCopy: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: strCopy, hasDst: true, retType: IrType:Ptr,
				callee: 'spec_string_copy', argTypes: [IrType:Ptr], args: [val]
			));
			b:emitClaimPool(val: strCopy);
			val: strCopy;
		}
		local String is varFormSn: b:cStructName(qname: varType:name);
		if { vty == IrType:Ptr && b:isFormStruct(structName: varFormSn) && val != '' && val != 'null' && !isFreshFormExpr(expr: initExpr) } then {
			val: b:emitCloneFormValue(src: val, sname: varFormSn);
		}
		if { isBoxed } then {
			b:emitStoreLocal(name: varName, val: val, ty: vty, isArc: vIsArc);
		} else {
			if { vIsArc && vty == IrType:Ptr && b:curPoolMark != '' && val != '' && val != 'null' } then {
				b:emit(inst: IrInst:Retain(val: val));
				b:emitClaimPool(val: val);
			}
			b:emit(inst: IrInst:Store(slot: slot, val: val, ty: vty));
		}
	}

	local Function is lowerVarDeclDefault(Type is varType, String is varName, String is slot, IrType is vty, Boolean is vIsArc, Boolean is isBoxed){
		local String is defVal: b:emitDefaultVal(ty: vty);
		if { varType:isUnion() } then {
			b:localSemTypes:set(key: varName, value: SemTypes:fromAstType(t: varType));
		}
		local String is varBase: b:specBaseMap:get(key: varType:name, default: '');
		local Type is listElemNode: varType:elemType();
		if { listElemNode:name == '' && varBase == 'List' && b:specClassArgsMap:has(key: varType:name) } then {
			local [Type] is emptyTypes: [];
			local [Type] is lArgs: b:specClassArgsMap:get(key: varType:name, default: emptyTypes);
			if { lArgs:length() >= 1 } then {
				listElemNode: lArgs:get(index: 0);
			}
		}
		local Boolean is isByteListVar: (varType:isList() || varBase == 'List') && Primitive:of(listElemNode:name) == Primitive:BYTE;
		if { varType:isList() || varBase == 'List' } then {
			local String is listStruct: b:cStructName(qname: varType:name);
			if { b:mod:findStruct(name: listStruct):name != '' } then {
				defVal: b:nextTmp();
				b:emit(inst: IrInst:AllocObj(dst: defVal, structName: listStruct, destroyFn: b:destroyFnFor(structName: listStruct)));
				local String is bmV: b:nextTmp();
				b:emit(inst: IrInst:ConstBool(dst: bmV, value: isByteListVar));
				local String is ekV: b:nextTmp();
				local Boolean is elemNeedsArc: listElemNode:name == '' || b:isArcTypeNode(t: listElemNode) || listElemNode:isAny();
				local Int is ekInt: if({ !isByteListVar && elemNeedsArc }, { 1 }, { 0 });
				b:emit(inst: IrInst:ConstInt(dst: ekV, value: ekInt));
				b:emit(inst: IrInst:IrCall(
					dst: '', hasDst: false, retType: IrType:Void,
					callee: listStruct . '_init', argTypes: [IrType:Ptr, IrType:I1, IrType:I64], args: [defVal, bmV, ekV]
				));
				b:emitClaimPool(val: defVal);
			} else {
				b:addError(msg: "Cannot allocate List struct '{{listStruct}}'.");
			}
		}
		if { isBoxed } then {
			local String is boxPtr: b:emitNewBox(initVal: defVal, ty: vty, isArc: vIsArc);
			b:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
		} else {
			b:emit(inst: IrInst:Store(slot: slot, val: defVal, ty: vty));
		}
	}

	local Function is emitAssignHeldField(String is owner, String is fieldName, String is val, IrType is valTy){
		local Type is hTypeNode: b:heldFieldTypes:get(key: "{{owner}}:{{fieldName}}", default: Type:EMPTY);
		local IrType is hty: b:irTypeForNode(t: hTypeNode);
		if { hty == IrType:Void } then { hty: IrType:Ptr; }
		local String is hcval: b:castIfNeeded(val: val, fromTy: valTy, toTy: hty);
		local String is oldHVal: '';
		if { b:isArcTypeNode(t: hTypeNode) && hty == IrType:Ptr } then {
			if { hcval != '' && hcval != 'null' } then {
				b:emit(inst: IrInst:Retain(val: hcval));
			}
			oldHVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: oldHVal, slot: "@.held_val.{{owner}}.{{fieldName}}", ty: IrType:Ptr));
		}
		b:emit(inst: IrInst:Store(slot: "@.held_val.{{owner}}.{{fieldName}}", val: hcval, ty: hty));
		if { oldHVal != '' } then {
			b:emitClaimPool(val: oldHVal);
		}
		local String is hStateAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: hStateAddr, val: "@.held_init.{{owner}}.{{fieldName}}", fromType: IrType:Ptr, toType: IrType:I64));
		local String is hTwo: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: hTwo, value: 2));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [hStateAddr, hTwo]
		));
	}

	local Function of Boolean is isFreshFormExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is call){ return call:name == 'init'; },
			else: { false }
		]);
	}

	local Function is emitAssignObjectField(
		String is obj,
		String is sname,
		IrStruct is st,
		Int is fidx,
		String is fieldName,
		String is val,
		IrType is valTy,
		Expression is assignValue
	){
		local IrType is fty: st:fieldTypes:get(index: fidx);
		local Boolean is fIsArc: st:fieldIsArc:get(index: fidx);
		local String is cval: val;
		local IrType is cvalTy: valTy;
		local String is fKey: "{{sname}}:{{fieldName}}";
		if { b:fieldSemTypes:has(key: fKey) } then {
			local SemType is fU: b:fieldSemTypes:get(key: fKey, default: SemTypes:EMPTY);
			local SemType is avSem: assignValue:getSemType();
			if { fU:isAtomic() && !avSem:isAtomic() && !avSem:isAny() && !avSem:isEmpty() } then {
				cval: b:emitAtomicCellNew(scalarVal: cval, fromTy: cvalTy, scalarSem: fU:atomicScalar());
				cvalTy: IrType:Ptr;
			}
			if { fU:isLocked() && !avSem:isLocked() && !avSem:isAny() && !avSem:isEmpty() } then {
				cval: b:emitLockedNew(val: cval, fromTy: cvalTy);
				cvalTy: IrType:Ptr;
			}
			if { fU:isUnion() } then {
				cval: b:emitPackUnionIfNeeded(val: cval, valTy: cvalTy, srcSem: assignValue:getSemType(), targetSem: fU);
				cvalTy: IrType:Ptr;
			}
		}
		cval: b:castIfNeeded(val: cval, fromTy: cvalTy, toTy: fty);
		if { fty == IrType:Ptr && b:fieldSemTypes:has(key: fKey) && cval != '' && cval != 'null' && !isFreshFormExpr(expr: assignValue) } then {
			local String is fldFormSn: b:cStructName(qname: b:fieldSemTypes:get(key: fKey, default: SemTypes:EMPTY):baseName());
			if { b:isFormStruct(structName: fldFormSn) } then {
				cval: b:emitCloneFormValue(src: cval, sname: fldFormSn);
			}
		}
		local String is ptr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: ptr, objPtr: obj, structName: sname, fieldIndex: fidx));
		local String is oldFVal: '';
		local Boolean is storedAny: false;
		if { fIsArc } then {
			if { cval != '' && cval != 'null' } then {
				b:emit(inst: IrInst:Retain(val: cval));
			}
			oldFVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: oldFVal, slot: ptr, ty: IrType:Ptr));
		} else {
			storedAny: b:emitStoreAnyFieldArc(
				objPtr: obj, sname: sname, st: st,
				fieldName: fieldName, fPtr: ptr, newVal: cval, fty: fty, valExpr: assignValue
			);
		}
		if { !storedAny } then {
			b:emit(inst: IrInst:Store(slot: ptr, val: cval, ty: fty));
		}
		if { oldFVal != '' } then {
			b:emitClaimPool(val: oldFVal);
		}
		b:emitMarkLazyFieldDone(objPtr: obj, sname: sname, st: st, fieldName: fieldName);
	}

	local Function is lowerAssignIdent(String is name, String is val, IrType is valTy, Expression is assignValue){
		if { b:localSlots:has(key: name) } then {
			local IrType is ty: b:localTypes:get(key: name, default: IrType:I64);
			local Boolean is isArc: b:localIsArc:get(key: name, default: false);
			local String is cval: val;
			local IrType is cvalTy: valTy;
			if { b:localSemTypes:has(key: name) } then {
				local SemType is locU: b:localSemTypes:get(key: name, default: SemTypes:EMPTY);
				if { locU:isUnion() } then {
					cval: b:emitPackUnionIfNeeded(val: cval, valTy: cvalTy, srcSem: assignValue:getSemType(), targetSem: locU);
					cvalTy: IrType:Ptr;
				}
			}
			cval: b:castIfNeeded(val: cval, fromTy: cvalTy, toTy: ty);
			if { ty == IrType:Ptr && b:localSemTypes:has(key: name) && cval != '' && cval != 'null' && !isFreshFormExpr(expr: assignValue) } then {
				local String is locFormSn: b:cStructName(qname: b:localSemTypes:get(key: name, default: SemTypes:EMPTY):baseName());
				if { b:isFormStruct(structName: locFormSn) } then {
					cval: b:emitCloneFormValue(src: cval, sname: locFormSn);
				}
			}
			local Boolean is isStrLitAsgn: false;
			match assignValue when [
				Expression:StringLit: local Function(String is _sv){ isStrLitAsgn: true; }
			] default {}
			local Boolean is isStrLoc: b:isSubtypeByName(sub: b:localSemTypes:get(key: name, default: SemTypes:EMPTY):unwrapReadOnly():baseName(), base: 'Str');
			if { isStrLitAsgn && !b:boxedLocals:has(key: name) && isStrLoc && cval != '' && cval != 'null' } then {
				if { b:lazyLocalStateSlots:has(key: name) } then {
					local String is stSlot: b:lazyLocalStateSlots:get(key: name, default: '');
					local String is twoV: b:nextTmp();
					b:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
					b:emit(inst: IrInst:Store(slot: stSlot, val: twoV, ty: IrType:I64));
				}
				local String is slot: b:localSlots:get(key: name, default: '');
				local String is strCopy: b:nextTmp();
				b:emit(inst: IrInst:IrCall(
					dst: strCopy, hasDst: true, retType: IrType:Ptr,
					callee: 'spec_string_copy', argTypes: [IrType:Ptr], args: [cval]
				));
				b:emitClaimPool(val: strCopy);
				b:emit(inst: IrInst:Store(slot: slot, val: strCopy, ty: IrType:Ptr));
			} else {
				b:emitStoreLocal(name: name, val: cval, ty: ty, isArc: isArc);
			}
			return;
		}
		local String is hk: "{{b:currentClass}}:{{name}}";
		if { b:heldFields:has(key: hk) } then {
			emitAssignHeldField(owner: b:heldFields:get(key: hk, default: ''), fieldName: name, val: val, valTy: valTy);
			return;
		}
		if { b:localSlots:has(key: ':') } then {
			local IrStruct is selfSt: b:mod:findStruct(name: b:currentClass);
			local Int is sfidx: selfSt:fieldIndex(name: name);
			if { sfidx >= 0 } then {
				local String is selfObj: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
				emitAssignObjectField(
					obj: selfObj, sname: b:currentClass, st: selfSt, fidx: sfidx,
					fieldName: name, val: val, valTy: valTy, assignValue: assignValue
				);
			}
		}
	}

	local Function is lowerAssignStmt(Expression is assignTarget, Expression is assignValue){
		if { tryLowerAppendChain(assignTarget: assignTarget, assignValue: assignValue) } then { return; }
		local [String] is savedMap: b:saveMapHints();
		setAssignTargetMapHints(assignTarget: assignTarget);
		local String is val: b:lowerExpr(expr: assignValue);
		b:restoreMapHints(saved: savedMap);
		local IrType is valTy: b:irTypeForSem(st: assignValue:getSemType());
		match assignTarget when [
			Expression:Ident: local Function(String is name){
				lowerAssignIdent(name: name, val: val, valTy: valTy, assignValue: assignValue);
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is obj: b:lowerExpr(expr: target);
				local String is sname: b:structNameForExpr(expr: target);
				local IrStruct is st: b:mod:findStruct(name: sname);
				local Int is fidx: st:fieldIndex(name: fieldName);
				if { fidx >= 0 } then {
					emitAssignObjectField(
						obj: obj, sname: sname, st: st, fidx: fidx,
						fieldName: fieldName, val: val, valTy: valTy, assignValue: assignValue
					);
				}
			},
			Expression:Path: local Function([String] is segments){
				if { segments:length() < 2 } then { return; }
				local String is seg0: segments:get(index: 0);
				local String is seg1: segments:get(index: 1);
				if { segments:length() == 2 && !b:localSlots:has(key: seg0) && b:heldFields:has(key: "{{seg0}}:{{seg1}}") } then {
					emitAssignHeldField(owner: b:heldFields:get(key: "{{seg0}}:{{seg1}}", default: ''), fieldName: seg1, val: val, valTy: valTy);
				} else {
					local PathFieldTarget is target: b:resolvePathField(segments: segments, rootOverride: assignTarget:pathRootType);
					if { target:fieldIndex >= 0 } then {
						local String is sname: target:structName;
						local IrStruct is st: b:mod:findStruct(name: sname);
						local String is lastSeg: segments:get(index: segments:length() - 1);
						emitAssignObjectField(
							obj: target:objPtr, sname: sname, st: st, fidx: target:fieldIndex,
							fieldName: lastSeg, val: val, valTy: valTy, assignValue: assignValue
						);
					}
				}
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				local String is tv: b:lowerExpr(expr: target);
				local String is iv: b:lowerExpr(expr: index);
				local SemType is tSem: target:getSemType();
				local String is tType: tSem:baseName();
				if { tSem:isMap() || b:isMapRecvType(specType: tType) || tSem:isTable() || b:isTableRecvType(specType: tType) } then {
					local Boolean is isTbl: tSem:isTable() || b:isTableRecvType(specType: tType);
					local String is setCallee: if({ isTbl }, { 'Table_setEntry' }, { 'Map_setEntry' });
					local String is kp: b:castIfNeeded(val: iv, fromTy: b:irTypeForSem(st: index:getSemType()), toTy: IrType:Ptr);
					local String is vp: b:castIfNeeded(val: val, fromTy: valTy, toTy: IrType:Ptr);
					local String is isArcV: b:nextTmp();
					b:emit(inst: IrInst:ConstBool(dst: isArcV, value: b:isArcTypeSem(st: assignValue:getSemType())));
					b:emit(inst: IrInst:IrCall(
						dst: '', hasDst: false, retType: IrType:Void,
						callee: setCallee, argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I1],
						args: [tv, kp, vp, isArcV]
					));
				} else {
					local String is idxV: b:castIfNeeded(val: iv, fromTy: b:irTypeForSem(st: index:getSemType()), toTy: IrType:I64);
					local String is vp: b:castIfNeeded(val: val, fromTy: valTy, toTy: IrType:Ptr);
					local String is setCallee: if({ b:isListSem(st: tSem) }, { 'List_set' }, { 'Array_set' });
					b:emit(inst: IrInst:IrCall(
						dst: '', hasDst: false, retType: IrType:Void,
						callee: setCallee, argTypes: [IrType:Ptr, IrType:I64, IrType:Ptr], args: [tv, idxV, vp]
					));
				}
			}
		] default {}
	}

	Function is lowerReturnStmt(Expression is returnExpr, Boolean is hasReturnExpr){
		if { b:inlineReturnEndLbl != '' } then {
			if { hasReturnExpr } then {
				if { b:inlineReturnSlot != '' } then {
					local String is ival: b:lowerExpr(expr: returnExpr);
					if { b:blkTerminated } then { return; }
					local IrType is ivalTy: b:irTypeForSem(st: returnExpr:getSemType());
					ival: b:castIfNeeded(val: ival, fromTy: ivalTy, toTy: b:inlineReturnTy);
					b:emit(inst: IrInst:Store(slot: b:inlineReturnSlot, val: ival, ty: b:inlineReturnTy));
				} else {
					b:lowerExpr(expr: returnExpr);
					if { b:blkTerminated } then { return; }
				}
			}
			b:terminate(inst: IrInst:Br(target: b:inlineReturnEndLbl));
			return;
		}
		if { hasReturnExpr && b:curFn:retType != IrType:Void } then {
			local String is val: b:lowerExpr(expr: returnExpr);
			if { b:blkTerminated } then { return; }
			local SemType is retSem: returnExpr:getSemType();
			local IrType is valTy: b:irTypeForSem(st: retSem);
			if { b:curFnRetSem:isAtomic() && !retSem:isAtomic() && !retSem:isAny() && !retSem:isEmpty() } then {
				val: b:emitAtomicCellNew(scalarVal: val, fromTy: valTy, scalarSem: b:curFnRetSem:atomicScalar());
				valTy: IrType:Ptr;
			}
			if { b:curFnRetSem:isLocked() && !retSem:isLocked() && !retSem:isAny() && !retSem:isEmpty() } then {
				val: b:emitLockedNew(val: val, fromTy: valTy);
				valTy: IrType:Ptr;
			}
			if { b:curFnRetSem:isUnion() } then {
				val: b:emitPackUnionIfNeeded(val: val, valTy: valTy, srcSem: returnExpr:getSemType(), targetSem: b:curFnRetSem);
				valTy: IrType:Ptr;
			}
			val: b:castIfNeeded(val: val, fromTy: valTy, toTy: b:curFn:retType);
			if { val == '' } then {
				if { b:curFn:retType == IrType:Ptr } then {
					b:addError(msg: 'Return expression lowered to empty value.');
				}
				val: b:emitDefaultVal(ty: b:curFn:retType);
			}
			if { val == '0' && b:curFn:retType == IrType:Ptr } then {
				b:addError(msg: 'Cannot return Void expression from pointer-returning method.');
				val: 'null';
			}
			local Boolean is retExprIsArc: b:isArcTypeSem(st: returnExpr:getSemType());
			local Boolean is retNeedsTransfer: (b:curFnRetIsArc || retExprIsArc) && b:curFn:retType == IrType:Ptr && val != 'null';
			if { retNeedsTransfer } then {
				b:emit(inst: IrInst:Retain(val: val));
				b:emitReleaseOwnedLocals();
				b:emitPoolExit();
				b:emitClaimPool(val: val);
			} else {
				b:emitReleaseOwnedLocals();
				if { b:curFn:retType == IrType:Ptr && b:curPoolMark != '' && val != 'null' } then {
					b:emit(inst: IrInst:IrCall(
						dst: '', hasDst: false, retType: IrType:Void,
						callee: 'spec_pool_release_to_transfer', argTypes: [IrType:I64, IrType:Ptr], args: [b:curPoolMark, val]
					));
				} else {
					b:emitPoolExit();
				}
			}
			b:terminate(inst: IrInst:Ret(hasVal: true, val: val, ty: b:curFn:retType));
		} else {
			if { hasReturnExpr } then {
				local String is _unusedRet: b:lowerExpr(expr: returnExpr);
			}
			b:emitReleaseOwnedLocals();
			b:emitPoolExit();
			if { b:curFn:retType != IrType:Void } then {
				local String is defRet: b:emitDefaultVal(ty: b:curFn:retType);
				b:terminate(inst: IrInst:Ret(hasVal: true, val: defRet, ty: b:curFn:retType));
			} else {
				b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			}
		}
	}

	local Function is lowerForwardStmt([NamedArg] is args){
		local String is parentFn: b:findParentMethodImpl(clsName: b:currentClass, methodName: b:currentMethod, suffix: '');
		if { parentFn == '' } then { return; }
		local [IrType] is fArgT: [IrType:Ptr];
		local [String] is fArgV: [b:emitLoadLocal(name: ':', ty: IrType:Ptr)];
		b:lowerCallArgs(fnKey: parentFn, callArgs: args, argTypes: fArgT, argVals: fArgV);
		local IrType is fRetTy: b:methodRetTypes:get(key: parentFn, default: IrType:Void);
		local Boolean is fHasDst: fRetTy != IrType:Void;
		local String is fDst: '';
		if { fHasDst } then { fDst: b:nextTmp(); }
		local String is callCallee: if({ b:currentMethod == 'init' }, { parentFn . '__body' }, { parentFn });
		b:emit(inst: IrInst:IrCall(dst: fDst, hasDst: fHasDst, retType: fRetTy, callee: callCallee, argTypes: fArgT, args: fArgV));
		if { fHasDst } then {
			if { b:curFnRetIsArc && fRetTy == IrType:Ptr && fDst != 'null' } then {
				b:emit(inst: IrInst:Retain(val: fDst));
			}
			b:emitReleaseOwnedLocals();
			b:emitPoolExit();
			if { b:curFnRetIsArc && fRetTy == IrType:Ptr && fDst != 'null' } then {
				b:emitClaimPool(val: fDst);
			}
			b:terminate(inst: IrInst:Ret(hasVal: true, val: fDst, ty: fRetTy));
		}
	}

	Function is setMapHintsFromSem(SemType is st){
		local SemType is un: st:unwrapReadOnly();
		if { un:isMap() && un:isGeneric() } then {
			b:expectedMapKeyType: un:mapKeyType():baseName();
			b:expectedMapValType: un:mapValType():baseName();
			return;
		}
		if { un:isTable() && !un:tableValType():isEmpty() } then {
			b:expectedMapKeyType: un:tableKeyType():baseName();
			b:expectedMapValType: un:tableValType():baseName();
			return;
		}
		local String is bn: un:baseName();
		local String is sb: b:specBaseMap:get(key: bn, default: '');
		if { (sb == 'Map' || sb == 'Table') && b:specClassArgsMap:has(key: bn) } then {
			local [Type] is emptyT: [];
			local [Type] is mArgs: b:specClassArgsMap:get(key: bn, default: emptyT);
			if { mArgs:length() >= 2 } then {
				b:expectedMapKeyType: mArgs:get(index: 0):name;
				b:expectedMapValType: mArgs:get(index: 1):name;
			}
		}
	}

	local Function is setMapHintsFromTypeNode(Type is t){
		if { (t:isMap() || t:name == 'Table') && t:params:length() >= 2 } then {
			b:expectedMapKeyType: t:params:get(index: 0):name;
			b:expectedMapValType: t:params:get(index: 1):name;
		}
	}

	local Function is setAssignTargetMapHints(Expression is assignTarget){
		local SemType is atSem: assignTarget:getSemType();
		if { atSem:isMap() && atSem:isGeneric() } then {
			b:expectedMapKeyType: atSem:mapKeyType():baseName();
			b:expectedMapValType: atSem:mapValType():baseName();
			if { b:expectedMapKeyType != '' } then { return; }
		}
		match assignTarget when [
			Expression:Ident: local Function(String is name){
				if { b:localSemTypes:has(key: name) } then {
					setMapHintsFromSem(st: b:localSemTypes:get(key: name, default: SemTypes:EMPTY));
				} else {
					if { b:fieldSemTypes:has(key: "{{b:currentClass}}:{{name}}") } then {
						setMapHintsFromSem(st: b:fieldSemTypes:get(key: "{{b:currentClass}}:{{name}}", default: SemTypes:EMPTY));
					}
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is sname: b:structNameForExpr(expr: target);
				if { b:fieldSemTypes:has(key: "{{sname}}:{{fieldName}}") } then {
					setMapHintsFromSem(st: b:fieldSemTypes:get(key: "{{sname}}:{{fieldName}}", default: SemTypes:EMPTY));
				}
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() == 2 && segs:get(index: 0) == ':' } then {
					local String is fn: segs:get(index: 1);
					if { b:fieldSemTypes:has(key: "{{b:currentClass}}:{{fn}}") } then {
						setMapHintsFromSem(st: b:fieldSemTypes:get(key: "{{b:currentClass}}:{{fn}}", default: SemTypes:EMPTY));
					}
				}
			}
		] default {}
	}

	local Function of Boolean is collectAppendChainRhs(Expression is expr, String is targetName, [Expression] is rhsOut){
		return match(on: expr, when: [
			Expression:Binary: local Function of Boolean(String is op, Expression is left, Expression is right){
				if { op != '.' } then { return false; }
				local Boolean is leftIsTarget: match(on: left, when: [
					Expression:Ident: local Function of Boolean(String is nm){ return nm == targetName; },
					else: { false }
				]);
				if { leftIsTarget } then {
					rhsOut:push(item: right);
					return true;
				}
				if { collectAppendChainRhs(expr: left, targetName: targetName, rhsOut: rhsOut) } then {
					rhsOut:push(item: right);
					return true;
				}
				return false;
			},
			else: { false }
		]);
	}

	Function of String is emitScalarToString(String is val, IrType is fromTy, String is fromSpec, Boolean is claimPool){
		if { fromTy == IrType:F32 } then {
			local String is f64v: b:castIfNeeded(val: val, fromTy: IrType:F32, toTy: IrType:F64);
			local String is dstF32: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: dstF32, hasDst: true, retType: IrType:Ptr, callee: 'spec_to_string_float', argTypes: [IrType:F64], args: [f64v]));
			if { claimPool } then { b:emitClaimPool(val: dstF32); }
			return dstF32;
		}
		if { fromTy == IrType:F64 } then {
			local String is dstF64: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: dstF64, hasDst: true, retType: IrType:Ptr, callee: 'spec_to_string_float', argTypes: [IrType:F64], args: [val]));
			if { claimPool } then { b:emitClaimPool(val: dstF64); }
			return dstF64;
		}
		if { fromTy == IrType:I1 } then {
			local String is dstB: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: dstB, hasDst: true, retType: IrType:Ptr, callee: 'spec_to_string_bool', argTypes: [IrType:I1], args: [val]));
			if { claimPool } then { b:emitClaimPool(val: dstB); }
			return dstB;
		}
		local String is i64v: if({ b:isUnsignedSpecType(specType: fromSpec) || fromSpec == Primitive:RAWPTR:value() }, {
			b:castIfNeededUnsigned(val: val, fromTy: fromTy, toTy: IrType:I64)
		}, {
			b:castIfNeeded(val: val, fromTy: fromTy, toTy: IrType:I64)
		});
		local String is dstI: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: dstI, hasDst: true, retType: IrType:Ptr,
			callee: 'Str_intToString', argTypes: [IrType:Ptr, IrType:I64], args: ['null', i64v]
		));
		return dstI;
	}

	local Function of String is lowerConcatRight(Expression is right){
		local String is r: b:lowerExpr(expr: right);
		local SemType is rSem: right:getSemType();
		local IrType is rTy: b:irTypeForSem(st: rSem);
		if { b:isIntIrType(ty: rTy) || rTy == IrType:F32 || rTy == IrType:F64 || rTy == IrType:I1 || rSem:isRawPtr() } then {
			return emitScalarToString(val: r, fromTy: rTy, fromSpec: rSem:baseName(), claimPool: true);
		}
		local String is rKey: rSem:toKey();
		if { rTy == IrType:Ptr && !b:isSubtypeByName(sub: rSem:baseName(), base: 'Str') && (b:clsMap:has(key: rKey) || rSem:isAny()) } then {
			return b:emitObjectToString(objVal: r, specType: rKey);
		}
		return r;
	}

	Function of String is lowerConcatChainNoClaim(Expression is expr){
		return match(on: expr, when: [
			Expression:Binary: local Function of String(String is op, Expression is left, Expression is right){
				if { op == '.' } then {
					local Boolean is leftIsDot: match(on: left, when: [
						Expression:Binary: local Function of Boolean(String is lop, Expression is _ll, Expression is _lr){ return lop == '.'; },
						else: { false }
					]);
					local String is ls: '';
					if { leftIsDot } then {
						ls: lowerConcatChainNoClaim(expr: left);
					} else {
						local String is l: b:lowerExpr(expr: left);
						local SemType is lSem: left:getSemType();
						local IrType is lTy: b:irTypeForSem(st: lSem);
						if { b:isIntIrType(ty: lTy) || lTy == IrType:F32 || lTy == IrType:F64 || lTy == IrType:I1 || lSem:isRawPtr() } then {
							ls: emitScalarToString(val: l, fromTy: lTy, fromSpec: lSem:baseName(), claimPool: true);
						} else {
							ls: l;
						}
					}
					local String is rs: lowerConcatRight(right: right);
					local String is dst: b:nextTmp();
					b:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: IrType:Ptr, callee: 'String_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [ls, rs]));
					return dst;
				}
				return b:lowerExpr(expr: expr);
			},
			else: { b:lowerExpr(expr: expr) }
		]);
	}

	local Function of Boolean is tryLowerAppendChain(Expression is assignTarget, Expression is assignValue){
		local String is targetName: match(on: assignTarget, when: [
			Expression:Ident: local Function of String(String is nm){ return nm; },
			else: { '' }
		]);
		if { targetName == '' || !b:localSlots:has(key: targetName) || b:boxedLocals:has(key: targetName) || b:lazyLocalStateSlots:has(key: targetName) } then {
			return false;
		}
		if { !b:isSubtypeByName(sub: b:localSemTypes:get(key: targetName, default: SemTypes:EMPTY):unwrapReadOnly():baseName(), base: 'Str') } then {
			return false;
		}
		local [Expression] is rhsList: [];
		if { !collectAppendChainRhs(expr: assignValue, targetName: targetName, rhsOut: rhsList) || rhsList:length() == 0 } then {
			return false;
		}
		local String is slot: b:localSlots:get(key: targetName, default: '');
		local String is curVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: curVal, slot: slot, ty: IrType:Ptr));
		times rhsList:length() { (Int is ri)
			local String is rs: lowerConcatRight(right: rhsList:get(index: ri));
			local String is nextVal: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: nextVal, hasDst: true, retType: IrType:Ptr,
				callee: 'spec_string_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [curVal, rs]
			));
			curVal: nextVal;
		}
		b:emit(inst: IrInst:Store(slot: slot, val: curVal, ty: IrType:Ptr));
		return true;
	}

}
