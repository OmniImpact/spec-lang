#! Package suitshowcase:view
#! Material Playground view: standalone swatch + MaterialEditor for experimenting with fills, edges, and layers without modifying the active theme.

Class is MaterialPlaygroundView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [Color, LinearFill]],
		['base', 'suit', [Material, MaterialBackground, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Node, Column, Center, Padding]],
		['base', 'scrap', Label],
		['base', 'wardrobe', [MaterialEditor, MaterialSwatch]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local Array of Material is allMats: vm:allThemeMaterials();
		local Material is playgroundMat: Material(
			name: 'playground',
			background: MaterialBackground(fill: LinearFill(
				colorA: Color(r: 52, g: 92, b: 168),
				colorB: Color(r: 120, g: 185, b: 245)
			)),
			edge: MaterialEdge(thicknessPt: 1.5, cornerRadiusPt: 8.0),
			layer: MaterialLayer(shadowBlurPt: 8.0, shadowOffsetYPt: 3.0)
		);
		local Function is onMatChange: local Function(){
			vm:requestRedraw();
		};

		Padding(
			all: 12.0,
			child: Column(
				gapPt: 10.0,
				flexFlags: Array([false, false, true]),
				children: Array([
					Label(text: 'Material Playground', sizeMultiplier: 1.25, bold: true),
					Center(child: MaterialSwatch(material: playgroundMat, minWidthPt: 240.0, minHeightPt: 110.0)),
					MaterialEditor(material: playgroundMat, anchorChoices: allMats, showSwatch: false, onChange: onMatChange)
				])
			)
		)
	}
}
