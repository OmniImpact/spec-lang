#! Package specedit:coordinator
#! Sub-Coordinator owning the About dialog visibility and live process CPU/memory sampling.

Class of BaseCoordinator, IAboutCoordinator is AboutCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'sys', as Process()],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', IAboutCoordinator],
		['specedit', 'util', SpecEditStrings]
	];

	BoolEmitter is open: (initial: false);
	TextEmitter is processStatsText: (initial: '');
	String is title: SpecEditStrings:ABOUT_TITLE;
	Float is widthPt: 420.0;
	Float is heightPt: 255.0;
	Int is statsWindowWallMs: 0;
	Int is statsWindowCpuUs: 0;
	Float is emaCpuPct: 0.0;

	## Initializes the CPU/wall-clock sampling baseline.
	replace Function is init(){
		statsWindowWallMs: Process:clockMs();
		statsWindowCpuUs: Process:cpuTimeUs();
		emaCpuPct: 0.0;
	}

	## Formats and emits PID, CPU time/percentage, and RSS memory to [processStatsText].
	##
	## @param pid: OS process ID.
	## @param cpuMs: Total process CPU time in milliseconds.
	## @param cpuPct: Smoothed CPU utilization percentage.
	## @param memKb: Current resident memory in kilobytes.
	local Function is emitProcessStats(Int is pid, Int is cpuMs, Int is cpuPct, Int is memKb){
		local Int is memMb: memKb / 1024;
		local Int is memTenths: ((memKb % 1024) * 10) / 1024;
		processStatsText:emit(
			value: "PID {{pid}}  |  CPU {{cpuMs}} ms ({{cpuPct}}%)  |  Mem {{memMb}}.{{memTenths}} MB"
		);
	}

	replace Function of String is getTitle(){ title }
	replace Function of BoolEmitter is getOpen(){ open }
	replace Function of Float is getWidthPt(){ widthPt }
	replace Function of Float is getHeightPt(){ heightPt }
	replace Function of TextEmitter is getProcessStatsText(){ processStatsText }

	## Samples process CPU/memory stats when at least 250 ms have elapsed and updates [processStatsText].
	##
	## @param nowMs: Current monotonic clock in milliseconds.
	replace Function is stepStats(Int is nowMs){
		local Int is elapsed: nowMs - statsWindowWallMs;
		# Throttle sampling to 250 ms windows so tick-driven repaints stay cheap and CPU% is stable.
		if { elapsed < 250 } then { return; }
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		local Int is dCpuUs: cpuUs - statsWindowCpuUs;
		local Float is instPct: (toFloat(value: dCpuUs) / (toFloat(value: elapsed) * 10.0));
		# Smooth instantaneous CPU% with an exponential moving average (60% prior, 40% new sample).
		if { emaCpuPct <= 0.0 } then {
			emaCpuPct: instPct;
		} else {
			emaCpuPct: (emaCpuPct * 0.6) + (instPct * 0.4);
		}
		statsWindowWallMs: nowMs;
		statsWindowCpuUs: cpuUs;
		emitProcessStats(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Immediately refreshes PID, CPU, and RSS memory counters for the About dialog.
	Function is refreshStats(){
		local Int is nowMs: Process:clockMs();
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		statsWindowWallMs: nowMs;
		statsWindowCpuUs: cpuUs;
		emitProcessStats(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Refreshes process stats and opens the About dialog.
	replace Function is requestOpen(){
		refreshStats();
		open:emit(value: true);
	}
}
