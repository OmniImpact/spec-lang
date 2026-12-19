#! Package specifide:coordinator
#! Feature coordinator owning the `Run` tab's launched GUI/Theo process state, logs, and live CPU/memory.

## Implements [IRunMonitorCoordinator] over [IAppRunnerPort] and [IIdeHost].
Class of IRunMonitorCoordinator is RunMonitorCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['base', 'struct', Array],
		['specifide', 'coordinator', 'interfaces', [
			IAppRunnerPort, IIdeHost, IRunMonitorCoordinator, NoOpAppRunnerPort, NoOpIdeHost
		]],
		['specifide', 'model', [BuildEvent, BuildLaunchPlan]],
		['specifide', 'util', IdeStrings]
	];

	local IAppRunnerPort is runner: NoOpAppRunnerPort();
	local IIdeHost is host: NoOpIdeHost();
	local Function(BuildLaunchPlan) is onRestartCb: local Function(BuildLaunchPlan is _plan){};
	local Function() is onStopExternalCb: local Function(){};

	local BuildLaunchPlan is lastPlan: ();
	local Boolean is hasLastPlan: false;
	local Boolean is wasRunning: false;
	local Array of String is logLines: Array();

	local BoolEmitter is runningEm: (initial: false);
	local TextEmitter is titleEm: (initial: IdeStrings:RUN_MON_IDLE_TITLE);
	local TextEmitter is statusEm: (initial: IdeStrings:RUN_MON_STATUS_IDLE);
	local TextEmitter is metricsEm: (initial: IdeStrings:RUN_MON_METRICS_IDLE);
	local TextEmitter is outputEm: (initial: '');
	local TextEmitter is hintEm: (initial: '');

	## Initializes [RunMonitorCoordinator] with [runner], [host], and restart/stop hooks.
	replace Function is init(
		IAppRunnerPort is runner: NoOpAppRunnerPort(),
		IIdeHost is host: NoOpIdeHost(),
		Function(BuildLaunchPlan) is onRestart: local Function(BuildLaunchPlan is _plan){},
		Function() is onStopExternal: local Function(){}
	){
		:runner: runner;
		:host: host;
		onRestartCb: onRestart;
		onStopExternalCb: onStopExternal;
	}

	## Stops any running app and releases callbacks during teardown.
	Function is destroy(){
		runner:stop();
		host: NoOpIdeHost();
		onRestartCb: local Function(BuildLaunchPlan is _plan){};
		onStopExternalCb: local Function(){};
	}

	replace Function of BoolEmitter is running(){ runningEm }
	replace Function of TextEmitter is appTitle(){ titleEm }
	replace Function of TextEmitter is statusText(){ statusEm }
	replace Function of TextEmitter is metricsText(){ metricsEm }
	replace Function of TextEmitter is outputText(){ outputEm }
	replace Function of TextEmitter is modeHintText(){ hintEm }

	## Launches a Desktop GUI [plan] via [IAppRunnerPort] and streams stdout/stderr into the `Run` tab.
	Function is launchGui(BuildLaunchPlan is plan){
		lastPlan: plan;
		hasLastPlan: true;
		logLines: Array();
		outputEm:emit(value: '');
		titleEm:emit(value: plan:title);
		hintEm:emit(value: '');
		metricsEm:emit(value: IdeStrings:RUN_MON_METRICS_IDLE);
		if { plan:binaryPath:trim() == '' } then {
			wasRunning: false;
			runningEm:emit(value: false);
			statusEm:emit(value: 'No executable binary to launch.');
			host:requestUiRedraw();
			return;
		}

		local Boolean is ok: runner:launchGui(
			binaryPath: plan:binaryPath,
			args: plan:programArgs,
			cwd: plan:workingDir
		);
		wasRunning: ok;
		runningEm:emit(value: ok);
		statusEm:emit(value: if({ ok }, { IdeStrings:RUN_MON_STATUS_RUNNING }, { "Failed to launch {{plan:binaryPath}}" }));
		host:requestUiRedraw();
	}

	## Attaches live CPU/memory monitoring to an already-spawned Theo TUI [pid].
	Function is attachTheo(BuildLaunchPlan is plan, Int is pid, String is modeHint){
		lastPlan: plan;
		hasLastPlan: true;
		logLines: Array();
		outputEm:emit(value: '');
		titleEm:emit(value: plan:title);
		hintEm:emit(value: modeHint);
		metricsEm:emit(value: IdeStrings:RUN_MON_METRICS_IDLE);
		runner:attachPid(pid: pid);
		wasRunning: pid > 0;
		runningEm:emit(value: pid > 0);
		statusEm:emit(value: if({ pid > 0 }, { IdeStrings:RUN_MON_STATUS_RUNNING }, { IdeStrings:RUN_MON_STATUS_IDLE }));
		host:requestUiRedraw();
	}

	replace Function is stopApp(){
		runner:stopApp();
		onStopExternalCb();
		wasRunning: false;
		runningEm:emit(value: false);
		statusEm:emit(value: IdeStrings:RUN_MON_STATUS_STOPPED);
		host:requestUiRedraw();
	}

	replace Function is restartApp(){
		if { !hasLastPlan } then { return; }
		stopApp();
		onRestartCb(lastPlan);
	}

	replace Function is clearOutput(){
		logLines: Array();
		outputEm:emit(value: '');
		host:requestUiRedraw();
	}

	## Drains stdout/stderr logs and samples live CPU/memory/threads on UI frames.
	Function is pollMonitor(){
		local Array of String is logs: runner:drainLogs();
		if { logs:length() > 0 } then {
			times logs:length() { (Int is i)
				logLines:add(item: logs:get(index: i));
				if { logLines:length() > 500 } then {
					logLines:removeAt(index: 0);
				}
			}
			outputEm:emit(value: logLines:join(separator: "\n"));
			host:requestUiRedraw();
		}
		if { !wasRunning } then { return; }
		local BuildEvent is m: runner:pollMetrics();
		local Int is memMb: m:memKb / 1024;
		local Int is peakMb: m:peakMemKb / 1024;
		local String is thrStr: if({ m:activeThreads > 0 }, { "  |  Threads: {{m:activeThreads}}" }, { '' });
		metricsEm:emit(value: "CPU: {{m:cpuPct}}%  |  RAM: {{memMb}} MB (peak {{peakMb}} MB){{thrStr}}");
		if { !m:ok } then {
			wasRunning: false;
			runningEm:emit(value: false);
			statusEm:emit(value: "Exited (code {{m:exitCode}})");
			host:requestUiRedraw();
		}
	}
}
