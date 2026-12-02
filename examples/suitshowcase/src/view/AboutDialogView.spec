#! Package suitshowcase:view
#! About dialog showing Suit2 Showcase icon, version, description, live process stats, and an OK button.

Class of Dialog is AboutDialogView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Process()],
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Node, Column, Row, Center, Padding, Scale]],
		['base', 'scrap', [Dialog, Label, Button, ImageSvg]],
		['suitshowcase', 'util', [ShowcaseIcons, ShowcaseStrings]]
	];

	local Label is statsLbl: Label(text: '', muted: true);
	local Int is statsWindowWallMs: 0;
	local Int is statsWindowCpuUs: 0;
	local Float is emaCpuPct: 0.0;

	replace Function is init(Theme is theme, Scale is scale: Scale(factor: 1.0)){
		:title: 'About ' . ShowcaseStrings:APP_TITLE;
		:open: BoolEmitter(initial: false);
		:theme: theme;
		:scale: scale;
		:widthPt: 0.0;
		:heightPt: 0.0;
		:minWidthPt: 340.0;
		:minHeightPt: 220.0;
		:hasContent: true;
		:statsWindowWallMs: Process:clockMs();
		:statsWindowCpuUs: Process:cpuTimeUs();
		:emaCpuPct: 0.0;

		:statsLbl: Label(text: '', muted: true);
		local Button is okBtn: Button(
			label: 'OK',
			selected: true,
			padXPt: 18.0,
			onClick: local Function(){
				:open:emit(value: false);
			}
		);
		local Row is btnRow: Row(
			children: Array([Node(), okBtn]),
			flexFlags: Array([true, false])
		);

		:content: Padding(
			all: 20.0,
			child: Column(
				gapPt: 10.0,
				flexFlags: Array([false, false, false, true, false]),
				children: Array([
					Center(
						child: ImageSvg(
							svg: ShowcaseIcons:APP_ICON_SVG,
							widthPt: 64.0,
							heightPt: 64.0
						)
					),
					Center(
						child: Label(text: ShowcaseStrings:APP_TITLE . ' v0.1.0', sizeMultiplier: 1.15, bold: true)
					),
					Center(
						child: Label(
							text: 'Suit2 3-layer multi-threaded showcase with Fabric materials, procedural fills, FocusNav, and offscreen Vulkan 3D.',
							wrap: true,
							maxWidthPt: 360.0,
							muted: true
						)
					),
					Center(child: :statsLbl),
					btnRow
				])
			)
		);
		:onTick: local Function(Int is nowMs){
			:stepStats(nowMs: nowMs);
		};
		:refreshStats();
	}

	local Function is updateStatsText(Int is pid, Int is cpuMs, Int is cpuPct, Int is memKb){
		local Int is memMb: memKb / 1024;
		local Int is memTenths: ((memKb % 1024) * 10) / 1024;
		:statsLbl:setText(
			next: 'PID ' . (pid as String)
				. '  |  CPU ' . (cpuMs as String) . ' ms (' . (cpuPct as String) . '%)'
				. '  |  Mem ' . (memMb as String) . '.' . (memTenths as String) . ' MB'
		);
		:requestRedraw();
	}

	## Samples process CPU/memory stats every 250 ms.
	Function is stepStats(Int is nowMs){
		local Int is elapsed: nowMs - :statsWindowWallMs;
		if({ elapsed < 250 }, { return; });
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		local Int is dCpuUs: cpuUs - :statsWindowCpuUs;
		local Float is instPct: ((dCpuUs as Float) / ((elapsed as Float) * 10.0));
		if({ :emaCpuPct <= 0.0 }, {
			:emaCpuPct: instPct;
		}, {
			:emaCpuPct: (:emaCpuPct * 0.6) + (instPct * 0.4);
		});
		:statsWindowWallMs: nowMs;
		:statsWindowCpuUs: cpuUs;
		:updateStatsText(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (:emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Immediately refreshes process stats.
	Function is refreshStats(){
		local Int is nowMs: Process:clockMs();
		local Int is pid: Process:getPid();
		local Int is cpuUs: Process:cpuTimeUs();
		local Int is memKb: Process:currentMemoryKb();
		:statsWindowWallMs: nowMs;
		:statsWindowCpuUs: cpuUs;
		:updateStatsText(pid: pid, cpuMs: cpuUs / 1000, cpuPct: (:emaCpuPct + 0.5) as Int, memKb: memKb);
	}

	## Refreshes process stats and opens the About dialog.
	Function is requestOpen(){
		:refreshStats();
		:open:emit(value: true);
	}
}
