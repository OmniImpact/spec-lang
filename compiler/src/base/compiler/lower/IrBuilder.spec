#! Package base:compiler:lower
#! Lowers a type-checked Spec ProgramNode AST into backend-agnostic Spec IR.

Class is IrBuilder{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Parameter, Primitive, Type, SemType, Statement, Expression, CallData, NamedArg, ClassBindings, ContractMethod]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [
			IrBinaryCodec, IrType, IrInst, IrBlock, IrFunction, IrStruct, IrModule,
			LibCachePolicy, LibCacheSlice, LibMetaSummary, NamespaceMerkleHasher, RuntimeSymbols
		]],
		['base', 'compiler', 'lower', [CallLowerer, CallLowererRegistry, GenericSpecializer, InlineScopeSnapshot, IrFnState, PathFieldTarget, IrReachabilityAnalyzer, IrClassHelperBuilder, IrHeldAndLazyBuilder, IrLibCacheEmitter, IrStaticAnalysis, IrStmtLowerer, IrExprLowerer, IrClosureAndCallLowerer]],
		['base', 'compiler', [Error, ErrorCode]],
		['base', 'struct', [Array, Map, as Sort()]],
		['base', 'sys', [SourceLocation, as File(), as Uri(), as Path(), as Process()]],
		['base', 'iterator']
	];

	IrModule is mod: ();
	Int is tmpCounter: 0;
	Int is lblCounter: 0;
	Int is anonCounter: 0;
	local Map of Int is fnAnonCounters: Map();
	String is currentClass: '';
	ClassInfo is currentClassInfo: (name: '', baseClass: '', members: []);
	Map of Boolean is collidingNames: Map();
	Map of String is fullToIrName: Map();
	Map of Array of String is nsToClasses: Map();
	Map of String is currentImportMap: Map();
	String is currentImportMapFor: '';
	String is currentMethod: '';
	String is currentSourceFile: '';
	Int is currentLine: 0;
	Int is currentCol: 1;
	IrFunction is curFn: ();
	IrBlock is curBlk: ();
	Boolean is blkTerminated: false;
	Map of String is localSlots: Map();
	Map of IrType is localTypes: Map();
	Map of Boolean is localIsArc: Map();
	Map of SemType is localSemTypes: Map();
	Map of SemType is fieldSemTypes: Map();
	Map of Boolean is boxedLocals: Map();
	Map of Boolean is capturedNames: Map();
	Map of Boolean is byValCapturedNames: Map();
	Map of Boolean is nonEscapingMutatedNames: Map();
	Map of String is lazyLocalStateSlots: Map();
	Map of Expression is lazyLocalExprs: Map();
	[String] is ownedSlots: [];
	[String] is scopeVarStack: [];
	[String] is scopeOldSlotStack: [];
	[IrType] is scopeOldTypeStack: [];
	[Boolean] is scopeOldArcStack: [];
	[SemType] is scopeOldSemTypeStack: [];
	[Boolean] is scopeOldBoxedStack: [];
	[String] is scopeOldLazyStateStack: [];
	[Expression] is scopeOldLazyExprStack: [];
	[Int] is scopeMarkStack: [];
	String is curPoolMark: '';
	Boolean is curFnRetIsArc: false;
	SemType is curFnRetSem: SemTypes:EMPTY;
	String is curFnErrHandlerCallee: '';
	String is curFnErrHandlerClass: '';
	String is curFnErrPushedSlot: '';
	Boolean is curFnUsesDefer: false;
	Boolean is curFnDeferExitRan: false;
	## When set (inside a try body region), post-call unwind checks and
	## raiseError statements branch to this label — the try's local catch —
	## instead of the frame's unwind path. The pending error is consumed by
	## the catch block's takePendingError.
	String is curInlineCatchLbl: '';
	String is curFnSharedUnwindFn: '';
	String is curFnSharedUnwindLbl: '';
	String is curFnUnwindLineSlot: '';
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
	String is loopContLbl: '';
	String is loopBreakLbl: '';
	String is loopIterMark: '';
	Boolean is inInlineLoopCallee: false;
	String is inlineCalleeClass: '';
	Map of Expression is inlineFnParams: Map();
	Map of Boolean is inlineActiveMethods: Map();
	InlineScopeSnapshot is inlineCallerSnap: ();
	String is expectedMapKeyType: '';
	Boolean is useLibCache: false;
	Boolean is debugMode: false;
	Int is threads: 1;
	[String] is libDirs: [];
	[String] is libTierNames: [];
	[String] is libTierPrefixes: [];
	Map of Int is structTierMap: Map();
	String is libCacheFlags: '';
	String is libCacheCompilerId: '';
	String is entryFilePath: '';
	Boolean is useIrSliceCache: false;
	[String] is cachedLibObjPaths: [];
	Int is cachedIrSliceCount: 0;
	Map of String is precomputedLibKeys: Map();
	Map of LibMetaSummary is preloadedMetaBySlice: Map();
	Map of LibMetaSummary is depMetaById: Map();
	NamespaceMerkleHasher is merkleHasher: ();
	String is libColSuffix: '';
	Function([String]) is onNeedReparseFiles: local Function([String] is _paths){};
	[LibCacheSlice] is pendingLibSlices: [];
	Map of Boolean is pendingLibFnNames: Map();
	String is expectedMapValType: '';
	Expression is currentCallExpr: Expression:Unknown;
	[CallLowerer] is callLowerers: [];
	Map of ClassInfo is clsMap: Map();
	Map of ClassInfo is sysinternalClasses: Map();
	Map of String is specBaseMap: Map();
	Map of [Type] is specClassArgsMap: Map();
	Map of Boolean is bareTemplateUsed: Map();
	Map of Boolean is templateNames: Map();
	Map of String is clsQNameMap: Map();
	Map of String is methodParamPtrMask: Map();
	Map of Boolean is methodRetIsPtr: Map();
	Map of IrType is methodRetTypes: Map();
	Map of [Parameter] is methodParams: Map();
	Map of ClassInfo is methodOwnerCls: Map();
	Map of Boolean is curClassTypeParams: Map();
	Map of Boolean is unitVariantSeen: Map();
	[String] is pendingUnitVariants: [];
	Map of String is heldFields: Map();
	Map of Type is heldFieldTypes: Map();
	Map of String is lazyFields: Map();
	Map of Boolean is heldMethods: Map();
	Map of String is heldResolvers: Map();
	Map of Type is heldResolverRetTypes: Map();
	ClassBindings is bindings: ();
	String is entryInitOwner: '';
	Int is entryInitOverloadIndex: 0;
	Boolean is entryInitTakesMap: false;
	Map of String is structToQName: Map();
	Map of Boolean is variadicFieldInitFns: Map();
	Map of Boolean is canUnwindCallees: Map();
	Map of Boolean is canUnwindMethodNames: Map();
	Map of Boolean is canUnwindClosureSigs: Map();
	Map of String is unwindKindsByFn: Map();
	Map of String is unwindKindsByMethod: Map();
	Map of String is unwindKindsByClosure: Map();
	Map of Boolean is overriddenMethods: Map();
	Map of Int is maxClosureReqArity: Map();
	Map of Boolean is nonEscapingFnParams: Map();
	Boolean is emittedBoundSelfHelpers: false;
	Map of String is emittedMethodRefThunks: Map();
	String is targetOs: '';
	Boolean is preserveAllOsBodies: false;
	local [ClassInfo] is lastAllClasses: [];
	local Map of Boolean is lastReachableClassMethods: Map();
	[Error] is errors: [];
	[String] is warnings: [];
	Map of Boolean is seenWarnings: Map();

	local IrClassHelperBuilder is hClassHelper;
	local IrHeldAndLazyBuilder is hHeldLazy;
	local IrLibCacheEmitter is hLibCache;
	local IrStmtLowerer is hStmtLowerer;
	local IrExprLowerer is hExprLowerer;
	local IrClosureAndCallLowerer is hCallLowerer;

	replace Function is init(){
		hClassHelper: IrClassHelperBuilder(b: :);
		hHeldLazy: IrHeldAndLazyBuilder(b: :);
		hLibCache: IrLibCacheEmitter(b: :);
		hStmtLowerer: IrStmtLowerer(b: :);
		hExprLowerer: IrExprLowerer(b: :);
		hCallLowerer: IrClosureAndCallLowerer(b: :);
	}

	Function of String is effectiveTargetOs(){
		return if({ targetOs != '' }, { targetOs }, { Process:osName() });
	}

	Function is addError(String is msg){
		local Error is err: (
			code: ErrorCode:CODEGEN_ERROR,
			message: msg,
			location: SourceLocation(file: currentSourceFile, line: currentLine, col: 0, length: 0),
			className: currentClass,
			methodName: currentMethod
		);
		err:addTraceAtFile(className: currentClass, methodName: currentMethod, file: currentSourceFile, line: currentLine, col: 0);
		errors:push(item: err);
	}

	## Choke point: rejects an unbound enclosing type parameter in a map's
	## key or value kind slot instead of silently guessing a storage kind.
	Function is checkConcreteMapKindType(String is specType, String is role){
		if { specType != '' && curClassTypeParams:has(key: specType) } then {
			addError(msg: "Cannot resolve map {{role}} kind for unbound type parameter '{{specType}}'.");
		}
	}

	## Resolves the map key storage kind (0 String/Any, 1 Int/Boolean, 2 Float, 3 object)
	## from a [SemType] (specialized Map__K__V, parameterized Map of K to V,
	## or contextual expectedMapKeyType fallback).
	Function of Int is resolveMapKeyKind(SemType is resSem){
		local String is resName: resSem:baseName();
		local String is kName: '';
		local String is specBase: specBaseMap:get(key: resName, default: '');
		if { (specBase == 'Map' || specBase == 'Table') && specClassArgsMap:has(key: resName) } then {
			local [Type] is emptyTypes: [];
			local [Type] is mArgs: specClassArgsMap:get(key: resName, default: emptyTypes);
			if { mArgs:length() >= 1 } then {
				kName: mArgs:get(index: 0):name;
			}
		} else {
			if { resSem:isMap() && !resSem:mapKeyType():isEmpty() } then {
				kName: resSem:mapKeyType():baseName();
			} else if { resSem:isTable() && !resSem:tableKeyType():isEmpty() } then {
				kName: resSem:tableKeyType():baseName();
			} else {
				if { (resName == 'Map' || resName == 'Table' || resName == '') && expectedMapKeyType != '' } then {
					kName: expectedMapKeyType;
				}
			}
		}
		if { kName == '' } then { return 0; }
		:checkConcreteMapKindType(specType: kName, role: 'key');
		return :mapKeyKindFor(specType: kName);
	}

	## Resolves the map value storage kind (1 ARC-managed/Any, 0 raw scalar)
	## from a [SemType] (specialized Map__K__V / Table__K__V, parameterized Map/Table,
	## or contextual expectedMapValType fallback).
	Function of Int is resolveMapValKind(SemType is resSem){
		local String is resName: resSem:baseName();
		local String is specBase: specBaseMap:get(key: resName, default: '');
		if { (specBase == 'Map' || specBase == 'Table') && specClassArgsMap:has(key: resName) } then {
			local [Type] is emptyTypes: [];
			local [Type] is mArgs: specClassArgsMap:get(key: resName, default: emptyTypes);
			if { mArgs:length() >= 2 } then {
				local Type is vNode: mArgs:get(index: 1);
				if { vNode:isEmpty() } then { return 0; }
				:checkConcreteMapKindType(specType: vNode:name, role: 'value');
				if { :isArcTypeNode(t: vNode) || vNode:isAny() } then { return 1; }
				return 0;
			}
			return 0;
		}
		if { resSem:isMap() && !resSem:mapValType():isEmpty() } then {
			local SemType is vSem: resSem:mapValType();
			:checkConcreteMapKindType(specType: vSem:baseName(), role: 'value');
			if { :isArcTypeSem(st: vSem) || vSem:isAny() } then { return 1; }
			return 0;
		}
		if { resSem:isTable() && !resSem:tableValType():isEmpty() } then {
			local SemType is tvSem: resSem:tableValType();
			:checkConcreteMapKindType(specType: tvSem:baseName(), role: 'value');
			if { :isArcTypeSem(st: tvSem) || tvSem:isAny() } then { return 1; }
			return 0;
		}
		if { (resName == 'Map' || resName == 'Table' || resName == '') && expectedMapValType != '' } then {
			:checkConcreteMapKindType(specType: expectedMapValType, role: 'value');
			local SemType is evSem: SemTypes:named(name: expectedMapValType);
			if { :isArcTypeSem(st: evSem) || evSem:isAny() } then { return 1; }
		}
		return 0;
	}

	Function of String is nextTmp(){
		tmpCounter: tmpCounter + 1;
		return "%t{{tmpCounter}}";
	}

	Function of String is nextSlot(String is prefix){
		tmpCounter: tmpCounter + 1;
		return "%{{prefix}}_{{tmpCounter}}";
	}

	Function of String is nextLabel(String is prefix){
		lblCounter: lblCounter + 1;
		return "{{prefix}}_{{lblCounter}}";
	}

	Function of IrType is irTypeFor(String is specType){
		if { specType == '' } then { return IrType:Void; }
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

	## Structured Type-node twin of irTypeFor: inspects t:kind and t:name directly.
	Function of IrType is irTypeForNode(Type is t){
		if { t:isReadOnly() && t:params:length() >= 1 } then {
			return :irTypeForNode(t: t:params:get(index: 0));
		}
		if { t:isQueue() || t:isAtomic() || t:isLocked() } then {
			return IrType:Ptr;
		}
		return :irTypeFor(specType: t:name);
	}

	## Semantic-type twin of irTypeFor: dispatches directly on the [SemType] sum type.
	Function of IrType is irTypeForSem(SemType is st){
		return match(on: st, when: [
			SemType:Empty: { IrType:Void },
			SemType:ReadOnlyOf: local Function of IrType(SemType is inner){ return :irTypeForSem(st: inner); },
			SemType:QueueOf: local Function of IrType(SemType is _elem){ return IrType:Ptr; },
			SemType:AtomicOf: local Function of IrType(SemType is _scalar){ return IrType:Ptr; },
			SemType:LockedOf: local Function of IrType(SemType is _inner){ return IrType:Ptr; },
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
		if { isUnmanagedClass || st:isEmpty() } then { return false; }
		return match(on: st, when: [
			SemType:ReadOnlyOf: local Function of Boolean(SemType is inner){ return :isArcTypeSem(st: inner); },
			SemType:QueueOf: local Function of Boolean(SemType is _elem){ return true; },
			SemType:AtomicOf: local Function of Boolean(SemType is _scalar){ return true; },
			SemType:LockedOf: local Function of Boolean(SemType is _inner){ return true; },
			SemType:Prim: local Function of Boolean(Primitive is _kind){
				return false;
			},
			SemType:Named: local Function of Boolean([String] is path, [SemType] is params){
				if { path:length() == 1 && params:length() == 0 && (path:get(index: 0) == 'Any' || curClassTypeParams:has(key: path:get(index: 0))) } then {
					return false;
				}
				return true;
			},
			else: { true }
		]);
	}

	## Structured Type-node check: whether [t] is an ARC-managed heap object pointer.
	Function of Boolean is isArcTypeNode(Type is t){
		if { isUnmanagedClass } then { return false; }
		if { t:isReadOnly() && t:params:length() >= 1 } then {
			return :isArcTypeNode(t: t:params:get(index: 0));
		}
		if { t:isQueue() || t:isAtomic() || t:isLocked() } then {
			return true;
		}
		local String is specType: t:name;
		if { specType == '' || specType == 'Any' || curClassTypeParams:has(key: specType) } then {
			return false;
		}
		return Primitive:of(specType) == Primitive:NONE;
	}

	## Bit-preserving conversion from a scalar IR value to `i64` (for atomic cells and scalar queues).
	Function of String is emitScalarToI64(String is val, IrType is fromTy, SemType is scalarSem){
		local IrType is targetTy: :irTypeForSem(st: scalarSem);
		local String is coerced: :castIfNeeded(val: val, fromTy: fromTy, toTy: targetTy);
		if { targetTy == IrType:I64 } then { return coerced; }
		if { targetTy == IrType:F64 } then {
			local String is bits: :nextTmp();
			:emit(inst: IrInst:IrCall(
				dst: bits, hasDst: true, retType: IrType:I64,
				callee: '__spec_mem_float_to_bits', argTypes: [IrType:F64], args: [coerced]
			));
			return bits;
		}
		if { targetTy == IrType:F32 } then {
			local String is dVal: :castIfNeeded(val: coerced, fromTy: IrType:F32, toTy: IrType:F64);
			local String is bits: :nextTmp();
			:emit(inst: IrInst:IrCall(
				dst: bits, hasDst: true, retType: IrType:I64,
				callee: '__spec_mem_float_to_bits', argTypes: [IrType:F64], args: [dVal]
			));
			return bits;
		}
		if { targetTy == IrType:I1 || scalarSem:isUnsigned() } then {
			return :castIfNeededUnsigned(val: coerced, fromTy: targetTy, toTy: IrType:I64);
		}
		return :castIfNeeded(val: coerced, fromTy: targetTy, toTy: IrType:I64);
	}

	## Bit-preserving conversion from `i64` back to a scalar IR value.
	Function of String is emitI64ToScalar(String is i64Val, SemType is scalarSem){
		local IrType is targetTy: :irTypeForSem(st: scalarSem);
		if { targetTy == IrType:I64 } then { return i64Val; }
		if { targetTy == IrType:F64 } then {
			local String is fVal: :nextTmp();
			:emit(inst: IrInst:IrCall(
				dst: fVal, hasDst: true, retType: IrType:F64,
				callee: '__spec_mem_bits_to_float', argTypes: [IrType:I64], args: [i64Val]
			));
			return fVal;
		}
		if { targetTy == IrType:F32 } then {
			local String is fVal: :nextTmp();
			:emit(inst: IrInst:IrCall(
				dst: fVal, hasDst: true, retType: IrType:F64,
				callee: '__spec_mem_bits_to_float', argTypes: [IrType:I64], args: [i64Val]
			));
			return :castIfNeeded(val: fVal, fromTy: IrType:F64, toTy: IrType:F32);
		}
		return :castIfNeeded(val: i64Val, fromTy: IrType:I64, toTy: targetTy);
	}

	## Allocates a new ARC-managed atomic cell initialized with [scalarVal] and claims it in the active pool.
	Function of String is emitAtomicCellNew(String is scalarVal, IrType is fromTy, SemType is scalarSem){
		local String is bits: :emitScalarToI64(val: scalarVal, fromTy: fromTy, scalarSem: scalarSem);
		local String is cell: :nextTmp();
		:emit(inst: IrInst:IrCall(
			dst: cell, hasDst: true, retType: IrType:Ptr,
			callee: '__spec_atomic_cell_new', argTypes: [IrType:I64], args: [bits]
		));
		:emitClaimPool(val: cell);
		return cell;
	}

	## Allocates a new ARC-managed `Locked` guard wrapping [val] and claims it in the active pool.
	Function of String is emitLockedNew(String is val, IrType is fromTy){
		local String is ptrVal: :castIfNeeded(val: val, fromTy: fromTy, toTy: IrType:Ptr);
		local String is lkObj: :nextTmp();
		:emit(inst: IrInst:AllocObj(dst: lkObj, structName: 'Locked', destroyFn: :destroyFnFor(structName: 'Locked')));
		:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'Locked_init', argTypes: [IrType:Ptr, IrType:Ptr], args: [lkObj, ptrVal]
		));
		:emitClaimPool(val: lkObj);
		return lkObj;
	}

	## Registers the canonical `%struct.SpecUnion` runtime struct and its ARC destroy/visit
	## helpers once on demand. Preserves the active function/block builder cursor.
	Function is ensureSpecUnionStruct(){
		if { mod:findStruct(name: 'SpecUnion'):name != '' } then { return; }
		local IrStruct is uSt: (name: 'SpecUnion');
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

		local IrFnState is saved: saveFnState();

		local ClassInfo is emptyCls: (name: 'SpecUnion', baseClass: '', members: []);
		:buildDestroyHelper(st: uSt, cls: emptyCls, sname: 'SpecUnion', destroyFn: 'SpecUnion__destroy');
		:buildVisitHelper(st: uSt, cls: emptyCls, sname: 'SpecUnion', visitFn: 'SpecUnion__visit');
		mod:addVisitEntry(destroyFn: 'SpecUnion__destroy', visitFn: 'SpecUnion__visit');

		restoreFnState(st: saved);
	}

	## Records a deduplicated non-fatal code-generation warning with source provenance.
	Function is addWarning(String is msg){
		local String is full: "Warning: [{{currentSourceFile}}:{{currentLine}}] {{msg}}";
		if { !seenWarnings:has(key: full) } then {
			seenWarnings:set(key: full, value: true);
			warnings:push(item: full);
		}
	}

	## Captures all per-function lowering fields into a single [IrFnState] snapshot.
	Function of IrFnState is saveFnState(){
		local IrFnState is st: ();
		st:curFn: curFn;
		st:curBlk: curBlk;
		st:blkTerminated: blkTerminated;
		st:tmpCounter: tmpCounter;
		st:lblCounter: lblCounter;
		st:localSlots: localSlots;
		st:localTypes: localTypes;
		st:localIsArc: localIsArc;
		st:localSemTypes: localSemTypes;
		st:boxedLocals: boxedLocals;
		st:capturedNames: capturedNames;
		st:byValCapturedNames: byValCapturedNames;
		st:nonEscapingMutatedNames: nonEscapingMutatedNames;
		st:lazyLocalStateSlots: lazyLocalStateSlots;
		st:lazyLocalExprs: lazyLocalExprs;
		st:ownedSlots: ownedSlots;
		st:scopeVarStack: scopeVarStack;
		st:scopeOldSlotStack: scopeOldSlotStack;
		st:scopeOldTypeStack: scopeOldTypeStack;
		st:scopeOldArcStack: scopeOldArcStack;
		st:scopeOldSemTypeStack: scopeOldSemTypeStack;
		st:scopeOldBoxedStack: scopeOldBoxedStack;
		st:scopeOldLazyStateStack: scopeOldLazyStateStack;
		st:scopeOldLazyExprStack: scopeOldLazyExprStack;
		st:scopeMarkStack: scopeMarkStack;
		st:curPoolMark: curPoolMark;
		st:curFnRetIsArc: curFnRetIsArc;
		st:curFnRetSem: curFnRetSem;
		st:curFnErrHandlerCallee: curFnErrHandlerCallee;
		st:curFnErrHandlerClass: curFnErrHandlerClass;
		st:curFnErrPushedSlot: curFnErrPushedSlot;
		st:curFnUsesDefer: curFnUsesDefer;
		st:curFnDeferExitRan: curFnDeferExitRan;
		st:curInlineCatchLbl: curInlineCatchLbl;
		st:curFnSharedUnwindFn: curFnSharedUnwindFn;
		st:curFnSharedUnwindLbl: curFnSharedUnwindLbl;
		st:curFnUnwindLineSlot: curFnUnwindLineSlot;
		st:curLazyStateResetSlot: curLazyStateResetSlot;
		st:loopContLbl: loopContLbl;
		st:loopBreakLbl: loopBreakLbl;
		st:loopIterMark: loopIterMark;
		st:expectedMapKeyType: expectedMapKeyType;
		st:expectedMapValType: expectedMapValType;
		st:inlineReturnSlot: inlineReturnSlot;
		st:inlineReturnEndLbl: inlineReturnEndLbl;
		st:inlineReturnTy: inlineReturnTy;
		return st;
	}

	## Restores all per-function lowering fields from [st].
	Function is restoreFnState(IrFnState is st){
		curFn: st:curFn;
		curBlk: st:curBlk;
		blkTerminated: st:blkTerminated;
		tmpCounter: st:tmpCounter;
		lblCounter: st:lblCounter;
		localSlots: st:localSlots;
		localTypes: st:localTypes;
		localIsArc: st:localIsArc;
		localSemTypes: st:localSemTypes;
		boxedLocals: st:boxedLocals;
		capturedNames: st:capturedNames;
		byValCapturedNames: st:byValCapturedNames;
		nonEscapingMutatedNames: st:nonEscapingMutatedNames;
		lazyLocalStateSlots: st:lazyLocalStateSlots;
		lazyLocalExprs: st:lazyLocalExprs;
		ownedSlots: st:ownedSlots;
		scopeVarStack: st:scopeVarStack;
		scopeOldSlotStack: st:scopeOldSlotStack;
		scopeOldTypeStack: st:scopeOldTypeStack;
		scopeOldArcStack: st:scopeOldArcStack;
		scopeOldSemTypeStack: st:scopeOldSemTypeStack;
		scopeOldBoxedStack: st:scopeOldBoxedStack;
		scopeOldLazyStateStack: st:scopeOldLazyStateStack;
		scopeOldLazyExprStack: st:scopeOldLazyExprStack;
		scopeMarkStack: st:scopeMarkStack;
		curPoolMark: st:curPoolMark;
		curFnRetIsArc: st:curFnRetIsArc;
		curFnRetSem: st:curFnRetSem;
		curFnErrHandlerCallee: st:curFnErrHandlerCallee;
		curFnErrHandlerClass: st:curFnErrHandlerClass;
		curFnErrPushedSlot: st:curFnErrPushedSlot;
		curFnUsesDefer: st:curFnUsesDefer;
		curFnDeferExitRan: st:curFnDeferExitRan;
		curInlineCatchLbl: st:curInlineCatchLbl;
		curFnSharedUnwindFn: st:curFnSharedUnwindFn;
		curFnSharedUnwindLbl: st:curFnSharedUnwindLbl;
		curFnUnwindLineSlot: st:curFnUnwindLineSlot;
		curLazyStateResetSlot: st:curLazyStateResetSlot;
		loopContLbl: st:loopContLbl;
		loopBreakLbl: st:loopBreakLbl;
		loopIterMark: st:loopIterMark;
		expectedMapKeyType: st:expectedMapKeyType;
		expectedMapValType: st:expectedMapValType;
		inlineReturnSlot: st:inlineReturnSlot;
		inlineReturnEndLbl: st:inlineReturnEndLbl;
		inlineReturnTy: st:inlineReturnTy;
	}

	## Resets all per-function lowering fields to fresh empty state for an isolated function/thunk.
	Function is resetFnState(){
		restoreFnState(st: IrFnState());
	}

	## True when class [sub] derives from [sup] (walking baseClasses).
	local Function of Boolean is isClassDerivedFrom(String is sub, String is sup){
		if { sub == '' || sup == '' } then { return false; }
		if { sub == sup } then { return true; }
		local [String] is queue: [sub];
		local Map of Boolean is seen: Map();
		seen:set(key: sub, value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is cur: queue:get(index: qi);
			qi++;
			local ClassInfo is cls: clsMap:get(key: cur, default: ClassInfo:EMPTY);
			if { cls:name != '' } then {
				each cls:baseClasses { (String is base)
					if { base == sup } then { return true; }
					if { base != '' && !seen:has(key: base) } then {
						seen:set(key: base, value: true);
						queue:push(item: base);
					}
				}
			}
		}
		return false;
	}

	## Resolves the 0-based tag index of [srcSem] inside union [targetSem], supporting
	## exact match, subclass match, and Int -> Float widening.
	Function of Int is resolveUnionTag(SemType is srcSem, SemType is targetSem){
		local Int is exact: targetSem:unionMemberIndex(member: srcSem);
		if { exact >= 0 } then { return exact; }
		local [SemType] is mems: targetSem:unionMembers();
		local String is sBase: srcSem:baseName();
		local Int is i: 0;
		while { i < mems:length() } {
			local SemType is m: mems:get(index: i);
			local String is mBase: m:baseName();
			if { mBase == sBase || (sBase == 'Int' && mBase == 'Float') } then {
				return i;
			}
			i++;
		}
		local Int is si: 0;
		while { si < mems:length() } {
			local SemType is m: mems:get(index: si);
			if { isClassDerivedFrom(sub: sBase, sup: m:baseName()) } then {
				return si;
			}
			si++;
		}
		addError(msg: "Internal error: cannot resolve union tag for '{{srcSem:toKey()}}' in '{{targetSem:toKey()}}'.");
		return 0;
	}

	## Packs [val] (of type [srcSem] / [valTy]) into a `%struct.SpecUnion` when [targetSem]
	## is a union type; returns [val] unchanged if [targetSem] is not a union or already matches.
	Function of String is emitPackUnionIfNeeded(String is val, IrType is valTy, SemType is srcSem, SemType is targetSem){
		if { !targetSem:isUnion() } then { return val; }
		if { srcSem:isEmpty() || srcSem:isAny() } then { return val; }
		if { srcSem:isUnion() && srcSem:equals(other: targetSem) } then { return val; }
		:ensureSpecUnionStruct();

		if { srcSem:isUnion() } then {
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
			times srcMems:length() { (Int is si)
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
			}
			local String is mappedTag: :nextTmp();
			:emit(inst: IrInst:Load(dst: mappedTag, slot: mappedSlot, ty: IrType:I64));
			local String is newTagPtr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: newTagPtr, objPtr: newU, structName: 'SpecUnion', fieldIndex: 2));
			:emit(inst: IrInst:Store(slot: newTagPtr, val: mappedTag, ty: IrType:I64));
			:emitClaimPool(val: newU);
			return newU;
		}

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

		if { memTy == IrType:Ptr } then {
			local String is pval: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:Ptr);
			if { :isArcTypeSem(st: memSem) && pval != '' && pval != 'null' } then {
				:emit(inst: IrInst:Retain(val: pval));
			}
			:emit(inst: IrInst:Store(slot: iPtr, val: zeroI, ty: IrType:I64));
			:emit(inst: IrInst:Store(slot: fPtr, val: zeroF, ty: IrType:F64));
			:emit(inst: IrInst:Store(slot: oPtr, val: pval, ty: IrType:Ptr));
		} else {
			if { memTy == IrType:F64 || memTy == IrType:F32 } then {
				local String is fv: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:F64);
				:emit(inst: IrInst:Store(slot: iPtr, val: zeroI, ty: IrType:I64));
				:emit(inst: IrInst:Store(slot: fPtr, val: fv, ty: IrType:F64));
				:emit(inst: IrInst:Store(slot: oPtr, val: 'null', ty: IrType:Ptr));
			} else {
				local String is iv: :castIfNeeded(val: val, fromTy: valTy, toTy: IrType:I64);
				:emit(inst: IrInst:Store(slot: iPtr, val: iv, ty: IrType:I64));
				:emit(inst: IrInst:Store(slot: fPtr, val: zeroF, ty: IrType:F64));
				:emit(inst: IrInst:Store(slot: oPtr, val: 'null', ty: IrType:Ptr));
			}
		}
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
		if { specType == 'String' || specType == 'Str' || specType == 'Any' } then { return 0; }
		return match(on: Primitive:of(specType), when: [
			[
				Primitive:INT, Primitive:INT8, Primitive:INT16, Primitive:INT32, Primitive:ISIZE,
				Primitive:BYTE, Primitive:UINT8, Primitive:UINT16, Primitive:UINT32, Primitive:UINT64,
				Primitive:USIZE, Primitive:RUNE, Primitive:BOOLEAN
			]: { 1 },
			[Primitive:FLOAT, Primitive:FLOAT32]: { 2 },
			else: { 3 }
		]);
	}

	## The source spelling of a declared type node — parameterized
	## containers spell out ('Map[String, Int]'), bare names pass
	## through — so synthesized call artifacts carry the parameter's
	## own types instead of a hardcoded erased shape.
	Function of String is typeSpelling(Type is t){
		return t:toString();
	}

	Function of Boolean is isListSem(SemType is st){
		local String is tName: st:baseName();
		return st:isList() || tName:startsWith(prefix: 'List__') || specBaseMap:get(key: tName, default: '') == 'List';
	}

	Function of Boolean is isMapRecvType(String is specType){
		if { specType == 'Map' || specType:startsWith(prefix: 'Map[') || specType:startsWith(prefix: 'Map:') || specType:startsWith(prefix: 'Map of ') } then {
			return true;
		}
		return specBaseMap:get(key: specType, default: '') == 'Map';
	}

	Function of Boolean is isTableRecvType(String is specType){
		if { specType == 'Table' || specType:startsWith(prefix: 'Table[') || specType:startsWith(prefix: 'Table:') || specType:startsWith(prefix: 'Table of ') } then {
			return true;
		}
		return specBaseMap:get(key: specType, default: '') == 'Table';
	}

	Function of String is castIfNeeded(String is val, IrType is fromTy, IrType is toTy){
		if { fromTy == toTy || fromTy == IrType:Void || toTy == IrType:Void || val == '' } then { return val; }
		local String is dst: :nextTmp();
		:emit(inst: IrInst:IrCast(dst: dst, val: val, fromType: fromTy, toType: toTy));
		return dst;
	}

	Function of String is castIfNeededUnsigned(String is val, IrType is fromTy, IrType is toTy){
		if { fromTy == toTy || fromTy == IrType:Void || toTy == IrType:Void || val == '' } then { return val; }
		local String is dst: :nextTmp();
		:emit(inst: IrInst:IrCastU(dst: dst, val: val, fromType: fromTy, toType: toTy));
		return dst;
	}

	Function of Int is nextScopedAnonId(String is owner){
		local Int is cur: fnAnonCounters:get(key: owner, default: 0) + 1;
		fnAnonCounters:set(key: owner, value: cur);
		anonCounter: anonCounter + 1;
		return cur;
	}

	Function is emit(IrInst is inst){
		local Boolean is hoisted: false;
		match inst when [
			IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
				if { !blkTerminated } then {
					local String is bare: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
					if { RuntimeSymbols:isPanic(callee: bare) } then {
						curBlk:isCold: true;
					}
				}
			},
			IrInst:Alloca: local Function(String is slot, IrType is ty){
				if { curFn:blocks:length() > 0 } then {
					local IrBlock is entryBlk: curFn:blocks:get(index: 0);
					if { curBlk:label != entryBlk:label || blkTerminated } then {
						if { ty == IrType:Ptr } then {
							entryBlk:prependAt(inst: IrInst:Store(slot: slot, val: 'null', ty: IrType:Ptr), line: currentLine, col: currentCol);
						}
						entryBlk:prependAt(inst: inst, line: currentLine, col: currentCol);
						hoisted: true;
					}
				}
			}
		] default {}
		if { !hoisted && !blkTerminated } then {
			curBlk:appendAt(inst: inst, line: currentLine, col: currentCol);
		}
	}

	Function is terminate(IrInst is inst){
		if { !blkTerminated } then {
			curBlk:appendAt(inst: inst, line: currentLine, col: currentCol);
			blkTerminated: true;
		}
	}

	Function is switchBlock(IrBlock is blk){
		curBlk: blk;
		blkTerminated: false;
	}

	## Creates a new basic block with [label] on the current function and switches to it.
	Function is enterBlock(String is label){
		switchBlock(blk: curFn:addBlock(label: label));
	}

	## Emits an Alloca + initial Store for [slot] of type [ty].
	Function is emitAllocaInit(String is slot, IrType is ty, String is val){
		emit(inst: IrInst:Alloca(slot: slot, ty: ty));
		emit(inst: IrInst:Store(slot: slot, val: val, ty: ty));
	}

	## Emits a Load from [slot] of type [ty] into a fresh temporary and returns its name.
	Function of String is emitLoadSlot(String is slot, IrType is ty){
		local String is dst: nextTmp();
		emit(inst: IrInst:Load(dst: dst, slot: slot, ty: ty));
		return dst;
	}

	## Runs [body] with loop break/continue targets redirected to ([contLbl], [breakLbl], [iterMark]),
	## restoring the previous loop targets unconditionally on exit.
	Function is withLoopTargets(String is contLbl, String is breakLbl, String is iterMark, Function is body){
		local String is prevCont: loopContLbl;
		local String is prevBreak: loopBreakLbl;
		local String is prevMark: loopIterMark;
		loopContLbl: contLbl;
		loopBreakLbl: breakLbl;
		loopIterMark: iterMark;
		body();
		loopContLbl: prevCont;
		loopBreakLbl: prevBreak;
		loopIterMark: prevMark;
	}

	## Runs [body] with inline-return target redirected to ([slot], [endLbl], [retTy]),
	## restoring the previous inline-return state unconditionally on exit.
	Function is withInlineReturn(String is slot, String is endLbl, IrType is retTy, Function is body){
		local String is prevSlot: inlineReturnSlot;
		local String is prevEnd: inlineReturnEndLbl;
		local IrType is prevTy: inlineReturnTy;
		inlineReturnSlot: slot;
		inlineReturnEndLbl: endLbl;
		inlineReturnTy: retTy;
		body();
		inlineReturnSlot: prevSlot;
		inlineReturnEndLbl: prevEnd;
		inlineReturnTy: prevTy;
	}

	Function is resetScopes(){
		scopeVarStack: [];
		scopeOldSlotStack: [];
		scopeOldTypeStack: [];
		scopeOldArcStack: [];
		scopeOldSemTypeStack: [];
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

	Function is bindLocal(String is name, String is slot, IrType is ty, Boolean is isArc, SemType is semType, Boolean is isBoxed){
		if { scopeMarkStack:length() > 0 } then {
			scopeVarStack:push(item: name);
			if { localSlots:has(key: name) } then {
				scopeOldSlotStack:push(item: localSlots:get(key: name, default: ''));
				scopeOldTypeStack:push(item: localTypes:get(key: name, default: IrType:I64));
				scopeOldArcStack:push(item: localIsArc:get(key: name, default: false));
				scopeOldSemTypeStack:push(item: localSemTypes:get(key: name, default: SemTypes:EMPTY));
				scopeOldBoxedStack:push(item: boxedLocals:has(key: name));
				scopeOldLazyStateStack:push(item: lazyLocalStateSlots:get(key: name, default: ''));
				scopeOldLazyExprStack:push(item: lazyLocalExprs:get(key: name, default: Expression:Unknown));
			} else {
				scopeOldSlotStack:push(item: '');
				scopeOldTypeStack:push(item: IrType:I64);
				scopeOldArcStack:push(item: false);
				scopeOldSemTypeStack:push(item: SemTypes:EMPTY);
				scopeOldBoxedStack:push(item: false);
				scopeOldLazyStateStack:push(item: '');
				scopeOldLazyExprStack:push(item: Expression:Unknown);
			}
		}
		localSlots:set(key: name, value: slot);
		localTypes:set(key: name, value: ty);
		localIsArc:set(key: name, value: isArc);
		localSemTypes:set(key: name, value: semType);
		if { lazyLocalStateSlots:has(key: name) } then {
			lazyLocalStateSlots:remove(key: name);
			lazyLocalExprs:remove(key: name);
		}
		if { isBoxed } then {
			boxedLocals:set(key: name, value: true);
		} else {
			if { boxedLocals:has(key: name) } then {
				boxedLocals:remove(key: name);
			}
		}
	}

	Function is popScope(){
		if { scopeMarkStack:length() == 0 } then { return; }
		local Int is mark: scopeMarkStack:pop();
		while { scopeVarStack:length() > mark } {
			local String is name: scopeVarStack:pop();
			local String is oldSlot: scopeOldSlotStack:pop();
			local IrType is oldTy: scopeOldTypeStack:pop();
			local Boolean is oldArc: scopeOldArcStack:pop();
			local SemType is oldSem: scopeOldSemTypeStack:pop();
			local Boolean is oldBoxed: scopeOldBoxedStack:pop();
			local String is oldLazyState: scopeOldLazyStateStack:pop();
			local Expression is oldLazyExpr: scopeOldLazyExprStack:pop();
			if { oldSlot == '' } then {
				localSlots:remove(key: name);
				localTypes:remove(key: name);
				localIsArc:remove(key: name);
				localSemTypes:remove(key: name);
				if { boxedLocals:has(key: name) } then {
					boxedLocals:remove(key: name);
				}
				if { lazyLocalStateSlots:has(key: name) } then {
					lazyLocalStateSlots:remove(key: name);
					lazyLocalExprs:remove(key: name);
				}
			} else {
				localSlots:set(key: name, value: oldSlot);
				localTypes:set(key: name, value: oldTy);
				localIsArc:set(key: name, value: oldArc);
				localSemTypes:set(key: name, value: oldSem);
				if { oldBoxed } then {
					boxedLocals:set(key: name, value: true);
				} else {
					if { boxedLocals:has(key: name) } then {
						boxedLocals:remove(key: name);
					}
				}
				if { oldLazyState != '' } then {
					lazyLocalStateSlots:set(key: name, value: oldLazyState);
					lazyLocalExprs:set(key: name, value: oldLazyExpr);
				} else {
					if { lazyLocalStateSlots:has(key: name) } then {
						lazyLocalStateSlots:remove(key: name);
						lazyLocalExprs:remove(key: name);
					}
				}
			}
		}
	}

	Function of String is fullClassKey(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		local String is q: cls:qualifiedName();
		if { ns != '' } then { return "{{ns}}:{{q}}"; }
		return q;
	}

	Function of String is irStructNameForClass(ClassInfo is cls){
		local String is q: cls:qualifiedName();
		if { collidingNames:has(key: q) && !bindings:isSysinternal(cls: cls) } then {
			local String is ns: cls:namespaceJoined();
			if { ns != '' } then {
				return ("{{ns}}:{{q}}"):replaceAll(search: ':', replacement: '_');
			}
		}
		return q:replaceAll(search: ':', replacement: '_');
	}

	Function of String is cStructName(String is qname){
		if { fullToIrName:has(key: qname) } then {
			return fullToIrName:get(key: qname, default: '');
		}
		if { collidingNames:has(key: qname) || !clsMap:has(key: qname) } then {
			local String is resolved: :resolveCollidingInScope(scopeCls: currentClassInfo, bareName: qname);
			if { resolved != '' } then { return resolved; }
		}
		return qname:replaceAll(search: ':', replacement: '_');
	}

	local Function of [ClassInfo] is filterEmittableClasses([ClassInfo] is allClasses){
		times allClasses:length() { (Int is tni)
			local ClassInfo is tnCls: allClasses:get(index: tni);
			if { tnCls:typeParams:length() > 0 } then { templateNames:set(key: tnCls:name, value: true); }
		}
		scanBareTemplateUse(classes: allClasses);
		local Map of Boolean is deadTemplates: Map();
		local [ClassInfo] is emittableClasses: [];
		local Int is eci: 0;
		while { eci < allClasses:length() } {
			local ClassInfo is ec: allClasses:get(index: eci);
			local Boolean is isDeadTemplate: ec:typeParams:length() > 0 && ec:outerName == ''
				&& ec:typeParamDefaults:length() == 0
				&& ec:name != 'Array' && ec:name != 'Map' && ec:name != 'List'
				&& !bareTemplateUsed:has(key: ec:name);
			if { isDeadTemplate } then {
				deadTemplates:set(key: ec:name, value: true);
				deadTemplates:set(key: ec:qualifiedName(), value: true);
			}
			eci++;
		}
		eci: 0;
		while { eci < allClasses:length() } {
			local ClassInfo is ec: allClasses:get(index: eci);
			local Boolean is isDeadSelf: deadTemplates:has(key: ec:name) && ec:outerName == '' && ec:typeParams:length() > 0;
			local Boolean is isDeadNested: ec:outerName != '' && deadTemplates:has(key: ec:outerName);
			if { !isDeadSelf && !isDeadNested } then { emittableClasses:push(item: ec); }
			eci++;
		}
		return emittableClasses;
	}

	local Function is registerClassTablesAndVtables([ClassInfo] is allClasses, [ClassInfo] is rawClasses){
		collidingNames: Map();
		fullToIrName: Map();
		currentImportMap: Map();
		currentImportMapFor: '';
		local Map of Int is qnameCounts: Map();
		local Int is ci0: 0;
		while { ci0 < allClasses:length() } {
			local ClassInfo is cc0: allClasses:get(index: ci0);
			if { !LibCachePolicy:isFloorStub(cls: cc0) } then {
				local String is cq: cc0:qualifiedName();
				local Int is prevCnt: qnameCounts:get(key: cq, default: 0);
				qnameCounts:set(key: cq, value: prevCnt + 1);
				if { prevCnt >= 1 } then { collidingNames:set(key: cq, value: true); }
			}
			ci0++;
		}
		local Map of ClassInfo is newClsMap: Map();
		local Map of String is newClsQNameMap: Map();
		local Map of String is newStructToQName: Map();
		local Int is ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is c0: allClasses:get(index: ci);
			local String is fkey0: fullClassKey(cls: c0);
			local String is ir0: irStructNameForClass(cls: c0);
			fullToIrName:set(key: fkey0, value: ir0);
			local String is ns0: c0:namespaceJoined();
			if { ns0 != '' && c0:outerName == '' } then {
				local Array of String is nsArr: nsToClasses:get(key: ns0, default: Array());
				nsArr:add(item: c0:name);
				nsToClasses:set(key: ns0, value: nsArr);
			}
			newClsMap:set(key: fkey0, value: c0);
			newClsMap:set(key: ir0, value: c0);
			newClsQNameMap:set(key: fkey0, value: fkey0);
			newClsQNameMap:set(key: ir0, value: fkey0);
			newStructToQName:set(key: ir0, value: fkey0);
			if { !collidingNames:has(key: c0:qualifiedName()) } then {
				newClsMap:set(key: c0:qualifiedName(), value: c0);
				newClsQNameMap:set(key: c0:qualifiedName(), value: c0:qualifiedName());
				if { c0:outerName == '' } then {
					newClsMap:set(key: c0:name, value: c0);
					newClsQNameMap:set(key: c0:name, value: c0:qualifiedName());
				}
			}
			ci++;
		}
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
	}

	local Function is registerClassMethodMetadata(ClassInfo is cls, String is sname){
		local Map of Int is mCounts: Map();
		times cls:members:length() { (Int is mmi)
			local Member is mm: cls:members:get(index: mmi);
			if { mm:kind == MemberKind:METHOD } then {
				local Int is ovIdx: mCounts:get(key: mm:name, default: 0);
				mCounts:set(key: mm:name, value: ovIdx + 1);
				local String is mSym: if({ ovIdx > 0 }, { "{{sname}}_{{mm:name}}_{{ovIdx + 1}}" }, { "{{sname}}_{{mm:name}}" });
				local Array of String is maskParts: Array();
				times mm:params:length() { (Int is mpi)
					local Parameter is mp: mm:params:get(index: mpi);
					maskParts:add(item: if({ irTypeForNode(t: mp:paramType) == IrType:Ptr }, { '1' }, { '0' }));
				}
				methodParamPtrMask:set(key: mSym, value: maskParts:join(separator: ''));
				methodParams:set(key: mSym, value: mm:params);
				methodOwnerCls:set(key: mSym, value: cls);
				local Boolean is isVarMapInit: mm:params:length() == 1 && mm:params:get(index: 0):isVariadic
					&& (mm:params:get(index: 0):paramType:name == 'Map' || mm:params:get(index: 0):paramType:name:startsWith(prefix: 'Map__'))
					&& stmtsCallMethod(stmts: mm:body, methodName: 'setField');
				if { isVarMapInit } then { variadicFieldInitFns:set(key: mSym, value: true); }
				local IrType is mRetTy: methodReturnType(mt: mm:memberType);
				methodRetTypes:set(key: mSym, value: mRetTy);
				if { mRetTy == IrType:Ptr } then { methodRetIsPtr:set(key: mSym, value: true); }
			}
		}
	}

	local Function is registerClassStruct(ClassInfo is cls, Map of Boolean is seenStructs){
		local String is sname: irStructNameForClass(cls: cls);
		if { seenStructs:has(key: sname) } then { return; }
		seenStructs:set(key: sname, value: true);
		local IrStruct is st: (name: sname);
		local String is qnName: cls:qualifiedName();
		if { sname == 'List__Byte' } then { qnName: 'ByteBuf'; }
		if { sname == 'Array' || specBaseMap:get(key: sname, default: '') == 'Array' } then { qnName: 'Array'; }
		if { sname == 'Map' || specBaseMap:get(key: sname, default: '') == 'Map' } then { qnName: 'Map'; }
		st:qualifiedName: qnName;
		st:isAnonymous: cls:isAnonymous;
		if { !cls:isSpecializedGeneric } then {
			structTierMap:set(key: st:name, value: libTierForClass(cls: cls));
		}
		st:fullName: cls:fullQualifiedName();
		if { cls:sourceFile != '' } then {
			local Array of String is srcSegs: cls:sourceFile:split(delimiter: '/');
			if { srcSegs:length() > 0 } then {
				st:sourceFileBase: srcSegs:get(index: srcSegs:length() - 1, default: '');
			}
		}
		range 0 cls:baseClasses:length() { (Int is bni)
			local String is bnRaw: cls:baseClasses:get(index: bni);
			local ClassInfo is bCls: resolveBaseClass(cls: cls, bname: bnRaw, clsMap: clsMap);
			if { bCls:name != '' && fullClassKey(cls: bCls) != fullClassKey(cls: cls) } then {
				st:baseNames:push(item: bCls:fullQualifiedName());
			} else {
				st:baseNames:push(item: bnRaw);
			}
		}
		st:isInterface: cls:declKind == 'Interface';
		st:addField(name: '_type_name', ty: IrType:Ptr);
		st:addField(name: '_vtable', ty: IrType:Ptr);
		local Map of Boolean is seenFields: Map();
		addInheritedFields(st: st, cls: cls, clsMap: clsMap, seenFields: seenFields);
		local Boolean is hasArcField: false;
		range 2 st:fieldTypes:length() { (Int is dfi)
			if { st:fieldIsArc:get(index: dfi) || st:fieldNames:get(index: dfi):startsWith(prefix: '_arc_') } then {
				hasArcField: true;
			}
		}
		local Array of String is destroyChain: Array();
		local Map of Boolean is dVis: Map();
		collectDestroyChain(cls: cls, clsMap: clsMap, visited: dVis, outFns: destroyChain);
		local Array of String is visitChain: Array();
		local Map of Boolean is vVis: Map();
		collectVisitChain(cls: cls, clsMap: clsMap, visited: vVis, outFns: visitChain);
		if { hasArcField || destroyChain:length() > 0 || visitChain:length() > 0 } then {
			st:destroyFn: "{{sname}}__destroy";
		}
		if { hasArcField || visitChain:length() > 0 } then {
			st:visitFn: "{{sname}}__visit";
		}
		registerClassMethodMetadata(cls: cls, sname: sname);
		buildVtable(st: st, cls: cls, clsMap: clsMap);
		registerClassMetaAndHeld(st: st, cls: cls, sname: sname);
		mod:addStruct(s: st);
	}

	Function is emitClassMembersAndHelpers(
		ClassInfo is cls,
		String is entryClass,
		Map of Boolean is reachableClassMethods,
		Map of Boolean is seenFns,
		Boolean is skipSpecGenMethods: false
	){
		if { LibCachePolicy:isNoEmitBuiltin(cls: cls) } then { return; }
		if { cls:bodiesOmitted } then {
			addError(msg: "Internal cache invariant violation: attempted to lower body-omitted class '{{cls:fullQualifiedName()}}' ({{cls:sourceFile}}).");
			return;
		}
		local Boolean is isSysCls: bindings:isSysinternal(cls: cls);
		local Int is fnStartIdx: mod:functions:length();
		isUnmanagedClass: isSysCls;
		local String is sname: irStructNameForClass(cls: cls);
		if { !isSysCls && mod:findStruct(name: sname):name == '' } then { return; }
		currentClass: sname;
		currentClassInfo: cls;
		currentSourceFile: cls:sourceFile;
		curClassTypeParams: Map();
		times cls:typeParams:length() { (Int is tpi)
			curClassTypeParams:set(key: cls:typeParams:get(index: tpi), value: true);
		}
		local Int is ehCount: 0;
		local Boolean is ehKinded: false;
		times cls:members:length() { (Int is ehScan)
			local Member is em: cls:members:get(index: ehScan);
			if { em:kind == MemberKind:METHOD && em:name == 'SpecErrorHandler' && !em:hasModifier(kw: Keyword:HELD) } then {
				ehCount: ehCount + 1;
				if { em:params:length() == 1 } then {
					local Type is ep: em:params:get(index: 0):paramType;
					local String is en: ep:name;
					if { (en == 'SpecError' && ep:isGeneric()) || specBaseMap:get(key: en, default: '') == 'SpecError' || en:startsWith(prefix: 'SpecError__') } then {
						ehKinded: true;
					}
				}
			}
		}
		local Boolean is ehDispatch: ehKinded || ehCount > 1;
		local Boolean is isCachedLibPkg: useLibCache && libCacheCompilerId != '' && libTierForClass(cls: cls) >= 0 && !cls:isSpecializedGeneric;
		local Boolean is isCacheableSpecPkg: useLibCache && libCacheCompilerId != '' && libTierForClass(cls: cls) >= 0 && cls:isSpecializedGeneric;
		local Boolean is classIsLive: entryClass == '' || isSysCls || isCachedLibPkg || isCacheableSpecPkg
			|| reachableClassMethods:has(key: "{{sname}}:__live__") || reachableClassMethods:has(key: "{{sname}}:init");
		local Map of Int is mCounts2: Map();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { classIsLive && m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) } then {
				local String is ensureFn: "{{sname}}_{{m:name}}__ensure";
				if { !seenFns:has(key: ensureFn) } then {
					seenFns:set(key: ensureFn, value: true);
					buildHeldEnsure(sname: sname, m: m);
				}
			}
			if { classIsLive && m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) && m:hasInit && isLazyCallExpr(expr: m:initExpr) } then {
				local String is lazyFn: "{{sname}}_{{m:name}}__lazy_init";
				if { !seenFns:has(key: lazyFn) } then {
					seenFns:set(key: lazyFn, value: true);
					buildLazyFieldEnsure(cls: cls, sname: sname, m: m);
				}
			}
			if { m:kind == MemberKind:METHOD } then {
				local Int is ovIdx: mCounts2:get(key: m:name, default: 0);
				mCounts2:set(key: m:name, value: ovIdx + 1);
				local String is fnName: if({ ovIdx > 0 }, { "{{sname}}_{{m:name}}_{{ovIdx + 1}}" }, { "{{sname}}_{{m:name}}" });
				if { m:name == ContractMethod:ERROR_HANDLER:value() && ehDispatch } then { fnName: "{{sname}}_{{m:name}}_{{ovIdx + 1}}"; }
				local Boolean is isSpecGenMethod: m:isSpecializedGeneric && (isCachedLibPkg || isCacheableSpecPkg);
				local Boolean is isKeepMethod: entryClass == '' || isSysCls || isCachedLibPkg || isCacheableSpecPkg
					|| isSpecGenMethod || reachableClassMethods:has(key: "{{sname}}:{{m:name}}");
				local Boolean is skipSysAbiDecl: cls:isSysAbi() && m:hasModifier(kw: Keyword:HELD)
					&& (m:isAbstract || (cls:sysAbiTargetOs() != '' && cls:sysAbiTargetOs() != effectiveTargetOs()));
				local Boolean is skipSpecM: skipSpecGenMethods && m:isSpecializedGeneric;
				local Boolean is hasBodyOrOmitted: !isSysCls || m:body:length() > 0 || (cls:bodiesOmitted && !m:isAbstract);
				if { !m:isScopeTemplate && !skipSpecM && !skipSysAbiDecl && isKeepMethod && hasBodyOrOmitted && !seenFns:has(key: fnName) } then {
					seenFns:set(key: fnName, value: true);
					local Int is mFnStart: mod:functions:length();
					buildMethod(cls: cls, m: m, fnName: fnName);
					if { m:isSpecializedGeneric } then {
						range mFnStart mod:functions:length() { (Int is smi)
							mod:functions:get(index: smi):isSpecializedGeneric: true;
						}
					}
				}
			}
		}
		if { classIsLive && ehDispatch && !seenFns:has(key: "{{sname}}_SpecErrorHandler") } then {
			seenFns:set(key: "{{sname}}_SpecErrorHandler", value: true);
			buildSpecErrorHandlerDispatcher(cls: cls, sname: sname);
		}
		if { classIsLive && !isSysCls } then {
			local String is initFnName: "{{sname}}_init";
			if { !seenFns:has(key: initFnName) } then {
				seenFns:set(key: initFnName, value: true);
				buildDefaultInit(cls: cls, sname: sname, initFn: initFnName);
			}
		}
		local IrStruct is st2: mod:findStruct(name: sname);
		if { classIsLive && st2:destroyFn != 'null' && !seenFns:has(key: st2:destroyFn) } then {
			seenFns:set(key: st2:destroyFn, value: true);
			buildDestroyHelper(st: st2, cls: cls, sname: sname, destroyFn: st2:destroyFn);
		}
		if { classIsLive && st2:visitFn != 'null' && !seenFns:has(key: st2:visitFn) } then {
			seenFns:set(key: st2:visitFn, value: true);
			buildVisitHelper(st: st2, cls: cls, sname: sname, visitFn: st2:visitFn);
			mod:addVisitEntry(destroyFn: st2:destroyFn, visitFn: st2:visitFn);
		}
		if { classIsLive && st2:constructFn != 'null' && !seenFns:has(key: st2:constructFn) } then {
			seenFns:set(key: st2:constructFn, value: true);
			buildConstructHelper(cls: cls, sname: sname, ctorFn: st2:constructFn);
		}
		if { cls:isSpecializedGeneric } then {
			range fnStartIdx mod:functions:length() { (Int is sfi)
				mod:functions:get(index: sfi):isSpecializedGeneric: true;
			}
		}
		isUnmanagedClass: false;
	}

	## Emits only method-level generic instantiations (`m:isSpecializedGeneric`) for [cls]
	## into the main program shards, allowing [cls]'s non-generic methods to remain cached
	## in its program-independent library `.a` slice.
	Function is emitSpecializedMethodsForClass(ClassInfo is cls, Map of Boolean is seenFns){
		if { LibCachePolicy:isNoEmitBuiltin(cls: cls) } then { return; }
		local Boolean is hasSpecM: false;
		each cls:members { (Member is m0)
			if { !hasSpecM && m0:kind == MemberKind:METHOD && m0:isSpecializedGeneric } then {
				hasSpecM: true;
			}
		}
		if { !hasSpecM } then { return; }
		local Boolean is isSysCls: bindings:isSysinternal(cls: cls);
		isUnmanagedClass: isSysCls;
		local String is sname: irStructNameForClass(cls: cls);
		if { !isSysCls && mod:findStruct(name: sname):name == '' } then {
			isUnmanagedClass: false;
			return;
		}
		currentClass: sname;
		currentClassInfo: cls;
		currentSourceFile: cls:sourceFile;
		curClassTypeParams: Map();
		local Map of Int is mCounts: Map();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:isSpecializedGeneric } then {
				local Int is ovIdx: mCounts:get(key: m:name, default: 0);
				mCounts:set(key: m:name, value: ovIdx + 1);
				local String is fnName: if({ ovIdx > 0 }, { "{{sname}}_{{m:name}}_{{ovIdx + 1}}" }, { "{{sname}}_{{m:name}}" });
				if { !m:isScopeTemplate && !seenFns:has(key: fnName) } then {
					seenFns:set(key: fnName, value: true);
					local Int is mFnStart: mod:functions:length();
					buildMethod(cls: cls, m: m, fnName: fnName);
					range mFnStart mod:functions:length() { (Int is smi)
						mod:functions:get(index: smi):isSpecializedGeneric: true;
					}
				}
			}
		}
		isUnmanagedClass: false;
	}

	Function of Int is libTierForClass(ClassInfo is cls){
		return hLibCache:libTierForClass(cls: cls);
	}

	Function of String is classKeyName(ClassInfo is cls){
		return LibCachePolicy:classKeyName(cls: cls);
	}

	local Function of [ClassInfo] is rehydrateUncachedOmittedClasses(ProgramNode is program, [ClassInfo] is allClasses){
		local [String] is needPaths: [];
		local Map of Boolean is seenNeed: Map();
		each allClasses { (ClassInfo is cls)
			local Boolean is candOmitted: cls:bodiesOmitted && !cls:isSpecializedGeneric
				&& cls:sourceFile != '' && !seenNeed:has(key: cls:sourceFile) && !LibCachePolicy:isNoEmitBuiltin(cls: cls);
			if { candOmitted } then {
				local String is sName: LibCachePolicy:sliceNameForClass(cls: cls);
				if { hLibCache:libTierForClass(cls: cls) < 0 || !preloadedMetaBySlice:has(key: sName) } then {
					seenNeed:set(key: cls:sourceFile, value: true);
					needPaths:push(item: cls:sourceFile);
				}
			}
		}
		if { needPaths:length() == 0 } then { return allClasses; }
		onNeedReparseFiles(needPaths);
		local [ClassInfo] is freshFlat: [];
		each program:classes { (ClassInfo is pc)
			if { seenNeed:has(key: pc:sourceFile) && !pc:isSpecializedGeneric } then {
				collectAllClasses(cls: pc, out: freshFlat);
			}
		}
		local Map of ClassInfo is freshByKey: Map();
		each freshFlat { (ClassInfo is fc)
			freshByKey:set(key: "{{fc:sourceFile}}|{{fc:namespaceJoined()}}|{{fc:qualifiedName()}}", value: fc);
		}
		local [ClassInfo] is updated: [];
		each allClasses { (ClassInfo is oldC)
			local String is k: "{{oldC:sourceFile}}|{{oldC:namespaceJoined()}}|{{oldC:qualifiedName()}}";
			if { freshByKey:has(key: k) } then {
				updated:push(item: freshByKey:get(key: k, default: oldC));
			} else {
				updated:push(item: oldC);
			}
		}
		return updated;
	}

	## Returns the cached [LibMetaSummary] for a transitive `specDep` identified by
	## ([depName], [depKey]), checking [preloadedMetaBySlice] and [depMetaById] before
	## falling back to a single `.meta` disk read + header peek memoized in [depMetaById].
	Function of LibMetaSummary is loadSpecDepMeta(
		String is depName,
		String is depKey,
		String is irDir,
		IrBinaryCodec is bc
	){
		if { preloadedMetaBySlice:has(key: depName) && precomputedLibKeys:get(key: depName, default: '') == depKey } then {
			return preloadedMetaBySlice:get(key: depName, default: LibMetaSummary());
		}
		local String is depId: "{{depName}}_{{depKey}}";
		if { depMetaById:has(key: depId) } then {
			return depMetaById:get(key: depId, default: LibMetaSummary());
		}
		local LibMetaSummary is sum: ();
		local String is mPath: LibCachePolicy:metaPath(irDir: irDir, sliceName: depName, cacheKey: depKey);
		local String is raw: File:fileRead(path: mPath, default: '');
		if { raw != '' } then {
			local [String] is sDeps: [];
			local [String] is exts: [];
			local [String] is uws: [];
			local [String] is uwSums: [];
			local Int is nSh: bc:peekStdlibMetaHeader(
				data: raw, specDepsOut: sDeps, extCalleesOut: exts, unwindOut: uws, unwindSummariesOut: uwSums
			);
			if { nSh >= 1 } then {
				sum:shardCount: nSh;
				sum:metaRaw: raw;
				sum:specDeps: sDeps;
				sum:extCallees: exts;
				sum:unwindCallees: uws;
				sum:unwindSummaries: uwSums;
			}
		}
		depMetaById:set(key: depId, value: sum);
		return sum;
	}

	local Function is runGenericSpecializer(ProgramNode is program, [ClassInfo] is allClasses){
		local GenericSpecializer is specializer: ();
		if { useLibCache && libCacheCompilerId != '' } then {
			specializer:useLibCache: true;
			specializer:useIrSliceCache: useIrSliceCache;
			specializer:libCacheCompilerId: libCacheCompilerId;
			specializer:libCacheFlags: libCacheFlags;
			specializer:libTierPrefixes: libTierPrefixes;
			specializer:merkleHasher: merkleHasher;
			specializer:colSuffix: libColSuffix;
			specializer:precomputedLibKeys: precomputedLibKeys;
			specializer:preloadedMetaBySlice: preloadedMetaBySlice;
			specializer:depMetaById: depMetaById;
			specializer:onNeedReparseFiles: onNeedReparseFiles;
		}
		specializer:specialize(program: program, allClasses: allClasses);
		specBaseMap: specializer:specBaseMap;
		specClassArgsMap: specializer:specClassArgsMap;
		bareTemplateUsed: specializer:bareTemplateUsed;
	}

	Function of IrModule is buildProgram(ProgramNode is program, String is entryClass){
		if { callLowerers:length() == 0 } then {
			callLowerers: CallLowererRegistry():loadAll();
		}
		mod: IrModule();
		mod:entryFunction: entryClass;
		mod:isLibCacheBuild: useLibCache && libCacheCompilerId != '';

		sysinternalClasses: Map();
		local [ClassInfo] is allClasses: [];
		times program:classes:length() { (Int is pci)
			local ClassInfo is pc0: program:classes:get(index: pci);
			if { LibCachePolicy:isFloorStub(cls: pc0) } then {
				sysinternalClasses:set(key: pc0:name, value: pc0);
			}
			if { !isStdlibClass(cls: pc0) } then {
				collectAllClasses(cls: pc0, out: allClasses);
			}
		}
		hLibCache:initLibTiers();
		runGenericSpecializer(program: program, allClasses: allClasses);

		allClasses: filterEmittableClasses(allClasses: allClasses);
		if { useLibCache } then {
			allClasses: rehydrateUncachedOmittedClasses(program: program, allClasses: allClasses);
			allClasses: hLibCache:sortClassesByLibTier(allClasses: allClasses);
		}
		registerClassTablesAndVtables(allClasses: allClasses, rawClasses: program:classes);

		local Map of Boolean is seenStructs: Map();
		local Int is ci: 0;
		while { ci < allClasses:length() } {
			registerClassStruct(cls: allClasses:get(index: ci), seenStructs: seenStructs);
			ci++;
		}
		local Map of Boolean is seenItables: Map();
		ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is itCls: allClasses:get(index: ci);
			local IrStruct is itSt: mod:findStruct(name: irStructNameForClass(cls: itCls));
			if { itSt:name != '' && !seenItables:has(key: itSt:name) } then {
				seenItables:set(key: itSt:name, value: true);
				buildItables(st: itSt, cls: itCls, clsMap: clsMap);
			}
			ci++;
		}

		ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: irStructNameForClass(cls: cls);
			local Map of Boolean is hvis: Map();
			hvis:set(key: cls:qualifiedName(), value: true);
			inheritHeldFromAncestors(cls: cls, cur: cls, sname: sname, clsMap: clsMap, hvis: hvis);
			ci++;
		}

		computeCanUnwind(allClasses: allClasses);
		computeNonEscapingFnParams(allClasses: allClasses);
		local Map of Boolean is reachableClassMethods: computeReachableMethods(allClasses: allClasses, clsMap: clsMap, entryClass: entryClass);
		lastAllClasses: allClasses;
		lastReachableClassMethods: reachableClassMethods;
		mod:emitMethodMeta: entryClass == ''
			|| reachableClassMethods:has(key: 'Introspection:functions')
			|| reachableClassMethods:has(key: 'Introspection:hasMethod')
			|| reachableClassMethods:has(key: 'Introspection:invokeVoid');
		local Map of Boolean is seenFns: Map();
		cachedLibObjPaths: [];
		cachedIrSliceCount: 0;
		pendingLibSlices: [];
		pendingLibFnNames: Map();
		if { useLibCache } then {
			if { libCacheCompilerId != '' } then {
				ensureSpecUnionStruct();
				hCallLowerer:ensureBoundSelfHelpers();
			}
			hLibCache:emitClassesWithLibCache(
				allClasses: allClasses,
				rawClasses: program:classes,
				entryClass: entryClass,
				reachableClassMethods: reachableClassMethods,
				seenFns: seenFns
			);
		} else {
			ci: 0;
			while { ci < allClasses:length() } {
				emitClassMembersAndHelpers(
					cls: allClasses:get(index: ci),
					entryClass: entryClass,
					reachableClassMethods: reachableClassMethods,
					seenFns: seenFns
				);
				ci++;
			}
		}
		isUnmanagedClass: false;
		currentClass: '';
		currentClassInfo: ClassInfo(name: '', baseClass: '', members: []);
		currentMethod: '';
		currentSourceFile: '';
		currentLine: 0;
		currentCol: 1;

		local Map of Boolean is builtUv: Map();
		times pendingUnitVariants:length() { (Int is uvi)
			local String is uvs: pendingUnitVariants:get(index: uvi);
			if { !builtUv:has(key: uvs) } then {
				builtUv:set(key: uvs, value: true);
				buildUnitVariantSingleton(varStruct: uvs);
			}
		}

		nullUnemittedStructFns(seenFns: seenFns, reachableClassMethods: reachableClassMethods, entryClass: entryClass);

		buildHeldResolvers(seenFns: seenFns);
		buildRttiHelpers(allClasses: allClasses);
		if { entryClass != '' } then { buildMainEntry(entryClass: entryClass); }
		return mod;
	}

	## Lowers only `SysAbi` methods for [osName] into a standalone OS-shard [IrModule],
	## reusing the specialized classes, struct layouts, globals, and non-OS function
	## signatures already computed by `buildProgram` for [mainMod].
	Function of IrModule is buildOsShardModule(String is osName, IrModule is mainMod, String is entryClass){
		local IrModule is osMod: ();
		osMod:entryFunction: entryClass;
		osMod:splitOsShards: true;
		osMod:isOsShardOnly: true;

		each mainMod:structs { (IrStruct is st)
			osMod:addStruct(s: st);
		}
		times mainMod:globalNames:length() { (Int is gi)
			local String is gn: mainMod:globalNames:get(index: gi);
			local IrType is gt: mainMod:globalTypes:get(index: gi);
			local String is gInit: mainMod:globalInits:get(index: gi);
			if { mainMod:globalThreadLocal:get(index: gi, default: false) } then {
				osMod:addThreadLocalGlobal(name: gn, ty: gt, arrayLen: mainMod:globalArrayLen:get(index: gi, default: 0), initVal: gInit);
			} else {
				osMod:addGlobal(name: gn, ty: gt, initVal: gInit);
			}
		}
		each mainMod:functions { (IrFunction is fn)
			if { fn:sysAbiOs == '' } then {
				local IrFunction is stub: (name: fn:name, retType: fn:retType);
				stub:isExternal: true;
				stub:isVariadic: fn:isVariadic;
				stub:isCAbi: fn:isCAbi;
				stub:params: fn:params;
				osMod:addFunction(fn: stub);
			}
		}

		local IrModule is savedMod: mod;
		local String is savedTargetOs: targetOs;
		local Boolean is savedPreserve: preserveAllOsBodies;
		mod: osMod;
		targetOs: osName;
		preserveAllOsBodies: false;
		tmpCounter: 0;
		lblCounter: 0;
		anonCounter: 0;
		fnAnonCounters: Map();
		pendingUnitVariants: [];
		emittedMethodRefThunks: Map();
		hCallLowerer:resetSysAbiExterns();

		local Map of Boolean is seenFns: Map();
		each lastAllClasses { (ClassInfo is cls)
			if { cls:sysAbiTargetOs() != '' } then {
				emitSysAbiMethodsForClass(cls: cls, entryClass: entryClass, seenFns: seenFns);
			}
		}

		isUnmanagedClass: false;
		currentClass: '';
		currentClassInfo: ClassInfo(name: '', baseClass: '', members: []);
		currentMethod: '';
		currentSourceFile: '';
		currentLine: 0;
		currentCol: 1;
		mod: savedMod;
		targetOs: savedTargetOs;
		preserveAllOsBodies: savedPreserve;
		return osMod;
	}

	local Function is emitSysAbiMethodsForClass(ClassInfo is cls, String is entryClass, Map of Boolean is seenFns){
		if { LibCachePolicy:isNoEmitBuiltin(cls: cls) } then { return; }
		local Boolean is isSysCls: bindings:isSysinternal(cls: cls);
		isUnmanagedClass: isSysCls;
		local String is sname: irStructNameForClass(cls: cls);
		if { !isSysCls && mod:findStruct(name: sname):name == '' } then {
			isUnmanagedClass: false;
			return;
		}
		currentClass: sname;
		currentClassInfo: cls;
		currentSourceFile: cls:sourceFile;
		curClassTypeParams: Map();
		times cls:typeParams:length() { (Int is tpi)
			curClassTypeParams:set(key: cls:typeParams:get(index: tpi), value: true);
		}
		local Map of Int is mCounts2: Map();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				local Int is ovIdx: mCounts2:get(key: m:name, default: 0);
				mCounts2:set(key: m:name, value: ovIdx + 1);
				local String is fnName: if({ ovIdx > 0 }, { "{{sname}}_{{m:name}}_{{ovIdx + 1}}" }, { "{{sname}}_{{m:name}}" });
				local Boolean is isKeepMethod: entryClass == '' || isSysCls
					|| lastReachableClassMethods:has(key: "{{sname}}:{{m:name}}");
				local Boolean is skipSysAbiDecl: cls:isSysAbi() && m:hasModifier(kw: Keyword:HELD)
					&& (m:isAbstract || (cls:sysAbiTargetOs() != '' && cls:sysAbiTargetOs() != effectiveTargetOs()));
				local Boolean is hasBodyOrOmitted: !isSysCls || m:body:length() > 0 || (cls:bodiesOmitted && !m:isAbstract);
				if { !m:isScopeTemplate && !skipSysAbiDecl && isKeepMethod && hasBodyOrOmitted && !seenFns:has(key: fnName) } then {
					seenFns:set(key: fnName, value: true);
					buildMethod(cls: cls, m: m, fnName: fnName);
				}
			}
		}
		isUnmanagedClass: false;
	}

	local Function is nullUnemittedStructFns(Map of Boolean is seenFns, Map of Boolean is reachableClassMethods, String is entryClass){
		local Boolean is pruneCached: useLibCache && entryClass != '' && !clsMap:has(key: 'Reflect') && !clsMap:has(key: 'Introspection');
		local Map of Boolean is liveStructNames: Map();
		if { pruneCached } then {
			each reachableClassMethods:keys() { (String is rcmKey)
				local Int is rColon: rcmKey:indexOf(search: ':', default: -1);
				if { rColon > 0 } then {
					liveStructNames:set(key: rcmKey:substring(start: 0, end: rColon), value: true);
				}
			}
		}
		local Int is rsti: 0;
		while { rsti < mod:structs:length() } {
			local IrStruct is rstM: mod:structs:get(index: rsti);
			local Boolean is deadStruct: pruneCached && !liveStructNames:has(key: rstM:name);
			local Int is rmi: 0;
			while { rmi < rstM:metaMethodFns:length() } {
				local String is rfn: rstM:metaMethodFns:get(index: rmi);
				local Boolean is pruneMeta: pruneCached && rmi < rstM:metaMethodNames:length()
					&& !reachableClassMethods:has(key: "{{rstM:name}}:{{rstM:metaMethodNames:get(index: rmi)}}");
				if { rfn != 'null' && (!seenFns:has(key: rfn) || pruneMeta || deadStruct) } then {
					rstM:metaMethodFns:set(index: rmi, item: 'null');
				}
				rmi++;
			}
			local Int is rvi: 0;
			while { rvi < rstM:vtableFns:length() } {
				local String is vfn: rstM:vtableFns:get(index: rvi);
				if { vfn != 'null' && (!seenFns:has(key: vfn) || deadStruct) } then {
					rstM:vtableFns:set(index: rvi, item: 'null');
				}
				rvi++;
			}
			local Int is rii: 0;
			while { rii < rstM:itableFns:length() } {
				local [String] is itRow: rstM:itableFns:get(index: rii);
				local Int is rji: 0;
				while { rji < itRow:length() } {
					local String is ifn: itRow:get(index: rji);
					if { ifn != 'null' && !ifn:startsWith(prefix: '__field__:') && (!seenFns:has(key: ifn) || deadStruct) } then {
						itRow:set(index: rji, item: 'null');
					}
					rji++;
				}
				rii++;
			}
			local Int is rhi: 0;
			while { rhi < rstM:heldGetters:length() } {
				local String is hfn: rstM:heldGetters:get(index: rhi);
				if { hfn != 'null' && (!seenFns:has(key: hfn) || deadStruct) } then {
					rstM:heldGetters:set(index: rhi, item: 'null');
				}
				rhi++;
			}
			if { rstM:constructFn != 'null' && (!seenFns:has(key: rstM:constructFn) || deadStruct) } then { rstM:constructFn: 'null'; }
			if { rstM:destroyFn != 'null' && (!seenFns:has(key: rstM:destroyFn) || deadStruct) } then { rstM:destroyFn: 'null'; }
			if { rstM:visitFn != 'null' && (!seenFns:has(key: rstM:visitFn) || deadStruct) } then { rstM:visitFn: 'null'; }
			rsti++;
		}
	}

	Function is emitPoolEnter(){
		if { isUnmanagedClass || curFn:isCAbi } then {
			curPoolMark: '';
			return;
		}
		local String is mark: :nextTmp();
		:emit(inst: IrInst:IrCall(dst: mark, hasDst: true, retType: IrType:I64, callee: 'spec_pool_frame', argTypes: [], args: []));
		curPoolMark: mark;
	}

	Function is emitPoolExit(){
		if { curPoolMark != '' } then {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_pool_release_to', argTypes: [IrType:I64], args: [curPoolMark]));
		}
	}

	Function is emitClaimPool(String is val){
		if { !curFn:isCAbi && !isUnmanagedClass && val != '' && val != 'null' } then {
			:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Ptr, callee: 'spec_claim_pool', argTypes: [IrType:Ptr], args: [val]));
		}
	}

	## Frame prologue for defer-ful frames: scan the body for Defer facility
	## usage and, if found, open this frame's cleanup barrier. Defer-less
	## frames (and the Defer classes' own frames) emit nothing.
	Function is emitDeferFrameEnter([Statement] is bodyStmts){
		curFnUsesDefer: false;
		curFnDeferExitRan: false;
		if { curFn:isCAbi || :frameDeferExcluded() } then { return; }
		if { !:bodyUsesDeferInStmts(stmts: bodyStmts) } then { return; }
		curFnUsesDefer: true;
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Cleanup_frameEnter', argTypes: [IrType:Ptr], args: ['null']));
	}

	## Runs this frame's deferred cleanups down to its barrier. Called once
	## per exit path: on the unwind path it runs BEFORE the handler walk and
	## sets curFnDeferExitRan so the later teardown emission skips it.
	Function is emitDeferFrameExit(){
		if { !curFnUsesDefer || curFnDeferExitRan } then { return; }
		:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Cleanup_frameExit', argTypes: [IrType:Ptr], args: ['null']));
	}

	Function of String is destroyFnFor(String is structName){
		local IrStruct is st: mod:findStruct(name: structName);
		if { st:name != '' && st:destroyFn != 'null' } then {
			return '@' . st:destroyFn;
		}
		return 'null';
	}

	## True when [sub] equals [base] or inherits from [base] in [clsMap].
	Function of Boolean is isSubtypeByName(String is sub, String is base){
		if { sub == '' || base == '' } then { return false; }
		if { sub == base } then { return true; }
		if { !clsMap:has(key: sub) } then { return false; }
		local [String] is queue: [sub];
		local Map of Boolean is seen: Map();
		seen:set(key: sub, value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is cur: queue:get(index: qi);
			qi++;
			local ClassInfo is c: clsMap:get(key: cur, default: ClassInfo(name: '', baseClass: '', members: []));
			each c:baseClasses { (String is bc)
				if { bc == base } then { return true; }
				if { !seen:has(key: bc) && clsMap:has(key: bc) } then {
					seen:set(key: bc, value: true);
					queue:push(item: bc);
				}
			}
		}
		return false;
	}

	## True when [st] (or an ancestor) declares a `castable` map entry targeting [targetName].
	Function of Boolean is hasCastableEntry(SemType is st, String is targetName){
		local SemType is u: st:unwrapReadOnly();
		if { u:isEmpty() || u:isAny() || u:isPrimitive() } then { return false; }
		local String is bn: u:baseName();
		local String is startKey: if({ clsMap:has(key: bn) }, { bn }, { u:rootName() });
		if { !clsMap:has(key: startKey) } then { return false; }
		local [String] is queue: [startKey];
		local Map of Boolean is seen: Map();
		seen:set(key: startKey, value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is cur: queue:get(index: qi);
			qi++;
			local ClassInfo is c: clsMap:get(key: cur, default: ClassInfo(name: '', baseClass: '', members: []));
			each c:members { (Member is m)
				if { m:kind == MemberKind:FIELD && m:name == 'castable' && m:hasInit } then {
					local Boolean is hit: match(on: m:initExpr, when: [
						Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is _vs){
							local Boolean is f: false;
							each ks { (Expression is ke)
								match ke when [
									Expression:Ident: local Function(String is id){
										if { id == targetName } then { f: true; }
									}
								] default {}
							}
							return f;
						},
						else: { false }
					]);
					if { hit } then { return true; }
				}
			}
			each c:baseClasses { (String is bc)
				if { !seen:has(key: bc) && clsMap:has(key: bc) } then {
					seen:set(key: bc, value: true);
					queue:push(item: bc);
				}
			}
		}
		return false;
	}

	## True when [st] is a class implementing the structural core contract [ifaceName]
	## (e.g. `Equatable`, `Comparable`, `Stringable`), matching generic specializations too.
	Function of Boolean is implementsCoreInterface(SemType is st, String is ifaceName){
		local SemType is u: st:unwrapReadOnly();
		if { u:isEmpty() || u:isAny() || u:isPrimitive() } then { return false; }
		local String is bn: u:baseName();
		if { bn == '' } then { return false; }
		if { bn == ifaceName } then { return true; }
		local String is startKey: if({ clsMap:has(key: bn) }, { bn }, { u:rootName() });
		if { !clsMap:has(key: startKey) } then { return false; }
		local [String] is queue: [startKey];
		local Map of Boolean is seen: Map();
		seen:set(key: startKey, value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is cur: queue:get(index: qi);
			qi++;
			local ClassInfo is c: clsMap:get(key: cur, default: ClassInfo(name: '', baseClass: '', members: []));
			each c:baseClasses { (String is bc)
				local String is bcRoot: if({ bc:contains(needle: '__') }, {
					bc:substring(start: 0, end: bc:indexOf(search: '__', default: bc:length()))
				}, { bc });
				if { bc == ifaceName || bcRoot == ifaceName } then { return true; }
				if { !seen:has(key: bc) && clsMap:has(key: bc) } then {
					seen:set(key: bc, value: true);
					queue:push(item: bc);
				}
			}
		}
		return false;
	}

	## Resolves the concrete defining IR function symbol for [methodName] on [st] when [st]
	## implements [ifaceName], or returns `''` if [st] does not implement [ifaceName].
	Function of String is resolveCoreContractCallee(SemType is st, String is ifaceName, String is methodName){
		if { !implementsCoreInterface(st: st, ifaceName: ifaceName) } then { return ''; }
		local SemType is u: st:unwrapReadOnly();
		local String is bn: u:baseName();
		local String is curKey: if({ clsMap:has(key: bn) }, { bn }, { u:rootName() });
		local [String] is queue: [curKey];
		local Map of Boolean is seen: Map();
		seen:set(key: curKey, value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is cur: queue:get(index: qi);
			qi++;
			local ClassInfo is c: clsMap:get(key: cur, default: ClassInfo(name: '', baseClass: '', members: []));
			local Int is ovIdx: 0;
			each c:members { (Member is m)
				if { m:kind == MemberKind:METHOD && m:name == methodName && !m:isAbstract } then {
					if { m:params:length() == 1 } then {
						local String is ovSuf: if({ ovIdx > 0 }, { "_{{(ovIdx + 1)}}" }, { '' });
						return "{{irStructNameForClass(cls: c)}}_{{methodName}}{{ovSuf}}";
					}
					ovIdx++;
				}
			}
			each c:baseClasses { (String is bc)
				if { !seen:has(key: bc) && clsMap:has(key: bc) } then {
					seen:set(key: bc, value: true);
					queue:push(item: bc);
				}
			}
		}
		return '';
	}

	## Emits a null-safe structural equality check dispatching [callee] (`equals(self, other)`).
	Function of String is emitEquatableCompare(String is callee, String is l, String is r, String is dst, Boolean is invert){
		local String is resSlot: nextTmp();
		emit(inst: IrInst:Alloca(slot: resSlot, ty: IrType:I1));
		local String is samePtr: nextTmp();
		emit(inst: IrInst:Cmp(dst: samePtr, op: '==', lhs: l, rhs: r, ty: IrType:Ptr));
		local String is sameLbl: nextLabel(prefix: 'eq_same');
		local String is chkNullLbl: nextLabel(prefix: 'eq_null');
		local String is callLbl: nextLabel(prefix: 'eq_call');
		local String is doneLbl: nextLabel(prefix: 'eq_done');
		local IrBlock is sameBlk: curFn:addBlock(label: sameLbl);
		local IrBlock is chkNullBlk: curFn:addBlock(label: chkNullLbl);
		local IrBlock is callBlk: curFn:addBlock(label: callLbl);
		local IrBlock is doneBlk: curFn:addBlock(label: doneLbl);
		terminate(inst: IrInst:CondBr(cond: samePtr, thenLabel: sameLbl, elseLabel: chkNullLbl));

		switchBlock(blk: sameBlk);
		local String is tSame: nextTmp();
		emit(inst: IrInst:ConstBool(dst: tSame, value: true));
		emit(inst: IrInst:Store(slot: resSlot, val: tSame, ty: IrType:I1));
		terminate(inst: IrInst:Br(target: doneLbl));

		switchBlock(blk: chkNullBlk);
		local String is lNn: nextTmp();
		emit(inst: IrInst:Cmp(dst: lNn, op: '!=', lhs: l, rhs: 'null', ty: IrType:Ptr));
		local String is rNn: nextTmp();
		emit(inst: IrInst:Cmp(dst: rNn, op: '!=', lhs: r, rhs: 'null', ty: IrType:Ptr));
		local String is bothNn: nextTmp();
		emit(inst: IrInst:BinOp(dst: bothNn, op: '&', lhs: lNn, rhs: rNn, ty: IrType:I1));
		local String is fNull: nextTmp();
		emit(inst: IrInst:ConstBool(dst: fNull, value: false));
		emit(inst: IrInst:Store(slot: resSlot, val: fNull, ty: IrType:I1));
		terminate(inst: IrInst:CondBr(cond: bothNn, thenLabel: callLbl, elseLabel: doneLbl));

		switchBlock(blk: callBlk);
		local String is eqRes: nextTmp();
		emit(inst: IrInst:IrCall(
			dst: eqRes, hasDst: true, retType: IrType:I1,
			callee: callee, argTypes: [IrType:Ptr, IrType:Ptr], args: [l, r]
		));
		emit(inst: IrInst:Store(slot: resSlot, val: eqRes, ty: IrType:I1));
		terminate(inst: IrInst:Br(target: doneLbl));

		switchBlock(blk: doneBlk);
		local String is outVal: nextTmp();
		emit(inst: IrInst:Load(dst: outVal, slot: resSlot, ty: IrType:I1));
		if { invert } then {
			emit(inst: IrInst:UnaryOp(dst: dst, op: '!', operand: outVal, ty: IrType:I1));
			return dst;
		}
		return outVal;
	}

	## True when [structName] corresponds to a plugin-declared value type.
	Function of Boolean is isFormStruct(String is structName){
		if { structName == '' } then { return false; }
		if { clsMap:has(key: structName) } then {
			return clsMap:get(key: structName, default: ClassInfo(name: '', baseClass: '', members: [])):isValueType;
		}
		if { structToQName:has(key: structName) } then {
			local String is qn: structToQName:get(key: structName, default: '');
			if { clsMap:has(key: qn) } then {
				return clsMap:get(key: qn, default: ClassInfo(name: '', baseClass: '', members: [])):isValueType;
			}
		}
		return false;
	}

	## Emits a null-safe value-copy clone of Form instance [src] of struct [sname],
	## copying all payload fields (`fi >= 2`) and retaining nested ARC Form fields so
	## value assignments never alias the source and never double-free under ARC.
	Function of String is emitCloneFormValue(String is src, String is sname){
		if { src == '' || src == 'null' } then { return src; }
		local IrStruct is st: mod:findStruct(name: sname);
		if { st:name == '' } then { return src; }
		local String is resSlot: nextTmp();
		emit(inst: IrInst:Alloca(slot: resSlot, ty: IrType:Ptr));
		emit(inst: IrInst:Store(slot: resSlot, val: 'null', ty: IrType:Ptr));
		local String is isNonNull: nextTmp();
		emit(inst: IrInst:Cmp(dst: isNonNull, op: '!=', lhs: src, rhs: 'null', ty: IrType:Ptr));
		local String is copyLbl: nextLabel(prefix: 'form_clone');
		local String is doneLbl: nextLabel(prefix: 'form_clone_done');
		local IrBlock is copyBlk: curFn:addBlock(label: copyLbl);
		local IrBlock is doneBlk: curFn:addBlock(label: doneLbl);
		terminate(inst: IrInst:CondBr(cond: isNonNull, thenLabel: copyLbl, elseLabel: doneLbl));
		switchBlock(blk: copyBlk);
		local String is dst: nextTmp();
		emit(inst: IrInst:AllocObj(dst: dst, structName: sname, destroyFn: destroyFnFor(structName: sname)));
		range 2 st:fieldTypes:length() { (Int is fi)
			local IrType is fty: st:fieldTypes:get(index: fi);
			local String is srcPtr: nextTmp();
			emit(inst: IrInst:FieldPtr(dst: srcPtr, objPtr: src, structName: sname, fieldIndex: fi));
			local String is fval: nextTmp();
			emit(inst: IrInst:Load(dst: fval, slot: srcPtr, ty: fty));
			local String is fnm: st:fieldNames:get(index: fi);
			local String is fKey: "{{sname}}:{{fnm}}";
			if { fty == IrType:Ptr && fieldSemTypes:has(key: fKey) } then {
				local SemType is fSem: fieldSemTypes:get(key: fKey, default: SemTypes:EMPTY);
				local String is fStruct: cStructName(qname: fSem:baseName());
				if { isFormStruct(structName: fStruct) } then {
					fval: emitCloneFormValue(src: fval, sname: fStruct);
				}
			}
			if { st:fieldIsArc:get(index: fi) && fval != '' && fval != 'null' } then {
				emit(inst: IrInst:Retain(val: fval));
			}
			local String is dstPtr: nextTmp();
			emit(inst: IrInst:FieldPtr(dst: dstPtr, objPtr: dst, structName: sname, fieldIndex: fi));
			emit(inst: IrInst:Store(slot: dstPtr, val: fval, ty: fty));
		}
		emitClaimPool(val: dst);
		emit(inst: IrInst:Store(slot: resSlot, val: dst, ty: IrType:Ptr));
		terminate(inst: IrInst:Br(target: doneLbl));
		switchBlock(blk: doneBlk);
		local String is out: nextTmp();
		emit(inst: IrInst:Load(dst: out, slot: resSlot, ty: IrType:Ptr));
		return out;
	}

	Function of Type is methodReturnTypeNode(Type is mt){
		if { mt:name == 'Function' } then {
			if { mt:params:length() > 0 } then {
				return mt:params:get(index: 0);
			}
			return Type(name: 'Void');
		}
		return mt;
	}

	Function of String is methodReturnSpecType(Type is mt){
		return :methodReturnTypeNode(mt: mt):name;
	}

	Function of IrType is methodReturnType(Type is mt){
		if { mt:name == 'Function' } then {
			if { mt:params:length() > 0 } then {
				local Type is rt: mt:params:get(index: 0);
				return :irTypeForNode(t: rt);
			}
			return IrType:Void;
		}
		return :irTypeForNode(t: mt);
	}

	local Function of Boolean is isExprArcManaged(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is _a){
				res: :isExprArcManaged(expr: inner);
			},
			else: {
				res: :isArcTypeSem(st: expr:getSemType());
			}
		]
		return res;
	}

	Function of Boolean is emitStoreAnyFieldArc(
		String is objPtr, String is sname, IrStruct is st, String is fieldName, String is fPtr, String is newVal, IrType is fty, Expression is valExpr
	){
		local Int is arcIdx: st:fieldIndex(name: '_arc_' . fieldName);
		if { arcIdx < 0 } then { return false; }
		local Boolean is newIsArc: :isExprArcManaged(expr: valExpr) && newVal != '' && newVal != 'null';
		if { newIsArc } then {
			:emit(inst: IrInst:Retain(val: newVal));
		}
		local String is tagPtr: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: tagPtr, objPtr: objPtr, structName: sname, fieldIndex: arcIdx));
		local String is oldTag: :nextTmp();
		:emit(inst: IrInst:Load(dst: oldTag, slot: tagPtr, ty: IrType:I1));
		local String is oldVal: :nextTmp();
		:emit(inst: IrInst:Load(dst: oldVal, slot: fPtr, ty: IrType:Ptr));
		:emit(inst: IrInst:Store(slot: fPtr, val: newVal, ty: fty));
		local String is tagConst: :nextTmp();
		:emit(inst: IrInst:ConstBool(dst: tagConst, value: newIsArc));
		:emit(inst: IrInst:Store(slot: tagPtr, val: tagConst, ty: IrType:I1));
		local String is relLbl: :nextLabel(prefix: 'any_old_rel');
		local String is doneLbl: :nextLabel(prefix: 'any_old_done');
		:terminate(inst: IrInst:CondBr(cond: oldTag, thenLabel: relLbl, elseLabel: doneLbl));
		local IrBlock is relBlk: curFn:addBlock(label: relLbl);
		:switchBlock(blk: relBlk);
		if { curPoolMark != '' } then {
			:emitClaimPool(val: oldVal);
		} else {
			:emit(inst: IrInst:Release(val: oldVal));
		}
		:terminate(inst: IrInst:Br(target: doneLbl));
		local IrBlock is doneBlk: curFn:addBlock(label: doneLbl);
		:switchBlock(blk: doneBlk);
		return true;
	}

	Function of String is emitLoadField(String is objPtr, String is sname, IrStruct is st, Int is fidx, String is fieldName){
		local IrType is fty: st:fieldTypes:get(index: fidx);
		local Int is stateIdx: st:fieldIndex(name: '_lazy_state_' . fieldName);
		if { stateIdx >= 0 && lazyFields:has(key: "{{sname}}:{{fieldName}}") } then {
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
		}
		if { st:isInterface && fidx >= 2 } then {
			local Int is baseVtLen: if({ st:vtableFns:length() >= 3 }, { st:vtableFns:length() }, { 3 });
			local Int is slotIdx: baseVtLen + (fidx - 2);
			local String is vtPtrAddr: :nextTmp();
			:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: objPtr, structName: sname, fieldIndex: 1));
			local String is vtRaw: :nextTmp();
			:emit(inst: IrInst:Load(dst: vtRaw, slot: vtPtrAddr, ty: IrType:Ptr));
			local String is tagPtr: :nextTmp();
			:emit(inst: IrInst:GlobalAddr(dst: tagPtr, globalName: ".typename.{{sname}}"));
			local String is tblPtr: :nextTmp();
			:emit(inst: IrInst:IrCall(
				dst: tblPtr, hasDst: true, retType: IrType:Ptr,
				callee: '__spec_vtable_for', argTypes: [IrType:Ptr, IrType:Ptr], args: [vtRaw, tagPtr]
			));
			local String is slotAddr: :nextTmp();
			:emit(inst: IrInst:PtrElem(dst: slotAddr, basePtr: tblPtr, index: slotIdx));
			local String is rawOffPtr: :nextTmp();
			:emit(inst: IrInst:Load(dst: rawOffPtr, slot: slotAddr, ty: IrType:Ptr));
			local String is offI64: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: offI64, val: rawOffPtr, fromType: IrType:Ptr, toType: IrType:I64));
			local String is baseI64: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: baseI64, val: objPtr, fromType: IrType:Ptr, toType: IrType:I64));
			local String is fldAddrI64: :nextTmp();
			:emit(inst: IrInst:BinOp(dst: fldAddrI64, op: '+', lhs: baseI64, rhs: offI64, ty: IrType:I64));
			local String is fldPtr: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: fldPtr, val: fldAddrI64, fromType: IrType:I64, toType: IrType:Ptr));
			local String is idst: :nextTmp();
			:emit(inst: IrInst:Load(dst: idst, slot: fldPtr, ty: fty));
			return idst;
		}
		local String is ptr: :nextTmp();
		local String is dst: :nextTmp();
		:emit(inst: IrInst:FieldPtr(dst: ptr, objPtr: objPtr, structName: sname, fieldIndex: fidx));
		:emit(inst: IrInst:Load(dst: dst, slot: ptr, ty: fty));
		return dst;
	}

	Function of String is emitLoadLocal(String is name, IrType is ty){
		if { lazyLocalStateSlots:has(key: name) } then {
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
			local SemType is locSem: localSemTypes:get(key: name, default: SemTypes:EMPTY):unwrapReadOnly();
			local [String] is savedMap: :pushMapHintsFromSem(st: locSem);
			local String is initVal: :lowerLazyBodyVal(blkExpr: lazyExpr, expectedTy: ty);
			:restoreMapHints(saved: savedMap);
			if { initVal == '' } then {
				if { ty == IrType:Ptr } then {
					addError(msg: "Lazy local initializer for '{{name}}' lowered to empty value.");
				}
				initVal: :emitDefaultVal(ty: ty);
			}
			:emitStoreLocal(name: name, val: initVal, ty: ty, isArc: isArc);
			:emit(inst: IrInst:Store(slot: stateSlot, val: twoV, ty: IrType:I64));
			lazyLocalStateSlots:set(key: name, value: stateSlot);
			:terminate(inst: IrInst:Br(target: doneLbl));

			local IrBlock is doneBlk: curFn:addBlock(label: doneLbl);
			:switchBlock(blk: doneBlk);
		}
		local String is slot: localSlots:get(key: name, default: '');
		if { boxedLocals:has(key: name) } then {
			local String is boxPtr: :nextTmp();
			:emit(inst: IrInst:Load(dst: boxPtr, slot: slot, ty: IrType:Ptr));
			local String is raw: :nextTmp();
			:emit(inst: IrInst:IrCall(dst: raw, hasDst: true, retType: IrType:Ptr, callee: 'spec_rt_box_get', argTypes: [IrType:Ptr], args: [boxPtr]));
			if { ty == IrType:Ptr } then { return raw; }
			local String is dst: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: dst, val: raw, fromType: IrType:Ptr, toType: ty));
			return dst;
		}
		local String is dst: :nextTmp();
		:emit(inst: IrInst:Load(dst: dst, slot: slot, ty: ty));
		return dst;
	}

	Function is emitStoreLocal(String is name, String is val, IrType is ty, Boolean is isArc){
		if { lazyLocalStateSlots:has(key: name) } then {
			local String is stSlot: lazyLocalStateSlots:get(key: name, default: '');
			local String is twoV: :nextTmp();
			:emit(inst: IrInst:ConstInt(dst: twoV, value: 2));
			:emit(inst: IrInst:Store(slot: stSlot, val: twoV, ty: IrType:I64));
		}
		local String is slot: localSlots:get(key: name, default: '');
		if { boxedLocals:has(key: name) } then {
			local String is boxPtr: :nextTmp();
			:emit(inst: IrInst:Load(dst: boxPtr, slot: slot, ty: IrType:Ptr));
			local String is vPtr: val;
			if { ty != IrType:Ptr } then {
				vPtr: :nextTmp();
				:emit(inst: IrInst:IrCast(dst: vPtr, val: val, fromType: ty, toType: IrType:Ptr));
			}
			emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_box_set',
				argTypes: [IrType:Ptr, IrType:Ptr], args: [boxPtr, vPtr]
			));
			return;
		}
		if { isArc && ty == IrType:Ptr && curPoolMark != '' && val != '' && val != 'null' } then {
			:emit(inst: IrInst:Retain(val: val));
			:emitClaimPool(val: val);
		}
		:emit(inst: IrInst:Store(slot: slot, val: val, ty: ty));
	}

	Function of String is emitNewBox(String is initVal, IrType is ty, Boolean is isArc){
		if { isArc && initVal != '' && initVal != 'null' } then {
			:emit(inst: IrInst:Retain(val: initVal));
		}
		local String is valI64: initVal;
		if { ty == IrType:F64 } then {
			local String is pTmp: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: pTmp, val: initVal, fromType: IrType:F64, toType: IrType:Ptr));
			valI64: :nextTmp();
			:emit(inst: IrInst:IrCast(dst: valI64, val: pTmp, fromType: IrType:Ptr, toType: IrType:I64));
		} else {
			if { ty != IrType:I64 } then {
				valI64: :nextTmp();
				:emit(inst: IrInst:IrCast(dst: valI64, val: initVal, fromType: ty, toType: IrType:I64));
			}
		}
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
		if { ty == IrType:I64 } then {
			:emit(inst: IrInst:ConstInt(dst: tmp, value: 0));
			return tmp;
		}
		if { ty == IrType:I8 || ty == IrType:I16 || ty == IrType:I32 || ty == IrType:I128 } then {
			:emit(inst: IrInst:ConstIntTy(dst: tmp, value: 0, ty: ty));
			return tmp;
		}
		if { ty == IrType:F64 } then {
			:emit(inst: IrInst:ConstFloat(dst: tmp, text: '0.0'));
			return tmp;
		}
		if { ty == IrType:F32 } then {
			:emit(inst: IrInst:ConstFloat32(dst: tmp, text: '0.0'));
			return tmp;
		}
		if { ty == IrType:I1 } then {
			:emit(inst: IrInst:ConstBool(dst: tmp, value: false));
			return tmp;
		}
		return 'null';
	}

	Function of Boolean is isStdlibClass(ClassInfo is cls){
		return IrReachabilityAnalyzer(b: :):isStdlibClass(cls: cls);
	}

	Function of String is resolveCollidingInScope(ClassInfo is scopeCls, String is bareName, Boolean is excludeSelf: false){
		return IrReachabilityAnalyzer(b: :):resolveCollidingInScope(scopeCls: scopeCls, bareName: bareName, excludeSelf: excludeSelf);
	}

	Function of ClassInfo is resolveBaseClass(ClassInfo is cls, String is bname, Map of ClassInfo is clsMap){
		return IrReachabilityAnalyzer(b: :):resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
	}

	Function is addInheritedFields(IrStruct is st, ClassInfo is cls, Map of ClassInfo is clsMap, Map of Boolean is seenFields){
		IrReachabilityAnalyzer(b: :):addInheritedFields(st: st, cls: cls, clsMap: clsMap, seenFields: seenFields);
	}

	Function is buildVtable(IrStruct is st, ClassInfo is cls, Map of ClassInfo is clsMap){
		IrReachabilityAnalyzer(b: :):buildVtable(st: st, cls: cls, clsMap: clsMap);
	}

	Function is buildItables(IrStruct is st, ClassInfo is cls, Map of ClassInfo is clsMap){
		IrReachabilityAnalyzer(b: :):buildItables(st: st, cls: cls, clsMap: clsMap);
	}

	Function of Map of Boolean is computeReachableMethods([ClassInfo] is allClasses, Map of ClassInfo is clsMap, String is entryClass){
		return IrReachabilityAnalyzer(b: :):computeReachableMethods(allClasses: allClasses, clsMap: clsMap, entryClass: entryClass);
	}

	Function is collectAllClasses(ClassInfo is cls, [ClassInfo] is out){
		IrReachabilityAnalyzer(b: :):collectAllClasses(cls: cls, out: out);
	}

	Function is scanBareTemplateUse([ClassInfo] is classes){
		IrReachabilityAnalyzer(b: :):scanBareTemplateUse(classes: classes);
	}

	Function is inheritHeldFromAncestors(
		ClassInfo is cls, ClassInfo is cur, String is sname, Map of ClassInfo is clsMap, Map of Boolean is hvis
	){
		hClassHelper:inheritHeldFromAncestors(cls: cls, cur: cur, sname: sname, clsMap: clsMap, hvis: hvis);
	}

	Function is collectDestroyChain(ClassInfo is cls, Map of ClassInfo is clsMap, Map of Boolean is visited, Array of String is outFns){
		hClassHelper:collectDestroyChain(cls: cls, clsMap: clsMap, visited: visited, outFns: outFns);
	}

	Function is buildDestroyHelper(IrStruct is st, ClassInfo is cls, String is sname, String is destroyFn){
		hClassHelper:buildDestroyHelper(st: st, cls: cls, sname: sname, destroyFn: destroyFn);
	}

	Function is collectVisitChain(ClassInfo is cls, Map of ClassInfo is clsMap, Map of Boolean is visited, Array of String is outFns){
		hClassHelper:collectVisitChain(cls: cls, clsMap: clsMap, visited: visited, outFns: outFns);
	}

	Function is buildVisitHelper(IrStruct is st, ClassInfo is cls, String is sname, String is visitFn){
		hClassHelper:buildVisitHelper(st: st, cls: cls, sname: sname, visitFn: visitFn);
	}

	Function is buildSpecErrorHandlerDispatcher(ClassInfo is cls, String is sname){
		hClassHelper:buildSpecErrorHandlerDispatcher(cls: cls, sname: sname);
	}

	Function is buildMainEntry(String is entryClass){
		hClassHelper:buildMainEntry(entryClass: entryClass);
	}

	Function is collectAncestors(ClassInfo is cls, Map of Boolean is seen, Array of String is out){
		hClassHelper:collectAncestors(cls: cls, seen: seen, out: out);
	}

	Function is buildRttiHelpers([ClassInfo] is allClasses){
		hClassHelper:buildRttiHelpers(allClasses: allClasses);
	}

	Function is emitFieldDefaults(ClassInfo is cls, Map of Boolean is seen){
		hClassHelper:emitFieldDefaults(cls: cls, seen: seen);
	}

	Function is registerClassMetaAndHeld(IrStruct is st, ClassInfo is cls, String is sname){
		hClassHelper:registerClassMetaAndHeld(st: st, cls: cls, sname: sname);
	}

	Function is buildConstructHelper(ClassInfo is cls, String is sname, String is ctorFn){
		hClassHelper:buildConstructHelper(cls: cls, sname: sname, ctorFn: ctorFn);
	}

	Function is buildDefaultInit(ClassInfo is cls, String is sname, String is initFn){
		hClassHelper:buildDefaultInit(cls: cls, sname: sname, initFn: initFn);
	}

	Function is buildUnitVariantSingleton(String is varStruct){
		hClassHelper:buildUnitVariantSingleton(varStruct: varStruct);
	}

	Function is buildHeldEnsure(String is sname, Member is m){
		hHeldLazy:buildHeldEnsure(sname: sname, m: m);
	}

	Function is buildLazyFieldEnsure(ClassInfo is cls, String is sname, Member is m){
		hHeldLazy:buildLazyFieldEnsure(cls: cls, sname: sname, m: m);
	}

	Function of String is findParentMethodImpl(String is clsName, String is methodName, String is suffix){
		return hHeldLazy:findParentMethodImpl(clsName: clsName, methodName: methodName, suffix: suffix);
	}

	Function of String is findHeldResolver(String is clsName){
		return hHeldLazy:findHeldResolver(clsName: clsName);
	}

	Function is buildHeldResolvers(Map of Boolean is seenFns){
		hHeldLazy:buildHeldResolvers(seenFns: seenFns);
	}

	Function of Boolean is isLazyCallExpr(Expression is expr){
		return hHeldLazy:isLazyCallExpr(expr: expr);
	}

	Function of Expression is getLazyBodyExpr(Expression is expr){
		return hHeldLazy:getLazyBodyExpr(expr: expr);
	}

	Function of String is lowerLazyBodyVal(Expression is blkExpr, IrType is expectedTy){
		return hHeldLazy:lowerLazyBodyVal(blkExpr: blkExpr, expectedTy: expectedTy);
	}

	Function is emitMarkLazyFieldDone(String is objPtr, String is sname, IrStruct is st, String is fieldName){
		hHeldLazy:emitMarkLazyFieldDone(objPtr: objPtr, sname: sname, st: st, fieldName: fieldName);
	}

	Function of Boolean is frameDeferExcluded(){
		return IrStaticAnalysis(b: :):frameDeferExcluded();
	}

	Function of Boolean is bodyUsesDeferInStmts([Statement] is stmts){
		return IrStaticAnalysis(b: :):bodyUsesDeferInStmts(stmts: stmts);
	}

	Function is collectDeclNamesInStmts([Statement] is stmts, Map of Boolean is decls){
		IrStaticAnalysis(b: :):collectDeclNamesInStmts(stmts: stmts, decls: decls);
	}

	Function is collectDeclNamesInExpr(Expression is expr, Map of Boolean is decls){
		IrStaticAnalysis(b: :):collectDeclNamesInExpr(expr: expr, decls: decls);
	}

	Function is collectAllAnonCapturesInStmts([Statement] is stmts, Map of Boolean is decls, Map of Boolean is out){
		IrStaticAnalysis(b: :):collectAllAnonCapturesInStmts(stmts: stmts, decls: decls, out: out);
	}

	Function is collectAllAnonCapturesInExpr(Expression is expr, Map of Boolean is decls, Map of Boolean is out){
		IrStaticAnalysis(b: :):collectAllAnonCapturesInExpr(expr: expr, decls: decls, out: out);
	}

	Function of String is findCustomErrorHandlerCallee(String is clsName){
		return IrStaticAnalysis(b: :):findCustomErrorHandlerCallee(clsName: clsName);
	}

	Function is computeCanUnwind([ClassInfo] is allClasses){
		IrStaticAnalysis(b: :):computeCanUnwind(allClasses: allClasses);
	}

	Function is computeNonEscapingFnParams([ClassInfo] is allClasses){
		IrStaticAnalysis(b: :):computeNonEscapingFnParams(allClasses: allClasses);
	}

	Function of Boolean is shouldBoxLocal(String is name, Boolean is isArc){
		if { capturedNames:has(key: name) } then { return true; }
		if { isArc && nonEscapingMutatedNames:has(key: name) } then { return true; }
		return false;
	}

	Function is splitByValCaptures([Statement] is stmts){
		IrStaticAnalysis(b: :):splitByValCaptures(stmts: stmts);
	}

	Function is emitUnwindCurrentFrame(Boolean is recordFrame){
		IrStaticAnalysis(b: :):emitUnwindCurrentFrame(recordFrame: recordFrame);
	}

	Function is emitCheckUnwindAfterCall(String is callee, Boolean is isVirtual: false){
		IrStaticAnalysis(b: :):emitCheckUnwindAfterCall(callee: callee, isVirtual: isVirtual);
	}

	Function is emitReleaseOwnedLocals(){
		IrStaticAnalysis(b: :):emitReleaseOwnedLocals();
	}

	Function is collectFreeInStmts(
		[Statement] is stmts, Map of Boolean is bound, Map of Boolean is outerSlots,
		Map of Boolean is seen, Array of String is out
	){
		IrStaticAnalysis(b: :):collectFreeInStmts(stmts: stmts, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
	}

	Function is buildMethod(ClassInfo is cls, Member is m, String is fnName){
		hStmtLowerer:buildMethod(cls: cls, m: m, fnName: fnName);
	}

	Function is lowerFnBody([Statement] is stmts, IrType is retTy){
		hStmtLowerer:lowerFnBody(stmts: stmts, retTy: retTy);
	}

	Function of Member is resolveInlineLoopMember(CallData is call){
		return IrStaticAnalysis(b: :):resolveInlineLoopMember(call: call);
	}

	Function of Boolean is isReturnCallerCall(CallData is call){
		return IrStaticAnalysis(b: :):isReturnCallerCall(call: call);
	}

	Function of Member is resolveInlineCallerReturnMember(CallData is call){
		return IrStaticAnalysis(b: :):resolveInlineCallerReturnMember(call: call);
	}

	Function of String is resolveCallerReturnTargetClass(CallData is call){
		return IrStaticAnalysis(b: :):resolveCallerReturnTargetClass(call: call);
	}

	Function of String is resolveInlineTargetClass(CallData is call){
		return IrStaticAnalysis(b: :):resolveInlineTargetClass(call: call);
	}

	Function of Map of Boolean is computeCapturedParamNames([Parameter] is params, [Statement] is stmts){
		return IrStaticAnalysis(b: :):computeCapturedParamNames(params: params, stmts: stmts);
	}

	Function is lowerStmts([Statement] is stmts){
		hStmtLowerer:lowerStmts(stmts: stmts);
	}

	Function is lowerStmt(Statement is stmt){
		hStmtLowerer:lowerStmt(stmt: stmt);
	}

	## Saves the current expected map key/value hints for scoped restoration.
	Function of [String] is saveMapHints(){
		return [expectedMapKeyType, expectedMapValType];
	}

	## Saves current map hints and applies hints from an AST [Type] if it is a parameterized Map.
	Function of [String] is pushMapHintsFromType(Type is t){
		local [String] is saved: :saveMapHints();
		local Type is inner: t;
		if { (inner:isReadOnly() || inner:isLocked()) && inner:params:length() >= 1 } then {
			inner: inner:params:get(index: 0);
		}
		if { inner:name == 'Map' && inner:params:length() >= 1 } then {
			expectedMapKeyType: inner:params:get(index: 0):name;
			if { inner:params:length() >= 2 } then {
				expectedMapValType: inner:params:get(index: 1):name;
			}
		}
		return saved;
	}

	## Saves current map hints and applies hints from a [SemType].
	Function of [String] is pushMapHintsFromSem(SemType is st){
		local [String] is saved: :saveMapHints();
		:setMapHintsFromSem(st: st);
		return saved;
	}

	## Restores expected map key/value hints captured by [saveMapHints].
	Function is restoreMapHints([String] is saved){
		if { saved:length() >= 2 } then {
			expectedMapKeyType: saved:get(index: 0);
			expectedMapValType: saved:get(index: 1);
		}
	}

	Function is setMapHintsFromSem(SemType is st){
		hStmtLowerer:setMapHintsFromSem(st: st);
	}

	Function of String is emitScalarToString(String is val, IrType is fromTy, String is fromSpec, Boolean is claimPool){
		return hStmtLowerer:emitScalarToString(val: val, fromTy: fromTy, fromSpec: fromSpec, claimPool: claimPool);
	}

	Function of String is lowerConcatChainNoClaim(Expression is expr){
		return hStmtLowerer:lowerConcatChainNoClaim(expr: expr);
	}

	Function of PathFieldTarget is resolvePathField([String] is segments, String is rootOverride: ''){
		return hExprLowerer:resolvePathField(segments: segments, rootOverride: rootOverride);
	}

	Function of String is structNameForExpr(Expression is expr){
		return hExprLowerer:structNameForExpr(expr: expr);
	}

	Function of String is emitConstStrVal(String is value){
		return hExprLowerer:emitConstStrVal(value: value);
	}

	Function of String is emitObjectToString(String is objVal, String is specType){
		return hExprLowerer:emitObjectToString(objVal: objVal, specType: specType);
	}

	Function of String is lowerExpr(Expression is expr){
		return hExprLowerer:lowerExpr(expr: expr);
	}

	Function of String is lowerAnonFn(Type is returnType, [Parameter] is params, [Statement] is body, Boolean is isConcurrentTask: false){
		return hCallLowerer:lowerAnonFn(returnType: returnType, params: params, body: body, isConcurrentTask: isConcurrentTask);
	}

	Function of String is lowerMethodRef(Expression is expr, String is recvObj, String is recvStruct){
		return hCallLowerer:lowerMethodRef(expr: expr, recvObj: recvObj, recvStruct: recvStruct);
	}

	Function of String is lowerCall(Expression is expr, CallData is call){
		return hCallLowerer:lowerCall(expr: expr, call: call);
	}

	Function of Boolean is stmtsCallMethod([Statement] is stmts, String is methodName){
		return hCallLowerer:stmtsCallMethod(stmts: stmts, methodName: methodName);
	}

	Function is lowerCallArgs(String is fnKey, [NamedArg] is callArgs, [IrType] is argTypes, [String] is argVals){
		hCallLowerer:lowerCallArgs(fnKey: fnKey, callArgs: callArgs, argTypes: argTypes, argVals: argVals);
	}

}
