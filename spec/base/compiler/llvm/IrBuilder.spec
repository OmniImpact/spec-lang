#! Package base:compiler:llvm
#! Lowers a type-checked Spec ProgramNode AST into backend-agnostic Spec IR.

Class is IrBuilder{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	replace [[String]] is using: [
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', MemberKind],
		['base', 'compiler', 'ast', Parameter],
		['base', 'compiler', 'ast', Primitive],
		['base', 'compiler', 'ast', Type],
		['base', 'compiler', 'ast', SemType],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ast', Statement],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'ast', CallData],
		['base', 'compiler', 'ast', NamedArg],
		['base', 'compiler', 'ast', ClassBindings],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', IrType],
		['base', 'compiler', 'ir', IrInst],
		['base', 'compiler', 'ir', IrBlock],
		['base', 'compiler', 'ir', IrFunction],
		['base', 'compiler', 'ir', IrStruct],
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'llvm', CallLowerer],
		['base', 'compiler', 'llvm', CallLowererRegistry],
		['base', 'compiler', 'llvm', GenericSpecializer],
		['base', 'compiler', Error],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'sys', SourceLocation],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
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
		:callLowerers: CallLowererRegistry():loadAll();
	}

	Function is addError(String is msg){
		local Error is err: Error(
			message: msg,
			location: SourceLocation(file: :currentSourceFile, line: :currentLine, col: 0, length: 0)
		);
		err:addTraceAt(className: :currentClass, methodName: :currentMethod, line: :currentLine, col: 0);
		:errors:push(item: err);
	}

	## Choke point: rejects an unbound enclosing type parameter in a map's
	## key or value kind slot instead of silently guessing a storage kind.
	Function is checkConcreteMapKindType(String is specType, String is role){
		if({ specType != '' && :curClassTypeParams:has(key: specType) }, {
			:addError(msg: 'Cannot resolve map ' . role . ' kind for unbound type parameter \'' . specType . '\'.');
		});
	}

	## Resolves the map key storage kind (0 String/Any, 1 Int/Boolean, 2 Float, 3 object)
	## from a [SemType] (specialized Map__K__V, parameterized Map of K to V,
	## or contextual expectedMapKeyType fallback).
	Function of Int is resolveMapKeyKind(SemType is resSem){
		local String is resName: resSem:baseName();
		local String is kName: '';
		if({ :specBaseMap:get(key: resName, default: '') == 'Map' && :specClassArgsMap:has(key: resName) }, {
			local [Type] is emptyTypes: [];
			local [Type] is mArgs: :specClassArgsMap:get(key: resName, default: emptyTypes);
			if({ mArgs:length() >= 1 }, {
				kName: mArgs:get(index: 0):name;
			});
		}, {
			if({ resSem:isMap() && !resSem:mapKeyType():isEmpty() }, {
				kName: resSem:mapKeyType():baseName();
			}, {
				if({ (resName == 'Map' || resName == '') && :expectedMapKeyType != '' }, {
					kName: :expectedMapKeyType;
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
		if({ :specBaseMap:get(key: resName, default: '') == 'Map' && :specClassArgsMap:has(key: resName) }, {
			local [Type] is emptyTypes: [];
			local [Type] is mArgs: :specClassArgsMap:get(key: resName, default: emptyTypes);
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
		if({ (resName == 'Map' || resName == '') && :expectedMapValType != '' }, {
			:checkConcreteMapKindType(specType: :expectedMapValType, role: 'value');
			local SemType is evSem: SemTypes:named(name: :expectedMapValType);
			if({ :isArcTypeSem(st: evSem) || evSem:isAny() }, { return 1; });
		});
		return 0;
	}

	Function of String is nextTmp(){
		:tmpCounter: :tmpCounter + 1;
		return '%t' . (:tmpCounter as String);
	}

	Function of String is nextLabel(String is prefix){
		:lblCounter: :lblCounter + 1;
		return prefix . '_' . (:lblCounter as String);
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
		if({ :isUnmanagedClass || st:isEmpty() }, { return false; });
		return match(on: st, when: [
			SemType:Prim: local Function of Boolean(Primitive is kind){
				return kind == Primitive:STRING || kind == Primitive:FUNCTION;
			},
			SemType:Named: local Function of Boolean([String] is path, [SemType] is params){
				if({ path:length() == 1 && params:length() == 0 && :curClassTypeParams:has(key: path:get(index: 0)) }, {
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
		if({ :isUnmanagedClass || specType == '' || :curClassTypeParams:has(key: specType) }, {
			return false;
		});
		return match(on: Primitive:of(specType), when: [
			[Primitive:VOID, Primitive:ANY, Primitive:INT, Primitive:INT8, Primitive:INT16, Primitive:INT32, Primitive:INT128, Primitive:ISIZE, Primitive:FLOAT, Primitive:FLOAT32, Primitive:BOOLEAN, Primitive:BYTE, Primitive:UINT8, Primitive:UINT16, Primitive:UINT32, Primitive:UINT64, Primitive:UINT128, Primitive:USIZE, Primitive:RUNE, Primitive:RAWPTR]: { false },
			else: { true }
		]);
	}

	## Registers the canonical `%struct.SpecUnion` runtime struct and its ARC destroy/visit
	## helpers once on demand. Preserves the active function/block builder cursor.
	Function is ensureSpecUnionStruct(){
		if({ :mod:findStruct(name: 'SpecUnion'):name != '' }, { return; });
		local IrStruct is uSt: IrStruct:init(name: 'SpecUnion');
		:mod:addStruct(s: uSt);
		uSt:addField(name: '_type_name', ty: IrType:Ptr);
		uSt:addField(name: '_vtable', ty: IrType:Ptr);
		uSt:addField(name: 'tag', ty: IrType:I64);
		uSt:addField(name: 'ival', ty: IrType:I64);
		uSt:addField(name: 'fval', ty: IrType:F64);
		uSt:addField(name: 'obj', ty: IrType:Ptr);
		uSt:fieldIsArc:set(index: 5, item: true);
		uSt:destroyFn: 'SpecUnion__destroy';
		uSt:visitFn: 'SpecUnion__visit';

		local IrFunction is savedFn: :curFn;
		local IrBlock is savedBlk: :curBlk;
		local Boolean is savedTerm: :blkTerminated;
		local Int is savedTmp: :tmpCounter;
		local Int is savedLbl: :lblCounter;
		local String is savedPool: :curPoolMark;

		local ClassInfo is emptyCls: ClassInfo(name: 'SpecUnion', baseClass: '', members: []);
		:buildDestroyHelper(st: uSt, cls: emptyCls, sname: 'SpecUnion', destroyFn: 'SpecUnion__destroy');
		:buildVisitHelper(st: uSt, cls: emptyCls, sname: 'SpecUnion', visitFn: 'SpecUnion__visit');
		:mod:addVisitEntry(destroyFn: 'SpecUnion__destroy', visitFn: 'SpecUnion__visit');

		:curFn: savedFn;
		:curBlk: savedBlk;
		:blkTerminated: savedTerm;
		:tmpCounter: savedTmp;
		:lblCounter: savedLbl;
		:curPoolMark: savedPool;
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
				local IrBlock is setBlk: :curFn:addBlock(label: setLbl);
				:switchBlock(blk: setBlk);
				local String is dstConst: :nextTmp();
				:emit(inst: IrInst:ConstInt(dst: dstConst, value: dstIdx));
				:emit(inst: IrInst:Store(slot: mappedSlot, val: dstConst, ty: IrType:I64));
				:terminate(inst: IrInst:Br(target: nxtLbl));
				local IrBlock is nxtBlk: :curFn:addBlock(label: nxtLbl);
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
		return p == Primitive:BYTE || p == Primitive:UINT8 || p == Primitive:UINT16 || p == Primitive:UINT32 || p == Primitive:UINT64 || p == Primitive:UINT128 || p == Primitive:USIZE || p == Primitive:RUNE;
	}

	## The storage key kind a map instantiation needs for [specType]:
	## 0 String/Any (value-hashed), 1 integer/Boolean (raw bits), 2 Float/Float32,
	## 3 object identity.
	Function of Int is mapKeyKindFor(String is specType){
		return match(on: Primitive:of(specType), when: [
			[Primitive:INT, Primitive:INT8, Primitive:INT16, Primitive:INT32, Primitive:ISIZE, Primitive:BYTE, Primitive:UINT8, Primitive:UINT16, Primitive:UINT32, Primitive:UINT64, Primitive:USIZE, Primitive:RUNE, Primitive:BOOLEAN]: { 1 },
			[Primitive:FLOAT, Primitive:FLOAT32]: { 2 },
			[Primitive:STRING, Primitive:ANY]: { 0 },
			else: { 3 }
		]);
	}

	## Whether [specType] names a Map — the parameterized spelling or a
	## specialized instantiation of the Map floor.
	## The source spelling of a declared type node — parameterized
	## containers spell out ('Map of String to Int'), bare names pass
	## through — so synthesized call artifacts carry the parameter's
	## own types instead of a hardcoded erased shape.
	Function of String is typeSpelling(Type is t){
		if({ t:params:length() == 0 }, { return t:name; });
		if({ t:name == 'Map' && t:params:length() == 2 }, {
			return t:name . ' of ' . :typeSpelling(t: t:params:get(index: 0)) . ' to ' . :typeSpelling(t: t:params:get(index: 1));
		});
		local String is out: t:name;
		times(count: t:params:length(), worker: local Function(Int is i){
			out: out . ' of ' . :typeSpelling(t: t:params:get(index: i));
		});
		return out;
	}

	Function of Boolean is isMapRecvType(String is specType){
		if({ specType == 'Map' || specType:startsWith(prefix: 'Map:') || specType:startsWith(prefix: 'Map of ') }, {
			return true;
		});
		return :specBaseMap:get(key: specType, default: '') == 'Map';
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
		if({ !:blkTerminated }, {
			local Boolean is hoisted: false;
			match(on: inst, when: [
				IrInst:Alloca: local Function(String is slot, IrType is ty){
					if({ :curFn:blocks:length() > 0 }, {
						local IrBlock is entryBlk: :curFn:blocks:get(index: 0);
						if({ :curBlk:label != entryBlk:label }, {
							if({ ty == IrType:Ptr }, {
								entryBlk:prependAt(inst: IrInst:Store(slot: slot, val: 'null', ty: IrType:Ptr), line: :currentLine);
							});
							entryBlk:prependAt(inst: inst, line: :currentLine);
							hoisted: true;
						});
					});
				}
			], default: {});
			if({ !hoisted }, {
				:curBlk:appendAt(inst: inst, line: :currentLine);
			});
		});
	}

	Function is terminate(IrInst is inst){
		if({ !:blkTerminated }, {
			:curBlk:appendAt(inst: inst, line: :currentLine);
			:blkTerminated: true;
		});
	}

	Function is switchBlock(IrBlock is blk){
		:curBlk: blk;
		:blkTerminated: false;
	}

	Function is resetScopes(){
		:scopeVarStack: [];
		:scopeOldSlotStack: [];
		:scopeOldTypeStack: [];
		:scopeOldArcStack: [];
		:scopeOldSpecTypeStack: [];
		:scopeOldBoxedStack: [];
		:scopeOldLazyStateStack: [];
		:scopeOldLazyExprStack: [];
		:scopeMarkStack: [];
		:lazyLocalStateSlots: Map();
		:lazyLocalExprs: Map();
	}

	Function is pushScope(){
		:scopeMarkStack:push(item: :scopeVarStack:length());
	}

	Function is bindLocal(String is name, String is slot, IrType is ty, Boolean is isArc, String is specType, Boolean is isBoxed){
		if({ :scopeMarkStack:length() > 0 }, {
			:scopeVarStack:push(item: name);
			if({ :localSlots:has(key: name) }, {
				:scopeOldSlotStack:push(item: :localSlots:get(key: name, default: ''));
				:scopeOldTypeStack:push(item: :localTypes:get(key: name, default: IrType:I64));
				:scopeOldArcStack:push(item: :localIsArc:get(key: name, default: false));
				:scopeOldSpecTypeStack:push(item: :localSpecTypes:get(key: name, default: ''));
				:scopeOldBoxedStack:push(item: :boxedLocals:has(key: name));
				:scopeOldLazyStateStack:push(item: :lazyLocalStateSlots:get(key: name, default: ''));
				:scopeOldLazyExprStack:push(item: :lazyLocalExprs:get(key: name, default: Expression:Unknown));
			}, {
				:scopeOldSlotStack:push(item: '');
				:scopeOldTypeStack:push(item: IrType:I64);
				:scopeOldArcStack:push(item: false);
				:scopeOldSpecTypeStack:push(item: '');
				:scopeOldBoxedStack:push(item: false);
				:scopeOldLazyStateStack:push(item: '');
				:scopeOldLazyExprStack:push(item: Expression:Unknown);
			});
		});
		:localSlots:set(key: name, value: slot);
		:localTypes:set(key: name, value: ty);
		:localIsArc:set(key: name, value: isArc);
		:localSpecTypes:set(key: name, value: specType);
		if({ :lazyLocalStateSlots:has(key: name) }, {
			:lazyLocalStateSlots:remove(key: name);
			:lazyLocalExprs:remove(key: name);
		});
		if({ isBoxed }, {
			:boxedLocals:set(key: name, value: true);
		}, {
			if({ :boxedLocals:has(key: name) }, {
				:boxedLocals:remove(key: name);
			});
		});
	}

	Function is popScope(){
		if({ :scopeMarkStack:length() == 0 }, { return; });
		local Int is mark: :scopeMarkStack:pop();
		while({ :scopeVarStack:length() > mark }, {
			local String is name: :scopeVarStack:pop();
			local String is oldSlot: :scopeOldSlotStack:pop();
			local IrType is oldTy: :scopeOldTypeStack:pop();
			local Boolean is oldArc: :scopeOldArcStack:pop();
			local String is oldSpec: :scopeOldSpecTypeStack:pop();
			local Boolean is oldBoxed: :scopeOldBoxedStack:pop();
			local String is oldLazyState: :scopeOldLazyStateStack:pop();
			local Expression is oldLazyExpr: :scopeOldLazyExprStack:pop();
			if({ oldSlot == '' }, {
				:localSlots:remove(key: name);
				:localTypes:remove(key: name);
				:localIsArc:remove(key: name);
				:localSpecTypes:remove(key: name);
				if({ :boxedLocals:has(key: name) }, {
					:boxedLocals:remove(key: name);
				});
				if({ :lazyLocalStateSlots:has(key: name) }, {
					:lazyLocalStateSlots:remove(key: name);
					:lazyLocalExprs:remove(key: name);
				});
			}, {
				:localSlots:set(key: name, value: oldSlot);
				:localTypes:set(key: name, value: oldTy);
				:localIsArc:set(key: name, value: oldArc);
				:localSpecTypes:set(key: name, value: oldSpec);
				if({ oldBoxed }, {
					:boxedLocals:set(key: name, value: true);
				}, {
					if({ :boxedLocals:has(key: name) }, {
						:boxedLocals:remove(key: name);
					});
				});
				if({ oldLazyState != '' }, {
					:lazyLocalStateSlots:set(key: name, value: oldLazyState);
					:lazyLocalExprs:set(key: name, value: oldLazyExpr);
				}, {
					if({ :lazyLocalStateSlots:has(key: name) }, {
						:lazyLocalStateSlots:remove(key: name);
						:lazyLocalExprs:remove(key: name);
					});
				});
			});
		});
	}

	local Function of Boolean is isStdlibClass(ClassInfo is cls){
		if({ :bindings:isSysinternal(cls: cls) }, {
			return !:hasMethodBodies(cls: cls);
		});
		local Primitive is cp: Primitive:of(cls:name);
		if({ (cp != Primitive:NONE && cp != Primitive:STRING) || cls:name == 'Object' }, { return true; });
		return false;
	}

	Function of String is baseTypeName(String is t){
		local String is res: t;
		local Int is ofIdx: res:indexOf(search: ' of ', default: -1);
		if({ ofIdx > 0 }, {
			res: res:substring(start: 0, end: ofIdx);
		});
		if({ res:contains(needle: ':') && !:clsQNameMap:has(key: res) }, {
			local Int is cIdx: res:indexOf(search: ':', default: -1);
			if({ cIdx > 0 }, {
				local String is cand: res:substring(start: 0, end: cIdx);
				if({ cand == 'Array' || cand == 'Map' || cand == 'List' || :clsQNameMap:has(key: cand) }, {
					res: cand;
				});
			});
		});
		return res;
	}

	Function of String is fullClassKey(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		local String is q: cls:qualifiedName();
		if({ ns != '' }, { return ns . ':' . q; });
		return q;
	}

	Function of String is irStructNameForClass(ClassInfo is cls){
		local String is q: cls:qualifiedName();
		if({ :collidingNames:has(key: q) }, {
			local String is ns: cls:namespaceJoined();
			if({ ns != '' }, {
				return (ns . ':' . q):replaceAll(search: ':', replacement: '_');
			});
		});
		return q:replaceAll(search: ':', replacement: '_');
	}

	local Function is collectUsingBindingsFor(ClassInfo is cls, Map of String to String is out, Map of String to Boolean is visited: Map:init()){
		local String is clsKey: :fullClassKey(cls: cls);
		if({ visited:has(key: clsKey) }, { return; });
		visited:set(key: clsKey, value: true);
		local Boolean is hasReplaceUsing: false;
		local Int is mi: 0;
		while({ mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == 'using' && m:hasInit }, {
				if({ m:hasModifier(kw: Keyword:REPLACE) }, {
					hasReplaceUsing: true;
				});
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while({ ii < items:length() }, {
							match(on: items:get(index: ii), when: [
								Expression:ArrayLit: local Function([Expression] is segs){
									local String is nsJoined: '';
									local Array of String is bareNames: Array();
									local Array of String is aliasKeys: Array();
									local Array of String is aliasOrigs: Array();
									times(count: segs:length(), worker: local Function(Int is si){
										local Expression is seg: segs:get(index: si);
										match(on: seg, when: [
											Expression:StringLit: local Function(String is s){
												if({ s != '*' }, {
													nsJoined: if({ nsJoined == '' }, { s }, { nsJoined . ':' . s });
												});
											},
											Expression:Ident: local Function(String is s){
												bareNames:add(item: s);
											},
											Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
												match(on: ctarget, when: [
													Expression:Ident: local Function(String is orig){
														if({ orig != '' && calias != '' }, {
															aliasKeys:add(item: calias);
															aliasOrigs:add(item: orig);
														});
													}
												], default: {});
											},
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												if({ seg:usingAsAlias == '' }, {
													bareNames:add(item: className);
												});
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times(count: grpItems:length(), worker: local Function(Int is gi){
													local Expression is gseg: grpItems:get(index: gi);
													match(on: gseg, when: [
														Expression:Ident: local Function(String is gs){
															bareNames:add(item: gs);
														},
														Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
															match(on: ctarget, when: [
																Expression:Ident: local Function(String is orig){
																	if({ orig != '' && calias != '' }, {
																		aliasKeys:add(item: calias);
																		aliasOrigs:add(item: orig);
																	});
																}
															], default: {});
														},
														Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
															if({ gseg:usingAsAlias == '' }, {
																bareNames:add(item: gclassName);
															});
														}
													], default: {});
												});
											}
										], default: {});
									});
									if({ bareNames:length() == 0 && aliasKeys:length() == 0 && nsJoined != '' && :nsToClasses:has(key: nsJoined) }, {
										local Array of String is pkgClasses: :nsToClasses:get(key: nsJoined, default: Array());
										local String is selfNs: cls:namespaceJoined();
										pkgClasses:each(action: local Function(String is pkgClsName){
											if({ !(nsJoined == selfNs && pkgClsName == cls:name) && !out:has(key: pkgClsName) }, {
												out:set(key: pkgClsName, value: nsJoined . ':' . pkgClsName);
											});
										});
									});
									local Int is ai: 0;
									while({ ai < aliasKeys:length() }, {
										local String is ak: aliasKeys:get(index: ai);
										local String is ao: aliasOrigs:get(index: ai);
										local String is aqKey: if({ nsJoined != '' }, { nsJoined . ':' . ao }, { ao });
										if({ !out:has(key: ak) }, {
											out:set(key: ak, value: aqKey);
										});
										ai++;
									});
									local Int is bi: 0;
									while({ bi < bareNames:length() }, {
										local String is bname: bareNames:get(index: bi);
										local String is qKey: if({ nsJoined != '' }, { nsJoined . ':' . bname }, { bname });
										if({ !out:has(key: bname) }, {
											out:set(key: bname, value: qKey);
										});
										bi++;
									});
								}
							], default: {});
							ii++;
						});
					}
				], default: {});
			});
			mi++;
		});
		if({ !hasReplaceUsing }, {
			each(list: cls:baseClasses, action: local Function(String is bname){
				local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: :clsMap);
				if({ :fullClassKey(cls: bcls) != clsKey }, {
					:collectUsingBindingsFor(cls: bcls, out: out, visited: visited);
				});
			});
		});
	}

	local Function of String is directUsingLookupFor(ClassInfo is cls, String is bareName){
		local String is found: '';
		local Int is mi: 0;
		while({ found == '' && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == 'using' && m:hasInit }, {
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while({ found == '' && ii < items:length() }, {
							match(on: items:get(index: ii), when: [
								Expression:ArrayLit: local Function([Expression] is segs){
									local String is nsJoined: '';
									local Boolean is hasName: false;
									times(count: segs:length(), worker: local Function(Int is si){
										match(on: segs:get(index: si), when: [
											Expression:StringLit: local Function(String is s){
												if({ s != '*' }, {
													nsJoined: if({ nsJoined == '' }, { s }, { nsJoined . ':' . s });
												});
											},
											Expression:Ident: local Function(String is s){
												if({ s == bareName }, { hasName: true; });
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times(count: grpItems:length(), worker: local Function(Int is gi){
													match(on: grpItems:get(index: gi), when: [
														Expression:Ident: local Function(String is gs){
															if({ gs == bareName }, { hasName: true; });
														}
													], default: {});
												});
											}
										], default: {});
									});
									if({ hasName && nsJoined != '' }, {
										found: nsJoined . ':' . bareName;
									});
								}
							], default: {});
							ii++;
						});
					}
				], default: {});
			});
			mi++;
		});
		return found;
	}

	local Function of String is resolveCollidingInScope(ClassInfo is scopeCls, String is bareName, Boolean is excludeSelf: false){
		if({ scopeCls:name == '' }, { return ''; });
		if({ !excludeSelf && (scopeCls:qualifiedName() == bareName || scopeCls:name == bareName) }, {
			return :irStructNameForClass(cls: scopeCls);
		});
		local String is scopeKey: :fullClassKey(cls: scopeCls);
		local String is impQ: '';
		if({ excludeSelf }, {
			impQ: :directUsingLookupFor(cls: scopeCls, bareName: bareName);
		}, {
			local Map of String to String is impMap: :currentImportMap;
			if({ scopeKey != :currentImportMapFor }, {
				impMap: Map:init();
				:collectUsingBindingsFor(cls: scopeCls, out: impMap);
				if({ scopeCls:name == :currentClassInfo:name && scopeKey == :fullClassKey(cls: :currentClassInfo) }, {
					:currentImportMap: impMap;
					:currentImportMapFor: scopeKey;
				});
			});
			impQ: impMap:get(key: bareName, default: '');
		});
		if({ impQ != '' && (!excludeSelf || impQ != scopeKey) && :fullToIrName:has(key: impQ) }, {
			return :fullToIrName:get(key: impQ, default: '');
		});
		local String is curNs: scopeCls:namespaceJoined();
		if({ curNs != '' }, {
			local String is sameQ: curNs . ':' . bareName;
			if({ (!excludeSelf || sameQ != scopeKey) && :fullToIrName:has(key: sameQ) }, {
				return :fullToIrName:get(key: sameQ, default: '');
			});
		});
		return '';
	}

	Function of String is cStructName(String is qname){
		if({ :fullToIrName:has(key: qname) }, {
			return :fullToIrName:get(key: qname, default: '');
		});
		if({ :collidingNames:has(key: qname) || !:clsMap:has(key: qname) }, {
			local String is resolved: :resolveCollidingInScope(scopeCls: :currentClassInfo, bareName: qname);
			if({ resolved != '' }, { return resolved; });
		});
		return qname:replaceAll(search: ':', replacement: '_');
	}

	local Function of ClassInfo is resolveBaseClass(ClassInfo is cls, String is bname, Map of String to ClassInfo is clsMap){
		if({ :collidingNames:has(key: bname) }, {
			local String is resolvedIr: :resolveCollidingInScope(scopeCls: cls, bareName: bname, excludeSelf: true);
			if({ resolvedIr != '' && clsMap:has(key: resolvedIr) }, {
				return clsMap:get(key: resolvedIr, default: cls);
			});
		});
		if({ clsMap:has(key: bname) }, {
			local ClassInfo is cand: clsMap:get(key: bname, default: cls);
			if({ :fullClassKey(cls: cand) != :fullClassKey(cls: cls) }, {
				return cand;
			});
		});
		if({ cls:outerName != '' }, {
			if({ (cls:outerName == bname || cls:outerName:endsWith(suffix: ':' . bname)) && clsMap:has(key: cls:outerName) }, {
				return clsMap:get(key: cls:outerName, default: cls);
			});
			local String is sib: cls:outerName . ':' . bname;
			if({ clsMap:has(key: sib) }, {
				return clsMap:get(key: sib, default: cls);
			});
		});
		return cls;
	}

	local Function is addInheritedFields(IrStruct is st, ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is seenFields){
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ :fullClassKey(cls: bcls) != :fullClassKey(cls: cls) }, {
				:addInheritedFields(st: st, cls: bcls, clsMap: clsMap, seenFields: seenFields);
			});
		});
		local Array of String is anyArcFields: Array();
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' && !m:hasModifier(kw: Keyword:HELD) && !seenFields:has(key: m:name) }, {
				seenFields:set(key: m:name, value: true);
				local IrType is fty: :irTypeFor(specType: m:memberType:name);
				if({ fty == IrType:Void }, { fty: IrType:Ptr; });
				local Boolean is fIsArc: :isArcTypeNode(t: m:memberType);
				times(count: cls:typeParams:length(), worker: local Function(Int is bti){
					if({ cls:typeParams:get(index: bti) == m:memberType:name }, { fIsArc: false; });
				});
				local Int is fIdx: st:addFieldArc(name: m:name, ty: fty, isArc: fIsArc);
				:fieldSpecTypes:set(key: st:name . ':' . m:name, value: m:memberType:name);
				if({ m:memberType:isUnion() }, {
					:fieldSemTypes:set(key: st:name . ':' . m:name, value: SemTypes:fromAstType(t: m:memberType));
				});
				if({ !m:name:startsWith(prefix: '_import_') }, {
					local Int is fflags: 0;
					if({ fIsArc }, { fflags: fflags + 1; });
					if({ fty == IrType:I1 }, { fflags: fflags + 2; });
					if({ fty == IrType:F64 }, { fflags: fflags + 4; });
					if({ fty == IrType:I64 }, { fflags: fflags + 8; });
					if({ fty == IrType:Ptr }, { fflags: fflags + 16; });
					if({ m:hasModifier(kw: Keyword:LOCAL) }, { fflags: fflags + 128; });
					st:metaFieldNames:push(item: m:name);
					st:metaFieldTypes:push(item: m:memberType:name);
					st:metaFieldIndices:push(item: fIdx);
					st:metaFieldFlags:push(item: fflags);
				});
				if({ m:hasInit && :isLazyCallExpr(expr: m:initExpr) }, {
					st:addField(name: '_lazy_state_' . m:name, ty: IrType:I64);
					local String is ownerSname: :irStructNameForClass(cls: cls);
					:lazyFields:set(key: st:name . ':' . m:name, value: ownerSname);
					:lazyFields:set(key: cls:name . ':' . m:name, value: ownerSname);
				});
				if({ !:isUnmanagedClass && m:memberType:isAny() && !m:name:startsWith(prefix: '_import_') }, {
					anyArcFields:add(item: m:name);
				});
			});
		});
		times(count: anyArcFields:length(), worker: local Function(Int is ai){
			st:addField(name: '_arc_' . anyArcFields:get(index: ai), ty: IrType:I1);
		});
	}

	local Function is buildVtable(IrStruct is st, ClassInfo is cls, Map of String to ClassInfo is clsMap){
		if({ :bindings:isSysinternal(cls: cls) }, { return; });
		if({ st:vtableMethodNames:length() == 0 && :globalVtableNames:length() > 0 }, {
			range(start: 0, end: :globalVtableNames:length(), worker: local Function(Int is gi){
				st:vtableMethodNames:push(item: :globalVtableNames:get(index: gi, default: ''));
				st:vtableFns:push(item: 'null');
			});
		});
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ :fullClassKey(cls: bcls) != :fullClassKey(cls: cls) }, {
				:buildVtable(st: st, cls: bcls, clsMap: clsMap);
			});
		});
		local String is sname: :irStructNameForClass(cls: cls);
		local Map of String to Int is mCounts: Map:init();
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD }, {
				local Int is ovIdx: mCounts:get(key: m:name, default: 0);
				mCounts:set(key: m:name, value: ovIdx + 1);
				if({ m:name != 'init' && m:name != 'destroy' && !m:hasModifier(kw: Keyword:HELD) }, {
					local String is vkey: if({ ovIdx > 0 }, { m:name . '_' . ((ovIdx + 1) as String) }, { m:name });
					if({ :globalVtableMap:has(key: vkey) }, {
						local String is fnSym: sname . '_' . vkey;
						st:setVtableMethod(mname: vkey, fnName: fnSym);
					});
				});
			});
		});
	}

	local Function of Boolean is reachInheritsFrom(String is sname, String is ancestor, Map of String to [String] is parentsOf, Map of String to Boolean is visited){
		if({ sname == ancestor }, { return true; });
		if({ visited:has(key: sname) }, { return false; });
		visited:set(key: sname, value: true);
		local [String] is ps: parentsOf:get(key: sname, default: []);
		local Int is pi: 0;
		while({ pi < ps:length() }, {
			if({ :reachInheritsFrom(sname: ps:get(index: pi), ancestor: ancestor, parentsOf: parentsOf, visited: visited) }, {
				return true;
			});
			pi++;
		});
		return false;
	}

	local Function is enqueueReachKey(String is cmKey, Map of String to Boolean is seenKeys, [String] is queue){
		if({ !seenKeys:has(key: cmKey) }, {
			seenKeys:set(key: cmKey, value: true);
			queue:push(item: cmKey);
		});
	}

	local Function is markMethodUp(String is sname, String is mname, Map of String to [String] is parentsOf, Map of String to Int is headByKey, Map of String to Boolean is seenKeys, [String] is queue, Map of String to Boolean is vis){
		if({ sname == '' || vis:has(key: sname) }, { return; });
		vis:set(key: sname, value: true);
		local String is k: sname . ':' . mname;
		if({ headByKey:has(key: k) }, {
			:enqueueReachKey(cmKey: k, seenKeys: seenKeys, queue: queue);
		});
		local [String] is ps: parentsOf:get(key: sname, default: []);
		local Int is pi: 0;
		while({ pi < ps:length() }, {
			:markMethodUp(sname: ps:get(index: pi), mname: mname, parentsOf: parentsOf, headByKey: headByKey, seenKeys: seenKeys, queue: queue, vis: vis);
			pi++;
		});
	}

	local Function is markMethodDown(String is sname, String is mname, Map of String to [String] is childrenOf, Map of String to Int is headByKey, Map of String to Boolean is seenKeys, [String] is queue, Map of String to Boolean is vis){
		if({ sname == '' || vis:has(key: sname) }, { return; });
		vis:set(key: sname, value: true);
		local String is k: sname . ':' . mname;
		if({ headByKey:has(key: k) }, {
			:enqueueReachKey(cmKey: k, seenKeys: seenKeys, queue: queue);
		});
		local [String] is cs: childrenOf:get(key: sname, default: []);
		local Int is ci: 0;
		while({ ci < cs:length() }, {
			:markMethodDown(sname: cs:get(index: ci), mname: mname, childrenOf: childrenOf, headByKey: headByKey, seenKeys: seenKeys, queue: queue, vis: vis);
			ci++;
		});
	}

	local Function is markClassMethodHierarchy(String is sname, String is mname, Map of String to [String] is parentsOf, Map of String to [String] is childrenOf, Map of String to Int is headByKey, Map of String to [String] is ownersByName, Map of String to Boolean is seenKeys, [String] is queue){
		if({ mname == '' }, { return; });
		if({ sname != '' }, {
			:markMethodUp(sname: sname, mname: mname, parentsOf: parentsOf, headByKey: headByKey, seenKeys: seenKeys, queue: queue, vis: Map:init());
			:markMethodDown(sname: sname, mname: mname, childrenOf: childrenOf, headByKey: headByKey, seenKeys: seenKeys, queue: queue, vis: Map:init());
			return;
		});
		local [String] is owners: ownersByName:get(key: mname, default: []);
		local Int is oi: 0;
		while({ oi < owners:length() }, {
			:enqueueReachKey(cmKey: owners:get(index: oi) . ':' . mname, seenKeys: seenKeys, queue: queue);
			oi++;
		});
	}

	local Function of String is resolveReachStruct(String is rawName, Map of String to Boolean is knownStructs){
		if({ rawName == '' || rawName == 'Any' || rawName == 'Void' }, { return ''; });
		local String is sn: :cStructName(qname: rawName);
		if({ knownStructs:has(key: sn) }, { return sn; });
		if({ :clsQNameMap:has(key: rawName) }, {
			local String is qn: :cStructName(qname: :clsQNameMap:get(key: rawName, default: ''));
			if({ knownStructs:has(key: qn) }, { return qn; });
		});
		return '';
	}

	local Function is collectRefsInExpr(Expression is expr, String is curSname, Map of String to Boolean is knownStructs, Map of String to [String] is parentsOf, Map of String to [String] is childrenOf, Map of String to Int is headByKey, Map of String to [String] is ownersByName, Map of String to Boolean is seenKeys, [String] is queue){
		match(on: expr, when: [
			Expression:Ident: local Function(String is name){
				if({ name != '' && name != ':' }, {
					local String is sn: :resolveReachStruct(rawName: name, knownStructs: knownStructs);
					if({ sn != '' }, {
						:markClassMethodHierarchy(sname: sn, mname: 'init', parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
					if({ curSname != '' }, {
						:markClassMethodHierarchy(sname: curSname, mname: name, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
				});
			},
			Expression:Path: local Function([String] is segments){
				if({ segments:length() >= 2 }, {
					local String is lastSeg: segments:get(index: segments:length() - 1);
					local String is prevSeg: segments:get(index: segments:length() - 2);
					local String is recvSn: :resolveReachStruct(rawName: prevSeg, knownStructs: knownStructs);
					:markClassMethodHierarchy(sname: recvSn, mname: lastSeg, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is tSn: :resolveReachStruct(rawName: target:semType:baseName(), knownStructs: knownStructs);
				:markClassMethodHierarchy(sname: tSn, mname: fieldName, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				:collectRefsInExpr(expr: target, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
			},
			Expression:Call: local Function(CallData is call){
				local String is recvSn: '';
				if({ call:bareProvider != '' }, {
					recvSn: :resolveReachStruct(rawName: call:bareProvider, knownStructs: knownStructs);
				}, {
					if({ call:isBareCall }, {
						recvSn: curSname;
					}, {
						match(on: call:target, when: [
							Expression:Ident: local Function(String is tname){
								if({ tname == ':' }, {
									recvSn: curSname;
								}, {
									recvSn: :resolveReachStruct(rawName: tname, knownStructs: knownStructs);
								});
							}
						], default: {});
						if({ recvSn == '' && !call:target:semType:isEmpty() && !call:target:semType:isAny() }, {
							recvSn: :resolveReachStruct(rawName: call:target:semType:baseName(), knownStructs: knownStructs);
						});
					});
				});
				if({ call:name != '' }, {
					:markClassMethodHierarchy(sname: recvSn, mname: call:name, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				}, {
					if({ recvSn != '' }, {
						:markClassMethodHierarchy(sname: recvSn, mname: 'init', parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
				});
				:collectRefsInExpr(expr: call:target, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				times(count: call:args:length(), worker: local Function(Int is ai){
					:collectRefsInExpr(expr: call:args:get(index: ai):value, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					:collectRefsInExpr(expr: items:get(index: ii), curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is ki){
					:collectRefsInExpr(expr: keys:get(index: ki), curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
				times(count: values:length(), worker: local Function(Int is vi){
					:collectRefsInExpr(expr: values:get(index: vi), curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				:collectRefsInExpr(expr: inner, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				times(count: args:length(), worker: local Function(Int is ai){
					:collectRefsInExpr(expr: args:get(index: ai), curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				:collectRefsInExpr(expr: target, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				:collectRefsInExpr(expr: index, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				:collectRefsInExpr(expr: left, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				:collectRefsInExpr(expr: right, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				:collectRefsInExpr(expr: operand, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				times(count: params:length(), worker: local Function(Int is pi){
					local Parameter is p: params:get(index: pi);
					if({ p:hasDefault }, {
						:collectRefsInExpr(expr: p:defaultExpr, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
				});
				:collectRefsInStmts(stmts: body, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
			},
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				local String is sn: :resolveReachStruct(rawName: className, knownStructs: knownStructs);
				if({ sn != '' }, {
					:markClassMethodHierarchy(sname: sn, mname: 'init', parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
				times(count: args:length(), worker: local Function(Int is ai){
					:collectRefsInExpr(expr: args:get(index: ai):value, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
			}
		], default: {});
	}

	local Function is collectRefsInStmts([Statement] is stmts, String is curSname, Map of String to Boolean is knownStructs, Map of String to [String] is parentsOf, Map of String to [String] is childrenOf, Map of String to Int is headByKey, Map of String to [String] is ownersByName, Map of String to Boolean is seenKeys, [String] is queue){
		local Int is si: 0;
		while({ si < stmts:length() }, {
			match(on: stmts:get(index: si), when: [
				Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
					if({ hasInit }, {
						:collectRefsInExpr(expr: initExpr, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					:collectRefsInExpr(expr: assignTarget, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					:collectRefsInExpr(expr: assignValue, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if({ hasReturnExpr }, {
						:collectRefsInExpr(expr: returnExpr, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
				},
				Statement:Expr: local Function(Expression is exprStmt){
					:collectRefsInExpr(expr: exprStmt, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				},
				Statement:Forward: local Function([NamedArg] is forwardArgs){
					times(count: forwardArgs:length(), worker: local Function(Int is fi){
						:collectRefsInExpr(expr: forwardArgs:get(index: fi):value, curSname: curSname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
				}
			], default: {});
			si++;
		});
	}

	local Function of Boolean is isAlwaysKeepReachClass(String is sname, Boolean is isSysCls){
		if({ isSysCls }, { return true; });
		if({ sname == 'Array' || sname == 'Map' || sname == 'List' || sname == 'String' || sname == 'Str' || sname == 'Math' }, { return true; });
		if({ sname == 'Conditional' || sname == 'Loops' || sname == 'Task' || sname == 'ThreadScope' }, { return true; });
		if({ sname == 'SpecError' || sname == 'Error' || sname == 'SourceLocation' || sname == 'StackFrame' }, { return true; });
		if({ sname == 'Print' || sname == 'Stdout' || sname == 'Stderr' || sname == 'CliArgs' }, { return true; });
		local String is sb: :specBaseMap:get(key: sname, default: '');
		return sb == 'Array' || sb == 'Map' || sb == 'List';
	}

	local Function of Map of String to Boolean is computeReachableMethods([ClassInfo] is allClasses, Map of String to ClassInfo is clsMap){
		local Map of String to Boolean is knownStructs: Map:init();
		local Map of String to [String] is parentsOf: Map:init();
		local Map of String to [String] is childrenOf: Map:init();
		local [Member] is allMethods: [];
		local [String] is allMethodOwners: [];
		local [Int] is nextSameKey: [];
		local Map of String to Int is headByKey: Map:init();
		local Map of String to [String] is ownersByName: Map:init();
		local Map of String to Boolean is seenKeys: Map:init();
		local [String] is queue: [];

		local Int is ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: :irStructNameForClass(cls: cls);
			knownStructs:set(key: sname, value: true);
			ci++;
		});

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: :irStructNameForClass(cls: cls);
			local [String] is ps: [];
			times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
				local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: cls:baseClasses:get(index: bi), clsMap: clsMap);
				local String is bsname: :irStructNameForClass(cls: bcls);
				if({ bsname != sname && knownStructs:has(key: bsname) }, {
					ps:push(item: bsname);
					local [String] is chs: childrenOf:get(key: bsname, default: []);
					chs:push(item: sname);
					childrenOf:set(key: bsname, value: chs);
				});
			});
			parentsOf:set(key: sname, value: ps);
			ci++;
		});

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: :irStructNameForClass(cls: cls);
			local Int is mi: 0;
			while({ mi < cls:members:length() }, {
				local Member is m: cls:members:get(index: mi);
				if({ m:kind == MemberKind:METHOD }, {
					local String is cmKey: sname . ':' . m:name;
					local Int is idx: allMethods:length();
					allMethods:push(item: m);
					allMethodOwners:push(item: sname);
					local Int is prevHead: headByKey:get(key: cmKey, default: -1);
					nextSameKey:push(item: prevHead);
					headByKey:set(key: cmKey, value: idx);
					if({ prevHead < 0 }, {
						local [String] is ow: ownersByName:get(key: m:name, default: []);
						ow:push(item: sname);
						ownersByName:set(key: m:name, value: ow);
					});
				});
				mi++;
			});
			ci++;
		});

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: :irStructNameForClass(cls: cls);
			local Boolean is isSysCls: :bindings:isSysinternal(cls: cls);
			local Boolean is keepAll: :isAlwaysKeepReachClass(sname: sname, isSysCls: isSysCls);
			local Map of String to Int is mCountsSeed: Map:init();
			local Int is mi: 0;
			while({ mi < cls:members:length() }, {
				local Member is m: cls:members:get(index: mi);
				if({ m:kind == MemberKind:FIELD && m:hasInit && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' }, {
					:collectRefsInExpr(expr: m:initExpr, curSname: sname, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				});
				if({ m:kind == MemberKind:METHOD }, {
					local Int is ovSeed: mCountsSeed:get(key: m:name, default: 0);
					mCountsSeed:set(key: m:name, value: ovSeed + 1);
					local String is vkeySeed: if({ ovSeed > 0 }, { m:name . '_' . ((ovSeed + 1) as String) }, { m:name });
					if({ keepAll || m:name == 'init' || m:name == 'destroy' || m:name == 'visitArc' || m:name == 'toString' || m:name == 'SpecErrorHandler' || m:name == 'resolveHeld' || m:hasModifier(kw: Keyword:REPLACE) || m:hasModifier(kw: Keyword:MERGE) || :globalVtableMap:has(key: vkeySeed) }, {
						:enqueueReachKey(cmKey: sname . ':' . m:name, seenKeys: seenKeys, queue: queue);
					});
				});
				mi++;
			});
			ci++;
		});

		local Int is qHead: 0;
		local Boolean is introExpanded: false;
		while({ qHead < queue:length() }, {
			local String is curKey: queue:get(index: qHead);
			qHead++;
			local Int is mIdx: headByKey:get(key: curKey, default: -1);
			while({ mIdx >= 0 }, {
				local Member is mm: allMethods:get(index: mIdx);
				local String is ownerSn: allMethodOwners:get(index: mIdx);
				times(count: mm:params:length(), worker: local Function(Int is pi){
					local Parameter is p: mm:params:get(index: pi);
					if({ p:hasDefault }, {
						:collectRefsInExpr(expr: p:defaultExpr, curSname: ownerSn, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
					});
				});
				:collectRefsInStmts(stmts: mm:body, curSname: ownerSn, knownStructs: knownStructs, parentsOf: parentsOf, childrenOf: childrenOf, headByKey: headByKey, ownersByName: ownersByName, seenKeys: seenKeys, queue: queue);
				mIdx: nextSameKey:get(index: mIdx);
			});
			# Structural reflection contract: if Introspection:invokeVoid is reachable,
			# any non-local zero-parameter Void (or zero-arg Function) method may be invoked dynamically.
			if({ !introExpanded && qHead == queue:length() && seenKeys:has(key: 'Introspection:invokeVoid') }, {
				introExpanded: true;
				local Int is rci: 0;
				while({ rci < allClasses:length() }, {
					local ClassInfo is rcls: allClasses:get(index: rci);
					local String is rsname: :irStructNameForClass(cls: rcls);
					local Int is rmi: 0;
					while({ rmi < rcls:members:length() }, {
						local Member is rm: rcls:members:get(index: rmi);
						if({ rm:kind == MemberKind:METHOD && !rm:hasModifier(kw: Keyword:LOCAL) && rm:params:length() == 0 && (rm:memberType:name == 'Void' || (rm:memberType:name == 'Function' && rm:memberType:params:length() == 0)) }, {
							:enqueueReachKey(cmKey: rsname . ':' . rm:name, seenKeys: seenKeys, queue: queue);
						});
						rmi++;
					});
					rci++;
				});
			});
		});

		return seenKeys;
	}

	local Function is collectAllClasses(ClassInfo is cls, [ClassInfo] is out){
		out:push(item: cls);
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:CLASS }, {
				:collectAllClasses(cls: m:nestedClass, out: out);
			});
		});
	}

	Function of IrModule is buildProgram(ProgramNode is program, String is entryClass){
		:mod: IrModule();
		:mod:entryFunction: entryClass;

		:sysinternalClasses: Map();
		local [ClassInfo] is allClasses: [];
		times(count: program:classes:length(), worker: local Function(Int is pci){
			local ClassInfo is pc0: program:classes:get(index: pci);
			if({ :bindings:isSysinternal(cls: pc0) && !:hasMethodBodies(cls: pc0) }, {
				:sysinternalClasses:set(key: pc0:name, value: pc0);
			});
			if({ !:isStdlibClass(cls: pc0) }, {
				:collectAllClasses(cls: pc0, out: allClasses);
			});
		});
		local GenericSpecializer is specializer: GenericSpecializer:init();
		specializer:specialize(program: program, allClasses: allClasses);
		:specBaseMap: specializer:specBaseMap;
		:specClassArgsMap: specializer:specClassArgsMap;
		:bareTemplateUsed: specializer:bareTemplateUsed;

		# A monomorphized template is a pattern, not code: once any
		# instantiation exists and no site uses the bare spelling, every
		# live reference resolves to a specialization's symbol, so the
		# template's own copy is dead weight and drops out of emission.
		# A template used bare (ThreadScope's Task bookkeeping, the bare
		# SpecError currency) keeps its copy — it is the only one.
		times(count: allClasses:length(), worker: local Function(Int is tni){
			local ClassInfo is tnCls: allClasses:get(index: tni);
			if({ tnCls:typeParams:length() > 0 }, {
				:templateNames:set(key: tnCls:name, value: true);
			});
		});
		:scanBareTemplateUse(classes: allClasses);
		local Map of String to Boolean is instantiatedBases: Map:init();
		local Array of String is sbKeys: :specBaseMap:keys();
		times(count: sbKeys:length(), worker: local Function(Int is sbi){
			instantiatedBases:set(key: :specBaseMap:get(key: sbKeys:get(index: sbi, default: ''), default: ''), value: true);
		});
		local [ClassInfo] is emittableClasses: [];
		local Int is eci: 0;
		while({ eci < allClasses:length() }, {
			local ClassInfo is ec: allClasses:get(index: eci);
			if({ ec:typeParams:length() > 0 && ec:name != 'Array' && ec:name != 'Map' && ec:name != 'List' && instantiatedBases:has(key: ec:name) && !:bareTemplateUsed:has(key: ec:name) }, {
				eci++;
			}, {
				emittableClasses:push(item: ec);
				eci++;
			});
		});
		allClasses: emittableClasses;

		:collidingNames: Map:init();
		:fullToIrName: Map:init();
		:currentImportMap: Map:init();
		:currentImportMapFor: '';
		local Map of String to Int is qnameCounts: Map:init();
		local Int is ci0: 0;
		while({ ci0 < allClasses:length() }, {
			local ClassInfo is cc0: allClasses:get(index: ci0);
			if({ !:bindings:isSysinternal(cls: cc0) }, {
				local String is cq: cc0:qualifiedName();
				local Int is prevCnt: qnameCounts:get(key: cq, default: 0);
				qnameCounts:set(key: cq, value: prevCnt + 1);
				if({ prevCnt >= 1 }, {
					:collidingNames:set(key: cq, value: true);
				});
			});
			ci0++;
		});

		local Map of String to ClassInfo is clsMap: Map:init();
		local Map of String to String is clsQNameMap: Map:init();
		local Map of String to String is structToQName: Map:init();
		local Int is ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is c0: allClasses:get(index: ci);
			local String is fkey0: :fullClassKey(cls: c0);
			local String is ir0: :irStructNameForClass(cls: c0);
			:fullToIrName:set(key: fkey0, value: ir0);
			local String is ns0: c0:namespaceJoined();
			if({ ns0 != '' && c0:outerName == '' }, {
				local Array of String is nsArr: :nsToClasses:get(key: ns0, default: Array());
				nsArr:add(item: c0:name);
				:nsToClasses:set(key: ns0, value: nsArr);
			});
			clsMap:set(key: fkey0, value: c0);
			clsMap:set(key: ir0, value: c0);
			clsQNameMap:set(key: fkey0, value: fkey0);
			clsQNameMap:set(key: ir0, value: fkey0);
			structToQName:set(key: ir0, value: fkey0);
			if({ !:collidingNames:has(key: c0:qualifiedName()) }, {
				clsMap:set(key: c0:qualifiedName(), value: c0);
				clsQNameMap:set(key: c0:qualifiedName(), value: c0:qualifiedName());
				if({ c0:outerName == '' }, {
					clsMap:set(key: c0:name, value: c0);
					clsQNameMap:set(key: c0:name, value: c0:qualifiedName());
				});
			});
			ci++;
		});
		:clsMap: clsMap;
		:clsQNameMap: clsQNameMap;
		:structToQName: structToQName;
		:methodParamPtrMask: Map:init();
		:methodRetIsPtr: Map:init();
		:methodRetTypes: Map:init();
		:methodParams: Map:init();
		:methodOwnerCls: Map:init();
		:heldFields: Map:init();
		:heldFieldTypes: Map:init();
		:lazyFields: Map:init();
		:heldMethods: Map:init();
		:globalVtableNames: Array();
		:globalVtableMap: Map:init();
		:globalVtableMap:set(key: 'toString', value: 0);
		:globalVtableNames:add(item: 'toString');
		:globalVtableMap:set(key: 'SpecErrorHandler', value: 1);
		:globalVtableNames:add(item: 'SpecErrorHandler');

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is vc: allClasses:get(index: ci);
			local Map of String to Int is vmCounts: Map:init();
			times(count: vc:members:length(), worker: local Function(Int is vmi){
				local Member is vm: vc:members:get(index: vmi);
				if({ vm:kind == MemberKind:METHOD }, {
					local Int is vOv: vmCounts:get(key: vm:name, default: 0);
					vmCounts:set(key: vm:name, value: vOv + 1);
					if({ vm:name != 'init' && vm:name != 'destroy' && !vm:hasModifier(kw: Keyword:HELD) && (vm:hasModifier(kw: Keyword:REPLACE) || vm:hasModifier(kw: Keyword:MERGE)) }, {
						local String is vk: if({ vOv > 0 }, { vm:name . '_' . ((vOv + 1) as String) }, { vm:name });
						if({ !:globalVtableMap:has(key: vk) }, {
							:globalVtableMap:set(key: vk, value: :globalVtableNames:length());
							:globalVtableNames:add(item: vk);
						});
					});
				});
			});
			ci++;
		});

		# 1. Register structs for user classes (deduplicated by name, with inherited fields)
		local Map of String to Boolean is seenStructs: Map:init();
		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: :irStructNameForClass(cls: cls);
			if({ !seenStructs:has(key: sname) }, {
				seenStructs:set(key: sname, value: true);
				local IrStruct is st: IrStruct:init(name: sname);
				local String is qnName: cls:qualifiedName();
				if({ sname == 'List__Byte' }, { qnName: 'ByteBuf'; });
				if({ sname == 'Array' || :specBaseMap:get(key: sname, default: '') == 'Array' }, { qnName: 'Array'; });
				if({ sname == 'Map' || :specBaseMap:get(key: sname, default: '') == 'Map' }, { qnName: 'Map'; });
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
				# Header layout: _type_name (Ptr), _vtable (Ptr)
				st:addField(name: '_type_name', ty: IrType:Ptr);
				st:addField(name: '_vtable', ty: IrType:Ptr);
				local Map of String to Boolean is seenFields: Map:init();
				:addInheritedFields(st: st, cls: cls, clsMap: clsMap, seenFields: seenFields);
				local Boolean is hasArcField: false;
				range(start: 2, end: st:fieldTypes:length(), worker: local Function(Int is dfi){
					if({ st:fieldIsArc:get(index: dfi) || st:fieldNames:get(index: dfi):startsWith(prefix: '_arc_') }, {
						hasArcField: true;
					});
				});
				local Array of String is destroyChain: Array();
				local Map of String to Boolean is dVis: Map:init();
				:collectDestroyChain(cls: cls, clsMap: clsMap, visited: dVis, outFns: destroyChain);
				local Boolean is hasUserDestroy: destroyChain:length() > 0;
				local Array of String is visitChain: Array();
				local Map of String to Boolean is vVis: Map:init();
				:collectVisitChain(cls: cls, clsMap: clsMap, visited: vVis, outFns: visitChain);
				local Boolean is hasUserVisit: visitChain:length() > 0;
				if({ hasArcField || hasUserDestroy || hasUserVisit }, {
					st:destroyFn: sname . '__destroy';
				});
				if({ hasArcField || hasUserVisit }, {
					st:visitFn: sname . '__visit';
				});
				local Map of String to Int is mCounts: Map:init();
				times(count: cls:members:length(), worker: local Function(Int is mmi){
					local Member is mm: cls:members:get(index: mmi);
					if({ mm:kind == MemberKind:METHOD }, {
						local Int is ovIdx: mCounts:get(key: mm:name, default: 0);
						mCounts:set(key: mm:name, value: ovIdx + 1);
						local String is mSym: if({ ovIdx > 0 }, { sname . '_' . mm:name . '_' . ((ovIdx + 1) as String) }, { sname . '_' . mm:name });
						local String is mask: '';
						times(count: mm:params:length(), worker: local Function(Int is mpi){
							local Parameter is mp: mm:params:get(index: mpi);
							if({ :irTypeFor(specType: mp:paramType:name) == IrType:Ptr }, {
								mask: mask . '1';
							}, {
								mask: mask . '0';
							});
						});
						:methodParamPtrMask:set(key: mSym, value: mask);
						:methodParams:set(key: mSym, value: mm:params);
						:methodOwnerCls:set(key: mSym, value: cls);
						if({ mm:params:length() == 1 && mm:params:get(index: 0):isVariadic && (mm:params:get(index: 0):paramType:name == 'Map' || mm:params:get(index: 0):paramType:name:startsWith(prefix: 'Map__')) && :stmtsCallMethod(stmts: mm:body, methodName: 'setField') }, {
							:variadicFieldInitFns:set(key: mSym, value: true);
						});
						local IrType is mRetTy: :methodReturnType(mt: mm:memberType);
						:methodRetTypes:set(key: mSym, value: mRetTy);
						if({ mRetTy == IrType:Ptr }, {
							:methodRetIsPtr:set(key: mSym, value: true);
						});
					});
				});
				:buildVtable(st: st, cls: cls, clsMap: clsMap);
				:registerClassMetaAndHeld(st: st, cls: cls, sname: sname);
				:mod:addStruct(s: st);
			});
			ci++;
		});

		# 1b. Inherit held fields from ancestor classes onto subclass prefixes
		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: :irStructNameForClass(cls: cls);
			local Map of String to Boolean is hvis: Map:init();
			hvis:set(key: cls:qualifiedName(), value: true);
			:inheritHeldFromAncestors(cls: cls, cur: cls, sname: sname, clsMap: clsMap, hvis: hvis);
			ci++;
		});

		# 2. Lower methods, construct helpers, and held field __ensure accessors
		:computeCanUnwind(allClasses: allClasses);
		local Map of String to Boolean is reachableClassMethods: :computeReachableMethods(allClasses: allClasses, clsMap: clsMap);
		local Map of String to Boolean is seenFns: Map:init();
		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local Boolean is isSysCls: :bindings:isSysinternal(cls: cls);
			:isUnmanagedClass: isSysCls;
			local String is sname: :irStructNameForClass(cls: cls);
			:currentClass: sname;
			:currentClassInfo: cls;
			:currentSourceFile: cls:sourceFile;
			:curClassTypeParams: Map:init();
			times(count: cls:typeParams:length(), worker: local Function(Int is tpi){
				:curClassTypeParams:set(key: cls:typeParams:get(index: tpi), value: true);
			});
			local Map of String to Int is mCounts2: Map:init();
			# Typed SpecErrorHandler dispatch: whenever a class
			# declares a KINDED handler (or several handlers), every handler
			# emits at a 1-based suffixed symbol ('_1', '_2', ...) and the
			# CANONICAL symbol becomes the generated dispatcher — the unwind
			# walk and the vtable bind the canonical slot, so routing
			# changes without touching either. A lone catch-all keeps the
			# canonical symbol directly (nothing to dispatch).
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
			times(count: cls:members:length(), worker: local Function(Int is mi){
				local Member is m: cls:members:get(index: mi);
				if({ m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) }, {
					local String is ensureFn: sname . '_' . m:name . '__ensure';
					if({ !seenFns:has(key: ensureFn) }, {
						seenFns:set(key: ensureFn, value: true);
						:buildHeldEnsure(sname: sname, m: m);
					});
				});
				if({ m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) && m:hasInit && :isLazyCallExpr(expr: m:initExpr) }, {
					local String is lazyFn: sname . '_' . m:name . '__lazy_init';
					if({ !seenFns:has(key: lazyFn) }, {
						seenFns:set(key: lazyFn, value: true);
						:buildLazyFieldEnsure(cls: cls, sname: sname, m: m);
					});
				});
				if({ m:kind == MemberKind:METHOD }, {
					local Int is ovIdx: mCounts2:get(key: m:name, default: 0);
					mCounts2:set(key: m:name, value: ovIdx + 1);
					local String is fnName: if({ ovIdx > 0 }, { sname . '_' . m:name . '_' . ((ovIdx + 1) as String) }, { sname . '_' . m:name });
					if({ m:name == 'SpecErrorHandler' && ehDispatch }, {
						fnName: sname . '_' . m:name . '_' . ((ovIdx + 1) as String);
					});
					local String is vkeyChk: if({ ovIdx > 0 }, { m:name . '_' . ((ovIdx + 1) as String) }, { m:name });
					local Boolean is isKeepMethod: entryClass == '' || :isAlwaysKeepReachClass(sname: sname, isSysCls: isSysCls) || m:name == 'init' || m:name == 'destroy' || m:name == 'visitArc' || m:name == 'toString' || m:name == 'SpecErrorHandler' || m:name == 'resolveHeld' || :globalVtableMap:has(key: vkeyChk) || reachableClassMethods:has(key: sname . ':' . m:name);
					if({ isKeepMethod && (!isSysCls || m:body:length() > 0) && !seenFns:has(key: fnName) }, {
						seenFns:set(key: fnName, value: true);
						:buildMethod(cls: cls, m: m, fnName: fnName);
					});
				});
			});
			if({ ehDispatch }, {
				:buildSpecErrorHandlerDispatcher(cls: cls, sname: sname);
			});
			if({ !isSysCls }, {
				local String is initFnName: sname . '_init';
				if({ !seenFns:has(key: initFnName) }, {
					seenFns:set(key: initFnName, value: true);
					:buildDefaultInit(cls: cls, sname: sname, initFn: initFnName);
				});
			});
			local IrStruct is st2: :mod:findStruct(name: sname);
			if({ st2:destroyFn != 'null' && !seenFns:has(key: st2:destroyFn) }, {
				seenFns:set(key: st2:destroyFn, value: true);
				:buildDestroyHelper(st: st2, cls: cls, sname: sname, destroyFn: st2:destroyFn);
			});
			if({ st2:visitFn != 'null' && !seenFns:has(key: st2:visitFn) }, {
				seenFns:set(key: st2:visitFn, value: true);
				:buildVisitHelper(st: st2, cls: cls, sname: sname, visitFn: st2:visitFn);
				:mod:addVisitEntry(destroyFn: st2:destroyFn, visitFn: st2:visitFn);
			});
			if({ st2:constructFn != 'null' && !seenFns:has(key: st2:constructFn) }, {
				seenFns:set(key: st2:constructFn, value: true);
				:buildConstructHelper(cls: cls, sname: sname, ctorFn: st2:constructFn);
			});
			ci++;
		});
		:isUnmanagedClass: false;
		:currentClass: '';
		:currentClassInfo: ClassInfo(name: '', baseClass: '', members: []);
		:currentMethod: '';
		:currentSourceFile: '';
		:currentLine: 0;

		# Emit thread-safe immortal singleton getters for all referenced unit enum variants
		times(count: :pendingUnitVariants:length(), worker: local Function(Int is uvi){
			:buildUnitVariantSingleton(varStruct: :pendingUnitVariants:get(index: uvi));
		});

		# Null out reflection method pointers for tree-shaken (unemitted) methods
		local Int is rsti: 0;
		while({ rsti < :mod:structs:length() }, {
			local IrStruct is rstM: :mod:structs:get(index: rsti);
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

		# 3. Emit held resolvers, RTTI hierarchy helpers, and main()
		:buildHeldResolvers();
		:buildRttiHelpers(allClasses: allClasses);
		if({ entryClass != '' }, {
			:buildMainEntry(entryClass: entryClass);
		});

		return :mod;
	}

	local Function is inheritHeldFromAncestors(ClassInfo is cls, ClassInfo is cur, String is sname, Map of String to ClassInfo is clsMap, Map of String to Boolean is hvis){
		times(count: cur:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cur:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cur, bname: bname, clsMap: clsMap);
			local String is bKey: :fullClassKey(cls: bcls);
			if({ bcls:name != '' && !hvis:has(key: bKey) }, {
				hvis:set(key: bKey, value: true);
				local String is bsname: :irStructNameForClass(cls: bcls);
				times(count: bcls:members:length(), worker: local Function(Int is bmi){
					local Member is bm: bcls:members:get(index: bmi);
					if({ bm:kind == MemberKind:FIELD && bm:hasModifier(kw: Keyword:HELD) }, {
						local String is hkS: sname . ':' . bm:name;
						if({ !:heldFields:has(key: hkS) }, {
							local String is owner: :heldFields:get(key: bsname . ':' . bm:name, default: bsname);
							:heldFields:set(key: hkS, value: owner);
							:heldFields:set(key: cls:name . ':' . bm:name, value: owner);
						});
					});
				});
				:inheritHeldFromAncestors(cls: cls, cur: bcls, sname: sname, clsMap: clsMap, hvis: hvis);
			});
		});
	}

	local Function is emitPoolEnter(){
		if({ :isUnmanagedClass }, {
			:curPoolMark: '';
			return;
		});
		local String is mark: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: mark, hasDst: true, retType: IrType:I64, callee: 'spec_pool_frame', argTypes: [], args: []));
		:curPoolMark: mark;
	}

	local Function is emitPoolExit(){
		if({ :curPoolMark != '' }, {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [:curPoolMark]));
		});
	}

	Function is emitClaimPool(String is val){
		if({ !:isUnmanagedClass && val != '' && val != 'null' }, {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Ptr, callee: 'spec_claim_pool', argTypes: [IrType:Ptr], args: [val]));
		});
	}

	## Frame prologue for defer-ful frames: scan the body for Defer facility
	## usage and, if found, open this frame's cleanup barrier. Defer-less
	## frames (and the Defer classes' own frames) emit nothing.
	Function is emitDeferFrameEnter([Statement] is bodyStmts){
		:curFnUsesDefer: false;
		:curFnDeferExitRan: false;
		if({ :frameDeferExcluded() }, { return; });
		if({ !:bodyUsesDeferInStmts(stmts: bodyStmts) }, { return; });
		:curFnUsesDefer: true;
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Cleanup_frameEnter', argTypes: [IrType:Ptr], args: ['null']));
	}

	## Runs this frame's deferred cleanups down to its barrier. Called once
	## per exit path: on the unwind path it runs BEFORE the handler walk and
	## sets curFnDeferExitRan so the later teardown emission skips it.
	Function is emitDeferFrameExit(){
		if({ !:curFnUsesDefer || :curFnDeferExitRan }, { return; });
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Cleanup_frameExit', argTypes: [IrType:Ptr], args: ['null']));
	}

	Function of String is destroyFnFor(String is structName){
		local IrStruct is st: :mod:findStruct(name: structName);
		if({ st:name != '' && st:destroyFn != 'null' }, {
			return '@' . st:destroyFn;
		});
		return 'null';
	}

	local Function is collectDestroyChain(ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is visited, Array of String is outFns){
		local String is fkey: :fullClassKey(cls: cls);
		if({ cls:name == '' || visited:has(key: fkey) }, { return; });
		visited:set(key: fkey, value: true);
		local String is csname: :irStructNameForClass(cls: cls);
		times(count: cls:members:length(), worker: local Function(Int is dmi){
			local Member is dm: cls:members:get(index: dmi);
			if({ dm:kind == MemberKind:METHOD && dm:name == 'destroy' && dm:params:length() == 0 && !dm:hasModifier(kw: Keyword:HELD) }, {
				outFns:add(item: csname . '_destroy');
			});
		});
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ :fullClassKey(cls: bcls) != fkey }, {
				:collectDestroyChain(cls: bcls, clsMap: clsMap, visited: visited, outFns: outFns);
			});
		});
	}

	local Function is buildDestroyHelper(IrStruct is st, ClassInfo is cls, String is sname, String is destroyFn){
		local IrFunction is fn: IrFunction:init(name: destroyFn, retType: IrType:Void);
		fn:addParam(name: '%self', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:curPoolMark: '';
		local Array of String is destroyChain: Array();
		local Map of String to Boolean is dVis: Map:init();
		:collectDestroyChain(cls: cls, clsMap: :clsMap, visited: dVis, outFns: destroyChain);
		local Int is di: 0;
		while({ di < destroyChain:length() }, {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: destroyChain:get(index: di), argTypes: [IrType:Ptr], args: ['%self']));
			di++;
		});
		range(start: 2, end: st:fieldTypes:length(), worker: local Function(Int is fi){
			if({ st:fieldIsArc:get(index: fi) }, {
				local String is fptr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: fptr, objPtr: '%self', structName: st:name, fieldIndex: fi));
				local String is fval: :nextTmp();
				:emit(inst: IrInst:Load(dst: fval, slot: fptr, ty: IrType:Ptr));
				:emit(inst: IrInst:Release(val: fval));
				:emit(inst: IrInst:Store(slot: fptr, val: 'null', ty: IrType:Ptr));
			}, {
				local Int is anyArcIdx: st:fieldIndex(name: '_arc_' . st:fieldNames:get(index: fi));
				if({ anyArcIdx >= 0 }, {
					local String is tagPtr: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: tagPtr, objPtr: '%self', structName: st:name, fieldIndex: anyArcIdx));
					local String is tagVal: :nextTmp();
					:emit(inst: IrInst:Load(dst: tagVal, slot: tagPtr, ty: IrType:I1));
					local String is relLbl: :nextLabel(prefix: 'any_rel');
					local String is skipLbl: :nextLabel(prefix: 'any_skip');
					:terminate(inst: IrInst:CondBr(cond: tagVal, thenLabel: relLbl, elseLabel: skipLbl));
					local IrBlock is relBlk: fn:addBlock(label: relLbl);
					:switchBlock(blk: relBlk);
					local String is fptr2: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: fptr2, objPtr: '%self', structName: st:name, fieldIndex: fi));
					local String is fval2: :nextTmp();
					:emit(inst: IrInst:Load(dst: fval2, slot: fptr2, ty: IrType:Ptr));
					:emit(inst: IrInst:Release(val: fval2));
					:emit(inst: IrInst:Store(slot: fptr2, val: 'null', ty: IrType:Ptr));
					:emit(inst: IrInst:Store(slot: tagPtr, val: 'false', ty: IrType:I1));
					:terminate(inst: IrInst:Br(target: skipLbl));
					local IrBlock is skipBlk: fn:addBlock(label: skipLbl);
					:switchBlock(blk: skipBlk);
				});
			});
		});
		:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		:mod:addFunction(fn: fn);
	}

	local Function is collectVisitChain(ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is visited, Array of String is outFns){
		local String is fkey: :fullClassKey(cls: cls);
		if({ cls:name == '' || visited:has(key: fkey) }, { return; });
		visited:set(key: fkey, value: true);
		local String is csname: :irStructNameForClass(cls: cls);
		times(count: cls:members:length(), worker: local Function(Int is vmi){
			local Member is vm: cls:members:get(index: vmi);
			if({ vm:kind == MemberKind:METHOD && vm:name == 'visitArc' && vm:params:length() == 1 && !vm:hasModifier(kw: Keyword:HELD) }, {
				outFns:add(item: csname . '_visitArc');
			});
		});
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ :fullClassKey(cls: bcls) != fkey }, {
				:collectVisitChain(cls: bcls, clsMap: clsMap, visited: visited, outFns: outFns);
			});
		});
	}

	local Function is buildVisitHelper(IrStruct is st, ClassInfo is cls, String is sname, String is visitFn){
		local IrFunction is fn: IrFunction:init(name: visitFn, retType: IrType:Void);
		fn:addParam(name: '%self', ty: IrType:Ptr);
		fn:addParam(name: '%cb', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:curPoolMark: '';
		local Array of String is visitChain: Array();
		local Map of String to Boolean is vVis: Map:init();
		:collectVisitChain(cls: cls, clsMap: :clsMap, visited: vVis, outFns: visitChain);
		if({ visitChain:length() > 0 }, {
			local String is cbAddr: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: cbAddr, val: '%cb', fromType: IrType:Ptr, toType: IrType:I64));
			local Int is vi: 0;
			while({ vi < visitChain:length() }, {
				:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: visitChain:get(index: vi), argTypes: [IrType:Ptr, IrType:I64], args: ['%self', cbAddr]));
				vi++;
			});
		});
		range(start: 2, end: st:fieldTypes:length(), worker: local Function(Int is fi){
			if({ st:fieldIsArc:get(index: fi) }, {
				local String is fptr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: fptr, objPtr: '%self', structName: st:name, fieldIndex: fi));
				local String is fval: :nextTmp();
				:emit(inst: IrInst:Load(dst: fval, slot: fptr, ty: IrType:Ptr));
				local String is faddr: :nextTmp();
				:emit(inst: IrInst:IrCast(dst: faddr, val: fval, fromType: IrType:Ptr, toType: IrType:I64));
				local String is nz: :nextTmp();
				:emit(inst: IrInst:Cmp(dst: nz, op: '!=', lhs: faddr, rhs: '0', ty: IrType:I64));
				local String is callLbl: :nextLabel(prefix: 'vis_call');
				local String is nextLbl: :nextLabel(prefix: 'vis_next');
				:terminate(inst: IrInst:CondBr(cond: nz, thenLabel: callLbl, elseLabel: nextLbl));
				local IrBlock is callBlk: fn:addBlock(label: callLbl);
				:switchBlock(blk: callBlk);
				:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%cb', argTypes: [IrType:I64], args: [faddr]));
				:terminate(inst: IrInst:Br(target: nextLbl));
				local IrBlock is nextBlk: fn:addBlock(label: nextLbl);
				:switchBlock(blk: nextBlk);
			}, {
				local Int is anyArcIdx: st:fieldIndex(name: '_arc_' . st:fieldNames:get(index: fi));
				if({ anyArcIdx >= 0 }, {
					local String is tagPtr: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: tagPtr, objPtr: '%self', structName: st:name, fieldIndex: anyArcIdx));
					local String is tagVal: :nextTmp();
					:emit(inst: IrInst:Load(dst: tagVal, slot: tagPtr, ty: IrType:I1));
					local String is vChkLbl: :nextLabel(prefix: 'any_vchk');
					local String is vCallLbl: :nextLabel(prefix: 'any_vcall');
					local String is vSkipLbl: :nextLabel(prefix: 'any_vskip');
					:terminate(inst: IrInst:CondBr(cond: tagVal, thenLabel: vChkLbl, elseLabel: vSkipLbl));
					local IrBlock is vChkBlk: fn:addBlock(label: vChkLbl);
					:switchBlock(blk: vChkBlk);
					local String is fptr2: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: fptr2, objPtr: '%self', structName: st:name, fieldIndex: fi));
					local String is fval2: :nextTmp();
					:emit(inst: IrInst:Load(dst: fval2, slot: fptr2, ty: IrType:Ptr));
					local String is faddr2: :nextTmp();
					:emit(inst: IrInst:IrCast(dst: faddr2, val: fval2, fromType: IrType:Ptr, toType: IrType:I64));
					local String is nz2: :nextTmp();
					:emit(inst: IrInst:Cmp(dst: nz2, op: '!=', lhs: faddr2, rhs: '0', ty: IrType:I64));
					:terminate(inst: IrInst:CondBr(cond: nz2, thenLabel: vCallLbl, elseLabel: vSkipLbl));
					local IrBlock is vCallBlk: fn:addBlock(label: vCallLbl);
					:switchBlock(blk: vCallBlk);
					:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%cb', argTypes: [IrType:I64], args: [faddr2]));
					:terminate(inst: IrInst:Br(target: vSkipLbl));
					local IrBlock is vSkipBlk: fn:addBlock(label: vSkipLbl);
					:switchBlock(blk: vSkipBlk);
				});
			});
		});
		:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		:mod:addFunction(fn: fn);
	}

	## Typed SpecErrorHandler dispatch: for a class with
	## several handlers, the canonical '<S>_SpecErrorHandler' symbol is the
	## DISPATCHER — it reads the raised error's kind value and routes by
	## pointer identity against each kind enum's interned variant
	## singletons (the same primitive the match lowering uses), most
	## specific first; the bare-SpecError catch-all runs when no kind
	## matches; with no catch-all the dispatcher returns false (unhandled
	## → re-raise). Individual handlers live at '<S>_SpecErrorHandler_<n>'
	## (n = 1-based declaration index) — exactly the call-site overload
	## suffix scheme and the vtable's per-overload keys — so the unwind
	## walk and the vtable bind the canonical slot unchanged.
	Function is buildSpecErrorHandlerDispatcher(ClassInfo is cls, String is sname){
		local [Member] is handlers: [];
		times(count: cls:members:length(), worker: local Function(Int is hmi){
			local Member is m: cls:members:get(index: hmi);
			if({ m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' && !m:hasModifier(kw: Keyword:HELD) }, {
				handlers:push(item: m);
			});
		});
		if({ handlers:length() == 0 }, { return; });
		if({ handlers:length() == 1 }, {
			# A lone catch-all needs no dispatcher; a lone KINDED handler
			# does (it must not swallow non-matching kinds).
			local String is onlyTy: handlers:get(index: 0):params:get(index: 0):paramType:name;
			if({ onlyTy == 'SpecError' }, { return; });
		});
		local IrStruct is specErrSt: :mod:findStruct(name: 'SpecError');
		local Int is kindIdx: -1;
		if({ specErrSt:name != '' }, {
			kindIdx: specErrSt:fieldIndex(name: 'kind');
		});
		local IrFunction is fn: IrFunction:init(name: sname . '_SpecErrorHandler', retType: IrType:I1);
		fn:sourceFile: cls:sourceFile;
		fn:addParam(name: '%self', ty: IrType:Ptr);
		fn:addParam(name: '%err', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:curPoolMark: '';
		:curFnErrHandlerCallee: '';
		:curFnErrPushedSlot: '';
		:curFnUsesDefer: false;
		:curFnDeferExitRan: false;
		:curInlineCatchLbl: '';

		local String is kindVal: '';
		if({ kindIdx >= 0 }, {
			local String is kindPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: kindPtr, objPtr: '%err', structName: 'SpecError', fieldIndex: kindIdx));
			local String is kv: :nextTmp();
			:emit(inst: IrInst:Load(dst: kv, slot: kindPtr, ty: IrType:Ptr));
			kindVal: kv;
		});

		local [Member] is kinded: [];
		local Array of String is kindedTypes: Array();
		local Int is catchAllIdx: -1;
		times(count: handlers:length(), worker: local Function(Int is hi){
			local Member is m: handlers:get(index: hi);
			if({ m:params:length() == 1 }, {
				local Type is pt: m:params:get(index: 0):paramType;
				# The bare 'SpecError' (no type params) is the catch-all.
				# A kinded parameter arrives under the specializer's
				# mangled instantiation name ('SpecError__Pk') or, before
				# specialization spellings, 'SpecError:K' / 'SpecError of K'.
				if({ pt:name == 'SpecError' && pt:params:length() == 0 }, {
					catchAllIdx: hi;
				}, {
					local String is k: '';
					if({ pt:name:startsWith(prefix: 'SpecError__') }, {
						k: pt:name:substring(start: 11, end: pt:name:length());
					}, {
						if({ pt:name:startsWith(prefix: 'SpecError:') }, {
							k: pt:name:substring(start: 10, end: pt:name:length());
						}, {
							if({ pt:name:startsWith(prefix: 'SpecError of ') }, {
								k: pt:name:substring(start: 12, end: pt:name:length());
							});
						});
					});
					if({ k != '' }, {
						kinded:push(item: m);
						kindedTypes:add(item: k);
					});
				});
			});
		});

		local String is doneLbl: :nextLabel(prefix: 'eh_tail');
		if({ kindIdx < 0 || kinded:length() == 0 }, {
			:terminate(inst: IrInst:Br(target: doneLbl));
		}, {
			local String is curLbl: :nextLabel(prefix: 'eh_chk');
			:terminate(inst: IrInst:Br(target: curLbl));
			local Int is ki: 0;
			while({ ki < kinded:length() }, {
				local IrBlock is chkBlk: :curFn:addBlock(label: curLbl);
				:switchBlock(blk: chkBlk);
				local String is k: kindedTypes:get(index: ki, default: '');
				# The kind enum's variants: the desugared class model holds
				# them as HELD fields; their singleton getters are
				# '<Enum>_<Variant>__ensure' (the match-lowering primitive).
				local ClassInfo is kcls: :clsMap:get(key: k, default: ClassInfo(name: '', baseClass: '', members: []));
				local Array of String is variants: Array();
				times(count: kcls:members:length(), worker: local Function(Int is vmi){
					local Member is vm: kcls:members:get(index: vmi);
					if({ vm:kind == MemberKind:FIELD && vm:hasModifier(kw: Keyword:HELD) }, {
						variants:add(item: vm:name);
					});
				});
				local String is afterLbl: :nextLabel(prefix: 'eh_next');
				# The variant compare chain is loop-carried: each variant's
				# else target IS the next variant's block label.
				local String is vCurLbl: curLbl;
				times(count: variants:length(), worker: local Function(Int is vi){
					local String is getter: k . '_' . variants:get(index: vi, default: '') . '__ensure';
					if({ vi > 0 }, {
						local IrBlock is vBlk: :curFn:addBlock(label: vCurLbl);
						:switchBlock(blk: vBlk);
					});
					local String is v: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: v, hasDst: true, retType: IrType:Ptr, callee: getter, argTypes: [], args: []));
					:emit(inst: IrInst:Release(val: v));
					local String is eq: :nextTmp();
					:emit(inst: IrInst:Cmp(dst: eq, op: '==', lhs: kindVal, rhs: v, ty: IrType:Ptr));
					local String is hitLbl: :nextLabel(prefix: 'eh_hit');
					local Boolean is lastV: vi == variants:length() - 1;
					local String is vNxtLbl: if({ lastV }, { afterLbl }, { :nextLabel(prefix: 'eh_vchk') });
					:terminate(inst: IrInst:CondBr(cond: eq, thenLabel: hitLbl, elseLabel: vNxtLbl));
					local IrBlock is hitBlk: :curFn:addBlock(label: hitLbl);
					:switchBlock(blk: hitBlk);
					local String is hres: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: hres, hasDst: true, retType: IrType:I1, callee: sname . '_SpecErrorHandler_' . ((ki + 1) as String), argTypes: [IrType:Ptr, IrType:Ptr], args: ['%self', '%err']));
					:terminate(inst: IrInst:Ret(hasVal: true, val: hres, ty: IrType:I1));
					vCurLbl: vNxtLbl;
				});
				if({ variants:length() == 0 }, {
					:terminate(inst: IrInst:Br(target: afterLbl));
				});
				local IrBlock is nextBlk: :curFn:addBlock(label: afterLbl);
				:switchBlock(blk: nextBlk);
				ki++;
				if({ ki < kinded:length() }, {
					local String is nxt: :nextLabel(prefix: 'eh_chk');
					:terminate(inst: IrInst:Br(target: nxt));
					curLbl: nxt;
				}, {
					:terminate(inst: IrInst:Br(target: doneLbl));
				});
			});
		});
		local IrBlock is tailBlk: :curFn:addBlock(label: doneLbl);
		:switchBlock(blk: tailBlk);
		if({ catchAllIdx >= 0 }, {
			local String is cres: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: cres, hasDst: true, retType: IrType:I1, callee: sname . '_SpecErrorHandler_' . ((catchAllIdx + 1) as String), argTypes: [IrType:Ptr, IrType:Ptr], args: ['%self', '%err']));
			:terminate(inst: IrInst:Ret(hasVal: true, val: cres, ty: IrType:I1));
		}, {
			local String is fv: :emitDefaultVal(ty: IrType:I1);
			:terminate(inst: IrInst:Ret(hasVal: true, val: fv, ty: IrType:I1));
		});
		:mod:addFunction(fn: fn);
	}

	local Function is buildMainEntry(String is entryClass){
		local IrFunction is mainFn: IrFunction:init(name: 'main', retType: IrType:I64);
		mainFn:addParam(name: '%argc', ty: IrType:I64);
		mainFn:addParam(name: '%argv', ty: IrType:Ptr);
		local IrBlock is entry: mainFn:addBlock(label: 'entry');
		:curFn: mainFn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:emitPoolEnter();

		# Raw argc/argv go into TLS slots 12/13; the pure-Spec args helper
		# reads them and constructs the map. Replaces the prelude's
		# spec_cli_args_map C-to-Spec map-construction call.
		local String is tlsArgc: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: tlsArgc, value: 12));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_tls_set_i64', argTypes: [IrType:I64, IrType:I64], args: [tlsArgc, '%argc']));
		local String is tlsArgv: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: tlsArgv, value: 13));
		local String is argvInt: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: argvInt, val: '%argv', fromType: IrType:Ptr, toType: IrType:I64));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_tls_set_i64', argTypes: [IrType:I64, IrType:I64], args: [tlsArgv, argvInt]));
		local String is argsMap: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: argsMap, hasDst: true, retType: IrType:Ptr, callee: 'CliArgs_fromGlobals', argTypes: [IrType:Ptr], args: ['null']));

		# Allocate entry object and call the resolved entry init
		local String is obj: :nextTmp();
		:emit(inst: IrInst:AllocObj(dst: obj, structName: entryClass, destroyFn: :destroyFnFor(structName: entryClass)));
		local String is initOwner: entryClass;
		if({ :entryInitOwner != '' }, {
			initOwner: :cStructName(qname: :clsQNameMap:get(key: :entryInitOwner, default: :entryInitOwner));
		});
		local String is initSuf: if({ :entryInitOverloadIndex > 0 }, { '_' . ((:entryInitOverloadIndex + 1) as String) }, { '' });
		if({ :entryInitTakesMap }, {
			local [IrType] is initArgTypes: [IrType:Ptr, IrType:Ptr];
			local [String] is initArgs: [obj, argsMap];
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: initOwner . '_init' . initSuf, argTypes: initArgTypes, args: initArgs));
		}, {
			local [IrType] is initArgTypes: [IrType:Ptr];
			local [String] is initArgs: [obj];
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: initOwner . '_init' . initSuf, argTypes: initArgTypes, args: initArgs));
		});
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_drain_async_tasks', argTypes: [], args: []));
		if({ :clsQNameMap:has(key: 'Pool') }, {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_panicPending', argTypes: [IrType:Ptr], args: ['null']));
		});
		:emitPoolExit();
		# argsMap/obj are claim-owned: the pool drain releases them (spec_pool_unclaim_addr
		# pairing) — explicit releases here would double-decrement.
		:curPoolMark: '';
		local String is zero: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: zero, value: 0));
		:terminate(inst: IrInst:Ret(hasVal: true, val: zero, ty: IrType:I64));
		:mod:addFunction(fn: mainFn);
	}

	local Function is collectAncestors(ClassInfo is cls, Map of String to Boolean is seen, Array of String is out){
		local String is selfKey: :fullClassKey(cls: cls);
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bn: cls:baseClasses:get(index: bi);
			if({ bn != '' }, {
				local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bn, clsMap: :clsMap);
				local String is bKey: :fullClassKey(cls: bcls);
				if({ bKey != selfKey && !seen:has(key: bKey) }, {
					seen:set(key: bKey, value: true);
					out:add(item: bn);
					:collectAncestors(cls: bcls, seen: seen, out: out);
				}, {
					if({ bKey == selfKey && !seen:has(key: bn) }, {
						seen:set(key: bn, value: true);
						out:add(item: bn);
					});
				});
			});
		});
	}

	local Function is buildRttiHelpers([ClassInfo] is allClasses){
		# spec_is_subclass_of(ptr %actual, ptr %target) -> i1
		local IrFunction is subFn: IrFunction:init(name: 'spec_is_subclass_of', retType: IrType:I1);
		subFn:addParam(name: '%actual', ty: IrType:Ptr);
		subFn:addParam(name: '%target', ty: IrType:Ptr);
		local IrBlock is entry: subFn:addBlock(label: 'entry');
		:curFn: subFn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:curPoolMark: '';

		local String is aNull: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: aNull, op: '==', lhs: '%actual', rhs: 'null', ty: IrType:Ptr));
		local String is tNull: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: tNull, op: '==', lhs: '%target', rhs: 'null', ty: IrType:Ptr));
		local String is eitherNull: :nextTmp();
		:emit(inst: IrInst:BinOp(dst: eitherNull, op: '|', lhs: aNull, rhs: tNull, ty: IrType:I1));
		local String is retFalseLbl: :nextLabel(prefix: 'rtti_false');
		local String is nonNullLbl: :nextLabel(prefix: 'rtti_nn');
		:terminate(inst: IrInst:CondBr(cond: eitherNull, thenLabel: retFalseLbl, elseLabel: nonNullLbl));

		local IrBlock is nnBlk: subFn:addBlock(label: nonNullLbl);
		:switchBlock(blk: nnBlk);
		local String is retTrueLbl: :nextLabel(prefix: 'rtti_true');
		local String is eqSelf: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: eqSelf, hasDst: true, retType: IrType:I1, callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%actual', '%target']));
		local String is chkAnyLbl: :nextLabel(prefix: 'rtti_any');
		:terminate(inst: IrInst:CondBr(cond: eqSelf, thenLabel: retTrueLbl, elseLabel: chkAnyLbl));

		local IrBlock is anyBlk: subFn:addBlock(label: chkAnyLbl);
		:switchBlock(blk: anyBlk);
		local Int is anyStrId: :mod:internStringLiteral(value: 'Any');
		local String is anyPtr: :nextTmp();
		:emit(inst: IrInst:GlobalAddr(dst: anyPtr, globalName: '.str.' . (anyStrId as String)));
		local String is eqAny: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: eqAny, hasDst: true, retType: IrType:I1, callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%target', anyPtr]));
		local String is chkStrLbl: :nextLabel(prefix: 'rtti_str');
		:terminate(inst: IrInst:CondBr(cond: eqAny, thenLabel: retTrueLbl, elseLabel: chkStrLbl));

		local IrBlock is strBlk: subFn:addBlock(label: chkStrLbl);
		:switchBlock(blk: strBlk);
		local Int is strStrId: :mod:internStringLiteral(value: 'Stringable');
		local String is strPtr: :nextTmp();
		:emit(inst: IrInst:GlobalAddr(dst: strPtr, globalName: '.str.' . (strStrId as String)));
		local String is eqStr: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: eqStr, hasDst: true, retType: IrType:I1, callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%target', strPtr]));
		local String is nextChkLbl: :nextLabel(prefix: 'rtti_cls');
		:terminate(inst: IrInst:CondBr(cond: eqStr, thenLabel: retTrueLbl, elseLabel: nextChkLbl));

		local IrBlock is curChkBlk: subFn:addBlock(label: nextChkLbl);
		:switchBlock(blk: curChkBlk);
		times(count: allClasses:length(), worker: local Function(Int is ci){
			local ClassInfo is cls: allClasses:get(index: ci);
			if({ !:isStdlibClass(cls: cls) || cls:baseClasses:length() > 0 }, {
				local Array of String is ancs: Array();
				:collectAncestors(cls: cls, seen: Map:init(), out: ancs);
				if({ :specBaseMap:has(key: cls:qualifiedName()) }, {
					local String is genBase: :specBaseMap:get(key: cls:qualifiedName(), default: '');
					if({ genBase != '' }, {
						ancs:add(item: genBase);
					});
				});
				if({ ancs:length() > 0 }, {
					local Int is qnId: :mod:internStringLiteral(value: cls:qualifiedName());
					local String is qnPtr: :nextTmp();
					:emit(inst: IrInst:GlobalAddr(dst: qnPtr, globalName: '.str.' . (qnId as String)));
					local String is eqCls: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: eqCls, hasDst: true, retType: IrType:I1, callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%actual', qnPtr]));
					local String is matchClsLbl: :nextLabel(prefix: 'rtti_m');
					local String is skipClsLbl: :nextLabel(prefix: 'rtti_n');
					:terminate(inst: IrInst:CondBr(cond: eqCls, thenLabel: matchClsLbl, elseLabel: skipClsLbl));

					local IrBlock is mBlk: subFn:addBlock(label: matchClsLbl);
					:switchBlock(blk: mBlk);
					times(count: ancs:length(), worker: local Function(Int is ai){
						local String is aname: ancs:get(index: ai, default: '');
						local Int is aId: :mod:internStringLiteral(value: aname);
						local String is aPtr: :nextTmp();
						:emit(inst: IrInst:GlobalAddr(dst: aPtr, globalName: '.str.' . (aId as String)));
						local String is eqAnc: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: eqAnc, hasDst: true, retType: IrType:I1, callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%target', aPtr]));
						local String is nextAncLbl: :nextLabel(prefix: 'rtti_a');
						:terminate(inst: IrInst:CondBr(cond: eqAnc, thenLabel: retTrueLbl, elseLabel: nextAncLbl));
						local IrBlock is aBlk: subFn:addBlock(label: nextAncLbl);
						:switchBlock(blk: aBlk);
					});
					:terminate(inst: IrInst:Br(target: skipClsLbl));

					curChkBlk: subFn:addBlock(label: skipClsLbl);
					:switchBlock(blk: curChkBlk);
				});
			});
		});
		:terminate(inst: IrInst:Br(target: retFalseLbl));

		local IrBlock is trueBlk: subFn:addBlock(label: retTrueLbl);
		:switchBlock(blk: trueBlk);
		local String is tVal: :nextTmp();
		:emit(inst: IrInst:ConstBool(dst: tVal, value: true));
		:terminate(inst: IrInst:Ret(hasVal: true, val: tVal, ty: IrType:I1));

		local IrBlock is falseBlk: subFn:addBlock(label: retFalseLbl);
		:switchBlock(blk: falseBlk);
		local String is fVal: :nextTmp();
		:emit(inst: IrInst:ConstBool(dst: fVal, value: false));
		:terminate(inst: IrInst:Ret(hasVal: true, val: fVal, ty: IrType:I1));
		:mod:addFunction(fn: subFn);

		# spec_cast_check(ptr %obj, ptr %target) -> ptr
		local Int is nullScalarStrId: :mod:internStringLiteral(value: 'null/scalar');
		local IrFunction is ccFn: IrFunction:init(name: 'spec_cast_check', retType: IrType:Ptr);
		ccFn:addParam(name: '%obj', ty: IrType:Ptr);
		ccFn:addParam(name: '%target', ty: IrType:Ptr);
		local IrBlock is ccEntry: ccFn:addBlock(label: 'entry');
		:curFn: ccFn;
		:switchBlock(blk: ccEntry);
		:tmpCounter: 0;
		:lblCounter: 0;
		local String is objAddr: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: objAddr, val: '%obj', fromType: IrType:Ptr, toType: IrType:I64));
		local String is minObjAddr: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: minObjAddr, value: 4096));
		local String is isBadPtr: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: isBadPtr, op: 'u<', lhs: objAddr, rhs: minObjAddr, ty: IrType:I64));
		local String is ccNullLbl: :nextLabel(prefix: 'cc_null');
		local String is ccChkLbl: :nextLabel(prefix: 'cc_chk');
		:terminate(inst: IrInst:CondBr(cond: isBadPtr, thenLabel: ccNullLbl, elseLabel: ccChkLbl));

		local IrBlock is ccNullBlk: ccFn:addBlock(label: ccNullLbl);
		:switchBlock(blk: ccNullBlk);
		local String is nsPtr: :nextTmp();
		:emit(inst: IrInst:GlobalAddr(dst: nsPtr, globalName: '.str.' . (nullScalarStrId as String)));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_panic_cast', argTypes: [IrType:Ptr, IrType:Ptr], args: [nsPtr, '%target']));
		:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));

		local IrBlock is ccChkBlk: ccFn:addBlock(label: ccChkLbl);
		:switchBlock(blk: ccChkBlk);
		local String is actualType: :nextTmp();
		:emit(inst: IrInst:Load(dst: actualType, slot: '%obj', ty: IrType:Ptr));
		local String is ok: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: ok, hasDst: true, retType: IrType:I1, callee: 'spec_is_subclass_of', argTypes: [IrType:Ptr, IrType:Ptr], args: [actualType, '%target']));
		local String is ccOkLbl: :nextLabel(prefix: 'cc_ok');
		local String is ccFailLbl: :nextLabel(prefix: 'cc_fail');
		:terminate(inst: IrInst:CondBr(cond: ok, thenLabel: ccOkLbl, elseLabel: ccFailLbl));

		local IrBlock is ccFailBlk: ccFn:addBlock(label: ccFailLbl);
		:switchBlock(blk: ccFailBlk);
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_panic_cast', argTypes: [IrType:Ptr, IrType:Ptr], args: [actualType, '%target']));
		:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));

		local IrBlock is ccOkBlk: ccFn:addBlock(label: ccOkLbl);
		:switchBlock(blk: ccOkBlk);
		:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));
		:mod:addFunction(fn: ccFn);

		# spec_ptr_check(ptr %obj, ptr %target) -> ptr (for Any -> Buf/Array/Map downcasts)
		local IrFunction is pcFn: IrFunction:init(name: 'spec_ptr_check', retType: IrType:Ptr);
		pcFn:addParam(name: '%obj', ty: IrType:Ptr);
		pcFn:addParam(name: '%target', ty: IrType:Ptr);
		local IrBlock is pcEntry: pcFn:addBlock(label: 'entry');
		:curFn: pcFn;
		:switchBlock(blk: pcEntry);
		:tmpCounter: 0;
		:lblCounter: 0;
		local String is pcAddr: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: pcAddr, val: '%obj', fromType: IrType:Ptr, toType: IrType:I64));
		local String is pcMinAddr: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: pcMinAddr, value: 4096));
		local String is pcBad: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: pcBad, op: 'u<', lhs: pcAddr, rhs: pcMinAddr, ty: IrType:I64));
		local String is pcFailLbl: :nextLabel(prefix: 'pc_fail');
		local String is pcOkLbl: :nextLabel(prefix: 'pc_ok');
		:terminate(inst: IrInst:CondBr(cond: pcBad, thenLabel: pcFailLbl, elseLabel: pcOkLbl));

		local IrBlock is pcFailBlk: pcFn:addBlock(label: pcFailLbl);
		:switchBlock(blk: pcFailBlk);
		local String is pcNsPtr: :nextTmp();
		:emit(inst: IrInst:GlobalAddr(dst: pcNsPtr, globalName: '.str.' . (nullScalarStrId as String)));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_panic_cast', argTypes: [IrType:Ptr, IrType:Ptr], args: [pcNsPtr, '%target']));
		:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));

		local IrBlock is pcOkBlk: pcFn:addBlock(label: pcOkLbl);
		:switchBlock(blk: pcOkBlk);
		:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));
		:mod:addFunction(fn: pcFn);
	}

	Function of Type is methodReturnTypeNode(Type is mt){
		if({ mt:name == 'Function' }, {
			if({ mt:params:length() > 0 }, {
				return mt:params:get(index: 0);
			});
			return Type:init(name: 'Void');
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

	local Function is emitFieldDefaults(ClassInfo is cls, Map of String to Boolean is seen){
		local String is clsKey: '@cls:' . :fullClassKey(cls: cls);
		if({ seen:has(key: clsKey) }, { return; });
		seen:set(key: clsKey, value: true);
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local Boolean is isEnclosing: cls:outerName != '' && (cls:outerName == bname || cls:outerName:endsWith(suffix: ':' . bname));
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: :clsMap);
			if({ :fullClassKey(cls: bcls) != :fullClassKey(cls: cls) }, {
				local Boolean is bIsEnum: false;
				times(count: bcls:baseClasses:length(), worker: local Function(Int is ebi){
					if({ bcls:baseClasses:get(index: ebi) == 'Enum' }, { bIsEnum: true; });
				});
				if({ !isEnclosing || bIsEnum }, {
					:emitFieldDefaults(cls: bcls, seen: seen);
				});
			});
		});
		local IrStruct is st: :mod:findStruct(name: :currentClass);
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' && !m:hasModifier(kw: Keyword:HELD) && m:hasInit && !:isLazyCallExpr(expr: m:initExpr) }, {
				local Int is fidx: st:fieldIndex(name: m:name);
				if({ fidx >= 0 }, {
					local IrType is fty: st:fieldTypes:get(index: fidx);
					local String is ptr: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: ptr, objPtr: '%self', structName: :currentClass, fieldIndex: fidx));
					local String is prevMapK: :expectedMapKeyType;
					local String is prevMapV: :expectedMapValType;
					if({ m:memberType:name == 'Map' && m:memberType:params:length() >= 1 }, {
						local Type is mkp0: m:memberType:params:get(index: 0);
						:expectedMapKeyType: mkp0:name;
						if({ m:memberType:params:length() >= 2 }, {
							local Type is mkp1: m:memberType:params:get(index: 1);
							:expectedMapValType: mkp1:name;
						});
					});
					local String is val: :lowerExpr(expr: m:initExpr);
					:expectedMapKeyType: prevMapK;
					:expectedMapValType: prevMapV;
					local IrType is vty: :irTypeForSem(st: m:initExpr:getSemType());
					if({ m:memberType:isUnion() }, {
						val: :emitPackUnionIfNeeded(val: val, valTy: vty, srcSem: m:initExpr:getSemType(), targetSem: SemTypes:fromAstType(t: m:memberType));
						vty: IrType:Ptr;
					});
					val: :castIfNeeded(val: val, fromTy: vty, toTy: fty);
					if({ m:hasModifier(kw: Keyword:MERGE) && seen:has(key: m:name) }, {
						local String is oldF: :nextTmp();
						:emit(inst: IrInst:Load(dst: oldF, slot: ptr, ty: IrType:Ptr));
						local String is fTypeName: m:memberType:name;
						local String is fQName: :clsQNameMap:get(key: fTypeName, default: fTypeName);
						local String is fStruct: :cStructName(qname: fQName);
						local String is mergeCallee: fStruct . '_merge';
						if({ !:methodParams:has(key: mergeCallee) }, {
							local String is inheritedMerge: :findParentMethodImpl(clsName: fQName, methodName: 'merge', suffix: '');
							if({ inheritedMerge != '' }, {
								mergeCallee: inheritedMerge;
							});
						});
						local String is isNull: :nextTmp();
						:emit(inst: IrInst:Cmp(dst: isNull, op: '==', ty: IrType:Ptr, lhs: oldF, rhs: 'null'));
						local String is doMergeLbl: :nextLabel(prefix: 'fmerge_call');
						local String is doStoreLbl: :nextLabel(prefix: 'fmerge_store');
						local String is doneLbl: :nextLabel(prefix: 'fmerge_done');
						:terminate(inst: IrInst:CondBr(cond: isNull, thenLabel: doStoreLbl, elseLabel: doMergeLbl));
						local IrBlock is doMergeBlk: :curFn:addBlock(label: doMergeLbl);
						:switchBlock(blk: doMergeBlk);
						:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: mergeCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [oldF, val]));
						:terminate(inst: IrInst:Br(target: doneLbl));
						local IrBlock is doStoreBlk: :curFn:addBlock(label: doStoreLbl);
						:switchBlock(blk: doStoreBlk);
						if({ st:fieldIsArc:get(index: fidx) && val != '' && val != 'null' }, {
							:emit(inst: IrInst:Retain(val: val));
						});
						:emit(inst: IrInst:Store(slot: ptr, val: val, ty: fty));
						:terminate(inst: IrInst:Br(target: doneLbl));
						local IrBlock is doneBlk: :curFn:addBlock(label: doneLbl);
						:switchBlock(blk: doneBlk);
					}, {
						if({ st:fieldIsArc:get(index: fidx) }, {
							if({ val != '' && val != 'null' }, {
								:emit(inst: IrInst:Retain(val: val));
							});
							if({ seen:has(key: m:name) }, {
								local String is oldF: :nextTmp();
								:emit(inst: IrInst:Load(dst: oldF, slot: ptr, ty: IrType:Ptr));
								:emitClaimPool(val: oldF);
							});
						}, {
							:emitStoreAnyFieldArc(objPtr: '%self', sname: :currentClass, st: st, fieldName: m:name, fPtr: ptr, newVal: val, valExpr: m:initExpr);
						});
						seen:set(key: m:name, value: true);
						:emit(inst: IrInst:Store(slot: ptr, val: val, ty: fty));
					});
				});
			}, {
				if({ m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' && !m:hasModifier(kw: Keyword:HELD) && !m:hasInit && !seen:has(key: m:name) }, {
					local Int is fidx0: st:fieldIndex(name: m:name);
					if({ fidx0 >= 0 }, {
						local IrType is fty0: st:fieldTypes:get(index: fidx0);
						local String is ptr0: :nextTmp();
						:emit(inst: IrInst:FieldPtr(dst: ptr0, objPtr: '%self', structName: :currentClass, fieldIndex: fidx0));
						local String is defVal0: :emitDefaultVal(ty: fty0);
						if({ m:memberType:name == 'String' || m:memberType:name == 'Str' }, {
							defVal0: :nextTmp();
							local Int is esid0: :mod:internStringLiteral(value: '');
							:emit(inst: IrInst:ConstString(dst: defVal0, strId: esid0));
							:emit(inst: IrInst:Retain(val: defVal0));
						});
						seen:set(key: m:name, value: true);
						:emit(inst: IrInst:Store(slot: ptr0, val: defVal0, ty: fty0));
					});
				});
			});
		});
	}

	local Function is registerClassMetaAndHeld(IrStruct is st, ClassInfo is cls, String is sname){
		local Boolean is hasInitMember: false;
		local Boolean is hasZeroArgInit: false;
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) }, {
				local IrType is hty: :irTypeFor(specType: m:memberType:name);
				if({ hty == IrType:Void }, { hty: IrType:Ptr; });
				local String is valGlob: '.held_val.' . sname . '.' . m:name;
				local String is initGlob: '.held_init.' . sname . '.' . m:name;
				:mod:addGlobal(name: valGlob, ty: hty, initVal: 'zeroinitializer');
				:mod:addGlobal(name: initGlob, ty: IrType:I64, initVal: '0');
				:heldFields:set(key: sname . ':' . m:name, value: sname);
				:heldFields:set(key: cls:name . ':' . m:name, value: sname);
				:heldFieldTypes:set(key: sname . ':' . m:name, value: m:memberType);
				st:heldNames:push(item: m:name);
				st:heldGetters:push(item: sname . '_' . m:name . '__ensure');
			});
			if({ m:kind == MemberKind:METHOD }, {
				if({ m:hasModifier(kw: Keyword:HELD) }, {
					:heldMethods:set(key: sname . '_' . m:name, value: true);
					if({ m:name == 'resolveHeld' }, {
						:heldResolvers:set(key: sname, value: sname);
						:heldResolvers:set(key: cls:name, value: sname);
						:heldResolverRetTypes:set(key: sname, value: :methodReturnTypeNode(mt: m:memberType));
					});
					st:heldNames:push(item: m:name);
					st:heldGetters:push(item: 'null');
				}, {
					if({ m:name == 'init' }, {
						hasInitMember: true;
						if({ m:params:length() == 0 }, { hasZeroArgInit: true; });
					});
					local Int is flags: 0;
					if({ m:memberType:name == 'Void' }, { flags: flags + 1; });
					if({ m:params:length() == 0 }, { flags: flags + 2; });
					if({ m:memberType:name == 'Function' && m:memberType:params:length() == 0 }, { flags: flags + 4; });
					st:metaMethodNames:push(item: m:name);
					if({ :bindings:isSysinternal(cls: cls) && m:body:length() == 0 }, {
						st:metaMethodFns:push(item: 'null');
					}, {
						st:metaMethodFns:push(item: sname . '_' . m:name);
					});
					st:metaMethodFlags:push(item: flags);
					st:metaMethodLines:push(item: m:line);
				});
			});
		});
		if({ (!hasInitMember || hasZeroArgInit) && !:bindings:isSysinternal(cls: cls) && cls:baseClass != 'Enum' }, {
			st:constructFn: sname . '__spec_construct';
		});
	}

	local Function is buildConstructHelper(ClassInfo is cls, String is sname, String is ctorFn){
		local IrFunction is fn: IrFunction:init(name: ctorFn, retType: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		local String is obj: :nextTmp();
		:emit(inst: IrInst:AllocObj(dst: obj, structName: sname, destroyFn: :destroyFnFor(structName: sname)));
		local Boolean is hasZeroInit: false;
		local Boolean is hasAnyInit: false;
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name == 'init' }, {
				hasAnyInit: true;
				if({ m:params:length() == 0 }, {
					hasZeroInit: true;
				});
			});
		});
		if({ hasZeroInit || !hasAnyInit }, {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: sname . '_init', argTypes: [IrType:Ptr], args: [obj]));
		});
		:terminate(inst: IrInst:Ret(hasVal: true, val: obj, ty: IrType:Ptr));
		:mod:addFunction(fn: fn);
	}

	local Function is buildDefaultInit(ClassInfo is cls, String is sname, String is initFn){
		local IrFunction is fn: IrFunction:init(name: initFn, retType: IrType:Void);
		fn:addParam(name: '%self', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:localSlots: Map:init();
		:localTypes: Map:init();
		:localIsArc: Map:init();
		:localSpecTypes: Map:init();
		:boxedLocals: Map:init();
		:capturedNames: Map:init();
		:ownedSlots: [];
		:curPoolMark: '';
		:emitFieldDefaults(cls: cls, seen: Map:init());
		:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		:mod:addFunction(fn: fn);
	}

	local Function is buildHeldEnsure(String is sname, Member is m){
		local IrType is hty: :irTypeFor(specType: m:memberType:name);
		if({ hty == IrType:Void }, { hty: IrType:Ptr; });
		local String is fnName: sname . '_' . m:name . '__ensure';
		local IrFunction is fn: IrFunction:init(name: fnName, retType: hty);
		fn:sourceFile: :currentSourceFile;
		fn:line: m:line;
		:currentLine: m:line;
		:currentMethod: m:name . '__ensure';
		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:localSlots: Map:init();
		:localTypes: Map:init();
		:localIsArc: Map:init();
		:localSpecTypes: Map:init();
		:boxedLocals: Map:init();
		:capturedNames: Map:init();
		:ownedSlots: [];
		local Type is retTypeNodeM: :methodReturnTypeNode(mt: m:memberType);
		:curFnRetIsArc: :isArcTypeNode(t: retTypeNodeM);
		:curFnRetSem: SemTypes:fromAstType(t: retTypeNodeM);
		:localSemTypes: Map:init();
		:emitPoolEnter();

		local String is valGlob: '@.held_val.' . sname . '.' . m:name;
		local String is initGlob: '@.held_init.' . sname . '.' . m:name;
		local String is stateAddr: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: stateAddr, val: initGlob, fromType: IrType:Ptr, toType: IrType:I64));
		local String is zeroVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: zeroVal, value: 0));
		local String is oneVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: oneVal, value: 1));
		local String is twoVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: twoVal, value: 2));

		local String is fastState: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: fastState, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]));
		local String is isReady: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: isReady, op: '==', lhs: fastState, rhs: twoVal, ty: IrType:I64));

		local String is casLbl: :nextLabel(prefix: 'held_cas');
		local String is initLbl: :nextLabel(prefix: 'held_init');
		local String is waitLbl: :nextLabel(prefix: 'held_wait');
		local String is doneLbl: :nextLabel(prefix: 'held_done');
		:terminate(inst: IrInst:CondBr(cond: isReady, thenLabel: doneLbl, elseLabel: casLbl));

		local IrBlock is casBlk: fn:addBlock(label: casLbl);
		:switchBlock(blk: casBlk);
		local String is wonCas: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: wonCas, hasDst: true, retType: IrType:I1, callee: '__spec_mem_atomic_cas_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [stateAddr, zeroVal, oneVal]));
		:terminate(inst: IrInst:CondBr(cond: wonCas, thenLabel: initLbl, elseLabel: waitLbl));

		local IrBlock is initBlk: fn:addBlock(label: initLbl);
		:switchBlock(blk: initBlk);
		if({ m:hasInit }, {
			local String is prevMapK: :expectedMapKeyType;
			local String is prevMapV: :expectedMapValType;
			if({ m:memberType:name == 'Map' && m:memberType:params:length() >= 1 }, {
				local Type is kp: m:memberType:params:get(index: 0);
				:expectedMapKeyType: kp:name;
				if({ m:memberType:params:length() >= 2 }, {
					local Type is vp: m:memberType:params:get(index: 1);
					:expectedMapValType: vp:name;
				});
			});
			local String is iv: :lowerExpr(expr: m:initExpr);
			:expectedMapKeyType: prevMapK;
			:expectedMapValType: prevMapV;
			if({ iv == '' }, {
				if({ hty == IrType:Ptr }, {
					:addError(msg: 'Held field initializer for ' . sname . ':' . m:name . ' lowered to empty value.');
				});
				iv: :emitDefaultVal(ty: hty);
			});
			if({ hty == IrType:Ptr && iv != 'null' }, {
				:emit(inst: IrInst:Retain(val: iv));
				:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_mark_immortal', argTypes: [IrType:Ptr], args: [iv]));
			});
			:emit(inst: IrInst:Store(slot: valGlob, val: iv, ty: hty));
		});
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoVal]));
		:terminate(inst: IrInst:Br(target: doneLbl));

		local IrBlock is waitBlk: fn:addBlock(label: waitLbl);
		:switchBlock(blk: waitBlk);
		local String is waitState: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: waitState, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]));
		local String is waitDone: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: waitDone, op: '==', lhs: waitState, rhs: twoVal, ty: IrType:I64));
		:terminate(inst: IrInst:CondBr(cond: waitDone, thenLabel: doneLbl, elseLabel: waitLbl));

		local IrBlock is doneBlk: fn:addBlock(label: doneLbl);
		:switchBlock(blk: doneBlk);
		local String is res: :nextTmp();
		:emit(inst: IrInst:Load(dst: res, slot: valGlob, ty: hty));
		if({ hty == IrType:Ptr }, {
			:emit(inst: IrInst:Retain(val: res));
		});
		:emitPoolExit();
		:curPoolMark: '';
		:terminate(inst: IrInst:Ret(hasVal: true, val: res, ty: hty));
		:mod:addFunction(fn: fn);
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

	local Function is emitStoreAnyFieldArc(String is objPtr, String is sname, IrStruct is st, String is fieldName, String is fPtr, String is newVal, Expression is valExpr){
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
		local IrBlock is relBlk: :curFn:addBlock(label: relLbl);
		:switchBlock(blk: relBlk);
		local String is oldVal: :nextTmp();
		:emit(inst: IrInst:Load(dst: oldVal, slot: fPtr, ty: IrType:Ptr));
		if({ :curPoolMark != '' }, {
			:emitClaimPool(val: oldVal);
		}, {
			:emit(inst: IrInst:Release(val: oldVal));
		});
		:terminate(inst: IrInst:Br(target: doneLbl));
		local IrBlock is doneBlk: :curFn:addBlock(label: doneLbl);
		:switchBlock(blk: doneBlk);
		local String is tagConst: :nextTmp();
		:emit(inst: IrInst:ConstBool(dst: tagConst, value: newIsArc));
		:emit(inst: IrInst:Store(slot: tagPtr, val: tagConst, ty: IrType:I1));
	}

	local Function is buildUnitVariantSingleton(String is varStruct){
		local String is valGlobName: '.uvar_val.' . varStruct;
		local String is initGlobName: '.uvar_init.' . varStruct;
		:mod:addGlobal(name: valGlobName, ty: IrType:Ptr, initVal: 'null');
		:mod:addGlobal(name: initGlobName, ty: IrType:I64, initVal: '0');

		local IrFunction is fn: IrFunction:init(name: varStruct . '__singleton', retType: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:curPoolMark: '';

		local String is valGlob: '@' . valGlobName;
		local String is initGlob: '@' . initGlobName;
		local String is stateAddr: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: stateAddr, val: initGlob, fromType: IrType:Ptr, toType: IrType:I64));
		local String is zeroVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: zeroVal, value: 0));
		local String is oneVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: oneVal, value: 1));
		local String is twoVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: twoVal, value: 2));

		local String is fastState: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: fastState, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]));
		local String is isReady: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: isReady, op: '==', lhs: fastState, rhs: twoVal, ty: IrType:I64));

		local String is casLbl: :nextLabel(prefix: 'uv_cas');
		local String is initLbl: :nextLabel(prefix: 'uv_init');
		local String is waitLbl: :nextLabel(prefix: 'uv_wait');
		local String is doneLbl: :nextLabel(prefix: 'uv_done');
		:terminate(inst: IrInst:CondBr(cond: isReady, thenLabel: doneLbl, elseLabel: casLbl));

		local IrBlock is casBlk: fn:addBlock(label: casLbl);
		:switchBlock(blk: casBlk);
		local String is wonCas: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: wonCas, hasDst: true, retType: IrType:I1, callee: '__spec_mem_atomic_cas_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [stateAddr, zeroVal, oneVal]));
		:terminate(inst: IrInst:CondBr(cond: wonCas, thenLabel: initLbl, elseLabel: waitLbl));

		local IrBlock is initBlk: fn:addBlock(label: initLbl);
		:switchBlock(blk: initBlk);
		local String is obj: :nextTmp();
		:emit(inst: IrInst:AllocObj(dst: obj, structName: varStruct, destroyFn: :destroyFnFor(structName: varStruct)));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: varStruct . '_init', argTypes: [IrType:Ptr], args: [obj]));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_mark_immortal', argTypes: [IrType:Ptr], args: [obj]));
		:emit(inst: IrInst:Store(slot: valGlob, val: obj, ty: IrType:Ptr));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoVal]));
		:terminate(inst: IrInst:Br(target: doneLbl));

		local IrBlock is waitBlk: fn:addBlock(label: waitLbl);
		:switchBlock(blk: waitBlk);
		local String is waitState: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: waitState, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]));
		local String is waitDone: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: waitDone, op: '==', lhs: waitState, rhs: twoVal, ty: IrType:I64));
		:terminate(inst: IrInst:CondBr(cond: waitDone, thenLabel: doneLbl, elseLabel: waitLbl));

		local IrBlock is doneBlk: fn:addBlock(label: doneLbl);
		:switchBlock(blk: doneBlk);
		local String is res: :nextTmp();
		:emit(inst: IrInst:Load(dst: res, slot: valGlob, ty: IrType:Ptr));
		:terminate(inst: IrInst:Ret(hasVal: true, val: res, ty: IrType:Ptr));
		:mod:addFunction(fn: fn);
	}

	local Function is buildLazyFieldEnsure(ClassInfo is cls, String is sname, Member is m){
		local IrStruct is st: :mod:findStruct(name: sname);
		local Int is valIdx: st:fieldIndex(name: m:name);
		local Int is stateIdx: st:fieldIndex(name: '_lazy_state_' . m:name);
		if({ valIdx < 0 || stateIdx < 0 }, { return; });
		local IrType is fty: st:fieldTypes:get(index: valIdx);
		local Boolean is fIsArc: st:fieldIsArc:get(index: valIdx);
		local String is fnName: sname . '_' . m:name . '__lazy_init';
		local IrFunction is fn: IrFunction:init(name: fnName, retType: fty);
		fn:sourceFile: cls:sourceFile;
		fn:line: m:line;
		:currentLine: m:line;
		:currentMethod: m:name . '__lazy_init';
		fn:addParam(name: '%self', ty: IrType:Ptr);

		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:localSlots: Map:init();
		:localTypes: Map:init();
		:localIsArc: Map:init();
		:localSpecTypes: Map:init();
		:boxedLocals: Map:init();
		:capturedNames: Map:init();
		:ownedSlots: [];
		:resetScopes();

		local Map of String to Boolean is decls: Map:init();
		:collectDeclNamesInExpr(expr: m:initExpr, decls: decls);
		:collectAllAnonCapturesInExpr(expr: m:initExpr, decls: decls, out: :capturedNames);
		:curFnRetIsArc: false;
		:curFnUsesDefer: false;
		:curFnDeferExitRan: false;
		:emitPoolEnter();

		:localSlots:set(key: ':', value: '%self_slot');
		:localTypes:set(key: ':', value: IrType:Ptr);
		:localIsArc:set(key: ':', value: !:isUnmanagedClass);
		:localSpecTypes:set(key: ':', value: sname);
		:emit(inst: IrInst:Alloca(slot: '%self_slot', ty: IrType:Ptr));
		:emit(inst: IrInst:Store(slot: '%self_slot', val: '%self', ty: IrType:Ptr));

		local String is valPtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: valPtr, objPtr: '%self', structName: sname, fieldIndex: valIdx));
		local String is statePtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: statePtr, objPtr: '%self', structName: sname, fieldIndex: stateIdx));
		local String is stateAddr: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: stateAddr, val: statePtr, fromType: IrType:Ptr, toType: IrType:I64));

		local String is zeroVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: zeroVal, value: 0));
		local String is oneVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: oneVal, value: 1));
		local String is twoVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: twoVal, value: 2));

		local String is wonCas: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: wonCas, hasDst: true, retType: IrType:I1, callee: '__spec_mem_atomic_cas_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [stateAddr, zeroVal, oneVal]));

		local String is evalLbl: :nextLabel(prefix: 'lazy_eval');
		local String is waitLbl: :nextLabel(prefix: 'lazy_wait');
		local String is doneLbl: :nextLabel(prefix: 'lazy_done');
		:terminate(inst: IrInst:CondBr(cond: wonCas, thenLabel: evalLbl, elseLabel: waitLbl));

		local IrBlock is evalBlk: fn:addBlock(label: evalLbl);
		:switchBlock(blk: evalBlk);
		local String is resetSlot: '%lazy_reset_addr_' . (:tmpCounter as String);
		:emit(inst: IrInst:Alloca(slot: resetSlot, ty: IrType:I64));
		:emit(inst: IrInst:Store(slot: resetSlot, val: stateAddr, ty: IrType:I64));
		:curLazyStateResetSlot: resetSlot;
		local String is prevMapK: :expectedMapKeyType;
		local String is prevMapV: :expectedMapValType;
		if({ m:memberType:name == 'Map' && m:memberType:params:length() >= 1 }, {
			local Type is mkp0: m:memberType:params:get(index: 0);
			:expectedMapKeyType: mkp0:name;
			if({ m:memberType:params:length() >= 2 }, {
				local Type is mkp1: m:memberType:params:get(index: 1);
				:expectedMapValType: mkp1:name;
			});
		});
		local String is iv: :lowerLazyBodyVal(blkExpr: :getLazyBodyExpr(expr: m:initExpr), expectedTy: fty);
		:expectedMapKeyType: prevMapK;
		:expectedMapValType: prevMapV;
		if({ iv == '' }, {
			if({ fty == IrType:Ptr }, {
				:addError(msg: 'Lazy field initializer for ' . sname . ':' . m:name . ' lowered to empty value.');
			});
			iv: :emitDefaultVal(ty: fty);
		});
		:curLazyStateResetSlot: '';
		if({ fIsArc && iv != '' && iv != 'null' }, {
			:emit(inst: IrInst:Retain(val: iv));
		});
		:emit(inst: IrInst:Store(slot: valPtr, val: iv, ty: fty));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoVal]));
		:terminate(inst: IrInst:Br(target: doneLbl));

		local IrBlock is waitBlk: fn:addBlock(label: waitLbl);
		:switchBlock(blk: waitBlk);
		local String is curState: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: curState, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]));
		local String is isDone: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: isDone, op: '==', lhs: curState, rhs: twoVal, ty: IrType:I64));
		:terminate(inst: IrInst:CondBr(cond: isDone, thenLabel: doneLbl, elseLabel: waitLbl));

		local IrBlock is doneBlk: fn:addBlock(label: doneLbl);
		:switchBlock(blk: doneBlk);
		local String is res: :nextTmp();
		:emit(inst: IrInst:Load(dst: res, slot: valPtr, ty: fty));
		:emitReleaseOwnedLocals();
		:emitPoolExit();
		:curPoolMark: '';
		:terminate(inst: IrInst:Ret(hasVal: true, val: res, ty: fty));
		:mod:addFunction(fn: fn);
	}

	local Function of String is findParentMethodImpl(String is clsName, String is methodName, String is suffix){
		local String is lookupKey: clsName;
		if({ !:clsMap:has(key: lookupKey) && :structToQName:has(key: lookupKey) }, {
			lookupKey: :structToQName:get(key: lookupKey, default: lookupKey);
		});
		if({ !:clsMap:has(key: lookupKey) }, { return ''; });
		local ClassInfo is cls: :clsMap:get(key: lookupKey, default: ClassInfo(name: '', baseClass: '', members: []));
		local String is found: '';
		local Int is bi: 0;
		while({ found == '' && bi < cls:baseClasses:length() }, {
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: :clsMap);
			if({ :fullClassKey(cls: bcls) != :fullClassKey(cls: cls) }, {
				local Int is mi: 0;
				while({ found == '' && mi < bcls:members:length() }, {
					local Member is m: bcls:members:get(index: mi);
					if({ m:kind == MemberKind:METHOD && m:name == methodName && !m:hasModifier(kw: Keyword:HELD) }, {
						found: :irStructNameForClass(cls: bcls) . '_' . methodName . suffix;
					});
					mi++;
				});
				if({ found == '' }, {
					found: :findParentMethodImpl(clsName: :irStructNameForClass(cls: bcls), methodName: methodName, suffix: suffix);
				});
			});
			bi++;
		});
		if({ found == '' && cls:baseClasses:length() == 0 && cls:name != 'Class' && cls:name != 'Any' && :clsMap:has(key: 'Class') }, {
			local ClassInfo is rootCls: :clsMap:get(key: 'Class', default: ClassInfo(name: '', baseClass: '', members: []));
			local Int is rmi: 0;
			while({ found == '' && rmi < rootCls:members:length() }, {
				local Member is rm: rootCls:members:get(index: rmi);
				if({ rm:kind == MemberKind:METHOD && rm:name == methodName && !rm:hasModifier(kw: Keyword:HELD) }, {
					found: :irStructNameForClass(cls: rootCls) . '_' . methodName . suffix;
				});
				rmi++;
			});
		});
		return found;
	}

	local Function of String is findHeldResolver(String is clsName){
		local String is qn: '' . clsName;
		if({ :clsQNameMap:has(key: clsName) }, {
			qn: :clsQNameMap:get(key: clsName, default: '');
		});
		local String is sn: :cStructName(qname: qn);
		if({ :heldResolvers:has(key: sn) }, {
			return :heldResolvers:get(key: sn, default: '');
		});
		if({ !:clsMap:has(key: qn) }, { return ''; });
		local ClassInfo is cls: :clsMap:get(key: qn, default: ClassInfo(name: '', baseClass: '', members: []));
		local String is found: '';
		local Int is bi: 0;
		while({ found == '' && bi < cls:baseClasses:length() }, {
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: :clsMap);
			if({ :fullClassKey(cls: bcls) != :fullClassKey(cls: cls) }, {
				found: :findHeldResolver(clsName: :irStructNameForClass(cls: bcls));
			});
			bi++;
		});
		return found;
	}

	local Function is buildHeldResolvers(){
		local Array of String is rKeys: :heldResolverRetTypes:keys();
		times(count: rKeys:length(), worker: local Function(Int is ri){
			local String is rSym: rKeys:get(index: ri, default: '');
			local Type is retTypeNode: :heldResolverRetTypes:get(key: rSym, default: Type:EMPTY);
			local IrType is resTy: :irTypeForNode(t: retTypeNode);
			if({ resTy == IrType:Void }, { resTy: IrType:Ptr; });
			local Boolean is resArc: :isArcTypeNode(t: retTypeNode);

			# 1. Missing callback: static void* missing(void* env)
			local IrFunction is missFn: IrFunction:init(name: rSym . '_held_missing_fn', retType: resTy);
			missFn:addParam(name: '%env', ty: IrType:Ptr);
			local IrBlock is mEntry: missFn:addBlock(label: 'entry');
			:curFn: missFn;
			:switchBlock(blk: mEntry);
			:tmpCounter: 0;
			:lblCounter: 0;
			:curPoolMark: '';
			local Int is pPreId: :mod:internStringLiteral(value: "No held member '");
			local String is pPre: :nextTmp();
			:emit(inst: IrInst:ConstString(dst: pPre, strId: pPreId));
			local String is pMid: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: pMid, hasDst: true, retType: IrType:Ptr, callee: 'spec_string_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [pPre, '%env']));
			local Int is pSufId: :mod:internStringLiteral(value: "' on " . rSym);
			local String is pSuf: :nextTmp();
			:emit(inst: IrInst:ConstString(dst: pSuf, strId: pSufId));
			local String is pMsg: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: pMsg, hasDst: true, retType: IrType:Ptr, callee: 'spec_string_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [pMid, pSuf]));
			local String is pCstr: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: pCstr, hasDst: true, retType: IrType:Ptr, callee: 'spec_buf_to_cstring', argTypes: [IrType:Ptr], args: [pMsg]));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_panic', argTypes: [IrType:Ptr], args: [pCstr]));
			local String is mDef: :emitDefaultVal(ty: resTy);
			:terminate(inst: IrInst:Ret(hasVal: true, val: mDef, ty: resTy));
			:mod:addFunction(fn: missFn);

			# 2. Cache global + resolver wrapper: rSym_held_resolve(ptr %p_name)
			local String is cacheGlob: '.held_cache.' . rSym;
			:mod:addGlobal(name: cacheGlob, ty: IrType:Ptr, initVal: 'null');
			local IrFunction is fn: IrFunction:init(name: rSym . '_held_resolve', retType: resTy);
			fn:addParam(name: '%p_name', ty: IrType:Ptr);
			local IrBlock is entry: fn:addBlock(label: 'entry');
			:curFn: fn;
			:switchBlock(blk: entry);
			:tmpCounter: 0;
			:lblCounter: 0;
			:localSlots: Map:init();
			:localTypes: Map:init();
			:localIsArc: Map:init();
			:localSpecTypes: Map:init();
			:boxedLocals: Map:init();
			:capturedNames: Map:init();
			:ownedSlots: [];
			:curFnRetIsArc: resArc;
			:emitPoolEnter();

			local String is cache0: :nextTmp();
			:emit(inst: IrInst:Load(dst: cache0, slot: '@' . cacheGlob, ty: IrType:Ptr));
			local String is needInit: :nextTmp();
			:emit(inst: IrInst:Cmp(dst: needInit, op: '==', lhs: cache0, rhs: 'null', ty: IrType:Ptr));
			local String is mkLbl: :nextLabel(prefix: 'hcache_mk');
			local String is chkLbl: :nextLabel(prefix: 'hcache_chk');
			:terminate(inst: IrInst:CondBr(cond: needInit, thenLabel: mkLbl, elseLabel: chkLbl));

			local IrBlock is mkBlk: fn:addBlock(label: mkLbl);
			:switchBlock(blk: mkBlk);
			local String is kk: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: kk, value: 0));
			local String is vk: :nextTmp();
			local Int is vkVal: 0;
			if({ resArc }, { vkVal: 1; });
			:emit(inst: IrInst:ConstInt(dst: vk, value: vkVal));
			local String is newMap: :nextTmp();
			:emit(inst: IrInst:AllocObj(dst: newMap, structName: 'Map', destroyFn: :destroyFnFor(structName: 'Map')));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Map_init', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [newMap, kk, vk]));
			:emit(inst: IrInst:Store(slot: '@' . cacheGlob, val: newMap, ty: IrType:Ptr));
			:terminate(inst: IrInst:Br(target: chkLbl));

			local IrBlock is chkBlk: fn:addBlock(label: chkLbl);
			:switchBlock(blk: chkBlk);
			local String is cache1: :nextTmp();
			:emit(inst: IrInst:Load(dst: cache1, slot: '@' . cacheGlob, ty: IrType:Ptr));
			local String is hasKey: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: hasKey, hasDst: true, retType: IrType:I1, callee: 'Map_has', argTypes: [IrType:Ptr, IrType:Ptr], args: [cache1, '%p_name']));
			local String is hitLbl: :nextLabel(prefix: 'hcache_hit');
			local String is missLbl: :nextLabel(prefix: 'hcache_miss');
			:terminate(inst: IrInst:CondBr(cond: hasKey, thenLabel: hitLbl, elseLabel: missLbl));

			local IrBlock is hitBlk: fn:addBlock(label: hitLbl);
			:switchBlock(blk: hitBlk);
			local String is hitRaw: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: hitRaw, hasDst: true, retType: IrType:Ptr, callee: 'Map_get', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [cache1, '%p_name', 'null']));
			local String is hitVal: :castIfNeeded(val: hitRaw, fromTy: IrType:Ptr, toTy: resTy);
			if({ resArc && hitVal != 'null' }, { :emit(inst: IrInst:Retain(val: hitVal)); });
			:emitPoolExit();
			:terminate(inst: IrInst:Ret(hasVal: true, val: hitVal, ty: resTy));

			local IrBlock is missBlk: fn:addBlock(label: missLbl);
			:switchBlock(blk: missBlk);
			local String is missFnPtr: :nextTmp();
			:emit(inst: IrInst:GlobalAddr(dst: missFnPtr, globalName: rSym . '_held_missing_fn'));
			local String is clos: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: clos, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_closure_new', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [missFnPtr, '%p_name', 'null']));
			:emitClaimPool(val: clos);
			local String is resolved: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: resolved, hasDst: true, retType: resTy, callee: rSym . '_resolveHeld', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%p_name', clos]));
			local String is setRaw: :castIfNeeded(val: resolved, fromTy: resTy, toTy: IrType:Ptr);
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Map_set', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [cache1, '%p_name', setRaw]));
			if({ resArc && resolved != 'null' }, { :emit(inst: IrInst:Retain(val: resolved)); });
			:emitPoolExit();
			:curPoolMark: '';
			:terminate(inst: IrInst:Ret(hasVal: true, val: resolved, ty: resTy));
			:mod:addFunction(fn: fn);
		});
	}

	Function of Boolean is isLazyCallExpr(Expression is expr){
		local Boolean is res: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is call){
				if({ call:args:length() >= 1 }, {
					if({ call:name == 'lazy' && (call:bareProvider == 'Lazy' || call:bareProvider:endsWith(suffix: ':Lazy') || call:target:getSemType():baseName() == 'Lazy' || call:isBareCall) }, {
						res: true;
					});
					if({ call:name == 'eval' }, {
						match(on: call:target, when: [
							Expression:Path: local Function([String] is segs){
								local Int is n: segs:length();
								if({ n >= 2 && segs:get(index: n - 1) == 'Lazy' && segs:get(index: n - 2) == 'sysinternal' }, {
									res: true;
								});
							}
						], default: {});
					});
				});
			}
		], default: {});
		return res;
	}

	Function of Expression is getLazyBodyExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:Call: local Function of Expression(CallData is call){
				if({ call:args:length() > 0 }, {
					return call:args:get(index: 0):value;
				});
				return Expression:Unknown;
			},
			else: { Expression:Unknown }
		]);
	}

	Function of String is lowerLazyBodyVal(Expression is blkExpr, IrType is expectedTy){
		local IrType is resTy: expectedTy;
		if({ resTy == IrType:Void }, { resTy: IrType:Ptr; });
		local String is _rtmp: :nextTmp();
		local String is resSlot: '%lazy_res_' . (:tmpCounter as String);
		:emit(inst: IrInst:Alloca(slot: resSlot, ty: resTy));
		local String is defVal: :emitDefaultVal(ty: resTy);
		:emit(inst: IrInst:Store(slot: resSlot, val: defVal, ty: resTy));
		local String is endLbl: :nextLabel(prefix: 'lazy_body_end');

		local String is prevRetSlot: :inlineReturnSlot;
		local String is prevRetEnd: :inlineReturnEndLbl;
		local IrType is prevRetTy: :inlineReturnTy;
		:inlineReturnSlot: resSlot;
		:inlineReturnEndLbl: endLbl;
		:inlineReturnTy: resTy;

		match(on: blkExpr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				:pushScope();
				local Int is lastIdx: bd:length() - 1;
				local Int is i: 0;
				while({ i < lastIdx && !:blkTerminated }, {
					:lowerStmt(stmt: bd:get(index: i));
					i++;
				});
				if({ lastIdx >= 0 && !:blkTerminated }, {
					local Statement is lastStmt: bd:get(index: lastIdx);
					match(on: lastStmt, when: [
						Statement:Expr: local Function(Expression is es){
							local IrType is ety: :irTypeForSem(st: es:getSemType());
							local String is ev: :lowerExpr(expr: es);
							ev: :castIfNeeded(val: ev, fromTy: ety, toTy: resTy);
							if({ ev != '' }, {
								:emit(inst: IrInst:Store(slot: resSlot, val: ev, ty: resTy));
							});
						},
						Statement:Return: local Function(Expression is re, Boolean is hr){
							if({ hr }, {
								local IrType is rty: :irTypeForSem(st: re:getSemType());
								local String is rv: :lowerExpr(expr: re);
								rv: :castIfNeeded(val: rv, fromTy: rty, toTy: resTy);
								if({ rv != '' }, {
									:emit(inst: IrInst:Store(slot: resSlot, val: rv, ty: resTy));
								});
							});
						}
					], default: {
						:lowerStmt(stmt: lastStmt);
					});
				});
				:popScope();
			}
		], default: {
			local String is cObj: :lowerExpr(expr: blkExpr);
			local String is fnPtrAddr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 0));
			local String is fnPtrVal: :nextTmp();
			:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
			local String is envPtrAddr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 1));
			local String is envVal: :nextTmp();
			:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
			local String is callDst: :nextTmp();
			:emit(inst: IrInst:IndirectCall(dst: callDst, hasDst: true, retType: resTy, fnPtr: fnPtrVal, argTypes: [IrType:Ptr], args: [envVal]));
			:emit(inst: IrInst:Store(slot: resSlot, val: callDst, ty: resTy));
		});

		:inlineReturnSlot: prevRetSlot;
		:inlineReturnEndLbl: prevRetEnd;
		:inlineReturnTy: prevRetTy;

		if({ !:blkTerminated }, {
			:terminate(inst: IrInst:Br(target: endLbl));
		});
		local IrBlock is endBlk: :curFn:addBlock(label: endLbl);
		:switchBlock(blk: endBlk);
		local String is finalVal: :nextTmp();
		:emit(inst: IrInst:Load(dst: finalVal, slot: resSlot, ty: resTy));
		return finalVal;
	}

	local Function of String is emitLoadField(String is objPtr, String is sname, IrStruct is st, Int is fidx, String is fieldName){
		local IrType is fty: st:fieldTypes:get(index: fidx);
		local Int is stateIdx: st:fieldIndex(name: '_lazy_state_' . fieldName);
		if({ stateIdx >= 0 && :lazyFields:has(key: sname . ':' . fieldName) }, {
			local String is ownerSname: :lazyFields:get(key: sname . ':' . fieldName, default: sname);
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
			local String is resSlot: '%lazy_fld_' . (:tmpCounter as String);
			:emit(inst: IrInst:Alloca(slot: resSlot, ty: fty));
			local String is fastLbl: :nextLabel(prefix: 'lazy_fast');
			local String is slowLbl: :nextLabel(prefix: 'lazy_slow');
			local String is endLbl: :nextLabel(prefix: 'lazy_end');
			:terminate(inst: IrInst:CondBr(cond: isReady, thenLabel: fastLbl, elseLabel: slowLbl));

			local IrBlock is fastBlk: :curFn:addBlock(label: fastLbl);
			:switchBlock(blk: fastBlk);
			local String is fptr: :nextTmp();
			local String is fval: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: fptr, objPtr: objPtr, structName: sname, fieldIndex: fidx));
			:emit(inst: IrInst:Load(dst: fval, slot: fptr, ty: fty));
			:emit(inst: IrInst:Store(slot: resSlot, val: fval, ty: fty));
			:terminate(inst: IrInst:Br(target: endLbl));

			local IrBlock is slowBlk: :curFn:addBlock(label: slowLbl);
			:switchBlock(blk: slowBlk);
			local String is sval: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: sval, hasDst: true, retType: fty, callee: ownerSname . '_' . fieldName . '__lazy_init', argTypes: [IrType:Ptr], args: [objPtr]));
			:emit(inst: IrInst:Store(slot: resSlot, val: sval, ty: fty));
			:terminate(inst: IrInst:Br(target: endLbl));

			local IrBlock is endBlk: :curFn:addBlock(label: endLbl);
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

	local Function is emitMarkLazyFieldDone(String is objPtr, String is sname, IrStruct is st, String is fieldName){
		local Int is stateIdx: st:fieldIndex(name: '_lazy_state_' . fieldName);
		if({ stateIdx >= 0 }, {
			local String is statePtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: statePtr, objPtr: objPtr, structName: sname, fieldIndex: stateIdx));
			local String is stateAddr: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: stateAddr, val: statePtr, fromType: IrType:Ptr, toType: IrType:I64));
			local String is twoV: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoV]));
		});
	}

	local Function of String is emitLoadLocal(String is name, IrType is ty){
		if({ :lazyLocalStateSlots:has(key: name) }, {
			local String is stateSlot: :lazyLocalStateSlots:get(key: name, default: '');
			local Expression is lazyExpr: :lazyLocalExprs:get(key: name, default: Expression:Unknown);
			local String is curSt: :nextTmp();
			:emit(inst: IrInst:Load(dst: curSt, slot: stateSlot, ty: IrType:I64));
			local String is twoV: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			local String is isDone: :nextTmp();
			:emit(inst: IrInst:Cmp(dst: isDone, op: '==', lhs: curSt, rhs: twoV, ty: IrType:I64));

			local String is initLbl: :nextLabel(prefix: 'lazy_loc_init');
			local String is doneLbl: :nextLabel(prefix: 'lazy_loc_done');
			:terminate(inst: IrInst:CondBr(cond: isDone, thenLabel: doneLbl, elseLabel: initLbl));

			local IrBlock is initBlk: :curFn:addBlock(label: initLbl);
			:switchBlock(blk: initBlk);
			:lazyLocalStateSlots:remove(key: name);
			local Boolean is isArc: :localIsArc:get(key: name, default: false);
			local String is specT: :localSpecTypes:get(key: name, default: '');
			local String is prevMapK: :expectedMapKeyType;
			local String is prevMapV: :expectedMapValType;
			:setMapHintsFromTypeStr(t: specT);
			local String is initVal: :lowerLazyBodyVal(blkExpr: lazyExpr, expectedTy: ty);
			:expectedMapKeyType: prevMapK;
			:expectedMapValType: prevMapV;
			if({ initVal == '' }, {
				if({ ty == IrType:Ptr }, {
					:addError(msg: 'Lazy local initializer for \'' . name . '\' lowered to empty value.');
				});
				initVal: :emitDefaultVal(ty: ty);
			});
			:emitStoreLocal(name: name, val: initVal, ty: ty, isArc: isArc);
			:emit(inst: IrInst:Store(slot: stateSlot, val: twoV, ty: IrType:I64));
			:lazyLocalStateSlots:set(key: name, value: stateSlot);
			:terminate(inst: IrInst:Br(target: doneLbl));

			local IrBlock is doneBlk: :curFn:addBlock(label: doneLbl);
			:switchBlock(blk: doneBlk);
		});
		local String is slot: :localSlots:get(key: name, default: '');
		if({ :boxedLocals:has(key: name) }, {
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

	local Function is emitStoreLocal(String is name, String is val, IrType is ty, Boolean is isArc){
		if({ :lazyLocalStateSlots:has(key: name) }, {
			local String is stSlot: :lazyLocalStateSlots:get(key: name, default: '');
			local String is twoV: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			:emit(inst: IrInst:Store(slot: stSlot, val: twoV, ty: IrType:I64));
		});
		local String is slot: :localSlots:get(key: name, default: '');
		if({ :boxedLocals:has(key: name) }, {
			local String is boxPtr: :nextTmp();
			:emit(inst: IrInst:Load(dst: boxPtr, slot: slot, ty: IrType:Ptr));
			local String is vPtr: val;
			if({ ty != IrType:Ptr }, {
				vPtr: :nextTmp();
				:emit(inst: IrInst:IrCast(dst: vPtr, val: val, fromType: ty, toType: IrType:Ptr));
			});
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_box_set', argTypes: [IrType:Ptr, IrType:Ptr], args: [boxPtr, vPtr]));
			return;
		});
		if({ isArc && ty == IrType:Ptr && :curPoolMark != '' && val != '' && val != 'null' }, {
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
		:emit(inst: IrInst:IrCall(dst: boxPtr, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_box_new', argTypes: [IrType:I64, IrType:I1], args: [valI64, arcConst]));
		:emitClaimPool(val: boxPtr);
		return boxPtr;
	}

	## True when [call] resolves to a Defer facility call (the base:sys
	## wrapper or the sysinternal floor — both bare-named Defer).
	local Function of Boolean is callTargetsDefer(CallData is call){
		if({ call:bareProvider == 'Defer' }, { return true; });
		if({ call:bareProvider:endsWith(suffix: ':Defer') }, { return true; });
		if({ call:target:getSemType():baseName() == 'Defer' }, { return true; });
		return false;
	}

	## True when the enclosing frame is one of the Defer classes themselves —
	## their frames are transparent: they never take a cleanup barrier, so a
	## push made inside them binds to the caller whose source performed it.
	local Function of Boolean is frameDeferExcluded(){
		local String is qn: :clsQNameMap:get(key: :currentClass, default: '');
		return qn == 'base:sys:Defer' || qn == 'base:sysinternal:Cleanup';
	}

	## Defer-usage scan: whether any Defer facility call appears in [expr]'s
	## SAME-FRAME code. Mirrors collectDeclNamesInExpr's traversal — inline
	## control-flow regions (if/while/match/branch closure args) belong to
	## this frame, while closures passed to regular calls are separate
	## frames and are scanned when their own bodies are lowered.
	local Function of Boolean is bodyUsesDeferInExpr(Expression is expr){
		local Boolean is found: false;
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is operand){
				if({ :bodyUsesDeferInExpr(expr: operand) }, { found: true; });
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				if({ :bodyUsesDeferInExpr(expr: left) }, { found: true; });
				if({ !found && :bodyUsesDeferInExpr(expr: right) }, { found: true; });
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				if({ :bodyUsesDeferInExpr(expr: inner) }, { found: true; });
				local Int is ai: 0;
				while({ ai < args:length() && !found }, {
					if({ :bodyUsesDeferInExpr(expr: args:get(index: ai)) }, { found: true; });
					ai++;
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				if({ :bodyUsesDeferInExpr(expr: target) }, { found: true; });
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				if({ :bodyUsesDeferInExpr(expr: target) }, { found: true; });
				if({ !found && :bodyUsesDeferInExpr(expr: index) }, { found: true; });
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while({ ii < items:length() && !found }, {
					if({ :bodyUsesDeferInExpr(expr: items:get(index: ii)) }, { found: true; });
					ii++;
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				local Int is mi: 0;
				while({ mi < keys:length() && !found }, {
					if({ :bodyUsesDeferInExpr(expr: keys:get(index: mi)) }, { found: true; });
					if({ !found && :bodyUsesDeferInExpr(expr: values:get(index: mi)) }, { found: true; });
					mi++;
				});
			},
			Expression:Call: local Function(CallData is call){
				if({ :callTargetsDefer(call: call) }, { found: true; });
				local String is cnm: call:name;
				local Boolean is isInlineCf: cnm == 'if' || cnm == 'branch' || cnm == 'while' || cnm == 'repeat' || cnm == 'until' || cnm == 'loop' || cnm == 'match' || cnm == 'lazy' || cnm == 'eval' || cnm == 'try';
				local Int is ci: 0;
				while({ ci < call:args:length() && !found }, {
					local NamedArg is na: call:args:get(index: ci);
					if({ isInlineCf }, {
						match(on: na:value, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
								if({ :bodyUsesDeferInStmts(stmts: subBody) }, { found: true; });
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								local Int is mi: 0;
								while({ mi < keys:length() && !found }, {
									match(on: keys:get(index: mi), when: [
										Expression:AnonFn: local Function(Type is _krt, [Parameter] is _kp, [Statement] is kBody){
											if({ :bodyUsesDeferInStmts(stmts: kBody) }, { found: true; });
										}
									], default: {
										if({ :bodyUsesDeferInExpr(expr: keys:get(index: mi)) }, { found: true; });
									});
									match(on: values:get(index: mi), when: [
										Expression:AnonFn: local Function(Type is _vrt, [Parameter] is _vp, [Statement] is vBody){
											if({ :bodyUsesDeferInStmts(stmts: vBody) }, { found: true; });
										}
									], default: {
										if({ !found && :bodyUsesDeferInExpr(expr: values:get(index: mi)) }, { found: true; });
									});
									mi++;
								});
							},
							Expression:ArrayLit: local Function([Expression] is items){
								local Int is bi: 0;
								while({ bi < items:length() && !found }, {
									match(on: items:get(index: bi), when: [
										Expression:AnonFn: local Function(Type is _prt, [Parameter] is _pp, [Statement] is pBody){
											if({ :bodyUsesDeferInStmts(stmts: pBody) }, { found: true; });
										}
									], default: {
										if({ :bodyUsesDeferInExpr(expr: items:get(index: bi)) }, { found: true; });
									});
									bi++;
								});
							}
						], default: {
							if({ :bodyUsesDeferInExpr(expr: na:value) }, { found: true; });
						});
					}, {
						if({ :bodyUsesDeferInExpr(expr: na:value) }, { found: true; });
					});
					ci++;
				});
			}
		], default: {});
		return found;
	}

	local Function of Boolean is bodyUsesDeferInStmts([Statement] is stmts){
		local Int is i: 0;
		while({ i < stmts:length() }, {
			local Statement is st: stmts:get(index: i);
			local Boolean is hit: false;
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initExpr, Boolean is hasInit){
					if({ hasInit && :bodyUsesDeferInExpr(expr: initExpr) }, { hit: true; });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					if({ :bodyUsesDeferInExpr(expr: t) || :bodyUsesDeferInExpr(expr: v) }, { hit: true; });
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr && :bodyUsesDeferInExpr(expr: e) }, { hit: true; });
				},
				Statement:Expr: local Function(Expression is e){
					if({ :bodyUsesDeferInExpr(expr: e) }, { hit: true; });
				}
			], default: {});
			if({ hit }, { return true; });
			i++;
		});
		return false;
	}

	## Marks every template whose bare spelling survives anywhere in
	## loaded members — signature types (fields, returns, parameters),
	## local declarations, and expression result types (receiver
	## spellings, bare constructor targets). Such a template's copy
	## stays in emission: with the bare spelling live, the copy is the
	## only code that can serve those sites.
	local Function is scanBareTemplateUse([ClassInfo] is classes){
		times(count: classes:length(), worker: local Function(Int is ci){
			local ClassInfo is cls: classes:get(index: ci);
			times(count: cls:members:length(), worker: local Function(Int is mi){
				local Member is m: cls:members:get(index: mi);
				if({ m:name != 'using' && m:name != 'namespace' && m:name != 'castable' }, {
					if({ m:kind == MemberKind:FIELD || m:kind == MemberKind:METHOD }, {
						:markBareTypeUse(t: m:memberType);
						times(count: m:params:length(), worker: local Function(Int is pi){
							:markBareTypeUse(t: m:params:get(index: pi):paramType);
						});
					});
					if({ m:kind == MemberKind:METHOD && m:body:length() > 0 }, {
						:markBareStmtUse(stmts: m:body);
					});
					if({ m:kind == MemberKind:FIELD && m:hasInit }, {
						:markBareExprUse(expr: m:initExpr);
					});
				});
			});
		});
	}

	local Function is markBareTypeUse(Type is t){
		if({ t:name == '' }, { return; });
		if({ t:params:length() == 0 && :templateNames:has(key: t:name) }, {
			:bareTemplateUsed:set(key: t:name, value: true);
		});
		times(count: t:params:length(), worker: local Function(Int is i){
			:markBareTypeUse(t: t:params:get(index: i));
		});
	}

	local Function is markBareStmtUse([Statement] is stmts){
		times(count: stmts:length(), worker: local Function(Int is si){
			local Statement is st: stmts:get(index: si);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _mods, Type is t, String is _name, Expression is initExpr, Boolean is hasInit){
					:markBareTypeUse(t: t);
					if({ hasInit }, { :markBareExprUse(expr: initExpr); });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					:markBareExprUse(expr: t);
					:markBareExprUse(expr: v);
				},
				Statement:Expr: local Function(Expression is e){
					:markBareExprUse(expr: e);
				},
				Statement:Return: local Function(Expression is e, Boolean is hasE){
					if({ hasE }, { :markBareExprUse(expr: e); });
				}
			], default: {});
		});
	}

	local Function is markBareExprUse(Expression is expr){
		# A receiver or operand spelled in the bare template form names
		# the template's own symbols at the lowering site — except a
		# bare-name constructor: construction is served by the
		# construction machinery, not the template copy.
		local String is rt: expr:getSemType():toKey();
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				local String is ctorName: '';
				match(on: cd:target, when: [
					Expression:Ident: local Function(String is tn){ ctorName: tn; }
				], default: {});
				if({ :templateNames:has(key: ctorName) }, {
					times(count: cd:args:length(), worker: local Function(Int is ai){
						:markBareExprUse(expr: cd:args:get(index: ai, default: NamedArg:init(name: '', value: Expression:Unknown)):value);
					});
					return;
				});
				if({ :templateNames:has(key: rt) }, {
					:bareTemplateUsed:set(key: rt, value: true);
				});
				:markBareExprUse(expr: cd:target);
				times(count: cd:args:length(), worker: local Function(Int is aj){
					:markBareExprUse(expr: cd:args:get(index: aj, default: NamedArg:init(name: '', value: Expression:Unknown)):value);
				});
			},
			Expression:Ident: local Function(String is name){
				if({ :templateNames:has(key: name) }, {
					:bareTemplateUsed:set(key: name, value: true);
				});
			},
			Expression:Path: local Function([String] is segs){
				if({ segs:length() > 0 && :templateNames:has(key: segs:get(index: 0)) }, {
					:bareTemplateUsed:set(key: segs:get(index: 0), value: true);
				});
			},
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				:markBareTypeUse(t: rt);
				times(count: ps:length(), worker: local Function(Int is pi){
					:markBareTypeUse(t: ps:get(index: pi, default: Parameter:init(name: '', paramType: Type:init(name: ''))):paramType);
				});
				:markBareStmtUse(stmts: bd);
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				if({ :templateNames:has(key: target) }, {
					:bareTemplateUsed:set(key: target, value: true);
				});
				:markBareExprUse(expr: inner);
				times(count: args:length(), worker: local Function(Int is ai){
					:markBareExprUse(expr: args:get(index: ai, default: Expression:Unknown));
				});
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					:markBareExprUse(expr: items:get(index: ii, default: Expression:Unknown));
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				times(count: keys:length(), worker: local Function(Int is ii){
					:markBareExprUse(expr: keys:get(index: ii, default: Expression:Unknown));
					:markBareExprUse(expr: vals:get(index: ii, default: Expression:Unknown));
				});
			}
		], default: {});
	}

	local Function is collectDeclNamesInStmts([Statement] is stmts, Map of String to Boolean is decls){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
					decls:set(key: varName, value: true);
					if({ hasInit }, { :collectDeclNamesInExpr(expr: initExpr, decls: decls); });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					:collectDeclNamesInExpr(expr: t, decls: decls);
					:collectDeclNamesInExpr(expr: v, decls: decls);
				},
				Statement:Expr: local Function(Expression is e){
					:collectDeclNamesInExpr(expr: e, decls: decls);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr }, { :collectDeclNamesInExpr(expr: e, decls: decls); });
				}
			], default: {});
		});
	}

	## Resolves the target class key in [clsMap] for a call eligible for
	## structural control-flow / container-iteration inlining (`Loops`,
	## `Conditional`, or a leaf `Array` / `Array__*` specialization).
	Function of String is resolveInlineTargetClass(CallData is call){
		local String is nm: call:name;
		if({ nm == '' || nm == 'init' }, { return ''; });
		if({ call:bareProvider:endsWith(suffix: ':sysinternal:Loops') || call:bareProvider:endsWith(suffix: ':sysinternal:Conditional') }, { return ''; });
		local String is clsName: '';
		if({ call:bareProvider == 'Loops' || call:bareProvider:endsWith(suffix: ':Loops') || call:target:getSemType():baseName() == 'Loops' }, {
			clsName: 'Loops';
		});
		if({ clsName == '' && (call:bareProvider == 'Conditional' || call:bareProvider:endsWith(suffix: ':Conditional') || call:target:getSemType():baseName() == 'Conditional') }, {
			clsName: 'Conditional';
		});
		if({ clsName == '' }, {
			match(on: call:target, when: [
				Expression:Ident: local Function(String is tn){
					if({ tn == 'Loops' || tn == 'Conditional' }, { clsName: tn; });
				},
				Expression:Path: local Function([String] is segs){
					local Int is n: segs:length();
					if({ n >= 1 && !(n >= 2 && segs:get(index: n - 2) == 'sysinternal') }, {
						local String is last: segs:get(index: n - 1);
						if({ last == 'Loops' || last == 'Conditional' }, { clsName: last; });
					});
				},
				Expression:FieldAccess: local Function(Expression is _obj, String is mem){
					if({ mem == 'Loops' || mem == '_import_Loops' }, { clsName: 'Loops'; });
					if({ mem == 'Conditional' || mem == '_import_Conditional' }, { clsName: 'Conditional'; });
				}
			], default: {});
		});
		if({ clsName == '' && !call:isBareCall }, {
			local SemType is recvSem: call:target:getSemType();
			local String is recvKey: recvSem:toKey();
			local Boolean is isArrRecv: recvKey == 'Array' || :specBaseMap:get(key: recvKey, default: '') == 'Array';
			if({ isArrRecv && :clsMap:has(key: recvKey) }, {
				clsName: recvKey;
			});
		});
		return clsName;
	}

	## Structural safety check for receiver-bearing inlined methods (e.g. Array):
	## ensures Function parameters are only invoked directly (never forwarded as
	## closure values to other calls), untyped Function parameters are never
	## consumed as values, and the body does not declare `local Any` temporaries.
	local Function of Boolean is inlineReceiverBodySafe([Statement] is stmts, Map of String to Boolean is fnParams, Map of String to Boolean is untypedFnParams){
		local Boolean is safe: true;
		while([Int is si: 0], { safe && si < stmts:length() }, {
			local Statement is st: stmts:get(index: si);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is _vn, Expression is initExpr, Boolean is hasInit){
					if({ vt:name == 'Any' }, { safe: false; });
					if({ safe && hasInit }, {
						safe: :inlineReceiverExprSafe(expr: initExpr, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					});
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					safe: :inlineReceiverExprSafe(expr: t, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
						:inlineReceiverExprSafe(expr: v, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				},
				Statement:Expr: local Function(Expression is e){
					safe: :inlineReceiverExprSafe(expr: e, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: true);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr }, {
						safe: :inlineReceiverExprSafe(expr: e, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					});
				}
			], default: {});
			si++;
		});
		return safe;
	}

	local Function of Boolean is inlineReceiverExprSafe(Expression is expr, Map of String to Boolean is fnParams, Map of String to Boolean is untypedFnParams, Boolean is asStmt){
		local Boolean is safe: true;
		match(on: expr, when: [
			Expression:Ident: local Function(String is id){
				if({ fnParams:has(key: id) }, { safe: false; });
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				safe: :inlineReceiverExprSafe(expr: operand, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				safe: :inlineReceiverExprSafe(expr: left, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
					:inlineReceiverExprSafe(expr: right, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				safe: :inlineReceiverExprSafe(expr: inner, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				while([Int is ai: 0], { safe && ai < args:length() }, {
					safe: :inlineReceiverExprSafe(expr: args:get(index: ai), fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					ai++;
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				safe: :inlineReceiverExprSafe(expr: target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				safe: :inlineReceiverExprSafe(expr: target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
					:inlineReceiverExprSafe(expr: index, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Call: local Function(CallData is c){
				if({ c:isBareCall && fnParams:has(key: c:name) }, {
					if({ !asStmt && untypedFnParams:has(key: c:name) }, { safe: false; });
				}, {
					safe: :inlineReceiverExprSafe(expr: c:target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				});
				while([Int is ai: 0], { safe && ai < c:args:length() }, {
					safe: :inlineReceiverExprSafe(expr: c:args:get(index: ai):value, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					ai++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				safe: :inlineReceiverBodySafe(stmts: bd, fnParams: fnParams, untypedFnParams: untypedFnParams);
			}
		], default: {});
		return safe;
	}

	## Resolves a call targeting [Loops], [Conditional], or a leaf [Array]
	## specialization to its concrete [Member] when it can be structurally
	## inlined at the call site: every `Function`-typed parameter receives an
	## inline closure literal, at least one such parameter exists, and the
	## method is not already being inlined (cycle guard).
	Function of Member is resolveInlineLoopMember(CallData is call){
		local Member is empty: Member(kind: MemberKind:METHOD);
		local String is nm: call:name;
		local String is clsName: :resolveInlineTargetClass(call: call);
		if({ clsName == '' }, { return empty; });
		if({ clsName == 'Loops' && (nm == 'while' || nm == 'loop' || nm == 'repeat' || nm == 'until') }, {
			return empty;
		});
		if({ clsName == 'Conditional' && (nm == 'if' || nm == 'branch' || nm == 'try' || nm == 'match' || nm == 'noneOf' || nm == 'noneOfScan' || nm == 'dispatchScan') }, {
			return empty;
		});
		local ClassInfo is targetCls: :clsMap:get(key: clsName, default: ClassInfo:EMPTY);
		if({ targetCls:name == '' }, { return empty; });
		local Int is wantIdx: if({ call:overloadIndex >= 0 }, { call:overloadIndex }, { 0 });
		local Int is seenIdx: 0;
		local Member is found: empty;
		while([Int is mi: 0], { found:name == '' && mi < targetCls:members:length() }, {
			local Member is cand: targetCls:members:get(index: mi);
			if({ cand:kind == MemberKind:METHOD && cand:name == nm && !cand:hasModifier(kw: Keyword:HELD) }, {
				if({ seenIdx == wantIdx }, {
					found: cand;
				});
				seenIdx++;
			});
			mi++;
		});
		if({ found:name == '' || found:body:length() == 0 || found:params:length() == 0 }, {
			return empty;
		});
		local String is mKey: clsName . ':' . found:name . '#' . (wantIdx as String);
		if({ :inlineActiveMethods:has(key: mKey) }, { return empty; });
		local Boolean is allPos: true;
		while([Int is ai: 0], { allPos && ai < call:args:length() }, {
			if({ call:args:get(index: ai):name != '' }, { allPos: false; });
			ai++;
		});
		local Int is fnCount: 0;
		local Boolean is ok: true;
		local Map of String to Boolean is fnParamSet: Map();
		local Map of String to Boolean is untypedFnParamSet: Map();
		while([Int is pi: 0], { ok && pi < found:params:length() }, {
			local Parameter is p: found:params:get(index: pi);
			local Boolean is hasArg: false;
			local Expression is argVal: Expression:Unknown;
			if({ allPos }, {
				if({ pi < call:args:length() }, {
					hasArg: true;
					argVal: call:args:get(index: pi):value;
				});
			}, {
				while([Int is ai: 0], { !hasArg && ai < call:args:length() }, {
					local NamedArg is na: call:args:get(index: ai);
					if({ na:name == p:name }, {
						hasArg: true;
						argVal: na:value;
					});
					ai++;
				});
			});
			if({ p:paramType:name == 'Function' }, {
				local Boolean is isAnon: hasArg && match(on: argVal, when: [
					Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
					else: { false }
				]);
				if({ isAnon }, {
					fnCount++;
					fnParamSet:set(key: p:name, value: true);
					if({ p:paramType:params:length() == 0 }, {
						untypedFnParamSet:set(key: p:name, value: true);
					});
				}, {
					ok: false;
				});
			}, {
				if({ !hasArg && !p:hasDefault }, {
					ok: false;
				});
			});
			pi++;
		});
		if({ ok && fnCount > 0 }, {
			if({ clsName != 'Loops' && clsName != 'Conditional' }, {
				if({ found:memberType:name == 'Any' }, { return empty; });
				if({ !:inlineReceiverBodySafe(stmts: found:body, fnParams: fnParamSet, untypedFnParams: untypedFnParamSet) }, {
					return empty;
				});
			});
			return found;
		});
		return empty;
	}

	local Function is collectDeclNamesInExpr(Expression is expr, Map of String to Boolean is decls){
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is operand){
				:collectDeclNamesInExpr(expr: operand, decls: decls);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				:collectDeclNamesInExpr(expr: left, decls: decls);
				:collectDeclNamesInExpr(expr: right, decls: decls);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				:collectDeclNamesInExpr(expr: inner, decls: decls);
				times(count: args:length(), worker: local Function(Int is ai){
					:collectDeclNamesInExpr(expr: args:get(index: ai), decls: decls);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				:collectDeclNamesInExpr(expr: target, decls: decls);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				:collectDeclNamesInExpr(expr: target, decls: decls);
				:collectDeclNamesInExpr(expr: index, decls: decls);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					:collectDeclNamesInExpr(expr: items:get(index: ii), decls: decls);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is mi){
					:collectDeclNamesInExpr(expr: keys:get(index: mi), decls: decls);
					:collectDeclNamesInExpr(expr: values:get(index: mi), decls: decls);
				});
			},
			Expression:Call: local Function(CallData is call){
				:collectDeclNamesInExpr(expr: call:target, decls: decls);
				local String is cnm: call:name;
				local Boolean is isInlineCf: cnm == 'if' || cnm == 'branch' || cnm == 'while' || cnm == 'repeat' || cnm == 'until' || cnm == 'loop' || cnm == 'match' || cnm == 'lazy' || cnm == 'eval' || cnm == 'try' || :resolveInlineLoopMember(call: call):name != '';
				times(count: call:args:length(), worker: local Function(Int is ci){
					local NamedArg is na: call:args:get(index: ci);
					if({ isInlineCf }, {
						local Boolean is handledInl: false;
						match(on: na:value, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
								handledInl: true;
								times(count: subParams:length(), worker: local Function(Int is pi){
									local Parameter is sp: subParams:get(index: pi);
									decls:set(key: sp:name, value: true);
								});
								:collectDeclNamesInStmts(stmts: subBody, decls: decls);
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								if({ cnm == 'match' }, {
									handledInl: true;
									times(count: keys:length(), worker: local Function(Int is mi){
										local Expression is mk: keys:get(index: mi);
										local Expression is mv: values:get(index: mi);
										match(on: mk, when: [
											Expression:AnonFn: local Function(Type is _krt, [Parameter] is kParams, [Statement] is kBody){
												times(count: kParams:length(), worker: local Function(Int is kpi){
													local Parameter is kp: kParams:get(index: kpi);
													decls:set(key: kp:name, value: true);
												});
												:collectDeclNamesInStmts(stmts: kBody, decls: decls);
											}
										], default: {
											:collectDeclNamesInExpr(expr: mk, decls: decls);
										});
										match(on: mv, when: [
											Expression:AnonFn: local Function(Type is _vrt, [Parameter] is vParams, [Statement] is vBody){
												times(count: vParams:length(), worker: local Function(Int is vpi){
													local Parameter is vp: vParams:get(index: vpi);
													decls:set(key: vp:name, value: true);
												});
												:collectDeclNamesInStmts(stmts: vBody, decls: decls);
											}
										], default: {
											:collectDeclNamesInExpr(expr: mv, decls: decls);
										});
									});
								});
							},
							Expression:ArrayLit: local Function([Expression] is items){
								if({ cnm == 'branch' }, {
									handledInl: true;
									times(count: items:length(), worker: local Function(Int is bi){
										local Expression is bItem: items:get(index: bi);
										match(on: bItem, when: [
											Expression:ArrayLit: local Function([Expression] is pair){
												times(count: pair:length(), worker: local Function(Int is pi){
													local Expression is pItem: pair:get(index: pi);
													match(on: pItem, when: [
														Expression:AnonFn: local Function(Type is _prt, [Parameter] is pParams, [Statement] is pBody){
															times(count: pParams:length(), worker: local Function(Int is ppi){
																local Parameter is pp: pParams:get(index: ppi);
																decls:set(key: pp:name, value: true);
															});
															:collectDeclNamesInStmts(stmts: pBody, decls: decls);
														}
													], default: {
														:collectDeclNamesInExpr(expr: pItem, decls: decls);
													});
												});
											}
										], default: {
											:collectDeclNamesInExpr(expr: bItem, decls: decls);
										});
									});
								});
							}
						], default: {});
						if({ !handledInl }, {
							:collectDeclNamesInExpr(expr: na:value, decls: decls);
						});
					}, {
						:collectDeclNamesInExpr(expr: na:value, decls: decls);
					});
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _subParams, [Statement] is _subBody){
			}
		], default: {});
	}

	local Function is collectAllAnonCapturesInStmts([Statement] is stmts, Map of String to Boolean is decls, Map of String to Boolean is out){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is initExpr, Boolean is hasInit){
					if({ hasInit }, { :collectAllAnonCapturesInExpr(expr: initExpr, decls: decls, out: out); });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					:collectAllAnonCapturesInExpr(expr: t, decls: decls, out: out);
					:collectAllAnonCapturesInExpr(expr: v, decls: decls, out: out);
				},
				Statement:Expr: local Function(Expression is e){
					:collectAllAnonCapturesInExpr(expr: e, decls: decls, out: out);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr }, { :collectAllAnonCapturesInExpr(expr: e, decls: decls, out: out); });
				}
			], default: {});
		});
	}

	## Returns the set of parameter names in [params] that are actually captured
	## by any non-inlined closure inside [stmts]. Prevents unrelated closures
	## elsewhere in the enclosing method from forcing heap SpecBox allocation on
	## an inlined loop parameter that happens to share the same variable name.
	Function of Map of String to Boolean is computeCapturedParamNames([Parameter] is params, [Statement] is stmts){
		local Map of String to Boolean is decls: Map();
		times(count: params:length(), worker: local Function(Int is pi){
			decls:set(key: params:get(index: pi):name, value: true);
		});
		local Map of String to Boolean is out: Map();
		:collectAllAnonCapturesInStmts(stmts: stmts, decls: decls, out: out);
		return out;
	}

	local Function is collectAllAnonCapturesInExpr(Expression is expr, Map of String to Boolean is decls, Map of String to Boolean is out){
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is operand){
				:collectAllAnonCapturesInExpr(expr: operand, decls: decls, out: out);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				:collectAllAnonCapturesInExpr(expr: left, decls: decls, out: out);
				:collectAllAnonCapturesInExpr(expr: right, decls: decls, out: out);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				:collectAllAnonCapturesInExpr(expr: inner, decls: decls, out: out);
				times(count: args:length(), worker: local Function(Int is ai){
					:collectAllAnonCapturesInExpr(expr: args:get(index: ai), decls: decls, out: out);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				:collectAllAnonCapturesInExpr(expr: target, decls: decls, out: out);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				:collectAllAnonCapturesInExpr(expr: target, decls: decls, out: out);
				:collectAllAnonCapturesInExpr(expr: index, decls: decls, out: out);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					:collectAllAnonCapturesInExpr(expr: items:get(index: ii), decls: decls, out: out);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is mi){
					:collectAllAnonCapturesInExpr(expr: keys:get(index: mi), decls: decls, out: out);
					:collectAllAnonCapturesInExpr(expr: values:get(index: mi), decls: decls, out: out);
				});
			},
			Expression:Call: local Function(CallData is call){
				:collectAllAnonCapturesInExpr(expr: call:target, decls: decls, out: out);
				local String is cnm: call:name;
				local Boolean is isInlineCf: cnm == 'if' || cnm == 'branch' || cnm == 'while' || cnm == 'repeat' || cnm == 'until' || cnm == 'loop' || cnm == 'match' || cnm == 'lazy' || cnm == 'eval' || cnm == 'try' || :resolveInlineLoopMember(call: call):name != '';
				times(count: call:args:length(), worker: local Function(Int is ci){
					local NamedArg is na: call:args:get(index: ci);
					if({ isInlineCf }, {
						local Boolean is handledInl: false;
						match(on: na:value, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
								handledInl: true;
								:collectAllAnonCapturesInStmts(stmts: subBody, decls: decls, out: out);
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								if({ cnm == 'match' }, {
									handledInl: true;
									times(count: keys:length(), worker: local Function(Int is mi){
										local Expression is mk: keys:get(index: mi);
										local Expression is mv: values:get(index: mi);
										match(on: mk, when: [
											Expression:AnonFn: local Function(Type is _krt, [Parameter] is _ksp, [Statement] is kBody){
												:collectAllAnonCapturesInStmts(stmts: kBody, decls: decls, out: out);
											}
										], default: {
											:collectAllAnonCapturesInExpr(expr: mk, decls: decls, out: out);
										});
										match(on: mv, when: [
											Expression:AnonFn: local Function(Type is _vrt, [Parameter] is _vsp, [Statement] is vBody){
												:collectAllAnonCapturesInStmts(stmts: vBody, decls: decls, out: out);
											}
										], default: {
											:collectAllAnonCapturesInExpr(expr: mv, decls: decls, out: out);
										});
									});
								});
							},
							Expression:ArrayLit: local Function([Expression] is items){
								if({ cnm == 'branch' }, {
									handledInl: true;
									times(count: items:length(), worker: local Function(Int is bi){
										local Expression is bItem: items:get(index: bi);
										match(on: bItem, when: [
											Expression:ArrayLit: local Function([Expression] is pair){
												times(count: pair:length(), worker: local Function(Int is pi){
													local Expression is pItem: pair:get(index: pi);
													match(on: pItem, when: [
														Expression:AnonFn: local Function(Type is _prt, [Parameter] is _psp, [Statement] is pBody){
															:collectAllAnonCapturesInStmts(stmts: pBody, decls: decls, out: out);
														}
													], default: {
														:collectAllAnonCapturesInExpr(expr: pItem, decls: decls, out: out);
													});
												});
											}
										], default: {
											:collectAllAnonCapturesInExpr(expr: bItem, decls: decls, out: out);
										});
									});
								});
							}
						], default: {});
						if({ !handledInl }, {
							:collectAllAnonCapturesInExpr(expr: na:value, decls: decls, out: out);
						});
					}, {
						:collectAllAnonCapturesInExpr(expr: na:value, decls: decls, out: out);
					});
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				local Map of String to Boolean is subBound: Map:init();
				times(count: subParams:length(), worker: local Function(Int is pi){
					local Parameter is sp: subParams:get(index: pi);
					subBound:set(key: sp:name, value: true);
				});
				local Map of String to Boolean is seen: Map:init();
				local Array of String is caps: Array();
				:collectFreeInStmts(stmts: subBody, bound: subBound, outerSlots: decls, seen: seen, out: caps);
				times(count: caps:length(), worker: local Function(Int is ci){
					local String is cname: caps:get(index: ci, default: '');
					if({ cname != ':' }, {
						out:set(key: cname, value: true);
					});
				});
				:collectAllAnonCapturesInStmts(stmts: subBody, decls: decls, out: out);
			}
		], default: {});
	}

	local Function of String is structNameForLocal(String is name){
		if({ name == ':' }, { return :currentClass; });
		local String is st: :baseTypeName(t: '' . :localSpecTypes:get(key: name, default: ''));
		if({ st != '' }, {
			local String is qn: st;
			if({ :clsQNameMap:has(key: st) }, { qn: '' . :clsQNameMap:get(key: st, default: ''); });
			local String is cs: :cStructName(qname: qn);
			if({ :mod:findStruct(name: cs):name != '' }, { return cs; });
		});
		return :currentClass;
	}

	local Function of Int is resolvePathField([String] is segments){
		:pathObjPtr: '';
		:pathStructName: '';
		:pathFieldIndex: -1;
		if({ segments:length() < 2 }, { return -1; });
		local String is seg0: segments:get(index: 0);
		local String is obj: '';
		local String is sname: '';
		local Int is segIdx: 1;
		if({ :localSlots:has(key: seg0) }, {
			local IrType is sty: :localTypes:get(key: seg0, default: IrType:Ptr);
			obj: :emitLoadLocal(name: seg0, ty: sty);
			sname: :structNameForLocal(name: seg0);
		}, {
			local String is selfHk: :currentClass . ':' . seg0;
			if({ :heldFields:has(key: selfHk) }, {
				local String is owner0: :heldFields:get(key: selfHk, default: '');
				local Type is hType0: :heldFieldTypes:get(key: owner0 . ':' . seg0, default: Type:EMPTY);
				local String is hSpec0: hType0:name;
				local IrType is hty0: :irTypeForNode(t: hType0);
				if({ hty0 == IrType:Void }, { hty0: IrType:Ptr; });
				obj: :nextTmp();
				:emit(inst: IrInst:IrCall(dst: obj, hasDst: true, retType: hty0, callee: owner0 . '_' . seg0 . '__ensure', argTypes: [], args: []));
				if({ hty0 == IrType:Ptr }, { :emitClaimPool(val: obj); });
				local String is hqn0: '' . hSpec0;
				if({ :clsQNameMap:has(key: hSpec0) }, {
					hqn0: :clsQNameMap:get(key: hSpec0, default: '');
				});
				sname: :cStructName(qname: hqn0);
			}, {
				if({ segments:length() >= 3 }, {
					local String is seg1: segments:get(index: 1);
					local String is hk: seg0 . ':' . seg1;
					if({ :heldFields:has(key: hk) }, {
						local String is owner1: :heldFields:get(key: hk, default: '');
						local Type is hType1: :heldFieldTypes:get(key: owner1 . ':' . seg1, default: Type:EMPTY);
						local String is hSpec1: hType1:name;
						local IrType is hty1: :irTypeForNode(t: hType1);
						if({ hty1 == IrType:Void }, { hty1: IrType:Ptr; });
						obj: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: obj, hasDst: true, retType: hty1, callee: owner1 . '_' . seg1 . '__ensure', argTypes: [], args: []));
						if({ hty1 == IrType:Ptr }, { :emitClaimPool(val: obj); });
						local String is hqn1: '' . hSpec1;
						if({ :clsQNameMap:has(key: hSpec1) }, {
							hqn1: :clsQNameMap:get(key: hSpec1, default: '');
						});
						sname: :cStructName(qname: hqn1);
						segIdx: 2;
					});
				});
			});
		});
		if({ obj == '' && :localSlots:has(key: ':') }, {
			local IrStruct is selfSt: :mod:findStruct(name: :currentClass);
			if({ selfSt:fieldIndex(name: seg0) >= 0 }, {
				obj: :emitLoadLocal(name: ':', ty: IrType:Ptr);
				sname: :currentClass;
				segIdx: 0;
			});
		});
		if({ obj == '' || sname == '' }, { return -1; });
		local Boolean is ok: true;
		while({ ok && segIdx < segments:length() - 1 }, {
			local String is seg: segments:get(index: segIdx);
			local IrStruct is curSt: :mod:findStruct(name: sname);
			local Int is fidx: curSt:fieldIndex(name: seg);
			if({ fidx < 0 }, {
				ok: false;
			}, {
				local String is nextObj: :emitLoadField(objPtr: obj, sname: sname, st: curSt, fidx: fidx, fieldName: seg);
				obj: nextObj;
				local String is fSpec: :baseTypeName(t: :fieldSpecTypes:get(key: sname . ':' . seg, default: ''));
				local String is fqn: '' . fSpec;
				if({ :clsQNameMap:has(key: fSpec) }, {
					fqn: :clsQNameMap:get(key: fSpec, default: '');
				});
				local String is prevSname: sname;
				sname: :cStructName(qname: fqn);
				if({ (sname == '' || :mod:findStruct(name: sname):name == '') && :collidingNames:has(key: fSpec) }, {
					local String is ownerKey: prevSname;
					if({ !:clsMap:has(key: ownerKey) && :structToQName:has(key: ownerKey) }, {
						ownerKey: :structToQName:get(key: ownerKey, default: ownerKey);
					});
					if({ :clsMap:has(key: ownerKey) }, {
						local ClassInfo is ownerCls: :clsMap:get(key: ownerKey, default: ClassInfo(name: '', baseClass: '', members: []));
						local String is resolvedF: :resolveCollidingInScope(scopeCls: ownerCls, bareName: fSpec);
						if({ resolvedF != '' }, { sname: resolvedF; });
					});
				});
				if({ sname == '' || :mod:findStruct(name: sname):name == '' }, {
					ok: false;
				});
			});
			segIdx++;
		});
		if({ !ok }, { return -1; });
		local String is fname: segments:get(index: segments:length() - 1);
		local IrStruct is finalSt: :mod:findStruct(name: sname);
		local Int is finalIdx: finalSt:fieldIndex(name: fname);
		if({ finalIdx < 0 }, { return -1; });
		:pathObjPtr: obj;
		:pathStructName: sname;
		:pathFieldIndex: finalIdx;
		return finalIdx;
	}

	local Function of String is structNameForExpr(Expression is expr){
		local String is rt: expr:getSemType():baseName();
		if({ rt != '' }, {
			local String is qn: rt;
			if({ :clsQNameMap:has(key: rt) }, { qn: '' . :clsQNameMap:get(key: rt, default: ''); });
			local String is cs: :cStructName(qname: qn);
			if({ :mod:findStruct(name: cs):name != '' }, { return cs; });
		});
		return :currentClass;
	}

	local Function is buildMethod(ClassInfo is cls, Member is m, String is fnName){
		local IrType is retTy: :methodReturnType(mt: m:memberType);
		local Boolean is isHeldMethod: m:hasModifier(kw: Keyword:HELD);
		local IrFunction is fn: IrFunction:init(name: fnName, retType: retTy);
		fn:sourceFile: cls:sourceFile;
		fn:line: m:line;
		:currentLine: m:line;
		:currentMethod: m:name;
		if({ !isHeldMethod }, {
			fn:addParam(name: '%self', ty: IrType:Ptr);
		});
		local Int is pi: 0;
		while({ pi < m:params:length() }, {
			local Parameter is p: m:params:get(index: pi);
			fn:addParam(name: '%p_' . p:name, ty: :irTypeFor(specType: p:paramType:name));
			pi++;
		});

		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:localSlots: Map:init();
		:localTypes: Map:init();
		:localIsArc: Map:init();
		:localSpecTypes: Map:init();
		:boxedLocals: Map:init();
		:capturedNames: Map:init();
		:ownedSlots: [];
		:resetScopes();

		local Map of String to Boolean is decls: Map:init();
		times(count: m:params:length(), worker: local Function(Int is dpi){
			local Parameter is dp: m:params:get(index: dpi);
			decls:set(key: dp:name, value: true);
		});
		:collectDeclNamesInStmts(stmts: m:body, decls: decls);
		:collectAllAnonCapturesInStmts(stmts: m:body, decls: decls, out: :capturedNames);
		local Type is retTypeNodeM: :methodReturnTypeNode(mt: m:memberType);
		:curFnRetIsArc: :isArcTypeNode(t: retTypeNodeM);
		:curFnRetSem: SemTypes:fromAstType(t: retTypeNodeM);
		:localSemTypes: Map:init();
		:curFnErrHandlerCallee: '';
		:curFnErrPushedSlot: '';
		:emitPoolEnter();
		:emitDeferFrameEnter(bodyStmts: m:body);

		if({ !isHeldMethod }, {
			# Bind ':' receiver into stack slot
			:localSlots:set(key: ':', value: '%self_slot');
			:localTypes:set(key: ':', value: IrType:Ptr);
			:localIsArc:set(key: ':', value: !:isUnmanagedClass);
			:localSpecTypes:set(key: ':', value: :currentClass);
			:emit(inst: IrInst:Alloca(slot: '%self_slot', ty: IrType:Ptr));
			:emit(inst: IrInst:Store(slot: '%self_slot', val: '%self', ty: IrType:Ptr));
			if({ !:isUnmanagedClass && :clsQNameMap:has(key: 'Pool') && m:name != 'SpecErrorHandler' && m:name != 'destroy' && m:name != 'visitArc' }, {
				local String is errCallee: :findCustomErrorHandlerCallee(clsName: cls:qualifiedName());
				if({ errCallee != '' }, {
					:curFnErrHandlerCallee: errCallee;
					:curFnErrPushedSlot: '%err_pushed_slot';
					:emit(inst: IrInst:Alloca(slot: '%err_pushed_slot', ty: IrType:I1));
					local String is selfAddr: :nextTmp();
					:emit(inst: IrInst:IrCast(dst: selfAddr, val: '%self', fromType: IrType:Ptr, toType: IrType:I64));
					local String is pushedVal: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: pushedVal, hasDst: true, retType: IrType:I1, callee: 'Pool_pushErrorHandler', argTypes: [IrType:Ptr, IrType:I64], args: ['null', selfAddr]));
					:emit(inst: IrInst:Store(slot: '%err_pushed_slot', val: pushedVal, ty: IrType:I1));
				});
			});
		});

		pi: 0;
		while({ pi < m:params:length() }, {
			local Parameter is p: m:params:get(index: pi);
			local IrType is pty: :irTypeFor(specType: p:paramType:name);
			local Boolean is pArc: :isArcTypeNode(t: p:paramType);
			local String is slot: '%slot_' . p:name;
			:localSlots:set(key: p:name, value: slot);
			:localTypes:set(key: p:name, value: pty);
			:localIsArc:set(key: p:name, value: pArc);
			:localSpecTypes:set(key: p:name, value: p:paramType:name);
			if({ p:paramType:isUnion() }, {
				:localSemTypes:set(key: p:name, value: SemTypes:fromAstType(t: p:paramType));
			});
			if({ :capturedNames:has(key: p:name) }, {
				:boxedLocals:set(key: p:name, value: true);
				:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
				local String is boxPtr: :emitNewBox(initVal: '%p_' . p:name, ty: pty, isArc: pArc);
				:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
			}, {
				:emit(inst: IrInst:Alloca(slot: slot, ty: pty));
				:emit(inst: IrInst:Store(slot: slot, val: '%p_' . p:name, ty: pty));
			});
			pi++;
		});

		if({ m:name == 'init' }, {
			:emitFieldDefaults(cls: cls, seen: Map:init());
		});

		:lowerFnBody(stmts: m:body, retTy: retTy);

		if({ !:blkTerminated }, {
			:emitReleaseOwnedLocals();
			:emitPoolExit();
			if({ retTy == IrType:Void }, {
				:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			}, {
				local String is defVal: :emitDefaultVal(ty: retTy);
				:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: retTy));
			});
		});
		:curPoolMark: '';
		:curFnErrHandlerCallee: '';
		:curFnErrPushedSlot: '';
		:curFnUsesDefer: false;
		:curFnDeferExitRan: false;

		:mod:addFunction(fn: fn);
	}

	local Function of String is findCustomErrorHandlerCallee(String is clsName){
		return :findCustomErrorHandlerWalk(clsName: clsName, visited: Map:init());
	}

	local Function of String is findCustomErrorHandlerWalk(String is clsName, Map of String to Boolean is visited){
		if({ clsName == '' || clsName == 'Class' || clsName == 'Stringable' || clsName == 'Loadable' || clsName == 'Any' || clsName == 'Enum' }, {
			return '';
		});
		local String is qn: clsName;
		if({ :clsQNameMap:has(key: clsName) }, {
			qn: '' . :clsQNameMap:get(key: clsName, default: '');
		});
		if({ visited:has(key: qn) || !:clsMap:has(key: qn) }, {
			return '';
		});
		visited:set(key: qn, value: true);
		local ClassInfo is cls: :clsMap:get(key: qn, default: ClassInfo(name: '', baseClass: '', members: []));
		local Int is mi: 0;
		while({ mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' && !m:hasModifier(kw: Keyword:HELD) }, {
				return :irStructNameForClass(cls: cls) . '_SpecErrorHandler';
			});
			mi++;
		});
		local Int is bi: 0;
		while({ bi < cls:baseClasses:length() }, {
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: :resolveBaseClass(cls: cls, bname: bname, clsMap: :clsMap);
			if({ :fullClassKey(cls: bcls) != :fullClassKey(cls: cls) }, {
				local String is found: :findCustomErrorHandlerWalk(clsName: :irStructNameForClass(cls: bcls), visited: visited);
				if({ found != '' }, {
					return found;
				});
			});
			bi++;
		});
		return '';
	}

	local Function of String is emitConstStrVal(String is value){
		local String is dst: :nextTmp();
		local Int is sid: :mod:internStringLiteral(value: value);
		:emit(inst: IrInst:ConstString(dst: dst, strId: sid));
		return dst;
	}

	local Function is collectCallsInStmts([Statement] is stmts, Map of String to Boolean is fnVars, Array of String is outCalls, String is curClsName: ''){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is vn, Expression is ie, Boolean is hi){
					if({ vt:isFunction() }, {
						fnVars:set(key: vn, value: true);
					});
					if({ hi }, {
						:collectCallsInExpr(expr: ie, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					});
				},
				Statement:Assign: local Function(Expression is at, Expression is av){
					:collectCallsInExpr(expr: at, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					:collectCallsInExpr(expr: av, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				},
				Statement:Return: local Function(Expression is re, Boolean is hr){
					if({ hr }, {
						:collectCallsInExpr(expr: re, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					});
				},
				Statement:Expr: local Function(Expression is es){
					:collectCallsInExpr(expr: es, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				}
			], default: {});
		});
	}

	local Function is collectCallsInExpr(Expression is expr, Map of String to Boolean is fnVars, Array of String is outCalls, String is curClsName: ''){
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is opnd){
				:collectCallsInExpr(expr: opnd, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				:collectCallsInExpr(expr: l, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				:collectCallsInExpr(expr: r, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				:collectCallsInExpr(expr: inner, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				times(count: args:length(), worker: local Function(Int is ai){
					:collectCallsInExpr(expr: args:get(index: ai), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			},
			Expression:FieldAccess: local Function(Expression is t, String is _f){
				:collectCallsInExpr(expr: t, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Index: local Function(Expression is t, Expression is idx){
				:collectCallsInExpr(expr: t, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				:collectCallsInExpr(expr: idx, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					:collectCallsInExpr(expr: items:get(index: ii), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				times(count: keys:length(), worker: local Function(Int is mi){
					:collectCallsInExpr(expr: keys:get(index: mi), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					:collectCallsInExpr(expr: vals:get(index: mi), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				times(count: subParams:length(), worker: local Function(Int is pi){
					local Parameter is sp: subParams:get(index: pi);
					if({ sp:paramType:isFunction() }, {
						fnVars:set(key: sp:name, value: true);
					});
				});
				:collectCallsInStmts(stmts: subBody, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Call: local Function(CallData is call){
				local String is cnm: call:name;
				if({ cnm == 'callCatching' }, {
					return;
				});
				if({ cnm == 'raiseError' || cnm == 'raisePendingError' || cnm == 'raisePendingErrorAddr' || cnm == 'invokeVoid' || cnm == 'invoke_void' }, {
					outCalls:add(item: '__UNWIND_SEED__');
				});
				if({ call:isBareCall && fnVars:has(key: cnm) }, {
					outCalls:add(item: '__UNWIND_SEED__');
				});
				if({ cnm == 'init' }, {
					match(on: call:target, when: [
						Expression:Ident: local Function(String is tname){
							if({ tname != ':' && tname != '' }, {
								outCalls:add(item: :cStructName(qname: tname) . '_init');
							});
						}
					], default: {});
				}, {
					if({ cnm != 'if' && cnm != 'while' && cnm != 'until' && cnm != 'repeat' && cnm != 'match' && cnm != 'branch' && cnm != 'lazy' && cnm != 'eval' && cnm != 'get' && cnm != 'set' && cnm != 'add' && cnm != 'length' && cnm != 'has' && cnm != 'toString' && cnm != 'destroy' }, {
						local SemType is rtSem: call:target:getSemType();
						local String is recvStruct: '';
						if({ !rtSem:isEmpty() && !rtSem:isAny() }, {
							local String is rBase: rtSem:baseName();
							if({ !:clsMap:has(key: rBase) }, {
								rBase: rtSem:rootName();
							});
							if({ :clsMap:has(key: rBase) }, {
								recvStruct: :cStructName(qname: rBase);
							});
						});
						if({ recvStruct == '' }, {
							match(on: call:target, when: [
								Expression:Ident: local Function(String is tname){
									if({ tname == ':' && curClsName != '' }, {
										recvStruct: curClsName;
									}, {
										if({ tname != '' && :clsMap:has(key: tname) }, {
											recvStruct: :cStructName(qname: tname);
										});
									});
								}
							], default: {});
						});
						if({ recvStruct != '' }, {
							local String is ovSuf: if({ call:overloadIndex > 0 }, { '_' . ((call:overloadIndex + 1) as String) }, { '' });
							outCalls:add(item: recvStruct . '_' . cnm . ovSuf);
						}, {
							outCalls:add(item: '__ANY__:' . cnm);
						});
					});
				});
				:collectCallsInExpr(expr: call:target, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				times(count: call:args:length(), worker: local Function(Int is cai){
					local NamedArg is cna: call:args:get(index: cai);
					:collectCallsInExpr(expr: cna:value, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			}
		], default: {});
	}

	local Function is markMethodCanUnwind(ClassInfo is cls, String is sname, String is bareName, String is fnSym){
		:canUnwindCallees:set(key: fnSym, value: true);
		local String is basePrefix: sname . '_' . bareName;
		local String is ovSuf: if({ fnSym:length() > basePrefix:length() && fnSym:startsWith(prefix: basePrefix) }, {
			fnSym:substring(start: basePrefix:length(), end: fnSym:length())
		}, { '' });
		if({ bareName != 'init' }, {
			:canUnwindMethodNames:set(key: bareName, value: true);
			local Array of String is ancs: Array();
			:collectAncestors(cls: cls, seen: Map:init(), out: ancs);
			if({ :specBaseMap:has(key: cls:qualifiedName()) }, {
				local String is gb: :specBaseMap:get(key: cls:qualifiedName(), default: '');
				if({ gb != '' }, {
					ancs:add(item: gb);
				});
			});
			times(count: ancs:length(), worker: local Function(Int is ai){
				local String is anc: ancs:get(index: ai, default: '');
				if({ anc != '' }, {
					:canUnwindCallees:set(key: :cStructName(qname: anc) . '_' . bareName . ovSuf, value: true);
				});
			});
		});
	}

	local Function is computeCanUnwind([ClassInfo] is allClasses){
		:canUnwindCallees: Map:init();
		:canUnwindMethodNames: Map:init();
		local Array of String is methodSyms: Array();
		local Array of String is methodBareNames: Array();
		local Array of String is methodSnames: Array();
		local [ClassInfo] is methodClasses: [];
		local [Int] is methodCallStarts: [];
		local [Int] is methodCallEnds: [];
		local Array of String is flatCalls: Array();

		times(count: allClasses:length(), worker: local Function(Int is ci){
			local ClassInfo is cls: allClasses:get(index: ci);
			if({ !:bindings:isSysinternal(cls: cls) }, {
				local String is sname: :irStructNameForClass(cls: cls);
				local Map of String to Int is mCounts: Map:init();
				times(count: cls:members:length(), worker: local Function(Int is mi){
					local Member is m: cls:members:get(index: mi);
					if({ m:kind == MemberKind:METHOD && m:body:length() > 0 && m:name != 'destroy' }, {
						local Int is ovIdx: mCounts:get(key: m:name, default: 0);
						mCounts:set(key: m:name, value: ovIdx + 1);
						local String is fnSym: if({ ovIdx > 0 }, { sname . '_' . m:name . '_' . ((ovIdx + 1) as String) }, { sname . '_' . m:name });
						local Map of String to Boolean is fnVars: Map:init();
						times(count: m:params:length(), worker: local Function(Int is pi){
							local Parameter is p: m:params:get(index: pi);
							if({ p:paramType:isFunction() }, {
								fnVars:set(key: p:name, value: true);
							});
						});
						local Int is startIdx: flatCalls:length();
						:collectCallsInStmts(stmts: m:body, fnVars: fnVars, outCalls: flatCalls, curClsName: sname);
						local Int is endIdx: flatCalls:length();
						local Boolean is hasSeed: false;
						range(start: startIdx, end: endIdx, worker: local Function(Int is ki){
							if({ flatCalls:get(index: ki, default: '') == '__UNWIND_SEED__' }, {
								hasSeed: true;
							});
						});
						if({ hasSeed }, {
							:markMethodCanUnwind(cls: cls, sname: sname, bareName: m:name, fnSym: fnSym);
						}, {
							methodSyms:add(item: fnSym);
							methodBareNames:add(item: m:name);
							methodSnames:add(item: sname);
							methodClasses:push(item: cls);
							methodCallStarts:push(item: startIdx);
							methodCallEnds:push(item: endIdx);
						});
					});
				});
			});
		});

		local Boolean is changed: true;
		while({ changed }, {
			changed: false;
			times(count: methodSyms:length(), worker: local Function(Int is idx){
				local String is sym: methodSyms:get(index: idx, default: '');
				if({ !:canUnwindCallees:has(key: sym) }, {
					local Int is sIdx: methodCallStarts:get(index: idx);
					local Int is eIdx: methodCallEnds:get(index: idx);
					local Boolean is hits: false;
					local Int is ki: sIdx;
					while({ ki < eIdx && !hits }, {
						local String is c: flatCalls:get(index: ki, default: '');
						if({ c:startsWith(prefix: '__ANY__:') }, {
							if({ :canUnwindMethodNames:has(key: c:substring(start: 8, end: c:length())) }, {
								hits: true;
							});
						}, {
							if({ :canUnwindCallees:has(key: c) }, {
								hits: true;
							});
						});
						ki++;
					});
					if({ hits }, {
						local String is bname: methodBareNames:get(index: idx, default: '');
						local String is msname: methodSnames:get(index: idx, default: '');
						local ClassInfo is mcls: methodClasses:get(index: idx);
						:markMethodCanUnwind(cls: mcls, sname: msname, bareName: bname, fnSym: sym);
						changed: true;
					});
				});
			});
		});
	}

	local Function of Boolean is shouldEmitUnwindCheck(String is callee){
		if({ :isUnmanagedClass }, { return false; });
		if({ !:clsQNameMap:has(key: 'Pool') }, { return false; });
		if({ :currentMethod == 'destroy' || :currentMethod == 'visitArc' || :currentMethod:endsWith(suffix: '__ensure') || :currentMethod:endsWith(suffix: '__lazy_init') }, {
			return false;
		});
		if({ callee == '__indirect__' }, {
			return true;
		});
		if({ :canUnwindCallees:has(key: callee) }, {
			return true;
		});
		return false;
	}

	Function is emitUnwindCurrentFrame(Boolean is recordFrame){
		if({ :curLazyStateResetSlot != '' }, {
			local String is rsp: :nextTmp();
			:emit(inst: IrInst:Load(dst: rsp, slot: :curLazyStateResetSlot, ty: IrType:I64));
			local String is rstate: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: rstate, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [rsp]));
			local String is rOne: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: rOne, value: 1));
			local String is rPending: :nextTmp();
			:emit(inst: IrInst:Cmp(dst: rPending, op: '==', lhs: rstate, rhs: rOne, ty: IrType:I64));
			local String is rDoLbl: :nextLabel(prefix: 'lazy_reset');
			local String is rSkipLbl: :nextLabel(prefix: 'lazy_keep');
			:terminate(inst: IrInst:CondBr(cond: rPending, thenLabel: rDoLbl, elseLabel: rSkipLbl));
			local IrBlock is rDoBlk: :curFn:addBlock(label: rDoLbl);
			:switchBlock(blk: rDoBlk);
			local String is rZero: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: rZero, value: 0));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [rsp, rZero]));
			:terminate(inst: IrInst:Br(target: rSkipLbl));
			local IrBlock is rSkipBlk: :curFn:addBlock(label: rSkipLbl);
			:switchBlock(blk: rSkipBlk);
		});
		if({ recordFrame && :clsQNameMap:has(key: 'Pool') }, {
			local String is cStr: :emitConstStrVal(value: :currentClass);
			local String is mStr: :emitConstStrVal(value: :currentMethod);
			local String is fStr: :emitConstStrVal(value: :curFn:sourceFile);
			local String is lVal: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: lVal, value: :currentLine));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_recordPendingFrame', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I64], args: ['null', cStr, mStr, fStr, lVal]));
		});
		# Deferred cleanups run BEFORE the handler walk:
		# both unwind entries (raise sites and post-call pending checks)
		# funnel through here.
		if({ :curFnUsesDefer && !:curFnDeferExitRan }, {
			:emitDeferFrameExit();
			:curFnDeferExitRan: true;
		});
		if({ :curFnErrHandlerCallee != '' && :curFnErrPushedSlot != '' }, {
			local String is pushedVal: :nextTmp();
			:emit(inst: IrInst:Load(dst: pushedVal, slot: :curFnErrPushedSlot, ty: IrType:I1));
			local String is handleLbl: :nextLabel(prefix: 'err_handle');
			local String is exitLbl: :nextLabel(prefix: 'err_exit');
			:terminate(inst: IrInst:CondBr(cond: pushedVal, thenLabel: handleLbl, elseLabel: exitLbl));

			local IrBlock is handleBlk: :curFn:addBlock(label: handleLbl);
			:switchBlock(blk: handleBlk);
			local String is trueB: :nextTmp();
			:emit(inst: IrInst:ConstBool(dst: trueB, value: true));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_popErrorHandler', argTypes: [IrType:Ptr, IrType:I1], args: ['null', trueB]));
			local String is falseB: :nextTmp();
			:emit(inst: IrInst:ConstBool(dst: falseB, value: false));
			:emit(inst: IrInst:Store(slot: :curFnErrPushedSlot, val: falseB, ty: IrType:I1));

			local String is errAddr: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: errAddr, hasDst: true, retType: IrType:I64, callee: 'Pool_takePendingError', argTypes: [IrType:Ptr], args: ['null']));
			local String is errPtr: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: errPtr, val: errAddr, fromType: IrType:I64, toType: IrType:Ptr));
			local String is selfVal: :emitLoadLocal(name: ':', ty: IrType:Ptr);
			local String is handledVal: :nextTmp();
			local IrStruct is curSt: :mod:findStruct(name: :currentClass);
			local Int is ehSlot: curSt:vtableSlot(mname: 'SpecErrorHandler');
			if({ ehSlot >= 0 }, {
				local String is vtPtrAddr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: selfVal, structName: :currentClass, fieldIndex: 1));
				local String is vtBase: :nextTmp();
				:emit(inst: IrInst:Load(dst: vtBase, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is slotPtr: :nextTmp();
				:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: ehSlot));
				local String is fnPtr: :nextTmp();
				:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
				:emit(inst: IrInst:IndirectCall(dst: handledVal, hasDst: true, retType: IrType:I1, fnPtr: fnPtr, argTypes: [IrType:Ptr, IrType:Ptr], args: [selfVal, errPtr]));
			}, {
				:emit(inst: IrInst:IrCall(dst: handledVal, hasDst: true, retType: IrType:I1, callee: :curFnErrHandlerCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [selfVal, errPtr]));
			});
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_finishErrorHandler', argTypes: [IrType:Ptr, IrType:I64, IrType:I1], args: ['null', errAddr, handledVal]));
			:terminate(inst: IrInst:Br(target: exitLbl));

			local IrBlock is exitBlk: :curFn:addBlock(label: exitLbl);
			:switchBlock(blk: exitBlk);
		});
		:emitReleaseOwnedLocals();
		:emitPoolExit();
		# The defer-exit dedup flag is scoped to THIS unwind block: every
		# unwind block and every normal return is an independent exit
		# path, and each must run this frame's cleanups.
		:curFnDeferExitRan: false;
		if({ :curFn:retType == IrType:Void }, {
			:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		}, {
			local String is defVal: :emitDefaultVal(ty: :curFn:retType);
			:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: :curFn:retType));
		});
	}

	Function is emitCheckUnwindAfterCall(String is callee){
		if({ !:shouldEmitUnwindCheck(callee: callee) }, { return; });
		local String is fifteenVal: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: fifteenVal, value: 15));
		local String is pendAddr: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: pendAddr, hasDst: true, retType: IrType:I64, callee: '__spec_mem_tls_get_i64', argTypes: [IrType:I64], args: [fifteenVal]));
		local String is zeroAddr: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: zeroAddr, value: 0));
		local String is hasPend: :nextTmp();
		:emit(inst: IrInst:Cmp(dst: hasPend, op: '!=', lhs: pendAddr, rhs: zeroAddr, ty: IrType:I64));
		# Inside a try body region the local catch consumes the pending
		# error instead of the frame's unwind path.
		local String is unwindLbl: :curInlineCatchLbl;
		if({ unwindLbl == '' }, {
			unwindLbl: :nextLabel(prefix: 'err_unwind');
		});
		local String is contLbl: :nextLabel(prefix: 'err_cont');
		:terminate(inst: IrInst:CondBr(cond: hasPend, thenLabel: unwindLbl, elseLabel: contLbl));

		if({ :curInlineCatchLbl == '' }, {
			local IrBlock is unwindBlk: :curFn:addBlock(label: unwindLbl);
			:switchBlock(blk: unwindBlk);
			:emitUnwindCurrentFrame(recordFrame: true);
		});

		local IrBlock is contBlk: :curFn:addBlock(label: contLbl);
		:switchBlock(blk: contBlk);
	}

	local Function is emitReleaseOwnedLocals(){
		# Deferred cleanups of this frame run before any teardown on normal
		# exits. On the unwind path the frame-exit emission has already run
		# them (before the handler walk) and set curFnDeferExitRan, so this
		# is a no-op there.
		if({ :curFnUsesDefer && !:curFnDeferExitRan }, {
			:emitDeferFrameExit();
		});
		if({ :curFnErrPushedSlot != '' }, {
			local String is pushedNow: :nextTmp();
			:emit(inst: IrInst:Load(dst: pushedNow, slot: :curFnErrPushedSlot, ty: IrType:I1));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_popErrorHandler', argTypes: [IrType:Ptr, IrType:I1], args: ['null', pushedNow]));
			local String is falseVal: :nextTmp();
			:emit(inst: IrInst:ConstBool(dst: falseVal, value: false));
			:emit(inst: IrInst:Store(slot: :curFnErrPushedSlot, val: falseVal, ty: IrType:I1));
		});
		# Autorelease ownership: locals own NOTHING; every fresh allocation is
		# claimed once to the frame pool and released by emitPoolExit().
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

	Function is lowerStmts([Statement] is stmts){
		local Int is i: 0;
		while({ i < stmts:length() && !:blkTerminated }, {
			:lowerStmt(stmt: stmts:get(index: i));
			i++;
		});
	}

	Function is lowerFnBody([Statement] is stmts, IrType is retTy){
		local Int is n: stmts:length();
		if({ retTy == IrType:Void || n == 0 }, {
			:lowerStmts(stmts: stmts);
			return;
		});
		local Int is i: 0;
		while({ i < n - 1 && !:blkTerminated }, {
			:lowerStmt(stmt: stmts:get(index: i));
			i++;
		});
		if({ !:blkTerminated }, {
			local Statement is lastStmt: stmts:get(index: n - 1);
			local Boolean is promoted: false;
			match(on: lastStmt, when: [
				Statement:Expr: local Function(Expression is exprStmt){
					local SemType is rtSem: exprStmt:getSemType();
					if({ !rtSem:isEmpty() && !rtSem:isVoid() }, {
						promoted: true;
						local Statement is retStmt: Statement:Return(returnExpr: exprStmt, hasReturnExpr: true);
						retStmt:line: lastStmt:line;
						:lowerStmt(stmt: retStmt);
					});
				},
				else: {}
			]);
			if({ !promoted }, {
				:lowerStmt(stmt: lastStmt);
			});
		});
	}

	Function is lowerStmt(Statement is stmt){
		local Int is prevLine: :currentLine;
		if({ stmt:line > 0 }, { :currentLine: stmt:line; });
		match(on: stmt, when: [
			Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
				local IrType is vty: :irTypeFor(specType: varType:name);
				local Boolean is vIsArc: :isArcTypeNode(t: varType);
				local String is slot: '%var_' . varName . '_' . (:nextTmp());
				# Clean '%' from slot suffix so LLVM identifier is valid
				slot: '%var_' . varName . '_' . (:tmpCounter as String);
				local Boolean is isBoxed: :capturedNames:has(key: varName);
				:bindLocal(name: varName, slot: slot, ty: vty, isArc: vIsArc, specType: varType:name, isBoxed: isBoxed);
				local Boolean is declInEntry: :curBlk:label == 'entry';
				if({ isBoxed }, {
					:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
				}, {
					:emit(inst: IrInst:Alloca(slot: slot, ty: vty));
				});
				if({ hasInit }, {
					if({ :isLazyCallExpr(expr: initExpr) }, {
						local String is _stmp: :nextTmp();
						local String is stateSlot: '%lazy_state_' . varName . '_' . (:tmpCounter as String);
						:emit(inst: IrInst:Alloca(slot: stateSlot, ty: IrType:I64));
						local String is zeroState: :nextTmp();
						:emit(inst: IrInst:ConstInt(dst: zeroState, value: 0));
						:emit(inst: IrInst:Store(slot: stateSlot, val: zeroState, ty: IrType:I64));
						:lazyLocalStateSlots:set(key: varName, value: stateSlot);
						:lazyLocalExprs:set(key: varName, value: :getLazyBodyExpr(expr: initExpr));
						local String is lDefVal: :emitDefaultVal(ty: vty);
						if({ isBoxed }, {
							local String is lBoxPtr: :emitNewBox(initVal: lDefVal, ty: vty, isArc: vIsArc);
							:emit(inst: IrInst:Store(slot: slot, val: lBoxPtr, ty: IrType:Ptr));
						}, {
							:emit(inst: IrInst:Store(slot: slot, val: lDefVal, ty: vty));
						});
					}, {
						local String is prevMapK: :expectedMapKeyType;
						local String is prevMapV: :expectedMapValType;
						if({ varType:name == 'Map' && varType:params:length() >= 1 }, {
							local Type is mkp0: varType:params:get(index: 0);
							:expectedMapKeyType: mkp0:name;
							if({ varType:params:length() >= 2 }, {
								local Type is mkp1: varType:params:get(index: 1);
								:expectedMapValType: mkp1:name;
							});
						});
						local String is val: :lowerExpr(expr: initExpr);
						:expectedMapKeyType: prevMapK;
						:expectedMapValType: prevMapV;
						local IrType is initTy: :irTypeForSem(st: initExpr:getSemType());
						if({ varType:isUnion() }, {
							local SemType is varUnionSem: SemTypes:fromAstType(t: varType);
							:localSemTypes:set(key: varName, value: varUnionSem);
							val: :emitPackUnionIfNeeded(val: val, valTy: initTy, srcSem: initExpr:getSemType(), targetSem: varUnionSem);
							initTy: IrType:Ptr;
						});
						val: :castIfNeeded(val: val, fromTy: initTy, toTy: vty);
						if({ val == '' }, {
							if({ vty == IrType:Ptr }, {
								:addError(msg: 'Variable initializer for \'' . varName . '\' lowered to empty value.');
							});
							val: :emitDefaultVal(ty: vty);
						});
						local Boolean is isStrLitInit: false;
						match(on: initExpr, when: [
							Expression:StringLit: local Function(String is sv){ isStrLitInit: true; }
						], default: {});
						if({ varType:name == 'String' && isStrLitInit && val != '' && val != 'null' }, {
							local String is strCopy: :nextTmp();
							:emit(inst: IrInst:IrCall(dst: strCopy, hasDst: true, retType: IrType:Ptr, callee: 'spec_string_copy', argTypes: [IrType:Ptr], args: [val]));
							:emitClaimPool(val: strCopy);
							val: strCopy;
						});
						if({ isBoxed }, {
							local String is boxPtr: :emitNewBox(initVal: val, ty: vty, isArc: vIsArc);
							:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
						}, {
							if({ vIsArc && vty == IrType:Ptr && :curPoolMark != '' && val != '' && val != 'null' }, {
								:emit(inst: IrInst:Retain(val: val));
								:emitClaimPool(val: val);
							});
							:emit(inst: IrInst:Store(slot: slot, val: val, ty: vty));
						});
					});
				}, {
					local String is defVal: :emitDefaultVal(ty: vty);
					if({ varType:isUnion() }, {
						:localSemTypes:set(key: varName, value: SemTypes:fromAstType(t: varType));
					});
					local String is varBase: :specBaseMap:get(key: varType:name, default: '');
					local Type is listElemNode: varType:elemType();
					if({ listElemNode:name == '' && varBase == 'List' && :specClassArgsMap:has(key: varType:name) }, {
						local [Type] is emptyTypes: [];
						local [Type] is lArgs: :specClassArgsMap:get(key: varType:name, default: emptyTypes);
						if({ lArgs:length() >= 1 }, {
							listElemNode: lArgs:get(index: 0);
						});
					});
					local Boolean is isByteListVar: (varType:isList() || varBase == 'List') && Primitive:of(listElemNode:name) == Primitive:BYTE;
					if({ varType:isList() || varBase == 'List' }, {
						local String is listStruct: :cStructName(qname: varType:name);
						if({ :mod:findStruct(name: listStruct):name != '' }, {
							defVal: :nextTmp();
							:emit(inst: IrInst:AllocObj(dst: defVal, structName: listStruct, destroyFn: :destroyFnFor(structName: listStruct)));
							local String is bmV: :nextTmp();
							:emit(inst: IrInst:ConstBool(dst: bmV, value: isByteListVar));
							local String is ekV: :nextTmp();
							local Int is ekInt: if({ !isByteListVar && (listElemNode:name == '' || :isArcTypeNode(t: listElemNode) || listElemNode:isAny()) }, { 1 }, { 0 });
							:emit(inst: IrInst:ConstInt(dst: ekV, value: ekInt));
							:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: listStruct . '_init', argTypes: [IrType:Ptr, IrType:I1, IrType:I64], args: [defVal, bmV, ekV]));
							:emitClaimPool(val: defVal);
						}, {
							:addError(msg: 'Cannot allocate List struct \'' . listStruct . '\'.');
						});
					});
					if({ isBoxed }, {
						local String is boxPtr: :emitNewBox(initVal: defVal, ty: vty, isArc: vIsArc);
						:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
					}, {
						:emit(inst: IrInst:Store(slot: slot, val: defVal, ty: vty));
					});
				});
			},
			Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
				if({ :tryLowerAppendChain(assignTarget: assignTarget, assignValue: assignValue) }, {
					:currentLine: prevLine;
					return;
				});
				local String is prevMapK: :expectedMapKeyType;
				local String is prevMapV: :expectedMapValType;
				:setAssignTargetMapHints(assignTarget: assignTarget);
				local String is val: :lowerExpr(expr: assignValue);
				:expectedMapKeyType: prevMapK;
				:expectedMapValType: prevMapV;
				local IrType is valTy: :irTypeForSem(st: assignValue:getSemType());
				match(on: assignTarget, when: [
					Expression:Ident: local Function(String is name){
						if({ :localSlots:has(key: name) }, {
							local IrType is ty: :localTypes:get(key: name, default: IrType:I64);
							local Boolean is isArc: :localIsArc:get(key: name, default: false);
							local String is cval: val;
							local IrType is cvalTy: valTy;
							if({ :localSemTypes:has(key: name) }, {
								local SemType is locU: :localSemTypes:get(key: name, default: SemTypes:EMPTY);
								if({ locU:isUnion() }, {
									cval: :emitPackUnionIfNeeded(val: cval, valTy: cvalTy, srcSem: assignValue:getSemType(), targetSem: locU);
									cvalTy: IrType:Ptr;
								});
							});
							cval: :castIfNeeded(val: cval, fromTy: cvalTy, toTy: ty);
							local Boolean is isStrLitAsgn: false;
							match(on: assignValue, when: [
								Expression:StringLit: local Function(String is _sv){ isStrLitAsgn: true; }
							], default: {});
							if({ isStrLitAsgn && !:boxedLocals:has(key: name) && (:localSpecTypes:get(key: name, default: '') == 'String' || :localSpecTypes:get(key: name, default: '') == 'Str') && cval != '' && cval != 'null' }, {
								if({ :lazyLocalStateSlots:has(key: name) }, {
									local String is stSlot: :lazyLocalStateSlots:get(key: name, default: '');
									local String is twoV: :nextTmp();
									:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
									:emit(inst: IrInst:Store(slot: stSlot, val: twoV, ty: IrType:I64));
								});
								local String is slot: :localSlots:get(key: name, default: '');
								local String is strCopy: :nextTmp();
								:emit(inst: IrInst:IrCall(dst: strCopy, hasDst: true, retType: IrType:Ptr, callee: 'spec_string_copy', argTypes: [IrType:Ptr], args: [cval]));
								:emitClaimPool(val: strCopy);
								:emit(inst: IrInst:Store(slot: slot, val: strCopy, ty: IrType:Ptr));
							}, {
								:emitStoreLocal(name: name, val: cval, ty: ty, isArc: isArc);
							});
						}, {
							local String is hk: :currentClass . ':' . name;
							if({ :heldFields:has(key: hk) }, {
								local String is owner: :heldFields:get(key: hk, default: '');
								local Type is hTypeNode: :heldFieldTypes:get(key: owner . ':' . name, default: Type:EMPTY);
								local IrType is hty: :irTypeForNode(t: hTypeNode);
								if({ hty == IrType:Void }, { hty: IrType:Ptr; });
								local String is hcval: :castIfNeeded(val: val, fromTy: valTy, toTy: hty);
								if({ :isArcTypeNode(t: hTypeNode) && hty == IrType:Ptr }, {
									if({ hcval != '' && hcval != 'null' }, {
										:emit(inst: IrInst:Retain(val: hcval));
									});
									local String is oldHVal: :nextTmp();
									:emit(inst: IrInst:Load(dst: oldHVal, slot: '@.held_val.' . owner . '.' . name, ty: IrType:Ptr));
									:emitClaimPool(val: oldHVal);
								});
								:emit(inst: IrInst:Store(slot: '@.held_val.' . owner . '.' . name, val: hcval, ty: hty));
								local String is hStateAddr: :nextTmp();
								:emit(inst: IrInst:IrCast(dst: hStateAddr, val: '@.held_init.' . owner . '.' . name, fromType: IrType:Ptr, toType: IrType:I64));
								local String is hTwo: :nextTmp();
								:emit(inst: IrInst:ConstInt(dst: hTwo, value: 2));
								:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [hStateAddr, hTwo]));
							}, {
								if({ :localSlots:has(key: ':') }, {
									local IrStruct is selfSt: :mod:findStruct(name: :currentClass);
									local Int is sfidx: selfSt:fieldIndex(name: name);
									if({ sfidx >= 0 }, {
										local String is selfObj: :emitLoadLocal(name: ':', ty: IrType:Ptr);
										local IrType is sfty: selfSt:fieldTypes:get(index: sfidx);
										local Boolean is sfIsArc: selfSt:fieldIsArc:get(index: sfidx);
										local String is scval: val;
										local IrType is scvalTy: valTy;
										local String is sfKey: :currentClass . ':' . name;
										if({ :fieldSemTypes:has(key: sfKey) }, {
											local SemType is sfU: :fieldSemTypes:get(key: sfKey, default: SemTypes:EMPTY);
											if({ sfU:isUnion() }, {
												scval: :emitPackUnionIfNeeded(val: scval, valTy: scvalTy, srcSem: assignValue:getSemType(), targetSem: sfU);
												scvalTy: IrType:Ptr;
											});
										});
										scval: :castIfNeeded(val: scval, fromTy: scvalTy, toTy: sfty);
										local String is sptr: :nextTmp();
										:emit(inst: IrInst:FieldPtr(dst: sptr, objPtr: selfObj, structName: :currentClass, fieldIndex: sfidx));
										if({ sfIsArc }, {
											if({ scval != '' && scval != 'null' }, {
												:emit(inst: IrInst:Retain(val: scval));
											});
											local String is oldSfVal: :nextTmp();
											:emit(inst: IrInst:Load(dst: oldSfVal, slot: sptr, ty: IrType:Ptr));
											:emitClaimPool(val: oldSfVal);
										}, {
											:emitStoreAnyFieldArc(objPtr: selfObj, sname: :currentClass, st: selfSt, fieldName: name, fPtr: sptr, newVal: scval, valExpr: assignValue);
										});
										:emit(inst: IrInst:Store(slot: sptr, val: scval, ty: sfty));
										:emitMarkLazyFieldDone(objPtr: selfObj, sname: :currentClass, st: selfSt, fieldName: name);
									});
								});
							});
						});
					},
					Expression:FieldAccess: local Function(Expression is target, String is fieldName){
						local String is obj: :lowerExpr(expr: target);
						local String is sname: :structNameForExpr(expr: target);
						local IrStruct is st: :mod:findStruct(name: sname);
						local Int is fidx: st:fieldIndex(name: fieldName);
						if({ fidx >= 0 }, {
							local IrType is fty: st:fieldTypes:get(index: fidx);
							local Boolean is fIsArc: st:fieldIsArc:get(index: fidx);
							local String is cval: val;
							local IrType is cvalTy: valTy;
							local String is faKey: sname . ':' . fieldName;
							if({ :fieldSemTypes:has(key: faKey) }, {
								local SemType is faU: :fieldSemTypes:get(key: faKey, default: SemTypes:EMPTY);
								if({ faU:isUnion() }, {
									cval: :emitPackUnionIfNeeded(val: cval, valTy: cvalTy, srcSem: assignValue:getSemType(), targetSem: faU);
									cvalTy: IrType:Ptr;
								});
							});
							cval: :castIfNeeded(val: cval, fromTy: cvalTy, toTy: fty);
							local String is ptr: :nextTmp();
							:emit(inst: IrInst:FieldPtr(dst: ptr, objPtr: obj, structName: sname, fieldIndex: fidx));
							if({ fIsArc }, {
								if({ cval != '' && cval != 'null' }, {
									:emit(inst: IrInst:Retain(val: cval));
								});
								local String is oldFVal: :nextTmp();
								:emit(inst: IrInst:Load(dst: oldFVal, slot: ptr, ty: IrType:Ptr));
								:emitClaimPool(val: oldFVal);
							}, {
								:emitStoreAnyFieldArc(objPtr: obj, sname: sname, st: st, fieldName: fieldName, fPtr: ptr, newVal: cval, valExpr: assignValue);
							});
							:emit(inst: IrInst:Store(slot: ptr, val: cval, ty: fty));
							:emitMarkLazyFieldDone(objPtr: obj, sname: sname, st: st, fieldName: fieldName);
						});
					},
					Expression:Path: local Function([String] is segments){
						if({ segments:length() >= 2 }, {
							local String is seg0: segments:get(index: 0);
							local String is seg1: segments:get(index: 1);
							if({ segments:length() == 2 && !:localSlots:has(key: seg0) && :heldFields:has(key: seg0 . ':' . seg1) }, {
								local String is owner: :heldFields:get(key: seg0 . ':' . seg1, default: '');
								local Type is hpTypeNode: :heldFieldTypes:get(key: owner . ':' . seg1, default: Type:EMPTY);
								local IrType is hty: :irTypeForNode(t: hpTypeNode);
								if({ hty == IrType:Void }, { hty: IrType:Ptr; });
								local String is hpcval: :castIfNeeded(val: val, fromTy: valTy, toTy: hty);
								if({ :isArcTypeNode(t: hpTypeNode) && hty == IrType:Ptr }, {
									if({ hpcval != '' && hpcval != 'null' }, {
										:emit(inst: IrInst:Retain(val: hpcval));
									});
									local String is oldHpVal: :nextTmp();
									:emit(inst: IrInst:Load(dst: oldHpVal, slot: '@.held_val.' . owner . '.' . seg1, ty: IrType:Ptr));
									:emitClaimPool(val: oldHpVal);
								});
								:emit(inst: IrInst:Store(slot: '@.held_val.' . owner . '.' . seg1, val: hpcval, ty: hty));
								local String is hpStateAddr: :nextTmp();
								:emit(inst: IrInst:IrCast(dst: hpStateAddr, val: '@.held_init.' . owner . '.' . seg1, fromType: IrType:Ptr, toType: IrType:I64));
								local String is hpTwo: :nextTmp();
								:emit(inst: IrInst:ConstInt(dst: hpTwo, value: 2));
								:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [hpStateAddr, hpTwo]));
							}, {
								local Int is fidx: :resolvePathField(segments: segments);
								if({ fidx >= 0 }, {
									local String is obj: :pathObjPtr;
									local String is sname: :pathStructName;
									local IrStruct is st: :mod:findStruct(name: sname);
									local IrType is fty: st:fieldTypes:get(index: fidx);
									local Boolean is fIsArc: st:fieldIsArc:get(index: fidx);
									local String is cval: val;
									local IrType is cvalTy: valTy;
									local String is pfKey: sname . ':' . segments:get(index: segments:length() - 1);
									if({ :fieldSemTypes:has(key: pfKey) }, {
										local SemType is pfU: :fieldSemTypes:get(key: pfKey, default: SemTypes:EMPTY);
										if({ pfU:isUnion() }, {
											cval: :emitPackUnionIfNeeded(val: cval, valTy: cvalTy, srcSem: assignValue:getSemType(), targetSem: pfU);
											cvalTy: IrType:Ptr;
										});
									});
									cval: :castIfNeeded(val: cval, fromTy: cvalTy, toTy: fty);
									local String is ptr: :nextTmp();
									:emit(inst: IrInst:FieldPtr(dst: ptr, objPtr: obj, structName: sname, fieldIndex: fidx));
									if({ fIsArc }, {
										if({ cval != '' && cval != 'null' }, {
											:emit(inst: IrInst:Retain(val: cval));
										});
										local String is oldPVal: :nextTmp();
										:emit(inst: IrInst:Load(dst: oldPVal, slot: ptr, ty: IrType:Ptr));
										:emitClaimPool(val: oldPVal);
									}, {
										:emitStoreAnyFieldArc(objPtr: obj, sname: sname, st: st, fieldName: segments:get(index: segments:length() - 1), fPtr: ptr, newVal: cval, valExpr: assignValue);
									});
									:emit(inst: IrInst:Store(slot: ptr, val: cval, ty: fty));
									:emitMarkLazyFieldDone(objPtr: obj, sname: sname, st: st, fieldName: segments:get(index: segments:length() - 1));
								});
							});
						});
					},
					Expression:Index: local Function(Expression is target, Expression is index){
						local String is tv: :lowerExpr(expr: target);
						local String is iv: :lowerExpr(expr: index);
						local SemType is tSem: target:getSemType();
						local String is tType: tSem:baseName();
						if({ tSem:isMap() || :isMapRecvType(specType: tType) }, {
							local String is kp: :castIfNeeded(val: iv, fromTy: :irTypeForSem(st: index:getSemType()), toTy: IrType:Ptr);
							local String is vp: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:Ptr);
							local String is isArcV: :nextTmp();
							:emit(inst: IrInst:ConstBool(dst: isArcV, value: :isArcTypeSem(st: assignValue:getSemType())));
							:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Map_setEntry', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I1], args: [tv, kp, vp, isArcV]));
						}, {
							local String is idxV: :castIfNeeded(val: iv, fromTy: :irTypeForSem(st: index:getSemType()), toTy: IrType:I64);
							local String is vp: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:Ptr);
							local String is setCallee: if({ tSem:isList() || tType:startsWith(prefix: 'List__') || :specBaseMap:get(key: tType, default: '') == 'List' }, { 'List_set' }, { 'Array_set' });
							:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: setCallee, argTypes: [IrType:Ptr, IrType:I64, IrType:Ptr], args: [tv, idxV, vp]));
						});
					}
				], default: {});
			},
			Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
				if({ :inlineReturnEndLbl != '' }, {
					if({ hasReturnExpr && :inlineReturnSlot != '' }, {
						local String is ival: :lowerExpr(expr: returnExpr);
						local IrType is ivalTy: :irTypeForSem(st: returnExpr:getSemType());
						ival: :castIfNeeded(val: ival, fromTy: ivalTy, toTy: :inlineReturnTy);
						:emit(inst: IrInst:Store(slot: :inlineReturnSlot, val: ival, ty: :inlineReturnTy));
					});
					:terminate(inst: IrInst:Br(target: :inlineReturnEndLbl));
					return;
				});
				if({ hasReturnExpr && :curFn:retType != IrType:Void }, {
					local String is val: :lowerExpr(expr: returnExpr);
					local IrType is valTy: :irTypeForSem(st: returnExpr:getSemType());
					if({ :curFnRetSem:isUnion() }, {
						val: :emitPackUnionIfNeeded(val: val, valTy: valTy, srcSem: returnExpr:getSemType(), targetSem: :curFnRetSem);
						valTy: IrType:Ptr;
					});
					val: :castIfNeeded(val: val, fromTy: valTy, toTy: :curFn:retType);
					if({ val == '' }, {
						if({ :curFn:retType == IrType:Ptr }, {
							:addError(msg: 'Return expression lowered to empty value.');
						});
						val: :emitDefaultVal(ty: :curFn:retType);
					});
					if({ val == '0' && :curFn:retType == IrType:Ptr }, {
						:addError(msg: 'Cannot return Void expression from pointer-returning method.');
						val: 'null';
					});
					local Boolean is retExprIsArc: :isArcTypeSem(st: returnExpr:getSemType());
					local Boolean is retNeedsTransfer: (:curFnRetIsArc || retExprIsArc) && :curFn:retType == IrType:Ptr && val != 'null';
					if({ retNeedsTransfer }, {
						:emit(inst: IrInst:Retain(val: val));
						:emitReleaseOwnedLocals();
						:emitPoolExit();
						:emitClaimPool(val: val);
					}, {
						:emitReleaseOwnedLocals();
						if({ :curFn:retType == IrType:Ptr && :curPoolMark != '' && val != 'null' }, {
							:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to_transfer', argTypes: [IrType:I64, IrType:Ptr], args: [:curPoolMark, val]));
						}, {
							:emitPoolExit();
						});
					});
					:terminate(inst: IrInst:Ret(hasVal: true, val: val, ty: :curFn:retType));
				}, {
					if({ hasReturnExpr }, {
						local String is _unusedRet: :lowerExpr(expr: returnExpr);
					});
					:emitReleaseOwnedLocals();
					:emitPoolExit();
					:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
				});
			},
			Statement:Forward: local Function([NamedArg] is args){
				local String is parentFn: :findParentMethodImpl(clsName: :currentClass, methodName: :currentMethod, suffix: '');
				if({ parentFn != '' }, {
					local [IrType] is fArgT: [IrType:Ptr];
					local [String] is fArgV: [:emitLoadLocal(name: ':', ty: IrType:Ptr)];
					:lowerCallArgs(fnKey: parentFn, callArgs: args, argTypes: fArgT, argVals: fArgV);
					local IrType is fRetTy: :methodRetTypes:get(key: parentFn, default: IrType:Void);
					local Boolean is fHasDst: fRetTy != IrType:Void;
					local String is fDst: '';
					if({ fHasDst }, { fDst: :nextTmp(); });
					:emit(inst: IrInst:IrCall(dst: fDst, hasDst: fHasDst, retType: fRetTy, callee: parentFn, argTypes: fArgT, args: fArgV));
					if({ fHasDst }, {
						if({ :curFnRetIsArc && fRetTy == IrType:Ptr && fDst != 'null' }, {
							:emit(inst: IrInst:Retain(val: fDst));
						});
						:emitReleaseOwnedLocals();
						:emitPoolExit();
						if({ :curFnRetIsArc && fRetTy == IrType:Ptr && fDst != 'null' }, {
							:emitClaimPool(val: fDst);
						});
						:terminate(inst: IrInst:Ret(hasVal: true, val: fDst, ty: fRetTy));
					});
				});
			},
			Statement:Expr: local Function(Expression is exprStmt){
				local String is _u0: :lowerExpr(expr: exprStmt);
			}
		], default: {});
		:currentLine: prevLine;
	}

	local Function is setMapHintsFromTypeStr(String is t){
		local Int is toIdx: t:indexOf(search: ' to ', default: -1);
		if({ t:startsWith(prefix: 'Map of ') && toIdx > 7 }, {
			:expectedMapKeyType: t:substring(start: 7, end: toIdx);
			:expectedMapValType: t:substring(start: toIdx + 4, end: t:length());
			return;
		});
		if({ t:startsWith(prefix: 'Map:') }, {
			local String is afterMap: t:substring(start: 4, end: t:length());
			local Int is cIdx: afterMap:indexOf(search: ':', default: -1);
			if({ cIdx > 0 }, {
				:expectedMapKeyType: afterMap:substring(start: 0, end: cIdx);
				:expectedMapValType: afterMap:substring(start: cIdx + 1, end: afterMap:length());
			});
		});
	}

	local Function is setMapHintsFromTypeNode(Type is t){
		if({ t:isMap() && t:params:length() >= 2 }, {
			:expectedMapKeyType: t:mapKeyType():name;
			:expectedMapValType: t:mapValType():name;
		});
	}

	local Function is setAssignTargetMapHints(Expression is assignTarget){
		local SemType is atSem: assignTarget:getSemType();
		if({ atSem:isMap() && atSem:isGeneric() }, {
			:expectedMapKeyType: atSem:mapKeyType():baseName();
			:expectedMapValType: atSem:mapValType():baseName();
			if({ :expectedMapKeyType != '' }, { return; });
		});
		match(on: assignTarget, when: [
			Expression:Ident: local Function(String is name){
				if({ :localSpecTypes:has(key: name) }, {
					:setMapHintsFromTypeStr(t: :localSpecTypes:get(key: name, default: ''));
				}, {
					if({ :fieldSpecTypes:has(key: :currentClass . ':' . name) }, {
						:setMapHintsFromTypeStr(t: :fieldSpecTypes:get(key: :currentClass . ':' . name, default: ''));
					});
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is sname: :structNameForExpr(expr: target);
				if({ :fieldSpecTypes:has(key: sname . ':' . fieldName) }, {
					:setMapHintsFromTypeStr(t: :fieldSpecTypes:get(key: sname . ':' . fieldName, default: ''));
				});
			},
			Expression:Path: local Function([String] is segs){
				if({ segs:length() == 2 && segs:get(index: 0) == ':' }, {
					local String is fn: segs:get(index: 1);
					if({ :fieldSpecTypes:has(key: :currentClass . ':' . fn) }, {
						:setMapHintsFromTypeStr(t: :fieldSpecTypes:get(key: :currentClass . ':' . fn, default: ''));
					});
				});
			}
		], default: {});
	}

	local Function of Boolean is collectAppendChainRhs(Expression is expr, String is targetName, [Expression] is rhsOut){
		return match(on: expr, when: [
			Expression:Binary: local Function of Boolean(String is op, Expression is left, Expression is right){
				if({ op != '.' }, { return false; });
				local Boolean is leftIsTarget: match(on: left, when: [
					Expression:Ident: local Function of Boolean(String is nm){ return nm == targetName; },
					else: { false }
				]);
				if({ leftIsTarget }, {
					rhsOut:push(item: right);
					return true;
				});
				if({ :collectAppendChainRhs(expr: left, targetName: targetName, rhsOut: rhsOut) }, {
					rhsOut:push(item: right);
					return true;
				});
				return false;
			},
			else: { false }
		]);
	}

	local Function of String is emitScalarToString(String is val, IrType is fromTy, String is fromSpec, Boolean is claimPool){
		if({ fromTy == IrType:F32 }, {
			local String is f64v: :castIfNeeded(val: val, fromTy: IrType:F32, toTy: IrType:F64);
			local String is dstF32: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: dstF32, hasDst: true, retType: IrType:Ptr, callee: 'spec_to_string_float', argTypes: [IrType:F64], args: [f64v]));
			if({ claimPool }, { :emitClaimPool(val: dstF32); });
			return dstF32;
		});
		if({ fromTy == IrType:F64 }, {
			local String is dstF64: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: dstF64, hasDst: true, retType: IrType:Ptr, callee: 'spec_to_string_float', argTypes: [IrType:F64], args: [val]));
			if({ claimPool }, { :emitClaimPool(val: dstF64); });
			return dstF64;
		});
		if({ fromTy == IrType:I1 }, {
			local String is dstB: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: dstB, hasDst: true, retType: IrType:Ptr, callee: 'spec_to_string_bool', argTypes: [IrType:I1], args: [val]));
			if({ claimPool }, { :emitClaimPool(val: dstB); });
			return dstB;
		});
		local String is i64v: if({ :isUnsignedSpecType(specType: fromSpec) || fromSpec == Primitive:RAWPTR:value() }, {
			:castIfNeededUnsigned(val: val, fromTy: fromTy, toTy: IrType:I64)
		}, {
			:castIfNeeded(val: val, fromTy: fromTy, toTy: IrType:I64)
		});
		local String is dstI: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: dstI, hasDst: true, retType: IrType:Ptr, callee: 'Str_intToString', argTypes: [IrType:Ptr, IrType:I64], args: ['null', i64v]));
		return dstI;
	}

	local Function of String is lowerConcatRight(Expression is right){
		local String is r: :lowerExpr(expr: right);
		local SemType is rSem: right:getSemType();
		local IrType is rTy: :irTypeForSem(st: rSem);
		if({ :isIntIrType(ty: rTy) || rTy == IrType:F32 || rTy == IrType:F64 || rTy == IrType:I1 || rSem:isRawPtr() }, {
			return :emitScalarToString(val: r, fromTy: rTy, fromSpec: rSem:baseName(), claimPool: true);
		});
		local String is rKey: rSem:toKey();
		if({ rTy == IrType:Ptr && !rSem:isStringLike() && (:clsMap:has(key: rKey) || rSem:isAny()) }, {
			return :emitObjectToString(objVal: r, specType: rKey);
		});
		return r;
	}

	local Function of String is lowerConcatChainNoClaim(Expression is expr){
		return match(on: expr, when: [
			Expression:Binary: local Function of String(String is op, Expression is left, Expression is right){
				if({ op == '.' }, {
					local Boolean is leftIsDot: match(on: left, when: [
						Expression:Binary: local Function of Boolean(String is lop, Expression is _ll, Expression is _lr){ return lop == '.'; },
						else: { false }
					]);
					local String is ls: '';
					if({ leftIsDot }, {
						ls: :lowerConcatChainNoClaim(expr: left);
					}, {
						local String is l: :lowerExpr(expr: left);
						local SemType is lSem: left:getSemType();
						local IrType is lTy: :irTypeForSem(st: lSem);
						if({ :isIntIrType(ty: lTy) || lTy == IrType:F32 || lTy == IrType:F64 || lTy == IrType:I1 || lSem:isRawPtr() }, {
							ls: :emitScalarToString(val: l, fromTy: lTy, fromSpec: lSem:baseName(), claimPool: true);
						}, {
							ls: l;
						});
					});
					local String is rs: :lowerConcatRight(right: right);
					local String is dst: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: IrType:Ptr, callee: 'String_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [ls, rs]));
					return dst;
				});
				return :lowerExpr(expr: expr);
			},
			else: { :lowerExpr(expr: expr) }
		]);
	}

	local Function of Boolean is tryLowerAppendChain(Expression is assignTarget, Expression is assignValue){
		local String is targetName: match(on: assignTarget, when: [
			Expression:Ident: local Function of String(String is nm){ return nm; },
			else: { '' }
		]);
		if({ targetName == '' || !:localSlots:has(key: targetName) || :boxedLocals:has(key: targetName) || :lazyLocalStateSlots:has(key: targetName) }, {
			return false;
		});
		if({ :localSpecTypes:get(key: targetName, default: '') != 'String' && :localSpecTypes:get(key: targetName, default: '') != 'Str' }, {
			return false;
		});
		local [Expression] is rhsList: [];
		if({ !:collectAppendChainRhs(expr: assignValue, targetName: targetName, rhsOut: rhsList) || rhsList:length() == 0 }, {
			return false;
		});
		local String is slot: :localSlots:get(key: targetName, default: '');
		local String is curVal: :nextTmp();
		:emit(inst: IrInst:Load(dst: curVal, slot: slot, ty: IrType:Ptr));
		times(count: rhsList:length(), worker: local Function(Int is ri){
			local String is rs: :lowerConcatRight(right: rhsList:get(index: ri));
			local String is nextVal: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: nextVal, hasDst: true, retType: IrType:Ptr, callee: 'spec_string_concat', argTypes: [IrType:Ptr, IrType:Ptr], args: [curVal, rs]));
			curVal: nextVal;
		});
		:emit(inst: IrInst:Store(slot: slot, val: curVal, ty: IrType:Ptr));
		return true;
	}

	local Function of String is lowerIncDec(String is op, Expression is operand, IrType is ty){
		local String is localName: '';
		local String is slot: '';
		local IrType is slotTy: ty;
		local String is fldObj: '';
		local String is fldSname: '';
		local IrStruct is fldSt: IrStruct:init();
		local Int is fldIdx: -1;
		local String is fldName: '';
		match(on: operand, when: [
			Expression:Ident: local Function(String is name){
				if({ :localSlots:has(key: name) }, {
					slot: :localSlots:get(key: name, default: '');
					slotTy: :localTypes:get(key: name, default: ty);
					localName: name;
				}, {
					if({ :localSlots:has(key: ':') }, {
						local IrStruct is selfSt: :mod:findStruct(name: :currentClass);
						local Int is sfidx: selfSt:fieldIndex(name: name);
						if({ sfidx >= 0 }, {
							local String is selfObj: :emitLoadLocal(name: ':', ty: IrType:Ptr);
							slotTy: selfSt:fieldTypes:get(index: sfidx);
							slot: :nextTmp();
							:emit(inst: IrInst:FieldPtr(dst: slot, objPtr: selfObj, structName: :currentClass, fieldIndex: sfidx));
							fldObj: selfObj;
							fldSname: :currentClass;
							fldSt: selfSt;
							fldIdx: sfidx;
							fldName: name;
						});
					});
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is obj: :lowerExpr(expr: target);
				local String is sname: :structNameForExpr(expr: target);
				local IrStruct is st: :mod:findStruct(name: sname);
				local Int is fidx: st:fieldIndex(name: fieldName);
				if({ fidx >= 0 }, {
					slotTy: st:fieldTypes:get(index: fidx);
					slot: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: slot, objPtr: obj, structName: sname, fieldIndex: fidx));
					fldObj: obj;
					fldSname: sname;
					fldSt: st;
					fldIdx: fidx;
					fldName: fieldName;
				});
			},
			Expression:Path: local Function([String] is segments){
				local Int is fidx: :resolvePathField(segments: segments);
				if({ fidx >= 0 }, {
					local String is obj: :pathObjPtr;
					local String is sname: :pathStructName;
					local IrStruct is st: :mod:findStruct(name: sname);
					slotTy: st:fieldTypes:get(index: fidx);
					slot: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: slot, objPtr: obj, structName: sname, fieldIndex: fidx));
					fldObj: obj;
					fldSname: sname;
					fldSt: st;
					fldIdx: fidx;
					fldName: segments:get(index: segments:length() - 1);
				});
			}
		], default: {});
		if({ slot == '' && localName == '' }, {
			:addError(msg: 'Unary mutation target could not be resolved.');
			return :emitDefaultVal(ty: ty);
		});
		local String is oldVal: '';
		if({ localName != '' }, {
			oldVal: :emitLoadLocal(name: localName, ty: slotTy);
		}, {
			if({ fldIdx >= 0 }, {
				oldVal: :emitLoadField(objPtr: fldObj, sname: fldSname, st: fldSt, fidx: fldIdx, fieldName: fldName);
			}, {
				oldVal: :nextTmp();
				:emit(inst: IrInst:Load(dst: oldVal, slot: slot, ty: slotTy));
			});
		});
		local String is one: :nextTmp();
		if({ slotTy == IrType:F64 }, {
			:emit(inst: IrInst:ConstFloat(dst: one, text: '1.0'));
		}, {
			if({ slotTy == IrType:F32 }, {
				:emit(inst: IrInst:ConstFloat32(dst: one, text: '1.0'));
			}, {
				if({ slotTy == IrType:I64 }, {
					:emit(inst: IrInst:ConstInt(dst: one, value: 1));
				}, {
					:emit(inst: IrInst:ConstIntTy(dst: one, value: 1, ty: slotTy));
				});
			});
		});
		local String is binOp: if({ op == 'post++' || op == '++' }, { '+' }, { '-' });
		local String is newVal: :nextTmp();
		:emit(inst: IrInst:BinOp(dst: newVal, op: binOp, lhs: oldVal, rhs: one, ty: slotTy));
		if({ localName != '' }, {
			:emitStoreLocal(name: localName, val: newVal, ty: slotTy, isArc: false);
		}, {
			:emit(inst: IrInst:Store(slot: slot, val: newVal, ty: slotTy));
			if({ fldIdx >= 0 }, {
				:emitMarkLazyFieldDone(objPtr: fldObj, sname: fldSname, st: fldSt, fieldName: fldName);
			});
		});
		if({ op == 'post++' || op == 'post--' }, {
			return oldVal;
		});
		return newVal;
	}

	local Function of String is emitObjectToString(String is objVal, String is specType){
		if({ specType != '' && specType != 'Any' }, {
			local String is sname: :cStructName(qname: specType);
			local IrStruct is st: :mod:findStruct(name: sname);
			local Int is tsSlot: st:vtableSlot(mname: 'toString');
			if({ tsSlot >= 0 }, {
				local String is vtPtrAddr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: objVal, structName: sname, fieldIndex: 1));
				local String is vtBase: :nextTmp();
				:emit(inst: IrInst:Load(dst: vtBase, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is slotPtr: :nextTmp();
				:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: tsSlot));
				local String is fnPtr: :nextTmp();
				:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
				local String is hasTs: :nextTmp();
				:emit(inst: IrInst:Cmp(dst: hasTs, op: '!=', lhs: fnPtr, rhs: 'null', ty: IrType:Ptr));
				local String is tsResSlot: :nextTmp();
				:emit(inst: IrInst:Alloca(slot: tsResSlot, ty: IrType:Ptr));
				local String is tsCallLbl: :nextLabel(prefix: 'ts_call');
				local String is tsFallbackLbl: :nextLabel(prefix: 'ts_fb');
				local String is tsEndLbl: :nextLabel(prefix: 'ts_end');
				:terminate(inst: IrInst:CondBr(cond: hasTs, thenLabel: tsCallLbl, elseLabel: tsFallbackLbl));
				local IrBlock is tsCallBlk: :curFn:addBlock(label: tsCallLbl);
				:switchBlock(blk: tsCallBlk);
				local String is tsDst: :nextTmp();
				:emit(inst: IrInst:IndirectCall(dst: tsDst, hasDst: true, retType: IrType:Ptr, fnPtr: fnPtr, argTypes: [IrType:Ptr], args: [objVal]));
				:emit(inst: IrInst:Store(slot: tsResSlot, val: tsDst, ty: IrType:Ptr));
				:terminate(inst: IrInst:Br(target: tsEndLbl));
				local IrBlock is tsFbBlk: :curFn:addBlock(label: tsFallbackLbl);
				:switchBlock(blk: tsFbBlk);
				local String is fbTn: :nextTmp();
				:emit(inst: IrInst:IrCall(dst: fbTn, hasDst: true, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [objVal]));
				:emit(inst: IrInst:Store(slot: tsResSlot, val: fbTn, ty: IrType:Ptr));
				:terminate(inst: IrInst:Br(target: tsEndLbl));
				local IrBlock is tsEndBlk: :curFn:addBlock(label: tsEndLbl);
				:switchBlock(blk: tsEndBlk);
				local String is tsFinal: :nextTmp();
				:emit(inst: IrInst:Load(dst: tsFinal, slot: tsResSlot, ty: IrType:Ptr));
				return tsFinal;
			});
		});
		local String is tnDst: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: tnDst, hasDst: true, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [objVal]));
		if({ specType == 'Any' }, {
			local String is strLit: :nextTmp();
			:emit(inst: IrInst:ConstString(dst: strLit, strId: :mod:internStringLiteral(value: 'String')));
			local String is isStr: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: isStr, hasDst: true, retType: IrType:I1, callee: 'Str_stringEquals', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: ['null', tnDst, strLit]));
			local String is outSlot: '%any_ts_' . (:nextTmp());
			outSlot: '%any_ts_' . (:tmpCounter as String);
			:emit(inst: IrInst:Alloca(slot: outSlot, ty: IrType:Ptr));
			local String is sLbl: :nextLabel(prefix: 'any_ts_s');
			local String is oLbl: :nextLabel(prefix: 'any_ts_o');
			local String is eLbl: :nextLabel(prefix: 'any_ts_e');
			:terminate(inst: IrInst:CondBr(cond: isStr, thenLabel: sLbl, elseLabel: oLbl));
			local IrBlock is sBlk: :curFn:addBlock(label: sLbl);
			:switchBlock(blk: sBlk);
			:emit(inst: IrInst:Store(slot: outSlot, val: objVal, ty: IrType:Ptr));
			:terminate(inst: IrInst:Br(target: eLbl));
			local IrBlock is oBlk: :curFn:addBlock(label: oLbl);
			:switchBlock(blk: oBlk);
			:emit(inst: IrInst:Store(slot: outSlot, val: tnDst, ty: IrType:Ptr));
			:terminate(inst: IrInst:Br(target: eLbl));
			local IrBlock is eBlk: :curFn:addBlock(label: eLbl);
			:switchBlock(blk: eBlk);
			local String is finalAny: :nextTmp();
			:emit(inst: IrInst:Load(dst: finalAny, slot: outSlot, ty: IrType:Ptr));
			return finalAny;
		});
		return tnDst;
	}

	Function of String is lowerExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:NumberLit: local Function(Int is value, String is text){
				local Int is v: value;
				if({ text != '' }, { v: text as Int; });
				local String is dst: :nextTmp();
				:emit(inst: IrInst:ConstInt(dst: dst, value: v));
				return dst;
			},
			Expression:FloatLit: local Function(String is text){
				local String is dst: :nextTmp();
				:emit(inst: IrInst:ConstFloat(dst: dst, text: text));
				return dst;
			},
			Expression:BoolLit: local Function(Boolean is value){
				local String is dst: :nextTmp();
				:emit(inst: IrInst:ConstBool(dst: dst, value: value));
				return dst;
			},
			Expression:StringLit: local Function(String is value){
				local Int is sid: :mod:internStringLiteral(value: value);
				local String is dst: :nextTmp();
				:emit(inst: IrInst:ConstString(dst: dst, strId: sid));
				return dst;
			},
			Expression:Ident: local Function(String is name){
				if({ :localSlots:has(key: name) }, {
					local IrType is ty: :localTypes:get(key: name, default: IrType:I64);
					return :emitLoadLocal(name: name, ty: ty);
				});
				local String is hk: :currentClass . ':' . name;
				if({ :heldFields:has(key: hk) }, {
					local String is owner: :heldFields:get(key: hk, default: '');
					local IrType is hty: :irTypeForNode(t: :heldFieldTypes:get(key: owner . ':' . name, default: Type:EMPTY));
					if({ hty == IrType:Void }, { hty: IrType:Ptr; });
					local String is dst: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: hty, callee: owner . '_' . name . '__ensure', argTypes: [], args: []));
					if({ hty == IrType:Ptr }, { :emitClaimPool(val: dst); });
					return dst;
				});
				if({ :localSlots:has(key: ':') }, {
					local IrStruct is selfSt: :mod:findStruct(name: :currentClass);
					local Int is sfidx: selfSt:fieldIndex(name: name);
					if({ sfidx >= 0 }, {
						local String is selfObj: :emitLoadLocal(name: ':', ty: IrType:Ptr);
						return :emitLoadField(objPtr: selfObj, sname: :currentClass, st: selfSt, fidx: sfidx, fieldName: name);
					});
				});
				return '0';
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				local IrType is ty: :irTypeForSem(st: expr:getSemType());
				if({ ty == IrType:Void }, { ty: IrType:I64; });
				if({ op == 'post++' || op == 'post--' || op == '++' || op == '--' }, {
					return :lowerIncDec(op: op, operand: operand, ty: ty);
				});
				local String is v: :lowerExpr(expr: operand);
				local String is dst: :nextTmp();
				:emit(inst: IrInst:UnaryOp(dst: dst, op: op, operand: v, ty: ty));
				return dst;
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				if({ op == '&&' || op == '||' }, {
					local String is resSlot: :nextTmp();
					:emit(inst: IrInst:Alloca(slot: resSlot, ty: IrType:I1));
					local String is lVal: :lowerExpr(expr: left);
					local IrType is lTy: :irTypeForSem(st: left:getSemType());
					if({ lTy != IrType:I1 && lTy != IrType:Void }, {
						lVal: :castIfNeeded(val: lVal, fromTy: lTy, toTy: IrType:I1);
					});
					:emit(inst: IrInst:Store(slot: resSlot, val: lVal, ty: IrType:I1));
					local String is rhsLbl: :nextLabel(prefix: 'sc_rhs');
					local String is endLbl: :nextLabel(prefix: 'sc_end');
					if({ op == '&&' }, {
						:terminate(inst: IrInst:CondBr(cond: lVal, thenLabel: rhsLbl, elseLabel: endLbl));
					}, {
						:terminate(inst: IrInst:CondBr(cond: lVal, thenLabel: endLbl, elseLabel: rhsLbl));
					});
					local IrBlock is rhsBlk: :curFn:addBlock(label: rhsLbl);
					:switchBlock(blk: rhsBlk);
					local String is rVal: :lowerExpr(expr: right);
					local IrType is rTy: :irTypeForSem(st: right:getSemType());
					if({ rTy != IrType:I1 && rTy != IrType:Void }, {
						rVal: :castIfNeeded(val: rVal, fromTy: rTy, toTy: IrType:I1);
					});
					:emit(inst: IrInst:Store(slot: resSlot, val: rVal, ty: IrType:I1));
					:terminate(inst: IrInst:Br(target: endLbl));
					local IrBlock is endBlk: :curFn:addBlock(label: endLbl);
					:switchBlock(blk: endBlk);
					local String is scDst: :nextTmp();
					:emit(inst: IrInst:Load(dst: scDst, slot: resSlot, ty: IrType:I1));
					return scDst;
				});
				if({ op == '.' }, {
					local String is catDst: :lowerConcatChainNoClaim(expr: expr);
					return catDst;
				});
				local String is l: :lowerExpr(expr: left);
				local String is r: :lowerExpr(expr: right);
				local String is dst: :nextTmp();
				local SemType is lSem: left:getSemType();
				local SemType is rSem: right:getSemType();
				if({ op == '==' || op == '!=' || op == '<' || op == '<=' || op == '>' || op == '>=' }, {
					local IrType is cmpTy: :irTypeForSem(st: lSem);
					if({ cmpTy == IrType:Void }, { cmpTy: IrType:I64; });
					local Boolean is isStrCmp: cmpTy == IrType:Ptr && (lSem:isStringLike() || rSem:isStringLike());
					if({ isStrCmp && (op == '==' || op == '!=') }, {
						local [IrType] is sT: [IrType:Ptr, IrType:Ptr, IrType:Ptr];
						local [String] is sV: ['null', l, r];
						if({ op == '==' }, {
							:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: IrType:I1, callee: 'Str_stringEquals', argTypes: sT, args: sV));
							return dst;
						}, {
							local String is eqTmp: :nextTmp();
							:emit(inst: IrInst:IrCall(dst: eqTmp, hasDst: true, retType: IrType:I1, callee: 'Str_stringEquals', argTypes: sT, args: sV));
							:emit(inst: IrInst:UnaryOp(dst: dst, op: '!', operand: eqTmp, ty: IrType:I1));
							return dst;
						});
					});
					if({ isStrCmp && (op == '<' || op == '<=' || op == '>' || op == '>=') }, {
						local String is cmpRes: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: cmpRes, hasDst: true, retType: IrType:I64, callee: 'Str_stringCompare', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: ['null', l, r]));
						local String is zeroV: :nextTmp();
						:emit(inst: IrInst:ConstInt(dst: zeroV, value: 0));
						:emit(inst: IrInst:Cmp(dst: dst, op: op, lhs: cmpRes, rhs: zeroV, ty: IrType:I64));
						return dst;
					});
					if({ cmpTy == IrType:Ptr }, {
						if({ l == '0' || r == '0' }, {
							:addError(msg: 'Cannot compare Void expression against pointer.');
							if({ l == '0' }, { l: 'null'; });
							if({ r == '0' }, { r: 'null'; });
						});
					});
					local String is cmpOp: op;
					if({ :isIntIrType(ty: cmpTy) && (op == '<' || op == '<=' || op == '>' || op == '>=') && (lSem:isUnsigned() || rSem:isUnsigned()) }, {
						cmpOp: 'u' . op;
					});
					local IrType is rCmpTy: :irTypeForSem(st: rSem);
					if({ rCmpTy != cmpTy && rCmpTy != IrType:Void }, {
						r: if({ rSem:isUnsigned() }, { :castIfNeededUnsigned(val: r, fromTy: rCmpTy, toTy: cmpTy) }, { :castIfNeeded(val: r, fromTy: rCmpTy, toTy: cmpTy) });
					});
					:emit(inst: IrInst:Cmp(dst: dst, op: cmpOp, lhs: l, rhs: r, ty: cmpTy));
					return dst;
				});
				local SemType is eSem: expr:getSemType();
				local IrType is ty: :irTypeForSem(st: eSem);
				if({ ty == IrType:Void }, { ty: IrType:I64; });
				local String is binOp: op;
				if({ :isIntIrType(ty: ty) && (eSem:isUnsigned() || lSem:isUnsigned()) }, {
					if({ op == '>>' }, { binOp: '>>>'; });
					if({ op == '/' }, { binOp: 'u/'; });
					if({ op == '%' }, { binOp: 'u%'; });
				});
				if({ op == '<<' || op == '>>' }, {
					local IrType is rShiftTy: :irTypeForSem(st: rSem);
					if({ rShiftTy != ty && rShiftTy != IrType:Void }, {
						r: :castIfNeededUnsigned(val: r, fromTy: rShiftTy, toTy: ty);
					});
				});
				:emit(inst: IrInst:BinOp(dst: dst, op: binOp, lhs: l, rhs: r, ty: ty));
				return dst;
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is obj: :lowerExpr(expr: target);
				local String is sname: :structNameForExpr(expr: target);
				local IrStruct is st: :mod:findStruct(name: sname);
				local Int is fidx: st:fieldIndex(name: fieldName);
				if({ fidx >= 0 }, {
					return :emitLoadField(objPtr: obj, sname: sname, st: st, fidx: fidx, fieldName: fieldName);
				});
				return '0';
			},
			Expression:Path: local Function([String] is segments){
				if({ segments:length() >= 2 }, {
					local String is seg0: segments:get(index: 0);
					local String is seg1: segments:get(index: 1);
					local String is hk: seg0 . ':' . seg1;
					if({ segments:length() == 2 && !:localSlots:has(key: seg0) && :heldFields:has(key: hk) }, {
						local String is owner: :heldFields:get(key: hk, default: '');
						local IrType is hty: :irTypeForNode(t: :heldFieldTypes:get(key: owner . ':' . seg1, default: Type:EMPTY));
						if({ hty == IrType:Void }, { hty: IrType:Ptr; });
						local String is dst: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: hty, callee: owner . '_' . seg1 . '__ensure', argTypes: [], args: []));
						if({ hty == IrType:Ptr }, { :emitClaimPool(val: dst); });
						return dst;
					});
					local String is varStruct: seg0 . '_' . seg1;
					if({ segments:length() == 2 && !:localSlots:has(key: seg0) && :mod:findStruct(name: varStruct):name != '' }, {
						if({ !:unitVariantSeen:has(key: varStruct) }, {
							:unitVariantSeen:set(key: varStruct, value: true);
							:pendingUnitVariants:push(item: varStruct);
						});
						local String is vdst: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: vdst, hasDst: true, retType: IrType:Ptr, callee: varStruct . '__singleton', argTypes: [], args: []));
						return vdst;
					});
					if({ segments:length() == 2 && !:localSlots:has(key: seg0) }, {
						local String is rSym: :findHeldResolver(clsName: seg0);
						if({ rSym != '' }, {
							local Int is rSid: :mod:internStringLiteral(value: seg1);
							local String is rNameStr: :nextTmp();
							:emit(inst: IrInst:ConstString(dst: rNameStr, strId: rSid));
							local IrType is rTy: :irTypeForNode(t: :heldResolverRetTypes:get(key: rSym, default: Type:EMPTY));
							if({ rTy == IrType:Void }, { rTy: IrType:Ptr; });
							local String is rDst: :nextTmp();
							:emit(inst: IrInst:IrCall(dst: rDst, hasDst: true, retType: rTy, callee: rSym . '_held_resolve', argTypes: [IrType:Ptr], args: [rNameStr]));
							if({ rTy == IrType:Ptr }, { :emitClaimPool(val: rDst); });
							return rDst;
						});
					});
					local Int is fidx: :resolvePathField(segments: segments);
					if({ fidx >= 0 }, {
						local String is obj: :pathObjPtr;
						local String is sname: :pathStructName;
						local IrStruct is st: :mod:findStruct(name: sname);
						return :emitLoadField(objPtr: obj, sname: sname, st: st, fidx: fidx, fieldName: segments:get(index: segments:length() - 1));
					});
				});
				if({ :irTypeForSem(st: expr:getSemType()) == IrType:Ptr }, {
					return 'null';
				});
				return '0';
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				local String is v: :lowerExpr(expr: inner);
				local SemType is inSem: inner:getSemType();
				local IrType is fromTy: :irTypeForSem(st: inSem);
				if({ target == 'Hex' || target == 'Bin' || target == 'Oct' }, {
					local Int is base: 16;
					if({ target == 'Bin' }, { base: 2; });
					if({ target == 'Oct' }, { base: 8; });
					local String is baseVal: :nextTmp();
					:emit(inst: IrInst:ConstInt(dst: baseVal, value: base));
					if({ fromTy == IrType:Ptr }, {
						local String is defVal: :nextTmp();
						:emit(inst: IrInst:ConstInt(dst: defVal, value: 0));
						local String is dstP: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: dstP, hasDst: true, retType: IrType:I64, callee: 'Str_parseInt', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [v, baseVal, defVal]));
						return dstP;
					});
					local String is digitsVal: '';
					if({ args:length() > 0 }, {
						digitsVal: :lowerExpr(expr: args:get(index: 0));
					}, {
						digitsVal: :nextTmp();
						:emit(inst: IrInst:ConstInt(dst: digitsVal, value: 0));
					});
					local String is baseV: if({ inSem:isUnsigned() }, {
						:castIfNeededUnsigned(val: v, fromTy: fromTy, toTy: IrType:I64)
					}, {
						:castIfNeeded(val: v, fromTy: fromTy, toTy: IrType:I64)
					});
					local String is dstB: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: dstB, hasDst: true, retType: IrType:Ptr, callee: 'Str_intToBase', argTypes: [IrType:Ptr, IrType:I64, IrType:I64, IrType:I64], args: ['null', baseV, baseVal, digitsVal]));
					return dstB;
				});
				local IrType is toTy: :irTypeFor(specType: target);
				if({ target == 'Byte' && inSem:primitive() != Primitive:BYTE }, {
					local String is bv: if({ inSem:isUnsigned() }, {
						:castIfNeededUnsigned(val: v, fromTy: fromTy, toTy: IrType:I64)
					}, {
						:castIfNeeded(val: v, fromTy: fromTy, toTy: IrType:I64)
					});
					local String is dstByte64: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: dstByte64, hasDst: true, retType: IrType:I64, callee: '__spec_check_byte', argTypes: [IrType:I64], args: [bv]));
					return :castIfNeededUnsigned(val: dstByte64, fromTy: IrType:I64, toTy: IrType:I8);
				});
				if({ inSem:isStringLike() && :isIntIrType(ty: toTy) }, {
					local String is base10: :nextTmp();
					:emit(inst: IrInst:ConstInt(dst: base10, value: 10));
					local String is def0: :nextTmp();
					:emit(inst: IrInst:ConstInt(dst: def0, value: 0));
					local String is dstI: :nextTmp();
					:emit(inst: IrInst:IrCall(dst: dstI, hasDst: true, retType: IrType:I64, callee: 'Str_parseInt', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [v, base10, def0]));
					if({ :isUnsignedSpecType(specType: target) }, {
						return :castIfNeededUnsigned(val: dstI, fromTy: IrType:I64, toTy: toTy);
					});
					return :castIfNeeded(val: dstI, fromTy: IrType:I64, toTy: toTy);
				});
				if({ (target == 'String' || target == 'Str') && (fromTy != IrType:Ptr || inSem:isRawPtr()) }, {
					return :emitScalarToString(val: v, fromTy: fromTy, fromSpec: inSem:baseName(), claimPool: false);
				});
				if({ fromTy == toTy }, {
					local String is inKey: inSem:toKey();
					if({ fromTy == IrType:Ptr && (target == 'String' || target == 'Str') && !inSem:isStringLike() && (:clsMap:has(key: inKey) || inSem:isAny()) }, {
						# Cast-to-String is the TYPE-IDENTITY conversion, uniformly
						# for concrete classes and Any holdings — the same value
						# renders the same regardless of the reference's static
						# type. The RENDERING contract (toString, TypeName@hash
						# by default) belongs to concat/templates. An Any holding
						# a String yields the string itself.
						if({ inSem:isAny() }, {
							return :emitObjectToString(objVal: v, specType: 'Any');
						});
						local String is tnCast: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: tnCast, hasDst: true, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [v]));
						return tnCast;
					});
					if({ fromTy == IrType:Ptr && inSem:isAny() && (target == 'Buf' || target == 'Array' || target == 'Map' || target:startsWith(prefix: 'Array of ') || target:startsWith(prefix: 'Map of ')) }, {
						local Int is pStrId: :mod:internStringLiteral(value: target);
						local String is pPtr: :nextTmp();
						:emit(inst: IrInst:GlobalAddr(dst: pPtr, globalName: '.str.' . (pStrId as String)));
						local String is pcDst: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: pcDst, hasDst: true, retType: IrType:Ptr, callee: 'spec_ptr_check', argTypes: [IrType:Ptr, IrType:Ptr], args: [v, pPtr]));
						return pcDst;
					});
					if({ fromTy == IrType:Ptr && target != 'Any' && target != '' && target != 'String' && target != 'Str' && target != 'Buf' && target != 'Array' && target != 'Map' && !target:startsWith(prefix: 'Array of ') && !target:startsWith(prefix: 'Map of ') && :clsQNameMap:has(key: target) }, {
						local String is tQName: :clsQNameMap:get(key: target, default: '');
						local Int is tStrId: :mod:internStringLiteral(value: tQName);
						local String is tPtr: :nextTmp();
						:emit(inst: IrInst:GlobalAddr(dst: tPtr, globalName: '.str.' . (tStrId as String)));
						local String is ccDst: :nextTmp();
						:emit(inst: IrInst:IrCall(dst: ccDst, hasDst: true, retType: IrType:Ptr, callee: 'spec_cast_check', argTypes: [IrType:Ptr, IrType:Ptr], args: [v, tPtr]));
						return ccDst;
					});
					return v;
				});
				local String is dst: :nextTmp();
				if({ inSem:isUnsigned() || :isUnsignedSpecType(specType: target) }, {
					:emit(inst: IrInst:IrCastU(dst: dst, val: v, fromType: fromTy, toType: toTy));
				}, {
					:emit(inst: IrInst:IrCast(dst: dst, val: v, fromType: fromTy, toType: toTy));
				});
				return dst;
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local String is arr: :nextTmp();
				local SemType is rtSem: expr:getSemType();
				local String is rtName: rtSem:baseName();
				local String is rtBase: :specBaseMap:get(key: rtName, default: '');
				local Boolean is isListLit: rtBase == 'List' || rtSem:isList();
				if({ isListLit }, {
					local String is listStruct: :cStructName(qname: rtName);
					local SemType is lElemSem: rtSem:elemType();
					local String is lElemName: lElemSem:baseName();
					local Boolean is lElemFromSpec: false;
					local Type is lElemNode: Type:EMPTY;
					if({ lElemName == '' && :specClassArgsMap:has(key: rtName) }, {
						local [Type] is emptyTypes: [];
						local [Type] is lArgs: :specClassArgsMap:get(key: rtName, default: emptyTypes);
						if({ lArgs:length() >= 1 }, {
							lElemNode: lArgs:get(index: 0);
							lElemName: lElemNode:name;
							lElemFromSpec: true;
						});
					});
					local Boolean is isByteLit: Primitive:of(lElemName) == Primitive:BYTE;
					local Int is lEk: 0;
					if({ !isByteLit }, {
						if({ lElemName != '' }, {
							if({ lElemFromSpec }, {
								if({ :isArcTypeNode(t: lElemNode) || lElemNode:isAny() }, { lEk: 1; });
							}, {
								if({ :isArcTypeSem(st: lElemSem) || lElemSem:isAny() }, { lEk: 1; });
							});
						}, {
							if({ items:length() > 0 }, {
								local Boolean is allListPtr: true;
								local Int is loi: 0;
								while({ loi < items:length() && allListPtr }, {
									local SemType is lItSem: items:get(index: loi):getSemType();
									if({ :irTypeForSem(st: lItSem) != IrType:Ptr || lItSem:isRawPtr() }, {
										allListPtr: false;
									});
									loi++;
								});
								if({ allListPtr }, { lEk: 1; });
							}, {
								lEk: 1;
							});
						});
					});
					local IrType is lElemIrTy: if({ lElemName != '' }, {
						if({ lElemFromSpec }, { :irTypeForNode(t: lElemNode) }, { :irTypeForSem(st: lElemSem) })
					}, { IrType:Ptr });
					if({ lElemIrTy == IrType:Void }, { lElemIrTy: IrType:Ptr; });
					:emit(inst: IrInst:AllocObj(dst: arr, structName: listStruct, destroyFn: :destroyFnFor(structName: listStruct)));
					local String is lBmV: :nextTmp();
					:emit(inst: IrInst:ConstBool(dst: lBmV, value: isByteLit));
					local String is lEkV: :nextTmp();
					:emit(inst: IrInst:ConstInt(dst: lEkV, value: lEk));
					:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: listStruct . '_init', argTypes: [IrType:Ptr, IrType:I1, IrType:I64], args: [arr, lBmV, lEkV]));
					local SemType is listElemU: if({ lElemFromSpec }, { SemTypes:fromAstType(t: lElemNode) }, { lElemSem });
					times(count: items:length(), worker: local Function(Int is li){
						local Expression is lit: items:get(index: li);
						local String is liv: :lowerExpr(expr: lit);
						local IrType is lity: :irTypeForSem(st: lit:getSemType());
						if({ lity == IrType:Void }, {
							:addError(msg: 'Cannot store Void expression in List literal.');
						}, {
							if({ listElemU:isUnion() }, {
								liv: :emitPackUnionIfNeeded(val: liv, valTy: lity, srcSem: lit:getSemType(), targetSem: listElemU);
								lity: IrType:Ptr;
							});
							local String is lArg: :castIfNeeded(val: liv, fromTy: lity, toTy: lElemIrTy);
							:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: listStruct . '_push', argTypes: [IrType:Ptr, lElemIrTy], args: [arr, lArg]));
						});
					});
					:emitClaimPool(val: arr);
					return arr;
				});
				local [IrType] is emptyT: [];
				local [String] is emptyV: [];
				local Boolean is isObjArr: false;
				if({ items:length() > 0 }, {
					local Boolean is allObj: true;
					local Int is oi: 0;
					while({ oi < items:length() && allObj }, {
						if({ :irTypeForSem(st: items:get(index: oi):getSemType()) != IrType:Ptr }, {
							allObj: false;
						});
						oi++;
					});
					if({ allObj }, { isObjArr: true; });
				}, {
					local Boolean is foundSpecElem: false;
					if({ (rtBase == 'Array' || rtBase == 'List') && :specClassArgsMap:has(key: rtName) }, {
						local [Type] is emptyTypes: [];
						local [Type] is aArgs: :specClassArgsMap:get(key: rtName, default: emptyTypes);
						if({ aArgs:length() >= 1 }, {
							local Type is elemNode: aArgs:get(index: 0);
							foundSpecElem: elemNode:name != '';
							if({ foundSpecElem && (:isArcTypeNode(t: elemNode) || elemNode:isAny()) }, {
								isObjArr: true;
							});
						});
					});
					if({ !foundSpecElem }, {
						local SemType is elemSem: rtSem:elemType();
						if({ !elemSem:isEmpty() && (:isArcTypeSem(st: elemSem) || elemSem:isAny()) }, {
							isObjArr: true;
						});
					});
				});
				local String is arrStruct: :cStructName(qname: rtName);
				if({ !((rtBase == 'Array' || rtSem:isArray()) && :mod:findStruct(name: arrStruct):name != '') }, {
					arrStruct: 'Array';
				});
				:emit(inst: IrInst:AllocObj(dst: arr, structName: arrStruct, destroyFn: :destroyFnFor(structName: arrStruct)));
				local Int is ekInt: if({ isObjArr }, { 1 }, { 0 });
				local String is ekV: :nextTmp();
				:emit(inst: IrInst:ConstInt(dst: ekV, value: ekInt));
				:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: arrStruct . '_init', argTypes: [IrType:Ptr, IrType:I64], args: [arr, ekV]));
				local SemType is arrElemU: rtSem:elemType();
				times(count: items:length(), worker: local Function(Int is ii){
					local Expression is it: items:get(index: ii);
					local String is iv: :lowerExpr(expr: it);
					local IrType is ity: :irTypeForSem(st: it:getSemType());
					if({ arrElemU:isUnion() }, {
						iv: :emitPackUnionIfNeeded(val: iv, valTy: ity, srcSem: it:getSemType(), targetSem: arrElemU);
						ity: IrType:Ptr;
					});
					local String is ip: iv;
					if({ ity == IrType:Void }, {
						:addError(msg: 'Cannot store Void expression in Array literal.');
						ip: 'null';
					}, {
						if({ ity != IrType:Ptr }, {
							ip: :nextTmp();
							:emit(inst: IrInst:IrCast(dst: ip, val: iv, fromType: ity, toType: IrType:Ptr));
						});
					});
					:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Array_add', argTypes: [IrType:Ptr, IrType:Ptr], args: [arr, ip]));
				});
				:emitClaimPool(val: arr);
				return arr;
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				local String is mp: :nextTmp();
				local Int is mapKk: 0;
				local Int is mapVk: 0;
				local SemType is resSem: expr:getSemType();
				local String is resName: resSem:baseName();
				if({ keys:length() > 0 }, {
					local String is k0Name: keys:get(index: 0):getSemType():baseName();
					:checkConcreteMapKindType(specType: k0Name, role: 'key');
					mapKk: :mapKeyKindFor(specType: k0Name);
				}, {
					mapKk: :resolveMapKeyKind(resSem: resSem);
				});
				if({ values:length() > 0 }, {
					local Boolean is allArc: true;
					times(count: values:length(), worker: local Function(Int is vi){
						local SemType is vItemSem: values:get(index: vi):getSemType();
						:checkConcreteMapKindType(specType: vItemSem:baseName(), role: 'value');
						if({ !:isArcTypeSem(st: vItemSem) }, {
							allArc: false;
						});
					});
					if({ allArc }, { mapVk: 1; });
				}, {
					mapVk: :resolveMapValKind(resSem: resSem);
				});
				local String is mapStruct: :cStructName(qname: resName);
				if({ !((:specBaseMap:get(key: resName, default: '') == 'Map' || resSem:isMap()) && :mod:findStruct(name: mapStruct):name != '') }, {
					mapStruct: 'Map';
				});
				:emit(inst: IrInst:AllocObj(dst: mp, structName: mapStruct, destroyFn: :destroyFnFor(structName: mapStruct)));
				local String is mkkV: :nextTmp();
				:emit(inst: IrInst:ConstInt(dst: mkkV, value: mapKk));
				local String is mvkV: :nextTmp();
				:emit(inst: IrInst:ConstInt(dst: mvkV, value: mapVk));
				:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: mapStruct . '_init', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [mp, mkkV, mvkV]));
				times(count: keys:length(), worker: local Function(Int is mi){
					local Expression is ke: keys:get(index: mi);
					local Expression is ve: values:get(index: mi);
					local String is kv: :lowerExpr(expr: ke);
					local IrType is kty: :irTypeForSem(st: ke:getSemType());
					kv: :castIfNeeded(val: kv, fromTy: kty, toTy: IrType:Ptr);
					local String is vv: :lowerExpr(expr: ve);
					local IrType is vty: :irTypeForSem(st: ve:getSemType());
					local String is vp: :castIfNeeded(val: vv, fromTy: vty, toTy: IrType:Ptr);
					local String is isArcV: :nextTmp();
					:emit(inst: IrInst:ConstBool(dst: isArcV, value: :isArcTypeSem(st: ve:getSemType())));
					:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Map_setEntry', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I1], args: [mp, kv, vp, isArcV]));
				});
				:emitClaimPool(val: mp);
				return mp;
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				local String is tv: :lowerExpr(expr: target);
				local String is iv: :lowerExpr(expr: index);
				local String is raw: :nextTmp();
				local SemType is tSem: target:getSemType();
				local String is tType: tSem:baseName();
				local SemType is eSem: expr:getSemType();
				if({ tSem:isMap() || :isMapRecvType(specType: tType) }, {
					local String is kp: :castIfNeeded(val: iv, fromTy: :irTypeForSem(st: index:getSemType()), toTy: IrType:Ptr);
					if({ !eSem:isEmpty() && eSem:primitive() != Primitive:STRING && :isArcTypeSem(st: eSem) }, {
						:emit(inst: IrInst:IrCall(dst: raw, hasDst: true, retType: IrType:Ptr, callee: 'Map_getChecked', argTypes: [IrType:Ptr, IrType:Ptr], args: [tv, kp]));
					}, {
						local String is mDef: 'null';
						if({ eSem:isEmpty() || eSem:primitive() == Primitive:STRING }, {
							mDef: :nextTmp();
							local Int is esid: :mod:internStringLiteral(value: '');
							:emit(inst: IrInst:ConstString(dst: mDef, strId: esid));
						});
						:emit(inst: IrInst:IrCall(dst: raw, hasDst: true, retType: IrType:Ptr, callee: 'Map_get', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [tv, kp, mDef]));
					});
				}, {
					local String is getCallee: if({ tSem:isList() || tType:startsWith(prefix: 'List__') || :specBaseMap:get(key: tType, default: '') == 'List' }, { 'List_get' }, { 'Array_get' });
					:emit(inst: IrInst:IrCall(dst: raw, hasDst: true, retType: IrType:Ptr, callee: getCallee, argTypes: [IrType:Ptr, IrType:I64], args: [tv, iv]));
				});
				local IrType is rty: :irTypeForSem(st: eSem);
				if({ rty != IrType:Ptr && rty != IrType:Void }, {
					local String is casted: :nextTmp();
					:emit(inst: IrInst:IrCast(dst: casted, val: raw, fromType: IrType:Ptr, toType: rty));
					return casted;
				});
				return raw;
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				return :lowerAnonFn(returnType: returnType, params: params, body: body);
			},
			Expression:Call: local Function(CallData is call){
				return :lowerCall(expr: expr, call: call);
			}
		], default: {
			:addError(msg: 'Unhandled expression node.');
			if({ :irTypeForSem(st: expr:getSemType()) == IrType:Ptr }, {
				return 'null';
			});
			return '0';
		});
	}

	local Function is collectFreeInStmts([Statement] is stmts, Map of String to Boolean is bound, Map of String to Boolean is outerSlots, Map of String to Boolean is seen, Array of String is out){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
					if({ hasInit }, {
						:collectFreeInExpr(expr: initExpr, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					});
					bound:set(key: varName, value: true);
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					:collectFreeInExpr(expr: assignTarget, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					:collectFreeInExpr(expr: assignValue, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if({ hasReturnExpr }, {
						:collectFreeInExpr(expr: returnExpr, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					});
				},
				Statement:Expr: local Function(Expression is exprStmt){
					:collectFreeInExpr(expr: exprStmt, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			], default: {});
		});
	}

	local Function is collectFreeInExpr(Expression is expr, Map of String to Boolean is bound, Map of String to Boolean is outerSlots, Map of String to Boolean is seen, Array of String is out){
		match(on: expr, when: [
			Expression:Ident: local Function(String is name){
				if({ !bound:has(key: name) }, {
					if({ outerSlots:has(key: name) }, {
						if({ !seen:has(key: name) }, {
							seen:set(key: name, value: true);
							out:add(item: name);
						});
					}, {
						if({ outerSlots:has(key: ':') && !seen:has(key: ':') && :mod:findStruct(name: :currentClass):fieldIndex(name: name) >= 0 }, {
							seen:set(key: ':', value: true);
							out:add(item: ':');
						});
					});
				});
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				:collectFreeInExpr(expr: operand, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				:collectFreeInExpr(expr: left, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				:collectFreeInExpr(expr: right, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				:collectFreeInExpr(expr: inner, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				times(count: args:length(), worker: local Function(Int is ai){
					:collectFreeInExpr(expr: args:get(index: ai), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				:collectFreeInExpr(expr: target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:Path: local Function([String] is segments){
				if({ segments:length() > 0 }, {
					local String is seg0: segments:get(index: 0);
					if({ !bound:has(key: seg0) }, {
						if({ outerSlots:has(key: seg0) }, {
							if({ !seen:has(key: seg0) }, {
								seen:set(key: seg0, value: true);
								out:add(item: seg0);
							});
						}, {
							if({ outerSlots:has(key: ':') && !seen:has(key: ':') && :mod:findStruct(name: :currentClass):fieldIndex(name: seg0) >= 0 }, {
								seen:set(key: ':', value: true);
								out:add(item: ':');
							});
						});
					});
				});
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				:collectFreeInExpr(expr: target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				:collectFreeInExpr(expr: index, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					:collectFreeInExpr(expr: items:get(index: ii), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is mi){
					:collectFreeInExpr(expr: keys:get(index: mi), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					:collectFreeInExpr(expr: values:get(index: mi), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:Call: local Function(CallData is call){
				if({ call:isBareCall && !bound:has(key: call:name) && outerSlots:has(key: call:name) && !seen:has(key: call:name) }, {
					seen:set(key: call:name, value: true);
					out:add(item: call:name);
				});
				:collectFreeInExpr(expr: call:target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				times(count: call:args:length(), worker: local Function(Int is ci){
					local NamedArg is na: call:args:get(index: ci);
					:collectFreeInExpr(expr: na:value, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				local Map of String to Boolean is subBound: Map:init();
				local Array of String is bKeys: bound:keys();
				times(count: bKeys:length(), worker: local Function(Int is bi){
					subBound:set(key: bKeys:get(index: bi, default: ''), value: true);
				});
				times(count: subParams:length(), worker: local Function(Int is pi){
					local Parameter is sp: subParams:get(index: pi);
					subBound:set(key: sp:name, value: true);
				});
				:collectFreeInStmts(stmts: subBody, bound: subBound, outerSlots: outerSlots, seen: seen, out: out);
			}
		], default: {});
	}

	local Function of String is lowerAnonFn(Type is returnType, [Parameter] is params, [Statement] is body){
		:anonCounter: :anonCounter + 1;
		local Int is anonId: :anonCounter;
		local String is fnName: '__anon_' . (anonId as String);
		local Type is retTypeNode: returnType;
		local IrType is retTy: :irTypeForNode(t: returnType);
		if({ returnType:name == 'Function' }, {
			if({ returnType:params:length() > 0 }, {
				local Type is rt: returnType:params:get(index: 0);
				retTy: :irTypeForNode(t: rt);
				retTypeNode: rt;
			}, {
				retTy: IrType:Void;
				retTypeNode: Type:init(name: '');
			});
		});

		# Collect free variables captured from enclosing function
		local Map of String to Boolean is bound: Map:init();
		times(count: params:length(), worker: local Function(Int is bpi){
			local Parameter is bp: params:get(index: bpi);
			bound:set(key: bp:name, value: true);
		});
		local Map of String to Boolean is outerKeys: Map:init();
		local Array of String is lsKeys: :localSlots:keys();
		times(count: lsKeys:length(), worker: local Function(Int is lki){
			outerKeys:set(key: lsKeys:get(index: lki, default: ''), value: true);
		});
		local Map of String to Boolean is seenCap: Map:init();
		local Array of String is captures: Array();
		:collectFreeInStmts(stmts: body, bound: bound, outerSlots: outerKeys, seen: seenCap, out: captures);

		local String is envStructName: '__env_' . (anonId as String);
		if({ captures:length() > 0 }, {
			local IrStruct is envSt: IrStruct:init(name: envStructName);
			envSt:addField(name: '_type_name', ty: IrType:Ptr);
			envSt:addField(name: '_vtable', ty: IrType:Ptr);
			times(count: captures:length(), worker: local Function(Int is ci){
				local String is cname: captures:get(index: ci, default: '');
				envSt:addField(name: cname, ty: IrType:Ptr);
			});
			:mod:addStruct(s: envSt);
		});

		# Save outer method builder state
		local IrFunction is savedFn: :curFn;
		local IrBlock is savedBlk: :curBlk;
		local Boolean is savedTerm: :blkTerminated;
		local Int is savedTmp: :tmpCounter;
		local Int is savedLbl: :lblCounter;
		local Map of String to String is savedSlots: :localSlots;
		local Map of String to IrType is savedTypes: :localTypes;
		local Map of String to Boolean is savedIsArc: :localIsArc;
		local Map of String to String is savedSpecTypes: :localSpecTypes;
		local Map of String to Boolean is savedBoxed: :boxedLocals;
		local Map of String to Boolean is savedCaptured: :capturedNames;
		local Map of String to String is savedLazyStateSlots: :lazyLocalStateSlots;
		local Map of String to Expression is savedLazyExprs: :lazyLocalExprs;
		local [String] is savedOwned: :ownedSlots;
		local [String] is savedScopeVars: :scopeVarStack;
		local [String] is savedScopeOldSlots: :scopeOldSlotStack;
		local [IrType] is savedScopeOldTypes: :scopeOldTypeStack;
		local [Boolean] is savedScopeOldArcs: :scopeOldArcStack;
		local [String] is savedScopeOldSpecs: :scopeOldSpecTypeStack;
		local [Boolean] is savedScopeOldBoxed: :scopeOldBoxedStack;
		local [String] is savedScopeOldLazyStates: :scopeOldLazyStateStack;
		local [Expression] is savedScopeOldLazyExprs: :scopeOldLazyExprStack;
		local [Int] is savedScopeMarks: :scopeMarkStack;
		local String is savedPoolMark: :curPoolMark;
		local Boolean is savedRetIsArc: :curFnRetIsArc;
		local SemType is savedRetSem: :curFnRetSem;
		local Map of String to SemType is savedLocalSemTypes: :localSemTypes;
		local String is savedErrCallee: :curFnErrHandlerCallee;
		local String is savedErrSlot: :curFnErrPushedSlot;
		local Boolean is savedUsesDefer: :curFnUsesDefer;
		local Boolean is savedDeferExitRan: :curFnDeferExitRan;
		local String is savedInlineCatch: :curInlineCatchLbl;
		local String is savedInlineRetSlot: :inlineReturnSlot;
		local String is savedInlineRetEnd: :inlineReturnEndLbl;
		local IrType is savedInlineRetTy: :inlineReturnTy;
		:curFnErrHandlerCallee: '';
		:curFnErrPushedSlot: '';
		:curInlineCatchLbl: '';
		:inlineReturnSlot: '';
		:inlineReturnEndLbl: '';
		:inlineReturnTy: IrType:Void;
		:curFnRetSem: SemTypes:fromAstType(t: retTypeNode);
		:localSemTypes: Map:init();

		local IrFunction is fn: IrFunction:init(name: fnName, retType: retTy);
		fn:sourceFile: savedFn:sourceFile;
		fn:line: :currentLine;
		fn:addParam(name: '%env', ty: IrType:Ptr);
		local Int is pi: 0;
		while({ pi < params:length() }, {
			local Parameter is p: params:get(index: pi);
			fn:addParam(name: '%p_' . p:name, ty: :irTypeFor(specType: p:paramType:name));
			pi++;
		});

		local IrBlock is entry: fn:addBlock(label: 'entry');
		:curFn: fn;
		:switchBlock(blk: entry);
		:tmpCounter: 0;
		:lblCounter: 0;
		:localSlots: Map:init();
		:localTypes: Map:init();
		:localIsArc: Map:init();
		:localSpecTypes: Map:init();
		:boxedLocals: Map:init();
		:capturedNames: Map:init();
		:ownedSlots: [];
		:resetScopes();

		local Map of String to Boolean is decls: Map:init();
		times(count: params:length(), worker: local Function(Int is dpi){
			local Parameter is dp: params:get(index: dpi);
			decls:set(key: dp:name, value: true);
		});
		:collectDeclNamesInStmts(stmts: body, decls: decls);
		:collectAllAnonCapturesInStmts(stmts: body, decls: decls, out: :capturedNames);
		:curFnRetIsArc: :isArcTypeNode(t: retTypeNode);
		:emitPoolEnter();
		:emitDeferFrameEnter(bodyStmts: body);

		# Unpack captured variables from %env into local slots
		times(count: captures:length(), worker: local Function(Int is uci){
			local String is cname: captures:get(index: uci, default: '');
			local IrType is cty: savedTypes:get(key: cname, default: IrType:I64);
			local Boolean is cArc: savedIsArc:get(key: cname, default: false);
			local String is fPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: '%env', structName: envStructName, fieldIndex: uci + 2));
			local String is loaded: :nextTmp();
			:emit(inst: IrInst:Load(dst: loaded, slot: fPtr, ty: IrType:Ptr));
			:localTypes:set(key: cname, value: cty);
			:localIsArc:set(key: cname, value: cArc);
			:localSpecTypes:set(key: cname, value: savedSpecTypes:get(key: cname, default: ''));
			if({ cname == ':' }, {
				local String is capSlot: '%cap__recv';
				:localSlots:set(key: cname, value: capSlot);
				:emit(inst: IrInst:Alloca(slot: capSlot, ty: cty));
				:emit(inst: IrInst:Store(slot: capSlot, val: loaded, ty: cty));
			}, {
				if({ savedBoxed:has(key: cname) }, {
					local String is capSlot: '%cap_' . cname;
					:localSlots:set(key: cname, value: capSlot);
					:boxedLocals:set(key: cname, value: true);
					:emit(inst: IrInst:Alloca(slot: capSlot, ty: IrType:Ptr));
					:emit(inst: IrInst:Store(slot: capSlot, val: loaded, ty: IrType:Ptr));
				}, {
					:localSlots:set(key: cname, value: loaded);
				});
			});
		});

		pi: 0;
		while({ pi < params:length() }, {
			local Parameter is p: params:get(index: pi);
			local IrType is pty: :irTypeFor(specType: p:paramType:name);
			local Boolean is pArc: :isArcTypeNode(t: p:paramType);
			local String is slot: '%slot_' . p:name;
			:localSlots:set(key: p:name, value: slot);
			:localTypes:set(key: p:name, value: pty);
			:localIsArc:set(key: p:name, value: pArc);
			:localSpecTypes:set(key: p:name, value: p:paramType:name);
			if({ p:paramType:isUnion() }, {
				:localSemTypes:set(key: p:name, value: SemTypes:fromAstType(t: p:paramType));
			});
			if({ :capturedNames:has(key: p:name) }, {
				:boxedLocals:set(key: p:name, value: true);
				:emit(inst: IrInst:Alloca(slot: slot, ty: IrType:Ptr));
				local String is boxPtr: :emitNewBox(initVal: '%p_' . p:name, ty: pty, isArc: pArc);
				:emit(inst: IrInst:Store(slot: slot, val: boxPtr, ty: IrType:Ptr));
			}, {
				:emit(inst: IrInst:Alloca(slot: slot, ty: pty));
				:emit(inst: IrInst:Store(slot: slot, val: '%p_' . p:name, ty: pty));
			});
			pi++;
		});

		:lowerFnBody(stmts: body, retTy: retTy);
		if({ !:blkTerminated }, {
			:emitReleaseOwnedLocals();
			:emitPoolExit();
			if({ retTy == IrType:Void }, {
				:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			}, {
				local String is defVal: :emitDefaultVal(ty: retTy);
				:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: retTy));
			});
		});
		:curPoolMark: '';
		:mod:addFunction(fn: fn);

		# Emit env destructor if captures exist
		local String is destroyName: envStructName . '_destroy';
		if({ captures:length() > 0 }, {
			local IrFunction is dFn: IrFunction:init(name: destroyName, retType: IrType:Void);
			dFn:sourceFile: savedFn:sourceFile;
			dFn:line: :currentLine;
			dFn:addParam(name: '%env', ty: IrType:Ptr);
			local IrBlock is dEntry: dFn:addBlock(label: 'entry');
			:curFn: dFn;
			:switchBlock(blk: dEntry);
			:tmpCounter: 0;
			times(count: captures:length(), worker: local Function(Int is dci){
				local String is cname: captures:get(index: dci, default: '');
				local Boolean is cArc: savedIsArc:get(key: cname, default: false);
				if({ (cname == ':' && cArc) || savedBoxed:has(key: cname) }, {
					local String is dfPtr: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: dfPtr, objPtr: '%env', structName: envStructName, fieldIndex: dci + 2));
					local String is dVal: :nextTmp();
					:emit(inst: IrInst:Load(dst: dVal, slot: dfPtr, ty: IrType:Ptr));
					:emit(inst: IrInst:Release(val: dVal));
				});
			});
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_release', argTypes: [IrType:Ptr], args: ['%env']));
			:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			:mod:addFunction(fn: dFn);

			local String is visitName: envStructName . '_visit';
			local IrFunction is vFn: IrFunction:init(name: visitName, retType: IrType:Void);
			vFn:sourceFile: savedFn:sourceFile;
			vFn:line: :currentLine;
			vFn:addParam(name: '%env', ty: IrType:Ptr);
			vFn:addParam(name: '%cb', ty: IrType:Ptr);
			local IrBlock is vEntry: vFn:addBlock(label: 'entry');
			:curFn: vFn;
			:switchBlock(blk: vEntry);
			:tmpCounter: 0;
			:lblCounter: 0;
			times(count: captures:length(), worker: local Function(Int is vci){
				local String is cname: captures:get(index: vci, default: '');
				local Boolean is cArc: savedIsArc:get(key: cname, default: false);
				if({ (cname == ':' && cArc) || savedBoxed:has(key: cname) }, {
					local String is vfPtr: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: vfPtr, objPtr: '%env', structName: envStructName, fieldIndex: vci + 2));
					local String is vVal: :nextTmp();
					:emit(inst: IrInst:Load(dst: vVal, slot: vfPtr, ty: IrType:Ptr));
					local String is vAddr: :nextTmp();
					:emit(inst: IrInst:IrCast(dst: vAddr, val: vVal, fromType: IrType:Ptr, toType: IrType:I64));
					local String is vNz: :nextTmp();
					:emit(inst: IrInst:Cmp(dst: vNz, op: '!=', lhs: vAddr, rhs: '0', ty: IrType:I64));
					local String is vCallLbl: :nextLabel(prefix: 'cvis_call');
					local String is vNextLbl: :nextLabel(prefix: 'cvis_next');
					:terminate(inst: IrInst:CondBr(cond: vNz, thenLabel: vCallLbl, elseLabel: vNextLbl));
					local IrBlock is vCallBlk: vFn:addBlock(label: vCallLbl);
					:switchBlock(blk: vCallBlk);
					:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%cb', argTypes: [IrType:I64], args: [vAddr]));
					:terminate(inst: IrInst:Br(target: vNextLbl));
					local IrBlock is vNextBlk: vFn:addBlock(label: vNextLbl);
					:switchBlock(blk: vNextBlk);
				});
			});
			:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
			:mod:addFunction(fn: vFn);
			:mod:addVisitEntry(destroyFn: destroyName, visitFn: visitName);
		});

		# Restore outer method builder state
		:curFn: savedFn;
		:curBlk: savedBlk;
		:blkTerminated: savedTerm;
		:tmpCounter: savedTmp;
		:lblCounter: savedLbl;
		:localSlots: savedSlots;
		:localTypes: savedTypes;
		:localIsArc: savedIsArc;
		:localSpecTypes: savedSpecTypes;
		:boxedLocals: savedBoxed;
		:capturedNames: savedCaptured;
		:lazyLocalStateSlots: savedLazyStateSlots;
		:lazyLocalExprs: savedLazyExprs;
		:ownedSlots: savedOwned;
		:scopeVarStack: savedScopeVars;
		:scopeOldSlotStack: savedScopeOldSlots;
		:scopeOldTypeStack: savedScopeOldTypes;
		:scopeOldArcStack: savedScopeOldArcs;
		:scopeOldSpecTypeStack: savedScopeOldSpecs;
		:scopeOldBoxedStack: savedScopeOldBoxed;
		:scopeOldLazyStateStack: savedScopeOldLazyStates;
		:scopeOldLazyExprStack: savedScopeOldLazyExprs;
		:scopeMarkStack: savedScopeMarks;
		:curPoolMark: savedPoolMark;
		:curFnRetIsArc: savedRetIsArc;
		:curFnRetSem: savedRetSem;
		:localSemTypes: savedLocalSemTypes;
		:curFnErrHandlerCallee: savedErrCallee;
		:curFnErrPushedSlot: savedErrSlot;
		:curFnUsesDefer: savedUsesDefer;
		:curFnDeferExitRan: savedDeferExitRan;
		:curInlineCatchLbl: savedInlineCatch;
		:inlineReturnSlot: savedInlineRetSlot;
		:inlineReturnEndLbl: savedInlineRetEnd;
		:inlineReturnTy: savedInlineRetTy;

		# Allocate and populate %env in outer function if captures exist
		local String is envVal: 'null';
		local String is destroyPtr: 'null';
		if({ captures:length() > 0 }, {
			envVal: :nextTmp();
			:emit(inst: IrInst:AllocObj(dst: envVal, structName: envStructName, destroyFn: 'null'));
			times(count: captures:length(), worker: local Function(Int is oci){
				local String is cname: captures:get(index: oci, default: '');
				local String is oSlot: :localSlots:get(key: cname, default: '');
				local IrType is oTy: :localTypes:get(key: cname, default: IrType:I64);
				local Boolean is oArc: :localIsArc:get(key: cname, default: false);
				if({ :lazyLocalStateSlots:has(key: cname) }, {
					local String is _ensuredLazy: :emitLoadLocal(name: cname, ty: oTy);
				});
				local String is dstPtr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: dstPtr, objPtr: envVal, structName: envStructName, fieldIndex: oci + 2));
				if({ cname == ':' || :boxedLocals:has(key: cname) }, {
					local String is oVal: :nextTmp();
					local IrType is loadTy: if({ cname == ':' }, { oTy }, { IrType:Ptr });
					:emit(inst: IrInst:Load(dst: oVal, slot: oSlot, ty: loadTy));
					if({ oArc || :boxedLocals:has(key: cname) }, {
						:emit(inst: IrInst:Retain(val: oVal));
					});
					:emit(inst: IrInst:Store(slot: dstPtr, val: oVal, ty: IrType:Ptr));
				}, {
					:emit(inst: IrInst:Store(slot: dstPtr, val: oSlot, ty: IrType:Ptr));
				});
			});
			destroyPtr: :nextTmp();
			:emit(inst: IrInst:GlobalAddr(dst: destroyPtr, globalName: destroyName));
		});

		local String is fnPtr: :nextTmp();
		:emit(inst: IrInst:GlobalAddr(dst: fnPtr, globalName: fnName));
		local Int is reqArity: 0;
		times(count: params:length(), worker: local Function(Int is api){
			if({ !params:get(index: api):hasDefault }, { reqArity++; });
		});
		local String is arityV: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: arityV, value: reqArity));
		local String is clsTmp: :nextTmp();
		local [IrType] is cT: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I64];
		local [String] is cV: [fnPtr, envVal, destroyPtr, arityV];
		:emit(inst: IrInst:IrCall(dst: clsTmp, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_closure_new_arity', argTypes: cT, args: cV));
		:emitClaimPool(val: clsTmp);
		return clsTmp;
	}

	local Function of String is emitClosureCall(String is cObj, Expression is expr, CallData is call){
		local String is passedArityV: :nextTmp();
		:emit(inst: IrInst:ConstInt(dst: passedArityV, value: call:args:length()));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_check_closure_arity', argTypes: [IrType:Ptr, IrType:I64], args: [cObj, passedArityV]));
		local String is fnPtrAddr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: fnPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 0));
		local String is fnPtrVal: :nextTmp();
		:emit(inst: IrInst:Load(dst: fnPtrVal, slot: fnPtrAddr, ty: IrType:Ptr));
		local String is envPtrAddr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: envPtrAddr, objPtr: cObj, structName: 'SpecClosure', fieldIndex: 1));
		local String is envVal: :nextTmp();
		:emit(inst: IrInst:Load(dst: envVal, slot: envPtrAddr, ty: IrType:Ptr));
		local IrType is cRetTy: :irTypeForSem(st: expr:getSemType());
		local [IrType] is cArgT: [IrType:Ptr];
		local [String] is cArgV: [envVal];
		local Int is cai: 0;
		while({ cai < call:args:length() }, {
			local NamedArg is cna: call:args:get(index: cai);
			local Expression is cav: cna:value;
			local IrType is caty: :irTypeForSem(st: cav:getSemType());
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
			cArgV:push(item: :lowerExpr(expr: cav));
			cai++;
		});
		local Boolean is cHasDst: cRetTy != IrType:Void;
		local String is cDst: '';
		if({ cHasDst }, { cDst: :nextTmp(); });
		:emit(inst: IrInst:IndirectCall(dst: cDst, hasDst: cHasDst, retType: cRetTy, fnPtr: fnPtrVal, argTypes: cArgT, args: cArgV));
		:emitCheckUnwindAfterCall(callee: '__indirect__');
		return cDst;
	}

	local Function of String is lowerCall(Expression is expr, CallData is call){
		local String is nm: call:name;

		if({ nm == 'toBase' && call:target:getSemType():primitive() == Primitive:INT }, {
			local String is iv: :lowerExpr(expr: call:target);
			local String is baseV: '10';
			local String is digV: '0';
			if({ call:args:length() >= 1 }, {
				local NamedArg is na0: call:args:get(index: 0);
				if({ na0:name == 'digits' }, { digV: :lowerExpr(expr: na0:value); }, { baseV: :lowerExpr(expr: na0:value); });
			});
			if({ call:args:length() >= 2 }, {
				local NamedArg is na1: call:args:get(index: 1);
				if({ na1:name == 'base' }, { baseV: :lowerExpr(expr: na1:value); }, { digV: :lowerExpr(expr: na1:value); });
			});
			local String is dst: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: IrType:Ptr, callee: 'Str_intToBase', argTypes: [IrType:Ptr, IrType:I64, IrType:I64, IrType:I64], args: ['null', iv, baseV, digV]));
			return dst;
		});

		if({ :isLazyCallExpr(expr: expr) }, {
			local IrType is lTy: :irTypeForSem(st: expr:getSemType());
			return :lowerLazyBodyVal(blkExpr: :getLazyBodyExpr(expr: expr), expectedTy: lTy);
		});

		if({ nm == 'raiseError' && call:args:length() == 1 && :clsQNameMap:has(key: 'Pool') }, {
			local NamedArg is rArg0: call:args:get(index: 0);
			local String is errObj: :lowerExpr(expr: rArg0:value);
			local String is errAddr: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: errAddr, val: errObj, fromType: IrType:Ptr, toType: IrType:I64));
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_raisePendingError', argTypes: [IrType:Ptr, IrType:I64], args: ['null', errAddr]));
			# Inside a try body region the raise jumps to the region's local
			# catch instead of unwinding the whole frame.
			if({ :curInlineCatchLbl != '' }, {
				:terminate(inst: IrInst:Br(target: :curInlineCatchLbl));
				return '0';
			});
			:emitUnwindCurrentFrame(recordFrame: false);
			return '0';
		});

		# Pluggable call lowerers (control flow, String, Array, Map, etc.)
		local Int is cli: 0;
		local Boolean is handled: false;
		local String is loweredRes: '0';
		while({ cli < :callLowerers:length() && !handled }, {
			local CallLowerer is cl: :callLowerers:get(index: cli);
			if({ cl:matches(b: :, expr: expr, call: call) }, {
				loweredRes: cl:lower(b: :, expr: expr, call: call);
				handled: true;
			});
			cli++;
		});
		if({ handled }, { return loweredRes; });

		# Closure local variable call: fn(...)
		if({ call:isBareCall && :localSlots:has(key: nm) && :localTypes:get(key: nm, default: IrType:I64) == IrType:Ptr }, {
			local String is cObj: :emitLoadLocal(name: nm, ty: IrType:Ptr);
			return :emitClosureCall(cObj: cObj, expr: expr, call: call);
		});

		local String is recvType: call:target:getSemType():baseName();

		# Closure field call: onQuit(...), :onQuit(...), or obj:onQuit(...)
		local Boolean is targetIsSelfCall: call:isBareCall || match(on: call:target, when: [
			Expression:Ident: local Function of Boolean(String is tname){ return tname == ':'; },
			else: { false }
		]);
		if({ targetIsSelfCall && :localSlots:has(key: ':') && :fieldSpecTypes:get(key: :currentClass . ':' . nm, default: '') == 'Function' }, {
			local IrStruct is curSt: :mod:findStruct(name: :currentClass);
			local Int is cfIdx: curSt:fieldIndex(name: nm);
			if({ cfIdx >= 0 }, {
				local String is selfObj: :emitLoadLocal(name: ':', ty: IrType:Ptr);
				local String is cfPtr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: cfPtr, objPtr: selfObj, structName: :currentClass, fieldIndex: cfIdx));
				local String is cObj: :nextTmp();
				:emit(inst: IrInst:Load(dst: cObj, slot: cfPtr, ty: IrType:Ptr));
				return :emitClosureCall(cObj: cObj, expr: expr, call: call);
			});
		});
		if({ !targetIsSelfCall && recvType != '' }, {
			local String is recvStName: :cStructName(qname: recvType);
			if({ :fieldSpecTypes:get(key: recvStName . ':' . nm, default: '') == 'Function' }, {
				local IrStruct is recvSt: :mod:findStruct(name: recvStName);
				local Int is rfIdx: recvSt:fieldIndex(name: nm);
				if({ rfIdx >= 0 }, {
					local String is recvObj: :lowerExpr(expr: call:target);
					local String is rfPtr: :nextTmp();
					:emit(inst: IrInst:FieldPtr(dst: rfPtr, objPtr: recvObj, structName: recvStName, fieldIndex: rfIdx));
					local String is cObj: :nextTmp();
					:emit(inst: IrInst:Load(dst: cObj, slot: rfPtr, ty: IrType:Ptr));
					return :emitClosureCall(cObj: cObj, expr: expr, call: call);
				});
			});
		});

		# Method / constructor call
		local IrType is retTy: :irTypeForSem(st: expr:getSemType());
		local [IrType] is argTypes: [];
		local [String] is argVals: [];

		local String is calleeName: match(on: call:target, when: [
			Expression:Ident: local Function of String(String is tname){
				if({ tname != ':' && :localSlots:has(key: tname) && recvType != '' }, {
					return :cStructName(qname: recvType) . '_' . nm;
				});
				if({ tname != ':' && !:localSlots:has(key: tname) && :localSlots:has(key: ':') && :mod:findStruct(name: :currentClass):fieldIndex(name: tname) >= 0 && recvType != '' }, {
					return :cStructName(qname: recvType) . '_' . nm;
				});
				if({ tname != ':' && !:localSlots:has(key: tname) }, {
					return :cStructName(qname: tname) . '_' . nm;
				});
				return :currentClass . '_' . nm;
			},
			Expression:Path: local Function of String([String] is segs){
				if({ segs:length() >= 2 && (segs:get(index: 0) == ':' || :localSlots:has(key: segs:get(index: 0)) || :heldFields:has(key: :currentClass . ':' . segs:get(index: 0)) || :heldFields:has(key: segs:get(index: 0) . ':' . segs:get(index: 1)) || (:localSlots:has(key: ':') && :mod:findStruct(name: :currentClass):fieldIndex(name: segs:get(index: 0)) >= 0)) }, {
					if({ recvType != '' }, { return :cStructName(qname: recvType) . '_' . nm; });
				});
				if({ segs:length() > 0 }, {
					return segs:get(index: segs:length() - 1) . '_' . nm;
				});
				return :currentClass . '_' . nm;
			}
		], default: {
			if({ recvType != '' }, { return :cStructName(qname: recvType) . '_' . nm; });
			return :currentClass . '_' . nm;
		});
		# Receiver: ':' or local variable, else static class Path (or held field receiver)
		local Boolean is hasRecv: match(on: call:target, when: [
			Expression:Ident: local Function of Boolean(String is tname){
				if({ tname == ':' || :localSlots:has(key: tname) || (:localSlots:has(key: ':') && :mod:findStruct(name: :currentClass):fieldIndex(name: tname) >= 0) }, {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: :lowerExpr(expr: call:target));
					return true;
				});
				return false;
			},
			Expression:Path: local Function of Boolean([String] is segs){
				if({ segs:length() >= 2 && (segs:get(index: 0) == ':' || :localSlots:has(key: segs:get(index: 0)) || :heldFields:has(key: :currentClass . ':' . segs:get(index: 0)) || :heldFields:has(key: segs:get(index: 0) . ':' . segs:get(index: 1)) || (:localSlots:has(key: ':') && :mod:findStruct(name: :currentClass):fieldIndex(name: segs:get(index: 0)) >= 0)) }, {
					argTypes:push(item: IrType:Ptr);
					argVals:push(item: :lowerExpr(expr: call:target));
					return true;
				});
				return false;
			}
		], default: {
			argTypes:push(item: IrType:Ptr);
			argVals:push(item: :lowerExpr(expr: call:target));
			return true;
		});

		local String is staticTargetName: '';
		if({ !hasRecv }, {
			local String is pathCName: '';
			local String is pathWithNm: '';
			match(on: call:target, when: [
				Expression:Ident: local Function(String is tname){
					if({ tname != ':' && !:localSlots:has(key: tname) }, {
						pathCName: tname;
						pathWithNm: tname . '_' . nm;
					});
				},
				Expression:Path: local Function([String] is segs){
					times(count: segs:length(), worker: local Function(Int is si){
						if({ si > 0 }, { pathCName: pathCName . '_'; });
						pathCName: pathCName . segs:get(index: si);
					});
					if({ pathCName != '' }, { pathWithNm: pathCName . '_' . nm; });
				}
			], default: {});
			staticTargetName: pathCName;
			local Boolean is isVariantCtor: (pathWithNm != '') && (:mod:findStruct(name: pathWithNm):name != '');
			if({ nm == 'init' || isVariantCtor }, {
				# Constructor: ClassName_new + ClassName_init
				local String is clsName: :currentClass;
				if({ isVariantCtor }, {
					clsName: pathWithNm;
				}, {
					if({ pathCName != '' }, { clsName: :cStructName(qname: pathCName); });
				});
				if({ :mod:findStruct(name: clsName):name == '' }, {
					local String is resCName: :cStructName(qname: expr:getSemType():baseName());
					if({ resCName != '' && :mod:findStruct(name: resCName):name != '' }, {
						clsName: resCName;
					}, {
						if({ :currentClass != '' && :mod:findStruct(name: :currentClass . '_' . clsName):name != '' }, {
							clsName: :currentClass . '_' . clsName;
						});
					});
				});
				local String is obj: :nextTmp();
				:emit(inst: IrInst:AllocObj(dst: obj, structName: clsName, destroyFn: :destroyFnFor(structName: clsName)));
				argTypes:push(item: IrType:Ptr);
				argVals:push(item: obj);
				local String is ctorSuf: '';
				if({ call:overloadIndex > 0 }, {
					ctorSuf: '_' . ((call:overloadIndex + 1) as String);
				});
				local String is ctorKey: clsName . '_init' . ctorSuf;
				if({ !:methodParams:has(key: ctorKey) }, {
					local String is qLookup: clsName;
					local String is exprBase: expr:getSemType():baseName();
					if({ exprBase != '' && :clsMap:has(key: exprBase) }, {
						qLookup: exprBase;
					});
					local String is parentInit: :findParentMethodImpl(clsName: qLookup, methodName: 'init', suffix: ctorSuf);
					if({ parentInit != '' }, {
						if({ !:methodParams:has(key: clsName . '_init') && :mod:findStruct(name: clsName):name != '' }, {
							:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: clsName . '_init', argTypes: [IrType:Ptr], args: [obj]));
						});
						ctorKey: parentInit;
					}, {
						if({ call:args:length() == 0 && :mod:findStruct(name: clsName):name != '' }, {
							ctorKey: clsName . '_init';
						});
					});
				});
				if({ :variadicFieldInitFns:has(key: ctorKey) }, {
					:emitUnwrappedFieldAssigns(obj: obj, structName: clsName, callArgs: call:args);
					:emitClaimPool(val: obj);
					return obj;
				});
				local Expression is prevCtorCallExpr: :currentCallExpr;
				:currentCallExpr: expr;
				:lowerCallArgs(fnKey: ctorKey, callArgs: call:args, argTypes: argTypes, argVals: argVals);
				:currentCallExpr: prevCtorCallExpr;
				:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: ctorKey, argTypes: argTypes, args: argVals));
				:emitCheckUnwindAfterCall(callee: ctorKey);
				:emitClaimPool(val: obj);
				return obj;
			});
		});

		if({ call:bareProvider != '' }, {
			local String is provStruct: :cStructName(qname: call:bareProvider);
			if({ :mod:findStruct(name: provStruct):name != '' }, {
				local String is provObj: :emitImportFieldOrAlloc(provStruct: provStruct, rawName: call:bareProvider);
				argTypes: [IrType:Ptr];
				argVals: [provObj];
				hasRecv: true;
				recvType: call:bareProvider;
				calleeName: provStruct . '_' . nm;
			});
		});

		if({ !hasRecv && !:heldMethods:has(key: calleeName) }, {
			local String is provStruct: '';
			if({ staticTargetName != '' }, {
				provStruct: :cStructName(qname: staticTargetName);
				if({ :mod:findStruct(name: provStruct):name == '' && :clsQNameMap:has(key: staticTargetName) }, {
					provStruct: :cStructName(qname: :clsQNameMap:get(key: staticTargetName, default: staticTargetName));
				});
			});
			if({ provStruct != '' && :mod:findStruct(name: provStruct):name != '' }, {
				local String is provObj: :emitImportFieldOrAlloc(provStruct: provStruct, rawName: staticTargetName);
				argTypes:push(item: IrType:Ptr);
				argVals:push(item: provObj);
			}, {
				argTypes:push(item: IrType:Ptr);
				argVals:push(item: 'null');
			});
		});

		if({ call:overloadIndex > 0 }, {
			calleeName: calleeName . '_' . ((call:overloadIndex + 1) as String);
		});
		local Int is vslot: -1;
		local String is dirCallee: calleeName;
		local String is recvStruct: :currentClass;
		local String is ovSuf: if({ call:overloadIndex > 0 }, { '_' . ((call:overloadIndex + 1) as String) }, { '' });
		if({ !hasRecv && staticTargetName != '' && !:heldMethods:has(key: calleeName) && !:methodParams:has(key: dirCallee) }, {
			local String is stStruct: :cStructName(qname: staticTargetName);
			if({ :mod:findStruct(name: stStruct):name == '' && :clsQNameMap:has(key: staticTargetName) }, {
				stStruct: :cStructName(qname: :clsQNameMap:get(key: staticTargetName, default: staticTargetName));
			});
			local String is parentStFn: :findParentMethodImpl(clsName: stStruct, methodName: nm, suffix: ovSuf);
			if({ parentStFn != 'null' && parentStFn != '' }, {
				dirCallee: parentStFn;
			});
		});
		if({ hasRecv && nm != 'init' && nm != 'destroy' && !:heldMethods:has(key: calleeName) }, {
			local Boolean is isSelfTarget: false;
			match(on: call:target, when: [
				Expression:Ident: local Function(String is tname){
					if({ tname == ':' }, { isSelfTarget: true; });
				}
			], default: {});
			if({ (!isSelfTarget || call:bareProvider != '') && recvType != '' }, {
				recvStruct: :cStructName(qname: recvType);
				if({ :mod:findStruct(name: recvStruct):name == '' && :clsQNameMap:has(key: recvType) }, {
					recvStruct: :cStructName(qname: :clsQNameMap:get(key: recvType, default: recvType));
				});
				if({ :mod:findStruct(name: recvStruct):name == '' && :collidingNames:has(key: recvType) }, {
					match(on: call:target, when: [
						Expression:FieldAccess: local Function(Expression is objExpr, String is _mem){
							local String is objBase: objExpr:getSemType():baseName();
							local String is objKey: if({ objBase != '' }, { :cStructName(qname: objBase) }, { '' });
							if({ objKey != '' && !:clsMap:has(key: objKey) && :structToQName:has(key: objKey) }, {
								objKey: :structToQName:get(key: objKey, default: objKey);
							});
							if({ objKey == '' || !:clsMap:has(key: objKey) }, {
								match(on: objExpr, when: [
									Expression:FieldAccess: local Function(Expression is innerObj, String is _im){
										local String is innerBase: innerObj:getSemType():baseName();
										if({ innerBase != '' }, { objKey: :cStructName(qname: innerBase); });
									},
									Expression:Path: local Function([String] is segs){
										if({ segs:length() >= 2 }, {
											local String is rname: segs:get(index: 0);
											if({ :localSpecTypes:has(key: rname) }, {
												objKey: :cStructName(qname: :localSpecTypes:get(key: rname, default: ''));
											}, {
												objKey: :currentClass;
											});
										});
									}
								], default: {});
								if({ objKey != '' && !:clsMap:has(key: objKey) && :structToQName:has(key: objKey) }, {
									objKey: :structToQName:get(key: objKey, default: objKey);
								});
							});
							if({ :clsMap:has(key: objKey) }, {
								local ClassInfo is objCls: :clsMap:get(key: objKey, default: ClassInfo(name: '', baseClass: '', members: []));
								local String is resolvedRecv: :resolveCollidingInScope(scopeCls: objCls, bareName: recvType);
								if({ resolvedRecv != '' }, { recvStruct: resolvedRecv; });
							});
						},
						Expression:Path: local Function([String] is segments){
							if({ segments:length() >= 2 }, {
								local String is rootName: segments:get(index: 0);
								local String is curKey: :currentClass;
								if({ :localSpecTypes:has(key: rootName) }, {
									curKey: :cStructName(qname: :localSpecTypes:get(key: rootName, default: ''));
								});
								if({ !:clsMap:has(key: curKey) && :structToQName:has(key: curKey) }, {
									curKey: :structToQName:get(key: curKey, default: curKey);
								});
								if({ :clsMap:has(key: curKey) }, {
									local ClassInfo is rootCls: :clsMap:get(key: curKey, default: ClassInfo(name: '', baseClass: '', members: []));
									local String is resolvedRecv: :resolveCollidingInScope(scopeCls: rootCls, bareName: recvType);
									if({ resolvedRecv != '' }, { recvStruct: resolvedRecv; });
								});
							});
						}
					], default: {});
				});
			});
			# Map and Array specializations are final containers (never subclassed),
			# so dispatch is always static through the specialization's own method.
			local String is recvBase: :specBaseMap:get(key: recvStruct, default: '');
			if({ recvBase == '' }, { recvBase: :specBaseMap:get(key: recvType, default: ''); });
			local Boolean is finalContainerRecv: recvBase == 'Map' || recvBase == 'Array';
			if({ recvStruct != 'String' && recvStruct != 'Str' && recvStruct != 'Array' && recvStruct != 'Map' && recvStruct != 'Math' && recvStruct != 'List' && !finalContainerRecv }, {
				local IrStruct is rst: :mod:findStruct(name: recvStruct);
				local String is vkey: if({ call:overloadIndex > 0 }, { nm . '_' . ((call:overloadIndex + 1) as String) }, { nm });
				vslot: rst:vtableSlot(mname: vkey);
				if({ vslot >= 0 && vslot < rst:vtableFns:length() }, {
					local String is vtFn: rst:vtableFns:get(index: vslot);
					if({ vtFn != '' && vtFn != 'null' }, {
						dirCallee: vtFn;
					});
				}, {
					if({ !:methodParams:has(key: dirCallee) }, {
						local String is directRecvFn: recvStruct . '_' . nm . ovSuf;
						if({ :methodParams:has(key: directRecvFn) }, {
							dirCallee: directRecvFn;
						}, {
							local String is parentFn: :findParentMethodImpl(clsName: recvStruct, methodName: nm, suffix: ovSuf);
							if({ parentFn != 'null' && parentFn != '' }, {
								dirCallee: parentFn;
							});
						});
					});
				});
			}, {
				if({ !:methodParams:has(key: dirCallee) }, {
					local String is parentFn: :findParentMethodImpl(clsName: recvStruct, methodName: nm, suffix: ovSuf);
					if({ parentFn != 'null' && parentFn != '' }, {
						dirCallee: parentFn;
					});
				});
			});
		});

		local Expression is prevCallExpr: :currentCallExpr;
		:currentCallExpr: expr;
		:lowerCallArgs(fnKey: dirCallee, callArgs: call:args, argTypes: argTypes, argVals: argVals);
		:currentCallExpr: prevCallExpr;

		local IrType is callRetTy: retTy;
		if({ :methodRetTypes:has(key: dirCallee) }, {
			callRetTy: :methodRetTypes:get(key: dirCallee, default: retTy);
		});
		local Boolean is hasDst: callRetTy != IrType:Void;
		local String is dst: '';
		if({ hasDst }, { dst: :nextTmp(); });

		if({ vslot >= 0 }, {
			local String is recvPtr: if({ argVals:length() > 0 }, { argVals:get(index: 0) }, { 'null' });
			if({ recvPtr == 'null' }, {
				:emit(inst: IrInst:IrCall(dst: dst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
				:emitCheckUnwindAfterCall(callee: dirCallee);
			}, {
				local String is resSlot: '';
				if({ hasDst }, {
					resSlot: :nextTmp();
					:emit(inst: IrInst:Alloca(slot: resSlot, ty: callRetTy));
				});
				local String is isNonNull: :nextTmp();
				:emit(inst: IrInst:Cmp(dst: isNonNull, op: '!=', lhs: recvPtr, rhs: 'null', ty: IrType:Ptr));
				local String is vtLbl: :nextLabel(prefix: 'vt_call');
				local String is dirLbl: :nextLabel(prefix: 'dir_call');
				local String is endLbl: :nextLabel(prefix: 'vt_end');
				:terminate(inst: IrInst:CondBr(cond: isNonNull, thenLabel: vtLbl, elseLabel: dirLbl));

				local IrBlock is vtBlk: :curFn:addBlock(label: vtLbl);
				:switchBlock(blk: vtBlk);
				local String is vtPtrAddr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: recvPtr, structName: recvStruct, fieldIndex: 1));
				local String is vtBase: :nextTmp();
				:emit(inst: IrInst:Load(dst: vtBase, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is slotPtr: :nextTmp();
				:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: vslot));
				local String is fnPtr: :nextTmp();
				:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
				local String is vtDst: '';
				if({ hasDst }, { vtDst: :nextTmp(); });
				:emit(inst: IrInst:IndirectCall(dst: vtDst, hasDst: hasDst, retType: callRetTy, fnPtr: fnPtr, argTypes: argTypes, args: argVals));
				if({ hasDst }, {
					:emit(inst: IrInst:Store(slot: resSlot, val: vtDst, ty: callRetTy));
				});
				:terminate(inst: IrInst:Br(target: endLbl));

				local IrBlock is dirBlk: :curFn:addBlock(label: dirLbl);
				:switchBlock(blk: dirBlk);
				local String is dirDst: '';
				if({ hasDst }, { dirDst: :nextTmp(); });
				:emit(inst: IrInst:IrCall(dst: dirDst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
				if({ hasDst }, {
					:emit(inst: IrInst:Store(slot: resSlot, val: dirDst, ty: callRetTy));
				});
				:terminate(inst: IrInst:Br(target: endLbl));

				local IrBlock is endBlk: :curFn:addBlock(label: endLbl);
				:switchBlock(blk: endBlk);
				if({ hasDst }, {
					:emit(inst: IrInst:Load(dst: dst, slot: resSlot, ty: callRetTy));
				});
				:emitCheckUnwindAfterCall(callee: dirCallee);
			});
		}, {
			:emit(inst: IrInst:IrCall(dst: dst, hasDst: hasDst, retType: callRetTy, callee: dirCallee, argTypes: argTypes, args: argVals));
			:emitCheckUnwindAfterCall(callee: dirCallee);
		});
		if({ callRetTy != retTy && hasDst }, {
			dst: :castIfNeeded(val: dst, fromTy: callRetTy, toTy: retTy);
		});
		return dst;
	}

	local Function of String is emitImportFieldOrAlloc(String is provStruct, String is rawName){
		if({ :mod:findStruct(name: provStruct):fieldNames:length() <= 2 }, {
			return 'null';
		});
		if({ :clsMap:has(key: provStruct) && :bindings:isSysinternal(cls: :clsMap:get(key: provStruct, default: ClassInfo(name: '', baseClass: '', members: []))) }, {
			return 'null';
		});
		if({ :currentClass != '' && :localSlots:has(key: ':') }, {
			local IrStruct is curSt: :mod:findStruct(name: :currentClass);
			local Int is impIdx: curSt:fieldIndex(name: '_import_' . provStruct);
			if({ impIdx < 0 && rawName != '' }, {
				impIdx: curSt:fieldIndex(name: '_import_' . rawName);
			});
			if({ impIdx >= 0 }, {
				local String is selfPtr: :emitLoadLocal(name: ':', ty: IrType:Ptr);
				local String is fPtr: :nextTmp();
				:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: selfPtr, structName: :currentClass, fieldIndex: impIdx));
				local String is fVal: :nextTmp();
				:emit(inst: IrInst:Load(dst: fVal, slot: fPtr, ty: IrType:Ptr));
				return fVal;
			});
		});
		local String is provObj: :nextTmp();
		:emit(inst: IrInst:AllocObj(dst: provObj, structName: provStruct, destroyFn: :destroyFnFor(structName: provStruct)));
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: provStruct . '_init', argTypes: [IrType:Ptr], args: [provObj]));
		:emitClaimPool(val: provObj);
		return provObj;
	}

	local Function of Boolean is stmtsCallMethod([Statement] is stmts, String is methodName){
		local Int is si: 0;
		while({ si < stmts:length() }, {
			local Boolean is hit: match(on: stmts:get(index: si), when: [
				Statement:Expr: local Function of Boolean(Expression is e){ return :exprCallsMethod(expr: e, methodName: methodName); },
				Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is _n, Expression is initE, Boolean is hasI){
					return if({ hasI }, { :exprCallsMethod(expr: initE, methodName: methodName) }, { false });
				},
				Statement:Assign: local Function of Boolean(Expression is _t, Expression is v){ return :exprCallsMethod(expr: v, methodName: methodName); },
				Statement:Return: local Function of Boolean(Expression is e, Boolean is hasE){
					return if({ hasE }, { :exprCallsMethod(expr: e, methodName: methodName) }, { false });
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
				if({ :exprCallsMethod(expr: cd:target, methodName: methodName) }, { return true; });
				local Int is ai: 0;
				while({ ai < cd:args:length() }, {
					if({ :exprCallsMethod(expr: cd:args:get(index: ai):value, methodName: methodName) }, { return true; });
					ai++;
				});
				return false;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				return :stmtsCallMethod(stmts: bd, methodName: methodName);
			},
			else: { false }
		]);
	}

	local Function is emitUnwrappedFieldAssigns(String is obj, String is structName, [NamedArg] is callArgs){
		if({ callArgs:length() == 0 }, { return; });
		local IrStruct is st: :mod:findStruct(name: structName);
		if({ st:name == '' }, { return; });
		local Int is ai: 0;
		while({ ai < callArgs:length() }, {
			local NamedArg is na: callArgs:get(index: ai);
			if({ na:name != '' }, {
				local Int is fidx: st:fieldIndex(name: na:name);
				if({ fidx >= 2 }, {
					local String is fSpec: :fieldSpecTypes:get(key: structName . ':' . na:name, default: '');
					local SemType is argSem: na:value:getSemType();
					local String is argSpec: argSem:toKey();
					local String is fBase: :baseTypeName(t: fSpec);
					local String is aBase: argSem:baseName();
					local Boolean is isAnonVal: match(on: na:value, when: [
						Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
						else: { false }
					]);
					if({ fSpec == argSpec || (fBase != '' && aBase != '' && (fBase == aBase || fBase:startsWith(prefix: aBase . '__'))) || (fBase == 'Function' && (isAnonVal || argSem:isFunction())) }, {
						local IrType is fty: st:fieldTypes:get(index: fidx);
						local IrType is aty: :irTypeForSem(st: argSem);
						if({ aty == IrType:Void }, { aty: fty; });
						local String is val: :lowerExpr(expr: na:value);
						if({ aty != fty }, {
							val: :castIfNeeded(val: val, fromTy: aty, toTy: fty);
						});
						local String is fPtr: :nextTmp();
						:emit(inst: IrInst:FieldPtr(dst: fPtr, objPtr: obj, structName: structName, fieldIndex: fidx));
						if({ st:fieldIsArc:get(index: fidx) }, {
							:emit(inst: IrInst:Retain(val: val));
							local String is oldVal: :nextTmp();
							:emit(inst: IrInst:Load(dst: oldVal, slot: fPtr, ty: IrType:Ptr));
							:emitClaimPool(val: oldVal);
						});
						:emit(inst: IrInst:Store(slot: fPtr, val: val, ty: fty));
					});
				});
			});
			ai++;
		});
	}

	local Function is lowerCallArgs(String is fnKey, [NamedArg] is callArgs, [IrType] is argTypes, [String] is argVals){
		local Expression is callExprForDefaults: :currentCallExpr;
		if({ !:methodParams:has(key: fnKey) }, {
			local Int is ai: 0;
			local String is calleeMask: :methodParamPtrMask:get(key: fnKey, default: '');
			while({ ai < callArgs:length() }, {
				local NamedArg is na2: callArgs:get(index: ai);
				local Expression is av: na2:value;
				local IrType is aty: :irTypeForSem(st: av:getSemType());
				if({ aty == IrType:Void }, { aty: IrType:I64; });
				local String is aval: :lowerExpr(expr: av);
				if({ ai < calleeMask:length() && calleeMask:charAt(index: ai, default: '0') == '1' }, {
					if({ aty != IrType:Ptr }, {
						aval: :castIfNeeded(val: aval, fromTy: aty, toTy: IrType:Ptr);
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
		local [Parameter] is params: :methodParams:get(key: fnKey, default: emptyParams);
		local Int is pi: 0;
		while({ pi < params:length() }, {
			local Parameter is p: params:get(index: pi);
			if({ p:isVariadic }, {
				if({ p:paramType:name == 'Array' || :specBaseMap:get(key: p:paramType:name, default: '') == 'Array' }, {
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
					argVals:push(item: :lowerExpr(expr: arrExpr));
				}, {
					local Boolean is directMapForward: false;
					if({ callArgs:length() == pi + 1 }, {
						local NamedArg is lastNa: callArgs:get(index: pi);
						if({ lastNa:name == '' || lastNa:name == p:name }, {
							local SemType is lSem: lastNa:value:getSemType();
							local Boolean is isMapExpr: lSem:isMap() || :isMapRecvType(specType: lSem:baseName());
							if({ !isMapExpr }, {
								match(on: lastNa:value, when: [
									Expression:Ident: local Function(String is idName){
										isMapExpr: :isMapRecvType(specType: :localSpecTypes:get(key: idName, default: ''));
									},
									else: {}
								]);
							});
							if({ isMapExpr }, {
								directMapForward: true;
								argTypes:push(item: IrType:Ptr);
								argVals:push(item: :lowerExpr(expr: lastNa:value));
							});
						});
					});
					if({ !directMapForward }, {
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
						# The collection is typed by the variadic parameter's own
						# declaration: a `Map of String to Int` collector stores
						# plain values (no retention of raw bits), and an Any-valued
						# one retains — the kinds follow the declaration.
						mapExpr:setSemType(st: SemTypes:fromAstType(t: p:paramType));
						argTypes:push(item: IrType:Ptr);
						argVals:push(item: :lowerExpr(expr: mapExpr));
					});
				});
				pi++;
			}, {
			local IrType is pty: :irTypeFor(specType: p:paramType:name);
			if({ pty == IrType:Void }, { pty: IrType:Ptr; });
			local Boolean is found: false;
			local Int is ai: 0;
			local NamedArg is matched: NamedArg:init(name: '', value: Expression:Unknown);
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
						local Parameter is opP: params:get(index: opi);
						if({ opP:name == posNa:name }, { matchesOtherParam: true; });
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
				aty: :irTypeForSem(st: av:getSemType());
				if({ aty == IrType:Void }, {
					aty: match(on: av, when: [
						Expression:StringLit: local Function of IrType(String is s){ return IrType:Ptr; },
						Expression:ArrayLit: local Function of IrType([Expression] is items){ return IrType:Ptr; },
						Expression:MapLit: local Function of IrType([Expression] is keys, [Expression] is vals){ return IrType:Ptr; },
						Expression:AnonFn: local Function of IrType(Type is retT, [Parameter] is ps, [Statement] is bs){ return IrType:Ptr; },
						Expression:FloatLit: local Function of IrType(String is t){ return IrType:F64; },
						Expression:BoolLit: local Function of IrType(Boolean is b){ return IrType:I1; },
						Expression:NumberLit: local Function of IrType(Int is i, String is t){ return IrType:I64; },
						else: { pty }
					]);
				});
				aval: :lowerExpr(expr: av);
				if({ p:paramType:isUnion() }, {
					aval: :emitPackUnionIfNeeded(val: aval, valTy: aty, srcSem: av:getSemType(), targetSem: SemTypes:fromAstType(t: p:paramType));
					aty: IrType:Ptr;
				});
			}, {
				if({ p:hasDefault }, {
					:currentCallExpr: callExprForDefaults;
					aty: :irTypeForSem(st: p:defaultExpr:getSemType());
					if({ aty == IrType:Void }, {
						aty: match(on: p:defaultExpr, when: [
							Expression:StringLit: local Function of IrType(String is s){ return IrType:Ptr; },
							Expression:ArrayLit: local Function of IrType([Expression] is items){ return IrType:Ptr; },
							Expression:MapLit: local Function of IrType([Expression] is keys, [Expression] is vals){ return IrType:Ptr; },
							Expression:AnonFn: local Function of IrType(Type is retT, [Parameter] is ps, [Statement] is bs){ return IrType:Ptr; },
							Expression:FloatLit: local Function of IrType(String is t){ return IrType:F64; },
							Expression:BoolLit: local Function of IrType(Boolean is b){ return IrType:I1; },
							Expression:NumberLit: local Function of IrType(Int is i, String is t){ return IrType:I64; },
							else: { pty }
						]);
					});
					local ClassInfo is savedDefCls: :currentClassInfo;
					if({ :methodOwnerCls:has(key: fnKey) }, {
						:currentClassInfo: :methodOwnerCls:get(key: fnKey, default: savedDefCls);
					});
					aval: :lowerExpr(expr: p:defaultExpr);
					:currentClassInfo: savedDefCls;
					if({ p:paramType:isUnion() }, {
						aval: :emitPackUnionIfNeeded(val: aval, valTy: aty, srcSem: p:defaultExpr:getSemType(), targetSem: SemTypes:fromAstType(t: p:paramType));
						aty: IrType:Ptr;
					});
				}, {
					if({ pty == IrType:Ptr && p:paramType:name != 'Function' }, {
						:addError(msg: 'Missing required pointer argument \'' . p:name . '\'.');
					});
					aval: :emitDefaultVal(ty: pty);
					aty: pty;
				});
			});
			if({ aty != pty }, {
				aval: :castIfNeeded(val: aval, fromTy: aty, toTy: pty);
			});
			argTypes:push(item: pty);
			argVals:push(item: aval);
			pi++;
			});
		});
	}
}
