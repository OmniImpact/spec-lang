#! Package base:suit
#! Material-based theme composed of core [Material]s (`background`, `panel`, `surface`, `button`, `groove`, `layer`, `foreground`, `highlight`, `accent`),
#! uniform [ThemeEffects], and [ThemeSizes].

Class is Theme{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'fabric', [Color, ThemePreset, StrokeStyle, LineStyle, GradientBounds, SolidFill, LinearFill, PerlinFill]],
		['base', 'suit', [Material, MaterialBackground, MaterialEdge, MaterialLayer, MaterialBlendMode, MaterialBlendShape, EffectConfig, ThemeEffects, ThemeSizes, ThemeTextStyles, ThemeTints, TextStyleSpec]]
	];

	Material is background: Material(name: 'background');
	Material is panel: Material(name: 'panel');
	Material is surface: Material(name: 'surface');
	Material is button: Material(name: 'button');
	Material is groove: Material(name: 'groove');
	Material is layer: Material(name: 'layer');
	Material is foreground: Material(name: 'foreground');
	Material is highlight: Material(name: 'highlight');
	Material is accent: Material(name: 'accent');

	ThemeEffects is effects: ThemeEffects();
	ThemeSizes is sizes: ThemeSizes();
	ThemeTextStyles is textStyles: ThemeTextStyles();
	LineStyle is cursor: LineStyle(widthPt: 1.0, color: Color(r: 28, g: 28, b: 28));
	ThemeTints is tints: ThemeTints();

	## Initializes a new [Theme] instance.
	replace Function is init(){
		:applyPreset(preset: ThemePreset:LIGHT);
	}

	## Constructs a [Theme] initialized to [preset] (`LIGHT` or `DARK`).
	held Function of Theme is forPreset(ThemePreset is preset){
		local Theme is t: Theme();
		t:applyPreset(preset: preset);
		return t;
	}

	local Function is wireAnchors(){
		:panel:setAnchor(anchor: :background);
		:surface:setAnchor(anchor: :panel);
		:groove:setAnchor(anchor: :panel);
		:layer:setAnchor(anchor: :panel);
		:button:setAnchor(anchor: :surface);
		:foreground:setAnchor(anchor: :background);
		:highlight:setAnchor(anchor: :surface);
		:accent:setAnchor(anchor: :surface);
		local Int is ti: 0;
		while({ ti < :textStyles:all():length() }, {
			:textStyles:all():get(index: ti):material:setAnchor(anchor: :foreground);
			ti: ti + 1;
		});
	}

	## Populates all 6 materials, [effects], and [sizes] for [preset].
	Function is applyPreset(ThemePreset is preset){
		:wireAnchors();
		Conditional:match(on: preset, when: [
			ThemePreset:LIGHT: {
				:sizes: ThemeSizes(baseTextPt: 10.0, uiScaleFactor: 1.0, containerPaddingPt: 8.0, containerSpacingPt: 6.0);
				:effects: ThemeEffects(
					hover: EffectConfig(brightness: -0.08),
					focus: EffectConfig(brightness: -0.10),
					press: EffectConfig(brightness: -0.18),
					active: EffectConfig(brightness: -0.16)
				);
				:background:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 255, g: 255, b: 255)));
				:background:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0);
				:background:layer: MaterialLayer();

				:panel:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 241, g: 241, b: 241)));
				:panel:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 201, g: 201, b: 201), cornerRadiusPt: 2.0);
				:panel:layer: MaterialLayer();

				:surface:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 248, g: 248, b: 248)));
				:surface:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 201, g: 201, b: 201), cornerRadiusPt: 2.0);
				:surface:layer: MaterialLayer();

				:button:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 224, g: 224, b: 224)));
				:button:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 185, g: 185, b: 185), cornerRadiusPt: 2.0);
				:button:layer: MaterialLayer();

				:groove:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 215, g: 215, b: 215)));
				:groove:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 0.5, color: Color(r: 195, g: 195, b: 195), cornerRadiusPt: 2.0);
				:groove:layer: MaterialLayer();

				:layer:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 249, g: 249, b: 249)));
				:layer:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 185, g: 185, b: 185), cornerRadiusPt: 4.0);
				:layer:layer: MaterialLayer(shadowBlurPt: 0.0, shadowGrowPt: 1.0, shadowOffsetXPt: 0.0, shadowOffsetYPt: 1.0, shadowColor: Color(r: 28, g: 28, b: 28, a: 26));

				:foreground:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 28, g: 28, b: 28)));
				:foreground:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, color: Color(r: 96, g: 96, b: 96));
				:foreground:layer: MaterialLayer();

				:highlight:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 156, g: 156, b: 156, a: 128)));
				:highlight:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0);
				:highlight:layer: MaterialLayer();

				:accent:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 140, g: 140, b: 140)));
				:accent:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0);
				:accent:layer: MaterialLayer();

				:cursor: LineStyle(widthPt: 1.0, color: Color(r: 28, g: 28, b: 28));
				:tints: ThemeTints(
					positive: SolidFill(colorA: Color(r: 186, g: 222, b: 194)) as FillStyle,
					negative: SolidFill(colorA: Color(r: 230, g: 186, b: 186)) as FillStyle,
					neutral: SolidFill(colorA: Color(r: 232, g: 222, b: 176)) as FillStyle,
					alert: SolidFill(colorA: Color(r: 235, g: 204, b: 172)) as FillStyle,
					hint: SolidFill(colorA: Color(r: 210, g: 194, b: 228)) as FillStyle,
					passive: SolidFill(colorA: Color(r: 186, g: 208, b: 232)) as FillStyle
				);
			},
			ThemePreset:DARK: {
				:sizes: ThemeSizes(baseTextPt: 10.0, uiScaleFactor: 1.0, containerPaddingPt: 8.0, containerSpacingPt: 6.0);
				:effects: ThemeEffects(
					hover: EffectConfig(brightness: 0.12),
					focus: EffectConfig(brightness: 0.14),
					press: EffectConfig(brightness: 0.24),
					active: EffectConfig(brightness: 0.22)
				);
				:background:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 28, g: 28, b: 28)));
				:background:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0);
				:background:layer: MaterialLayer();

				:panel:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 41, g: 41, b: 41)));
				:panel:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 76, g: 76, b: 76), cornerRadiusPt: 2.0);
				:panel:layer: MaterialLayer();

				:surface:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 48, g: 48, b: 48)));
				:surface:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 76, g: 76, b: 76), cornerRadiusPt: 2.0);
				:surface:layer: MaterialLayer();

				:button:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 35, g: 35, b: 35)));
				:button:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 92, g: 92, b: 92), cornerRadiusPt: 2.0);
				:button:layer: MaterialLayer();

				:groove:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 32, g: 32, b: 32)));
				:groove:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 0.5, color: Color(r: 68, g: 68, b: 68), cornerRadiusPt: 2.0);
				:groove:layer: MaterialLayer();

				:layer:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 46, g: 46, b: 46)));
				:layer:edge: MaterialEdge(style: StrokeStyle:SINGLE, thicknessPt: 1.0, color: Color(r: 96, g: 96, b: 96), cornerRadiusPt: 4.0);
				:layer:layer: MaterialLayer(shadowBlurPt: 0.0, shadowGrowPt: 1.0, shadowOffsetXPt: 0.0, shadowOffsetYPt: 1.0, shadowColor: Color(r: 235, g: 235, b: 235, a: 26));

				:foreground:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 235, g: 235, b: 235)));
				:foreground:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, color: Color(r: 152, g: 152, b: 152));
				:foreground:layer: MaterialLayer();

				:highlight:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 130, g: 130, b: 130, a: 128)));
				:highlight:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0);
				:highlight:layer: MaterialLayer();

				:accent:background: MaterialBackground(fill: SolidFill(colorA: Color(r: 112, g: 112, b: 112)));
				:accent:edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0);
				:accent:layer: MaterialLayer();

				:cursor: LineStyle(widthPt: 1.0, color: Color(r: 235, g: 235, b: 235));
				:tints: ThemeTints(
					positive: SolidFill(colorA: Color(r: 58, g: 88, b: 64)) as FillStyle,
					negative: SolidFill(colorA: Color(r: 96, g: 58, b: 58)) as FillStyle,
					neutral: SolidFill(colorA: Color(r: 92, g: 84, b: 52)) as FillStyle,
					alert: SolidFill(colorA: Color(r: 102, g: 72, b: 46)) as FillStyle,
					hint: SolidFill(colorA: Color(r: 76, g: 64, b: 96)) as FillStyle,
					passive: SolidFill(colorA: Color(r: 56, g: 76, b: 98)) as FillStyle
				);
			},
			else: {
				local Int is _noop: 0;
			}
		]);
		:wireAnchors();
	}
}
