#! Package base:compiler:lower
#! Captures and restores IrBuilder's active or caller lexical scope during
#! structural loop inlining (zero closure allocation).

Class is InlineScopeSnapshot{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Expression, SemType]],
		['base', 'compiler', 'ir', IrType],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [Conditional, Loops]]
	];

	Boolean is inInline: false;
	String is calleeClass: '';
	String is retSlot: '';
	String is retEndLbl: '';
	IrType is retTy: IrType:Void;
	String is cls: '';
	ClassInfo is clsInfo: ClassInfo:EMPTY;
	Map of Expression is fnParams: Map();
	Map of Boolean is activeMethods: Map();
	Map of String is slots: Map();
	Map of IrType is types: Map();
	Map of Boolean is isArc: Map();
	Map of SemType is localSemTypes: Map();
	Map of Boolean is boxed: Map();
	Map of Boolean is captured: Map();
	Map of Boolean is byValCaptured: Map();
	Map of Boolean is nonEscapingMutated: Map();
	Map of String is lazyState: Map();
	Map of Expression is lazyExprs: Map();
	[String] is scopeVars: [];
	[String] is scopeOldSlots: [];
	[IrType] is scopeOldTypes: [];
	[Boolean] is scopeOldArcs: [];
	[SemType] is scopeOldSems: [];
	[Boolean] is scopeOldBoxed: [];
	[String] is scopeOldLazyStates: [];
	[Expression] is scopeOldLazyExprs: [];
	[Int] is scopeMarks: [];

	## Captures [b]'s active lexical scope and inline-loop context.
	held Function of InlineScopeSnapshot is captureActive(IrBuilder is b){
		local InlineScopeSnapshot is s: ();
		s:inInline: b:inInlineLoopCallee;
		s:calleeClass: b:inlineCalleeClass;
		s:retSlot: b:inlineReturnSlot;
		s:retEndLbl: b:inlineReturnEndLbl;
		s:retTy: b:inlineReturnTy;
		s:cls: b:currentClass;
		s:clsInfo: b:currentClassInfo;
		s:fnParams: b:inlineFnParams;
		s:activeMethods: b:inlineActiveMethods;
		s:slots: b:localSlots;
		s:types: b:localTypes;
		s:isArc: b:localIsArc;
		s:localSemTypes: b:localSemTypes;
		s:boxed: b:boxedLocals;
		s:captured: b:capturedNames;
		s:byValCaptured: b:byValCapturedNames;
		s:nonEscapingMutated: b:nonEscapingMutatedNames;
		s:lazyState: b:lazyLocalStateSlots;
		s:lazyExprs: b:lazyLocalExprs;
		s:scopeVars: b:scopeVarStack;
		s:scopeOldSlots: b:scopeOldSlotStack;
		s:scopeOldTypes: b:scopeOldTypeStack;
		s:scopeOldArcs: b:scopeOldArcStack;
		s:scopeOldSems: b:scopeOldSemTypeStack;
		s:scopeOldBoxed: b:scopeOldBoxedStack;
		s:scopeOldLazyStates: b:scopeOldLazyStateStack;
		s:scopeOldLazyExprs: b:scopeOldLazyExprStack;
		s:scopeMarks: b:scopeMarkStack;
		return s;
	}

	## Captures [b]'s saved inline-caller scope snapshot.
	held Function of InlineScopeSnapshot is captureCaller(IrBuilder is b){
		return b:inlineCallerSnap;
	}

	## Restores this snapshot onto [b]'s active lexical scope.
	Function is restoreActive(IrBuilder is b){
		b:inInlineLoopCallee: inInline;
		b:inlineCalleeClass: calleeClass;
		b:inlineReturnSlot: retSlot;
		b:inlineReturnEndLbl: retEndLbl;
		b:inlineReturnTy: retTy;
		b:currentClass: cls;
		b:currentClassInfo: clsInfo;
		b:inlineFnParams: fnParams;
		b:inlineActiveMethods: activeMethods;
		b:localSlots: slots;
		b:localTypes: types;
		b:localIsArc: isArc;
		b:localSemTypes: localSemTypes;
		b:boxedLocals: boxed;
		b:capturedNames: captured;
		b:byValCapturedNames: byValCaptured;
		b:nonEscapingMutatedNames: nonEscapingMutated;
		b:lazyLocalStateSlots: lazyState;
		b:lazyLocalExprs: lazyExprs;
		b:scopeVarStack: scopeVars;
		b:scopeOldSlotStack: scopeOldSlots;
		b:scopeOldTypeStack: scopeOldTypes;
		b:scopeOldArcStack: scopeOldArcs;
		b:scopeOldSemTypeStack: scopeOldSems;
		b:scopeOldBoxedStack: scopeOldBoxed;
		b:scopeOldLazyStateStack: scopeOldLazyStates;
		b:scopeOldLazyExprStack: scopeOldLazyExprs;
		b:scopeMarkStack: scopeMarks;
	}

	## Restores this snapshot onto [b]'s saved inline-caller scope field.
	Function is restoreCaller(IrBuilder is b){
		b:inlineCallerSnap: :;
	}

	## Resets [b]'s active lexical scope to a fresh empty state for an inlined callee.
	held Function is clearActiveScope(IrBuilder is b){
		b:localSlots: Map();
		b:localTypes: Map();
		b:localIsArc: Map();
		b:localSemTypes: Map();
		b:boxedLocals: Map();
		b:capturedNames: Map();
		b:byValCapturedNames: Map();
		b:nonEscapingMutatedNames: Map();
		b:lazyLocalStateSlots: Map();
		b:lazyLocalExprs: Map();
		b:scopeVarStack: [];
		b:scopeOldSlotStack: [];
		b:scopeOldTypeStack: [];
		b:scopeOldArcStack: [];
		b:scopeOldSemTypeStack: [];
		b:scopeOldBoxedStack: [];
		b:scopeOldLazyStateStack: [];
		b:scopeOldLazyExprStack: [];
		b:scopeMarkStack: [];
	}

	## Runs [body] inside a fresh hygienic callee scope for an inlined method,
	## preserving the caller's lexical scope and restoring all state on exit.
	held Function is inCalleeScope(
		IrBuilder is b,
		Map of Expression is fnParams,
		String is activeKey,
		Boolean is hasRecv,
		String is clsName,
		ClassInfo is clsInfo,
		Function is body
	){
		local InlineScopeSnapshot is prevCallerSnap: InlineScopeSnapshot:captureCaller(b: b);
		local InlineScopeSnapshot is callerSnap: InlineScopeSnapshot:captureActive(b: b);
		callerSnap:restoreCaller(b: b);
		InlineScopeSnapshot:clearActiveScope(b: b);
		b:inlineFnParams: fnParams;
		b:inInlineLoopCallee: true;
		b:inlineCalleeClass: clsName;
		local Map of Boolean is calleeActive: Map();
		local Array of String is caKeys: callerSnap:activeMethods:keys();
		Loops:times(count: caKeys:length(), worker: { (Int is ki)
			calleeActive:set(key: caKeys:get(index: ki, default: ''), value: true);
		});
		calleeActive:set(key: activeKey, value: true);
		b:inlineActiveMethods: calleeActive;
		Conditional:if(check: { hasRecv }, then: {
			b:currentClass: clsName;
			b:currentClassInfo: clsInfo;
		});
		b:pushScope();
		body();
		b:popScope();
		callerSnap:restoreActive(b: b);
		prevCallerSnap:restoreCaller(b: b);
	}

	## Runs [body] in the saved caller lexical scope (used when expanding an inlined
	## closure parameter from inside a callee body), restoring the callee scope on exit.
	held Function is inCallerScope(IrBuilder is b, Function is body){
		local InlineScopeSnapshot is calleeSnap: InlineScopeSnapshot:captureActive(b: b);
		InlineScopeSnapshot:captureCaller(b: b):restoreActive(b: b);
		body();
		calleeSnap:restoreActive(b: b);
	}
}
