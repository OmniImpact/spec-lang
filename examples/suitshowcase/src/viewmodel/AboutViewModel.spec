#! Package suitshowcase:viewmodel
#! Sub-ViewModel owning the Showcase About dialog visibility and live process CPU/memory sampling.

Class is AboutViewModel{
	replace [String] is namespace: ['suitshowcase', 'viewmodel'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'sys', as Process()],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	BoolEmitter is open: BoolEmitter(initial: false);
	TextEmitter is processStatsText: TextEmitter(initial: '');

	local Int is statsWindowWallMs: 0;
	local Int is statsWindowCpuUs: 0;
	local Float is emaCpuPct: 0.0;

	replace Function is init(){
		statsWindowWallMs: Process:clockMs();
		statsWindowCpuUs: Process:cpuTimeUs();
		refreshStats();
	}

	local Function is emitStats(Int is pid, Int is cpuMs, Int is cpuPct, Int is memKb){
		local Int is memMb: memKb / 1024;
		local Int is memTenths: ((memKb % 1024) * 10) / 1024;
		processStatsText:emit(
			value: "PID {{pid}}  |  CPU {{cpuMs}} ms ({{cpuPct}}%)  |  Mem {{memMb}}.{{memTenths}} MB"
		);
	}

	## Samples process CPU/memory stats every 250 ms.
	Function is stepStats(Int is nowMs){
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
	Function is requestOpen(){
		refreshStats();
		open:emit(value: true);
	}

	## Closes the About dialog.
	Function is requestClose(){
		open:emit(value: false);
	}
}
