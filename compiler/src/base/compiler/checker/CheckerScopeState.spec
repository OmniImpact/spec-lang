#! Package base:compiler:checker
#! Scoped snapshot of per-closure, per-branch, and per-class TypeChecker state.

Class is CheckerScopeState{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Expression, SemType]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', Map]
	];

	Map of SemType is localVars: Map();
	Map of SemType is narrowedVars: Map();
	Map of Int is localVarLoopDepth: Map();
	Map of Boolean is lazyLocalVars: Map();
	SemType is currentMethodReturnSem: SemTypes:EMPTY;
	Expression is currentAnonNode: Expression:Unknown;
	Boolean is checkingValueYield: false;
	Boolean is inBranchClosure: false;
	Boolean is inValueBranch: false;
	SemType is currentYieldExpectedSem: SemTypes:EMPTY;
	Boolean is inLazyBlock: false;
	Boolean is inHeldInit: false;
	Boolean is inHeldFunction: false;
	Int is loopDepth: 0;
	Boolean is inLoopArgClosure: false;
	Boolean is inSyncScopeClosure: false;
	String is currentClassName: '';
	ClassInfo is currentClassDef: (name: '', baseClass: '', members: []);
	Map of SemType is fieldTypes: Map();
	Map of String is unassignedFields: Map();
	Boolean is restoreLocals: false;
	Boolean is restoreLazy: false;
	Boolean is restoreFields: false;
	Boolean is restoreClassContext: false;
}
