#! specunit: suite

Class of SpecUnitTest is TestFabricTheme{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'sys', as Mem()],
		['base', 'sys', as Process()],
		['base', 'fabric', [Color, Theme, ThemePreset, StrokeStyle, BorderStyleBox, ShadowStyle, DrawContext, FillStyle, RadialFill, GrainFill, VoronoiFill, CloudsFill, NoiseFill, PerlinFill, FillMode, GradientBounds]],
		['base', 'suit', SuitCanvas]
	];

	Function is testColorHslAndRotateHue(){
		local Color is red: Color(r: 255, g: 0, b: 0);
		local Color is green: red:rotateHue(degrees: 120.0);
		Assert:isTrue(green:green() > 240);
		Assert:isTrue(green:red() < 15);
		local Color is fromHsl: Color:fromHsl(hDeg: 240.0, s: 1.0, l: 0.5);
		Assert:isTrue(fromHsl:blue() > 240);
		Assert:areEqualString('#0000FFFF', fromHsl:toHexAlpha());
	}

	Function is testThemeBorderShadowPreservationAndJsonRoundTrip(){
		local Theme is t: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:areEqualString('#4C4C4C', t:detail:toHex());
		Assert:areEqualString('#828282', t:highlight:toHex());
		Assert:areEqualString('#989898', t:secondary:toHex());
		Assert:areEqualString('#555555', t:accent:toHex());
		t:setPanelShadowBlurPt(pt: 6.0);
		t:setPanelInnerShadowBlurPt(pt: 4.0);
		t:setPanelInnerShadowOffsetXPt(pt: 1.5);
		t:setPanelInnerShadowOffsetYPt(pt: 2.5);

		# Width-only BorderStyleBox must NOT wipe existing shadows
		t:setPanelBorder(BorderStyleBox(widthPt: 2.0));
		Assert:isTrue(t:panelShadowBlurPt > 5.5);
		Assert:isTrue(t:panelInnerShadowBlurPt > 3.5);

		# JSON round-trip must preserve panelInnerShadow* and StrokeStyle fields
		t:setPanelBorderStyle(style: StrokeStyle:BEVEL);
		t:setDividerStyle(style: StrokeStyle:DOUBLE);
		t:setButtonBorderStyle(style: StrokeStyle:OUTSET);
		local String is encoded: t:toJson();
		local Theme is t2: Theme:forPreset(preset: ThemePreset:LIGHT);
		Assert:isTrue(t2:fromJson(json: encoded));
		Assert:isTrue(t2:panelInnerShadowBlurPt > 3.5);
		Assert:isTrue(t2:panelInnerShadowOffsetXPt > 1.0);
		Assert:isTrue(t2:panelInnerShadowOffsetYPt > 2.0);
		Assert:isTrue(t2:panelBorderStyle == StrokeStyle:BEVEL);
		Assert:isTrue(t2:dividerStyle == StrokeStyle:DOUBLE);
		Assert:isTrue(t2:buttonBorderStyle == StrokeStyle:OUTSET);

		# StrokeStyle:NONE zeroes border pixel thickness
		t2:setPanelBorderStyle(style: StrokeStyle:NONE);
		Assert:areEqualInt(0, t2:panelBorderPx(scaleFactor: 1.0));

		# Explicit ShadowStyle(blurPt: 0.0) clears the shadow
		t:setPanelBorder(BorderStyleBox(shadow: ShadowStyle(blurPt: 0.0)));
		Assert:isTrue(t:panelShadowBlurPt < 0.01);
	}

	Function is testDrawContextClipStack(){
		local SuitCanvas is canvas: SuitCanvas(width: 100, height: 100);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		Assert:isFalse(ctx:hasClip);
		ctx:setClip(x: 10, y: 10, w: 50, h: 50);
		Assert:isTrue(ctx:hasClip);
		ctx:setClip(x: 20, y: 20, w: 60, h: 60);
		Assert:areEqualInt(20, ctx:clipX);
		Assert:areEqualInt(40, ctx:clipW);
		ctx:clearClip();
		Assert:isTrue(ctx:hasClip);
		Assert:areEqualInt(10, ctx:clipX);
		ctx:clearClip();
		Assert:isFalse(ctx:hasClip);
		canvas:dispose();
	}

	Function is testDrawContextBlitArgb(){
		local SuitCanvas is canvas: SuitCanvas(width: 10, height: 10);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local Int is black: 255 << 24;
		canvas:clear(color: black);
		local Int is src: alloc(bytes: 4 * 4);
		local Int is red: (255 << 24) | (255 << 16);
		storeI32(ptr: src, byteOffset: 0, val: red);
		storeI32(ptr: src, byteOffset: 4, val: red);
		storeI32(ptr: src, byteOffset: 8, val: red);
		storeI32(ptr: src, byteOffset: 12, val: 0);
		ctx:setClip(x: 2, y: 2, w: 1, h: 2);
		ctx:blitArgb(dstX: 2, dstY: 2, srcAddr: src, srcW: 2, srcH: 2);
		ctx:clearClip();
		local Int is dst: canvas:pixelsAddr();
		Assert:areEqualInt(red, loadI32(ptr: dst, byteOffset: (2 * 10 + 2) * 4));
		# Clipped column (x=3) must remain black
		Assert:areEqualInt(black, loadI32(ptr: dst, byteOffset: (2 * 10 + 3) * 4));
		free(ptr: src);
		canvas:dispose();
	}

	Function is testRadialGradientSimdParallelSymmetryClipAndTails(){
		# 200x160 canvas; 183x137 radial gradient (>16384 px -> triggers 4-thread ThreadScope + SIMD + tail)
		local SuitCanvas is canvas: SuitCanvas(width: 200, height: 160);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local Int is bg: (255 << 24);
		canvas:clear(color: bg);

		local FillStyle is fill: RadialFill(
			colorA: Color(r: 255, g: 0, b: 0),
			colorB: Color(r: 0, g: 0, b: 255),
			blendWidth: 0.6,
			bounds: GradientBounds:INSCRIBE
		);
		# Odd rect dimensions + rounded corners + clip
		ctx:setClip(x: 11, y: 9, w: 175, h: 131);
		ctx:fillRoundRectStyled(x: 7, y: 5, w: 183, h: 137, radius: 11, fill: fill);
		ctx:clearClip();

		local Int is px: canvas:pixelsAddr();
		# Outside clip (x=9, y=50) must stay untouched background
		Assert:areEqualInt(bg, loadI32(ptr: px, byteOffset: (50 * 200 + 9) * 4));
		# Center pixel (7 + 91 = 98, 5 + 68 = 73) should be pure red (colorA)
		local Int is centerCol: loadI32(ptr: px, byteOffset: (73 * 200 + 98) * 4);
		local Int is cR: (centerCol >> 16) & 255;
		local Int is cB: centerCol & 255;
		Assert:isTrue(cR > 240);
		Assert:isTrue(cB < 15);
		# Left/right symmetry across center (proves 4-thread SIMD scratch isolation & tail parity)
		local Int is leftCol: loadI32(ptr: px, byteOffset: (73 * 200 + (98 - 35)) * 4);
		local Int is rightCol: loadI32(ptr: px, byteOffset: (73 * 200 + (98 + 35)) * 4);
		Assert:areEqualInt(leftCol, rightCol);
		# Top/bottom symmetry across ThreadScope bands
		local Int is topCol: loadI32(ptr: px, byteOffset: ((73 - 30) * 200 + 98) * 4);
		local Int is botCol: loadI32(ptr: px, byteOffset: ((73 + 30) * 200 + 98) * 4);
		Assert:areEqualInt(topCol, botCol);
		canvas:dispose();
	}

	Function is testShadowCornerSimdSymmetryAndNoLeak(){
		local SuitCanvas is canvas: SuitCanvas(width: 120, height: 100);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local Int is white: (255 << 24) | (255 << 16) | (255 << 8) | 255;
		canvas:clear(color: white);
		local Int is shCol: (160 << 24);
		# blur=9, radius=4 -> cornerW = 13 (3*4 SIMD + 1 scalar tail)
		ctx:drawShadow(x: 20, y: 20, w: 61, h: 43, radius: 4, offsetX: 0, offsetY: 0, blurRadius: 9, color: shCol);
		local Int is px: canvas:pixelsAddr();
		# Verify exact 4-way corner symmetry on both SIMD lanes (dx=2) and tail lane (dx=12)
		local Int is tl1: loadI32(ptr: px, byteOffset: ((20 - 9 + 2) * 120 + (20 - 9 + 2)) * 4);
		local Int is tr1: loadI32(ptr: px, byteOffset: ((20 - 9 + 2) * 120 + (20 + 61 + 9 - 1 - 2)) * 4);
		local Int is bl1: loadI32(ptr: px, byteOffset: ((20 + 43 + 9 - 1 - 2) * 120 + (20 - 9 + 2)) * 4);
		local Int is br1: loadI32(ptr: px, byteOffset: ((20 + 43 + 9 - 1 - 2) * 120 + (20 + 61 + 9 - 1 - 2)) * 4);
		Assert:areEqualInt(tl1, tr1);
		Assert:areEqualInt(tl1, bl1);
		Assert:areEqualInt(tl1, br1);

		local Int is tlTail: loadI32(ptr: px, byteOffset: ((20 - 9 + 12) * 120 + (20 - 9 + 12)) * 4);
		local Int is brTail: loadI32(ptr: px, byteOffset: ((20 + 43 + 9 - 1 - 12) * 120 + (20 + 61 + 9 - 1 - 12)) * 4);
		Assert:areEqualInt(tlTail, brTail);
		Assert:isTrue(tlTail != white);

		# Leak check: 400 shadow renders should not grow peak RSS materially
		local Int is rssBefore: Process:peakMemoryKb();
		local Int is i: 0;
		while({ i < 400 }, {
			ctx:drawShadow(x: 20, y: 20, w: 61, h: 43, radius: 4, offsetX: 0, offsetY: 0, blurRadius: 9, color: shCol);
			i: i + 1;
		});
		local Int is rssAfter: Process:peakMemoryKb();
		Assert:isTrue(rssAfter - rssBefore < 1024);
		canvas:dispose();
	}

	Function is testThemeResolveTabFillLightAndDark(){
		local Theme is lightTheme: Theme:forPreset(preset: ThemePreset:LIGHT);
		local FillStyle is lAct: lightTheme:resolveTabFill(active: true, hovered: false);
		local FillStyle is lInact: lightTheme:resolveTabFill(active: false, hovered: false);
		local Int is lActLum: lAct:applyEffects(c: lAct:baseColorA()):red();
		local Int is lInactLum: lInact:applyEffects(c: lInact:baseColorA()):red();
		# In light theme, active tab is brighter than recessed inactive tab
		Assert:isTrue(lActLum > lInactLum);

		local Theme is darkTheme: Theme:forPreset(preset: ThemePreset:DARK);
		local FillStyle is dAct: darkTheme:resolveTabFill(active: true, hovered: false);
		local FillStyle is dInact: darkTheme:resolveTabFill(active: false, hovered: false);
		local Int is dActLum: dAct:applyEffects(c: dAct:baseColorA()):red();
		local Int is dInactLum: dInact:applyEffects(c: dInact:baseColorA()):red();
		# In dark theme, active tab is also brighter than inactive tab
		Assert:isTrue(dActLum > dInactLum);
	}

	Function is testGrainFillDeterminismAndJsonRoundTrip(){
		local SuitCanvas is canvas: SuitCanvas(width: 80, height: 60);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local GrainFill is grainFill: GrainFill(
			colorA: Color(r: 60, g: 120, b: 180),
			colorB: Color(r: 200, g: 140, b: 80),
			centerX: 0.5,
			centerY: 0.5,
			blendWidth: 0.75,
			smooth: 0.0
		);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: grainFill);
		local Int is px: canvas:pixelsAddr();
		local Int is gw: grainFill:grainSizePx(norm: 0.5);
		Assert:isTrue(gw > 1);
		# Pixels inside the same grain cell must match identically
		local Int is p0: loadI32(ptr: px, byteOffset: (4 * 80 + 4) * 4);
		local Int is p1: loadI32(ptr: px, byteOffset: (4 * 80 + 5) * 4);
		Assert:areEqualInt(p0, p1);
		# Re-rendering produces identical deterministic pixels
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: grainFill);
		local Int is p0Again: loadI32(ptr: px, byteOffset: (4 * 80 + 4) * 4);
		Assert:areEqualInt(p0, p0Again);
		canvas:dispose();

		local Theme is t: Theme:forPreset(preset: ThemePreset:DARK);
		t:setSurfaceFill(fill: grainFill);
		local String is jsonStr: t:toJson();
		local Theme is parsed: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:isTrue(parsed:fromJson(json: jsonStr));
		Assert:isTrue(parsed:surfaceFill:fillMode() == FillMode:GRAIN);
	}

	Function is testVoronoiFillDeterminismAndJsonRoundTrip(){
		local SuitCanvas is canvas: SuitCanvas(width: 80, height: 60);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local VoronoiFill is vf: VoronoiFill(
			colorA: Color(r: 45, g: 95, b: 170),
			colorB: Color(r: 220, g: 165, b: 75),
			centerX: 0.4,
			centerY: 0.4,
			angleDeg: 25.0,
			blendWidth: 0.65,
			smooth: 0.5
		);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: vf);
		local Int is px: canvas:pixelsAddr();
		local Int is p0: loadI32(ptr: px, byteOffset: (10 * 80 + 10) * 4);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: vf);
		local Int is p0Again: loadI32(ptr: px, byteOffset: (10 * 80 + 10) * 4);
		Assert:areEqualInt(p0, p0Again);
		canvas:dispose();

		local Theme is t: Theme:forPreset(preset: ThemePreset:DARK);
		t:setSurfaceFill(fill: vf);
		local String is jsonStr: t:toJson();
		local Theme is parsed: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:isTrue(parsed:fromJson(json: jsonStr));
		Assert:isTrue(parsed:surfaceFill:fillMode() == FillMode:VORONOI);
	}

	Function is testCloudsFillDeterminismAndJsonRoundTrip(){
		local SuitCanvas is canvas: SuitCanvas(width: 80, height: 60);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local CloudsFill is cf: CloudsFill(
			colorA: Color(r: 30, g: 55, b: 95),
			colorB: Color(r: 230, g: 240, b: 255),
			centerX: 0.45,
			centerY: 0.45,
			angleDeg: 15.0,
			blendWidth: 0.55,
			smooth: 0.65
		);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: cf);
		local Int is px: canvas:pixelsAddr();
		local Int is p0: loadI32(ptr: px, byteOffset: (12 * 80 + 12) * 4);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: cf);
		local Int is p0Again: loadI32(ptr: px, byteOffset: (12 * 80 + 12) * 4);
		Assert:areEqualInt(p0, p0Again);
		canvas:dispose();

		local Theme is t: Theme:forPreset(preset: ThemePreset:DARK);
		t:setSurfaceFill(fill: cf);
		local String is jsonStr: t:toJson();
		local Theme is parsed: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:isTrue(parsed:fromJson(json: jsonStr));
		Assert:isTrue(parsed:surfaceFill:fillMode() == FillMode:CLOUDS);
	}

	Function is testNoiseFillDeterminismAndJsonRoundTrip(){
		local SuitCanvas is canvas: SuitCanvas(width: 80, height: 60);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local NoiseFill is kf: NoiseFill(
			colorA: Color(r: 35, g: 45, b: 65),
			colorB: Color(r: 235, g: 240, b: 250),
			centerX: 0.4,
			centerY: 0.4,
			angleDeg: 20.0,
			blendWidth: 0.5,
			smooth: 0.6
		);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: kf);
		local Int is px: canvas:pixelsAddr();
		local Int is p0: loadI32(ptr: px, byteOffset: (12 * 80 + 12) * 4);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: kf);
		local Int is p0Again: loadI32(ptr: px, byteOffset: (12 * 80 + 12) * 4);
		Assert:areEqualInt(p0, p0Again);
		canvas:dispose();

		local Theme is t: Theme:forPreset(preset: ThemePreset:DARK);
		t:setSurfaceFill(fill: kf);
		local String is jsonStr: t:toJson();
		local Theme is parsed: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:isTrue(parsed:fromJson(json: jsonStr));
		Assert:isTrue(parsed:surfaceFill:fillMode() == FillMode:NOISE);
	}

	Function is testPerlinFillDeterminismAndJsonRoundTrip(){
		local SuitCanvas is canvas: SuitCanvas(width: 80, height: 60);
		local DrawContext is ctx: DrawContext(canvas: canvas);
		local PerlinFill is pf: PerlinFill(
			colorA: Color(r: 30, g: 50, b: 85),
			colorB: Color(r: 220, g: 235, b: 250),
			centerX: 0.45,
			centerY: 0.45,
			angleDeg: 30.0,
			blendWidth: 0.5,
			smooth: 0.5
		);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: pf);
		local Int is px: canvas:pixelsAddr();
		local Int is p0: loadI32(ptr: px, byteOffset: (12 * 80 + 12) * 4);
		ctx:fillRoundRectStyled(x: 4, y: 4, w: 72, h: 52, radius: 0, fill: pf);
		local Int is p0Again: loadI32(ptr: px, byteOffset: (12 * 80 + 12) * 4);
		Assert:areEqualInt(p0, p0Again);
		canvas:dispose();

		local Theme is t: Theme:forPreset(preset: ThemePreset:DARK);
		t:setSurfaceFill(fill: pf);
		local String is jsonStr: t:toJson();
		local Theme is parsed: Theme:forPreset(preset: ThemePreset:DARK);
		Assert:isTrue(parsed:fromJson(json: jsonStr));
		Assert:isTrue(parsed:surfaceFill:fillMode() == FillMode:PERLIN);
	}

	Function is testMarblePresetValues(){
		Assert:areEqualString('Marble', Theme:presetLabel(preset: ThemePreset:MARBLE));
		Assert:areEqualString('marble', Theme:presetId(preset: ThemePreset:MARBLE));
		Assert:isTrue(Theme:presetFromString(name: 'marble') == ThemePreset:MARBLE);

		local Theme is m: Theme:forPreset(preset: ThemePreset:MARBLE);
		Assert:areEqualString('#FFFFFF', m:background:toHex());
		Assert:areEqualString('#EEEEEE', m:surface:toHex());
		Assert:areEqualString('#1C1C1C', m:primary:toHex());
		Assert:areEqualString('#5F768D', m:secondary:toHex());
		Assert:areEqualString('#ADADAD', m:accent:toHex());
		Assert:areEqualString('#C5D8EA', m:highlight:toHex());
		Assert:areEqualString('#D7D7D7', m:detail:toHex());
		Assert:isTrue(m:customMetrics);
		Assert:isTrue(m:customSurfaceFill);
		Assert:isTrue(m:customButtonFill);
		Assert:isTrue(m:surfaceFill:fillMode() == FillMode:LINEAR);
		Assert:areEqualString('#DCE9FB', m:surfaceFill:baseColorB():toHex());
		Assert:isTrue(m:buttonFill:fillMode() == FillMode:PERLIN);
		Assert:areEqualString('#F4F4F4', m:buttonFill:baseColorA():toHex());
		Assert:areEqualString('#CED6E3', m:buttonFill:baseColorB():toHex());
		Assert:isTrue(m:panelBorderStyle == StrokeStyle:GROOVE);
		Assert:isTrue(m:buttonCornerRadiusPt > 7.7 && m:buttonCornerRadiusPt < 7.9);
		Assert:isTrue(m:selectedSaturationShift < -0.99);
	}
}
