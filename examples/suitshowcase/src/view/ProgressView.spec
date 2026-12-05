#! Package suitshowcase:view
#! Progress & Slider showcase view (Sliders, ProgressBar variants, and Circle Progress / Spinner variants).

Class of SuitView is ProgressView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['suitshowcase', 'viewmodel', ShowcaseViewModel],
		['suitshowcase', 'view', FormGrid]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local ProgressBar is textLabelBar: ProgressBar(value: vm:steppedNorm, showLabel: true, label: vm:stepBarLabel:current());
		vm:stepBarLabel:collect(onEmit: local Function(String is next){
			textLabelBar:label: next;
			textLabelBar:invalidate();
		});

		local FormGrid is barGrid: FormGrid(colGapPt: 10.0, rowGapPt: 8.0);
		barGrid:addRow(label: Label(text: 'Percent ON:'), control: ProgressBar(value: vm:progressNorm, showPercent: true));
		barGrid:addRow(label: Label(text: 'Percent OFF:'), control: ProgressBar(value: vm:progressNorm, showPercent: false));
		barGrid:addRow(label: Label(text: 'Text Label:'), control: textLabelBar);
		barGrid:addRow(label: Label(text: 'Indeterminate:'), control: ProgressBar(indeterminate: true));

		ScrollView(
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Progress & Slider', sizeMultiplier: 1.25, bold: true),
						Label(text: vm:progressEcho, muted: true),
						Label(text: 'Sliders (Continuous -> Level/Circle, Stepped -> Text Label Bar)', bold: true),
						Row(
							children: Array([
								Label(text: 'Level:'),
								Slider(minVal: 0.0, maxVal: 100.0, value: vm:progressLevel, step: 1.0, onChange: local Function(Float is v){ vm:setProgressLevel(v: v); }),
								Label(text: 'Stepped:'),
								Slider(minVal: 0.0, maxVal: 10.0, value: vm:steppedLevel, step: 2.0, onChange: local Function(Float is v){ vm:setSteppedLevel(v: v); })
							]),
							gapPt: 8.0,
							flexFlags: Array([false, true, false, true])
						),
						Label(text: 'ProgressBar (Percent ON, Percent OFF, Text Label & Indeterminate)', bold: true),
						barGrid,
						Row(
							children: Array([
								Button(label: '25%', onClick: { vm:setProgressLevel(v: 25.0); }),
								Button(label: '85%', onClick: { vm:setProgressLevel(v: 85.0); })
							]),
							gapPt: 8.0
						),
						Label(text: 'Circle Progress / Spinner (Indeterminate, Percent ON & Percent OFF)', bold: true),
						Row(
							children: Array([
								Spinner(active: true, indeterminate: true, sizePt: 34.0, label: 'Indeterminate'),
								Spinner(active: true, progress: vm:progressNorm, showLabel: true, sizePt: 38.0, label: 'In-Progress (% ON)'),
								Spinner(active: true, progress: vm:progressNorm, showLabel: false, sizePt: 38.0, label: 'In-Progress (% OFF)')
							]),
							gapPt: 16.0
						),
						Label(text: 'Tiny Inline Circle Progress (with Text)', bold: true),
						Row(
							children: Array([
								Spinner(active: true, indeterminate: true, sizePt: 13.0),
								Label(text: 'Syncing workspace...'),
								Spinner(active: true, progress: vm:progressNorm, showLabel: false, sizePt: 13.0),
								Label(text: vm:taskProgressLabel)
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
