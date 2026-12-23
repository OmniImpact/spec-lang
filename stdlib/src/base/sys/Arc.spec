#! Package base:sys
#! Safe `base:sys` wrapper over the unmanaged ARC floor (`base:sysinternal:Arc`).

Class is Arc{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sysinternal', Arc]
	];

	## Frees [ptr] immediately when cycle pruning is idle, or defers freeing until
	## the active [prune] pass completes so concurrent graph visitors never read unmapped memory.
	Function is freeOrQuarantine(Int is ptr, Int is kind){
		base:sysinternal:Arc:freeOrQuarantine(ptr: ptr, kind: kind);
	}

	## Reclaims unreachable ARC reference cycles on demand using trial deletion.
	## Returns the number of cyclic objects reclaimed. Safe to call in multithreaded programs.
	Function of Int is prune(){
		return base:sysinternal:Arc:prune();
	}

	## Enables or disables stderr warnings when [prune] reclaims reference cycles.
	Function is setCycleWarning(Boolean is enabled){
		base:sysinternal:Arc:setCycleWarning(enabled: enabled);
	}

	## Applies the initial `SPEC_ARC_WARN` flag read from [Process:getEnv].
	Function is syncCycleWarning(Boolean is enabled){
		base:sysinternal:Arc:setCycleWarning(enabled: enabled);
	}

	## Configures automatic threshold-driven ARC cycle pruning.
	Function is setAutoPrune(Boolean is enabled, Int is threshold: 4096){
		base:sysinternal:Arc:setAutoPrune(enabled: enabled, threshold: threshold);
	}

	## Returns the approximate number of pending possible ARC cycle roots.
	Function of Int is pendingPossibleRoots(){
		return base:sysinternal:Arc:pendingPossibleRoots();
	}
}
