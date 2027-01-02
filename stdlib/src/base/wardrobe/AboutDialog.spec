#! Package base:wardrobe
#! Standard non-blocking About dialog displaying bundled `specbuild` metadata,
#! 24-hour local build timestamp, and live process CPU/memory telemetry.

Class of Dialog is AboutDialog{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'signal', BoolEmitter],
		['base', 'struct', Array],
		['base', 'sys', as Process()],
		['base', 'fabric', ThemePreset],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Center, Column, Node, Padding]],
		['base', 'scrap', [Dialog, ImageSvg, Label]],
		['base', 'wardrobe', AboutInfo]
	];

	local Label is statsLabel: ();
	local String is lastStatsText: '';
	local Int is statsWindowWallMs: 0;
	local Int is statsWindowCpuUs: 0;
	local Float is emaCpuPct: 0.0;
	local Boolean is wasOpen: false;

	## Initializes a standard [AboutDialog] populated from `specbuild` bundle metadata,
	## with optional per-field overrides.
	##
	## @param open: Reactive visibility emitter controlling dialog open/close state.
	## @param theme: Active [Theme] for styling.
	## @param appName: Optional display title override (defaults to bundled `displayName` / `name`).
	## @param version: Optional version string override (defaults to bundled `version`).
	## @param description: Optional description override (defaults to bundled `description`).
	## @param iconSvg: Optional SVG markup override (defaults to bundled `.specbuild/app-icon.svg`).
	## @param buildTimestamp: Optional Unix build timestamp override in seconds (defaults to bundled `buildTimestamp`).
	## @param backend: Optional compiler backend override (defaults to bundled `backend`).
	merge Function is init(
		BoolEmitter is open: (initial: false),
		Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT),
		String is appName: '',
		String is version: '',
		String is description: '',
		String is iconSvg: '',
		Int is buildTimestamp: 0,
		String is backend: ''
	){
		local AboutInfo is info: AboutInfo:fromBundle();
		local String is resName: if({ appName != '' }, { appName }, { info:title() });
		if { resName == '' } then { resName: 'Application'; }
		local String is resVersion: if({ version != '' }, { version }, { info:version });
		local String is resDesc: if({ description != '' }, { description }, { info:description });
		local String is resIcon: if({ iconSvg != '' }, { iconSvg }, { info:iconSvg });
		local Int is resTs: if({ buildTimestamp > 0 }, { buildTimestamp }, { info:buildTimestamp });
		local String is resBackend: if({ backend != '' }, { backend }, { info:backend });

		local AboutInfo is dateInfo: (buildTimestamp: resTs);
		local String is buildDateStr: dateInfo:formattedBuildDate();

		statsLabel: Label(text: '', muted: true);
		statsWindowWallMs: Process:clockMs();
		statsWindowCpuUs: Process:cpuTimeUs();
		emaCpuPct: 0.0;
		wasOpen: false;
		refreshStats();

		local Array of Node is kids: Array();
		if { resIcon != '' } then {
			kids:add(item: Center(
				child: ImageSvg(
					svg: resIcon,
					widthPt: 56.0,
					heightPt: 56.0
				)
			) as Node);
		}
		local String is headerText: if({ resVersion != '' }, { "{{resName}} v{{resVersion}}" }, { resName });
		kids:add(item: Center(
			child: Label(
				text: headerText,
				sizeMultiplier: 1.2,
				bold: true
			)
		) as Node);
		if { resDesc != '' } then {
			kids:add(item: Center(
				child: Label(
					text: resDesc,
					wrap: true,
					maxWidthPt: 360.0,
					muted: true
				)
			) as Node);
		}
		local String is buildMetaLine: '';
		if { buildDateStr != '' && resBackend != '' } then {
			buildMetaLine: "Built {{buildDateStr}} · {{resBackend}}";
		} else if { buildDateStr != '' } then {
			buildMetaLine: "Built {{buildDateStr}}";
		} else if { resBackend != '' } then {
			buildMetaLine: "Backend: {{resBackend}}";
		}
		if { buildMetaLine != '' } then {
			kids:add(item: Center(
				child: Label(
					text: buildMetaLine,
					muted: true
				)
			) as Node);
		}
		kids:add(item: Center(child: statsLabel as Node) as Node);

		local Node is body: Center(
			child: Padding(
				all: 10.0,
				child: Column(
					gapPt: 6.0,
					children: kids
				)
			)
		) as Node;

		local AboutDialog is selfRef: :;
		(
			title: "About {{resName}}",
			open: open,
			theme: theme,
			widthPt: 0.0,
			heightPt: 0.0,
			minWidthPt: 360.0,
			minHeightPt: 140.0,
			content: body,
			hasContent: true,
			onTick: local Function(Int is nowMs){
				selfRef:stepStats(nowMs: nowMs);
			}
		);
	}

	local Function is emitProcessStats(Int is pid, Int is cpuMs, Int is cpuPct, Int is memKb){
		local Int is memMb: memKb / 1024;
		local Int is memTenths: ((memKb % 1024) * 10) / 1024;
		local String is line: "PID {{pid}} · CPU {{cpuMs}} ms ({{cpuPct}}%) · Mem {{memMb}}.{{memTenths}} MB";
		lastStatsText: line;
		statsLabel:setText(next: line);
		statsLabel:invalidate();
	}

	## Immediately refreshes PID, CPU, and RSS memory counters.
	##
	## @param nowMs: Optional monotonic clock override in milliseconds (`-1` reads [Process:clockMs]).
	Function is refreshStats(Int is nowMs: -1){
		local Int is sampleMs: if({ nowMs >= 0 }, { nowMs }, { Process:clockMs() });
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		statsWindowWallMs: sampleMs;
		statsWindowCpuUs: cpuUs;
		emitProcessStats(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Samples process CPU and memory when at least 250 ms have elapsed since the last sample.
	##
	## @param nowMs: Current monotonic clock in milliseconds.
	Function is stepStats(Int is nowMs){
		local Int is elapsed: nowMs - statsWindowWallMs;
		if { !wasOpen || elapsed < 0 || elapsed > 2000 } then {
			wasOpen: true;
			refreshStats(nowMs: nowMs);
			return;
		}
		if { elapsed < 250 } then { return; }
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		local Int is dCpuUs: cpuUs - statsWindowCpuUs;
		if { dCpuUs < 0 } then { dCpuUs: 0; }
		local Float is instPct: toFloat(value: dCpuUs) / (toFloat(value: elapsed) * 10.0);
		if { emaCpuPct <= 0.0 } then {
			emaCpuPct: instPct;
		} else {
			emaCpuPct: (emaCpuPct * 0.6) + (instPct * 0.4);
		}
		statsWindowWallMs: nowMs;
		statsWindowCpuUs: cpuUs;
		emitProcessStats(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Returns the latest formatted process statistics line.
	Function of String is statsSummary(){
		return lastStatsText;
	}
}
