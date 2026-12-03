#! Package suitshape3d:view
#! App-specific About dialog composed from Suit2 Scrap/Layout widgets bound to [Shape3DViewModel].

Class of Dialog is AboutDialog{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Node, Column, Row, Center, Padding, Scale]],
		['base', 'scrap', [Dialog, Label, Button]],
		['suitshape3d', 'viewmodel', Shape3DViewModel]
	];

	replace Function is init(Shape3DViewModel is vm, Scale is scale: Scale(factor: 1.0)){
		:title: 'About ' . vm:model:appName;
		:open: BoolEmitter(initial: false);
		:theme: vm:theme;
		:scale: scale;
		:minWidthPt: 340.0;
		:minHeightPt: 160.0;
		:hasContent: true;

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
				flexFlags: Array([false, true, false]),
				children: Array([
					Center(child: Label(text: vm:versionLabel(), sizeMultiplier: 1.15, bold: true)),
					Center(child: Label(text: vm:model:description, wrap: true, maxWidthPt: 360.0, muted: true)),
					btnRow
				])
			)
		);
	}

	## Opens the About dialog.
	Function is requestOpen(){
		:open:emit(value: true);
	}
}
