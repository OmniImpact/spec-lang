#! Package base:compiler:checker
#! Scoped snapshot of per-closure / per-branch TypeChecker state.

Class is CheckerScopeState{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Expression, SemType]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', Map]
	];

	Map of SemType is localVars: Map();
	Map of Boolean is lazyLocalVars: Map();
	SemType is currentMethodReturnSem: SemTypes:EMPTY;
	Expression is currentAnonNode: Expression:Unknown;
	Boolean is checkingValueYield: false;
	Boolean is inBranchClosure: false;
	Boolean is inValueBranch: false;
	SemType is currentYieldExpectedSem: SemTypes:EMPTY;
	Boolean is inLazyBlock: false;
	Boolean is restoreLocals: false;
	Boolean is restoreLazy: false;
}
