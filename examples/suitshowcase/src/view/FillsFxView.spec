#! Package suitshowcase:view
#! Fills, Borders & Layer FX showcase view.

Class of SuitView is FillsFxView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [Color, StrokeStyle, FillMode]],
		['base', 'suit', [Material, MaterialBackground, MaterialEdge, MaterialLayer, ColorFill, PatternFill]],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', MaterialSwatch]
	];

	local held Function of Node is makePatternSwatch(String is name, PatternFill is fill){
		MaterialSwatch(
			material: Material(
				name: name,
				background: MaterialBackground:fromFill(fillDef: fill)
			)
		)
	}

	local held Function of Node is buildFillsGrid(){
		Grid(
			columns: 4,
			colGapPt: 8.0,
			rowGapPt: 8.0,
			children: Array([
				MaterialSwatch(
					material: Material(
						name: 'Solid',
						background: MaterialBackground(fill: ColorFill(colorA: Color(r: 72, g: 120, b: 190)):toFillStyle())
					)
				),
				FillsFxView:makePatternSwatch(
					name: 'Linear',
					fill: PatternFill(mode: FillMode:LINEAR, colorA: Color(r: 36, g: 56, b: 96), colorB: Color(r: 95, g: 175, b: 235))
				),
				FillsFxView:makePatternSwatch(
					name: 'Radial',
					fill: PatternFill(mode: FillMode:RADIAL, colorA: Color(r: 45, g: 40, b: 80), colorB: Color(r: 185, g: 115, b: 225))
				),
				FillsFxView:makePatternSwatch(
					name: 'Perlin',
					fill: PatternFill(mode: FillMode:PERLIN, colorA: Color(r: 24, g: 64, b: 74), colorB: Color(r: 90, g: 205, b: 180))
				),
				FillsFxView:makePatternSwatch(
					name: 'Clouds',
					fill: PatternFill(
						mode: FillMode:CLOUDS,
						colorA: Color(r: 45, g: 75, b: 120),
						colorB: Color(r: 210, g: 230, b: 250),
						centerX: 0.85,
						centerY: 0.85,
						blendWidth: 0.95,
						smooth: 1.0
					)
				),
				FillsFxView:makePatternSwatch(
					name: 'Voronoi',
					fill: PatternFill(mode: FillMode:VORONOI, colorA: Color(r: 60, g: 40, b: 90), colorB: Color(r: 220, g: 140, b: 90))
				),
				FillsFxView:makePatternSwatch(
					name: 'Grain',
					fill: PatternFill(
						mode: FillMode:GRAIN,
						colorA: Color(r: 226, g: 215, b: 195),
						colorB: Color(r: 214, g: 202, b: 180),
						centerX: 0.04,
						centerY: 0.04,
						blendWidth: 0.18,
						smooth: 0.25
					)
				),
				FillsFxView:makePatternSwatch(
					name: 'Noise',
					fill: PatternFill(mode: FillMode:NOISE, colorA: Color(r: 40, g: 60, b: 48), colorB: Color(r: 135, g: 185, b: 145))
				)
			])
		)
	}

	local held Function of Node is makeEdgeSwatch(String is name, MaterialEdge is edge){
		MaterialSwatch(material: Material(name: name, edge: edge))
	}

	local held Function of Node is buildStrokeStylesGrid(){
		local Color is strokeCol: (r: 120, g: 130, b: 150);
		Grid(
			columns: 3,
			colGapPt: 8.0,
			rowGapPt: 8.0,
			children: Array([
				FillsFxView:makeEdgeSwatch(name: 'SINGLE', edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 2.0, color: strokeCol, cornerRadiusPt: 4.0)),
				FillsFxView:makeEdgeSwatch(name: 'DOUBLE', edge: MaterialEdge(style: StrokeStyle:DOUBLE, thicknessPt: 1.5, color: strokeCol, cornerRadiusPt: 4.0)),
				FillsFxView:makeEdgeSwatch(name: 'BEVEL', edge: MaterialEdge(style: StrokeStyle:BEVEL, thicknessPt: 2.0, color: strokeCol, cornerRadiusPt: 4.0)),
				FillsFxView:makeEdgeSwatch(name: 'GROOVE', edge: MaterialEdge(style: StrokeStyle:GROOVE, thicknessPt: 2.0, color: strokeCol, cornerRadiusPt: 4.0)),
				FillsFxView:makeEdgeSwatch(name: 'INSET', edge: MaterialEdge(style: StrokeStyle:INSET, thicknessPt: 2.0, color: strokeCol, cornerRadiusPt: 4.0)),
				FillsFxView:makeEdgeSwatch(name: 'OUTSET', edge: MaterialEdge(style: StrokeStyle:OUTSET, thicknessPt: 2.0, color: strokeCol, cornerRadiusPt: 4.0))
			])
		)
	}

	local held Function of Node is buildTwoColorStrokesGrid(){
		Grid(
			columns: 3,
			colGapPt: 8.0,
			rowGapPt: 8.0,
			children: Array([
				FillsFxView:makeEdgeSwatch(
					name: 'DOUBLE 2C',
					edge: MaterialEdge(
						style: StrokeStyle:DOUBLE,
						thicknessPt: 2.0,
						color: Color(r: 80, g: 160, b: 240),
						secondaryColor: Color(r: 235, g: 135, b: 75),
						hasSecondaryColor: true,
						cornerRadiusPt: 4.0
					)
				),
				FillsFxView:makeEdgeSwatch(
					name: 'BEVEL 2C',
					edge: MaterialEdge(
						style: StrokeStyle:BEVEL,
						thicknessPt: 3.0,
						color: Color(r: 120, g: 210, b: 170),
						secondaryColor: Color(r: 45, g: 80, b: 110),
						hasSecondaryColor: true,
						cornerRadiusPt: 4.0
					)
				),
				FillsFxView:makeEdgeSwatch(
					name: 'GROOVE 2C',
					edge: MaterialEdge(
						style: StrokeStyle:GROOVE,
						thicknessPt: 3.0,
						color: Color(r: 120, g: 210, b: 170),
						secondaryColor: Color(r: 45, g: 80, b: 110),
						hasSecondaryColor: true,
						cornerRadiusPt: 4.0
					)
				),
				FillsFxView:makeEdgeSwatch(
					name: 'INSET 2C',
					edge: MaterialEdge(
						style: StrokeStyle:INSET,
						thicknessPt: 3.0,
						color: Color(r: 240, g: 195, b: 95),
						secondaryColor: Color(r: 95, g: 55, b: 120),
						hasSecondaryColor: true,
						cornerRadiusPt: 4.0
					)
				),
				FillsFxView:makeEdgeSwatch(
					name: 'OUTSET 2C',
					edge: MaterialEdge(
						style: StrokeStyle:OUTSET,
						thicknessPt: 3.0,
						color: Color(r: 240, g: 195, b: 95),
						secondaryColor: Color(r: 95, g: 55, b: 120),
						hasSecondaryColor: true,
						cornerRadiusPt: 4.0
					)
				)
			])
		)
	}

	local held Function of Node is buildShadowsAndGlowsGrid(){
		Grid(
			columns: 4,
			colGapPt: 8.0,
			rowGapPt: 8.0,
			children: Array([
				MaterialSwatch(
					material: Material(
						name: 'Drop Shadow',
						edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 150, g: 155, b: 170), cornerRadiusPt: 6.0),
						layer: MaterialLayer(shadowBlurPt: 8.0, shadowOffsetXPt: 2.0, shadowOffsetYPt: 4.0, shadowColor: Color(r: 0, g: 0, b: 0, a: 120))
					)
				),
				MaterialSwatch(
					material: Material(
						name: 'Inner Shadow',
						edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 150, g: 155, b: 170), cornerRadiusPt: 6.0),
						layer: MaterialLayer(innerShadowBlurPt: 6.0, innerShadowOffsetXPt: 1.0, innerShadowOffsetYPt: 2.0, innerShadowColor: Color(r: 0, g: 0, b: 0, a: 130))
					)
				),
				MaterialSwatch(
					material: Material(
						name: 'Outer Glow',
						edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 90, g: 160, b: 240), cornerRadiusPt: 6.0),
						layer: MaterialLayer(glowBlurPt: 8.0, glowSpreadPt: 2.0, glowColor: Color(r: 90, g: 160, b: 240, a: 180))
					)
				),
				MaterialSwatch(
					material: Material(
						name: 'Inner Glow',
						edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 90, g: 160, b: 240), cornerRadiusPt: 6.0),
						layer: MaterialLayer(innerGlowBlurPt: 6.0, innerGlowColor: Color(r: 90, g: 170, b: 255, a: 170))
					)
				)
			])
		)
	}

	held Function of Node is build(){
		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'Fills, Borders & Layer FX', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Cached Procedural & Fractal Fills (Solid, Linear, Radial, Perlin, Clouds, Voronoi, Grain, Noise)', bold: true),
						FillsFxView:buildFillsGrid(),
						Label(text: 'Stroke Styles (Single, Double, Bevel, Groove, Inset, Outset)', bold: true),
						FillsFxView:buildStrokeStylesGrid(),
						Label(text: 'Two-Color Stroke Styles (Primary + Secondary Color)', bold: true),
						FillsFxView:buildTwoColorStrokesGrid(),
						Label(text: 'Shadows & Glows (Drop Shadow, Inner Shadow, Outer Glow, Inner Glow)', bold: true),
						FillsFxView:buildShadowsAndGlowsGrid()
					])
				)
			)
		)
	}
}
