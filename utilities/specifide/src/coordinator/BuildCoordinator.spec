#! Package specifide:coordinator
#! Feature coordinator driving the dockable `Build` tab from headless NDJSON [BuildEvent]s.

## Implements [IBuildCoordinator] over [IBuildServicePort], coalescing high-frequency events onto UI frames.
Class of IBuildCoordinator is BuildCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, StringListEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [
			IBuildCoordinator, IBuildServicePort, IIdeHost, NoOpBuildServicePort, NoOpIdeHost
		]],
		['specifide', 'model', [BuildDiagnostic, BuildEvent, BuildLaunchPlan]],
		['specifide', 'util', IdeStrings]
	];

	local IBuildServicePort is service: NoOpBuildServicePort();
	local IIdeHost is host: NoOpIdeHost();
	local Function(String, Int) is onOpenDiagnosticCb: local Function(String is _file, Int is _line){};
	local Function(Boolean, BuildLaunchPlan) is onBuildCompleteCb: local Function(Boolean is _ok, BuildLaunchPlan is _plan){};
	local Function() is onRequestBuildCb: local Function(){};

	local BuildLaunchPlan is lastPlan: ();
	local Boolean is hasLastPlan: false;
	local Boolean is completionNotified: false;
	local Int is curStageN: 0;
	local Int is curStageTotal: 6;
	local Float is maxProgress: 0.0;
	local Array of String is passLines: Array();
	local Array of BuildDiagnostic is diagnostics: Array();
	local Array of String is rawRing: Array();

	local BoolEmitter is runningEm: (initial: false);
	local TextEmitter is statusEm: (initial: IdeStrings:BUILD_STATUS_IDLE);
	local FloatEmitter is progressEm: (initial: 0.0);
	local TextEmitter is stageEm: (initial: '');
	local TextEmitter is itemEm: (initial: '');
	local TextEmitter is metricsEm: (initial: IdeStrings:BUILD_METRICS_IDLE);
	local TextEmitter is passesEm: (initial: '');
	local TextEmitter is summaryEm: (initial: '');
	local StringListEmitter is diagLabelsEm: (initial: []);
	local BoolEmitter is hasDiagEm: (initial: false);
	local TextEmitter is rawLogEm: (initial: '');
	local BoolEmitter is rawVisEm: (initial: false);

	## Initializes [BuildCoordinator] with injected [service], [host], and callbacks.
	replace Function is init(
		IBuildServicePort is service: NoOpBuildServicePort(),
		IIdeHost is host: NoOpIdeHost(),
		Function(String, Int) is onOpenDiagnostic: local Function(String is _file, Int is _line){},
		Function(Boolean, BuildLaunchPlan) is onBuildComplete: local Function(Boolean is _ok, BuildLaunchPlan is _plan){},
		Function() is onRequestBuild: local Function(){}
	){
		:service: service;
		:host: host;
		onOpenDiagnosticCb: onOpenDiagnostic;
		onBuildCompleteCb: onBuildComplete;
		onRequestBuildCb: onRequestBuild;
	}

	## Stops any running build and releases callbacks during teardown.
	Function is destroy(){
		service:stop();
		host: NoOpIdeHost();
		onOpenDiagnosticCb: local Function(String is _file, Int is _line){};
		onBuildCompleteCb: local Function(Boolean is _ok, BuildLaunchPlan is _plan){};
		onRequestBuildCb: local Function(){};
	}

	replace Function of BoolEmitter is running(){ runningEm }
	replace Function of TextEmitter is statusText(){ statusEm }
	replace Function of FloatEmitter is progress(){ progressEm }
	replace Function of TextEmitter is stageLabel(){ stageEm }
	replace Function of TextEmitter is activeItemText(){ itemEm }
	replace Function of TextEmitter is metricsText(){ metricsEm }
	replace Function of TextEmitter is passesText(){ passesEm }
	replace Function of TextEmitter is summaryText(){ summaryEm }
	replace Function of StringListEmitter is diagnosticLabels(){ diagLabelsEm }
	replace Function of BoolEmitter is hasDiagnostics(){ hasDiagEm }
	replace Function of TextEmitter is rawLogText(){ rawLogEm }
	replace Function of BoolEmitter is rawLogVisible(){ rawVisEm }

	## Starts executing [plan] via the headless [IBuildServicePort].
	Function is startPlan(BuildLaunchPlan is plan){
		lastPlan: plan;
		hasLastPlan: true;
		completionNotified: false;
		passLines: Array();
		diagnostics: Array();
		rawRing: Array();

		runningEm:emit(value: true);
		statusEm:emit(value: "Building {{plan:title}}");
		curStageN: 1;
		curStageTotal: 6;
		maxProgress: 0.02;
		progressEm:emit(value: 0.02);
		stageEm:emit(value: 'Starting build...');
		itemEm:emit(value: '');
		metricsEm:emit(value: IdeStrings:BUILD_METRICS_IDLE);
		passesEm:emit(value: '');
		summaryEm:emit(value: '');
		diagLabelsEm:emit(value: []);
		hasDiagEm:emit(value: false);
		rawLogEm:emit(value: '');

		local Boolean is started: service:startBuild(
			command: plan:buildCommand,
			args: plan:buildArgs,
			cwd: plan:workingDir
		);
		if { !started } then {
			runningEm:emit(value: false);
			statusEm:emit(value: IdeStrings:BUILD_STATUS_FAILED);
			completionNotified: true;
		}
		host:requestUiRedraw();
	}

	replace Function is triggerBuild(){
		if { hasLastPlan } then {
			startPlan(plan: lastPlan);
		} else {
			onRequestBuildCb();
		}
	}

	replace Function is triggerRebuild(){
		if { !hasLastPlan } then {
			onRequestBuildCb();
			return;
		}
		local Array of String is args: Array();
		local Boolean is hasNoCache: false;
		times lastPlan:buildArgs:length() { (Int is i)
			local String is a: lastPlan:buildArgs:get(index: i);
			if { a == '--no-cache' } then { hasNoCache: true; }
			args:add(item: a);
		}
		if { !hasNoCache } then { args:add(item: '--no-cache'); }
		local BuildLaunchPlan is p: (
			buildCommand: lastPlan:buildCommand,
			buildArgs: args,
			workingDir: lastPlan:workingDir,
			binaryPath: lastPlan:binaryPath,
			programArgs: lastPlan:programArgs,
			title: lastPlan:title,
			commandKind: lastPlan:commandKind,
			appKind: lastPlan:appKind,
			launchMode: lastPlan:launchMode,
			launchAfterBuild: false
		);
		startPlan(plan: p);
	}

	replace Function is cancelBuild(){
		completionNotified: true;
		service:cancel();
		statusEm:emit(value: IdeStrings:BUILD_STATUS_CANCELLED);
		runningEm:emit(value: false);
		host:requestUiRedraw();
	}

	replace Function is clearBuild(){
		passLines: Array();
		diagnostics: Array();
		rawRing: Array();
		statusEm:emit(value: IdeStrings:BUILD_STATUS_IDLE);
		curStageN: 0;
		curStageTotal: 6;
		maxProgress: 0.0;
		progressEm:emit(value: 0.0);
		stageEm:emit(value: '');
		itemEm:emit(value: '');
		metricsEm:emit(value: IdeStrings:BUILD_METRICS_IDLE);
		passesEm:emit(value: '');
		summaryEm:emit(value: '');
		diagLabelsEm:emit(value: []);
		hasDiagEm:emit(value: false);
		rawLogEm:emit(value: '');
		host:requestUiRedraw();
	}

	replace Function is toggleRawLog(){
		rawVisEm:emit(value: !rawVisEm:current());
		host:requestUiRedraw();
	}

	replace Function is openDiagnosticAt(Int is index){
		if { index < 0 || index >= diagnostics:length() } then { return; }
		local BuildDiagnostic is d: diagnostics:get(index: index);
		if { d:file != '' } then {
			onOpenDiagnosticCb(d:file, d:line);
		}
	}

	local Function is appendRaw(String is text){
		if { text == '' } then { return; }
		rawRing:add(item: text);
		if { rawRing:length() > 300 } then {
			rawRing:removeAt(index: 0);
		}
	}

	local Function is emitDiagList(){
		local [String] is labels: [];
		times diagnostics:length() { (Int is i)
			labels:push(item: diagnostics:get(index: i):displayLabel());
		}
		diagLabelsEm:emit(value: labels);
		hasDiagEm:emit(value: diagnostics:length() > 0);
	}

	local Function is emitProgress(Float is next){
		local Float is clamped: next;
		if { clamped < 0.0 } then { clamped: 0.0; }
		if { clamped > 1.0 } then { clamped: 1.0; }
		if { clamped > maxProgress } then {
			maxProgress: clamped;
			progressEm:emit(value: clamped);
		}
	}

	local Function is emitStageSubProgress(Int is idx, Int is total){
		if { curStageTotal <= 0 || curStageN <= 0 || total <= 0 || idx < 0 } then { return; }
		local Float is base: ((curStageN - 1) as Float) / (curStageTotal as Float);
		local Float is span: 1.0 / (curStageTotal as Float);
		local Float is frac: (idx as Float) / (total as Float);
		if { frac > 0.98 } then { frac: 0.98; }
		emitProgress(next: base + frac * span);
	}

	local Function is applyEvent(BuildEvent is ev){
		if { ev:rawJson != '' } then { appendRaw(text: ev:rawJson); }
		local String is t: ev:eventType;
		if { t == 'stage_start' } then {
			local String is prefix: if({ ev:total > 0 }, { "[{{ev:n}}/{{ev:total}}] " }, { '' });
			stageEm:emit(value: "{{prefix}}{{ev:label}}");
			if { ev:total > 0 && ev:n > 0 } then {
				curStageN: ev:n;
				curStageTotal: ev:total;
				local Float is pct: ((ev:n - 1) as Float) / (ev:total as Float);
				emitProgress(next: if({ pct < 0.02 }, { 0.02 }, { pct }));
			}
		} else if { t == 'stage_done' } then {
			local String is prefix2: if({ ev:total > 0 }, { "[{{ev:n}}/{{ev:total}}] " }, { '' });
			stageEm:emit(value: "{{prefix2}}{{ev:label}}");
			if { ev:total > 0 && ev:n > 0 } then {
				curStageN: ev:n;
				curStageTotal: ev:total;
				emitProgress(next: (ev:n as Float) / (ev:total as Float));
			}
		} else if { t == 'item' } then {
			local String is idxStr: if({ ev:total > 0 }, { " ({{ev:index}}/{{ev:total}})" }, { '' });
			itemEm:emit(value: "{{ev:phase}} {{ev:kind}}: {{ev:name}}{{idxStr}} [{{ev:status}}]");
			emitStageSubProgress(idx: ev:index, total: ev:total);
		} else if { t == 'pass_start' } then {
			itemEm:emit(value: "Optimizing IR: {{ev:name}} ({{ev:index}}/{{ev:total}})");
			emitStageSubProgress(idx: ev:index - 1, total: ev:total);
		} else if { t == 'pass_done' } then {
			passLines:add(item: "{{ev:index}}/{{ev:total}}  {{ev:name}}  ({{ev:ms}}ms, {{ev:functionsVisited}} fns)");
			passesEm:emit(value: passLines:join(separator: "\n"));
			emitStageSubProgress(idx: ev:index, total: ev:total);
		} else if { t == 'shard' } then {
			itemEm:emit(value: "{{ev:phase}} shard {{ev:index}}/{{ev:total}} [{{ev:status}}] ({{ev:ms}}ms)");
			emitStageSubProgress(idx: ev:index, total: ev:total);
		} else if { t == 'asset_bundled' } then {
			itemEm:emit(value: "Bundling asset {{ev:index}}/{{ev:total}}: {{ev:dest}} ({{ev:bytes}} B)");
			if { ev:total > 0 } then {
				emitProgress(next: 0.94 + (((ev:index as Float) / (ev:total as Float)) * 0.05));
			}
		} else if { t == 'lib_step' } then {
			itemEm:emit(value: "Library {{ev:lib}}: {{ev:step}} [{{ev:status}}]");
		} else if { t == 'substep' } then {
			local String is det: if({ ev:detail != '' }, { " ({{ev:detail}})" }, { '' });
			itemEm:emit(value: "{{ev:label}}{{det}}");
		} else if { t == 'metrics' } then {
			local Int is memMb: ev:memKb / 1024;
			local Int is peakMb: ev:peakMemKb / 1024;
			metricsEm:emit(value: "CPU: {{ev:cpuPct}}% (peak {{ev:peakCpuPct}}%)\nRAM: {{memMb}} MB (peak {{peakMb}} MB)\nThreads: {{ev:activeThreads}}/{{ev:maxThreads}}");
		} else if { t == 'diagnostic' } then {
			diagnostics:add(item: BuildDiagnostic(
				severity: ev:severity,
				source: ev:source,
				code: ev:code,
				file: ev:file,
				line: ev:lineNum,
				col: ev:col,
				message: ev:message,
				formatted: ev:formatted
			));
			emitDiagList();
		} else if { t == 'summary' } then {
			if { ev:ok } then {
				local Int is avgMb: ev:avgMemKb / 1024;
				local Int is pkMb: ev:peakMemKb / 1024;
				summaryEm:emit(value: "{{ev:classes}} classes · {{ev:methods}} methods · {{ev:specLines}} spec -> {{ev:irLines}} LLVM IR lines\nTime: {{ev:totalMs}}ms (load {{ev:loadMs}} · check {{ev:checkMs}} · gen {{ev:genMs}} · cc {{ev:ccMs}})\nBinary: {{ev:binKb}} KB  |  RAM: {{avgMb}} MB avg / {{pkMb}} MB peak  |  CPU: {{ev:avgCpuPct}}% avg / {{ev:peakCpuPct}}% peak");
			}
			if { ev:output != '' && lastPlan:binaryPath == '' } then {
				lastPlan:binaryPath: ev:output;
			}
		} else if { t == 'raw' && ev:label != '' } then {
			itemEm:emit(value: ev:label);
		} else if { t == 'build_done' || t == 'process_exit' } then {
			if { ev:output != '' } then {
				lastPlan:binaryPath: ev:output;
			}
			if { !completionNotified } then {
				completionNotified: true;
				runningEm:emit(value: false);
				if { ev:cancelled } then {
					statusEm:emit(value: IdeStrings:BUILD_STATUS_CANCELLED);
				} else if { ev:ok } then {
					progressEm:emit(value: 1.0);
					statusEm:emit(value: IdeStrings:BUILD_STATUS_SUCCEEDED);
				} else {
					local String is errTxt: if({ ev:error != '' }, { "Failed: {{ev:error}}" }, { "Build failed (exit {{ev:exitCode}})" });
					statusEm:emit(value: errTxt);
				}
				onBuildCompleteCb(ev:ok && !ev:cancelled, lastPlan);
			}
		}
	}

	## Drains queued [BuildEvent]s on the UI thread (called from `IdeCoordinator:drainBackgroundWork`).
	Function is pollEvents(){
		local Array of BuildEvent is batch: service:drainEvents();
		if { batch:length() == 0 } then { return; }
		times batch:length() { (Int is i)
			applyEvent(ev: batch:get(index: i));
		}
		if { rawVisEm:current() } then {
			rawLogEm:emit(value: rawRing:join(separator: "\n"));
		}
		host:requestUiRedraw();
	}
}
