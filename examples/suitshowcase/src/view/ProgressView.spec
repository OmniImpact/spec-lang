#! Package suitshowcase:view
#! Progress & Slider showcase view (Sliders, ProgressBar variants, and Circle Progress / Spinner variants).

Class is ProgressView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Row, Column, Align, Padding]],
		['base', 'scrap', [Label, Button, Slider, ScrollView, ProgressBar, Spinner]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel],
		['suitshowcase', 'view', FormGrid]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local Int is initPctInt: (vm:progressLevel + 0.5) as Int;
		local Float is initNorm: vm:progressLevel / 100.0;
		local Int is initStepInt: (vm:steppedLevel + 0.5) as Int;
		local Float is initStepNorm: vm:steppedLevel / 10.0;

		local Label is progEcho: Label(text: 'Level: ' . (initPctInt as String) . '%  |  Step: ' . (initStepInt as String) . ' / 10', muted: true);

		local ProgressBar is liveBarPctOn: ProgressBar(value: initNorm, showPercent: true);
		local ProgressBar is liveBarPctOff: ProgressBar(value: initNorm, showPercent: false);
		local ProgressBar is textLabelBar: ProgressBar(value: initStepNorm, showLabel: true, label: 'Step ' . (initStepInt as String) . ' / 10');
		local ProgressBar is indetBar: ProgressBar(indeterminate: true);

		local Spinner is circleIndet: Spinner(active: true, indeterminate: true, sizePt: 34.0, label: 'Indeterminate');
		local Spinner is circlePctOn: Spinner(active: true, indeterminate: false, progress: initNorm, showLabel: true, sizePt: 38.0, label: 'In-Progress (% ON)');
		local Spinner is circlePctOff: Spinner(active: true, indeterminate: false, progress: initNorm, showLabel: false, sizePt: 38.0, label: 'In-Progress (% OFF)');
		local Spinner is tinyInlineIndet: Spinner(active: true, indeterminate: true, sizePt: 13.0);
		local Spinner is tinyInlineProg: Spinner(active: true, indeterminate: false, progress: initNorm, showLabel: false, sizePt: 13.0);
		local Label is tinyInlineLbl: Label(text: 'Task ' . (initPctInt as String) . '% complete');

		local Slider is levelSlider: Slider(
			minVal: 0.0,
			maxVal: 100.0,
			value: vm:progressLevel,
			step: 1.0,
			onChange: local Function(Float is v){
				vm:progressLevel: v;
				local Float is norm: v / 100.0;
				local Int is pct: (v + 0.5) as Int;
				local Int is stp: (vm:steppedLevel + 0.5) as Int;
				liveBarPctOn:setValue(next: norm);
				liveBarPctOff:setValue(next: norm);
				circlePctOn:setProgress(next: norm);
				circlePctOff:setProgress(next: norm);
				tinyInlineProg:setProgress(next: norm);
				tinyInlineLbl:setText(next: 'Task ' . (pct as String) . '% complete');
				progEcho:setText(next: 'Level: ' . (pct as String) . '%  |  Step: ' . (stp as String) . ' / 10');
				vm:requestRedraw();
			}
		);

		local Slider is steppedSlider: Slider(
			minVal: 0.0,
			maxVal: 10.0,
			value: vm:steppedLevel,
			step: 2.0,
			onChange: local Function(Float is v){
				vm:steppedLevel: v;
				local Int is stp: (v + 0.5) as Int;
				local Int is pct: (vm:progressLevel + 0.5) as Int;
				textLabelBar:label: 'Step ' . (stp as String) . ' / 10';
				textLabelBar:setValue(next: v / 10.0);
				progEcho:setText(next: 'Level: ' . (pct as String) . '%  |  Step: ' . (stp as String) . ' / 10');
				vm:requestRedraw();
			}
		);

		local FormGrid is barGrid: FormGrid(colGapPt: 10.0, rowGapPt: 8.0);
		barGrid:addRow(label: Label(text: 'Percent ON:'), control: liveBarPctOn);
		barGrid:addRow(label: Label(text: 'Percent OFF:'), control: liveBarPctOff);
		barGrid:addRow(label: Label(text: 'Text Label:'), control: textLabelBar);
		barGrid:addRow(label: Label(text: 'Indeterminate:'), control: indetBar);

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Progress & Slider', sizeMultiplier: 1.25, bold: true),
						progEcho,
						Label(text: 'Sliders (Continuous -> Level/Circle, Stepped -> Text Label Bar)', bold: true),
						Row(
							children: Array([
								Label(text: 'Level:'),
								levelSlider,
								Label(text: 'Stepped:'),
								steppedSlider
							]),
							gapPt: 8.0,
							flexFlags: Array([false, true, false, true])
						),
						Label(text: 'ProgressBar (Percent ON, Percent OFF, Text Label & Indeterminate)', bold: true),
						barGrid,
						Row(
							children: Array([
								Button(label: '25%', onClick: local Function(){
									vm:progressLevel: 25.0;
									local Int is stp: (vm:steppedLevel + 0.5) as Int;
									levelSlider:setValue(next: 25.0);
									liveBarPctOn:setValue(next: 0.25);
									liveBarPctOff:setValue(next: 0.25);
									circlePctOn:setProgress(next: 0.25);
									circlePctOff:setProgress(next: 0.25);
									tinyInlineProg:setProgress(next: 0.25);
									tinyInlineLbl:setText(next: 'Task 25% complete');
									progEcho:setText(next: 'Level: 25%  |  Step: ' . (stp as String) . ' / 10');
									vm:requestRedraw();
								}),
								Button(label: '85%', onClick: local Function(){
									vm:progressLevel: 85.0;
									local Int is stp: (vm:steppedLevel + 0.5) as Int;
									levelSlider:setValue(next: 85.0);
									liveBarPctOn:setValue(next: 0.85);
									liveBarPctOff:setValue(next: 0.85);
									circlePctOn:setProgress(next: 0.85);
									circlePctOff:setProgress(next: 0.85);
									tinyInlineProg:setProgress(next: 0.85);
									tinyInlineLbl:setText(next: 'Task 85% complete');
									progEcho:setText(next: 'Level: 85%  |  Step: ' . (stp as String) . ' / 10');
									vm:requestRedraw();
								})
							]),
							gapPt: 8.0
						),
						Label(text: 'Circle Progress / Spinner (Indeterminate, Percent ON & Percent OFF)', bold: true),
						Row(
							children: Array([circleIndet, circlePctOn, circlePctOff]),
							gapPt: 16.0
						),
						Label(text: 'Tiny Inline Circle Progress (with Text)', bold: true),
						Row(
							children: Array([
								tinyInlineIndet,
								Label(text: 'Syncing workspace...'),
								tinyInlineProg,
								tinyInlineLbl
							]),
							gapPt: 6.0,
							crossAlign: Align:CENTER
						)
					])
				)
			),
			showEndCaps: true,
			showJumpButtons: true
		)
	}
}
