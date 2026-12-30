#! Package specunit
#! The SpecUnit test runner CLI composition root.
#! Discovers test suites via [TestDiscovery], pipelines compilation across scopes
#! via [SpecTestScheduler] so cores stay busy between scope boundaries, executes
#! compiled binaries in strict scope order, and reports failures with a CI exit code.

Class is SpecUnit{
	replace [String] is namespace: ['specunit'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'core', SpecError],
		['base', 'data', ToolchainConfig],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', ProcessPipe],
		['base', 'sys', as Uri()],
		['base', 'sys', 'thread', [Task, ThreadScope]],
		['specunit', 'coordinator', [SpecTestScheduler, TestDiscovery]],
		['specunit', 'model', [ReadyRunItem, SuiteResult, WorkItem]]
	];

	replace Function of Boolean is SpecErrorHandler(SpecError is error){
		line(color256(code: 203, text: 'specunit: unhandled error: ' . error:toString()));
		exit(status: 1);
		return true;
	}

	local String is timeoutTool: '';
	local Int is maxScopeLevel: 4;
	local String is groupFilter: '';

	local Function of Int is parseScopeArg(String is raw){
		local String is low: raw:trim():toLower();
		if { low == '' || low == 'deep' } then { return 4; }
		if { low == 'surface' } then { return 0; }
		if { low == 'structure' } then { return 1; }
		if { low == 'behavior' } then { return 2; }
		if { low == 'stress' } then { return 3; }
		line(color256(code: 203, text: "specunit: invalid --scope '{{raw}}' (expected surface, structure, behavior, stress, deep)"));
		exit(status: 1);
		return 4;
	}

	local Function of String is normalizeGroupFilter(String is raw){
		local Array of String is out: Array();
		raw:split(delimiter: "\n"):each(action: local Function(String is lineRaw){
			lineRaw:split(delimiter: ','):each(action: local Function(String is seg){
				local String is t: seg:trim();
				if { t != '' } then { out:add(item: t); }
			});
		});
		return out:join(separator: ',');
	}

	## Probes once at startup for GNU `timeout` or Homebrew `gtimeout`.
	## Computes the default worker count from [cores], capped so concurrent
	## `spec` compiler processes stay within 50% of available system memory
	## (~3 GB worst-case peak per chunked worker).
	local Function of Int is defaultWorkerCount(Int is cores){
		local Int is byCores: if({ cores > 2 }, { cores - 2 }, { 1 });
		local Int is availMb: :detectAvailableMemoryMb();
		if { availMb <= 0 } then { return byCores; }
		local Int is budgetMb: availMb / 2;
		local Int is byMem: budgetMb / 3072;
		if { byMem < 1 } then { byMem: 1; }
		return if({ byMem < byCores }, { byMem }, { byCores });
	}

	## Returns available physical memory in MiB (or 0 when unavailable).
	local Function of Int is detectAvailableMemoryMb(){
		local String is os: Process:osName();
		if { os == 'linux' } then {
			local String is info: fileRead(path: '/proc/meminfo', default: '');
			if { info == '' } then { return 0; }
			local Int is availKb: :parseMemInfoKb(text: info, key: 'MemAvailable:');
			if { availKb <= 0 } then { availKb: :parseMemInfoKb(text: info, key: 'MemTotal:'); }
			return availKb / 1024;
		}
		if { os == 'macos' } then {
			local Int is vmMb: :detectMacOsAvailableMemoryMb();
			if { vmMb > 0 } then { return vmMb; }
			local String is out: :captureCmd(command: 'sysctl', args: Array(['-n', 'hw.memsize'])):trim();
			local Int is bytes: out:parseInt(default: 0);
			if { bytes > 0 } then { return bytes / 1048576; }
		}
		if { os == 'windows' } then {
			local String is psCmd: '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory';
			local String is out: :captureCmd(command: 'powershell', args: Array(['-NoProfile', '-Command', psCmd])):trim();
			local Int is availKb: out:parseInt(default: 0);
			if { availKb > 0 } then { return availKb / 1024; }
		}
		return 0;
	}

	local Function of Int is detectMacOsAvailableMemoryMb(){
		local String is vmOut: :captureCmd(command: 'vm_stat', args: Array());
		if { vmOut == '' } then { return 0; }
		local Int is pageSize: 4096;
		local Int is freePages: 0;
		each vmOut:lines() { (String is rawLn)
			local String is ln: rawLn:trim();
			if { ln:contains(needle: 'page size of ') } then {
				local Int is psIdx: ln:indexOf(search: 'page size of ', default: -1);
				if { psIdx >= 0 } then {
					local String is rest: ln:substring(start: psIdx + 13, end: ln:length());
					local Int is sp: rest:indexOf(search: ' ', default: rest:length());
					local Int is parsedPs: rest:substring(start: 0, end: sp):trim():parseInt(default: 0);
					if { parsedPs > 0 } then { pageSize: parsedPs; }
				}
			} else if { ln:startsWith(prefix: 'Pages free:') || ln:startsWith(prefix: 'Pages inactive:') || ln:startsWith(prefix: 'Pages speculative:') } then {
				local Int is colonIdx: ln:indexOf(search: ':', default: -1);
				if { colonIdx >= 0 } then {
					local String is numStr: ln:substring(start: colonIdx + 1, end: ln:length()):trim():sReplaceAll(search: '.', replacement: '');
					freePages: freePages + numStr:parseInt(default: 0);
				}
			}
		}
		if { freePages <= 0 } then { return 0; }
		return (freePages * pageSize) / 1048576;
	}

	local Function of String is captureCmd(String is command, Array of String is args){
		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: command, args: args, cwd: '.') } then { return ''; }
		local String is out: '';
		local Boolean is reading: true;
		while { reading } {
			local String is chunk: pipe:readChunk(maxBytes: 4096);
			if { chunk != '' } then {
				out: out . chunk;
			} else {
				if { !pipe:isAlive() } then { reading: false; }
			}
		}
		pipe:close();
		return out;
	}

	local Function of Int is parseMemInfoKb(String is text, String is key){
		local Int is found: 0;
		each text:lines() { (String is ln)
			if { found == 0 && ln:startsWith(prefix: key) } then {
				local String is rest: ln:substring(start: key:length(), end: ln:length()):trim();
				local Int is sp: rest:indexOf(search: ' ', default: rest:length());
				local String is numStr: rest:substring(start: 0, end: sp):trim();
				found: numStr:parseInt(default: 0);
			}
		}
		return found;
	}

	Function of String is detectTimeoutTool(){
		if { Process:osName() == 'windows' } then { return ''; }
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v timeout >/dev/null 2>&1'])) == 0 } then { return 'timeout'; }
		if { Process:execute(command: 'sh', args: Array(['-c', 'command -v gtimeout >/dev/null 2>&1'])) == 0 } then { return 'gtimeout'; }
		return '';
	}

	replace Function is init(Map of String is _args){
		local Cli is cli: Cli():parseOrExit();

		timeoutTool: :detectTimeoutTool();
		local String is specBin: cli:getString(name: 'spec', default: 'bin/spec');
		if { specBin == '.' || specBin == '' } then { specBin: 'bin/spec'; }
		local String is root: cli:getString(name: 'root', default: '.');
		local String is dirsRaw: cli:getString(name: 'tests');
		local String is srcDirsRaw: cli:getString(name: 'source-dirs');
		local Boolean is useLlvm: cli:getBool(name: 'llvm');
		local Boolean is prettyMode: cli:getBool(name: 'pretty');
		maxScopeLevel: :parseScopeArg(raw: cli:getString(name: 'scope', default: 'deep'));
		groupFilter: :normalizeGroupFilter(raw: cli:getString(name: 'group'));
		local Array of String is srcDirsList: :buildSourceDirList(raw: srcDirsRaw);
		local String is srcDirFlags: :buildSourceDirFlags(raw: srcDirsRaw);
		if { useLlvm } then { srcDirFlags: ' --llvm' . srcDirFlags; }

		local Int is cores: Process:threadCount();
		local Int is threads: if({ cli:has(name: 'threads') }, { cli:getInt(name: 'threads', default: 1) }, { :defaultWorkerCount(cores: cores) });
		if { threads < 1 } then { threads: 1; }
		local Int is timeoutSec: cli:getInt(name: 'timeout', default: 120);
		if { timeoutSec < 5 } then { timeoutSec: 5; }
		local Int is compileTimeoutSec: cli:getInt(name: 'compile-timeout', default: 300);
		if { compileTimeoutSec < 10 } then { compileTimeoutSec: 10; }

		local TestDiscovery is discovery: (maxScopeLevel: maxScopeLevel, groupFilter: groupFilter);
		if { !discovery:scanDirs(dirsRaw: dirsRaw, root: root) } then {
			line(color256(code: 203, text: 'specunit: test directory not found: ' . discovery:missingDir));
			exit(status: 1);
		}
		if { discovery:items:length() == 0 } then {
			line(color256(code: 203, text: 'specunit: no test suites found in: ' . dirsRaw));
			exit(status: 1);
		}

		local Int is totalSuites: discovery:items:length();
		local Int is poolThreads: if({ threads > totalSuites }, { totalSuites }, { threads });
		local Int is compilerThreads: if({ poolThreads > 0 && cores > poolThreads }, { cores / poolThreads }, { 1 });
		local SpecTestScheduler is sched: ();
		sched:configure(
			items: discovery:items,
			maxScopeLevel: maxScopeLevel,
			threads: poolThreads,
			cores: cores,
			prettyMode: prettyMode,
			specBin: specBin
		);

		local Array of Int is nonNegIndices: Array();
		range 0 sched:compileQueue:length() { (Int is qi)
			local WorkItem is wi: sched:compileQueue:get(index: qi);
			if { wi:kind != 'negative' && wi:kind != 'negative-case' } then {
				nonNegIndices:add(item: qi);
			}
		}
		local Boolean is useCompileBatch: nonNegIndices:length() >= 2;
		if { useCompileBatch } then {
			sched:skipNormalCompiles: true;
		}
		local Array of String is workerBucketStrs: Array();
		times poolThreads { (Int is _bi)
			workerBucketStrs:add(item: '');
		}
		if { useCompileBatch } then {
			range 0 nonNegIndices:length() { (Int is ni)
				local Int is bIdx: ni % poolThreads;
				local String is prevB: workerBucketStrs:get(index: bIdx);
				local String is itemIdxStr: nonNegIndices:get(index: ni) as String;
				local String is nextB: if({ prevB == '' }, { itemIdxStr }, { "{{prevB}},{{itemIdxStr}}" });
				workerBucketStrs:set(index: bIdx, item: nextB);
			}
		}
		local String is srcDirsJoined: srcDirsList:join(separator: "\n");

		local <<SpecUnit>> is roRunner: :;
		local >>SpecTestScheduler<< is schedQ: ();
		times poolThreads { (Int is _qi)
			schedQ:push(item: sched);
		}
		ThreadScope:open(body: local Function(ThreadScope is scope){
			sched:openInitialScope(scope: scope);
			local Array of Task is workers: Array();
			times poolThreads { (Int is ti)
				local String is bucketCsv: workerBucketStrs:get(index: ti);
				local Task is wt: scope:spawn(task: local Function(){
					local SpecTestScheduler is wSched: schedQ:pop(default: SpecTestScheduler());
					if { bucketCsv != '' } then {
						roRunner:runCompileBatchForWorker(
							threadIndex: ti,
							sched: wSched,
							scope: scope,
							bucketCsv: bucketCsv,
							specBin: specBin,
							root: root,
							srcDirsJoined: srcDirsJoined,
							srcDirFlags: srcDirFlags,
							useLlvm: useLlvm,
							timeoutSec: timeoutSec,
							compileTimeoutSec: compileTimeoutSec,
							compilerThreads: compilerThreads
						);
					}
					roRunner:runWorkerLoop(
						threadIndex: ti,
						sched: wSched,
						scope: scope,
						specBin: specBin,
						root: root,
						srcDirFlags: srcDirFlags,
						timeoutSec: timeoutSec,
						compileTimeoutSec: compileTimeoutSec,
						compilerThreads: compilerThreads
					);
				});
				workers:add(item: wt);
			}
			scope:awaitAll(group: workers);
		});

		:report(results: sched:results);
	}

	local Function is finishBatchItem(
		SpecTestScheduler is sched,
		ThreadScope is scope,
		WorkItem is item,
		Int is idx,
		String is binPath,
		Int is exitCode,
		String is diag
	){
		if { exitCode == 0 } then {
			sched:enqueueReadyRun(rItem: ReadyRunItem(item: item, idx: idx, binPath: binPath, compileCpuUs: 0, compileRssKb: 0));
		} else {
			local String is note: "compilation failed: {{:firstErrorLine(text: diag)}}";
			sched:recordResult(
				res: SuiteResult(
					suiteName: item:path,
					passed: false,
					note: note,
					report: diag,
					scopeLevel: item:scopeLevel,
					expectedTests: item:expectedTests,
					tPassed: 0,
					tFailed: item:expectedTests
				),
				scope: scope
			);
			:safeRemove(path: binPath);
		}
	}

	local Function of Boolean is handleBatchLine(
		String is ln,
		Int is threadIndex,
		SpecTestScheduler is sched,
		ThreadScope is scope,
		Map of Int is idxBySrc,
		Map of String is binBySrc,
		Map of Boolean is seenDone,
		Array of String is diagHolder
	){
		if { ln:startsWith(prefix: '=== BATCH_ITEM ') && ln:endsWith(suffix: ' ===') } then {
			local String is itemSrc: ln:substring(start: 15, end: ln:length() - 4):trim();
			diagHolder:set(index: 0, item: '');
			if { idxBySrc:has(key: itemSrc) } then {
				local Int is cIdx: idxBySrc:get(key: itemSrc, default: -1);
				sched:markStarted(threadIndex: threadIndex, item: sched:compileQueue:get(index: cIdx));
			}
			return true;
		}
		if { ln:startsWith(prefix: '=== BATCH_RESULT ') && ln:endsWith(suffix: ' ===') } then {
			local String is body: ln:substring(start: 17, end: ln:length() - 4):trim();
			local Array of String is parts: body:split(delimiter: ' ');
			if { parts:length() < 2 } then { return true; }
			local String is codeStr: parts:get(index: parts:length() - 1):trim();
			local Int is resCode: if({ codeStr == '0' }, { 0 }, { 1 });
			local Array of String is pathParts: Array();
			range 0 parts:length() - 1 { (Int is pi)
				pathParts:add(item: parts:get(index: pi));
			}
			local String is resSrc: pathParts:join(separator: ' '):trim();
			if { !idxBySrc:has(key: resSrc) || seenDone:has(key: resSrc) } then { return true; }
			seenDone:set(key: resSrc, value: true);
			local Int is rIdx: idxBySrc:get(key: resSrc, default: -1);
			:finishBatchItem(
				sched: sched,
				scope: scope,
				item: sched:compileQueue:get(index: rIdx),
				idx: rIdx,
				binPath: binBySrc:get(key: resSrc, default: ''),
				exitCode: resCode,
				diag: diagHolder:get(index: 0)
			);
			sched:markWorkerIdle(threadIndex: threadIndex);
			diagHolder:set(index: 0, item: '');
			return true;
		}
		if { ln != '' } then {
			local String is prev: diagHolder:get(index: 0);
			diagHolder:set(index: 0, item: "{{prev}}{{ln}}\n");
		}
		return false;
	}

	local Function is waitForMemoryBudget(Int is threadIndex, Int is minAvailMb){
		if { threadIndex == 0 || minAvailMb <= 0 } then { return; }
		local Int is waitedMs: 0;
		while { waitedMs < 60000 } {
			local Int is curAvail: :detectAvailableMemoryMb();
			if { curAvail <= 0 || curAvail >= minAvailMb } then { return; }
			Process:sleep(milliseconds: 250);
			waitedMs: waitedMs + 250;
		}
	}

	local Function is drainBatchOutBuf(
		String is outBuf,
		Int is threadIndex,
		SpecTestScheduler is sched,
		ThreadScope is scope,
		Map of Int is idxBySrc,
		Map of String is binBySrc,
		Map of Boolean is seenDone,
		Array of String is diagHolder,
		Array of String is currentSrcHolder,
		Array of Int is lastProgressHolder,
		Boolean is flushRemainder
	){
		local String is cur: outBuf;
		local Int is nl: cur:indexOf(search: "\n");
		while { nl >= 0 } {
			local String is ln: cur:substring(start: 0, end: nl):trim();
			cur: cur:substring(start: nl + 1, end: cur:length());
			if { ln:startsWith(prefix: '=== BATCH_ITEM ') && ln:endsWith(suffix: ' ===') } then {
				currentSrcHolder:set(index: 0, item: ln:substring(start: 15, end: ln:length() - 4):trim());
			}
			if { :handleBatchLine(
				ln: ln, threadIndex: threadIndex, sched: sched, scope: scope,
				idxBySrc: idxBySrc, binBySrc: binBySrc, seenDone: seenDone, diagHolder: diagHolder
			) } then {
				lastProgressHolder:set(index: 0, item: Process:clockMs());
				if { ln:startsWith(prefix: '=== BATCH_RESULT ') } then {
					currentSrcHolder:set(index: 0, item: '');
				}
			}
			nl: cur:indexOf(search: "\n");
		}
		if { flushRemainder && cur:trim() != '' } then {
			:handleBatchLine(
				ln: cur:trim(), threadIndex: threadIndex, sched: sched, scope: scope,
				idxBySrc: idxBySrc, binBySrc: binBySrc, seenDone: seenDone, diagHolder: diagHolder
			);
			cur: '';
		}
		diagHolder:set(index: 1, item: cur);
	}

	local Function is runCompileBatchForWorker(
		Int is threadIndex,
		SpecTestScheduler is sched,
		ThreadScope is scope,
		String is bucketCsv,
		String is specBin,
		String is root,
		String is srcDirsJoined,
		String is srcDirFlags,
		Boolean is useLlvm,
		Int is timeoutSec,
		Int is compileTimeoutSec: 300,
		Int is compilerThreads: 1
	){
		local Array of Int is bucket: Array();
		each bucketCsv:split(delimiter: ',') { (String is sIdx)
			local String is t: sIdx:trim();
			if { t != '' } then { bucket:add(item: t as Int); }
		}
		local Int is baseAvailMb: :detectAvailableMemoryMb();
		local Int is minAvailMb: baseAvailMb / 2;
		local Int is chunkSize: 4;
		local Int is offset: 0;
		local Int is chunkId: 0;
		while { offset < bucket:length() } {
			local Array of Int is chunk: Array();
			local Int is endIdx: offset + chunkSize;
			if { endIdx > bucket:length() } then { endIdx: bucket:length(); }
			range offset endIdx { (Int is bi)
				chunk:add(item: bucket:get(index: bi));
			}
			:waitForMemoryBudget(threadIndex: threadIndex, minAvailMb: minAvailMb);
			:runCompileBatchChunk(
				threadIndex: threadIndex, chunkId: chunkId, sched: sched, scope: scope,
				bucket: chunk, specBin: specBin, root: root, srcDirsJoined: srcDirsJoined, srcDirFlags: srcDirFlags,
				useLlvm: useLlvm, timeoutSec: timeoutSec, compileTimeoutSec: compileTimeoutSec, compilerThreads: compilerThreads
			);
			# Drain ready compiled binaries between chunks (never while a batch pipe is open).
			local ReadyRunItem is rItem: sched:nextReadyRun();
			while { rItem:idx >= 0 } {
				sched:markRunning(threadIndex: threadIndex, itemPath: rItem:item:path);
				:executeReadyItem(sched: sched, scope: scope, rItem: rItem, specBin: specBin, root: root, timeoutSec: timeoutSec);
				sched:markWorkerIdle(threadIndex: threadIndex);
				rItem: sched:nextReadyRun();
			}
			offset: endIdx;
			chunkId: chunkId + 1;
		}
	}

	local Function is recoverUnfinishedBatchItems(
		Int is threadIndex,
		SpecTestScheduler is sched,
		ThreadScope is scope,
		Array of Int is bucket,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is compileTimeoutSec,
		Int is compilerThreads,
		Map of String is binBySrc,
		Map of Boolean is seenDone,
		String is currentSrc,
		String is failDiag
	){
		local Boolean is failedBlamed: false;
		range 0 bucket:length() { (Int is bi)
			local Int is idx: bucket:get(index: bi);
			local WorkItem is item: sched:compileQueue:get(index: idx);
			local String is src: :resolveItemPath(root: root, relOrAbs: item:path);
			if { !seenDone:has(key: src) } then {
				local Boolean is isCulprit: (currentSrc != '' && src == currentSrc) || (currentSrc == '' && !failedBlamed);
				if { isCulprit } then {
					failedBlamed: true;
					:finishBatchItem(
						sched: sched, scope: scope, item: item, idx: idx,
						binPath: binBySrc:get(key: src, default: ''), exitCode: 1, diag: failDiag
					);
				} else {
					# Re-run unstarted items in isolated compiler processes so one failure never cascades.
					sched:markStarted(threadIndex: threadIndex, item: item);
					:compileItem(
						sched: sched, scope: scope, item: item, idx: idx,
						specBin: specBin, root: root, srcDirFlags: srcDirFlags,
						timeoutSec: compileTimeoutSec, compilerThreads: compilerThreads
					);
					sched:markWorkerIdle(threadIndex: threadIndex);
				}
			}
		}
	}

	local Function is runCompileBatchChunk(
		Int is threadIndex,
		Int is chunkId,
		SpecTestScheduler is sched,
		ThreadScope is scope,
		Array of Int is bucket,
		String is specBin,
		String is root,
		String is srcDirsJoined,
		String is srcDirFlags,
		Boolean is useLlvm,
		Int is timeoutSec,
		Int is compileTimeoutSec: 300,
		Int is compilerThreads: 1
	){
		local Array of String is srcDirsList: if({ srcDirsJoined != '' }, { srcDirsJoined:split(delimiter: "\n") }, { Array() });
		local String is exeSuffix: if({ Process:osName() == 'windows' }, { '.exe' }, { '.bin' });
		local Array of String is batchLines: Array();
		local Map of Int is idxBySrc: Map();
		local Map of String is binBySrc: Map();
		local Map of Boolean is seenDone: Map();
		range 0 bucket:length() { (Int is bi)
			local Int is idx: bucket:get(index: bi);
			local WorkItem is item: sched:compileQueue:get(index: idx);
			local String is src: :resolveItemPath(root: root, relOrAbs: item:path);
			local String is bin: :workPath(suffix: exeSuffix, idx: idx, stem: :fileStem(path: item:path));
			batchLines:add(item: "{{src}}\t{{bin}}");
			idxBySrc:set(key: src, value: idx);
			binBySrc:set(key: src, value: bin);
		}
		local String is tmpDir: Uri:systemTempDir();
		local String is batchFile: "{{tmpDir}}/specunit_batch_{{Process:getPid()}}_{{threadIndex}}_{{chunkId}}.txt";
		local String is batchBody: batchLines:join(separator: "\n");
		File:fileWrite(path: batchFile, content: "{{batchBody}}\n");

		local Array of String is args: Array(['--quiet', '--threads', "{{compilerThreads}}", '--plugin', 'specobj', '--plugin', 'specstruct']);
		if { useLlvm } then { args:add(item: '--llvm'); }
		each srcDirsList { (String is sd)
			if { :isCacheableLibDir(dir: sd) } then {
				args:add(item: '--lib-dir');
			} else {
				args:add(item: '-s');
			}
			args:add(item: sd);
		}
		args:add(item: '--compile-batch');
		args:add(item: batchFile);

		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: specBin, args: args, cwd: root) } then {
			:safeRemove(path: batchFile);
			:recoverUnfinishedBatchItems(
				threadIndex: threadIndex, sched: sched, scope: scope, bucket: bucket,
				specBin: specBin, root: root, srcDirFlags: srcDirFlags,
				compileTimeoutSec: compileTimeoutSec, compilerThreads: compilerThreads,
				binBySrc: binBySrc, seenDone: seenDone, currentSrc: '',
				failDiag: "failed to spawn batch compiler: {{specBin}}"
			);
			sched:markWorkerIdle(threadIndex: threadIndex);
			return;
		}
		local Array of String is diagHolder: Array(['', '']);
		local Array of String is currentSrcHolder: Array(['']);
		local Array of Int is lastProgressHolder: Array([Process:clockMs()]);
		local Int is itemTimeoutMs: compileTimeoutSec * 1000;
		local Boolean is timedOut: false;
		local Boolean is alive: true;
		while { alive } {
			local String is outChunk: pipe:readChunk(maxBytes: 4096);
			local String is errChunk: pipe:readErrChunk(maxBytes: 4096);
			if { errChunk != '' } then { diagHolder:set(index: 0, item: diagHolder:get(index: 0) . errChunk); }
			local Boolean is didWork: outChunk != '' || errChunk != '';
			if { outChunk != '' } then {
				:drainBatchOutBuf(
					outBuf: diagHolder:get(index: 1) . outChunk, threadIndex: threadIndex, sched: sched, scope: scope,
					idxBySrc: idxBySrc, binBySrc: binBySrc, seenDone: seenDone,
					diagHolder: diagHolder, currentSrcHolder: currentSrcHolder, lastProgressHolder: lastProgressHolder,
					flushRemainder: false
				);
			}
			if { !didWork && !pipe:isAlive() } then {
				alive: false;
			} else if { Process:clockMs() - lastProgressHolder:get(index: 0) > itemTimeoutMs } then {
				timedOut: true;
				alive: false;
			} else if { !didWork } then {
				Process:sleep(milliseconds: 5);
			}
		}
		if { !timedOut } then {
			local String is tailOut: pipe:readChunk(maxBytes: 16384);
			local String is tailErr: pipe:readErrChunk(maxBytes: 16384);
			if { tailErr != '' } then { diagHolder:set(index: 0, item: diagHolder:get(index: 0) . tailErr); }
			:drainBatchOutBuf(
				outBuf: diagHolder:get(index: 1) . tailOut, threadIndex: threadIndex, sched: sched, scope: scope,
				idxBySrc: idxBySrc, binBySrc: binBySrc, seenDone: seenDone,
				diagHolder: diagHolder, currentSrcHolder: currentSrcHolder, lastProgressHolder: lastProgressHolder,
				flushRemainder: true
			);
		}
		pipe:close();
		:safeRemove(path: batchFile);
		local String is failDiag: if(
			{ timedOut },
			{ "batch compilation timed out after {{compileTimeoutSec}}s (killed)\n{{diagHolder:get(index: 0)}}" },
			{ diagHolder:get(index: 0) }
		);
		:recoverUnfinishedBatchItems(
			threadIndex: threadIndex, sched: sched, scope: scope, bucket: bucket,
			specBin: specBin, root: root, srcDirFlags: srcDirFlags,
			compileTimeoutSec: compileTimeoutSec, compilerThreads: compilerThreads,
			binBySrc: binBySrc, seenDone: seenDone, currentSrc: currentSrcHolder:get(index: 0),
			failDiag: failDiag
		);
		sched:markWorkerIdle(threadIndex: threadIndex);
	}

	local Function is runWorkerLoop(
		Int is threadIndex,
		SpecTestScheduler is sched,
		ThreadScope is scope,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is timeoutSec,
		Int is compileTimeoutSec,
		Int is compilerThreads: 1
	){
		local Boolean is keepGoing: true;
		while { keepGoing } {
			# Running compiled tests in the active scope always takes priority over compiling.
			local ReadyRunItem is rItem: sched:nextReadyRun();
			if { rItem:idx >= 0 } then {
				sched:markRunning(threadIndex: threadIndex, itemPath: rItem:item:path);
				:executeReadyItem(sched: sched, scope: scope, rItem: rItem, specBin: specBin, root: root, timeoutSec: timeoutSec);
				sched:markWorkerIdle(threadIndex: threadIndex);
			} else {
				# Keep cores fed by compiling the next item from the unified multi-scope queue.
				local Int is idx: sched:nextCompileIndex();
				if { idx >= 0 } then {
					local WorkItem is item: sched:compileQueue:get(index: idx);
					sched:markStarted(threadIndex: threadIndex, item: item);
					:compileItem(
						sched: sched,
						scope: scope,
						item: item,
						idx: idx,
						specBin: specBin,
						root: root,
						srcDirFlags: srcDirFlags,
						timeoutSec: compileTimeoutSec,
						compilerThreads: compilerThreads
					);
					sched:markWorkerIdle(threadIndex: threadIndex);
				} else {
					if { sched:hasPendingWork() } then {
						Process:sleep(milliseconds: 10);
					} else {
						keepGoing: false;
					}
				}
			}
		}
	}

	Function of Array of String is buildSourceDirList(String is raw){
		local Array of String is dirs: Array();
		if { raw != '' } then {
			raw:split(delimiter: ','):each(action: local Function(String is seg){
				local String is sd: seg:trim();
				if { sd != '' } then { dirs:add(item: sd); }
			});
		}
		local Array of String is mDirs: ToolchainConfig:manifestSourceDirs(projectDir: '.');
		each mDirs { (String is md)
			if { !dirs:contains(search: md) } then { dirs:add(item: md); }
		}
		if { !ToolchainConfig:hasStdlibDir(sourceDirs: dirs) } then {
			local String is stdDir: ToolchainConfig:resolveStdlibDir(projectDir: '.');
			if { stdDir == '' && ToolchainConfig:isStdlibDir(dir: 'stdlib/src') } then { stdDir: 'stdlib/src'; }
			if { stdDir != '' } then { dirs:add(item: stdDir); }
		}
		if { !ToolchainConfig:hasSpecUnitDir(sourceDirs: dirs) } then {
			local String is unitDir: ToolchainConfig:resolveSpecUnitDir(projectDir: '.');
			if { unitDir == '' && ToolchainConfig:isSpecUnitDir(dir: 'utilities/specunit/src') } then { unitDir: 'utilities/specunit/src'; }
			if { unitDir != '' } then { dirs:add(item: unitDir); }
		}
		local Boolean is hasTooling: false;
		each dirs { (String is d)
			if { ToolchainConfig:isToolingDir(dir: d) } then { hasTooling: true; }
		}
		if { !hasTooling } then {
			local String is toolDir: ToolchainConfig:resolveToolingDir(projectDir: '.');
			if { toolDir == '' && ToolchainConfig:isToolingDir(dir: 'tooling/src') } then { toolDir: 'tooling/src'; }
			if { toolDir != '' } then { dirs:add(item: toolDir); }
		}
		local Boolean is hasCompiler: false;
		each dirs { (String is d)
			if { ToolchainConfig:isCompilerDir(dir: d) } then { hasCompiler: true; }
		}
		if { !hasCompiler && ToolchainConfig:isCompilerDir(dir: 'compiler/src') } then {
			dirs:add(item: 'compiler/src');
		}
		return dirs;
	}

	Function of Boolean is isCacheableLibDir(String is dir){
		return ToolchainConfig:isSpecUnitDir(dir: dir)
			|| ToolchainConfig:isToolingDir(dir: dir)
			|| ToolchainConfig:isCompilerDir(dir: dir);
	}

	Function of String is buildSourceDirFlags(String is raw){
		local Array of String is dirs: :buildSourceDirList(raw: raw);
		local Array of String is flags: Array();
		each dirs { (String is sd)
			local String is flag: if({ :isCacheableLibDir(dir: sd) }, { '--lib-dir' }, { '-s' });
			flags:add(item: "{{flag}} \"{{sd}}\"");
		}
		return if({ flags:length() > 0 }, { " " . flags:join(separator: ' ') }, { '' });
	}

	local Function of String is resolveItemPath(String is root, String is relOrAbs){
		if { relOrAbs:startsWith(prefix: '/') || (relOrAbs:length() >= 2 && relOrAbs:substring(start: 1, end: 2) == ':') } then {
			return relOrAbs;
		}
		return root . '/' . relOrAbs;
	}

	local Function of String is withTimeout(String is cmd, Int is timeoutSec){
		if { timeoutTool == '' } then { return cmd; }
		return "{{timeoutTool}} --kill-after=5 {{timeoutSec}}s {{cmd}}";
	}

	## Runs [shellCmd] via `sh -c`, using `Process:measure` when external `timeout`/`gtimeout`
	## is available, or a Spec-native `ProcessPipe` wall-clock deadline fallback on macOS/Windows
	## so no subprocess can hang indefinitely.
	local Function of Map of String is runShellWithTimeout(String is shellCmd, Int is timeoutSec){
		if { timeoutTool != '' || timeoutSec <= 0 } then {
			return Process:measure(command: 'sh', args: Array(['-c', shellCmd]));
		}
		local Map of String is res: Map();
		local ProcessPipe is pipe: ();
		if { !pipe:spawn(command: 'sh', args: Array(['-c', shellCmd]), cwd: '.') } then {
			res:set(key: 'exit', value: '-1');
			return res;
		}
		local Int is deadlineMs: Process:clockMs() + (timeoutSec * 1000);
		while { pipe:isAlive() } {
			pipe:readChunk(maxBytes: 4096);
			pipe:readErrChunk(maxBytes: 4096);
			if { Process:clockMs() > deadlineMs } then {
				pipe:close();
				res:set(key: 'exit', value: '124');
				return res;
			}
			Process:sleep(milliseconds: 25);
		}
		local Int is rc: pipe:exitCode();
		pipe:close();
		res:set(key: 'exit', value: "{{rc}}");
		return res;
	}

	## Counts the `[PASS]`/`[FAIL]` rows of a suite binary's report table in [out],
	## bare or inside the Cleo box border (`│ [PASS] ...`). Returns `[passed, failed]`.
	Function of [Int] is countReportTests(String is out){
		local Int is p: 0;
		local Int is f: 0;
		out:split(delimiter: "\n"):each(action: local Function(String is ln){
			if { ln:startsWith(prefix: '[PASS] ') || ln:startsWith(prefix: '│ [PASS] ') } then {
				p: p + 1;
			} else {
				if { ln:startsWith(prefix: '[FAIL] ') || ln:startsWith(prefix: '│ [FAIL] ') } then { f: f + 1; }
			}
		});
		return [p, f];
	}

	local Function is compileItem(
		SpecTestScheduler is sched,
		ThreadScope is scope,
		WorkItem is item,
		Int is idx,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is timeoutSec,
		Int is compilerThreads: 1
	){
		if { item:kind == 'negative' || item:kind == 'negative-case' } then {
			:runNegative(
				sched: sched, scope: scope, item: item, idx: idx, specBin: specBin,
				root: root, srcDirFlags: srcDirFlags, timeoutSec: timeoutSec, compilerThreads: compilerThreads
			);
			return;
		}
		local String is src: :resolveItemPath(root: root, relOrAbs: item:path);
		local String is exeSuffix: if({ Process:osName() == 'windows' }, { '.exe' }, { '.bin' });
		local String is bin: :workPath(suffix: exeSuffix, idx: idx, stem: :fileStem(path: item:path));
		local String is compileOut: bin . '.compile';
		local String is compileCmd: :withTimeout(
			cmd: "\"{{specBin}}\" --quiet --threads {{compilerThreads}} --plugin specobj --plugin specstruct{{srcDirFlags}} -i \"{{src}}\" -o \"{{bin}}\"",
			timeoutSec: timeoutSec
		);
		local String is cShellCmd: 'cd "' . root . '" && ' . compileCmd . ' > "' . compileOut . '" 2>&1';
		local Map of String is cRes: :runShellWithTimeout(shellCmd: cShellCmd, timeoutSec: timeoutSec);
		local Int is cStatus: cRes:getInt(key: 'exit', default: -1);
		local Int is cCpu: cRes:getInt(key: 'cpu_us', default: 0);
		local Int is cRss: cRes:getInt(key: 'rss_kb', default: 0);
		if { cStatus != 0 } then {
			sched:recordMetrics(scopeLevel: item:scopeLevel, cpuUs: cCpu, rssKb: cRss);
			local String is diag: fileRead(path: compileOut, default: '');
			local String is note: if(
				{ cStatus == 124 || cStatus == 137 },
				{ "compilation timed out after {{timeoutSec}}s (killed)" },
				{ "compilation failed: {{:firstErrorLine(text: diag)}}" }
			);
			sched:recordResult(
				res: SuiteResult(
					suiteName: item:path,
					passed: false,
					note: note,
					report: diag,
					scopeLevel: item:scopeLevel,
					expectedTests: item:expectedTests,
					tPassed: 0,
					tFailed: item:expectedTests
				),
				scope: scope
			);
			:safeRemove(path: compileOut);
			:safeRemove(path: bin);
			return;
		}
		:safeRemove(path: compileOut);
		sched:enqueueReadyRun(rItem: ReadyRunItem(item: item, idx: idx, binPath: bin, compileCpuUs: cCpu, compileRssKb: cRss));
	}

	local Function is executeReadyItem(
		SpecTestScheduler is sched,
		ThreadScope is scope,
		ReadyRunItem is rItem,
		String is specBin,
		String is root,
		Int is timeoutSec
	){
		local WorkItem is item: rItem:item;
		local String is bin: rItem:binPath;
		local String is runOut: bin . '.out';
		local String is runCmd: :withTimeout(cmd: '"' . bin . '"', timeoutSec: timeoutSec);
		local String is envPrefix: "export SPEC_BIN=\"{{specBin}}\" && export SPECUNIT_MAX_SCOPE=\"{{maxScopeLevel}}\"";
		if { groupFilter != '' } then {
			envPrefix: "{{envPrefix}} && export SPECUNIT_GROUP=\"{{groupFilter}}\"";
		}
		local String is rShellCmd: "cd \"{{root}}\" && {{envPrefix}} && {{runCmd}} < /dev/null > \"{{runOut}}\" 2>&1";
		local Map of String is rRes: :runShellWithTimeout(shellCmd: rShellCmd, timeoutSec: timeoutSec);
		local Int is rStatus: rRes:getInt(key: 'exit', default: -1);
		local Int is totalCpu: rItem:compileCpuUs + rRes:getInt(key: 'cpu_us', default: 0);
		local Int is rRss: rRes:getInt(key: 'rss_kb', default: 0);
		local Int is maxRss: if({ rRss > rItem:compileRssKb }, { rRss }, { rItem:compileRssKb });
		sched:recordMetrics(scopeLevel: item:scopeLevel, cpuUs: totalCpu, rssKb: maxRss);
		local String is out: fileRead(path: runOut, default: '');
		local Boolean is timedOut: rStatus == 124 || rStatus == 137;
		local Boolean is passed: true;
		local String is note: '';
		local Int is tPassed: 0;
		local Int is tFailed: 0;
		if { item:kind == 'run-fail' } then {
			if { timedOut } then {
				passed: false;
				note: "timed out after {{timeoutSec}}s (killed)";
			} else {
				if { rStatus == 0 } then {
					passed: false;
					note: 'exited 0 but must fail';
				} else {
					if { !:allPresent(text: out, expect: item:expect) } then {
						passed: false;
						note: 'missing expected run diagnostic';
					}
				}
			}
			tPassed: if({ passed }, { 1 }, { 0 });
			tFailed: if({ passed }, { 0 }, { 1 });
		} else {
			passed: rStatus == 0;
			local [Int] is counts: :countReportTests(out: out);
			tPassed: counts:get(index: 0);
			tFailed: counts:get(index: 1);
			if { timedOut } then {
				passed: false;
				note: "timed out after {{timeoutSec}}s (killed)";
			} else {
				if { passed && !out:contains(needle: 'SpecUnit') } then {
					passed: false;
					note: 'exited 0 but produced no SpecUnit report table';
				}
				# Discovery only schedules a suite with a class in scope, so a clean
				# exit that ran no tests means the binary filtered everything out.
				if { passed && note == '' && tPassed + tFailed == 0 && item:expectedTests > 0 } then {
					passed: false;
					note: "exited 0 but ran no tests (expected {{item:expectedTests}})";
				}
				if { !passed && note == '' } then {
					note: "exit {{rStatus}} — {{:firstLine(text: out)}}";
				}
			}
		}
		sched:recordResult(
			res: SuiteResult(
				suiteName: item:path,
				passed: passed,
				note: note,
				report: out,
				scopeLevel: item:scopeLevel,
				expectedTests: item:expectedTests,
				tPassed: tPassed,
				tFailed: tFailed
			),
			scope: scope
		);
		:safeRemove(path: bin);
		:safeRemove(path: runOut);
	}

	local Function is runNegative(
		SpecTestScheduler is sched,
		ThreadScope is scope,
		WorkItem is item,
		Int is idx,
		String is specBin,
		String is root,
		String is srcDirFlags,
		Int is timeoutSec,
		Int is compilerThreads: 1
	){
		local String is src: '';
		local Boolean is tempSrc: false;
		if { item:kind == 'negative-case' } then {
			src: :workPath(suffix: '.spec', idx: idx, stem: 'negcase');
			fileWriteResult(path: src, content: item:inlineSource):isOk();
			tempSrc: true;
		} else {
			src: :resolveItemPath(root: root, relOrAbs: item:path);
		}
		local String is compileOut: :workPath(suffix: '.compile', idx: idx, stem: :fileStem(path: item:path));
		local String is compileCmd: :withTimeout(
			cmd: "\"{{specBin}}\" --quiet --threads {{compilerThreads}} --plugin specobj --plugin specstruct{{srcDirFlags}} -i \"{{src}}\" -o \"/dev/null\"",
			timeoutSec: timeoutSec
		);
		local String is cShellCmd: 'cd "' . root . '" && ' . compileCmd . ' > "' . compileOut . '" 2>&1';
		local Map of String is cRes: :runShellWithTimeout(shellCmd: cShellCmd, timeoutSec: timeoutSec);
		local Int is cStatus: cRes:getInt(key: 'exit', default: -1);
		sched:recordMetrics(scopeLevel: item:scopeLevel, cpuUs: cRes:getInt(key: 'cpu_us', default: 0), rssKb: cRes:getInt(key: 'rss_kb', default: 0));
		local String is cText: fileRead(path: compileOut, default: '');
		local Boolean is passed: true;
		local String is note: '';
		if { cStatus == 124 || cStatus == 137 } then {
			passed: false;
			note: "compilation timed out after {{timeoutSec}}s (killed)";
		} else {
			if { cStatus == 0 } then {
				passed: false;
				note: 'compilation succeeded but must fail';
			} else {
				if { !:allPresent(text: cText, expect: item:expect) } then {
					passed: false;
					note: 'missing expected diagnostic';
				}
			}
		}
		local Int is tp: if({ passed }, { 1 }, { 0 });
		local Int is tf: if({ passed }, { 0 }, { 1 });
		sched:recordResult(
			res: SuiteResult(
				suiteName: item:path,
				passed: passed,
				note: note,
				report: cText,
				scopeLevel: item:scopeLevel,
				expectedTests: 1,
				tPassed: tp,
				tFailed: tf
			),
			scope: scope
		);
		:safeRemove(path: compileOut);
		if { tempSrc } then { :safeRemove(path: src); }
	}

	local Function is safeRemove(String is path){
		if { path == '' || !File:fileExists(path: path) } then { return; }
		fileRemove(path: path);
	}

	local Function of String is workPath(String is suffix, Int is idx, String is stem){
		return "{{Uri:systemTempDir()}}/specrun_{{Process:getPid()}}_{{idx}}_{{stem}}{{suffix}}";
	}

	local Function is report(Array of SuiteResult is results){
		local Int is failed: 0;
		results:each(action: local Function(SuiteResult is r){
			if { !r:passed } then { failed: failed + 1; }
		});
		if { failed > 0 } then {
			line('');
			line(bold() . color256(code: 203, text: '== Failures =='));
			results:each(action: local Function(SuiteResult is r){
				if { !r:passed } then {
					line(color256(code: 203, text: "[FAIL] {{r:name}}  {{r:note}}"));
					if { r:report != '' } then {
						line(color256(code: 203, text: r:report));
					}
				}
			});
		}
		exit(status: if({ failed > 0 }, { 1 }, { 0 }));
	}

	local Function of Boolean is allPresent(String is text, [String] is expect){
		local Boolean is all: true;
		each expect { (String is msg)
			if { !text:contains(needle: msg) } then { all: false; }
		}
		return all;
	}

	local Function of String is firstLine(String is text){
		if { text == '' } then { return ''; }
		local Int is nl: text:indexOf(search: "\n", default: text:length());
		return text:substring(start: 0, end: nl);
	}

	local Function of String is firstErrorLine(String is text){
		if { text == '' } then { return ''; }
		local String is fallback: '';
		local Array of String is lines: text:split(delimiter: "\n");
		each lines { (String is rawLine)
			local String is line: rawLine:trim();
			if { line != '' } then {
				if { fallback == '' } then { fallback: line; }
				if {
					line:contains(needle: 'error:')
					|| line:contains(needle: 'undefined reference')
					|| line:contains(needle: 'ld:')
					|| line:contains(needle: 'ld.lld:')
				} then {
					return line;
				}
			}
		}
		return fallback;
	}

	local Function of String is fileStem(String is path){
		local Array of String is segs: path:split(delimiter: '/');
		local String is base: segs:get(index: segs:length() - 1);
		local Array of String is parts: base:split(delimiter: '.');
		return parts:get(index: 0);
	}
}
