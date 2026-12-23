#! SpecUnit test suite for on-demand ARC cycle collection via Mem:prune().

Class of SpecUnitTest, SpecLintOverrides is TestArcPrune{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]],
		['base', 'sys', as Mem()],
		['base', 'sys', 'thread', [ThreadScope, Task]]
	];

	replace [LintOverride] is lintOverrides: [
		LintOverride(rule: LintRuleId:SELF_CAPTURE_CYCLE, targets: [LintTarget:Member(name: 'makeClosureCycle')])
	];

	replace [Str] is testGroup: ['lang', 'arc'];
	replace TestScope is testScope: TestScope:STRESS;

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
			local CycleNode is tmp: (tag: "iter_{{i}}", counter: ctr);
			local String is _s: tmp:tag;
			i: i + 1;
		}
		# All 50 non-cyclic CycleNode temporaries must already be destroyed before the function returns
		Assert:areEqualInt(50, ctr:destroyed);
	}

	Function is testCycleWarningEnableAndDisable(){
		local PruneCounter is ctr: ();
		Mem:setCycleWarning(enabled: true);
		:makeDirectCycle(ctr: ctr);
		local Int is r1: Mem:prune();
		Assert:isTrue(r1 >= 2);
		Assert:areEqualInt(2, ctr:destroyed);
		# Second identical cycle exercises deduplication without re-entrancy
		:makeDirectCycle(ctr: ctr);
		local Int is r2: Mem:prune();
		Assert:isTrue(r2 >= 2);
		Assert:areEqualInt(4, ctr:destroyed);
		:makeClosureCycle(ctr: ctr);
		local Int is r3: Mem:prune();
		Assert:isTrue(r3 >= 1);
		Assert:areEqualInt(5, ctr:destroyed);
		Mem:setCycleWarning(enabled: false);
	}

	Function is testConcurrentMutationPreservesDeadCycle(){
		local PruneCounter is ctr: ();
		local |Int| is stop: 0;
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: { (ThreadScope is scope)
				local Task of Int is t: scope:spawn(task: local Function of Int(){
					local PruneCounter is localCtr: ();
					local Int is iters: 0;
					while { stop:get() == 0 && iters < 2000 } {
						local CycleNode is a: (tag: 'wA', counter: localCtr);
						local CycleNode is b: (tag: 'wB', counter: localCtr);
						a:peer: b;
						a:peer: CycleBase();
						iters: iters + 1;
					}
					return iters;
				});
				repeat 20 {
					:makeDirectCycle(ctr: ctr);
					Mem:prune();
				}
				stop:set(val: 1);
				t:await();
			}
		);
		Mem:prune();
		Assert:areEqualInt(40, ctr:destroyed);
	}

	Function is testConcurrentCycleDropsDuringPruneNotLost(){
		local |Int| is destroyed: 0;
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: { (ThreadScope is scope)
				local [Task of Int] is workers: [];
				repeat 4 {
					local Task of Int is w: scope:spawn(task: local Function of Int(){
						local PruneCounter is wCtr: ();
						repeat 25 {
							local CycleNode is a: (tag: 'a', counter: wCtr);
							local CycleNode is b: (tag: 'b', counter: wCtr);
							a:peer: b;
							b:peer: a;
						}
						return 50;
					});
					workers:push(item: w);
				}
				repeat 30 {
					destroyed:add(delta: Mem:prune());
				}
				each workers { (Task of Int is w)
					w:await();
				}
			}
		);
		destroyed:add(delta: Mem:prune());
		Assert:isTrue(destroyed:get() >= 200);
		Assert:areEqualInt(0, Mem:prune());
	}

	Function is testAutoPruneReclaimsWithoutManualCall(){
		local PruneCounter is ctr: ();
		Mem:setAutoPrune(enabled: true, threshold: 32);
		repeat 40 {
			:makeDirectCycle(ctr: ctr);
		}
		# Auto-prune must have already reclaimed cycles without calling Mem:prune()
		Assert:isTrue(ctr:destroyed > 0);
		Mem:setAutoPrune(enabled: true, threshold: 4096);
		Mem:prune();
		Assert:areEqualInt(80, ctr:destroyed);
	}
}

Class is PruneCounter{
	Int is destroyed: 0;

	replace Function is init(){
	}

	Function is inc(){
		destroyed: destroyed + 1;
	}
}

Class is CycleBase{
	replace Function is init(){
	}
}

Class of CycleBase is CycleNode{
	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'struct', Map]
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
