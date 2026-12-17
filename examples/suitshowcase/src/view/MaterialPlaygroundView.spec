#! Package suitshowcase:view
#! Material Playground view: standalone swatch + MaterialEditor for experimenting with fills, edges, and layers without modifying the active theme.

Class of SuitView is MaterialPlaygroundView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [Material, Theme]],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', [MaterialEditor, MaterialSwatch]],
		['suitshowcase', 'util', ShowcaseThemeAdapter],
		['suitshowcase', 'coordinator', 'interfaces', IShowcaseCoordinator]
	];

	held Function of Node is build(IShowcaseCoordinator is vm, Theme is theme, Material is playgroundMat){
		Padding(
			all: 12.0,
			child: Column(
				gapPt: 10.0,
				flexFlags: Array([false, false, true]),
				children: Array([
					Label(text: 'Material Playground', sizeMultiplier: 1.25, bold: true),
					Center(child: MaterialSwatch(material: playgroundMat, minWidthPt: 240.0, minHeightPt: 110.0)),
					MaterialEditor(material: playgroundMat, anchorChoices: ShowcaseThemeAdapter:materialsForTheme(theme: theme), showSwatch: false, onChange: vm:requestRedraw)
				])
			)
		)
	}
}
