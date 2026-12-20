#! Package specunit:coordinator
#! Multi-scope pipelined test scheduler: keeps the compile queue fed continuously
#! across scope boundaries while executing and reporting results in strict scope order.

Class is SpecTestScheduler{
	replace [String] is namespace: ['specunit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()],
		['base', 'sys', as Parallel()],
		['base', 'sys', as Time()],
		['base', 'sys', 'thread', ThreadScope],
		['specunit', 'model', [ReadyRunItem, SuiteResult, WorkItem]],
		['specunit', 'view', SpecTestUi]
	];

	held Int is NUM_SCOPES: 5;

	Array of WorkItem is compileQueue: Array();
	Array of SuiteResult is results: Array();
	local [Array of ReadyRunItem] is readyByScope: [];
	local [Array of SuiteResult] is pendingResultsByScope: [];
	local [Int] is scopeTotal: [];
	local [Int] is scopeCompleted: [];
	local [Int] is scopeTestsTotal: [];
	local [Int] is scopeCpuUs: [];
	local [Int] is scopeRssSum: [];
	local [Int] is scopeRssPeak: [];
	local [Int] is scopeRssSamples: [];
	local [Array of String] is inFlightAhead: [];

	local Int is nextCompileIdx: 0;
	Boolean is skipNormalCompiles: false;
	local Int is activeScope: 0;
	local Int is maxScopeLevel: 4;
	local Int is activeScopeStartMs: 0;
	local Int is threads: 1;
	local Int is cores: 1;
	local Boolean is prettyMode: false;
	local Boolean is headless: false;
	local String is specBin: 'bin/spec';
	local Array of SpecTestUi is activeUiHolder: Array();

	## Initializes a [SpecTestScheduler] (set [headless] to `true` in unit tests).
	replace Function is init(Boolean is headless: false){
		:headless: headless;
		:resetContainers();
	}

	local Function is resetContainers(){
		compileQueue: Array();
		results: Array();
		readyByScope: [];
		pendingResultsByScope: [];
		scopeTotal: [];
		scopeCompleted: [];
		scopeTestsTotal: [];
		scopeCpuUs: [];
		scopeRssSum: [];
		scopeRssPeak: [];
		scopeRssSamples: [];
		inFlightAhead: [];
		activeUiHolder: Array();
		times SpecTestScheduler:NUM_SCOPES { (Int is _i)
			readyByScope:push(item: Array());
			pendingResultsByScope:push(item: Array());
			scopeTotal:push(item: 0);
			scopeCompleted:push(item: 0);
			scopeTestsTotal:push(item: 0);
			scopeCpuUs:push(item: 0);
			scopeRssSum:push(item: 0);
			scopeRssPeak:push(item: 0);
			scopeRssSamples:push(item: 0);
			inFlightAhead:push(item: Array());
		}
	}

	## Returns the uppercase display label for scope [level].
	Function of String is scopeName(Int is level){
		if { level == 0 } then { return 'SURFACE'; }
		if { level == 1 } then { return 'STRUCTURE'; }
		if { level == 2 } then { return 'BEHAVIOR'; }
		if { level == 3 } then { return 'STRESS'; }
		return 'DEEP';
	}

	## Configures the scheduler with sorted [items] across scopes `0..maxScopeLevel`.
	Function is configure(
		Array of WorkItem is items,
		Int is maxScopeLevel,
		Int is threads,
		Int is cores,
		Boolean is prettyMode,
		String is specBin
	){
		:resetContainers();
		:maxScopeLevel: maxScopeLevel;
		:threads: threads;
		:cores: cores;
		:prettyMode: prettyMode;
		:specBin: specBin;
		nextCompileIdx: 0;
		items:each(action: local Function(WorkItem is wi){
			local Int is lv: wi:scopeLevel;
			if { lv >= 0 && lv < SpecTestScheduler:NUM_SCOPES && lv <= maxScopeLevel } then {
				compileQueue:add(item: wi);
				scopeTotal:set(index: lv, item: scopeTotal:get(index: lv) + 1);
				scopeTestsTotal:set(index: lv, item: scopeTestsTotal:get(index: lv) + wi:expectedTests);
			}
		});
		activeScope: :findNextNonEmptyScope(startLevel: 0);
	}

	## Returns the currently active execution scope (`> maxScopeLevel` when done).
	Function of Int is currentScope(){
		local Int is cur: 0;
		Parallel:syncWith(lock: 17, action: {
			cur: activeScope;
		});
		return cur;
	}

	local Function of Int is findNextNonEmptyScope(Int is startLevel){
		local Int is lv: startLevel;
		while { lv <= maxScopeLevel && lv < SpecTestScheduler:NUM_SCOPES } {
			if { scopeTotal:get(index: lv) > 0 } then { return lv; }
			lv: lv + 1;
		}
		return maxScopeLevel + 1;
	}

	## Opens the first non-empty scope's Cleo UI on [scope] before workers start.
	Function is openInitialScope(ThreadScope is scope){
		Parallel:syncWith(lock: 77, action: {
			if { activeScope <= maxScopeLevel } then {
				:openScopeUiUnlocked(level: activeScope, scope: scope);
			}
		});
	}

	local Function is openScopeUiUnlocked(Int is level, ThreadScope is scope){
		activeScopeStartMs: Time:monotonicMs();
		if { headless } then { return; }
		local Int is total: scopeTotal:get(index: level);
		local Int is testsTotal: scopeTestsTotal:get(index: level);
		local Int is waveThreads: if({ threads > total }, { total }, { threads });
		line(color256(code: 245, text: "── Scope: {{:scopeName(level: level)}} ({{total}} suites, {{testsTotal}} tests) ──"));
		local SpecTestUi is ui: (
			prettyMode: prettyMode,
			threads: waveThreads,
			cores: cores,
			total: total,
			testsTotal: testsTotal,
			specBin: specBin
		);
		activeUiHolder:clear();
		activeUiHolder:add(item: ui);
		ui:ui:start(scope: scope);

		# Apply any metrics already collected while compiling this scope ahead of time.
		local Int is cpu: 0;
		local Int is rssSum: 0;
		local Int is rssPeak: 0;
		local Int is samples: 0;
		local Array of String is aheadSnap: Array();
		local Array of String is rdySnap: Array();
		Parallel:syncWith(lock: 17, action: {
			cpu: scopeCpuUs:get(index: level);
			rssSum: scopeRssSum:get(index: level);
			rssPeak: scopeRssPeak:get(index: level);
			samples: scopeRssSamples:get(index: level);
			inFlightAhead:get(index: level):each(action: local Function(String is p){
				aheadSnap:add(item: p);
			});
			readyByScope:get(index: level):each(action: local Function(ReadyRunItem is r){
				rdySnap:add(item: r:item:path);
			});
		});
		if { cpu > 0 || samples > 0 } then {
			ui:totalCpuUs: ui:totalCpuUs + cpu;
			ui:totalRssKb: ui:totalRssKb + rssSum;
			ui:metricSamples: ui:metricSamples + samples;
			if { rssPeak > ui:peakRssKb } then { ui:peakRssKb: rssPeak; }
		}

		# Register slots for items already compiling or already compiled-ready for this scope.
		aheadSnap:each(action: local Function(String is p){
			ui:onStarted(threadIndex: -1, itemPath: p);
		});
		rdySnap:each(action: local Function(String is p){
			ui:onStarted(threadIndex: -1, itemPath: p);
			ui:onCompiledReady(itemPath: p);
		});
	}

	local Function is closeActiveScopeUiUnlocked(){
		if { headless } then { return; }
		if { activeUiHolder:length() > 0 } then {
			local SpecTestUi is ui: activeUiHolder:get(index: 0);
			local Int is wallMs: Time:monotonicMs() - activeScopeStartMs;
			ui:showResults(wallMs: wallMs);
			ui:ui:finish();
			activeUiHolder:clear();
		}
	}

	## Claims the next compiled binary ready to run in the active scope, or an empty item (`idx == -1`).
	Function of ReadyRunItem is nextReadyRun(){
		local ReadyRunItem is res: ();
		Parallel:syncWith(lock: 17, action: {
			if { activeScope <= maxScopeLevel && activeScope < SpecTestScheduler:NUM_SCOPES } then {
				local Array of ReadyRunItem is q: readyByScope:get(index: activeScope);
				if { q:length() > 0 } then {
					res: q:removeAt(index: 0, default: res);
				}
			}
		});
		return res;
	}

	## Claims the next compile index from the unified multi-scope queue, keeping cores busy
	## compiling upcoming scopes while the active scope finishes.
	Function of Int is nextCompileIndex(){
		local Int is res: -1;
		Parallel:syncWith(lock: 17, action: {
			while { res < 0 && nextCompileIdx < compileQueue:length() } {
				local Int is cand: nextCompileIdx;
				nextCompileIdx: nextCompileIdx + 1;
				local WorkItem is wi: compileQueue:get(index: cand);
				if { !skipNormalCompiles || wi:kind == 'negative' || wi:kind == 'negative-case' } then {
					res: cand;
				}
			}
		});
		return res;
	}

	## Returns `true` while any scope still has incomplete suites.
	Function of Boolean is hasPendingWork(){
		local Boolean is pending: false;
		Parallel:syncWith(lock: 17, action: {
			if { activeScope <= maxScopeLevel } then {
				pending: true;
			}
		});
		return pending;
	}

	## Records that [item] started compiling on [threadIndex].
	Function is markStarted(Int is threadIndex, WorkItem is item){
		Parallel:syncWith(lock: 17, action: {
			if { item:scopeLevel != activeScope && item:scopeLevel < SpecTestScheduler:NUM_SCOPES } then {
				inFlightAhead:get(index: item:scopeLevel):add(item: item:path);
			}
		});
		Parallel:syncWith(lock: 77, action: {
			if { item:scopeLevel == activeScope && activeUiHolder:length() > 0 } then {
				activeUiHolder:get(index: 0):onStarted(threadIndex: threadIndex, itemPath: item:path);
			}
		});
	}

	## Enqueues a compiled [rItem] onto its scope's ready-run queue.
	Function is enqueueReadyRun(ReadyRunItem is rItem){
		local Int is lv: rItem:item:scopeLevel;
		Parallel:syncWith(lock: 17, action: {
			if { lv >= 0 && lv < SpecTestScheduler:NUM_SCOPES } then {
				readyByScope:get(index: lv):add(item: rItem);
				local Array of String is ahead: inFlightAhead:get(index: lv);
				local Int is ai: 0;
				while { ai < ahead:length() } {
					if { ahead:get(index: ai) == rItem:item:path } then {
						ahead:removeAt(index: ai, default: '');
						ai: ahead:length();
					} else {
						ai: ai + 1;
					}
				}
			}
		});
		Parallel:syncWith(lock: 77, action: {
			if { lv == activeScope && activeUiHolder:length() > 0 } then {
				activeUiHolder:get(index: 0):onCompiledReady(itemPath: rItem:item:path);
			}
		});
	}

	## Marks [itemPath] as actively running on [threadIndex].
	Function is markRunning(Int is threadIndex, String is itemPath){
		Parallel:syncWith(lock: 77, action: {
			if { activeUiHolder:length() > 0 } then {
				activeUiHolder:get(index: 0):onRunning(threadIndex: threadIndex, itemPath: itemPath);
			}
		});
	}

	## Marks [threadIndex] idle in the active scope UI.
	Function is markWorkerIdle(Int is threadIndex){
		Parallel:syncWith(lock: 77, action: {
			if { activeUiHolder:length() > 0 } then {
				activeUiHolder:get(index: 0):onWorkerIdle(threadIndex: threadIndex);
			}
		});
	}

	## Records CPU and memory metrics attributed to [scopeLevel].
	Function is recordMetrics(Int is scopeLevel, Int is cpuUs, Int is rssKb){
		local Boolean is isActive: false;
		Parallel:syncWith(lock: 17, action: {
			if { scopeLevel == activeScope } then {
				isActive: true;
			} else {
				if { scopeLevel >= 0 && scopeLevel < SpecTestScheduler:NUM_SCOPES } then {
					scopeCpuUs:set(index: scopeLevel, item: scopeCpuUs:get(index: scopeLevel) + cpuUs);
					if { rssKb > 0 } then {
						scopeRssSum:set(index: scopeLevel, item: scopeRssSum:get(index: scopeLevel) + rssKb);
						scopeRssSamples:set(index: scopeLevel, item: scopeRssSamples:get(index: scopeLevel) + 1);
						if { rssKb > scopeRssPeak:get(index: scopeLevel) } then {
							scopeRssPeak:set(index: scopeLevel, item: rssKb);
						}
					}
				}
			}
		});
		if { isActive } then {
			Parallel:syncWith(lock: 77, action: {
				if { activeUiHolder:length() > 0 } then {
					activeUiHolder:get(index: 0):onMetrics(cpuUs: cpuUs, rssKb: rssKb);
				}
			});
		}
	}

	## Records a completed [SuiteResult], buffering future-scope results until their scope
	## becomes active and advancing scopes cleanly when the active scope completes.
	Function is recordResult(SuiteResult is res, ThreadScope is scope){
		local Boolean is forActive: false;
		Parallel:syncWith(lock: 17, action: {
			results:add(item: res);
			local Int is lv: res:scopeLevel;
			if { lv == activeScope } then {
				forActive: true;
			} else {
				if { lv >= 0 && lv < SpecTestScheduler:NUM_SCOPES } then {
					pendingResultsByScope:get(index: lv):add(item: res);
				}
			}
		});
		if { forActive } then {
			Parallel:syncWith(lock: 77, action: {
				:deliverActiveResultUnlocked(res: res, scope: scope);
			});
		}
	}

	local Function is deliverActiveResultUnlocked(SuiteResult is res, ThreadScope is scope){
		if { activeUiHolder:length() > 0 } then {
			activeUiHolder:get(index: 0):onResult(
				name: res:name,
				passed: res:passed,
				_note: res:note,
				expectedTests: res:expectedTests,
				tPassed: res:tPassed,
				tFailed: res:tFailed
			);
		}
		local Boolean is scopeDone: false;
		Parallel:syncWith(lock: 17, action: {
			local Int is done: scopeCompleted:get(index: activeScope) + 1;
			scopeCompleted:set(index: activeScope, item: done);
			if { done >= scopeTotal:get(index: activeScope) } then {
				scopeDone: true;
			}
		});
		while { scopeDone } {
			:closeActiveScopeUiUnlocked();
			local Int is nextLv: maxScopeLevel + 1;
			local Array of SuiteResult is buffered: Array();
			Parallel:syncWith(lock: 17, action: {
				nextLv: :findNextNonEmptyScope(startLevel: activeScope + 1);
				activeScope: nextLv;
				if { nextLv <= maxScopeLevel } then {
					local Array of SuiteResult is pend: pendingResultsByScope:get(index: nextLv);
					pend:each(action: local Function(SuiteResult is pr){
						buffered:add(item: pr);
					});
					pend:clear();
				}
			});
			scopeDone: false;
			if { nextLv <= maxScopeLevel } then {
				:openScopeUiUnlocked(level: nextLv, scope: scope);
				local Int is flushedCount: 0;
				buffered:each(action: local Function(SuiteResult is pr){
					if { activeUiHolder:length() > 0 } then {
						activeUiHolder:get(index: 0):onResult(
							name: pr:name,
							passed: pr:passed,
							_note: pr:note,
							expectedTests: pr:expectedTests,
							tPassed: pr:tPassed,
							tFailed: pr:tFailed
						);
					}
					flushedCount: flushedCount + 1;
				});
				if { flushedCount > 0 } then {
					Parallel:syncWith(lock: 17, action: {
						local Int is done: scopeCompleted:get(index: nextLv) + flushedCount;
						scopeCompleted:set(index: nextLv, item: done);
						if { done >= scopeTotal:get(index: nextLv) } then {
							scopeDone: true;
						}
					});
				}
			}
		}
	}
}
