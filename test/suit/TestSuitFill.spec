#! specunit: suite

Class of SpecUnitTest is TestSuitFill{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'struct', [Array, Map]],
		['base', 'suit', SuitCanvas],
		['base', 'fabric', [Color, FillStyle, FillMode, DrawContext, StrokeStyle]],
		['base', 'suit', [Fill, FillPropKind, FillPropSpec, ColorFill, PatternFill, Material, MaterialBackground, MaterialEdge, MaterialLayer]]
	];

	Function is testColorFillSchemaAndRange(){
		local ColorFill is cf: ColorFill();
		Assert:areEqualString('Color', cf:name());

		local Map of String to FillPropSpec is specs: cf:propertySpecs();
		Assert:isTrue(specs:has(key: 'colorA'));
		Assert:isTrue(specs:has(key: 'colorB'));
		Assert:isTrue(specs:has(key: 'mix'));

		local FillPropSpec is spA: specs:get(key: 'colorA', default: FillPropSpec());
		Assert:isTrue(spA:kind == FillPropKind:COLOR);

		local FillPropSpec is spMix: specs:get(key: 'mix', default: FillPropSpec());
		Assert:isTrue(spMix:kind == FillPropKind:FLOAT);
		Assert:isTrue(spMix:minVal == 0.0);
		Assert:isTrue(spMix:maxVal == 100.0);
	}

	Function is testColorFillMixAndClamping(){
		local ColorFill is cf: ColorFill(
			colorA: Color(r: 0, g: 0, b: 0),
			colorB: Color(r: 200, g: 100, b: 50),
			mix: 0.0
		);
		Assert:areEqualString('#000000', cf:resolvedColor():toHex());

		cf:setFloatProp(key: 'mix', value: 50.0);
		local Color is mid: cf:resolvedColor();
		Assert:isTrue(mid:red() >= 99 && mid:red() <= 101);
		Assert:isTrue(mid:green() >= 49 && mid:green() <= 51);
		Assert:isTrue(mid:blue() >= 24 && mid:blue() <= 26);

		# Clamps above 100 and below 0
		cf:setFloatProp(key: 'mix', value: 250.0);
		Assert:isTrue(cf:getFloatProp(key: 'mix') == 100.0);
		Assert:areEqualString('#C86432', cf:resolvedColor():toHex());

		cf:setFloatProp(key: 'mix', value: -20.0);
		Assert:isTrue(cf:getFloatProp(key: 'mix') == 0.0);
		Assert:areEqualString('#000000', cf:resolvedColor():toHex());

		local FillStyle is fs: cf:toFillStyle();
		Assert:isTrue(fs:fillMode() == FillMode:SOLID);
		local MaterialBackground is mb: MaterialBackground:fromFill(fillDef: cf);
		Assert:isTrue(mb:fill:fillMode() == FillMode:SOLID);
	}

	Function is testPatternFillsAndMaterialTexCache(){
		local Array of FillMode is modes: Array([
			FillMode:LINEAR, FillMode:RADIAL, FillMode:GRAIN,
			FillMode:VORONOI, FillMode:CLOUDS, FillMode:NOISE, FillMode:PERLIN
		]);
		local Int is i: 0;
		while({ i < modes:length() }, {
			local FillMode is m: modes:get(index: i);
			local PatternFill is pf: PatternFill(mode: m);
			Assert:isTrue(pf:propertySpecs():has(key: 'colorA'));
			Assert:isTrue(pf:toFillStyle():fillMode() == m);
			local Fill is roundTrip: PatternFill:fromFillStyle(fs: pf:toFillStyle());
			Assert:areEqualString(pf:name(), roundTrip:name());
			i: i + 1;
		});

		# Verify fill-specific property names & advanced flags
		local PatternFill is gf: PatternFill(mode: FillMode:GRAIN);
		Assert:isTrue(gf:propertySpecs():has(key: 'grainWidth'));
		Assert:isTrue(gf:propertySpecs():has(key: 'colorVariation'));
		Assert:isTrue(gf:propertySpecs():has(key: 'edgeSoftness'));
		Assert:isTrue(gf:propertySpecs():get(key: 'seed', default: FillPropSpec()):advanced);

		local PatternFill is vf: PatternFill(mode: FillMode:VORONOI);
		Assert:isTrue(vf:propertySpecs():has(key: 'cellWidth'));
		Assert:isTrue(vf:propertySpecs():has(key: 'borderBlend'));
		Assert:isTrue(vf:propertySpecs():get(key: 'distanceMetric', default: FillPropSpec()):advanced);
		vf:setIntProp(key: 'distanceMetric', value: 2);
		Assert:areEqualInt(2, vf:getIntProp(key: 'distanceMetric'));
		local Fill is vfRound: PatternFill:fromFillStyle(fs: vf:toFillStyle());
		Assert:areEqualInt(2, vfRound:getIntProp(key: 'distanceMetric'));

		# Verify Material caches generated fractal texture per (w, h) and hits on subsequent draws
		local PatternFill is perlin: PatternFill(mode: FillMode:PERLIN, colorA: Color(r: 30, g: 50, b: 80), colorB: Color(r: 120, g: 180, b: 240));
		local Material is mat: Material(
			name: 'cachedPerlin',
			background: MaterialBackground:fromFill(fillDef: perlin),
			edge: MaterialEdge(style: StrokeStyle:DOUBLE, thicknessPt: 1.0, cornerRadiusPt: 4.0),
			layer: MaterialLayer(innerShadowBlurPt: 2.0, innerGlowBlurPt: 2.0, innerGlowColor: Color(r: 255, g: 255, b: 255, a: 80))
		);
		local SuitCanvas is canvas: SuitCanvas(width: 200, height: 100);
		local DrawContext is ctx: DrawContext(canvas: canvas);

		mat:render(ctx: ctx, x: 0, y: 0, w: 80, h: 40);
		Assert:areEqualInt(1, mat:texCacheMisses);
		Assert:areEqualInt(0, mat:texCacheHits);

		mat:render(ctx: ctx, x: 10, y: 10, w: 80, h: 40);
		Assert:areEqualInt(1, mat:texCacheMisses);
		Assert:areEqualInt(1, mat:texCacheHits);

		# New control size generates & caches a second texture; old size still hits
		mat:render(ctx: ctx, x: 0, y: 50, w: 120, h: 40);
		Assert:areEqualInt(2, mat:texCacheMisses);
		mat:render(ctx: ctx, x: 0, y: 0, w: 80, h: 40);
		Assert:areEqualInt(2, mat:texCacheHits);

		# Verify LinearFill and RadialFill invalidate Material cache when angleDeg / centerX / blendWidth change
		local PatternFill is lin: PatternFill(mode: FillMode:LINEAR, colorA: Color(r: 20, g: 40, b: 80), colorB: Color(r: 220, g: 180, b: 90));
		local Material is linMat: Material(name: 'cachedLin', background: MaterialBackground:fromFill(fillDef: lin));
		linMat:render(ctx: ctx, x: 0, y: 0, w: 60, h: 40);
		Assert:areEqualInt(1, linMat:texCacheMisses);
		lin:setFloatProp(key: 'angleDeg', value: 45.0);
		linMat:background:fill: lin:toFillStyle();
		linMat:render(ctx: ctx, x: 0, y: 0, w: 60, h: 40);
		Assert:areEqualInt(2, linMat:texCacheMisses);
		lin:setFloatProp(key: 'centerX', value: 0.2);
		linMat:background:fill: lin:toFillStyle();
		linMat:render(ctx: ctx, x: 0, y: 0, w: 60, h: 40);
		Assert:areEqualInt(3, linMat:texCacheMisses);

		# Verify LinearFill and RadialFill expose and round-trip Inscribe/Circumscribe bounds
		Assert:isTrue(lin:propertySpecs():has(key: 'bounds'));
		lin:setIntProp(key: 'bounds', value: 1);
		local Fill is linRt: PatternFill:fromFillStyle(fs: lin:toFillStyle());
		Assert:areEqualInt(1, linRt:getIntProp(key: 'bounds'));

		local PatternFill is rad: PatternFill(mode: FillMode:RADIAL);
		Assert:isTrue(rad:propertySpecs():has(key: 'bounds'));
		rad:setIntProp(key: 'bounds', value: 1);
		local Fill is radRt: PatternFill:fromFillStyle(fs: rad:toFillStyle());
		Assert:areEqualInt(1, radRt:getIntProp(key: 'bounds'));

		canvas:dispose();
	}
}
