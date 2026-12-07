#! Package base:compiler:llvm
#! Lowers a type-checked Spec ProgramNode AST into backend-agnostic Spec IR.

Class is IrBuilder{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Parameter, Primitive, Type, SemType, Statement, Expression, CallData, NamedArg, ClassBindings]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrFunction, IrStruct, IrModule]],
		['base', 'compiler', 'llvm', [CallLowerer, CallLowererRegistry, GenericSpecializer, IrReachabilityAnalyzer, IrClassHelperBuilder, IrHeldAndLazyBuilder, IrStaticAnalysis, IrStmtLowerer, IrExprLowerer, IrClosureAndCallLowerer]],
		['base', 'compiler', Error],
		['base', 'struct', [Array, Map]],
		['base', 'sys', SourceLocation]
	];

	IrModule is mod: IrModule:init();
	Int is tmpCounter: 0;
	Int is lblCounter: 0;
	Int is anonCounter: 0;
	String is currentClass: '';
	ClassInfo is currentClassInfo: ClassInfo(name: '', baseClass: '', members: []);
	Map of String to Boolean is collidingNames: Map:init();
	Map of String to String is fullToIrName: Map:init();
	Map of String to Array of String is nsToClasses: Map:init();
	Map of String to String is currentImportMap: Map:init();
	String is currentImportMapFor: '';
	String is currentMethod: '';
	String is currentSourceFile: '';
	Int is currentLine: 0;
	IrFunction is curFn: IrFunction:init();
	IrBlock is curBlk: IrBlock:init();
	Boolean is blkTerminated: false;
	Map of String to String is localSlots: Map:init();
	Map of String to IrType is localTypes: Map:init();
	Map of String to Boolean is localIsArc: Map:init();
	Map of String to String is localSpecTypes: Map:init();
	Map of String to SemType is localSemTypes: Map:init();
	Map of String to SemType is fieldSemTypes: Map:init();
	Map of String to Boolean is boxedLocals: Map:init();
	Map of String to Boolean is capturedNames: Map:init();
	Map of String to String is lazyLocalStateSlots: Map:init();
	Map of String to Expression is lazyLocalExprs: Map:init();
	[String] is ownedSlots: [];
	[String] is scopeVarStack: [];
	[String] is scopeOldSlotStack: [];
	[IrType] is scopeOldTypeStack: [];
	[Boolean] is scopeOldArcStack: [];
	[String] is scopeOldSpecTypeStack: [];
	[Boolean] is scopeOldBoxedStack: [];
	[String] is scopeOldLazyStateStack: [];
	[Expression] is scopeOldLazyExprStack: [];
	[Int] is scopeMarkStack: [];
	String is curPoolMark: '';
	Boolean is curFnRetIsArc: false;
	SemType is curFnRetSem: SemTypes:EMPTY;
	String is curFnErrHandlerCallee: '';
	String is curFnErrPushedSlot: '';
	Boolean is curFnUsesDefer: false;
	Boolean is curFnDeferExitRan: false;
	## When set (inside a try body region), post-call unwind checks and
	## raiseError statements branch to this label — the try's local catch —
	## instead of the frame's unwind path. The pending error is consumed by
	## the catch block's takePendingError.
	String is curInlineCatchLbl: '';
	## When set (inside a generated lazy-field initializer between the
	## winning CAS and the ready stamp), every unwind path through the
	## frame first resets the lazy state to 0, so a failed initializer is
	## retried by the next accessor instead of stranding the field in the
	## in-progress state (whose waiters spin forever).
	String is curLazyStateResetSlot: '';
	Boolean is isUnmanagedClass: false;
	String is inlineReturnSlot: '';
	String is inlineReturnEndLbl: '';
	IrType is inlineReturnTy: IrType:Void;
	Boolean is inInlineLoopCallee: false;
	Map of String to Expression is inlineFnParams: Map();
	Map of String to Boolean is inlineActiveMethods: Map();
	Boolean is inlineCallerInInline: false;
	String is inlineCallerClass: '';
	ClassInfo is inlineCallerClassInfo: ClassInfo(name: '', baseClass: '', members: []);
	Map of String to Expression is inlineCallerFnParams: Map();
	Map of String to Boolean is inlineCallerActiveMethods: Map();
	Map of String to String is inlineCallerSlots: Map();
	Map of String to IrType is inlineCallerTypes: Map();
	Map of String to Boolean is inlineCallerIsArc: Map();
	Map of String to String is inlineCallerSpecTypes: Map();
	Map of String to SemType is inlineCallerLocalSemTypes: Map();
	Map of String to Boolean is inlineCallerBoxed: Map();
	Map of String to Boolean is inlineCallerCaptured: Map();
	Map of String to String is inlineCallerLazyStateSlots: Map();
	Map of String to Expression is inlineCallerLazyExprs: Map();
	[String] is inlineCallerScopeVars: [];
	[String] is inlineCallerScopeOldSlots: [];
	[IrType] is inlineCallerScopeOldTypes: [];
	[Boolean] is inlineCallerScopeOldArcs: [];
	[String] is inlineCallerScopeOldSpecs: [];
	[Boolean] is inlineCallerScopeOldBoxed: [];
	[String] is inlineCallerScopeOldLazyStates: [];
	[Expression] is inlineCallerScopeOldLazyExprs: [];
	[Int] is inlineCallerScopeMarks: [];
	String is expectedMapKeyType: '';
	String is expectedMapValType: '';
	Expression is currentCallExpr: Expression:Unknown;
	[CallLowerer] is callLowerers: [];
	Map of String to ClassInfo is clsMap: Map:init();
	Map of String to ClassInfo is sysinternalClasses: Map:init();
	Map of String to String is specBaseMap: Map:init();
	Map of String to [Type] is specClassArgsMap: Map();
	Map of String to Boolean is bareTemplateUsed: Map:init();
	Map of String to Boolean is templateNames: Map:init();
	Map of String to String is clsQNameMap: Map:init();
	Map of String to String is methodParamPtrMask: Map:init();
	Map of String to Boolean is methodRetIsPtr: Map:init();
	Map of String to IrType is methodRetTypes: Map:init();
	Map of String to [Parameter] is methodParams: Map:init();
	Map of String to ClassInfo is methodOwnerCls: Map:init();
	Map of String to Boolean is curClassTypeParams: Map:init();
	Map of String to Boolean is unitVariantSeen: Map:init();
	[String] is pendingUnitVariants: [];
	Map of String to String is heldFields: Map:init();
	Map of String to Type is heldFieldTypes: Map:init();
	Map of String to String is lazyFields: Map:init();
	Map of String to Boolean is heldMethods: Map:init();
	Map of String to String is heldResolvers: Map:init();
	Map of String to Type is heldResolverRetTypes: Map:init();
	ClassBindings is bindings: ClassBindings:init();
	String is entryInitOwner: '';
	Int is entryInitOverloadIndex: 0;
	Boolean is entryInitTakesMap: false;
	Array of String is globalVtableNames: Array();
	Map of String to Int is globalVtableMap: Map:init();
	Map of String to String is structToQName: Map:init();
	Map of String to String is fieldSpecTypes: Map:init();
	Map of String to Boolean is variadicFieldInitFns: Map:init();
	Map of String to Boolean is canUnwindCallees: Map:init();
	Map of String to Boolean is canUnwindMethodNames: Map:init();
	String is pathObjPtr: '';
	String is pathStructName: '';
	Int is pathFieldIndex: -1;
	[Error] is errors: [];

	replace Function is init(){
	}

	Function is addError(String is msg){
		local Error is err: Error(
			message: msg,
			location: SourceLocation(file: currentSourceFile, line: currentLine, col: 0, length: 0)
		);
		err:addTraceAt(className: currentClass, methodName: currentMethod, line: currentLine, col: 0);
		errors:push(item: err);
	}

	## Choke point: rejects an unbound enclosing type parameter in a map's
	## key or value kind slot instead of silently guessing a storage kind.
	Function is checkConcreteMapKindType(String is specType, String is role){
		if({ specType != '' && curClassTypeParams:has(key: specType) }, {
			addError(msg: "Cannot resolve map {{role}} kind for unbound type parameter '{{specType}}'.");
		});
	}

	## Resolves the map key storage kind (0 String/Any, 1 Int/Boolean, 2 Float, 3 object)
	## from a [SemType] (specialized Map__K__V, parameterized Map of K to V,
	## or contextual expectedMapKeyType fallback).
	Function of Int is resolveMapKeyKind(SemType is resSem){
		local String is resName: resSem:baseName();
		local String is kName: '';
		if({ specBaseMap:get(key: resName, default: '') == 'Map' && specClassArgsMap:has(key: resName) }, {
			local [Type] is emptyTypes: [];
			local [Type] is mArgs: specClassArgsMap:get(key: resName, default: emptyTypes);
			if({ mArgs:length() >= 1 }, {
				kName: mArgs:get(index: 0):name;
			});
		}, {
			if({ resSem:isMap() && !resSem:mapKeyType():isEmpty() }, {
				kName: resSem:mapKeyType():baseName();
			}, {
				if({ (resName == 'Map' || resName == '') && expectedMapKeyType != '' }, {
					kName: expectedMapKeyType;
				});
			});
		});
		if({ kName == '' }, { return 0; });
		:checkConcreteMapKindType(specType: kName, role: 'key');
		return :mapKeyKindFor(specType: kName);
	}

	## Resolves the map value storage kind (1 ARC-managed/Any, 0 raw scalar)
	## from a [SemType] (specialized Map__K__V, parameterized Map of K to V,
	## or contextual expectedMapValType fallback).
	Function of Int is resolveMapValKind(SemType is resSem){
		local String is resName: resSem:baseName();
		if({ specBaseMap:get(key: resName, default: '') == 'Map' && specClassArgsMap:has(key: resName) }, {
			local [Type] is emptyTypes: [];
			local [Type] is mArgs: specClassArgsMap:get(key: resName, default: emptyTypes);
			if({ mArgs:length() >= 2 }, {
				local Type is vNode: mArgs:get(index: 1);
				if({ vNode:isEmpty() }, { return 0; });
				:checkConcreteMapKindType(specType: vNode:name, role: 'value');
				if({ :isArcTypeNode(t: vNode) || vNode:isAny() }, { return 1; });
				return 0;
			});
			return 0;
		});
		if({ resSem:isMap() && !resSem:mapValType():isEmpty() }, {
			local SemType is vSem: resSem:mapValType();
			:checkConcreteMapKindType(specType: vSem:baseName(), role: 'value');
			if({ :isArcTypeSem(st: vSem) || vSem:isAny() }, { return 1; });
			return 0;
		});
		if({ (resName == 'Map' || resName == '') && expectedMapValType != '' }, {
			:checkConcreteMapKindType(specType: expectedMapValType, role: 'value');
			local SemType is evSem: SemTypes:named(name: expectedMapValType);
			if({ :isArcTypeSem(st: evSem) || evSem:isAny() }, { return 1; });
		});
		return 0;
	}

	Function of String is nextTmp(){
		tmpCounter: tmpCounter + 1;
		return "%t{{tmpCounter}}";
	}

	Function of String is nextLabel(String is prefix){
		lblCounter: lblCounter + 1;
		return "{{prefix}}_{{lblCounter}}";
	}

	Function of IrType is irTypeFor(String is specType){
		if({ specType == '' }, { return IrType:Void; });
		return match(on: Primitive:of(specType), when: [
			[Primitive:INT8, Primitive:BYTE, Primitive:UINT8]: { IrType:I8 },
			[Primitive:INT16, Primitive:UINT16]: { IrType:I16 },
			[Primitive:INT32, Primitive:UINT32, Primitive:RUNE]: { IrType:I32 },
			[Primitive:INT, Primitive:UINT64, Primitive:ISIZE, Primitive:USIZE]: { IrType:I64 },
			[Primitive:INT128, Primitive:UINT128]: { IrType:I128 },
			Primitive:FLOAT32: { IrType:F32 },
			Primitive:FLOAT: { IrType:F64 },
			Primitive:BOOLEAN: { IrType:I1 },
			Primitive:VOID: { IrType:Void },
			else: { IrType:Ptr }
		]);
	}

	Function of Boolean is isIntIrType(IrType is ty){
		return ty == IrType:I8 || ty == IrType:I16 || ty == IrType:I32 || ty == IrType:I64 || ty == IrType:I128;
	}

	## Structured Type-node twin of irTypeFor: inspects t:name directly.
	Function of IrType is irTypeForNode(Type is t){
		return :irTypeFor(specType: t:name);
	}

	## Semantic-type twin of irTypeFor: dispatches directly on the [SemType] sum type.
	Function of IrType is irTypeForSem(SemType is st){
		return match(on: st, when: [
			SemType:Empty: { IrType:Void },
			SemType:Prim: local Function of IrType(Primitive is kind){
				return match(on: kind, when: [
					[Primitive:INT8, Primitive:BYTE, Primitive:UINT8]: { IrType:I8 },
					[Primitive:INT16, Primitive:UINT16]: { IrType:I16 },
					[Primitive:INT32, Primitive:UINT32, Primitive:RUNE]: { IrType:I32 },
					[Primitive:INT, Primitive:UINT64, Primitive:ISIZE, Primitive:USIZE]: { IrType:I64 },
					[Primitive:INT128, Primitive:UINT128]: { IrType:I128 },
					Primitive:FLOAT32: { IrType:F32 },
					Primitive:FLOAT: { IrType:F64 },
					Primitive:BOOLEAN: { IrType:I1 },
					Primitive:VOID: { IrType:Void },
					else: { IrType:Ptr }
				]);
			},
			else: { IrType:Ptr }
		]);
	}

	## Semantic-type check: whether [st] is an ARC-managed heap object pointer.
	Function of Boolean is isArcTypeSem(SemType is st){
		if({ isUnmanagedClass || st:isEmpty() }, { return false; });
		return match(on: st, when: [
			SemType:Prim: local Function of Boolean(Primitive is kind){
				return kind == Primitive:STRING || kind == Primitive:FUNCTION;
			},
			SemType:Named: local Function of Boolean([String] is path, [SemType] is params){
				if({ path:length() == 1 && params:length() == 0 && curClassTypeParams:has(key: path:get(index: 0)) }, {
					return false;
				});
				return true;
			},
			else: { true }
		]);
	}

	## Structured Type-node check: whether [t] is an ARC-managed heap object pointer.
	Function of Boolean is isArcTypeNode(Type is t){
		local String is specType: t:name;
		if({ isUnmanagedClass || specType == '' || curClassTypeParams:has(key: specType) }, {
			return false;
		});
		return match(on: Primitive:of(specType), when: [
			[
				Primitive:VOID, Primitive:ANY, Primitive:INT, Primitive:INT8, Primitive:INT16,
				Primitive:INT32, Primitive:INT128, Primitive:ISIZE, Primitive:FLOAT, Primitive:FLOAT32,
				Primitive:BOOLEAN, Primitive:BYTE, Primitive:UINT8, Primitive:UINT16, Primitive:UINT32,
				Primitive:UINT64, Primitive:UINT128, Primitive:USIZE, Primitive:RUNE, Primitive:RAWPTR
			]: { false },
			else: { true }
		]);
	}

	## Registers the canonical `%struct.SpecUnion` runtime struct and its ARC destroy/visit
	## helpers once on demand. Preserves the active function/block builder cursor.
	Function is ensureSpecUnionStruct(){
		if({ mod:findStruct(name: 'SpecUnion'):name != '' }, { return; });
		local IrStruct is uSt: IrStruct(name: 'SpecUnion');
		mod:addStruct(s: uSt);
		uSt:addField(name: '_type_name', ty: IrType:Ptr);
		uSt:addField(name: '_vtable', ty: IrType:Ptr);
		uSt:addField(name: 'tag', ty: IrType:I64);
		uSt:addField(name: 'ival', ty: IrType:I64);
		uSt:addField(name: 'fval', ty: IrType:F64);
		uSt:addField(name: 'obj', ty: IrType:Ptr);
		uSt:fieldIsArc:set(index: 5, item: true);
		uSt:destroyFn: 'SpecUnion__destroy';
		uSt:visitFn: 'SpecUnion__visit';

		local IrFunction is savedFn: curFn;
		local IrBlock is savedBlk: curBlk;
		local Boolean is savedTerm: blkTerminated;
		local Int is savedTmp: tmpCounter;
		local Int is savedLbl: lblCounter;
		local String is savedPool: curPoolMark;

		local ClassInfo is emptyCls: ClassInfo(name: 'SpecUnion', baseClass: '', members: []);
		:buildDestroyHelper(st: uSt, cls: emptyCls, sname: 'SpecUnion', destroyFn: 'SpecUnion__destroy');
		:buildVisitHelper(st: uSt, cls: emptyCls, sname: 'SpecUnion', visitFn: 'SpecUnion__visit');
		mod:addVisitEntry(destroyFn: 'SpecUnion__destroy', visitFn: 'SpecUnion__visit');

		curFn: savedFn;
		curBlk: savedBlk;
		blkTerminated: savedTerm;
		tmpCounter: savedTmp;
		lblCounter: savedLbl;
		curPoolMark: savedPool;
	}

	## Resolves the 0-based tag index of [srcSem] inside union [targetSem], supporting
	## exact match, subclass match, and Int -> Float widening.
	Function of Int is resolveUnionTag(SemType is srcSem, SemType is targetSem){
		local Int is exact: targetSem:unionMemberIndex(member: srcSem);
		if({ exact >= 0 }, { return exact; });
		local [SemType] is mems: targetSem:unionMembers();
		local String is sBase: srcSem:baseName();
		local Int is i: 0;
		while({ i < mems:length() }, {
			local SemType is m: mems:get(index: i);
			local String is mBase: m:baseName();
			if({ mBase == sBase || (sBase == 'Int' && mBase == 'Float') }, {
				return i;
			});
			i++;
		});
		return 0;
	}

	## Packs [val] (of type [srcSem] / [valTy]) into a `%struct.SpecUnion` when [targetSem]
	## is a union type; returns [val] unchanged if [targetSem] is not a union or already matches.
	Function of String is emitPackUnionIfNeeded(String is val, IrType is valTy, SemType is srcSem, SemType is targetSem){
		if({ !targetSem:isUnion() }, { return val; });
		if({ srcSem:isEmpty() || srcSem:isAny() }, { return val; });
		if({ srcSem:isUnion() && srcSem:equals(other: targetSem) }, { return val; });
		:ensureSpecUnionStruct();

		if({ srcSem:isUnion() }, {
			# Sub-union widening: allocate new SpecUnion, copy payload, remap tag.
			local String is newU: :nextTmp();
			:emit(inst: IrInst:AllocObj(dst: newU, structName: 'SpecUnion', destroyFn: '@SpecUnion__destroy'));
			local String is oldTagPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: oldTagPtr, objPtr: val, structName: 'SpecUnion', fieldIndex: 2));
			local String is oldTag: :nextTmp();
			:emit(inst: IrInst:Load(dst: oldTag, slot: oldTagPtr, ty: IrType:I64));
			local String is oldIPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: oldIPtr, objPtr: val, structName: 'SpecUnion', fieldIndex: 3));
			local String is oldI: :nextTmp();
			:emit(inst: IrInst:Load(dst: oldI, slot: oldIPtr, ty: IrType:I64));
			local String is oldFPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: oldFPtr, objPtr: val, structName: 'SpecUnion', fieldIndex: 4));
			local String is oldF: :nextTmp();
			:emit(inst: IrInst:Load(dst: oldF, slot: oldFPtr, ty: IrType:F64));
			local String is oldOPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: oldOPtr, objPtr: val, structName: 'SpecUnion', fieldIndex: 5));
			local String is oldO: :nextTmp();
			:emit(inst: IrInst:Load(dst: oldO, slot: oldOPtr, ty: IrType:Ptr));

			local String is newIPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: newIPtr, objPtr: newU, structName: 'SpecUnion', fieldIndex: 3));
			:emit(inst: IrInst:Store(slot: newIPtr, val: oldI, ty: IrType:I64));
			local String is newFPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: newFPtr, objPtr: newU, structName: 'SpecUnion', fieldIndex: 4));
			:emit(inst: IrInst:Store(slot: newFPtr, val: oldF, ty: IrType:F64));
			:emit(inst: IrInst:Retain(val: oldO));
			local String is newOPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: newOPtr, objPtr: newU, structName: 'SpecUnion', fieldIndex: 5));
			:emit(inst: IrInst:Store(slot: newOPtr, val: oldO, ty: IrType:Ptr));

			local String is mappedSlot: :nextTmp();
			:emit(inst: IrInst:Alloca(slot: mappedSlot, ty: IrType:I64));
			:emit(inst: IrInst:Store(slot: mappedSlot, val: oldTag, ty: IrType:I64));
			local [SemType] is srcMems: srcSem:unionMembers();
			times(count: srcMems:length(), worker: local Function(Int is si){
				local Int is dstIdx: :resolveUnionTag(srcSem: srcMems:get(index: si), targetSem: targetSem);
				local String is siConst: :nextTmp();
				:emit(inst: IrInst:ConstInt(dst: siConst, value: si));
				local String is eqTag: :nextTmp();
				:emit(inst: IrInst:Cmp(dst: eqTag, op: '==', lhs: oldTag, rhs: siConst, ty: IrType:I64));
				local String is setLbl: :nextLabel(prefix: 'uw_set');
				local String is nxtLbl: :nextLabel(prefix: 'uw_nxt');
				:terminate(inst: IrInst:CondBr(cond: eqTag, thenLabel: setLbl, elseLabel: nxtLbl));
				local IrBlock is setBlk: curFn:addBlock(label: setLbl);
				:switchBlock(blk: setBlk);
				local String is dstConst: :nextTmp();
				:emit(inst: IrInst:ConstInt(dst: dstConst, value: dstIdx));
				:emit(inst: IrInst:Store(slot: mappedSlot, val: dstConst, ty: IrType:I64));
				:terminate(inst: IrInst:Br(target: nxtLbl));
				local IrBlock is nxtBlk: curFn:addBlock(label: nxtLbl);
				:switchBlock(blk: nxtBlk);
			});
			local String is mappedTag: :nextTmp();
			:emit(inst: IrInst:Load(dst: mappedTag, slot: mappedSlot, ty: IrType:I64));
			local String is newTagPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: newTagPtr, objPtr: newU, structName: 'SpecUnion', fieldIndex: 2));
			:emit(inst: IrInst:Store(slot: newTagPtr, val: mappedTag, ty: IrType:I64));
			:emitClaimPool(val: newU);
			return newU;
		});

		local Int is tagIdx: :resolveUnionTag(srcSem: srcSem, targetSem: targetSem);
		local [SemType] is mems: targetSem:unionMembers();
		local SemType is memSem: mems:get(index: tagIdx);
		local IrType is memTy: :irTypeForSem(st: memSem);

		local String is uObj: :nextTmp();
		:emit(inst: IrInst:AllocObj(dst: uObj, structName: 'SpecUnion', destroyFn: '@SpecUnion__destroy'));
		local String is tagConst: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: tagConst, value: tagIdx));
		local String is tagPtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: tagPtr, objPtr: uObj, structName: 'SpecUnion', fieldIndex: 2));
		:emit(inst: IrInst:Store(slot: tagPtr, val: tagConst, ty: IrType:I64));

		local String is zeroI: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: zeroI, value: 0));
		local String is zeroF: :nextTmp();
		:emit(inst: IrInst:ConstFloat(dst: zeroF, text: '0.0'));
		local String is iPtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: iPtr, objPtr: uObj, structName: 'SpecUnion', fieldIndex: 3));
		local String is fPtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: uObj, structName: 'SpecUnion', fieldIndex: 4));
		local String is oPtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: oPtr, objPtr: uObj, structName: 'SpecUnion', fieldIndex: 5));

		if({ memTy == IrType:Ptr }, {
			local String is pval: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:Ptr);
			if({ :isArcTypeSem(st: memSem) && pval != '' && pval != 'null' }, {
				:emit(inst: IrInst:Retain(val: pval));
			});
			:emit(inst: IrInst:Store(slot: iPtr, val: zeroI, ty: IrType:I64));
			:emit(inst: IrInst:Store(slot: fPtr, val: zeroF, ty: IrType:F64));
			:emit(inst: IrInst:Store(slot: oPtr, val: pval, ty: IrType:Ptr));
		}, {
			if({ memTy == IrType:F64 || memTy == IrType:F32 }, {
				local String is fv: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:F64);
				:emit(inst: IrInst:Store(slot: iPtr, val: zeroI, ty: IrType:I64));
				:emit(inst: IrInst:Store(slot: fPtr, val: fv, ty: IrType:F64));
				:emit(inst: IrInst:Store(slot: oPtr, val: 'null', ty: IrType:Ptr));
			}, {
				local String is iv: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:I64);
				:emit(inst: IrInst:Store(slot: iPtr, val: iv, ty: IrType:I64));
				:emit(inst: IrInst:Store(slot: fPtr, val: zeroF, ty: IrType:F64));
				:emit(inst: IrInst:Store(slot: oPtr, val: 'null', ty: IrType:Ptr));
			});
		});
		:emitClaimPool(val: uObj);
		return uObj;
	}

	Function of Boolean is isUnsignedSpecType(String is specType){
		local Primitive is p: Primitive:of(specType);
		return p == Primitive:BYTE || p == Primitive:UINT8 || p == Primitive:UINT16
			|| p == Primitive:UINT32 || p == Primitive:UINT64 || p == Primitive:UINT128
			|| p == Primitive:USIZE || p == Primitive:RUNE;
	}

	## The storage key kind a map instantiation needs for [specType]:
	## 0 String/Any (value-hashed), 1 integer/Boolean (raw bits), 2 Float/Float32,
	## 3 object identity.
	Function of Int is mapKeyKindFor(String is specType){
		return match(on: Primitive:of(specType), when: [
			[
				Primitive:INT, Primitive:INT8, Primitive:INT16, Primitive:INT32, Primitive:ISIZE,
				Primitive:BYTE, Primitive:UINT8, Primitive:UINT16, Primitive:UINT32, Primitive:UINT64,
				Primitive:USIZE, Primitive:RUNE, Primitive:BOOLEAN
			]: { 1 },
			[Primitive:FLOAT, Primitive:FLOAT32]: { 2 },
			[Primitive:STRING, Primitive:ANY]: { 0 },
			else: { 3 }
		]);
	}

	## The source spelling of a declared type node — parameterized
	## containers spell out ('Map of String to Int'), bare names pass
	## through — so synthesized call artifacts carry the parameter's
	## own types instead of a hardcoded erased shape.
	Function of String is typeSpelling(Type is t){
		if({ t:params:length() == 0 }, { return t:name; });
		if({ t:name == 'Map' && t:params:length() == 2 }, {
			local String is kSp: typeSpelling(t: t:params:get(index: 0));
			local String is vSp: typeSpelling(t: t:params:get(index: 1));
			return "{{t:name}} of {{kSp}} to {{vSp}}";
		});
		local Array of String is parts: Array([t:name]);
		times(count: t:params:length(), worker: local Function(Int is i){
			parts:add(item: typeSpelling(t: t:params:get(index: i)));
		});
		return parts:join(separator: ' of ');
	}

	Function of Boolean is isMapRecvType(String is specType){
		if({ specType == 'Map' || specType:startsWith(prefix: 'Map:') || specType:startsWith(prefix: 'Map of ') }, {
			return true;
		});
		return specBaseMap:get(key: specType, default: '') == 'Map';
	}

	Function of Boolean is hasMethodBodies(ClassInfo is cls){
		local Int is i: 0;
		while({ i < cls:members:length() }, {
			local Member is m: cls:members:get(index: i);
			if({ m:kind == MemberKind:METHOD && m:body:length() > 0 }, {
				return true;
			});
			i++;
		});
		return false;
	}

	Function of String is castIfNeeded(String is val, IrType is fromTy, IrType is toTy){
		if({ fromTy == toTy || fromTy == IrType:Void || toTy == IrType:Void || val == '' }, { return val; });
		local String is dst: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: dst, val: val, fromType: fromTy, toType: toTy));
		return dst;
	}

	Function of String is castIfNeededUnsigned(String is val, IrType is fromTy, IrType is toTy){
		if({ fromTy == toTy || fromTy == IrType:Void || toTy == IrType:Void || val == '' }, { return val; });
		local String is dst: :nextTmp();
		:emit(inst: IrInst:IrCastU(dst: dst, val: val, fromType: fromTy, toType: toTy));
		return dst;
	}

	Function is emit(IrInst is inst){
		if({ !blkTerminated }, {
			local Boolean is hoisted: false;
			match(on: inst, when: [
				IrInst:Alloca: local Function(String is slot, IrType is ty){
					if({ curFn:blocks:length() > 0 }, {
						local IrBlock is entryBlk: curFn:blocks:get(index: 0);
						if({ curBlk:label != entryBlk:label }, {
							if({ ty == IrType:Ptr }, {
								entryBlk:prependAt(inst: IrInst:Store(slot: slot, val: 'null', ty: IrType:Ptr), line: currentLine);
							});
							entryBlk:prependAt(inst: inst, line: currentLine);
							hoisted: true;
						});
					});
				}
			], default: {});
			if({ !hoisted }, {
				curBlk:appendAt(inst: inst, line: currentLine);
			});
		});
	}

	Function is terminate(IrInst is inst){
		if({ !blkTerminated }, {
			curBlk:appendAt(inst: inst, line: currentLine);
			blkTerminated: true;
		});
	}

	Function is switchBlock(IrBlock is blk){
		curBlk: blk;
		blkTerminated: false;
	}

	Function is resetScopes(){
		scopeVarStack: [];
		scopeOldSlotStack: [];
		scopeOldTypeStack: [];
		scopeOldArcStack: [];
		scopeOldSpecTypeStack: [];
		scopeOldBoxedStack: [];
		scopeOldLazyStateStack: [];
		scopeOldLazyExprStack: [];
		scopeMarkStack: [];
		lazyLocalStateSlots: Map();
		lazyLocalExprs: Map();
	}

	Function is pushScope(){
		scopeMarkStack:push(item: scopeVarStack:length());
	}

	Function is bindLocal(String is name, String is slot, IrType is ty, Boolean is isArc, String is specType, Boolean is isBoxed){
		if({ scopeMarkStack:length() > 0 }, {
			scopeVarStack:push(item: name);
			if({ localSlots:has(key: name) }, {
				scopeOldSlotStack:push(item: localSlots:get(key: name, default: ''));
				scopeOldTypeStack:push(item: localTypes:get(key: name, default: IrType:I64));
				scopeOldArcStack:push(item: localIsArc:get(key: name, default: false));
				scopeOldSpecTypeStack:push(item: localSpecTypes:get(key: name, default: ''));
				scopeOldBoxedStack:push(item: boxedLocals:has(key: name));
				scopeOldLazyStateStack:push(item: lazyLocalStateSlots:get(key: name, default: ''));
				scopeOldLazyExprStack:push(item: lazyLocalExprs:get(key: name, default: Expression:Unknown));
			}, {
				scopeOldSlotStack:push(item: '');
				scopeOldTypeStack:push(item: IrType:I64);
				scopeOldArcStack:push(item: false);
				scopeOldSpecTypeStack:push(item: '');
				scopeOldBoxedStack:push(item: false);
				scopeOldLazyStateStack:push(item: '');
				scopeOldLazyExprStack:push(item: Expression:Unknown);
			});
		});
		localSlots:set(key: name, value: slot);
		localTypes:set(key: name, value: ty);
		localIsArc:set(key: name, value: isArc);
		localSpecTypes:set(key: name, value: specType);
		if({ lazyLocalStateSlots:has(key: name) }, {
			lazyLocalStateSlots:remove(key: name);
			lazyLocalExprs:remove(key: name);
		});
		if({ isBoxed }, {
			boxedLocals:set(key: name, value: true);
		}, {
			if({ boxedLocals:has(key: name) }, {
				boxedLocals:remove(key: name);
			});
		});
	}

	Function is popScope(){
		if({ scopeMarkStack:length() == 0 }, { return; });
		local Int is mark: scopeMarkStack:pop();
		while({ scopeVarStack:length() > mark }, {
			local String is name: scopeVarStack:pop();
			local String is oldSlot: scopeOldSlotStack:pop();
			local IrType is oldTy: scopeOldTypeStack:pop();
			local Boolean is oldArc: scopeOldArcStack:pop();
			local String is oldSpec: scopeOldSpecTypeStack:pop();
			local Boolean is oldBoxed: scopeOldBoxedStack:pop();
			local String is oldLazyState: scopeOldLazyStateStack:pop();
			local Expression is oldLazyExpr: scopeOldLazyExprStack:pop();
			if({ oldSlot == '' }, {
				localSlots:remove(key: name);
				localTypes:remove(key: name);
				localIsArc:remove(key: name);
				localSpecTypes:remove(key: name);
				if({ boxedLocals:has(key: name) }, {
					boxedLocals:remove(key: name);
				});
				if({ lazyLocalStateSlots:has(key: name) }, {
					lazyLocalStateSlots:remove(key: name);
					lazyLocalExprs:remove(key: name);
				});
			}, {
				localSlots:set(key: name, value: oldSlot);
				localTypes:set(key: name, value: oldTy);
				localIsArc:set(key: name, value: oldArc);
				localSpecTypes:set(key: name, value: oldSpec);
				if({ oldBoxed }, {
					boxedLocals:set(key: name, value: true);
				}, {
					if({ boxedLocals:has(key: name) }, {
						boxedLocals:remove(key: name);
					});
				});
				if({ oldLazyState != '' }, {
					lazyLocalStateSlots:set(key: name, value: oldLazyState);
					lazyLocalExprs:set(key: name, value: oldLazyExpr);
				}, {
					if({ lazyLocalStateSlots:has(key: name) }, {
						lazyLocalStateSlots:remove(key: name);
						lazyLocalExprs:remove(key: name);
					});
				});
			});
		});
	}

	Function of String is baseTypeName(String is t){
		local String is res: t;
		local Int is ofIdx: res:indexOf(search: ' of ', default: -1);
		if({ ofIdx > 0 }, {
			res: res:substring(start: 0, end: ofIdx);
		});
		if({ res:contains(needle: ':') && !clsQNameMap:has(key: res) }, {
			local Int is cIdx: res:indexOf(search: ':', default: -1);
			if({ cIdx > 0 }, {
				local String is cand: res:substring(start: 0, end: cIdx);
				if({ cand == 'Array' || cand == 'Map' || cand == 'List' || clsQNameMap:has(key: cand) }, {
					res: cand;
				});
			});
		});
		return res;
	}

	Function of String is fullClassKey(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		local String is q: cls:qualifiedName();
		if({ ns != '' }, { return "{{ns}}:{{q}}"; });
		return q;
	}

	Function of String is irStructNameForClass(ClassInfo is cls){
		local String is q: cls:qualifiedName();
		if({ collidingNames:has(key: q) }, {
			local String is ns: cls:namespaceJoined();
			if({ ns != '' }, {
				return ("{{ns}}:{{q}}"):replaceAll(search: ':', replacement: '_');
			});
		});
		return q:replaceAll(search: ':', replacement: '_');
	}

	Function of String is cStructName(String is qname){
		if({ fullToIrName:has(key: qname) }, {
			return fullToIrName:get(key: qname, default: '');
		});
		if({ collidingNames:has(key: qname) || !clsMap:has(key: qname) }, {
			local String is resolved: :resolveCollidingInScope(scopeCls: currentClassInfo, bareName: qname);
			if({ resolved != '' }, { return resolved; });
		});
		return qname:replaceAll(search: ':', replacement: '_');
	}

	local Function of [ClassInfo] is filterEmittableClasses([ClassInfo] is allClasses){
		times(count: allClasses:length(), worker: local Function(Int is tni){
			local ClassInfo is tnCls: allClasses:get(index: tni);
			if({ tnCls:typeParams:length() > 0 }, { templateNames:set(key: tnCls:name, value: true); });
		});
		scanBareTemplateUse(classes: allClasses);
		local Map of String to Boolean is instantiatedBases: Map();
		local Array of String is sbKeys: specBaseMap:keys();
		times(count: sbKeys:length(), worker: local Function(Int is sbi){
			instantiatedBases:set(key: specBaseMap:get(key: sbKeys:get(index: sbi, default: ''), default: ''), value: true);
		});
		local [ClassInfo] is emittableClasses: [];
		local Int is eci: 0;
		while({ eci < allClasses:length() }, {
			local ClassInfo is ec: allClasses:get(index: eci);
			local Boolean is isDeadTemplate: ec:typeParams:length() > 0 && ec:name != 'Array'
				&& ec:name != 'Map' && ec:name != 'List'
				&& instantiatedBases:has(key: ec:name) && !bareTemplateUsed:has(key: ec:name);
			if({ !isDeadTemplate }, { emittableClasses:push(item: ec); });
			eci++;
		});
		return emittableClasses;
	}

	local Function is registerClassTablesAndVtables([ClassInfo] is allClasses){
		collidingNames: Map();
		fullToIrName: Map();
		currentImportMap: Map();
		currentImportMapFor: '';
		local Map of String to Int is qnameCounts: Map();
		local Int is ci0: 0;
		while({ ci0 < allClasses:length() }, {
			local ClassInfo is cc0: allClasses:get(index: ci0);
			if({ !bindings:isSysinternal(cls: cc0) }, {
				local String is cq: cc0:qualifiedName();
				local Int is prevCnt: qnameCounts:get(key: cq, default: 0);
				qnameCounts:set(key: cq, value: prevCnt + 1);
				if({ prevCnt >= 1 }, { collidingNames:set(key: cq, value: true); });
			});
			ci0++;
		});
		local Map of String to ClassInfo is newClsMap: Map();
		local Map of String to String is newClsQNameMap: Map();
		local Map of String to String is newStructToQName: Map();
		local Int is ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is c0: allClasses:get(index: ci);
			local String is fkey0: fullClassKey(cls: c0);
			local String is ir0: irStructNameForClass(cls: c0);
			fullToIrName:set(key: fkey0, value: ir0);
			local String is ns0: c0:namespaceJoined();
			if({ ns0 != '' && c0:outerName == '' }, {
				local Array of String is nsArr: nsToClasses:get(key: ns0, default: Array());
				nsArr:add(item: c0:name);
				nsToClasses:set(key: ns0, value: nsArr);
			});
			newClsMap:set(key: fkey0, value: c0);
			newClsMap:set(key: ir0, value: c0);
			newClsQNameMap:set(key: fkey0, value: fkey0);
			newClsQNameMap:set(key: ir0, value: fkey0);
			newStructToQName:set(key: ir0, value: fkey0);
			if({ !collidingNames:has(key: c0:qualifiedName()) }, {
				newClsMap:set(key: c0:qualifiedName(), value: c0);
				newClsQNameMap:set(key: c0:qualifiedName(), value: c0:qualifiedName());
				if({ c0:outerName == '' }, {
					newClsMap:set(key: c0:name, value: c0);
					newClsQNameMap:set(key: c0:name, value: c0:qualifiedName());
				});
			});
			ci++;
		});
		clsMap: newClsMap;
		clsQNameMap: newClsQNameMap;
		structToQName: newStructToQName;
		methodParamPtrMask: Map();
		methodRetIsPtr: Map();
		methodRetTypes: Map();
		methodParams: Map();
		methodOwnerCls: Map();
		heldFields: Map();
		heldFieldTypes: Map();
		lazyFields: Map();
		heldMethods: Map();
		globalVtableNames: Array(['toString', 'SpecErrorHandler']);
		globalVtableMap: Map();
		globalVtableMap:set(key: 'toString', value: 0);
		globalVtableMap:set(key: 'SpecErrorHandler', value: 1);

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is vc: allClasses:get(index: ci);
			local Map of String to Int is vmCounts: Map();
			times(count: vc:members:length(), worker: local Function(Int is vmi){
				local Member is vm: vc:members:get(index: vmi);
				if({ vm:kind == MemberKind:METHOD }, {
					local Int is vOv: vmCounts:get(key: vm:name, default: 0);
					vmCounts:set(key: vm:name, value: vOv + 1);
					local Boolean is isVtableCandidate: vm:name != 'init' && vm:name != 'destroy'
						&& !vm:hasModifier(kw: Keyword:HELD)
						&& (vm:hasModifier(kw: Keyword:REPLACE) || vm:hasModifier(kw: Keyword:MERGE));
					if({ isVtableCandidate }, {
						local String is vk: if({ vOv > 0 }, { "{{vm:name}}_{{vOv + 1}}" }, { vm:name });
						if({ !globalVtableMap:has(key: vk) }, {
							globalVtableMap:set(key: vk, value: globalVtableNames:length());
							globalVtableNames:add(item: vk);
						});
					});
				});
			});
			ci++;
		});
	}

	local Function is registerClassMethodMetadata(ClassInfo is cls, String is sname){
		local Map of String to Int is mCounts: Map();
		times(count: cls:members:length(), worker: local Function(Int is mmi){
			local Member is mm: cls:members:get(index: mmi);
			if({ mm:kind != MemberKind:METHOD }, { return; });
			local Int is ovIdx: mCounts:get(key: mm:name, default: 0);
			mCounts:set(key: mm:name, value: ovIdx + 1);
			local String is mSym: if({ ovIdx > 0 }, { "{{sname}}_{{mm:name}}_{{ovIdx + 1}}" }, { "{{sname}}_{{mm:name}}" });
			local Array of String is maskParts: Array();
			times(count: mm:params:length(), worker: local Function(Int is mpi){
				local Parameter is mp: mm:params:get(index: mpi);
				maskParts:add(item: if({ irTypeFor(specType: mp:paramType:name) == IrType:Ptr }, { '1' }, { '0' }));
			});
			methodParamPtrMask:set(key: mSym, value: maskParts:join(separator: ''));
			methodParams:set(key: mSym, value: mm:params);
			methodOwnerCls:set(key: mSym, value: cls);
			local Boolean is isVarMapInit: mm:params:length() == 1 && mm:params:get(index: 0):isVariadic
				&& (mm:params:get(index: 0):paramType:name == 'Map' || mm:params:get(index: 0):paramType:name:startsWith(prefix: 'Map__'))
				&& stmtsCallMethod(stmts: mm:body, methodName: 'setField');
			if({ isVarMapInit }, { variadicFieldInitFns:set(key: mSym, value: true); });
			local IrType is mRetTy: methodReturnType(mt: mm:memberType);
			methodRetTypes:set(key: mSym, value: mRetTy);
			if({ mRetTy == IrType:Ptr }, { methodRetIsPtr:set(key: mSym, value: true); });
		});
	}

	local Function is registerClassStruct(ClassInfo is cls, Map of String to Boolean is seenStructs){
		local String is sname: irStructNameForClass(cls: cls);
		if({ seenStructs:has(key: sname) }, { return; });
		seenStructs:set(key: sname, value: true);
		local IrStruct is st: IrStruct(name: sname);
		local String is qnName: cls:qualifiedName();
		if({ sname == 'List__Byte' }, { qnName: 'ByteBuf'; });
		if({ sname == 'Array' || specBaseMap:get(key: sname, default: '') == 'Array' }, { qnName: 'Array'; });
		if({ sname == 'Map' || specBaseMap:get(key: sname, default: '') == 'Map' }, { qnName: 'Map'; });
		st:qualifiedName: qnName;
		if({ cls:sourceFile != '' }, {
			local Array of String is srcSegs: cls:sourceFile:split(delimiter: '/');
			if({ srcSegs:length() > 0 }, {
				st:sourceFileBase: srcSegs:get(index: srcSegs:length() - 1, default: '');
			});
		});
		range(start: 0, end: cls:baseClasses:length(), worker: local Function(Int is bni){
			st:baseNames:push(item: cls:baseClasses:get(index: bni));
		});
		st:addField(name: '_type_name', ty: IrType:Ptr);
		st:addField(name: '_vtable', ty: IrType:Ptr);
		local Map of String to Boolean is seenFields: Map();
		addInheritedFields(st: st, cls: cls, clsMap: clsMap, seenFields: seenFields);
		local Boolean is hasArcField: false;
		range(start: 2, end: st:fieldTypes:length(), worker: local Function(Int is dfi){
			if({ st:fieldIsArc:get(index: dfi) || st:fieldNames:get(index: dfi):startsWith(prefix: '_arc_') }, {
				hasArcField: true;
			});
		});
		local Array of String is destroyChain: Array();
		local Map of String to Boolean is dVis: Map();
		collectDestroyChain(cls: cls, clsMap: clsMap, visited: dVis, outFns: destroyChain);
		local Array of String is visitChain: Array();
		local Map of String to Boolean is vVis: Map();
		collectVisitChain(cls: cls, clsMap: clsMap, visited: vVis, outFns: visitChain);
		if({ hasArcField || destroyChain:length() > 0 || visitChain:length() > 0 }, {
			st:destroyFn: "{{sname}}__destroy";
		});
		if({ hasArcField || visitChain:length() > 0 }, {
			st:visitFn: "{{sname}}__visit";
		});
		registerClassMethodMetadata(cls: cls, sname: sname);
		buildVtable(st: st, cls: cls, clsMap: clsMap);
		registerClassMetaAndHeld(st: st, cls: cls, sname: sname);
		mod:addStruct(s: st);
	}

	local Function is emitClassMembersAndHelpers(
		ClassInfo is cls,
		String is entryClass,
		Map of String to Boolean is reachableClassMethods,
		Map of String to Boolean is seenFns
	){
		local Boolean is isSysCls: bindings:isSysinternal(cls: cls);
		isUnmanagedClass: isSysCls;
		local String is sname: irStructNameForClass(cls: cls);
		currentClass: sname;
		currentClassInfo: cls;
		currentSourceFile: cls:sourceFile;
		curClassTypeParams: Map();
		times(count: cls:typeParams:length(), worker: local Function(Int is tpi){
			curClassTypeParams:set(key: cls:typeParams:get(index: tpi), value: true);
		});
		local Int is ehCount: 0;
		local Boolean is ehKinded: false;
		times(count: cls:members:length(), worker: local Function(Int is ehScan){
			local Member is em: cls:members:get(index: ehScan);
			if({ em:kind == MemberKind:METHOD && em:name == 'SpecErrorHandler' && !em:hasModifier(kw: Keyword:HELD) }, {
				ehCount: ehCount + 1;
				if({ em:params:length() == 1 }, {
					local String is en: em:params:get(index: 0):paramType:name;
					if({ en:startsWith(prefix: 'SpecError__') || en:startsWith(prefix: 'SpecError:') || en:startsWith(prefix: 'SpecError of ') }, {
						ehKinded: true;
					});
				});
			});
		});
		local Boolean is ehDispatch: ehKinded || ehCount > 1;
		local Map of String to Int is mCounts2: Map();
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) }, {
				local String is ensureFn: "{{sname}}_{{m:name}}__ensure";
				if({ !seenFns:has(key: ensureFn) }, {
					seenFns:set(key: ensureFn, value: true);
					buildHeldEnsure(sname: sname, m: m);
				});
			});
			if({ m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) && m:hasInit && isLazyCallExpr(expr: m:initExpr) }, {
				local String is lazyFn: "{{sname}}_{{m:name}}__lazy_init";
				if({ !seenFns:has(key: lazyFn) }, {
					seenFns:set(key: lazyFn, value: true);
					buildLazyFieldEnsure(cls: cls, sname: sname, m: m);
				});
			});
			if({ m:kind == MemberKind:METHOD }, {
				local Int is ovIdx: mCounts2:get(key: m:name, default: 0);
				mCounts2:set(key: m:name, value: ovIdx + 1);
				local String is fnName: if({ ovIdx > 0 }, { "{{sname}}_{{m:name}}_{{ovIdx + 1}}" }, { "{{sname}}_{{m:name}}" });
				if({ m:name == 'SpecErrorHandler' && ehDispatch }, { fnName: "{{sname}}_{{m:name}}_{{ovIdx + 1}}"; });
				local String is vkeyChk: if({ ovIdx > 0 }, { "{{m:name}}_{{ovIdx + 1}}" }, { m:name });
				local Boolean is isSpecialMethod: m:name == 'init' || m:name == 'destroy' || m:name == 'visitArc'
					|| m:name == 'toString' || m:name == 'SpecErrorHandler' || m:name == 'resolveHeld';
				local Boolean is isKeepMethod: entryClass == '' || isAlwaysKeepReachClass(sname: sname, isSysCls: isSysCls)
					|| isSpecialMethod || globalVtableMap:has(key: vkeyChk) || reachableClassMethods:has(key: "{{sname}}:{{m:name}}");
				if({ isKeepMethod && (!isSysCls || m:body:length() > 0) && !seenFns:has(key: fnName) }, {
					seenFns:set(key: fnName, value: true);
					buildMethod(cls: cls, m: m, fnName: fnName);
				});
			});
		});
		if({ ehDispatch }, { buildSpecErrorHandlerDispatcher(cls: cls, sname: sname); });
		if({ !isSysCls }, {
			local String is initFnName: "{{sname}}_init";
			if({ !seenFns:has(key: initFnName) }, {
				seenFns:set(key: initFnName, value: true);
				buildDefaultInit(cls: cls, sname: sname, initFn: initFnName);
			});
		});
		local IrStruct is st2: mod:findStruct(name: sname);
		if({ st2:destroyFn != 'null' && !seenFns:has(key: st2:destroyFn) }, {
			seenFns:set(key: st2:destroyFn, value: true);
			buildDestroyHelper(st: st2, cls: cls, sname: sname, destroyFn: st2:destroyFn);
		});
		if({ st2:visitFn != 'null' && !seenFns:has(key: st2:visitFn) }, {
			seenFns:set(key: st2:visitFn, value: true);
			buildVisitHelper(st: st2, cls: cls, sname: sname, visitFn: st2:visitFn);
			mod:addVisitEntry(destroyFn: st2:destroyFn, visitFn: st2:visitFn);
		});
		if({ st2:constructFn != 'null' && !seenFns:has(key: st2:constructFn) }, {
			seenFns:set(key: st2:constructFn, value: true);
			buildConstructHelper(cls: cls, sname: sname, ctorFn: st2:constructFn);
		});
	}

	Function of IrModule is buildProgram(ProgramNode is program, String is entryClass){
		if({ callLowerers:length() == 0 }, {
			callLowerers: CallLowererRegistry():loadAll();
		});
		mod: IrModule();
		mod:entryFunction: entryClass;

		sysinternalClasses: Map();
		local [ClassInfo] is allClasses: [];
		times(count: program:classes:length(), worker: local Function(Int is pci){
			local ClassInfo is pc0: program:classes:get(index: pci);
			if({ bindings:isSysinternal(cls: pc0) && !hasMethodBodies(cls: pc0) }, {
				sysinternalClasses:set(key: pc0:name, value: pc0);
			});
			if({ !isStdlibClass(cls: pc0) }, {
				collectAllClasses(cls: pc0, out: allClasses);
			});
		});
		local GenericSpecializer is specializer: GenericSpecializer();
		specializer:specialize(program: program, allClasses: allClasses);
		specBaseMap: specializer:specBaseMap;
		specClassArgsMap: specializer:specClassArgsMap;
		bareTemplateUsed: specializer:bareTemplateUsed;

		allClasses: filterEmittableClasses(allClasses: allClasses);
		registerClassTablesAndVtables(allClasses: allClasses);

		local Map of String to Boolean is seenStructs: Map();
		local Int is ci: 0;
		while({ ci < allClasses:length() }, {
			registerClassStruct(cls: allClasses:get(index: ci), seenStructs: seenStructs);
			ci++;
		});

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: irStructNameForClass(cls: cls);
			local Map of String to Boolean is hvis: Map();
			hvis:set(key: cls:qualifiedName(), value: true);
			inheritHeldFromAncestors(cls: cls, cur: cls, sname: sname, clsMap: clsMap, hvis: hvis);
			ci++;
		});

		computeCanUnwind(allClasses: allClasses);
		local Map of String to Boolean is reachableClassMethods: computeReachableMethods(allClasses: allClasses, clsMap: clsMap);
		local Map of String to Boolean is seenFns: Map();
		ci: 0;
		while({ ci < allClasses:length() }, {
			emitClassMembersAndHelpers(
				cls: allClasses:get(index: ci),
				entryClass: entryClass,
				reachableClassMethods: reachableClassMethods,
				seenFns: seenFns
			);
			ci++;
		});
		isUnmanagedClass: false;
		currentClass: '';
		currentClassInfo: ClassInfo(name: '', baseClass: '', members: []);
		currentMethod: '';
		currentSourceFile: '';
		currentLine: 0;

		times(count: pendingUnitVariants:length(), worker: local Function(Int is uvi){
			buildUnitVariantSingleton(varStruct: pendingUnitVariants:get(index: uvi));
		});

		local Int is rsti: 0;
		while({ rsti < mod:structs:length() }, {
			local IrStruct is rstM: mod:structs:get(index: rsti);
			local Int is rmi: 0;
			while({ rmi < rstM:metaMethodFns:length() }, {
				local String is rfn: rstM:metaMethodFns:get(index: rmi);
				if({ rfn != 'null' && !seenFns:has(key: rfn) }, {
					rstM:metaMethodFns:set(index: rmi, item: 'null');
				});
				rmi++;
			});
			rsti++;
		});

		buildHeldResolvers();
		buildRttiHelpers(allClasses: allClasses);
		if({ entryClass != '' }, { buildMainEntry(entryClass: entryClass); });
		return mod;
	}

	Function is emitPoolEnter(){
		if({ isUnmanagedClass }, {
			curPoolMark: '';
			return;
		});
		local String is mark: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: mark, hasDst: true, retType: IrType:I64, callee: 'spec_pool_frame', argTypes: [], args: []));
		curPoolMark: mark;
	}

	Function is emitPoolExit(){
		if({ curPoolMark != '' }, {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [curPoolMark]));
		});
	}

	Function is emitClaimPool(String is val){
		if({ !isUnmanagedClass && val != '' && val != 'null' }, {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Ptr, callee: 'spec_claim_pool', argTypes: [IrType:Ptr], args: [val]));
		});
	}

	## Frame prologue for defer-ful frames: scan the body for Defer facility
	## usage and, if found, open this frame's cleanup barrier. Defer-less
	## frames (and the Defer classes' own frames) emit nothing.
	Function is emitDeferFrameEnter([Statement] is bodyStmts){
		curFnUsesDefer: false;
		curFnDeferExitRan: false;
		if({ :frameDeferExcluded() }, { return; });
		if({ !:bodyUsesDeferInStmts(stmts: bodyStmts) }, { return; });
		curFnUsesDefer: true;
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Cleanup_frameEnter', argTypes: [IrType:Ptr], args: ['null']));
	}

	## Runs this frame's deferred cleanups down to its barrier. Called once
	## per exit path: on the unwind path it runs BEFORE the handler walk and
	## sets curFnDeferExitRan so the later teardown emission skips it.
	Function is emitDeferFrameExit(){
		if({ !curFnUsesDefer || curFnDeferExitRan }, { return; });
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Cleanup_frameExit', argTypes: [IrType:Ptr], args: ['null']));
	}

	Function of String is destroyFnFor(String is structName){
		local IrStruct is st: mod:findStruct(name: structName);
		if({ st:name != '' && st:destroyFn != 'null' }, {
			return '@' . st:destroyFn;
		});
		return 'null';
	}

	Function of Type is methodReturnTypeNode(Type is mt){
		if({ mt:name == 'Function' }, {
			if({ mt:params:length() > 0 }, {
				return mt:params:get(index: 0);
			});
			return Type(name: 'Void');
		});
		return mt;
	}

	Function of String is methodReturnSpecType(Type is mt){
		return :methodReturnTypeNode(mt: mt):name;
	}

	Function of IrType is methodReturnType(Type is mt){
		if({ mt:name == 'Function' }, {
			if({ mt:params:length() > 0 }, {
				local Type is rt: mt:params:get(index: 0);
				return :irTypeFor(specType: rt:name);
			});
			return IrType:Void;
		});
		return :irTypeFor(specType: mt:name);
	}

	local Function of Boolean is isExprArcManaged(Expression is expr){
		local Boolean is res: false;
		match(on: expr, when: [
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is _a){
				res: :isExprArcManaged(expr: inner);
			},
			else: {
				res: :isArcTypeSem(st: expr:getSemType());
			}
		]);
		return res;
	}

	Function is emitStoreAnyFieldArc(
		String is objPtr, String is sname, IrStruct is st, String is fieldName, String is fPtr, String is newVal, Expression is valExpr
	){
		local Int is arcIdx: st:fieldIndex(name: '_arc_' . fieldName);
		if({ arcIdx < 0 }, { return; });
		local Boolean is newIsArc: :isExprArcManaged(expr: valExpr) && newVal != '' && newVal != 'null';
		if({ newIsArc }, {
			:emit(inst: IrInst:Retain(val: newVal));
		});
		local String is tagPtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: tagPtr, objPtr: objPtr, structName: sname, fieldIndex: arcIdx));
		local String is oldTag: :nextTmp();
		:emit(inst: IrInst:Load(dst: oldTag, slot: tagPtr, ty: IrType:I1));
		local String is relLbl: :nextLabel(prefix: 'any_old_rel');
		local String is doneLbl: :nextLabel(prefix: 'any_old_done');
		:terminate(inst: IrInst:CondBr(cond: oldTag, thenLabel: relLbl, elseLabel: doneLbl));
		local IrBlock is relBlk: curFn:addBlock(label: relLbl);
		:switchBlock(blk: relBlk);
		local String is oldVal: :nextTmp();
		:emit(inst: IrInst:Load(dst: oldVal, slot: fPtr, ty: IrType:Ptr));
		if({ curPoolMark != '' }, {
			:emitClaimPool(val: oldVal);
		}, {
			:emit(inst: IrInst:Release(val: oldVal));
		});
		:terminate(inst: IrInst:Br(target: doneLbl));
		local IrBlock is doneBlk: curFn:addBlock(label: doneLbl);
		:switchBlock(blk: doneBlk);
		local String is tagConst: :nextTmp();
		:emit(inst: IrInst:ConstBool(dst: tagConst, value: newIsArc));
		:emit(inst: IrInst:Store(slot: tagPtr, val: tagConst, ty: IrType:I1));
	}

	Function of String is emitLoadField(String is objPtr, String is sname, IrStruct is st, Int is fidx, String is fieldName){
		local IrType is fty: st:fieldTypes:get(index: fidx);
		local Int is stateIdx: st:fieldIndex(name: '_lazy_state_' . fieldName);
		if({ stateIdx >= 0 && lazyFields:has(key: "{{sname}}:{{fieldName}}") }, {
			local String is ownerSname: lazyFields:get(key: "{{sname}}:{{fieldName}}", default: sname);
			local String is statePtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: statePtr, objPtr: objPtr, structName: sname, fieldIndex: stateIdx));
			local String is stateAddr: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: stateAddr, val: statePtr, fromType: IrType:Ptr, toType: IrType:I64));
			local String is stVal: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: stVal, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]));
			local String is twoV: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			local String is isReady: :nextTmp();
			:emit(inst: IrInst:Cmp(dst: isReady, op: '==', lhs: stVal, rhs: twoV, ty: IrType:I64));

			local String is _rtmp: :nextTmp();
			local String is resSlot: "%lazy_fld_{{tmpCounter}}";
			:emit(inst: IrInst:Alloca(slot: resSlot, ty: fty));
			local String is fastLbl: :nextLabel(prefix: 'lazy_fast');
			local String is slowLbl: :nextLabel(prefix: 'lazy_slow');
			local String is endLbl: :nextLabel(prefix: 'lazy_end');
			:terminate(inst: IrInst:CondBr(cond: isReady, thenLabel: fastLbl, elseLabel: slowLbl));

			local IrBlock is fastBlk: curFn:addBlock(label: fastLbl);
			:switchBlock(blk: fastBlk);
			local String is fptr: :nextTmp();
			local String is fval: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: fptr, objPtr: objPtr, structName: sname, fieldIndex: fidx));
			:emit(inst: IrInst:Load(dst: fval, slot: fptr, ty: fty));
			:emit(inst: IrInst:Store(slot: resSlot, val: fval, ty: fty));
			:terminate(inst: IrInst:Br(target: endLbl));

			local IrBlock is slowBlk: curFn:addBlock(label: slowLbl);
			:switchBlock(blk: slowBlk);
			local String is sval: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: sval, hasDst: true, retType: fty, callee: "{{ownerSname}}_{{fieldName}}__lazy_init", argTypes: [IrType:Ptr], args: [objPtr]));
			:emit(inst: IrInst:Store(slot: resSlot, val: sval, ty: fty));
			:terminate(inst: IrInst:Br(target: endLbl));

			local IrBlock is endBlk: curFn:addBlock(label: endLbl);
			:switchBlock(blk: endBlk);
			local String is finalVal: :nextTmp();
			:emit(inst: IrInst:Load(dst: finalVal, slot: resSlot, ty: fty));
			return finalVal;
		});
		local String is ptr: :nextTmp();
		local String is dst: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: ptr, objPtr: objPtr, structName: sname, fieldIndex: fidx));
		:emit(inst: IrInst:Load(dst: dst, slot: ptr, ty: fty));
		return dst;
	}

	Function of String is emitLoadLocal(String is name, IrType is ty){
		if({ lazyLocalStateSlots:has(key: name) }, {
			local String is stateSlot: lazyLocalStateSlots:get(key: name, default: '');
			local Expression is lazyExpr: lazyLocalExprs:get(key: name, default: Expression:Unknown);
			local String is curSt: :nextTmp();
			:emit(inst: IrInst:Load(dst: curSt, slot: stateSlot, ty: IrType:I64));
			local String is twoV: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			local String is isDone: :nextTmp();
			:emit(inst: IrInst:Cmp(dst: isDone, op: '==', lhs: curSt, rhs: twoV, ty: IrType:I64));

			local String is initLbl: :nextLabel(prefix: 'lazy_loc_init');
			local String is doneLbl: :nextLabel(prefix: 'lazy_loc_done');
			:terminate(inst: IrInst:CondBr(cond: isDone, thenLabel: doneLbl, elseLabel: initLbl));

			local IrBlock is initBlk: curFn:addBlock(label: initLbl);
			:switchBlock(blk: initBlk);
			lazyLocalStateSlots:remove(key: name);
			local Boolean is isArc: localIsArc:get(key: name, default: false);
			local String is specT: localSpecTypes:get(key: name, default: '');
			local String is prevMapK: expectedMapKeyType;
			local String is prevMapV: expectedMapValType;
			:setMapHintsFromTypeStr(t: specT);
			local String is initVal: :lowerLazyBodyVal(blkExpr: lazyExpr, expectedTy: ty);
			expectedMapKeyType: prevMapK;
			expectedMapValType: prevMapV;
			if({ initVal == '' }, {
				if({ ty == IrType:Ptr }, {
					addError(msg: "Lazy local initializer for '{{name}}' lowered to empty value.");
				});
				initVal: :emitDefaultVal(ty: ty);
			});
			:emitStoreLocal(name: name, val: initVal, ty: ty, isArc: isArc);
			:emit(inst: IrInst:Store(slot: stateSlot, val: twoV, ty: IrType:I64));
			lazyLocalStateSlots:set(key: name, value: stateSlot);
			:terminate(inst: IrInst:Br(target: doneLbl));

			local IrBlock is doneBlk: curFn:addBlock(label: doneLbl);
			:switchBlock(blk: doneBlk);
		});
		local String is slot: localSlots:get(key: name, default: '');
		if({ boxedLocals:has(key: name) }, {
			local String is boxPtr: :nextTmp();
			:emit(inst: IrInst:Load(dst: boxPtr, slot: slot, ty: IrType:Ptr));
			local String is raw: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: raw, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_box_get', argTypes: [IrType:Ptr], args: [boxPtr]));
			if({ ty == IrType:Ptr }, { return raw; });
			local String is dst: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: dst, val: raw, fromType: IrType:Ptr, toType: ty));
			return dst;
		});
		local String is dst: :nextTmp();
		:emit(inst: IrInst:Load(dst: dst, slot: slot, ty: ty));
		return dst;
	}

	Function is emitStoreLocal(String is name, String is val, IrType is ty, Boolean is isArc){
		if({ lazyLocalStateSlots:has(key: name) }, {
			local String is stSlot: lazyLocalStateSlots:get(key: name, default: '');
			local String is twoV: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			:emit(inst: IrInst:Store(slot: stSlot, val: twoV, ty: IrType:I64));
		});
		local String is slot: localSlots:get(key: name, default: '');
		if({ boxedLocals:has(key: name) }, {
			local String is boxPtr: :nextTmp();
			:emit(inst: IrInst:Load(dst: boxPtr, slot: slot, ty: IrType:Ptr));
			local String is vPtr: val;
			if({ ty != IrType:Ptr }, {
				vPtr: :nextTmp();
				:emit(inst: IrInst:IrCast(dst: vPtr, val: val, fromType: ty, toType: IrType:Ptr));
			});
			emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_box_set',
				argTypes: [IrType:Ptr, IrType:Ptr], args: [boxPtr, vPtr]
			));
			return;
		});
		if({ isArc && ty == IrType:Ptr && curPoolMark != '' && val != '' && val != 'null' }, {
			:emit(inst: IrInst:Retain(val: val));
			:emitClaimPool(val: val);
		});
		:emit(inst: IrInst:Store(slot: slot, val: val, ty: ty));
	}

	Function of String is emitNewBox(String is initVal, IrType is ty, Boolean is isArc){
		if({ isArc && initVal != '' && initVal != 'null' }, {
			:emit(inst: IrInst:Retain(val: initVal));
		});
		local String is valI64: initVal;
		if({ ty == IrType:F64 }, {
			local String is pTmp: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: pTmp, val: initVal, fromType: IrType:F64, toType: IrType:Ptr));
			valI64: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: valI64, val: pTmp, fromType: IrType:Ptr, toType: IrType:I64));
		}, {
			if({ ty != IrType:I64 }, {
				valI64: :nextTmp();
				:emit(inst: IrInst:IrCast(dst: valI64, val: initVal, fromType: ty, toType: IrType:I64));
			});
		});
		local String is arcConst: :nextTmp();
		:emit(inst: IrInst:ConstBool(dst: arcConst, value: isArc));
		local String is boxPtr: :nextTmp();
		emit(inst: IrInst:IrCall(
			dst: boxPtr, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_box_new',
			argTypes: [IrType:I64, IrType:I1], args: [valI64, arcConst]
		));
		:emitClaimPool(val: boxPtr);
		return boxPtr;
	}

	Function of String is emitDefaultVal(IrType is ty){
		local String is tmp: :nextTmp();
		if({ ty == IrType:I64 }, {
			:emit(inst: IrInst:ConstInt(dst: tmp, value: 0));
			return tmp;
		});
		if({ ty == IrType:I8 || ty == IrType:I16 || ty == IrType:I32 || ty == IrType:I128 }, {
			:emit(inst: IrInst:ConstIntTy(dst: tmp, value: 0, ty: ty));
			return tmp;
		});
		if({ ty == IrType:F64 }, {
			:emit(inst: IrInst:ConstFloat(dst: tmp, text: '0.0'));
			return tmp;
		});
		if({ ty == IrType:F32 }, {
			:emit(inst: IrInst:ConstFloat32(dst: tmp, text: '0.0'));
			return tmp;
		});
		if({ ty == IrType:I1 }, {
			:emit(inst: IrInst:ConstBool(dst: tmp, value: false));
			return tmp;
		});
		return 'null';
	}

	Function of Boolean is isStdlibClass(ClassInfo is cls){
		return IrReachabilityAnalyzer(b: :):isStdlibClass(cls: cls);
	}

	Function of String is resolveCollidingInScope(ClassInfo is scopeCls, String is bareName, Boolean is excludeSelf: false){
		return IrReachabilityAnalyzer(b: :):resolveCollidingInScope(scopeCls: scopeCls, bareName: bareName, excludeSelf: excludeSelf);
	}

	Function of ClassInfo is resolveBaseClass(ClassInfo is cls, String is bname, Map of String to ClassInfo is clsMap){
		return IrReachabilityAnalyzer(b: :):resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
	}

	Function is addInheritedFields(IrStruct is st, ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is seenFields){
		IrReachabilityAnalyzer(b: :):addInheritedFields(st: st, cls: cls, clsMap: clsMap, seenFields: seenFields);
	}

	Function is buildVtable(IrStruct is st, ClassInfo is cls, Map of String to ClassInfo is clsMap){
		IrReachabilityAnalyzer(b: :):buildVtable(st: st, cls: cls, clsMap: clsMap);
	}

	Function of Boolean is isAlwaysKeepReachClass(String is sname, Boolean is isSysCls){
		return IrReachabilityAnalyzer(b: :):isAlwaysKeepReachClass(sname: sname, isSysCls: isSysCls);
	}

	Function of Map of String to Boolean is computeReachableMethods([ClassInfo] is allClasses, Map of String to ClassInfo is clsMap){
		return IrReachabilityAnalyzer(b: :):computeReachableMethods(allClasses: allClasses, clsMap: clsMap);
	}

	Function is collectAllClasses(ClassInfo is cls, [ClassInfo] is out){
		IrReachabilityAnalyzer(b: :):collectAllClasses(cls: cls, out: out);
	}

	Function is scanBareTemplateUse([ClassInfo] is classes){
		IrReachabilityAnalyzer(b: :):scanBareTemplateUse(classes: classes);
	}

	Function is inheritHeldFromAncestors(
		ClassInfo is cls, ClassInfo is cur, String is sname, Map of String to ClassInfo is clsMap, Map of String to Boolean is hvis
	){
		IrClassHelperBuilder(b: :):inheritHeldFromAncestors(cls: cls, cur: cur, sname: sname, clsMap: clsMap, hvis: hvis);
	}

	Function is collectDestroyChain(ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is visited, Array of String is outFns){
		IrClassHelperBuilder(b: :):collectDestroyChain(cls: cls, clsMap: clsMap, visited: visited, outFns: outFns);
	}

	Function is buildDestroyHelper(IrStruct is st, ClassInfo is cls, String is sname, String is destroyFn){
		IrClassHelperBuilder(b: :):buildDestroyHelper(st: st, cls: cls, sname: sname, destroyFn: destroyFn);
	}

	Function is collectVisitChain(ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is visited, Array of String is outFns){
		IrClassHelperBuilder(b: :):collectVisitChain(cls: cls, clsMap: clsMap, visited: visited, outFns: outFns);
	}

	Function is buildVisitHelper(IrStruct is st, ClassInfo is cls, String is sname, String is visitFn){
		IrClassHelperBuilder(b: :):buildVisitHelper(st: st, cls: cls, sname: sname, visitFn: visitFn);
	}

	Function is buildSpecErrorHandlerDispatcher(ClassInfo is cls, String is sname){
		IrClassHelperBuilder(b: :):buildSpecErrorHandlerDispatcher(cls: cls, sname: sname);
	}

	Function is buildMainEntry(String is entryClass){
		IrClassHelperBuilder(b: :):buildMainEntry(entryClass: entryClass);
	}

	Function is collectAncestors(ClassInfo is cls, Map of String to Boolean is seen, Array of String is out){
		IrClassHelperBuilder(b: :):collectAncestors(cls: cls, seen: seen, out: out);
	}

	Function is buildRttiHelpers([ClassInfo] is allClasses){
		IrClassHelperBuilder(b: :):buildRttiHelpers(allClasses: allClasses);
	}

	Function is emitFieldDefaults(ClassInfo is cls, Map of String to Boolean is seen){
		IrClassHelperBuilder(b: :):emitFieldDefaults(cls: cls, seen: seen);
	}

	Function is registerClassMetaAndHeld(IrStruct is st, ClassInfo is cls, String is sname){
		IrClassHelperBuilder(b: :):registerClassMetaAndHeld(st: st, cls: cls, sname: sname);
	}

	Function is buildConstructHelper(ClassInfo is cls, String is sname, String is ctorFn){
		IrClassHelperBuilder(b: :):buildConstructHelper(cls: cls, sname: sname, ctorFn: ctorFn);
	}

	Function is buildDefaultInit(ClassInfo is cls, String is sname, String is initFn){
		IrClassHelperBuilder(b: :):buildDefaultInit(cls: cls, sname: sname, initFn: initFn);
	}

	Function is buildUnitVariantSingleton(String is varStruct){
		IrClassHelperBuilder(b: :):buildUnitVariantSingleton(varStruct: varStruct);
	}

	Function is buildHeldEnsure(String is sname, Member is m){
		IrHeldAndLazyBuilder(b: :):buildHeldEnsure(sname: sname, m: m);
	}

	Function is buildLazyFieldEnsure(ClassInfo is cls, String is sname, Member is m){
		IrHeldAndLazyBuilder(b: :):buildLazyFieldEnsure(cls: cls, sname: sname, m: m);
	}

	Function of String is findParentMethodImpl(String is clsName, String is methodName, String is suffix){
		return IrHeldAndLazyBuilder(b: :):findParentMethodImpl(clsName: clsName, methodName: methodName, suffix: suffix);
	}

	Function of String is findHeldResolver(String is clsName){
		return IrHeldAndLazyBuilder(b: :):findHeldResolver(clsName: clsName);
	}

	Function is buildHeldResolvers(){
		IrHeldAndLazyBuilder(b: :):buildHeldResolvers();
	}

	Function of Boolean is isLazyCallExpr(Expression is expr){
		return IrHeldAndLazyBuilder(b: :):isLazyCallExpr(expr: expr);
	}

	Function of Expression is getLazyBodyExpr(Expression is expr){
		return IrHeldAndLazyBuilder(b: :):getLazyBodyExpr(expr: expr);
	}

	Function of String is lowerLazyBodyVal(Expression is blkExpr, IrType is expectedTy){
		return IrHeldAndLazyBuilder(b: :):lowerLazyBodyVal(blkExpr: blkExpr, expectedTy: expectedTy);
	}

	Function is emitMarkLazyFieldDone(String is objPtr, String is sname, IrStruct is st, String is fieldName){
		IrHeldAndLazyBuilder(b: :):emitMarkLazyFieldDone(objPtr: objPtr, sname: sname, st: st, fieldName: fieldName);
	}

	Function of Boolean is frameDeferExcluded(){
		return IrStaticAnalysis(b: :):frameDeferExcluded();
	}

	Function of Boolean is bodyUsesDeferInStmts([Statement] is stmts){
		return IrStaticAnalysis(b: :):bodyUsesDeferInStmts(stmts: stmts);
	}

	Function is collectDeclNamesInStmts([Statement] is stmts, Map of String to Boolean is decls){
		IrStaticAnalysis(b: :):collectDeclNamesInStmts(stmts: stmts, decls: decls);
	}

	Function is collectDeclNamesInExpr(Expression is expr, Map of String to Boolean is decls){
		IrStaticAnalysis(b: :):collectDeclNamesInExpr(expr: expr, decls: decls);
	}

	Function is collectAllAnonCapturesInStmts([Statement] is stmts, Map of String to Boolean is decls, Map of String to Boolean is out){
		IrStaticAnalysis(b: :):collectAllAnonCapturesInStmts(stmts: stmts, decls: decls, out: out);
	}

	Function is collectAllAnonCapturesInExpr(Expression is expr, Map of String to Boolean is decls, Map of String to Boolean is out){
		IrStaticAnalysis(b: :):collectAllAnonCapturesInExpr(expr: expr, decls: decls, out: out);
	}

	Function of String is findCustomErrorHandlerCallee(String is clsName){
		return IrStaticAnalysis(b: :):findCustomErrorHandlerCallee(clsName: clsName);
	}

	Function is computeCanUnwind([ClassInfo] is allClasses){
		IrStaticAnalysis(b: :):computeCanUnwind(allClasses: allClasses);
	}

	Function is emitUnwindCurrentFrame(Boolean is recordFrame){
		IrStaticAnalysis(b: :):emitUnwindCurrentFrame(recordFrame: recordFrame);
	}

	Function is emitCheckUnwindAfterCall(String is callee){
		IrStaticAnalysis(b: :):emitCheckUnwindAfterCall(callee: callee);
	}

	Function is emitReleaseOwnedLocals(){
		IrStaticAnalysis(b: :):emitReleaseOwnedLocals();
	}

	Function is collectFreeInStmts(
		[Statement] is stmts, Map of String to Boolean is bound, Map of String to Boolean is outerSlots,
		Map of String to Boolean is seen, Array of String is out
	){
		IrStaticAnalysis(b: :):collectFreeInStmts(stmts: stmts, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
	}

	Function is buildMethod(ClassInfo is cls, Member is m, String is fnName){
		IrStmtLowerer(b: :):buildMethod(cls: cls, m: m, fnName: fnName);
	}

	Function is lowerFnBody([Statement] is stmts, IrType is retTy){
		IrStmtLowerer(b: :):lowerFnBody(stmts: stmts, retTy: retTy);
	}

	Function of Member is resolveInlineLoopMember(CallData is call){
		return IrStaticAnalysis(b: :):resolveInlineLoopMember(call: call);
	}

	Function of String is resolveInlineTargetClass(CallData is call){
		return IrStaticAnalysis(b: :):resolveInlineTargetClass(call: call);
	}

	Function of Map of String to Boolean is computeCapturedParamNames([Parameter] is params, [Statement] is stmts){
		return IrStaticAnalysis(b: :):computeCapturedParamNames(params: params, stmts: stmts);
	}

	Function is lowerStmts([Statement] is stmts){
		IrStmtLowerer(b: :):lowerStmts(stmts: stmts);
	}

	Function is lowerStmt(Statement is stmt){
		IrStmtLowerer(b: :):lowerStmt(stmt: stmt);
	}

	Function is setMapHintsFromTypeStr(String is t){
		IrStmtLowerer(b: :):setMapHintsFromTypeStr(t: t);
	}

	Function of String is emitScalarToString(String is val, IrType is fromTy, String is fromSpec, Boolean is claimPool){
		return IrStmtLowerer(b: :):emitScalarToString(val: val, fromTy: fromTy, fromSpec: fromSpec, claimPool: claimPool);
	}

	Function of String is lowerConcatChainNoClaim(Expression is expr){
		return IrStmtLowerer(b: :):lowerConcatChainNoClaim(expr: expr);
	}

	Function of Int is resolvePathField([String] is segments){
		return IrExprLowerer(b: :):resolvePathField(segments: segments);
	}

	Function of String is structNameForExpr(Expression is expr){
		return IrExprLowerer(b: :):structNameForExpr(expr: expr);
	}

	Function of String is emitConstStrVal(String is value){
		return IrExprLowerer(b: :):emitConstStrVal(value: value);
	}

	Function of String is emitObjectToString(String is objVal, String is specType){
		return IrExprLowerer(b: :):emitObjectToString(objVal: objVal, specType: specType);
	}

	Function of String is lowerExpr(Expression is expr){
		return IrExprLowerer(b: :):lowerExpr(expr: expr);
	}

	Function of String is lowerAnonFn(Type is returnType, [Parameter] is params, [Statement] is body){
		return IrClosureAndCallLowerer(b: :):lowerAnonFn(returnType: returnType, params: params, body: body);
	}

	Function of String is lowerCall(Expression is expr, CallData is call){
		return IrClosureAndCallLowerer(b: :):lowerCall(expr: expr, call: call);
	}

	Function of Boolean is stmtsCallMethod([Statement] is stmts, String is methodName){
		return IrClosureAndCallLowerer(b: :):stmtsCallMethod(stmts: stmts, methodName: methodName);
	}

	Function is lowerCallArgs(String is fnKey, [NamedArg] is callArgs, [IrType] is argTypes, [String] is argVals){
		IrClosureAndCallLowerer(b: :):lowerCallArgs(fnKey: fnKey, callArgs: callArgs, argTypes: argTypes, argVals: argVals);
	}

}
