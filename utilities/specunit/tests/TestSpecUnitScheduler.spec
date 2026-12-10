#! specunit: suite
#! Unit tests for SpecTestScheduler: verifies cross-scope pipelined compilation,
#! active-scope execution gating, and buffered future-scope result flushing.

Class of SpecUnitTest is TestSpecUnitScheduler{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope],
		['specunit', 'coordinator', SpecTestScheduler],
		['specunit', 'model', [ReadyRunItem, SuiteResult, WorkItem]]
	];

	replace [Str] is testGroup: ['utilities', 'specunit'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testCrossScopeCompilePipeliningAndGatedExecution(){
		local SpecTestScheduler is sched: (headless: true);
		local Array of WorkItem is items: Array([
			WorkItem(itemPath: 'surface_a.spec', itemKind: 'suite', scopeLevel: 0),
			WorkItem(itemPath: 'struct_b.spec', itemKind: 'suite', scopeLevel: 1),
			WorkItem(itemPath: 'behavior_c.spec', itemKind: 'suite', scopeLevel: 2)
		]);
		sched:configure(items: items, maxScopeLevel: 2, threads: 3, cores: 4, prettyMode: false, specBin: 'bin/spec');

		# Starts at SURFACE (0)
		Assert:areEqualInt(0, sched:currentScope());

		# All 3 compile slots can be claimed immediately across scope boundaries (no idle cores!)
		Assert:areEqualInt(0, sched:nextCompileIndex());
		Assert:areEqualInt(1, sched:nextCompileIndex());
		Assert:areEqualInt(2, sched:nextCompileIndex());
		Assert:areEqualInt(-1, sched:nextCompileIndex());

		# STRUCTURE finishes compiling BEFORE SURFACE finishes compiling:
		# nextReadyRun() MUST NOT run STRUCTURE yet while SURFACE is active!
		sched:enqueueReadyRun(rItem: ReadyRunItem(item: items:get(index: 1), idx: 1, binPath: '/tmp/struct_b.bin'));
		Assert:areEqualInt(-1, sched:nextReadyRun():idx);

		# BEHAVIOR compile failure finishes early while SURFACE is still active -> buffered!
		ThreadScope:open(body: local Function(ThreadScope is scope){
			sched:recordResult(
				res: SuiteResult(suiteName: 'behavior_c.spec', passed: false, note: 'compile failed', scopeLevel: 2),
				scope: scope
			);
			Assert:areEqualInt(0, sched:currentScope());

			# Now SURFACE compiles and runs -> completing SURFACE advances activeScope to STRUCTURE (1)!
			sched:enqueueReadyRun(rItem: ReadyRunItem(item: items:get(index: 0), idx: 0, binPath: '/tmp/surface_a.bin'));
			local ReadyRunItem is rSurf: sched:nextReadyRun();
			Assert:areEqualInt(0, rSurf:idx);
			sched:recordResult(
				res: SuiteResult(suiteName: 'surface_a.spec', passed: true, scopeLevel: 0),
				scope: scope
			);
			Assert:areEqualInt(1, sched:currentScope());

			# Pre-compiled STRUCTURE binary is IMMEDIATELY available to run!
			local ReadyRunItem is rStruct: sched:nextReadyRun();
			Assert:areEqualInt(1, rStruct:idx);
			sched:recordResult(
				res: SuiteResult(suiteName: 'struct_b.spec', passed: true, scopeLevel: 1),
				scope: scope
			);

			# Completing STRUCTURE advances to BEHAVIOR (2), flushes buffered result, and finishes all scopes!
			Assert:areEqualInt(3, sched:currentScope());
			Assert:isFalse(sched:hasPendingWork());
			Assert:areEqualInt(3, sched:results:length());
		});
	}
}
