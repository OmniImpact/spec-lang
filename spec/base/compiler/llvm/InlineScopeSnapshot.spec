#! Package base:compiler:llvm
#! Captures and restores IrBuilder's active or caller lexical scope during
#! structural loop inlining (zero closure allocation).

Class is InlineScopeSnapshot{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Expression, SemType]],
		['base', 'compiler', 'ir', IrType],
		['base', 'struct', Map]
	];

	Boolean is inInline: false;
	String is cls: '';
	ClassInfo is clsInfo: ClassInfo:EMPTY;
	Map of String to Expression is fnParams: Map();
	Map of String to Boolean is activeMethods: Map();
	Map of String to String is slots: Map();
	Map of String to IrType is types: Map();
	Map of String to Boolean is isArc: Map();
	Map of String to String is specTypes: Map();
	Map of String to SemType is localSemTypes: Map();
	Map of String to Boolean is boxed: Map();
	Map of String to Boolean is captured: Map();
	Map of String to String is lazyState: Map();
	Map of String to Expression is lazyExprs: Map();
	[String] is scopeVars: [];
	[String] is scopeOldSlots: [];
	[IrType] is scopeOldTypes: [];
	[Boolean] is scopeOldArcs: [];
	[String] is scopeOldSpecs: [];
	[Boolean] is scopeOldBoxed: [];
	[String] is scopeOldLazyStates: [];
	[Expression] is scopeOldLazyExprs: [];
	[Int] is scopeMarks: [];

	## Captures [b]'s active lexical scope and inline-loop context.
	held Function of InlineScopeSnapshot is captureActive(IrBuilder is b){
		local InlineScopeSnapshot is s: InlineScopeSnapshot();
		s:inInline: b:inInlineLoopCallee;
		s:cls: b:currentClass;
		s:clsInfo: b:currentClassInfo;
		s:fnParams: b:inlineFnParams;
		s:activeMethods: b:inlineActiveMethods;
		s:slots: b:localSlots;
		s:types: b:localTypes;
		s:isArc: b:localIsArc;
		s:specTypes: b:localSpecTypes;
		s:localSemTypes: b:localSemTypes;
		s:boxed: b:boxedLocals;
		s:captured: b:capturedNames;
		s:lazyState: b:lazyLocalStateSlots;
		s:lazyExprs: b:lazyLocalExprs;
		s:scopeVars: b:scopeVarStack;
		s:scopeOldSlots: b:scopeOldSlotStack;
		s:scopeOldTypes: b:scopeOldTypeStack;
		s:scopeOldArcs: b:scopeOldArcStack;
		s:scopeOldSpecs: b:scopeOldSpecTypeStack;
		s:scopeOldBoxed: b:scopeOldBoxedStack;
		s:scopeOldLazyStates: b:scopeOldLazyStateStack;
		s:scopeOldLazyExprs: b:scopeOldLazyExprStack;
		s:scopeMarks: b:scopeMarkStack;
		return s;
	}

	## Captures [b]'s saved inline-caller scope fields.
	held Function of InlineScopeSnapshot is captureCaller(IrBuilder is b){
		local InlineScopeSnapshot is s: InlineScopeSnapshot();
		s:inInline: b:inlineCallerInInline;
		s:cls: b:inlineCallerClass;
		s:clsInfo: b:inlineCallerClassInfo;
		s:fnParams: b:inlineCallerFnParams;
		s:activeMethods: b:inlineCallerActiveMethods;
		s:slots: b:inlineCallerSlots;
		s:types: b:inlineCallerTypes;
		s:isArc: b:inlineCallerIsArc;
		s:specTypes: b:inlineCallerSpecTypes;
		s:localSemTypes: b:inlineCallerLocalSemTypes;
		s:boxed: b:inlineCallerBoxed;
		s:captured: b:inlineCallerCaptured;
		s:lazyState: b:inlineCallerLazyStateSlots;
		s:lazyExprs: b:inlineCallerLazyExprs;
		s:scopeVars: b:inlineCallerScopeVars;
		s:scopeOldSlots: b:inlineCallerScopeOldSlots;
		s:scopeOldTypes: b:inlineCallerScopeOldTypes;
		s:scopeOldArcs: b:inlineCallerScopeOldArcs;
		s:scopeOldSpecs: b:inlineCallerScopeOldSpecs;
		s:scopeOldBoxed: b:inlineCallerScopeOldBoxed;
		s:scopeOldLazyStates: b:inlineCallerScopeOldLazyStates;
		s:scopeOldLazyExprs: b:inlineCallerScopeOldLazyExprs;
		s:scopeMarks: b:inlineCallerScopeMarks;
		return s;
	}

	## Restores this snapshot onto [b]'s active lexical scope.
	Function is restoreActive(IrBuilder is b){
		b:inInlineLoopCallee: inInline;
		b:currentClass: cls;
		b:currentClassInfo: clsInfo;
		b:inlineFnParams: fnParams;
		b:inlineActiveMethods: activeMethods;
		b:localSlots: slots;
		b:localTypes: types;
		b:localIsArc: isArc;
		b:localSpecTypes: specTypes;
		b:localSemTypes: localSemTypes;
		b:boxedLocals: boxed;
		b:capturedNames: captured;
		b:lazyLocalStateSlots: lazyState;
		b:lazyLocalExprs: lazyExprs;
		b:scopeVarStack: scopeVars;
		b:scopeOldSlotStack: scopeOldSlots;
		b:scopeOldTypeStack: scopeOldTypes;
		b:scopeOldArcStack: scopeOldArcs;
		b:scopeOldSpecTypeStack: scopeOldSpecs;
		b:scopeOldBoxedStack: scopeOldBoxed;
		b:scopeOldLazyStateStack: scopeOldLazyStates;
		b:scopeOldLazyExprStack: scopeOldLazyExprs;
		b:scopeMarkStack: scopeMarks;
	}

	## Restores this snapshot onto [b]'s saved inline-caller scope fields.
	Function is restoreCaller(IrBuilder is b){
		b:inlineCallerInInline: inInline;
		b:inlineCallerClass: cls;
		b:inlineCallerClassInfo: clsInfo;
		b:inlineCallerFnParams: fnParams;
		b:inlineCallerActiveMethods: activeMethods;
		b:inlineCallerSlots: slots;
		b:inlineCallerTypes: types;
		b:inlineCallerIsArc: isArc;
		b:inlineCallerSpecTypes: specTypes;
		b:inlineCallerLocalSemTypes: localSemTypes;
		b:inlineCallerBoxed: boxed;
		b:inlineCallerCaptured: captured;
		b:inlineCallerLazyStateSlots: lazyState;
		b:inlineCallerLazyExprs: lazyExprs;
		b:inlineCallerScopeVars: scopeVars;
		b:inlineCallerScopeOldSlots: scopeOldSlots;
		b:inlineCallerScopeOldTypes: scopeOldTypes;
		b:inlineCallerScopeOldArcs: scopeOldArcs;
		b:inlineCallerScopeOldSpecs: scopeOldSpecs;
		b:inlineCallerScopeOldBoxed: scopeOldBoxed;
		b:inlineCallerScopeOldLazyStates: scopeOldLazyStates;
		b:inlineCallerScopeOldLazyExprs: scopeOldLazyExprs;
		b:inlineCallerScopeMarks: scopeMarks;
	}

	## Resets [b]'s active lexical scope to a fresh empty state for an inlined callee.
	held Function is clearActiveScope(IrBuilder is b){
		b:localSlots: Map();
		b:localTypes: Map();
		b:localIsArc: Map();
		b:localSpecTypes: Map();
		b:localSemTypes: Map();
		b:boxedLocals: Map();
		b:capturedNames: Map();
		b:lazyLocalStateSlots: Map();
		b:lazyLocalExprs: Map();
		b:scopeVarStack: [];
		b:scopeOldSlotStack: [];
		b:scopeOldTypeStack: [];
		b:scopeOldArcStack: [];
		b:scopeOldSpecTypeStack: [];
		b:scopeOldBoxedStack: [];
		b:scopeOldLazyStateStack: [];
		b:scopeOldLazyExprStack: [];
		b:scopeMarkStack: [];
	}
}
