#! Package base:compiler:lower
#! Snapshot of per-function lowering state owned by [IrBuilder].
##
## Centralizes every per-function field saved/restored when lowering nested
## closures, forwarding thunks, or synthetic helper functions so adding a new
## per-function field to [IrBuilder] cannot silently corrupt outer codegen.

Class is IrFnState{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Expression, SemType]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrBlock, IrFunction]],
		['base', 'struct', Map]
	];

	IrFunction is curFn: (name: '', retType: IrType:Void);
	IrBlock is curBlk: (label: '');
	Boolean is blkTerminated: false;
	Int is tmpCounter: 0;
	Int is lblCounter: 0;
	Map of String is localSlots: Map();
	Map of IrType is localTypes: Map();
	Map of Boolean is localIsArc: Map();
	Map of SemType is localSemTypes: Map();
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
	String is curInlineCatchLbl: '';
	String is curFnSharedUnwindFn: '';
	String is curFnSharedUnwindLbl: '';
	String is curFnUnwindLineSlot: '';
	String is curLazyStateResetSlot: '';
	String is loopContLbl: '';
	String is loopBreakLbl: '';
	String is loopIterMark: '';
	String is expectedMapKeyType: '';
	String is expectedMapValType: '';
	String is inlineReturnSlot: '';
	String is inlineReturnEndLbl: '';
	IrType is inlineReturnTy: IrType:Void;
}
