#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the Showcase About dialog visibility and live process CPU/memory sampling.

Class of IAboutCoordinator is AboutCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'sys', as Process()],
		['base', 'signal', [BoolEmitter, TextEmitter]],
		['suitshowcase', 'coordinator', 'interfaces', IAboutCoordinator]
	];

	local BoolEmitter is openEm: (initial: false);
	local TextEmitter is statsEm: (initial: '');

	local Int is statsWindowWallMs: 0;
	local Int is statsWindowCpuUs: 0;
	local Float is emaCpuPct: 0.0;

	replace Function is init(){
		statsWindowWallMs: Process:clockMs();
		statsWindowCpuUs: Process:cpuTimeUs();
		refreshStats();
	}

	replace Function of BoolEmitter is isOpen(){ return openEm; }
	replace Function of TextEmitter is processStatsText(){ return statsEm; }

	local Function is emitStats(Int is pid, Int is cpuMs, Int is cpuPct, Int is memKb){
		local Int is memMb: memKb / 1024;
		local Int is memTenths: ((memKb % 1024) * 10) / 1024;
		statsEm:emit(
			value: "PID {{pid}}  |  CPU {{cpuMs}} ms ({{cpuPct}}%)  |  Mem {{memMb}}.{{memTenths}} MB"
		);
	}

	## Samples process CPU/memory stats every 250 ms.
	replace Function is stepStats(Int is nowMs){
		local Int is elapsed: nowMs - statsWindowWallMs;
		if { elapsed < 250 } then { return; }
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		local Int is dCpuUs: cpuUs - statsWindowCpuUs;
		local Float is instPct: (toFloat(value: dCpuUs) / (toFloat(value: elapsed) * 10.0));
		emaCpuPct: if({ emaCpuPct <= 0.0 }, { instPct }, { (emaCpuPct * 0.6) + (instPct * 0.4) });
		statsWindowWallMs: nowMs;
		statsWindowCpuUs: cpuUs;
		emitStats(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Immediately refreshes process stats.
	Function is refreshStats(){
		local Int is nowMs: Process:clockMs();
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		statsWindowWallMs: nowMs;
		statsWindowCpuUs: cpuUs;
		emitStats(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Refreshes process stats and opens the About dialog.
	replace Function is requestOpen(){
		refreshStats();
		openEm:emit(value: true);
	}

	## Closes the About dialog.
	replace Function is requestClose(){
		openEm:emit(value: false);
	}
}
