#! Package suitshape3d:view
#! Pure composable About dialog bound to [Shape3DViewModel].

Class is AboutDialog{
	replace [String] is namespace: ['suitshape3d', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Center, Column, Padding]],
		['base', 'scrap', [Dialog, Label]],
		['suitshape3d', 'viewmodel', Shape3DViewModel]
	];

	held Function of Dialog is build(Shape3DViewModel is vm, Theme is theme){
		Dialog(
			title: 'About ' . vm:model:appName,
			open: vm:aboutOpen,
			theme: theme,
			widthPt: 440.0,
			heightPt: 160.0,
			content: Padding(
				all: 18.0,
				child: Center(
					child: Column(
						gapPt: 10.0,
						children: Array([
							Center(child: Label(text: vm:versionLabel(), sizeMultiplier: 1.15, bold: true)),
							Center(child: Label(text: vm:model:description, wrap: true, maxWidthPt: 360.0, muted: true))
						])
					)
				)
			)
		)
	}
}
