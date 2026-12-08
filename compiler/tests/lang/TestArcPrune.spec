#! SpecUnit test suite for on-demand ARC cycle collection via Mem:prune().

Class of SpecUnitTest is TestArcPrune{
	merge [[String]] is using: [
		['specunit', SpecUnitTest],
		['specunit', as Assert()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	local Function is makeDirectCycle(PruneCounter is ctr){
		local CycleNode is a: (tag: 'a', counter: ctr);
		local CycleNode is b: (tag: 'b', counter: ctr);
		a:peer: b;
		b:peer: a;
	}

	local Function is makeMixedCycle(PruneCounter is ctr, CycleNode is shared){
		local CycleNode is a: (tag: 'deadA', counter: ctr);
		local CycleNode is b: (tag: 'deadB', counter: ctr);
		a:peer: b;
		b:peer: a;
		a:list:add(item: shared);
	}

	local Function is makeContainerCycle(PruneCounter is ctr){
		local CycleNode is a: (tag: 'arrA', counter: ctr);
		local CycleNode is b: (tag: 'mapB', counter: ctr);
		a:list:add(item: b);
		b:tbl:set(key: 'back', value: a);
	}

	local Function is makeClosureCycle(PruneCounter is ctr){
		local CycleNode is w: (tag: 'widget', counter: ctr);
		w:cb: local Function(){
			local String is _t: w:tag;
		};
	}

	Function is testDirectTwoNodeCycle(){
		local PruneCounter is ctr: ();
		:makeDirectCycle(ctr: ctr);
		Assert:areEqualInt(0, ctr:destroyed);
		local Int is reclaimed: Mem:prune();
		Assert:isTrue(reclaimed >= 2);
		Assert:areEqualInt(2, ctr:destroyed);
		local Int is second: Mem:prune();
		Assert:areEqualInt(0, second);
	}

	Function is testLiveCycleNotCollected(){
		local PruneCounter is ctr: ();
		local CycleNode is liveA: (tag: 'liveA', counter: ctr);
		local CycleNode is liveB: (tag: 'liveB', counter: ctr);
		liveA:peer: liveB;
		liveB:peer: liveA;
		Mem:prune();
		Assert:areEqualInt(0, ctr:destroyed);
		local CycleNode is pA: liveA:peer as CycleNode;
		local CycleNode is pB: liveB:peer as CycleNode;
		Assert:areEqualString('liveB', pA:tag);
		Assert:areEqualString('liveA', pB:tag);
		# Break cycle so teardown is clean
		liveA:peer: CycleBase();
		liveB:peer: CycleBase();
	}

	Function is testMixedLiveAndDeadSubgraph(){
		local PruneCounter is sharedCtr: ();
		local PruneCounter is deadCtr: ();
		local CycleNode is shared: (tag: 'shared', counter: sharedCtr);
		:makeMixedCycle(ctr: deadCtr, shared: shared);
		Assert:areEqualInt(0, deadCtr:destroyed);
		Mem:prune();
		Assert:areEqualInt(2, deadCtr:destroyed);
		Assert:areEqualInt(0, sharedCtr:destroyed);
		Assert:areEqualString('shared', shared:tag);
	}

	Function is testContainerCycleArrayAndMap(){
		local PruneCounter is ctr: ();
		:makeContainerCycle(ctr: ctr);
		Assert:areEqualInt(0, ctr:destroyed);
		Mem:prune();
		Assert:areEqualInt(2, ctr:destroyed);
	}

	Function is testSelfCapturingClosureCycle(){
		local PruneCounter is ctr: ();
		:makeClosureCycle(ctr: ctr);
		Assert:areEqualInt(0, ctr:destroyed);
		Mem:prune();
		Assert:areEqualInt(1, ctr:destroyed);
	}

	local Function is makeRingCycle(PruneCounter is ctr, Int is count){
		local CycleNode is first: (tag: 'n0', counter: ctr);
		local CycleNode is prev: first;
		local Int is i: 1;
		while { i < count } {
			local CycleNode is cur: (tag: 'n', counter: ctr);
			prev:peer: cur;
			prev: cur;
			i: i + 1;
		}
		prev:peer: first;
	}

	Function is testLargeRingAndTableGrowth(){
		local PruneCounter is ctr: ();
		:makeRingCycle(ctr: ctr, count: 250);
		Assert:areEqualInt(0, ctr:destroyed);
		local Int is reclaimed: Mem:prune();
		Assert:isTrue(reclaimed >= 250);
		Assert:areEqualInt(250, ctr:destroyed);
		Assert:areEqualInt(0, Mem:prune());
	}

	## Inlined while loops that do not mutate outer unboxed ARC locals must drain
	## their per-iteration claim pool so temporaries are freed on each iteration.
	Function is testWhileLoopDrainsClaimPoolPerIteration(){
		local PruneCounter is ctr: ();
		local Int is i: 0;
		while { i < 50 } {
			local CycleNode is tmp: (tag: 'iter_' . (i as String), counter: ctr);
			local String is _s: tmp:tag;
			i: i + 1;
		}
		# All 50 non-cyclic CycleNode temporaries must already be destroyed before the function returns
		Assert:areEqualInt(50, ctr:destroyed);
	}
}

Class is PruneCounter{
	merge [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	Int is destroyed: 0;

	replace Function is init(){
	}

	Function is inc(){
		destroyed: destroyed + 1;
	}
}

Class is CycleBase{
	merge [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	replace Function is init(){
	}
}

Class of CycleBase is CycleNode{
	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'sys', as Conditional()]
	];

	String is tag: '';
	CycleBase is peer: ();
	Array of CycleNode is list: Array();
	Map of CycleNode is tbl: Map();
	Function is cb: local Function(){};
	PruneCounter is counter: ();

	replace Function is init(String is tag, PruneCounter is counter){
		:tag: tag;
		:counter: counter;
	}

	Function is destroy(){
		counter:inc();
	}
}
