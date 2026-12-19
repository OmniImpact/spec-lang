#! Package specifide:util
#! Concrete [IAppRunnerPort] managing [ProcessPipe] GUI launches and cross-platform PID CPU/memory sampling.

## Runs Desktop GUI apps via [ProcessPipe] and samples CPU/memory/threads for GUI or attached Theo PIDs.
Class of IAppRunnerPort is AppRunnerAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Defer(), as Process(), ProcessPipe, SpinLock]],
		['specifide', 'coordinator', 'interfaces', [IAppRunnerPort, IIdeHost, NoOpIdeHost]],
		['specifide', 'model', BuildEvent]
	];

	local Function is spawnTask: local Function(Function is _task){};
	local IIdeHost is host: NoOpIdeHost();
	local Boolean is hasSpawner: false;
	local SpinLock is lock: ();
	local ProcessPipe is pipe: ();
	local Int is launchGen: 0;
	local Boolean is ownsPipe: false;
	local Boolean is runningFlag: false;
	local Int is targetPid: 0;
	local Int is lastExitCode: -1;
	local Int is lastSampleWallMs: 0;
	local Int is lastSampleCpuUs: 0;
	local Int is peakMemKb: 0;
	local Int is lastCpuPct: 0;
	local Int is lastMemKb: 0;
	local Int is lastThreads: 0;
	local Array of String is logQueue: Array();

	## Initializes [AppRunnerAdapter] with a task [spawnTask], UI [host], and [enableWorker] toggle.
	replace Function is init(
		Function is spawnTask: local Function(Function is _task){},
		IIdeHost is host: NoOpIdeHost(),
		Boolean is enableWorker: false
	){
		:spawnTask: spawnTask;
		:host: host;
		hasSpawner: enableWorker;
	}

	local Function of String is pushLines(String is buf, String is prefix){
		local String is cur: buf;
		local Int is nl: cur:indexOf(search: "\n");
		while { nl >= 0 } {
			local String is ln: cur:substring(start: 0, end: nl);
			cur: cur:substring(start: nl + 1, end: cur:length());
			lock:lock();
			logQueue:add(item: "{{prefix}}{{ln}}");
			lock:unlock();
			nl: cur:indexOf(search: "\n");
		}
		return cur;
	}

	local Function is finishGuiPipe(Int is myGen, String is outBuf, String is errBuf){
		local String is remO: '';
		local String is remE: '';
		local Boolean is hadPipe: false;
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		if { launchGen == myGen && ownsPipe } then {
			hadPipe: true;
			remO: pipe:readChunk(maxBytes: 16384);
			remE: pipe:readErrChunk(maxBytes: 16384);
			local Int is rc: pipe:exitCode();
			pipe:close();
			ownsPipe: false;
			runningFlag: false;
			targetPid: 0;
			lastExitCode: if({ rc >= 0 }, { rc }, { 0 });
		}
		if { hadPipe && (outBuf != '' || remO != '') } then {
			logQueue:add(item: "{{outBuf}}{{remO}}");
		}
		if { hadPipe && (errBuf != '' || remE != '') } then {
			logQueue:add(item: "[stderr] {{errBuf}}{{remE}}");
		}
	}

	replace Function of Boolean is launchGui(String is binaryPath, Array of String is args, String is cwd){
		stopApp();
		local ProcessPipe is p: ();
		if { !p:spawn(command: binaryPath, args: args, cwd: cwd) } then {
			return false;
		}
		local Int is pid: p:childPid();
		lock:lock();
		launchGen: launchGen + 1;
		local Int is myGen: launchGen;
		pipe: p;
		ownsPipe: true;
		runningFlag: true;
		targetPid: pid;
		lastExitCode: -1;
		peakMemKb: 0;
		lastCpuPct: 0;
		lastMemKb: 0;
		lastThreads: 0;
		lastSampleWallMs: Process:clockMs();
		lastSampleCpuUs: if({ pid > 0 }, { Process:pidCpuTimeUs(pid: pid) }, { 0 });
		lock:unlock();

		if { !hasSpawner } then { return true; }
		local >>AppRunnerAdapter<< is selfQ: ();
		selfQ:push(item: :);
		local >>IIdeHost<< is hostQ: ();
		hostQ:push(item: host);
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local AppRunnerAdapter is selfRef: selfQ:pop(default: AppRunnerAdapter());
			local IIdeHost is wHost: hostQ:pop(default: NoOpIdeHost());
			local String is outBuf: '';
			local String is errBuf: '';
			while { true } {
				selfRef:lock:lock();
				local Boolean is ours: selfRef:launchGen == myGen && selfRef:ownsPipe && selfRef:runningFlag;
				local Boolean is alive: if({ ours }, { selfRef:pipe:isAlive() }, { false });
				local String is oc: if({ ours }, { selfRef:pipe:readChunk(maxBytes: 4096) }, { '' });
				local String is ec: if({ ours }, { selfRef:pipe:readErrChunk(maxBytes: 4096) }, { '' });
				selfRef:lock:unlock();

				if { oc != '' } then {
					outBuf: selfRef:pushLines(buf: "{{outBuf}}{{oc}}", prefix: '');
					wHost:requestUiRedraw();
				}
				if { ec != '' } then {
					errBuf: selfRef:pushLines(buf: "{{errBuf}}{{ec}}", prefix: '[stderr] ');
					wHost:requestUiRedraw();
				}
				if { !ours } then { return; }
				if { !alive } then {
					selfRef:finishGuiPipe(myGen: myGen, outBuf: outBuf, errBuf: errBuf);
					wHost:requestUiRedraw();
					return;
				}
				if { oc == '' && ec == '' } then {
					Process:sleep(milliseconds: 15);
				}
			}
		});
		return true;
	}

	replace Function is attachPid(Int is pid){
		stopApp();
		lock:lock();
		launchGen: launchGen + 1;
		ownsPipe: false;
		targetPid: pid;
		runningFlag: pid > 0;
		lastExitCode: -1;
		peakMemKb: 0;
		lastCpuPct: 0;
		lastMemKb: 0;
		lastThreads: 0;
		lastSampleWallMs: Process:clockMs();
		lastSampleCpuUs: if({ pid > 0 }, { Process:pidCpuTimeUs(pid: pid) }, { 0 });
		lock:unlock();
	}

	replace Function is stopApp(){
		lock:lock();
		launchGen: launchGen + 1;
		if { ownsPipe } then {
			pipe:close();
			ownsPipe: false;
		}
		runningFlag: false;
		targetPid: 0;
		lock:unlock();
	}

	replace Function of Boolean is isRunning(){
		lock:lock();
		local Boolean is r: runningFlag;
		lock:unlock();
		return r;
	}

	replace Function of Array of String is drainLogs(){
		local Array of String is out: Array();
		lock:lock();
		times logQueue:length() { (Int is i)
			out:add(item: logQueue:get(index: i));
		}
		logQueue:clear();
		lock:unlock();
		return out;
	}

	replace Function of BuildEvent is pollMetrics(){
		lock:lock();
		local Int is pid: targetPid;
		local Boolean is r: runningFlag;
		local Int is ec: lastExitCode;
		local Int is prevWall: lastSampleWallMs;
		local Int is prevCpu: lastSampleCpuUs;
		local Int is pk: peakMemKb;
		local Int is cpuOut: lastCpuPct;
		local Int is memOut: lastMemKb;
		local Int is thrOut: lastThreads;
		lock:unlock();

		if { r && pid > 0 } then {
			local Int is nowWall: Process:clockMs();
			if { nowWall - prevWall >= 250 } then {
				local Int is curMem: Process:pidMemoryKb(pid: pid);
				local Int is curCpu: Process:pidCpuTimeUs(pid: pid);
				local Int is curThr: Process:pidThreadCount(pid: pid);
				local Int is dWallUs: (nowWall - prevWall) * 1000;
				local Int is dCpuUs: curCpu - prevCpu;
				if { dCpuUs < 0 } then { dCpuUs: 0; }
				local Int is pct: if({ dWallUs > 0 }, { (dCpuUs * 100) / dWallUs }, { 0 });
				if { curMem > pk } then { pk: curMem; }
				cpuOut: pct;
				memOut: curMem;
				thrOut: curThr;
				lock:lock();
				lastSampleWallMs: nowWall;
				lastSampleCpuUs: curCpu;
				peakMemKb: pk;
				lastCpuPct: pct;
				lastMemKb: curMem;
				lastThreads: curThr;
				if { !ownsPipe && curMem == 0 && curThr == 0 } then {
					runningFlag: false;
					r: false;
					if { lastExitCode < 0 } then { lastExitCode: 0; ec: 0; }
				}
				lock:unlock();
			}
		}
		return BuildEvent(
			eventType: 'metrics',
			ok: r,
			exitCode: ec,
			cpuPct: cpuOut,
			memKb: memOut,
			peakMemKb: pk,
			activeThreads: thrOut
		);
	}

	replace Function is stop(){
		stopApp();
	}
}
