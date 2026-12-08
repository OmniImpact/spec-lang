#! specunit: suite

Class of SpecUnitTest is TestSuitTheme{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Mem()],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, ThemePreset, StrokeStyle, FillMode, DrawContext, SolidFill]],
		['base', 'suit', [Theme, Material, MaterialBackground, MaterialEdge, MaterialBlendMode, MaterialBlendShape]]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'theme'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testThemeMaterialsEffectsAndSizes(){
		local Theme is t: Theme:forPreset(preset: ThemePreset:LIGHT);
		Assert:areEqualString('background', t:background:name);
		Assert:areEqualString('panel', t:panel:name);
		Assert:areEqualString('surface', t:surface:name);
		Assert:areEqualString('button', t:button:name);
		Assert:areEqualString('groove', t:groove:name);
		Assert:areEqualString('layer', t:layer:name);
		Assert:areEqualString('foreground', t:foreground:name);
		Assert:areEqualString('highlight', t:highlight:name);
		Assert:areEqualString('accent', t:accent:name);

		Assert:isTrue(t:surface:background:fill:fillMode() == FillMode:SOLID);
		Assert:isTrue(t:button:background:fill:fillMode() == FillMode:SOLID);
		Assert:isTrue(t:panel:edge:style == StrokeStyle:SINGLE);
		Assert:isTrue(t:panel:hasAnchor());
		Assert:isTrue(t:button:hasAnchor());
		Assert:isTrue(t:layer:hasAnchor());
		Assert:isTrue(t:highlight:hasAnchor());
		Assert:isTrue(t:accent:hasAnchor());
		Assert:isTrue(t:layer:layer:shadowBlurPt == 0.0 && t:layer:layer:shadowGrowPt > 0.9 && t:layer:layer:shadowOffsetYPt > 0.9);
		Assert:isTrue(
			t:button:layer:shadowBlurPt == 0.0
			&& t:button:layer:shadowGrowPt == 0.0
			&& t:button:layer:shadowOffsetXPt == 0.0
			&& t:button:layer:shadowOffsetYPt == 0.0
		);

		Assert:isTrue(t:effects:hover:brightness < -0.07);
		Assert:isTrue(t:effects:active:brightness < -0.15);
		Assert:isTrue(t:sizes:baseTextPt > 9.9 && t:sizes:baseTextPt < 10.1);
		Assert:areEqualInt(8, t:sizes:px(pt: t:sizes:containerPaddingPt));

		local Theme is d: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:isTrue(d:effects:hover:brightness > 0.10);
		Assert:isTrue(d:layer:layer:shadowBlurPt == 0.0 && d:layer:layer:shadowGrowPt > 0.9 && d:layer:layer:shadowOffsetYPt > 0.9);
	}

	Function is testAnchorInheritanceAndCycleGuard(){
		local Material is a: (
			name: 'a',
			background: MaterialBackground(fill: SolidFill(colorA: Color(r: 10, g: 20, b: 30)), inheritFill: true),
			edge: MaterialEdge(style: StrokeStyle:DOUBLE, thicknessPt: 2.0, inheritFromAnchor: true)
		);
		local Material is b: (
			name: 'b',
			background: MaterialBackground(fill: SolidFill(colorA: Color(r: 200, g: 100, b: 50)), inheritFill: true),
			edge: MaterialEdge(inheritFromAnchor: true)
		);
		a:setAnchor(anchor: b);
		b:setAnchor(anchor: a);

		# Cyclic chain must terminate cleanly on revisit without infinite recursion
		local MaterialBackground is bg: a:resolvedBackground();
		local MaterialEdge is ed: a:resolvedEdge();
		Assert:isTrue(bg:fill:baseColorA():red() == 10 || bg:fill:baseColorA():red() == 200);
		Assert:isTrue(ed:style == StrokeStyle:DOUBLE);
	}

	Function is testGradientBlendToAnchor(){
		local Material is surface: (
			name: 'surface',
			background: MaterialBackground(fill: SolidFill(colorA: Color(r: 0, g: 0, b: 255)))
		);
		local Material is tab: (
			name: 'tab',
			background: MaterialBackground(
				fill: SolidFill(colorA: Color(r: 255, g: 0, b: 0)),
				blendMode: MaterialBlendMode:NORMAL,
				blendShape: MaterialBlendShape:LINEAR,
				opacity: 1.0,
				endOpacity: 0.0,
				angleDeg: 90.0
			)
		);
		tab:setAnchor(anchor: surface);

		local SuitCanvas is canvas: (width: 20, height: 20);
		canvas:clear(color: 0);
		local DrawContext is ctx: (canvas: canvas);
		tab:render(ctx: ctx, x: 0, y: 0, w: 20, h: 20);

		local Int is px: canvas:pixelsAddr();
		local Int is topPx: Mem:loadI32(ptr: px, byteOffset: (0 * 20 + 10) * 4);
		local Int is botPx: Mem:loadI32(ptr: px, byteOffset: (19 * 20 + 10) * 4);
		# Top is predominantly red (tab), bottom blends toward blue (surface anchor)
		Assert:isTrue(((topPx >> 16) & 255) > (topPx & 255));
		Assert:isTrue((botPx & 255) > ((botPx >> 16) & 255));
		canvas:dispose();
	}
}
