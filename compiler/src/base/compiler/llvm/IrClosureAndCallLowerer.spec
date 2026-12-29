#! Package base:compiler:llvm
#! Extracted helper class for IrBuilder (IrClosureAndCallLowerer).

Class is IrClosureAndCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [IrBuilder, IrFnState, CallLowerer, LlvmRuntimePrelude]],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Primitive, Type, SemType, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrFunction, IrStruct]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()]
	];

	IrBuilder is b;
	local Map of Boolean is seenSysAbiExterns: Map();

	replace Function is init(IrBuilder is b){
		:b: b;
		resetSysAbiExterns();
	}

	## Resets declared sysabi C-ABI externs back to the runtime prelude baseline.
	Function is resetSysAbiExterns(){
		seenSysAbiExterns: Map();
		local Array of String is preC: LlvmRuntimePrelude:declaredCSymbols();
		times preC:length() { (Int is pi)
			seenSysAbiExterns:set(key: preC:get(index: pi, default: ''), value: true);
		}
	}

	Function of String is lowerAnonFn(Type is returnType, [Parameter] is params, [Statement] is body, Boolean is isConcurrentTask: false){
		local String is ownerPrefix: if({ b:curFn:name != '' }, { b:curFn:name }, { 'global' });
		local Int is anonId: b:nextScopedAnonId(owner: ownerPrefix);
		local String is fnName: "__anon_{{ownerPrefix}}_{{anonId}}";
		local Type is retTypeNode: returnType;
		local IrType is retTy: b:irTypeForNode(t: returnType);

		local String is ownerOs: b:curFn:sysAbiOs;
		local Array of String is captures: collectAnonCaptures(params: params, body: body);
		local String is envStructName: "__env_{{ownerPrefix}}_{{anonId}}";
		if { captures:length() > 0 } then {
			local IrStruct is envSt: (name: envStructName);
			envSt:sysAbiOs: ownerOs;
			envSt:addField(name: '_type_name', ty: IrType:Ptr);
			envSt:addField(name: '_vtable', ty: IrType:Ptr);
			times captures:length() { (Int is ci)
				local String is cname: captures:get(index: ci, default: '');
				local Boolean is isByVal: cname != ':' && b:byValCapturedNames:has(key: cname) && !b:boxedLocals:has(key: cname);
				local IrType is fTy: if({ isByVal }, { b:localTypes:get(key: cname, default: IrType:I64) }, { IrType:Ptr });
				envSt:addField(name: cname, ty: fTy);
			}
			b:mod:addStruct(s: envSt);
		}

		# Save outer method builder state
		local IrFnState is saved: b:saveFnState();

		emitAnonFnBody(
			fnName: fnName, envStructName: envStructName, srcFile: saved:curFn:sourceFile,
			ownerOs: ownerOs, retTypeNode: retTypeNode, retTy: retTy, params: params, body: body, captures: captures,
			savedTypes: saved:localTypes, savedIsArc: saved:localIsArc, savedSemTypes: saved:localSemTypes,
			savedBoxed: saved:boxedLocals, savedByVal: saved:byValCapturedNames
		);
		local String is destroyName: envStructName . '_destroy';
		if { captures:length() > 0 } then {
			emitAnonEnvHelpers(
				envStructName: envStructName, destroyName: destroyName, srcFile: saved:curFn:sourceFile,
				ownerOs: ownerOs, captures: captures, savedIsArc: saved:localIsArc, savedBoxed: saved:boxedLocals,
				savedByVal: saved:byValCapturedNames
			);
		}

		# Restore outer method builder state
		b:restoreFnState(st: saved);

		return emitAnonClosureAlloc(
			fnName: fnName, envStructName: envStructName, destroyName: destroyName,
			captures: captures, params: params, isConcurrentTask: isConcurrentTask
		);
	}

	## Emits the shared `__bound_self_destroy` and `__bound_self_visit` helpers once per module
	## so bound instance method references can use the receiver directly as `SpecClosure:env`
	## with zero extra environment heap allocation and full ARC / cycle-collector support.
	## Emits the shared `__bound_self_destroy` and `__bound_self_visit` helpers once per module.
	Function is ensureBoundSelfHelpers(){
		if { b:emittedBoundSelfHelpers } then { return; }
		b:emittedBoundSelfHelpers: true;
		local IrFnState is saved: b:saveFnState();
		b:resetFnState();

		local IrFunction is dFn: (name: '__bound_self_destroy', retType: IrType:Void);
		dFn:addParam(name: '%env', ty: IrType:Ptr);
		local IrBlock is dEntry: dFn:addBlock(label: 'entry');
		b:curFn: dFn;
		b:switchBlock(blk: dEntry);
		b:tmpCounter: 0;
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'spec_rt_release', argTypes: [IrType:Ptr], args: ['%env']
		));
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: dFn);

		local IrFunction is vFn: (name: '__bound_self_visit', retType: IrType:Void);
		vFn:addParam(name: '%env', ty: IrType:Ptr);
		vFn:addParam(name: '%cb', ty: IrType:Ptr);
		local IrBlock is vEntry: vFn:addBlock(label: 'entry');
		b:curFn: vFn;
		b:switchBlock(blk: vEntry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		local String is vAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: vAddr, val: '%env', fromType: IrType:Ptr, toType: IrType:I64));
		local String is vNz: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: vNz, op: '!=', lhs: vAddr, rhs: '0', ty: IrType:I64));
		local String is callLbl: b:nextLabel(prefix: 'bvis_call');
		local String is endLbl: b:nextLabel(prefix: 'bvis_end');
		b:terminate(inst: IrInst:CondBr(cond: vNz, thenLabel: callLbl, elseLabel: endLbl));
		local IrBlock is cBlk: vFn:addBlock(label: callLbl);
		b:switchBlock(blk: cBlk);
		b:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%cb', argTypes: [IrType:I64], args: [vAddr]));
		b:terminate(inst: IrInst:Br(target: endLbl));
		local IrBlock is eBlk: vFn:addBlock(label: endLbl);
		b:switchBlock(blk: eBlk);
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: vFn);
		b:mod:addVisitEntry(destroyFn: '__bound_self_destroy', visitFn: '__bound_self_visit');

		b:restoreFnState(st: saved);
	}

	## Appends omitted trailing default parameter values into [callArgTypes] / [callArgVals].
	local Function is appendOmittedThunkDefaults(
		[Parameter] is params,
		Int is boundArity,
		[IrType] is callArgTypes,
		[String] is callArgVals
	){
		local Int is di: boundArity;
		while { di < params:length() } {
			local Parameter is dp: params:get(index: di);
			local IrType is dty: b:irTypeForNode(t: dp:paramType);
			if { dty == IrType:Void } then { dty: IrType:Ptr; }
			local String is dval: if({ dp:hasDefault }, {
				b:lowerExpr(expr: dp:defaultExpr)
			}, {
				if({ dp:isVariadic && dty == IrType:Ptr }, {
					local String is mapStruct: if({ b:mod:findStruct(name: 'Map__String__Any'):name != '' }, { 'Map__String__Any' }, { 'Map' });
					local String is mObj: b:nextTmp();
					b:emit(inst: IrInst:AllocObj(dst: mObj, structName: mapStruct, destroyFn: b:destroyFnFor(structName: mapStruct)));
					local String is kkV: b:nextTmp();
					b:emit(inst: IrInst:ConstInt(dst: kkV, value: 1));
					local String is vkV: b:nextTmp();
					b:emit(inst: IrInst:ConstInt(dst: vkV, value: 2));
					b:emit(inst: IrInst:IrCall(
						dst: '', hasDst: false, retType: IrType:Void,
						callee: "{{mapStruct}}_init", argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [mObj, kkV, vkV]
					));
					b:emitClaimPool(val: mObj);
					mObj
				}, {
					if({ dty == IrType:Ptr }, { 'null' }, { '0' })
				})
			});
			callArgTypes:push(item: dty);
			callArgVals:push(item: dval);
			di++;
		}
	}

	## Allocates a `SpecClosure` via `spec_rt_closure_new_arity` and claims it onto the pool.
	local Function of String is emitWrapClosure(String is fnPtr, String is envPtr, String is destroyPtr, Int is arity){
		local String is arityV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: arityV, value: arity));
		local String is clsTmp: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: clsTmp, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_closure_new_arity',
			argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I64],
			args: [fnPtr, envPtr, destroyPtr, arityV]
		));
		b:emitClaimPool(val: clsTmp);
		return clsTmp;
	}

	## Runs [emitBody] inside a clean isolated thunk [IrFunction] context, restoring outer builder state.
	local Function is emitInIsolatedThunk(IrFunction is tFn, Function is emitBody){
		local IrFnState is saved: b:saveFnState();
		b:resetFnState();

		local IrBlock is entryBlk: tFn:addBlock(label: 'entry');
		b:curFn: tFn;
		b:switchBlock(blk: entryBlk);

		tFn:isSpecializedGeneric: true;
		emitBody();
		b:mod:addFunction(fn: tFn);

		b:restoreFnState(st: saved);
	}

	## Emits a cached forwarding thunk for a held method reference or a bound instance method
	## reference that omits trailing defaulted parameters.
	local Function of String is ensureMethodRefThunk(
		String is thunkName,
		Boolean is isHeld,
		Int is vslot,
		String is recvStruct,
		String is dirCallee,
		Int is boundArity
	){
		if { b:emittedMethodRefThunks:has(key: thunkName) } then { return thunkName; }
		b:emittedMethodRefThunks:set(key: thunkName, value: thunkName);
		local [Parameter] is emptyPs: [];
		local [Parameter] is params: b:methodParams:get(key: dirCallee, default: emptyPs);
		local IrType is retTy: b:methodRetTypes:get(key: dirCallee, default: IrType:Void);
		local IrFunction is tFn: (name: thunkName, retType: retTy);
		tFn:sourceFile: b:curFn:sourceFile;
		tFn:line: b:currentLine;
		tFn:addParam(name: '%env', ty: IrType:Ptr);
		local [IrType] is callArgTypes: [];
		local [String] is callArgVals: [];
		if { !isHeld } then {
			callArgTypes:push(item: IrType:Ptr);
			callArgVals:push(item: '%env');
		}
		times boundArity { (Int is pi)
			local IrType is pty: if({ pi < params:length() }, { b:irTypeForNode(t: params:get(index: pi):paramType) }, { IrType:I64 });
			if { pty == IrType:Void } then { pty: IrType:Ptr; }
			local String is pName: "%arg_{{pi}}";
			tFn:addParam(name: pName, ty: pty);
			callArgTypes:push(item: pty);
			callArgVals:push(item: pName);
		}
		emitInIsolatedThunk(tFn: tFn, emitBody: local Function(){
			appendOmittedThunkDefaults(params: params, boundArity: boundArity, callArgTypes: callArgTypes, callArgVals: callArgVals);
			local String is resVal: '';
			if { isHeld } then {
				local Boolean is hasDst: retTy != IrType:Void;
				if { hasDst } then { resVal: b:nextTmp(); }
				b:emit(inst: IrInst:IrCall(dst: resVal, hasDst: hasDst, retType: retTy, callee: dirCallee, argTypes: callArgTypes, args: callArgVals));
				b:emitCheckUnwindAfterCall(callee: dirCallee);
			} else {
				resVal: emitVtableOrDirectCall(
					vslot: vslot, recvStruct: recvStruct, dirCallee: dirCallee,
					callRetTy: retTy, retTy: retTy, argTypes: callArgTypes, argVals: callArgVals
				);
			}
			if { retTy != IrType:Void } then {
				b:terminate(inst: IrInst:Ret(hasVal: true, val: resVal, ty: retTy));
			} else {
				b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			}
		});
		return thunkName;
	}

	## Emits a cached constructor factory function `Class__ctor_ref[_<ov>]_<arity>(%env, args...) -> ptr`
	## that allocates an instance of [clsStruct], runs its init chain (including omitted defaults),
	## claims it onto the caller's pool, and returns it.
	local Function of String is ensureCtorFactoryThunk(
		String is thunkName,
		String is clsStruct,
		String is qname,
		Int is ovIdx,
		Int is boundArity
	){
		if { b:emittedMethodRefThunks:has(key: thunkName) } then { return thunkName; }
		b:emittedMethodRefThunks:set(key: thunkName, value: thunkName);
		local String is ctorSuf: if({ ovIdx > 0 }, { "_{{(ovIdx + 1)}}" }, { '' });
		local String is ctorKey: "{{clsStruct}}_init{{ctorSuf}}";
		local Boolean is runOwnFieldInitFirst: false;
		if { !b:methodParams:has(key: ctorKey) } then {
			local String is qLookup: if({ b:clsMap:has(key: qname) }, { qname }, { clsStruct });
			local String is parentInit: b:findParentMethodImpl(clsName: qLookup, methodName: 'init', suffix: ctorSuf);
			if { parentInit != '' && parentInit != 'null' } then {
				if { !b:methodParams:has(key: clsStruct . '_init') && b:mod:findStruct(name: clsStruct):name != '' } then {
					runOwnFieldInitFirst: true;
				}
				ctorKey: parentInit;
			} else {
				if { boundArity == 0 && b:mod:findStruct(name: clsStruct):name != '' } then {
					ctorKey: clsStruct . '_init';
				}
			}
		}
		local [Parameter] is emptyPs: [];
		local [Parameter] is params: b:methodParams:get(key: ctorKey, default: emptyPs);
		local IrFunction is tFn: (name: thunkName, retType: IrType:Ptr);
		tFn:sourceFile: b:curFn:sourceFile;
		tFn:line: b:currentLine;
		tFn:addParam(name: '%env', ty: IrType:Ptr);
		local [IrType] is callArgTypes: [IrType:Ptr];
		local [String] is callArgVals: [];
		times boundArity { (Int is pi)
			local IrType is pty: if({ pi < params:length() }, { b:irTypeForNode(t: params:get(index: pi):paramType) }, { IrType:I64 });
			if { pty == IrType:Void } then { pty: IrType:Ptr; }
			local String is pName: "%arg_{{pi}}";
			tFn:addParam(name: pName, ty: pty);
			callArgTypes:push(item: pty);
			callArgVals:push(item: pName);
		}
		emitInIsolatedThunk(tFn: tFn, emitBody: local Function(){
			local String is obj: b:nextTmp();
			b:emit(inst: IrInst:AllocObj(dst: obj, structName: clsStruct, destroyFn: b:destroyFnFor(structName: clsStruct)));
			if { runOwnFieldInitFirst } then {
				b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: clsStruct . '_init', argTypes: [IrType:Ptr], args: [obj]));
			}
			local [String] is fullArgVals: [obj];
			times callArgVals:length() { (Int is ci) fullArgVals:push(item: callArgVals:get(index: ci)); }
			appendOmittedThunkDefaults(params: params, boundArity: boundArity, callArgTypes: callArgTypes, callArgVals: fullArgVals);
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: ctorKey, argTypes: callArgTypes, args: fullArgVals));
			b:emitCheckUnwindAfterCall(callee: ctorKey);
			b:emitClaimPool(val: obj);
			b:terminate(inst: IrInst:Ret(hasVal: true, val: obj, ty: IrType:Ptr));
		});
		return thunkName;
	}

	## Lowers a first-class method reference (`vm:onAppInput`, `:handleClick`, `Math:clamp`, `Point:init`)
	## into a `SpecClosure` with bind-time vtable resolution for virtual instance methods.
	local Function is registerSysAbiLinks(ClassInfo is cls){
		each cls:metadataStringList(fieldName: 'linkLibs') { (String is lib)
			b:mod:addLinkLib(lib: lib);
		}
		each cls:metadataStringList(fieldName: 'linkFrameworks') { (String is fw)
			b:mod:addLinkFramework(fw: fw);
		}
	}

	local Function is ensureSysAbiExternDeclared(ClassInfo is cls, Member is m){
		registerSysAbiLinks(cls: cls);
		if { seenSysAbiExterns:has(key: m:name) } then { return; }
		seenSysAbiExterns:set(key: m:name, value: true);
		local IrType is retTy: b:methodReturnType(mt: m:memberType);
		local IrFunction is extFn: (name: m:name, retType: retTy);
		extFn:isExternal: true;
		extFn:isCAbi: true;
		extFn:sysAbiOs: cls:sysAbiTargetOs();
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			if { p:isVariadic } then {
				extFn:isVariadic: true;
			} else {
				extFn:addParam(name: '%p_' . p:name, ty: b:irTypeForNode(t: p:paramType));
			}
		}
		b:mod:addFunction(fn: extFn);
	}

	local Function of Member is findHeldMemberOnClass(ClassInfo is cls, String is mname){
		local Member is found: (kind: MemberKind:METHOD);
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == mname && m:hasModifier(kw: Keyword:HELD) } then {
				return m;
			}
			mi++;
		}
		return found;
	}

	local Function of ClassInfo is lookupSysAbiClass(String is nm){
		if { nm == '' } then { return ClassInfo:EMPTY; }
		local ClassInfo is cls: b:clsMap:get(key: nm, default: ClassInfo:EMPTY);
		if { cls:name == '' && b:clsQNameMap:has(key: nm) } then {
			cls: b:clsMap:get(key: b:clsQNameMap:get(key: nm, default: nm), default: ClassInfo:EMPTY);
		}
		if { cls:name != '' && cls:isSysAbi() } then { return cls; }
		return ClassInfo:EMPTY;
	}

	local Function of ClassInfo is resolveSysAbiTargetClass(Expression is target){
		local String is nm: match(on: target, when: [
			Expression:Ident: local Function of String(String is id){ return id; },
			Expression:Path: local Function of String([String] is segs){
				if { segs:length() == 0 } then { return ''; }
				local String is full: Array(segs):join(separator: ':');
				if { b:clsMap:has(key: full) } then { return full; }
				return segs:get(index: segs:length() - 1);
			},
			else: { '' }
		]);
		return lookupSysAbiClass(nm: nm);
	}

	local Function of String is lowerSysAbiFnPtr(Expression is expr){
		local ClassInfo is cls: lookupSysAbiClass(nm: expr:methodRefOwner);
		if { cls:name == '' } then { return 'null'; }
		local String is tgtOs: cls:sysAbiTargetOs();
		if { tgtOs != '' && tgtOs != b:effectiveTargetOs() } then {
			return 'null';
		}
		local Member is m: findHeldMemberOnClass(cls: cls, mname: expr:methodRefName);
		if { m:name == '' } then { return 'null'; }
		local String is symName: '';
		if { m:isAbstract } then {
			ensureSysAbiExternDeclared(cls: cls, m: m);
			symName: m:name;
		} else {
			symName: "{{b:irStructNameForClass(cls: cls)}}_{{m:name}}";
		}
		local String is fnPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: fnPtr, globalName: symName));
		return fnPtr;
	}

	local Function of IrType is promoteCAbiVarArgType(IrType is ty){
		if { ty == IrType:F32 } then { return IrType:F64; }
		if { ty == IrType:I1 || ty == IrType:I8 || ty == IrType:I16 } then { return IrType:I32; }
		return ty;
	}

	local Function of String is lowerSysAbiCall(Expression is expr, CallData is call, ClassInfo is cls, Member is m){
		local IrType is retTy: b:methodReturnType(mt: m:memberType);
		local String is tgtOs: cls:sysAbiTargetOs();
		if { tgtOs != '' && tgtOs != b:effectiveTargetOs() } then {
			return if({ retTy == IrType:Void }, { '' }, { b:emitDefaultVal(ty: retTy) });
		}
		local Boolean is isExtern: m:isAbstract;
		local Boolean is hasVar: false;
		local [IrType] is fixedTypes: [];
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			if { p:isVariadic } then {
				hasVar: true;
			} else {
				fixedTypes:push(item: b:irTypeForNode(t: p:paramType));
			}
		}
		local String is callee: '';
		if { isExtern } then {
			ensureSysAbiExternDeclared(cls: cls, m: m);
			callee: m:name;
		} else {
			callee: "{{b:irStructNameForClass(cls: cls)}}_{{m:name}}";
		}
		local Int is nFixed: fixedTypes:length();
		local [String] is fixedVals: [];
		times nFixed { (Int is _fi) fixedVals:push(item: ''); }
		local [IrType] is varArgTypes: [];
		local [String] is varArgVals: [];
		times call:args:length() { (Int is ai)
			local NamedArg is na: call:args:get(index: ai);
			local Expression is ae: na:value;
			local String is rawV: b:lowerExpr(expr: ae);
			local IrType is srcTy: b:irTypeForSem(st: ae:getSemType());
			local Int is pIdx: ai;
			if { na:name != '' } then {
				times nFixed { (Int is fi)
					if { m:params:get(index: fi):name == na:name } then { pIdx: fi; }
				}
			}
			if { pIdx < nFixed } then {
				local IrType is wantTy: fixedTypes:get(index: pIdx);
				fixedVals:set(index: pIdx, item: b:castIfNeeded(val: rawV, fromTy: srcTy, toTy: wantTy));
			} else {
				local IrType is promTy: promoteCAbiVarArgType(ty: srcTy);
				local String is promV: if({ promTy != srcTy }, { b:castIfNeeded(val: rawV, fromTy: srcTy, toTy: promTy) }, { rawV });
				varArgTypes:push(item: promTy);
				varArgVals:push(item: promV);
			}
		}
		local [IrType] is argTypes: [];
		local [String] is argVals: [];
		times nFixed { (Int is fi)
			local IrType is wt: fixedTypes:get(index: fi);
			local String is fv: fixedVals:get(index: fi, default: '');
			if { fv == '' } then {
				local Parameter is fp: m:params:get(index: fi);
				if { fp:hasDefault } then {
					local String is dv: b:lowerExpr(expr: fp:defaultExpr);
					local IrType is dty: b:irTypeForSem(st: fp:defaultExpr:getSemType());
					fv: if({ dty != IrType:Void && dty != wt }, { b:castIfNeeded(val: dv, fromTy: dty, toTy: wt) }, { dv });
				} else {
					fv: b:emitDefaultVal(ty: wt);
				}
			}
			argTypes:push(item: wt);
			argVals:push(item: fv);
		}
		times varArgVals:length() { (Int is vi)
			argTypes:push(item: varArgTypes:get(index: vi));
			argVals:push(item: varArgVals:get(index: vi));
		}
		local Boolean is hasDst: retTy != IrType:Void;
		local String is dst: if({ hasDst }, { b:nextTmp() }, { '' });
		if { hasVar } then {
			b:emit(inst: IrInst:IrCallVariadic(
				dst: dst, hasDst: hasDst, retType: retTy, callee: callee,
				fixedTypes: fixedTypes, argTypes: argTypes, args: argVals
			));
		} else {
			b:emit(inst: IrInst:IrCall(
				dst: dst, hasDst: hasDst, retType: retTy, callee: callee,
				argTypes: argTypes, args: argVals
			));
		}
		return dst;
	}

	Function of String is lowerMethodRef(Expression is expr, String is recvObj, String is recvStruct){
		if { expr:isSysAbiFnPtr } then {
			return lowerSysAbiFnPtr(expr: expr);
		}
		local String is mname: expr:methodRefName;
		local String is ovSuf: if({ expr:methodRefOverload > 0 }, { "_{{(expr:methodRefOverload + 1)}}" }, { '' });
		local String is ownerStruct: b:cStructName(qname: expr:methodRefOwner);
		if { b:mod:findStruct(name: ownerStruct):name == '' && b:clsQNameMap:has(key: expr:methodRefOwner) } then {
			ownerStruct: b:cStructName(qname: b:clsQNameMap:get(key: expr:methodRefOwner, default: expr:methodRefOwner));
		}
		local Int is boundArity: if({ expr:methodRefBoundArity >= 0 }, { expr:methodRefBoundArity }, { 0 });

		if { expr:methodRefIsCtor } then {
			local String is cThunk: ensureCtorFactoryThunk(
				thunkName: "__ctor_ref_{{ownerStruct}}{{ovSuf}}_{{boundArity}}",
				clsStruct: ownerStruct, qname: expr:methodRefOwner, ovIdx: expr:methodRefOverload, boundArity: boundArity
			);
			local String is cFnPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: cFnPtr, globalName: cThunk));
			return emitWrapClosure(fnPtr: cFnPtr, envPtr: 'null', destroyPtr: 'null', arity: boundArity);
		}
		if { expr:methodRefIsHeld } then {
			local String is heldCallee: "{{ownerStruct}}_{{mname}}{{ovSuf}}";
			local String is hThunk: ensureMethodRefThunk(
				thunkName: "__held_ref_{{heldCallee}}_{{boundArity}}",
				isHeld: true, vslot: -1, recvStruct: ownerStruct, dirCallee: heldCallee, boundArity: boundArity
			);
			local String is hFnPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: hFnPtr, globalName: hThunk));
			return emitWrapClosure(fnPtr: hFnPtr, envPtr: 'null', destroyPtr: 'null', arity: boundArity);
		}

		ensureBoundSelfHelpers();
		local String is useStruct: if({ recvStruct != '' }, { recvStruct }, { ownerStruct });
		local String is dirCallee: "{{ownerStruct}}_{{mname}}{{ovSuf}}";
		local Int is vslot: -1;
		local String is recvBase: b:specBaseMap:get(key: useStruct, default: '');
		local Boolean is isBuiltinOrFinal: recvBase == 'Map' || recvBase == 'Table' || recvBase == 'Array' || useStruct == 'String'
			|| useStruct == 'Str' || useStruct == 'Array' || useStruct == 'Map' || useStruct == 'Table' || useStruct == 'Math' || useStruct == 'List';
		if { !isBuiltinOrFinal } then {
			local IrStruct is rst: b:mod:findStruct(name: useStruct);
			local String is vkey: if({ expr:methodRefOverload > 0 }, { "{{mname}}_{{(expr:methodRefOverload + 1)}}" }, { mname });
			vslot: rst:vtableSlot(mname: vkey);
			if { vslot >= 0 && vslot < rst:vtableFns:length() } then {
				local String is vtFn: rst:vtableFns:get(index: vslot);
				if { vtFn != '' && vtFn != 'null' } then { dirCallee: vtFn; }
			}
		}
		if { !b:methodParams:has(key: dirCallee) } then {
			local String is directFn: "{{useStruct}}_{{mname}}{{ovSuf}}";
			if { b:methodParams:has(key: directFn) } then {
				dirCallee: directFn;
			} else {
				local String is parentFn: b:findParentMethodImpl(clsName: useStruct, methodName: mname, suffix: ovSuf);
				if { parentFn != '' && parentFn != 'null' } then { dirCallee: parentFn; }
			}
		}

		local [Parameter] is emptyPs: [];
		local [Parameter] is allPs: b:methodParams:get(key: dirCallee, default: emptyPs);
		b:emit(inst: IrInst:Retain(val: recvObj));
		local String is fnPtr: '';
		if { boundArity < allPs:length() } then {
			local String is dThunk: ensureMethodRefThunk(
				thunkName: "__bound_def_{{useStruct}}_{{mname}}{{ovSuf}}_{{boundArity}}",
				isHeld: false, vslot: vslot, recvStruct: useStruct, dirCallee: dirCallee, boundArity: boundArity
			);
			fnPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: fnPtr, globalName: dThunk));
		} else {
			if { vslot >= 0 } then {
				local String is vtPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: recvObj, structName: useStruct, fieldIndex: 1));
				local String is vtRaw: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: vtRaw, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is vtBase: vtRaw;
				if { vslot >= 3 } then {
					local String is tagPtr: b:nextTmp();
					b:emit(inst: IrInst:GlobalAddr(dst: tagPtr, globalName: ".typename.{{useStruct}}"));
					vtBase: b:nextTmp();
					b:emit(inst: IrInst:IrCall(
						dst: vtBase, hasDst: true, retType: IrType:Ptr,
						callee: '__spec_vtable_for', argTypes: [IrType:Ptr, IrType:Ptr], args: [vtRaw, tagPtr]
					));
				}
				local String is slotPtr: b:nextTmp();
				b:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: vslot));
				fnPtr: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
			} else {
				fnPtr: b:nextTmp();
				b:emit(inst: IrInst:GlobalAddr(dst: fnPtr, globalName: dirCallee));
			}
		}
		local String is destroyPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: destroyPtr, globalName: '__bound_self_destroy'));
		return emitWrapClosure(fnPtr: fnPtr, envPtr: recvObj, destroyPtr: destroyPtr, arity: boundArity);
	}

	local Function of Array of String is collectAnonCaptures([Parameter] is params, [Statement] is body){
		local Map of Boolean is bound: Map();
		times params:length() { (Int is bpi)
			bound:set(key: params:get(index: bpi):name, value: true);
		}
		local Map of Boolean is outerKeys: Map();
		local Array of String is lsKeys: b:localSlots:keys();
		times lsKeys:length() { (Int is lki)
			outerKeys:set(key: lsKeys:get(index: lki, default: ''), value: true);
		}
		local Array of String is captures: Array();
		b:collectFreeInStmts(stmts: body, bound: bound, outerSlots: outerKeys, seen: Map(), out: captures);
		return captures;
	}

	local Function is bindAnonParams([Parameter] is params){
		local Int is pi: 0;
		while { pi < params:length() } {
			local Parameter is p: params:get(index: pi);
			local IrType is pty: b:irTypeForNode(t: p:paramType);
			local Boolean is pArc: b:isArcTypeNode(t: p:paramType);
			local String is slot: '%slot_' . p:name;
			b:localSlots:set(key: p:name, value: slot);
			b:localTypes:set(key: p:name, value: pty);
			b:localIsArc:set(key: p:name, value: pArc);
			b:localSemTypes:set(key: p:name, value: SemTypes:fromAstType(t: p:paramType));
			if { b:shouldBoxLocal(name: p:name, isArc: pArc) } then {
				b:boxedLocals:set(key: p:name, value: true);
				b:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
				local String is boxPtr: b:emitNewBox(initVal: '%p_' . p:name, ty: pty, isArc: pArc);
				b:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
			} else {
				b:emit(inst: IrInst:Alloca(slot: slot, ty: pty));
				b:emit(inst: IrInst:Store(slot: slot, val: '%p_' . p:name, ty: pty));
			}
			pi++;
		}
	}

	local Function is emitAnonFnBody(
		String is fnName,
		String is envStructName,
		String is srcFile,
		String is ownerOs,
		Type is retTypeNode,
		IrType is retTy,
		[Parameter] is params,
		[Statement] is body,
		Array of String is captures,
		Map of IrType is savedTypes,
		Map of Boolean is savedIsArc,
		Map of SemType is savedSemTypes,
		Map of Boolean is savedBoxed,
		Map of Boolean is savedByVal
	){
		b:curFnErrHandlerCallee: '';
		b:curFnErrHandlerClass: '';
		b:curFnErrPushedSlot: '';
		b:curInlineCatchLbl: '';
		b:resetFnState();
		b:curFnRetSem: SemTypes:fromAstType(t: retTypeNode);

		local IrFunction is fn: (name: fnName, retType: retTy);
		fn:sysAbiOs: ownerOs;
		fn:sourceFile: srcFile;
		fn:line: b:currentLine;
		fn:addParam(name: '%env', ty: IrType:Ptr);
		local Int is pi: 0;
		while { pi < params:length() } {
			local Parameter is p: params:get(index: pi);
			fn:addParam(name: '%p_' . p:name, ty: b:irTypeForNode(t: p:paramType));
			pi++;
		}

		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:resetScopes();

		local Map of Boolean is decls: Map();
		times params:length() { (Int is dpi)
			decls:set(key: params:get(index: dpi):name, value: true);
		}
		b:collectDeclNamesInStmts(stmts: body, decls: decls);
		b:collectAllAnonCapturesInStmts(stmts: body, decls: decls, out: b:capturedNames);
		b:splitByValCaptures(stmts: body);
		b:curFnRetIsArc: b:isArcTypeNode(t: retTypeNode);
		b:emitPoolEnter();
		b:emitDeferFrameEnter(bodyStmts: body);

		# Unpack captured variables from %env into local slots
		times captures:length() { (Int is uci)
			local String is cname: captures:get(index: uci, default: '');
			local IrType is cty: savedTypes:get(key: cname, default: IrType:I64);
			local Boolean is cArc: savedIsArc:get(key: cname, default: false);
			local Boolean is isByVal: cname != ':' && savedByVal:has(key: cname) && !savedBoxed:has(key: cname);
			local IrType is envFieldTy: if({ isByVal }, { cty }, { IrType:Ptr });
			local String is fPtr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: '%env', structName: envStructName, fieldIndex: uci + 2));
			local String is loaded: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: loaded, slot: fPtr, ty: envFieldTy));
			b:localTypes:set(key: cname, value: cty);
			b:localIsArc:set(key: cname, value: cArc);
			b:localSemTypes:set(key: cname, value: savedSemTypes:get(key: cname, default: SemTypes:EMPTY));
			if { cname == ':' } then {
				local String is capSlot: '%cap__recv';
				b:localSlots:set(key: cname, value: capSlot);
				b:emit(inst: IrInst:Alloca(slot: capSlot, ty: cty));
				b:emit(inst: IrInst:Store(slot: capSlot, val: loaded, ty: cty));
			} else if { isByVal } then {
				local String is capSlot: '%cap_' . cname;
				b:localSlots:set(key: cname, value: capSlot);
				b:byValCapturedNames:set(key: cname, value: true);
				b:emit(inst: IrInst:Alloca(slot: capSlot, ty: cty));
				b:emit(inst: IrInst:Store(slot: capSlot, val: loaded, ty: cty));
			} else if { savedBoxed:has(key: cname) } then {
				local String is capSlot: '%cap_' . cname;
				b:localSlots:set(key: cname, value: capSlot);
				b:boxedLocals:set(key: cname, value: true);
				b:emit(inst: IrInst:Alloca(slot: capSlot, ty: IrType:Ptr));
				b:emit(inst: IrInst:Store(slot: capSlot, val: loaded, ty: IrType:Ptr));
			} else {
				b:localSlots:set(key: cname, value: loaded);
			}
		}

		bindAnonParams(params: params);

		b:lowerFnBody(stmts: body, retTy: retTy);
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
		b:curPoolMark: '';
		b:mod:addFunction(fn: fn);
	}

	local Function is emitAnonEnvHelpers(
		String is envStructName,
		String is destroyName,
		String is srcFile,
		String is ownerOs,
		Array of String is captures,
		Map of Boolean is savedIsArc,
		Map of Boolean is savedBoxed,
		Map of Boolean is savedByVal
	){
		local IrFunction is dFn: (name: destroyName, retType: IrType:Void);
		dFn:sysAbiOs: ownerOs;
		dFn:sourceFile: srcFile;
		dFn:line: b:currentLine;
		dFn:addParam(name: '%env', ty: IrType:Ptr);
		local IrBlock is dEntry: dFn:addBlock(label: 'entry');
		b:curFn: dFn;
		b:switchBlock(blk: dEntry);
		b:tmpCounter: 0;
		times captures:length() { (Int is dci)
			local String is cname: captures:get(index: dci, default: '');
			local Boolean is cArc: savedIsArc:get(key: cname, default: false);
			local Boolean is isByValArc: cname != ':' && savedByVal:has(key: cname) && !savedBoxed:has(key: cname) && cArc;
			if { (cname == ':' && cArc) || savedBoxed:has(key: cname) || isByValArc } then {
				local String is dfPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: dfPtr, objPtr: '%env', structName: envStructName, fieldIndex: dci + 2));
				local String is dVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: dVal, slot: dfPtr, ty: IrType:Ptr));
				b:emit(inst: IrInst:Release(val: dVal));
			}
		}
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_release', argTypes: [IrType:Ptr], args: ['%env']));
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: dFn);

		local String is visitName: envStructName . '_visit';
		local IrFunction is vFn: (name: visitName, retType: IrType:Void);
		vFn:sysAbiOs: ownerOs;
		vFn:sourceFile: srcFile;
		vFn:line: b:currentLine;
		vFn:addParam(name: '%env', ty: IrType:Ptr);
		vFn:addParam(name: '%cb', ty: IrType:Ptr);
		local IrBlock is vEntry: vFn:addBlock(label: 'entry');
		b:curFn: vFn;
		b:switchBlock(blk: vEntry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		times captures:length() { (Int is vci)
			local String is cname: captures:get(index: vci, default: '');
			local Boolean is cArc: savedIsArc:get(key: cname, default: false);
			local Boolean is isByValArc: cname != ':' && savedByVal:has(key: cname) && !savedBoxed:has(key: cname) && cArc;
			if { (cname == ':' && cArc) || savedBoxed:has(key: cname) || isByValArc } then {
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
			}
		}
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: vFn);
		if { ownerOs == '' } then {
			b:mod:addVisitEntry(destroyFn: destroyName, visitFn: visitName);
		}
	}

	local Function of String is emitAnonClosureAlloc(
		String is fnName,
		String is envStructName,
		String is destroyName,
		Array of String is captures,
		[Parameter] is params,
		Boolean is isConcurrentTask: false
	){
		local String is envVal: 'null';
		local String is destroyPtr: 'null';
		if { captures:length() > 0 } then {
			envVal: b:nextTmp();
			b:emit(inst: IrInst:AllocObj(dst: envVal, structName: envStructName, destroyFn: 'null'));
			times captures:length() { (Int is oci)
				local String is cname: captures:get(index: oci, default: '');
				local String is oSlot: b:localSlots:get(key: cname, default: '');
				local IrType is oTy: b:localTypes:get(key: cname, default: IrType:I64);
				local Boolean is oArc: b:localIsArc:get(key: cname, default: false);
				if { b:lazyLocalStateSlots:has(key: cname) } then {
					local String is _ensuredLazy: b:emitLoadLocal(name: cname, ty: oTy);
				}
				local String is dstPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: dstPtr, objPtr: envVal, structName: envStructName, fieldIndex: oci + 2));
				local Boolean is isByVal: cname != ':' && b:byValCapturedNames:has(key: cname) && !b:boxedLocals:has(key: cname);
				if { isByVal } then {
					local String is oVal: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: oVal, slot: oSlot, ty: oTy));
					if { oArc } then {
						b:emit(inst: IrInst:Retain(val: oVal));
					}
					b:emit(inst: IrInst:Store(slot: dstPtr, val: oVal, ty: oTy));
				} else if { isConcurrentTask && cname != ':' && b:boxedLocals:has(key: cname) } then {
					local String is snapVal: b:emitLoadLocal(name: cname, ty: oTy);
					local String is freshBox: b:emitNewBox(initVal: snapVal, ty: oTy, isArc: oArc);
					b:emit(inst: IrInst:Retain(val: freshBox));
					b:emit(inst: IrInst:Store(slot: dstPtr, val: freshBox, ty: IrType:Ptr));
				} else {
					if { cname == ':' || b:boxedLocals:has(key: cname) } then {
						local String is oVal: b:nextTmp();
						local IrType is loadTy: if({ cname == ':' }, { oTy }, { IrType:Ptr });
						b:emit(inst: IrInst:Load(dst: oVal, slot: oSlot, ty: loadTy));
						if { oArc || b:boxedLocals:has(key: cname) } then {
							b:emit(inst: IrInst:Retain(val: oVal));
						}
						b:emit(inst: IrInst:Store(slot: dstPtr, val: oVal, ty: IrType:Ptr));
					} else {
						b:emit(inst: IrInst:Store(slot: dstPtr, val: oSlot, ty: IrType:Ptr));
					}
				}
			}
			destroyPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: destroyPtr, globalName: destroyName));
		}

		local String is fnPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: fnPtr, globalName: fnName));
		local Int is reqArity: 0;
		times params:length() { (Int is api)
			if { !params:get(index: api):hasDefault } then { reqArity++; }
		}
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
		local IrType is cRetTy: b:irTypeForSem(st: expr:getSemType());
		local String is retKey: cRetTy as String;
		local Int is passedArity: call:args:length();
		local Int is maxReq: b:maxClosureReqArity:get(key: retKey, default: 999);
		if { passedArity < maxReq } then {
			local String is passedArityV: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: passedArityV, value: passedArity));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'spec_rt_check_closure_arity', argTypes: [IrType:Ptr, IrType:I64], args: [cObj, passedArityV]
			));
		}
		local String is fnPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 0));
		local String is fnPtrVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
		local String is envPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 1));
		local String is envVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
		local [IrType] is cArgT: [IrType:Ptr];
		local [String] is cArgV: [envVal];
		local Int is cai: 0;
		while { cai < call:args:length() } {
			local NamedArg is cna: call:args:get(index: cai);
			local Expression is cav: cna:value;
			local IrType is caty: b:irTypeForSem(st: cav:getSemType());
			if { caty == IrType:Void } then {
				caty: match(on: cav, when: [
					Expression:StringLit: local Function of IrType(String is s){ return IrType:Ptr; },
					Expression:ArrayLit: local Function of IrType([Expression] is items){ return IrType:Ptr; },
					Expression:MapLit: local Function of IrType([Expression] is keys, [Expression] is vals){ return IrType:Ptr; },
					Expression:AnonFn: local Function of IrType(Type is retT, [Parameter] is ps, [Statement] is bs){ return IrType:Ptr; },
					Expression:FloatLit: local Function of IrType(String is t){ return IrType:F64; },
					Expression:BoolLit: local Function of IrType(Boolean is b){ return IrType:I1; },
					else: { IrType:I64 }
				]);
			}
			cArgT:push(item: caty);
			cArgV:push(item: b:lowerExpr(expr: cav));
			cai++;
		}
		local Boolean is cHasDst: cRetTy != IrType:Void;
		local String is cDst: '';
		if { cHasDst } then { cDst: b:nextTmp(); }
		b:emit(inst: IrInst:IndirectCall(dst: cDst, hasDst: cHasDst, retType: cRetTy, fnPtr: fnPtrVal, argTypes: cArgT, args: cArgV));
		local String is unwindKey: if({ expr:getSemType():isAny() }, { '__indirect__' }, { "__closure__{{retKey}}:{{passedArity}}" });
		b:emitCheckUnwindAfterCall(callee: unwindKey);
		return cDst;
	}

	local Function of Boolean is isPathWithReceiver([String] is segs){
		if { segs:length() < 2 } then { return false; }
		local String is s0: segs:get(index: 0);
		local String is s1: segs:get(index: 1);
		if { s0 == ':' || b:localSlots:has(key: s0) } then { return true; }
		if { b:heldFields:has(key: "{{b:currentClass}}:{{s0}}") || b:heldFields:has(key: "{{s0}}:{{s1}}") } then { return true; }
		return b:localSlots:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: s0) >= 0;
	}

	local Function of String is resolveClsMapKeyForBase(String is baseNm){
		local String is k: baseNm;
		if { !b:clsMap:has(key: k) && b:clsQNameMap:has(key: baseNm) } then {
			k: b:clsQNameMap:get(key: baseNm, default: baseNm);
		}
		if { !b:clsMap:has(key: k) } then {
			local String is cs: b:cStructName(qname: k);
			if { b:clsMap:has(key: cs) } then {
				return cs;
			}
			if { b:structToQName:has(key: cs) } then {
				return b:structToQName:get(key: cs, default: cs);
			}
		}
		return k;
	}

	local Function of Boolean is isStrictSubclassBase(String is subBase, String is supBase){
		local String is subKey: resolveClsMapKeyForBase(baseNm: subBase);
		local String is supKey: resolveClsMapKeyForBase(baseNm: supBase);
		if { subKey == '' || supKey == '' || subKey == supKey } then { return false; }
		if { !b:clsMap:has(key: subKey) || !b:clsMap:has(key: supKey) } then { return false; }
		local [ClassInfo] is work: [b:clsMap:get(key: subKey, default: ClassInfo(name: '', baseClass: '', members: []))];
		local Map of Boolean is seen: Map();
		seen:set(key: subKey, value: true);
		local Boolean is found: false;
		local Int is wi: 0;
		while { !found && wi < work:length() } {
			local ClassInfo is cur: work:get(index: wi);
			wi++;
			times cur:baseClasses:length() { (Int is bi)
				if { !found } then {
					local String is bn: cur:baseClasses:get(index: bi);
					local ClassInfo is bcls: b:resolveBaseClass(cls: cur, bname: bn, clsMap: b:clsMap);
					if { bcls:name != '' } then {
						local String is bKey: b:fullClassKey(cls: bcls);
						if { !b:clsMap:has(key: bKey) } then { bKey: resolveClsMapKeyForBase(baseNm: bcls:name); }
						if { bKey == supKey || b:cStructName(qname: bKey) == b:cStructName(qname: supKey) } then {
							found: true;
						} else {
							if { !seen:has(key: bKey) } then {
								seen:set(key: bKey, value: true);
								work:push(item: bcls);
							}
						}
					}
				}
			}
		}
		return found;
	}

	local Function of SemType is resolveCallTargetSem(Expression is target){
		local SemType is astSem: target:getSemType();
		local String is idName: match(on: target, when: [
			Expression:Ident: local Function of String(String is tname){ return tname; },
			else: { '' }
		]);
		if { idName != '' && b:localSemTypes:has(key: idName) } then {
			local SemType is locSem: b:localSemTypes:get(key: idName, default: SemTypes:EMPTY);
			if { !locSem:isEmpty() && !locSem:isAny() } then {
				if { !astSem:isEmpty() && !astSem:isAny() } then {
					if { (locSem:isUnion() && !astSem:isUnion()) || isStrictSubclassBase(subBase: astSem:baseName(), supBase: locSem:baseName()) } then {
						return astSem;
					}
				}
				return locSem;
			}
		}
		return astSem;
	}

	local Function of String is tryLowerSpecialOrClosureCall(Expression is expr, CallData is call){
		local String is nm: call:name;
		if { nm == 'toString' && call:args:length() == 0 } then {
			local SemType is tSem: resolveCallTargetSem(target: call:target);
			local IrType is tIrTy: b:irTypeForSem(st: tSem);
			if { b:isIntIrType(ty: tIrTy) || tIrTy == IrType:F32 || tIrTy == IrType:F64 || tIrTy == IrType:I1 || tSem:isRawPtr() } then {
				local String is sv: b:lowerExpr(expr: call:target);
				return b:emitScalarToString(val: sv, fromTy: tIrTy, fromSpec: tSem:baseName(), claimPool: true);
			}
		}
		if { nm == 'toBase' && call:target:getSemType():primitive() == Primitive:INT } then {
			local String is iv: b:lowerExpr(expr: call:target);
			local String is baseV: '10';
			local String is digV: '0';
			if { call:args:length() >= 1 } then {
				local NamedArg is na0: call:args:get(index: 0);
				if { na0:name == 'digits' } then { digV: b:lowerExpr(expr: na0:value); } else { baseV: b:lowerExpr(expr: na0:value); }
			}
			if { call:args:length() >= 2 } then {
				local NamedArg is na1: call:args:get(index: 1);
				if { na1:name == 'base' } then { baseV: b:lowerExpr(expr: na1:value); } else { digV: b:lowerExpr(expr: na1:value); }
			}
			local String is dst: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: dst, hasDst: true, retType: IrType:Ptr,
				callee: 'Str_intToBase', argTypes: [IrType:Ptr, IrType:I64, IrType:I64, IrType:I64],
				args: ['null', iv, baseV, digV]
			));
			return dst;
		}
		if { b:isLazyCallExpr(expr: expr) } then {
			local IrType is lTy: b:irTypeForSem(st: expr:getSemType());
			return b:lowerLazyBodyVal(blkExpr: b:getLazyBodyExpr(expr: expr), expectedTy: lTy);
		}
		if { nm == 'raiseError' && call:args:length() == 1 && b:clsQNameMap:has(key: 'Pool') } then {
			local NamedArg is rArg0: call:args:get(index: 0);
			local String is errObj: b:lowerExpr(expr: rArg0:value);
			local String is errAddr: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: errAddr, val: errObj, fromType: IrType:Ptr, toType: IrType:I64));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Pool_raisePendingError', argTypes: [IrType:Ptr, IrType:I64], args: ['null', errAddr]
			));
			if { b:curInlineCatchLbl != '' } then {
				b:terminate(inst: IrInst:Br(target: b:curInlineCatchLbl));
				return '0';
			}
			b:emitUnwindCurrentFrame(recordFrame: false);
			return '0';
		}
		# Pluggable call lowerers (control flow, String, Array, Map, etc.)
		local Int is cli: 0;
		while { cli < b:callLowerers:length() } {
			local CallLowerer is cl: b:callLowerers:get(index: cli);
			if { cl:matches(b: b, expr: expr, call: call) } then {
				return cl:lower(b: b, expr: expr, call: call);
			}
			cli++;
		}
		# Closure local variable call: fn(...)
		if { call:isBareCall && b:localSlots:has(key: nm) && b:localTypes:get(key: nm, default: IrType:I64) == IrType:Ptr } then {
			local String is cObj: b:emitLoadLocal(name: nm, ty: IrType:Ptr);
			return emitClosureCall(cObj: cObj, expr: expr, call: call);
		}
		local String is recvType: resolveCallTargetSem(target: call:target):baseName();
		local Boolean is targetIsSelfCall: call:isBareCall || match(on: call:target, when: [
			Expression:Ident: local Function of Boolean(String is tname){ return tname == ':'; },
			else: { false }
		]);
		local SemType is fldSem: b:fieldSemTypes:get(key: "{{b:currentClass}}:{{nm}}", default: SemTypes:EMPTY):unwrapReadOnly();
		if { targetIsSelfCall && b:localSlots:has(key: ':') && fldSem:isFunction() } then {
			local IrStruct is curSt: b:mod:findStruct(name: b:currentClass);
			local Int is cfIdx: curSt:fieldIndex(name: nm);
			if { cfIdx >= 0 } then {
				local String is selfObj: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
				local String is cfPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: cfPtr, objPtr: selfObj, structName: b:currentClass, fieldIndex: cfIdx));
				local String is cObj: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: cObj, slot: cfPtr, ty: IrType:Ptr));
				return emitClosureCall(cObj: cObj, expr: expr, call: call);
			}
		}
		if { !targetIsSelfCall && recvType != '' } then {
			local String is recvStName: b:cStructName(qname: recvType);
			if { b:fieldSemTypes:get(key: "{{recvStName}}:{{nm}}", default: SemTypes:EMPTY):unwrapReadOnly():isFunction() } then {
				local IrStruct is recvSt: b:mod:findStruct(name: recvStName);
				local Int is rfIdx: recvSt:fieldIndex(name: nm);
				if { rfIdx >= 0 } then {
					local String is recvObj: b:lowerExpr(expr: call:target);
					local String is rfPtr: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: rfPtr, objPtr: recvObj, structName: recvStName, fieldIndex: rfIdx));
					local String is cObj: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: cObj, slot: rfPtr, ty: IrType:Ptr));
					return emitClosureCall(cObj: cObj, expr: expr, call: call);
				}
			}
		}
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
		if { isVariantCtor } then {
			clsName: pathWithNm;
		} else {
			if { pathCName != '' } then { clsName: b:cStructName(qname: pathCName); }
		}
		if { b:mod:findStruct(name: clsName):name == '' } then {
			local String is resCName: b:cStructName(qname: expr:getSemType():baseName());
			if { resCName != '' && b:mod:findStruct(name: resCName):name != '' } then {
				clsName: resCName;
			} else {
				if { b:currentClass != '' && b:mod:findStruct(name: "{{b:currentClass}}_{{clsName}}"):name != '' } then {
					clsName: "{{b:currentClass}}_{{clsName}}";
				}
			}
		}
		local String is obj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: obj, structName: clsName, destroyFn: b:destroyFnFor(structName: clsName)));
		argTypes:push(item: IrType:Ptr);
		argVals:push(item: obj);
		local String is ctorSuf: if({ call:overloadIndex > 0 }, { "_{{(call:overloadIndex + 1)}}" }, { '' });
		local String is ctorKey: "{{clsName}}_init{{ctorSuf}}";
		if { !b:methodParams:has(key: ctorKey) } then {
			local String is qLookup: clsName;
			local String is exprBase: expr:getSemType():baseName();
			if { exprBase != '' && b:clsMap:has(key: exprBase) } then {
				qLookup: exprBase;
			}
			local String is parentInit: b:findParentMethodImpl(clsName: qLookup, methodName: 'init', suffix: ctorSuf);
			if { parentInit != '' } then {
				if { !b:methodParams:has(key: clsName . '_init') && b:mod:findStruct(name: clsName):name != '' } then {
					b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: clsName . '_init', argTypes: [IrType:Ptr], args: [obj]));
				}
				ctorKey: parentInit;
			} else {
				if { call:args:length() == 0 && b:mod:findStruct(name: clsName):name != '' } then {
					ctorKey: clsName . '_init';
				}
			}
		}
		if { b:variadicFieldInitFns:has(key: ctorKey) } then {
			emitUnwrappedFieldAssigns(obj: obj, structName: clsName, callArgs: call:args);
			b:emitClaimPool(val: obj);
			return obj;
		}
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
		match target when [
			Expression:FieldAccess: local Function(Expression is objExpr, String is _mem){
				local String is objBase: objExpr:getSemType():baseName();
				local String is objKey: if({ objBase != '' }, { b:cStructName(qname: objBase) }, { '' });
				if { objKey != '' && !b:clsMap:has(key: objKey) && b:structToQName:has(key: objKey) } then {
					objKey: b:structToQName:get(key: objKey, default: objKey);
				}
				if { objKey == '' || !b:clsMap:has(key: objKey) } then {
					match objExpr when [
						Expression:FieldAccess: local Function(Expression is innerObj, String is _im){
							local String is innerBase: innerObj:getSemType():baseName();
							if { innerBase != '' } then { objKey: b:cStructName(qname: innerBase); }
						},
						Expression:Path: local Function([String] is segs){
							if { segs:length() >= 2 } then {
								local String is rname: segs:get(index: 0);
								if { b:localSemTypes:has(key: rname) } then {
									objKey: b:cStructName(qname: b:localSemTypes:get(key: rname, default: SemTypes:EMPTY):unwrapReadOnly():baseName());
								} else {
									objKey: b:currentClass;
								}
							}
						}
					] default {}
					if { objKey != '' && !b:clsMap:has(key: objKey) && b:structToQName:has(key: objKey) } then {
						objKey: b:structToQName:get(key: objKey, default: objKey);
					}
				}
				if { b:clsMap:has(key: objKey) } then {
					local ClassInfo is objCls: b:clsMap:get(key: objKey, default: ClassInfo(name: '', baseClass: '', members: []));
					local String is resolvedRecv: b:resolveCollidingInScope(scopeCls: objCls, bareName: recvType);
					if { resolvedRecv != '' } then { res: resolvedRecv; }
				}
			},
			Expression:Path: local Function([String] is segments){
				if { segments:length() >= 2 } then {
					local String is rootName: segments:get(index: 0);
					local String is curKey: b:currentClass;
					if { b:localSemTypes:has(key: rootName) } then {
						curKey: b:cStructName(qname: b:localSemTypes:get(key: rootName, default: SemTypes:EMPTY):unwrapReadOnly():baseName());
					}
					if { !b:clsMap:has(key: curKey) && b:structToQName:has(key: curKey) } then {
						curKey: b:structToQName:get(key: curKey, default: curKey);
					}
					if { b:clsMap:has(key: curKey) } then {
						local ClassInfo is rootCls: b:clsMap:get(key: curKey, default: ClassInfo(name: '', baseClass: '', members: []));
						local String is resolvedRecv: b:resolveCollidingInScope(scopeCls: rootCls, bareName: recvType);
						if { resolvedRecv != '' } then { res: resolvedRecv; }
					}
				}
			}
		] default {}
		return res;
	}

	local Function of String is zeroValForIrType(IrType is ty){
		return match(on: ty, when: [
			IrType:I1: { 'false' },
			IrType:F32: { '0.0' },
			IrType:F64: { '0.0' },
			IrType:Ptr: { 'null' },
			else: { '0' }
		]);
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
		if { hasDst } then { dst: b:nextTmp(); }
		if { vslot >= 0 } then {
			local IrStruct is vtSt: b:mod:findStruct(name: recvStruct);
			local Boolean is isAbstractSlot: vslot < vtSt:vtableFns:length() && vtSt:vtableFns:get(index: vslot) == 'null';
			local String is recvPtr: if({ argVals:length() > 0 }, { argVals:get(index: 0) }, { 'null' });
			if { recvPtr == 'null' } then {
				if { isAbstractSlot } then {
					if { hasDst } then { dst: zeroValForIrType(ty: callRetTy); }
				} else {
					b:emit(inst: IrInst:IrCall(dst: dst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
					b:emitCheckUnwindAfterCall(callee: dirCallee);
				}
			} else {
				local String is resSlot: '';
				if { hasDst } then {
					resSlot: b:nextTmp();
					b:emit(inst: IrInst:Alloca(slot: resSlot, ty: callRetTy));
				}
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
				local String is vtRaw: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: vtRaw, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is vtBase: vtRaw;
				if { vslot >= 3 } then {
					local String is tagPtr: b:nextTmp();
					b:emit(inst: IrInst:GlobalAddr(dst: tagPtr, globalName: ".typename.{{recvStruct}}"));
					vtBase: b:nextTmp();
					b:emit(inst: IrInst:IrCall(
						dst: vtBase, hasDst: true, retType: IrType:Ptr,
						callee: '__spec_vtable_for', argTypes: [IrType:Ptr, IrType:Ptr], args: [vtRaw, tagPtr]
					));
				}
				local String is slotPtr: b:nextTmp();
				b:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: vslot));
				local String is fnPtr: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
				local String is vtDst: '';
				if { hasDst } then { vtDst: b:nextTmp(); }
				b:emit(inst: IrInst:IndirectCall(dst: vtDst, hasDst: hasDst, retType: callRetTy, fnPtr: fnPtr, argTypes: argTypes, args: argVals));
				if { hasDst } then {
					b:emit(inst: IrInst:Store(slot: resSlot, val: vtDst, ty: callRetTy));
				}
				b:terminate(inst: IrInst:Br(target: endLbl));

				local IrBlock is dirBlk: b:curFn:addBlock(label: dirLbl);
				b:switchBlock(blk: dirBlk);
				if { isAbstractSlot } then {
					if { hasDst } then {
						b:emit(inst: IrInst:Store(slot: resSlot, val: zeroValForIrType(ty: callRetTy), ty: callRetTy));
					}
				} else {
					local String is dirDst: '';
					if { hasDst } then { dirDst: b:nextTmp(); }
					b:emit(inst: IrInst:IrCall(dst: dirDst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
					if { hasDst } then {
						b:emit(inst: IrInst:Store(slot: resSlot, val: dirDst, ty: callRetTy));
					}
				}
				b:terminate(inst: IrInst:Br(target: endLbl));

				local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
				b:switchBlock(blk: endBlk);
				if { hasDst } then {
					b:emit(inst: IrInst:Load(dst: dst, slot: resSlot, ty: callRetTy));
				}
				b:emitCheckUnwindAfterCall(callee: dirCallee, isVirtual: true);
			}
		} else {
			b:emit(inst: IrInst:IrCall(dst: dst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
			b:emitCheckUnwindAfterCall(callee: dirCallee);
		}
		if { callRetTy != retTy && hasDst } then {
			dst: b:castIfNeeded(val: dst, fromTy: callRetTy, toTy: retTy);
		}
		return dst;
	}

	local Function of Boolean is isScalarPrimitiveName(String is nm){
		return match(on: nm, when: [
			['Int', 'Int8', 'Int16', 'Int32', 'Int128', 'ISize',
				'Byte', 'UInt8', 'UInt16', 'UInt32', 'UInt64', 'UInt128', 'USize',
				'Float', 'Float32', 'Boolean', 'Rune', 'RawPtr']: { true },
			else: { false }
		]);
	}

	local Function of String is resolveCallCalleeName(CallData is call, String is nm, String is recvType){
		return match(on: call:target, when: [
			Expression:Ident: local Function of String(String is tname){
				if { tname != ':' && b:localSlots:has(key: tname) && recvType != '' } then {
					return "{{b:cStructName(qname: recvType)}}_{{nm}}";
				}
				local Boolean is isSelfField: b:localSlots:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: tname) >= 0;
				if { tname != ':' && !b:localSlots:has(key: tname) && isSelfField && recvType != '' } then {
					return "{{b:cStructName(qname: recvType)}}_{{nm}}";
				}
				if { tname != ':' && !b:localSlots:has(key: tname) } then {
					return "{{b:cStructName(qname: tname)}}_{{nm}}";
				}
				return "{{b:currentClass}}_{{nm}}";
			},
			Expression:Path: local Function of String([String] is segs){
				if { isPathWithReceiver(segs: segs) && recvType != '' } then {
					return "{{b:cStructName(qname: recvType)}}_{{nm}}";
				}
				if { segs:length() > 0 } then {
					return segs:get(index: segs:length() - 1) . '_' . nm;
				}
				return "{{b:currentClass}}_{{nm}}";
			}
		], default: {
			if { recvType != '' } then { return "{{b:cStructName(qname: recvType)}}_{{nm}}"; }
			return "{{b:currentClass}}_{{nm}}";
		});
	}

	local Function of Boolean is pushCallReceiverArg(CallData is call, [IrType] is argTypes, [String] is argVals){
		return match(on: call:target, when: [
			Expression:Ident: local Function of Boolean(String is tname){
				local Boolean is isSelfField: b:localSlots:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: tname) >= 0;
				if { tname == ':' || b:localSlots:has(key: tname) || isSelfField } then {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: b:lowerExpr(expr: call:target));
					return true;
				}
				return false;
			},
			Expression:Path: local Function of Boolean([String] is segs){
				if { isPathWithReceiver(segs: segs) } then {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: b:lowerExpr(expr: call:target));
					return true;
				}
				return false;
			}
		], default: {
			argTypes:push(item: IrType:Ptr);
			argVals:push(item: b:lowerExpr(expr: call:target));
			return true;
		});
	}

	local Function of String is lowerAtomicCall(CallData is call, SemType is scalarSem){
		local String is cell: b:lowerExpr(expr: call:target);
		local String is nm: call:name;
		if { nm == 'get' } then {
			local String is bits: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: bits, hasDst: true, retType: IrType:I64,
				callee: '__spec_atomic_cell_load', argTypes: [IrType:Ptr], args: [cell]
			));
			return b:emitI64ToScalar(i64Val: bits, scalarSem: scalarSem);
		}
		if { nm == 'set' } then {
			local Expression is a0: call:args:get(index: 0):value;
			local String is v: b:lowerExpr(expr: a0);
			local String is bits: b:emitScalarToI64(val: v, fromTy: b:irTypeForSem(st: a0:getSemType()), scalarSem: scalarSem);
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: '__spec_atomic_cell_store', argTypes: [IrType:Ptr, IrType:I64], args: [cell, bits]
			));
			return '';
		}
		if { nm == 'add' || nm == 'sub' } then {
			local Expression is a0: call:args:get(index: 0):value;
			local String is d: b:lowerExpr(expr: a0);
			local String is bits: b:emitScalarToI64(val: d, fromTy: b:irTypeForSem(st: a0:getSemType()), scalarSem: scalarSem);
			local String is callee: if({ nm == 'add' }, { '__spec_atomic_cell_add' }, { '__spec_atomic_cell_sub' });
			local String is oldBits: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: oldBits, hasDst: true, retType: IrType:I64,
				callee: callee, argTypes: [IrType:Ptr, IrType:I64], args: [cell, bits]
			));
			return b:emitI64ToScalar(i64Val: oldBits, scalarSem: scalarSem);
		}
		if { nm == 'cas' } then {
			local Expression is expE: call:args:get(index: 0):value;
			local Expression is desE: call:args:get(index: 1):value;
			if { call:args:get(index: 0):name == 'desired' } then {
				expE: call:args:get(index: 1):value;
				desE: call:args:get(index: 0):value;
			}
			local String is ev: b:lowerExpr(expr: expE);
			local String is dv: b:lowerExpr(expr: desE);
			local String is eBits: b:emitScalarToI64(val: ev, fromTy: b:irTypeForSem(st: expE:getSemType()), scalarSem: scalarSem);
			local String is dBits: b:emitScalarToI64(val: dv, fromTy: b:irTypeForSem(st: desE:getSemType()), scalarSem: scalarSem);
			local String is ok: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: ok, hasDst: true, retType: IrType:I1,
				callee: '__spec_atomic_cell_cas', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [cell, eBits, dBits]
			));
			return ok;
		}
		return '';
	}

	local Function of String is lowerLockedCall(CallData is call, SemType is retSem){
		local String is lk: b:lowerExpr(expr: call:target);
		local String is nm: call:name;
		if { nm == 'with' && call:args:length() >= 1 } then {
			local String is cbObj: b:lowerExpr(expr: call:args:get(index: 0):value);
			local String is fnPtrAddr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cbObj, structName: 'SpecClosure', fieldIndex: 0));
			local String is fnPtrVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
			local String is envPtrAddr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cbObj, structName: 'SpecClosure', fieldIndex: 1));
			local String is envVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Locked_lock', argTypes: [IrType:Ptr], args: [lk]
			));
			local String is borrowed: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: borrowed, hasDst: true, retType: IrType:Ptr,
				callee: 'Locked_borrow', argTypes: [IrType:Ptr], args: [lk]
			));
			local IrType is retIrTy: b:irTypeForSem(st: retSem);
			local String is res: '';
			if { retIrTy == IrType:Void } then {
				b:emit(inst: IrInst:IndirectCall(
					dst: '', hasDst: false, retType: IrType:Void,
					fnPtr: fnPtrVal, argTypes: [IrType:Ptr, IrType:Ptr], args: [envVal, borrowed]
				));
			} else {
				res: b:nextTmp();
				b:emit(inst: IrInst:IndirectCall(
					dst: res, hasDst: true, retType: retIrTy,
					fnPtr: fnPtrVal, argTypes: [IrType:Ptr, IrType:Ptr], args: [envVal, borrowed]
				));
			}
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Locked_unlock', argTypes: [IrType:Ptr], args: [lk]
			));
			b:emitCheckUnwindAfterCall(callee: '__indirect__');
			return res;
		}
		if { nm == 'set' && call:args:length() >= 1 } then {
			local Expression is a0: call:args:get(index: 0):value;
			local String is v: b:lowerExpr(expr: a0);
			local String is ptrV: b:castIfNeeded(val: v, fromTy: b:irTypeForSem(st: a0:getSemType()), toTy: IrType:Ptr);
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Locked_set', argTypes: [IrType:Ptr, IrType:Ptr], args: [lk, ptrV]
			));
			return '';
		}
		return '';
	}

	local Function of String is lowerQueueCall(CallData is call, SemType is elemSem){
		local String is q: b:lowerExpr(expr: call:target);
		local String is nm: call:name;
		local Boolean is elemIsArc: b:isArcTypeSem(st: elemSem);
		local IrType is elemIrTy: b:irTypeForSem(st: elemSem);
		if { nm == 'push' || nm == 'transfer' } then {
			local Expression is a0: call:args:get(index: 0):value;
			local String is v: b:lowerExpr(expr: a0);
			if { elemIsArc } then {
				b:emit(inst: IrInst:IrCall(
					dst: '', hasDst: false, retType: IrType:Void,
					callee: 'SyncQueue_push', argTypes: [IrType:Ptr, IrType:Ptr], args: [q, v]
				));
			} else {
				local String is bits: b:emitScalarToI64(val: v, fromTy: b:irTypeForSem(st: a0:getSemType()), scalarSem: elemSem);
				b:emit(inst: IrInst:IrCall(
					dst: '', hasDst: false, retType: IrType:Void,
					callee: 'SyncQueue_pushBits', argTypes: [IrType:Ptr, IrType:I64], args: [q, bits]
				));
			}
			return '';
		}
		if { nm == 'pop' || nm == 'take' } then {
			local Expression is a0: call:args:get(index: 0):value;
			local String is defV: b:lowerExpr(expr: a0);
			if { elemIsArc } then {
				local String is callee: if({ nm == 'pop' }, { 'SyncQueue_pop' }, { 'SyncQueue_take' });
				local String is out: b:nextTmp();
				b:emit(inst: IrInst:IrCall(
					dst: out, hasDst: true, retType: IrType:Ptr,
					callee: callee, argTypes: [IrType:Ptr, IrType:Ptr], args: [q, defV]
				));
				return out;
			}
			local String is defBits: b:emitScalarToI64(val: defV, fromTy: b:irTypeForSem(st: a0:getSemType()), scalarSem: elemSem);
			local String is calleeB: if({ nm == 'pop' }, { 'SyncQueue_popBits' }, { 'SyncQueue_takeBits' });
			local String is outBits: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: outBits, hasDst: true, retType: IrType:I64,
				callee: calleeB, argTypes: [IrType:Ptr, IrType:I64], args: [q, defBits]
			));
			return b:emitI64ToScalar(i64Val: outBits, scalarSem: elemSem);
		}
		if { nm == 'drain' } then {
			return lowerQueueDrain(q: q, call: call, elemSem: elemSem, elemIsArc: elemIsArc, elemIrTy: elemIrTy);
		}
		if { nm == 'tryPop' || nm == 'tryTake' } then {
			return lowerQueueTryPop(q: q, call: call, elemSem: elemSem, elemIsArc: elemIsArc, elemIrTy: elemIrTy);
		}
		if { nm == 'close' } then {
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'SyncQueue_close', argTypes: [IrType:Ptr], args: [q]));
			return '';
		}
		if { nm == 'isClosed' || nm == 'isEmpty' } then {
			local String is callee: if({ nm == 'isClosed' }, { 'SyncQueue_isClosed' }, { 'SyncQueue_isEmpty' });
			local String is res: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: res, hasDst: true, retType: IrType:I1, callee: callee, argTypes: [IrType:Ptr], args: [q]));
			return res;
		}
		if { nm == 'length' || nm == 'capacity' } then {
			local String is callee: if({ nm == 'length' }, { 'SyncQueue_length' }, { 'SyncQueue_capacity' });
			local String is res: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: res, hasDst: true, retType: IrType:I64, callee: callee, argTypes: [IrType:Ptr], args: [q]));
			return res;
		}
		if { nm == 'setCapacity' } then {
			local Expression is limExpr: call:args:get(index: 0):value;
			local String is limRaw: b:lowerExpr(expr: limExpr);
			local String is limV: b:castIfNeeded(val: limRaw, fromTy: b:irTypeForSem(st: limExpr:getSemType()), toTy: IrType:I64);
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'SyncQueue_setCapacity', argTypes: [IrType:Ptr, IrType:I64], args: [q, limV]
			));
			return '';
		}
		return '';
	}

	local Function of String is lowerQueueDrain(String is q, CallData is call, SemType is elemSem, Boolean is elemIsArc, IrType is elemIrTy){
		local String is cbObj: b:lowerExpr(expr: call:args:get(index: 0):value);
		local String is fnPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cbObj, structName: 'SpecClosure', fieldIndex: 0));
		local String is fnPtrVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
		local String is envPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cbObj, structName: 'SpecClosure', fieldIndex: 1));
		local String is envVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
		local String is batch: b:nextTmp();
		local String is batchCallee: if({ elemIsArc }, { 'SyncQueue_drainBatch' }, { 'SyncQueue_drainBitsBatch' });
		b:emit(inst: IrInst:IrCall(
			dst: batch, hasDst: true, retType: IrType:Ptr,
			callee: batchCallee, argTypes: [IrType:Ptr], args: [q]
		));
		local String is lenVal: b:nextTmp();
		local String is lenCallee: if({ elemIsArc }, { 'SyncQueue_batchLength' }, { 'SyncQueue_bitsBatchLength' });
		b:emit(inst: IrInst:IrCall(
			dst: lenVal, hasDst: true, retType: IrType:I64,
			callee: lenCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [q, batch]
		));
		local String is idxSlot: b:nextTmp();
		b:emit(inst: IrInst:Alloca(slot: idxSlot, ty: IrType:I64));
		local String is zeroV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zeroV, value: 0));
		b:emit(inst: IrInst:Store(slot: idxSlot, val: zeroV, ty: IrType:I64));
		local String is condLbl: b:nextLabel(prefix: 'qdrain_cond');
		local String is bodyLbl: b:nextLabel(prefix: 'qdrain_body');
		local String is endLbl: b:nextLabel(prefix: 'qdrain_end');
		local IrBlock is condBlk: b:curFn:addBlock(label: condLbl);
		local IrBlock is bodyBlk: b:curFn:addBlock(label: bodyLbl);
		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:emit(inst: IrInst:Br(target: condLbl));
		b:switchBlock(blk: condBlk);
		local String is curI: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: curI, slot: idxSlot, ty: IrType:I64));
		local String is cmp: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: cmp, op: '<', lhs: curI, rhs: lenVal, ty: IrType:I64));
		b:emit(inst: IrInst:CondBr(cond: cmp, thenLabel: bodyLbl, elseLabel: endLbl));
		b:switchBlock(blk: bodyBlk);
		local String is itemVal: '';
		if { elemIsArc } then {
			itemVal: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: itemVal, hasDst: true, retType: IrType:Ptr,
				callee: 'SyncQueue_batchGet', argTypes: [IrType:Ptr, IrType:Ptr, IrType:I64], args: [q, batch, curI]
			));
		} else {
			local String is rawB: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: rawB, hasDst: true, retType: IrType:I64,
				callee: 'SyncQueue_bitsBatchGet', argTypes: [IrType:Ptr, IrType:Ptr, IrType:I64], args: [q, batch, curI]
			));
			itemVal: b:emitI64ToScalar(i64Val: rawB, scalarSem: elemSem);
		}
		b:emit(inst: IrInst:IndirectCall(
			dst: '', hasDst: false, retType: IrType:Void,
			fnPtr: fnPtrVal, argTypes: [IrType:Ptr, elemIrTy], args: [envVal, itemVal]
		));
		b:emitCheckUnwindAfterCall(callee: '__indirect__');
		local String is oneV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: oneV, value: 1));
		local String is nextI: b:nextTmp();
		b:emit(inst: IrInst:BinOp(dst: nextI, op: '+', ty: IrType:I64, lhs: curI, rhs: oneV));
		b:emit(inst: IrInst:Store(slot: idxSlot, val: nextI, ty: IrType:I64));
		b:emit(inst: IrInst:Br(target: condLbl));
		b:switchBlock(blk: endBlk);
		return '';
	}

	local Function of String is lowerQueueTryPop(String is q, CallData is call, SemType is elemSem, Boolean is elemIsArc, IrType is elemIrTy){
		local String is nm: call:name;
		local String is cbObj: b:lowerExpr(expr: call:args:get(index: 0):value);
		local String is fnPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cbObj, structName: 'SpecClosure', fieldIndex: 0));
		local String is fnPtrVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
		local String is envPtrAddr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cbObj, structName: 'SpecClosure', fieldIndex: 1));
		local String is envVal: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
		local String is batch: b:nextTmp();
		local String is batchCallee: if({ nm == 'tryPop' }, {
			if({ elemIsArc }, { 'SyncQueue_popOneBatch' }, { 'SyncQueue_popOneBitsBatch' })
		}, {
			if({ elemIsArc }, { 'SyncQueue_takeOneBatch' }, { 'SyncQueue_takeOneBitsBatch' })
		});
		b:emit(inst: IrInst:IrCall(
			dst: batch, hasDst: true, retType: IrType:Ptr,
			callee: batchCallee, argTypes: [IrType:Ptr], args: [q]
		));
		local String is lenVal: b:nextTmp();
		local String is lenCallee: if({ elemIsArc }, { 'SyncQueue_batchLength' }, { 'SyncQueue_bitsBatchLength' });
		b:emit(inst: IrInst:IrCall(
			dst: lenVal, hasDst: true, retType: IrType:I64,
			callee: lenCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [q, batch]
		));
		local String is zeroV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zeroV, value: 0));
		local String is hasItem: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: hasItem, op: '>', lhs: lenVal, rhs: zeroV, ty: IrType:I64));
		local String is hitLbl: b:nextLabel(prefix: 'qtry_hit');
		local String is endLbl: b:nextLabel(prefix: 'qtry_end');
		local IrBlock is hitBlk: b:curFn:addBlock(label: hitLbl);
		local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
		b:emit(inst: IrInst:CondBr(cond: hasItem, thenLabel: hitLbl, elseLabel: endLbl));
		b:switchBlock(blk: hitBlk);
		local String is itemVal: '';
		if { elemIsArc } then {
			itemVal: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: itemVal, hasDst: true, retType: IrType:Ptr,
				callee: 'SyncQueue_batchGet', argTypes: [IrType:Ptr, IrType:Ptr, IrType:I64], args: [q, batch, zeroV]
			));
		} else {
			local String is rawBits: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: rawBits, hasDst: true, retType: IrType:I64,
				callee: 'SyncQueue_bitsBatchGet', argTypes: [IrType:Ptr, IrType:Ptr, IrType:I64], args: [q, batch, zeroV]
			));
			itemVal: b:emitI64ToScalar(i64Val: rawBits, scalarSem: elemSem);
		}
		b:emit(inst: IrInst:IndirectCall(
			dst: '', hasDst: false, retType: IrType:Void,
			fnPtr: fnPtrVal, argTypes: [IrType:Ptr, elemIrTy], args: [envVal, itemVal]
		));
		b:emit(inst: IrInst:Br(target: endLbl));
		b:switchBlock(blk: endBlk);
		return hasItem;
	}

	local Function of String is lowerQueueInitWithArgs(Expression is expr, CallData is call){
		local SemType is qElemSem: expr:getSemType():queueElem();
		local Boolean is qElemArc: b:isArcTypeSem(st: qElemSem);
		local [NamedArg] is noArgs: [];
		local CallData is emptyInit: (target: call:target, name: 'init', args: noArgs);
		local String is qObj: lowerConstructorCall(
			expr: expr, call: emptyInit, pathCName: 'SyncQueue', pathWithNm: 'SyncQueue_init',
			isVariantCtor: false, argTypes: [], argVals: []
		);
		times call:args:length() { (Int is qai)
			local Expression is qa: call:args:get(index: qai):value;
			local String is qv: b:lowerExpr(expr: qa);
			if { qElemArc } then {
				b:emit(inst: IrInst:IrCall(
					dst: '', hasDst: false, retType: IrType:Void,
					callee: 'SyncQueue_push', argTypes: [IrType:Ptr, IrType:Ptr], args: [qObj, qv]
				));
			} else {
				local String is qBits: b:emitScalarToI64(val: qv, fromTy: b:irTypeForSem(st: qa:getSemType()), scalarSem: qElemSem);
				b:emit(inst: IrInst:IrCall(
					dst: '', hasDst: false, retType: IrType:Void,
					callee: 'SyncQueue_pushBits', argTypes: [IrType:Ptr, IrType:I64], args: [qObj, qBits]
				));
			}
		}
		return qObj;
	}

	Function of String is lowerCall(Expression is expr, CallData is call){
		if { (call:isImplicitCtor || (call:name == 'init' && call:args:length() == 0)) && expr:getSemType():isQueue() } then {
			local String is qObj: b:nextTmp();
			b:emit(inst: IrInst:AllocObj(dst: qObj, structName: 'SyncQueue', destroyFn: b:destroyFnFor(structName: 'SyncQueue')));
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'SyncQueue_init', argTypes: [IrType:Ptr], args: [qObj]));
			b:emitClaimPool(val: qObj);
			return qObj;
		}
		local SemType is callTargetSem: resolveCallTargetSem(target: call:target);
		if { callTargetSem:isAtomic() } then {
			return lowerAtomicCall(call: call, scalarSem: callTargetSem:atomicScalar());
		}
		if { callTargetSem:isLocked() } then {
			return lowerLockedCall(call: call, retSem: expr:getSemType());
		}
		if { callTargetSem:isQueue() } then {
			return lowerQueueCall(call: call, elemSem: callTargetSem:queueElem());
		}
		local ClassInfo is abiCls: resolveSysAbiTargetClass(target: call:target);
		if { abiCls:name != '' } then {
			local Member is abiM: findHeldMemberOnClass(cls: abiCls, mname: call:name);
			if { abiM:name != '' } then {
				return lowerSysAbiCall(expr: expr, call: call, cls: abiCls, m: abiM);
			}
		}
		if { call:name == 'init' && expr:getSemType():isLocked() && call:args:length() == 1 } then {
			local Expression is la0: call:args:get(index: 0):value;
			local String is lv: b:lowerExpr(expr: la0);
			return b:emitLockedNew(val: lv, fromTy: b:irTypeForSem(st: la0:getSemType()));
		}
		if { call:name == 'init' && expr:getSemType():isQueue() && call:args:length() > 0 } then {
			return lowerQueueInitWithArgs(expr: expr, call: call);
		}
		if { call:name == 'init' } then {
			local String is primTarget: match(on: call:target, when: [
				Expression:Ident: local Function of String(String is tname){ return tname; },
				else: { '' }
			]);
			if { primTarget != '' && isScalarPrimitiveName(nm: primTarget) } then {
				local IrType is pty: b:irTypeFor(specType: primTarget);
				if { call:args:length() == 0 } then { return b:emitDefaultVal(ty: pty); }
				local Expression is a0: call:args:get(index: 0):value;
				local String is v: b:lowerExpr(expr: a0);
				return b:castIfNeeded(val: v, fromTy: b:irTypeForSem(st: a0:getSemType()), toTy: pty);
			}
		}
		local String is specialRes: tryLowerSpecialOrClosureCall(expr: expr, call: call);
		if { specialRes != '__UNHANDLED__' } then { return specialRes; }

		local String is nm: call:name;
		local String is recvType: resolveCallTargetSem(target: call:target):baseName();
		local IrType is retTy: b:irTypeForSem(st: expr:getSemType());
		local [IrType] is argTypes: [];
		local [String] is argVals: [];
		local String is calleeName: resolveCallCalleeName(call: call, nm: nm, recvType: recvType);
		local Boolean is hasRecv: pushCallReceiverArg(call: call, argTypes: argTypes, argVals: argVals);

		local String is staticTargetName: '';
		if { !hasRecv } then {
			local String is pathCName: '';
			local String is pathWithNm: '';
			match call:target when [
				Expression:Ident: local Function(String is tname){
					if { tname != ':' && !b:localSlots:has(key: tname) } then {
						pathCName: tname;
						pathWithNm: "{{tname}}_{{nm}}";
					}
				},
				Expression:Path: local Function([String] is segs){
					pathCName: Array(segs):join(separator: '_');
					if { pathCName != '' } then { pathWithNm: "{{pathCName}}_{{nm}}"; }
				}
			] default {}
			staticTargetName: pathCName;
			local Boolean is isVariantCtor: (pathWithNm != '') && (b:mod:findStruct(name: pathWithNm):name != '');
			if { nm == 'init' || isVariantCtor } then {
				return lowerConstructorCall(
					expr: expr, call: call, pathCName: pathCName, pathWithNm: pathWithNm,
					isVariantCtor: isVariantCtor, argTypes: argTypes, argVals: argVals
				);
			}
		}

		if { call:bareProvider != '' } then {
			local String is provStruct: b:cStructName(qname: call:bareProvider);
			if { b:mod:findStruct(name: provStruct):name != '' } then {
				local String is provObj: emitImportFieldOrAlloc(provStruct: provStruct, rawName: call:bareProvider);
				argTypes: [IrType:Ptr];
				argVals: [provObj];
				hasRecv: true;
				recvType: call:bareProvider;
				calleeName: "{{provStruct}}_{{nm}}";
			}
		}

		if { !hasRecv && !b:heldMethods:has(key: calleeName) } then {
			local String is provStruct: '';
			if { staticTargetName != '' } then {
				provStruct: b:cStructName(qname: staticTargetName);
				if { b:mod:findStruct(name: provStruct):name == '' && b:clsQNameMap:has(key: staticTargetName) } then {
					provStruct: b:cStructName(qname: b:clsQNameMap:get(key: staticTargetName, default: staticTargetName));
				}
			}
			if { provStruct != '' && b:mod:findStruct(name: provStruct):name != '' } then {
				local String is provObj: emitImportFieldOrAlloc(provStruct: provStruct, rawName: staticTargetName);
				argTypes:push(item: IrType:Ptr);
				argVals:push(item: provObj);
			} else {
				argTypes:push(item: IrType:Ptr);
				argVals:push(item: 'null');
			}
		}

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
		if { call:overloadIndex > 0 } then {
			fullCallee: "{{fullCallee}}_{{(call:overloadIndex + 1)}}";
		}
		local Int is vslot: -1;
		local String is dirCallee: fullCallee;
		local String is recvStruct: b:currentClass;
		local String is ovSuf: if({ call:overloadIndex > 0 }, { "_{{(call:overloadIndex + 1)}}" }, { '' });
		if { !hasRecv && staticTargetName != '' && !b:heldMethods:has(key: fullCallee) && !b:methodParams:has(key: dirCallee) } then {
			local String is stStruct: b:cStructName(qname: staticTargetName);
			if { b:mod:findStruct(name: stStruct):name == '' && b:clsQNameMap:has(key: staticTargetName) } then {
				stStruct: b:cStructName(qname: b:clsQNameMap:get(key: staticTargetName, default: staticTargetName));
			}
			local String is parentStFn: b:findParentMethodImpl(clsName: stStruct, methodName: nm, suffix: ovSuf);
			if { parentStFn != 'null' && parentStFn != '' } then {
				dirCallee: parentStFn;
			}
		}
		if { hasRecv && nm != 'init' && nm != 'destroy' && !b:heldMethods:has(key: fullCallee) } then {
			local Boolean is isSelfTarget: match(on: call:target, when: [
				Expression:Ident: local Function of Boolean(String is tname){ return tname == ':'; },
				else: { false }
			]);
			if { (!isSelfTarget || call:bareProvider != '') && recvType != '' } then {
				recvStruct: b:cStructName(qname: recvType);
				if { b:mod:findStruct(name: recvStruct):name == '' && b:clsQNameMap:has(key: recvType) } then {
					recvStruct: b:cStructName(qname: b:clsQNameMap:get(key: recvType, default: recvType));
				}
				if { b:mod:findStruct(name: recvStruct):name == '' && b:collidingNames:has(key: recvType) } then {
					recvStruct: resolveCollidingRecvStruct(target: call:target, recvType: recvType, recvStruct: recvStruct);
				}
			}
			local String is recvBase: b:specBaseMap:get(key: recvStruct, default: '');
			if { recvBase == '' } then { recvBase: b:specBaseMap:get(key: recvType, default: ''); }
			local Boolean is finalContainerRecv: recvBase == 'Map' || recvBase == 'Table' || recvBase == 'Array';
			local Boolean is isBuiltinRecv: recvStruct == 'String' || recvStruct == 'Str' || recvStruct == 'Array'
				|| recvStruct == 'Map' || recvStruct == 'Table' || recvStruct == 'Math' || recvStruct == 'List';
			if { !isBuiltinRecv && !finalContainerRecv } then {
				local IrStruct is rst: b:mod:findStruct(name: recvStruct);
				local String is vkey: if({ call:overloadIndex > 0 }, { "{{nm}}_{{(call:overloadIndex + 1)}}" }, { nm });
				vslot: rst:vtableSlot(mname: vkey);
				if { vslot >= 0 && vslot < rst:vtableFns:length() } then {
					local String is vtFn: rst:vtableFns:get(index: vslot);
					if { vtFn != '' && vtFn != 'null' } then { dirCallee: vtFn; }
				} else {
					if { !b:methodParams:has(key: dirCallee) } then {
						local String is directRecvFn: "{{recvStruct}}_{{nm}}{{ovSuf}}";
						if { b:methodParams:has(key: directRecvFn) } then {
							dirCallee: directRecvFn;
						} else {
							local String is parentFn: b:findParentMethodImpl(clsName: recvStruct, methodName: nm, suffix: ovSuf);
							if { parentFn != 'null' && parentFn != '' } then { dirCallee: parentFn; }
						}
					}
				}
			} else {
				if { !b:methodParams:has(key: dirCallee) } then {
					local String is parentFn: b:findParentMethodImpl(clsName: recvStruct, methodName: nm, suffix: ovSuf);
					if { parentFn != 'null' && parentFn != '' } then { dirCallee: parentFn; }
				}
			}
		}

		local Expression is prevCallExpr: b:currentCallExpr;
		b:currentCallExpr: expr;
		lowerCallArgs(fnKey: dirCallee, callArgs: call:args, argTypes: argTypes, argVals: argVals);
		b:currentCallExpr: prevCallExpr;

		local IrType is callRetTy: retTy;
		if { b:methodRetTypes:has(key: dirCallee) } then {
			callRetTy: b:methodRetTypes:get(key: dirCallee, default: retTy);
		}
		return emitVtableOrDirectCall(
			vslot: vslot, recvStruct: recvStruct, dirCallee: dirCallee,
			callRetTy: callRetTy, retTy: retTy, argTypes: argTypes, argVals: argVals
		);
	}

	local Function of String is emitImportFieldOrAlloc(String is provStruct, String is rawName){
		if { b:mod:findStruct(name: provStruct):fieldNames:length() <= 2 } then {
			return 'null';
		}
		if { b:clsMap:has(key: provStruct) } then {
			local ClassInfo is pcls: b:clsMap:get(key: provStruct, default: ClassInfo(name: '', baseClass: '', members: []));
			if { b:bindings:isSysinternal(cls: pcls) } then {
				return 'null';
			}
		}
		if { b:currentClass != '' && b:localSlots:has(key: ':') } then {
			local IrStruct is curSt: b:mod:findStruct(name: b:currentClass);
			local Int is impIdx: curSt:fieldIndex(name: '_import_' . provStruct);
			if { impIdx < 0 && rawName != '' } then {
				impIdx: curSt:fieldIndex(name: '_import_' . rawName);
			}
			if { impIdx >= 0 } then {
				local String is selfPtr: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
				local String is fPtr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: selfPtr, structName: b:currentClass, fieldIndex: impIdx));
				local String is fVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fVal, slot: fPtr, ty: IrType:Ptr));
				return fVal;
			}
		}
		local String is provObj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: provObj, structName: provStruct, destroyFn: b:destroyFnFor(structName: provStruct)));
		local String is initCallee: provStruct . '_init';
		local [IrType] is initArgTypes: [IrType:Ptr];
		local [String] is initArgs: [provObj];
		if { b:methodParams:has(key: initCallee) } then {
			local [NamedArg] is emptyCallArgs: [];
			lowerCallArgs(fnKey: initCallee, callArgs: emptyCallArgs, argTypes: initArgTypes, argVals: initArgs);
		}
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: initCallee, argTypes: initArgTypes, args: initArgs));
		b:emitClaimPool(val: provObj);
		return provObj;
	}

	Function of Boolean is stmtsCallMethod([Statement] is stmts, String is methodName){
		local Int is si: 0;
		while { si < stmts:length() } {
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
			if { hit } then { return true; }
			si++;
		}
		return false;
	}

	local Function of Boolean is exprCallsMethod(Expression is expr, String is methodName){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				if { cd:name == methodName } then { return true; }
				if { exprCallsMethod(expr: cd:target, methodName: methodName) } then { return true; }
				local Int is ai: 0;
				while { ai < cd:args:length() } {
					if { exprCallsMethod(expr: cd:args:get(index: ai):value, methodName: methodName) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				return stmtsCallMethod(stmts: bd, methodName: methodName);
			},
			else: { false }
		]);
	}

	local Function is emitUnwrappedFieldAssigns(String is obj, String is structName, [NamedArg] is callArgs){
		if { callArgs:length() == 0 } then { return; }
		local IrStruct is st: b:mod:findStruct(name: structName);
		if { st:name == '' } then { return; }
		local Int is ai: 0;
		while { ai < callArgs:length() } {
			local NamedArg is na: callArgs:get(index: ai);
			if { na:name != '' } then {
				local Int is fidx: st:fieldIndex(name: na:name);
				if { fidx >= 2 } then {
					local SemType is fSem: b:fieldSemTypes:get(key: "{{structName}}:{{na:name}}", default: SemTypes:EMPTY):unwrapReadOnly();
					local SemType is argSem: na:value:getSemType();
					local String is fBase: fSem:baseName();
					local String is aBase: argSem:baseName();
					local Boolean is isAnonVal: match(on: na:value, when: [
						Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
						else: { false }
					]);
					local Boolean is baseMatch: fBase != '' && aBase != '' && (fBase == aBase || fBase:startsWith(prefix: aBase . '__'));
					local Boolean is fnMatch: fSem:isFunction() && (isAnonVal || argSem:isFunction());
					if { fSem:equals(other: argSem) || baseMatch || fnMatch } then {
						local IrType is fty: st:fieldTypes:get(index: fidx);
						local IrType is aty: b:irTypeForSem(st: argSem);
						if { aty == IrType:Void } then { aty: fty; }
						local String is val: b:lowerExpr(expr: na:value);
						if { aty != fty } then {
							val: b:castIfNeeded(val: val, fromTy: aty, toTy: fty);
						}
						local String is fFormSn: b:cStructName(qname: fBase);
						if { fty == IrType:Ptr && b:isFormStruct(structName: fFormSn) && val != '' && val != 'null' } then {
							val: b:emitCloneFormValue(src: val, sname: fFormSn);
						}
						local String is fPtr: b:nextTmp();
						b:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: obj, structName: structName, fieldIndex: fidx));
						if { st:fieldIsArc:get(index: fidx) } then {
							b:emit(inst: IrInst:Retain(val: val));
							local String is oldVal: b:nextTmp();
							b:emit(inst: IrInst:Load(dst: oldVal, slot: fPtr, ty: IrType:Ptr));
							b:emitClaimPool(val: oldVal);
						}
						b:emit(inst: IrInst:Store(slot: fPtr, val: val, ty: fty));
					}
				}
			}
			ai++;
		}
	}

	Function is lowerCallArgs(String is fnKey, [NamedArg] is callArgs, [IrType] is argTypes, [String] is argVals){
		local Expression is callExprForDefaults: b:currentCallExpr;
		if { !b:methodParams:has(key: fnKey) } then {
			local Int is ai: 0;
			local String is calleeMask: b:methodParamPtrMask:get(key: fnKey, default: '');
			while { ai < callArgs:length() } {
				local NamedArg is na2: callArgs:get(index: ai);
				local Expression is av: na2:value;
				local IrType is aty: b:irTypeForSem(st: av:getSemType());
				if { aty == IrType:Void } then { aty: IrType:I64; }
				local String is aval: b:lowerExpr(expr: av);
				if { ai < calleeMask:length() && calleeMask:charAt(index: ai, default: '0') == '1' } then {
					if { aty != IrType:Ptr } then {
						aval: b:castIfNeeded(val: aval, fromTy: aty, toTy: IrType:Ptr);
						aty: IrType:Ptr;
					}
				}
				argTypes:push(item: aty);
				argVals:push(item: aval);
				ai++;
			}
			return;
		}
		local [Parameter] is emptyParams: [];
		local [Parameter] is params: b:methodParams:get(key: fnKey, default: emptyParams);
		local Int is pi: 0;
		while { pi < params:length() } {
			local Parameter is p: params:get(index: pi);
			if { p:isVariadic } then {
				lowerVariadicArg(p: p, pi: pi, params: params, callArgs: callArgs, argTypes: argTypes, argVals: argVals);
			} else {
				lowerSingleCallArg(
					fnKey: fnKey, p: p, pi: pi, params: params, callArgs: callArgs,
					callExprForDefaults: callExprForDefaults, argTypes: argTypes, argVals: argVals
				);
			}
			pi++;
		}
	}

	local Function is lowerVariadicArg(
		Parameter is p,
		Int is pi,
		[Parameter] is params,
		[NamedArg] is callArgs,
		[IrType] is argTypes,
		[String] is argVals
	){
		if { p:paramType:name == 'Array' || b:specBaseMap:get(key: p:paramType:name, default: '') == 'Array' } then {
			local [Expression] is vItems: [];
			local Int is vi: pi;
			while { vi < callArgs:length() } {
				local NamedArg is vna: callArgs:get(index: vi);
				if { vna:name == '' } then {
					vItems:push(item: vna:value);
				}
				vi++;
			}
			local Expression is arrExpr: Expression:ArrayLit(items: vItems);
			arrExpr:setSemType(st: SemTypes:fromAstType(t: p:paramType));
			argTypes:push(item: IrType:Ptr);
			argVals:push(item: b:lowerExpr(expr: arrExpr));
			return;
		}
		if { callArgs:length() == pi + 1 } then {
			local NamedArg is lastNa: callArgs:get(index: pi);
			if { lastNa:name == '' || lastNa:name == p:name } then {
				local SemType is lSem: lastNa:value:getSemType();
				local Boolean is isMapExpr: lSem:isMap() || b:isMapRecvType(specType: lSem:baseName());
				if { !isMapExpr } then {
					match lastNa:value when [
						Expression:Ident: local Function(String is idName){
							isMapExpr: b:localSemTypes:get(key: idName, default: SemTypes:EMPTY):unwrapReadOnly():isMap();
						},
						else: {}
					]
				}
				if { isMapExpr } then {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: b:lowerExpr(expr: lastNa:value));
					return;
				}
			}
		}
		local Map of Boolean is fixedNames: Map();
		times pi { (Int is fni)
			fixedNames:set(key: params:get(index: fni):name, value: true);
		}
		local [Expression] is vKeys: [];
		local [Expression] is vVals: [];
		times callArgs:length() { (Int is vi)
			local NamedArg is vna: callArgs:get(index: vi);
			if { vna:name != '' && !fixedNames:has(key: vna:name) } then {
				local Expression is kExpr: Expression:StringLit(value: vna:name);
				kExpr:setSemType(st: SemTypes:STRING);
				vKeys:push(item: kExpr);
				vVals:push(item: vna:value);
			}
		}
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
		local IrType is pty: b:irTypeForNode(t: p:paramType);
		if { pty == IrType:Void } then { pty: IrType:Ptr; }
		local Boolean is found: false;
		local Int is ai: 0;
		local NamedArg is matched: (name: '', value: Expression:Unknown);
		while { ai < callArgs:length() && !found } {
			local NamedArg is na: callArgs:get(index: ai);
			if { na:name == p:name || (na:name == '' && ai == pi) } then {
				matched: na;
				found: true;
			}
			ai++;
		}
		if { !found && pi < callArgs:length() } then {
			local NamedArg is posNa: callArgs:get(index: pi);
			local Boolean is matchesOtherParam: false;
			if { posNa:name != '' } then {
				local Int is opi: 0;
				while { opi < params:length() && !matchesOtherParam } {
					if { params:get(index: opi):name == posNa:name } then { matchesOtherParam: true; }
					opi++;
				}
			}
			if { !matchesOtherParam } then {
				matched: posNa;
				found: true;
			}
		}
		local String is aval: '';
		local IrType is aty: pty;
		if { found } then {
			local Expression is av: matched:value;
			aty: b:irTypeForSem(st: av:getSemType());
			if { aty == IrType:Void } then { aty: inferFallbackArgType(e: av, fallback: pty); }
			aval: b:lowerExpr(expr: av);
			if { p:paramType:isUnion() } then {
				aval: b:emitPackUnionIfNeeded(val: aval, valTy: aty, srcSem: av:getSemType(), targetSem: SemTypes:fromAstType(t: p:paramType));
				aty: IrType:Ptr;
			}
		} else {
			if { p:hasDefault } then {
				b:currentCallExpr: callExprForDefaults;
				aty: b:irTypeForSem(st: p:defaultExpr:getSemType());
				if { aty == IrType:Void } then { aty: inferFallbackArgType(e: p:defaultExpr, fallback: pty); }
				local ClassInfo is savedDefCls: b:currentClassInfo;
				if { b:methodOwnerCls:has(key: fnKey) } then {
					b:currentClassInfo: b:methodOwnerCls:get(key: fnKey, default: savedDefCls);
				}
				aval: b:lowerExpr(expr: p:defaultExpr);
				b:currentClassInfo: savedDefCls;
				if { p:paramType:isUnion() } then {
					aval: b:emitPackUnionIfNeeded(val: aval, valTy: aty, srcSem: p:defaultExpr:getSemType(), targetSem: SemTypes:fromAstType(t: p:paramType));
					aty: IrType:Ptr;
				}
			} else {
				if { pty == IrType:Ptr && p:paramType:name != 'Function' } then {
					b:addError(msg: "Missing required pointer argument '{{p:name}}'.");
				}
				aval: b:emitDefaultVal(ty: pty);
				aty: pty;
			}
		}
		if { aty != pty } then {
			aval: b:castIfNeeded(val: aval, fromTy: aty, toTy: pty);
		}
		argTypes:push(item: pty);
		argVals:push(item: aval);
	}

}
