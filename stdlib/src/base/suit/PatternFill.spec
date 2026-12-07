#! Package base:suit
#! Self-describing [Fill] adapter covering all gradient, pattern, and procedural fractal [FillMode]s
#! (`LINEAR`, `RADIAL`, `GRAIN`, `VORONOI`, `CLOUDS`, `NOISE`, `PERLIN`).

Class of Fill is PatternFill{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'fabric', [Color, FillMode, GradientBounds, FillStyle, SolidFill, LinearFill, RadialFill, GrainFill, VoronoiFill, CloudsFill, NoiseFill, PerlinFill]],
		['base', 'suit', [Fill, ColorFill, FillPropKind, FillPropSpec]]
	];

	FillMode is mode: FillMode:LINEAR;
	Color is colorA: Color(r: 40, g: 44, b: 56);
	Color is colorB: Color(r: 90, g: 150, b: 235);
	Float is centerX: 0.5;
	Float is centerY: 0.5;
	Float is angleDeg: 0.0;
	Float is blendWidth: 0.5;
	Float is smooth: 0.5;

	# Procedural-specific & advanced parameters
	Float is hueVariation: 0.5;
	Float is roughness: 0.65;
	Int is octaves: 3;
	Float is persistence: 0.5;
	Float is lacunarity: 2.03;
	Float is jitter: 0.70;
	Int is distanceMetric: 0;
	Int is gradientBounds: 0;
	Float is borderWidth: 0.0;
	Color is borderColor: Color(r: 0, g: 0, b: 0, a: 255);
	Int is seed: 0;

	## Initializes a new [PatternFill] instance with [mode], [colorA].
	replace Function is init(
		FillMode is mode: FillMode:LINEAR,
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is centerX: 0.5,
		Float is centerY: 0.5,
		Float is angleDeg: 0.0,
		Float is blendWidth: 0.5,
		Float is smooth: 0.5,
		Float is hueVariation: 0.5,
		Float is roughness: 0.65,
		Int is octaves: -1,
		Float is persistence: 0.5,
		Float is lacunarity: 2.03,
		Float is jitter: 0.70,
		Int is distanceMetric: 0,
		Int is gradientBounds: 0,
		Float is borderWidth: 0.0,
		Color is borderColor: Color(r: 0, g: 0, b: 0, a: 255),
		Int is seed: 0
	){
		:mode: mode;
		:colorA: colorA;
		:colorB: colorB;
		:centerX: clamp01(v: centerX);
		:centerY: clamp01(v: centerY);
		:angleDeg: angleDeg;
		:blendWidth: clamp01(v: blendWidth);
		:smooth: clamp01(v: smooth);
		:hueVariation: clamp01(v: hueVariation);
		:roughness: clampRange(v: roughness, lo: 0.1, hi: 1.5);
		:octaves: if({ octaves > 0 }, { octaves }, { if({ mode == FillMode:PERLIN }, { 1 }, { 3 }) });
		:persistence: clampRange(v: persistence, lo: 0.1, hi: 0.9);
		:lacunarity: clampRange(v: lacunarity, lo: 1.2, hi: 3.5);
		:jitter: clamp01(v: jitter);
		:distanceMetric: if({ distanceMetric < 0 }, { 0 }, { if({ distanceMetric > 2 }, { 2 }, { distanceMetric }) });
		:gradientBounds: if({ gradientBounds < 0 }, { 0 }, { if({ gradientBounds > 1 }, { 1 }, { gradientBounds }) });
		:borderWidth: clampRange(v: borderWidth, lo: 0.0, hi: 0.3);
		:borderColor: borderColor;
		:seed: if({ seed < 0 }, { 0 }, { seed });
	}

	local Function of Float is clamp01(Float is v){
		if { v < 0.0 } then { return 0.0; }
		if { v > 1.0 } then { return 1.0; }
		return v;
	}

	local Function of Float is clampRange(Float is v, Float is lo, Float is hi){
		if { v < lo } then { return lo; }
		if { v > hi } then { return hi; }
		return v;
	}

	## Reconstructs a self-describing [Fill] (`ColorFill` or `PatternFill`) from an existing [FillStyle].
	held Function of Fill is fromFillStyle(FillStyle is fs){
		local FillMode is m: fs:fillMode();
		local Color is ca: fs:baseColorA();
		return Conditional:match(on: m, when: [
			FillMode:SOLID: { ColorFill(colorA: ca, colorB: ca, mix: 0.0) as Fill },
			FillMode:LINEAR: {
				local LinearFill is lf: fs as LinearFill;
				PatternFill(
					mode: m,
					colorA: lf:colorA,
					colorB: lf:colorB,
					centerX: lf:centerX,
					centerY: lf:centerY,
					angleDeg: lf:angleDeg,
					blendWidth: lf:blendWidth,
					smooth: lf:smooth,
					gradientBounds: lf:bounds:ordinal()
				) as Fill
			},
			FillMode:RADIAL: {
				local RadialFill is rf: fs as RadialFill;
				PatternFill(
					mode: m,
					colorA: rf:colorA,
					colorB: rf:colorB,
					centerX: rf:centerX,
					centerY: rf:centerY,
					blendWidth: rf:blendWidth,
					smooth: rf:smooth,
					gradientBounds: rf:bounds:ordinal()
				) as Fill
			},
			FillMode:GRAIN: {
				local GrainFill is gf: fs as GrainFill;
				PatternFill(
					mode: m,
					colorA: gf:colorA,
					colorB: gf:colorB,
					centerX: gf:grainWidth,
					centerY: gf:grainHeight,
					angleDeg: gf:angleDeg,
					blendWidth: gf:colorVariation,
					smooth: gf:edgeSoftness,
					hueVariation: gf:hueVariation,
					seed: gf:seed
				) as Fill
			},
			FillMode:NOISE: {
				local NoiseFill is nf: fs as NoiseFill;
				PatternFill(
					mode: m,
					colorA: nf:colorA,
					colorB: nf:colorB,
					centerX: nf:tileWidth,
					centerY: nf:tileHeight,
					angleDeg: nf:angleDeg,
					blendWidth: nf:colorVariation,
					smooth: nf:smoothness,
					roughness: nf:roughness,
					seed: nf:seed
				) as Fill
			},
			FillMode:PERLIN: {
				local PerlinFill is pf: fs as PerlinFill;
				PatternFill(
					mode: m,
					colorA: pf:colorA,
					colorB: pf:colorB,
					centerX: pf:scaleX,
					centerY: pf:scaleY,
					angleDeg: pf:angleDeg,
					blendWidth: pf:contrast,
					smooth: pf:smoothness,
					octaves: pf:octaves,
					seed: pf:seed
				) as Fill
			},
			FillMode:CLOUDS: {
				local CloudsFill is cf: fs as CloudsFill;
				PatternFill(
					mode: m,
					colorA: cf:colorA,
					colorB: cf:colorB,
					centerX: cf:cloudWidth,
					centerY: cf:cloudHeight,
					angleDeg: cf:angleDeg,
					blendWidth: cf:contrast,
					smooth: cf:smoothness,
					octaves: cf:octaves,
					persistence: cf:persistence,
					lacunarity: cf:lacunarity,
					seed: cf:seed
				) as Fill
			},
			FillMode:VORONOI: {
				local VoronoiFill is vf: fs as VoronoiFill;
				PatternFill(
					mode: m,
					colorA: vf:colorA,
					colorB: vf:colorB,
					centerX: vf:cellWidth,
					centerY: vf:cellHeight,
					angleDeg: vf:angleDeg,
					blendWidth: vf:colorVariation,
					smooth: vf:borderBlend,
					jitter: vf:jitter,
					distanceMetric: vf:distanceMetric,
					borderWidth: vf:borderWidth,
					borderColor: vf:borderColor,
					seed: vf:seed
				) as Fill
			}
		]);
	}

	## Computes/returns name (`String`).
	replace Function of String is name(){
		return match(on: mode, when: [
			FillMode:LINEAR:  { 'Linear' },
			FillMode:RADIAL:  { 'Radial' },
			FillMode:GRAIN:   { 'Grain' },
			FillMode:VORONOI: { 'Voronoi' },
			FillMode:CLOUDS:  { 'Clouds' },
			FillMode:NOISE:   { 'Noise' },
			FillMode:PERLIN:  { 'Perlin' },
			else:             { 'Pattern' }
		]);
	}

	## Computes/returns property specs (`Map of String to FillPropSpec`).
	replace Function of Map of FillPropSpec is propertySpecs(){
		local Map of FillPropSpec is specs: [:];
		specs:set(key: 'colorA', value: FillPropSpec(key: 'colorA', label: 'Color A', kind: FillPropKind:COLOR));
		specs:set(key: 'colorB', value: FillPropSpec(key: 'colorB', label: 'Color B', kind: FillPropKind:COLOR));

		if { mode == FillMode:GRAIN } then {
			specs:set(key: 'grainWidth', value: FillPropSpec(key: 'grainWidth', label: 'Grain Width', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
			specs:set(
				key: 'grainHeight',
				value: FillPropSpec(key: 'grainHeight', label: 'Grain Height', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02)
			);
			specs:set(key: 'angleDeg', value: FillPropSpec(key: 'angleDeg', label: 'Angle Deg', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 360.0, step: 5.0));
			specs:set(
				key: 'colorVariation',
				value: FillPropSpec(key: 'colorVariation', label: 'Color Variation', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02)
			);
			specs:set(
				key: 'edgeSoftness',
				value: FillPropSpec(key: 'edgeSoftness', label: 'Edge Softness', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02)
			);
			specs:set(
				key: 'hueVariation',
				value: FillPropSpec(key: 'hueVariation', label: 'Hue Variation', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02, advanced: true)
			);
			specs:set(key: 'seed', value: FillPropSpec(key: 'seed', label: 'Seed', kind: FillPropKind:INT, minVal: 0.0, maxVal: 999.0, step: 1.0, advanced: true));
			return specs;
		}

		if { mode == FillMode:NOISE } then {
			addNoisePropSpecs(specs: specs);
			return specs;
		}

		if { mode == FillMode:PERLIN } then {
			specs:set(key: 'scaleX', value: FillPropSpec(key: 'scaleX', label: 'Scale X', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
			specs:set(key: 'scaleY', value: FillPropSpec(key: 'scaleY', label: 'Scale Y', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
			specs:set(key: 'angleDeg', value: FillPropSpec(key: 'angleDeg', label: 'Angle Deg', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 360.0, step: 5.0));
			specs:set(key: 'contrast', value: FillPropSpec(key: 'contrast', label: 'Contrast', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
			specs:set(key: 'smoothness', value: FillPropSpec(key: 'smoothness', label: 'Smoothness', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
			specs:set(
				key: 'octaves',
				value: FillPropSpec(key: 'octaves', label: 'Octaves', kind: FillPropKind:INT, minVal: 1.0, maxVal: 4.0, step: 1.0, advanced: true)
			);
			specs:set(key: 'seed', value: FillPropSpec(key: 'seed', label: 'Seed', kind: FillPropKind:INT, minVal: 0.0, maxVal: 999.0, step: 1.0, advanced: true));
			return specs;
		}

		if { mode == FillMode:CLOUDS } then {
			addCloudsPropSpecs(specs: specs);
			return specs;
		}

		if { mode == FillMode:VORONOI } then {
			specs:set(key: 'cellWidth', value: FillPropSpec(key: 'cellWidth', label: 'Cell Width', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
			specs:set(key: 'cellHeight', value: FillPropSpec(key: 'cellHeight', label: 'Cell Height', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
			specs:set(key: 'angleDeg', value: FillPropSpec(key: 'angleDeg', label: 'Angle Deg', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 360.0, step: 5.0));
			specs:set(
				key: 'colorVariation',
				value: FillPropSpec(key: 'colorVariation', label: 'Color Variation', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02)
			);
			specs:set(
				key: 'borderBlend',
				value: FillPropSpec(key: 'borderBlend', label: 'Border Blend', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02)
			);
			specs:set(
				key: 'jitter',
				value: FillPropSpec(key: 'jitter', label: 'Jitter', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02, advanced: true)
			);
			specs:set(key: 'distanceMetric', value: FillPropSpec(
				key: 'distanceMetric',
				label: 'Distance Metric',
				kind: FillPropKind:INT,
				minVal: 0.0,
				maxVal: 2.0,
				step: 1.0,
				advanced: true,
				options: Array(['Euclidean', 'Manhattan', 'Chebyshev'])
			));
			specs:set(
				key: 'borderWidth',
				value: FillPropSpec(key: 'borderWidth', label: 'Border Width', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 0.3, step: 0.01, advanced: true)
			);
			specs:set(key: 'borderColor', value: FillPropSpec(key: 'borderColor', label: 'Border Color', kind: FillPropKind:COLOR, advanced: true));
			specs:set(key: 'seed', value: FillPropSpec(key: 'seed', label: 'Seed', kind: FillPropKind:INT, minVal: 0.0, maxVal: 999.0, step: 1.0, advanced: true));
			return specs;
		}

		specs:set(key: 'bounds', value: FillPropSpec(
			key: 'bounds',
			label: 'Bounds',
			kind: FillPropKind:INT,
			minVal: 0.0,
			maxVal: 1.0,
			step: 1.0,
			options: Array(['Inscribe', 'Circumscribe'])
		));
		specs:set(key: 'centerX', value: FillPropSpec(key: 'centerX', label: 'Center X', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(key: 'centerY', value: FillPropSpec(key: 'centerY', label: 'Center Y', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		if { mode != FillMode:RADIAL } then {
			specs:set(key: 'angleDeg', value: FillPropSpec(key: 'angleDeg', label: 'Angle Deg', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 360.0, step: 5.0));
		}
		specs:set(key: 'blendWidth', value: FillPropSpec(key: 'blendWidth', label: 'Blend Width', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(key: 'smooth', value: FillPropSpec(key: 'smooth', label: 'Smooth', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		return specs;
	}

	## Returns color prop for [key].
	replace Function of Color is getColorProp(String is key){
		if { key == 'colorA' } then { return colorA; }
		if { key == 'colorB' } then { return colorB; }
		if { key == 'borderColor' } then { return borderColor; }
		return Color();
	}

	## Sets color prop using [key], [value].
	replace Function is setColorProp(String is key, Color is value){
		if { key == 'colorA' } then { colorA: value; }
		if { key == 'colorB' } then { colorB: value; }
		if { key == 'borderColor' } then { borderColor: value; }
	}

	## Returns float prop for [key].
	replace Function of Float is getFloatProp(String is key){
		if { key == 'centerX' || key == 'grainWidth' || key == 'tileWidth' || key == 'scaleX' || key == 'cloudWidth' || key == 'cellWidth' } then { return centerX; }
		if { key == 'centerY' || key == 'grainHeight' || key == 'tileHeight' || key == 'scaleY' || key == 'cloudHeight' || key == 'cellHeight' } then { return centerY; }
		if { key == 'angleDeg' } then { return angleDeg; }
		if { key == 'blendWidth' || key == 'colorVariation' || key == 'contrast' } then { return blendWidth; }
		if { key == 'smooth' || key == 'edgeSoftness' || key == 'smoothness' || key == 'borderBlend' } then { return smooth; }
		if { key == 'hueVariation' } then { return hueVariation; }
		if { key == 'roughness' } then { return roughness; }
		if { key == 'persistence' } then { return persistence; }
		if { key == 'lacunarity' } then { return lacunarity; }
		if { key == 'jitter' } then { return jitter; }
		if { key == 'borderWidth' } then { return borderWidth; }
		return 0.0;
	}

	## Sets float prop using [key], [value].
	replace Function is setFloatProp(String is key, Float is value){
		if { key == 'centerX' || key == 'grainWidth' || key == 'tileWidth' || key == 'scaleX' || key == 'cloudWidth' || key == 'cellWidth' } then { centerX: clamp01(v: value); }
		if { key == 'centerY' || key == 'grainHeight' || key == 'tileHeight' || key == 'scaleY' || key == 'cloudHeight' || key == 'cellHeight' } then { centerY: clamp01(v: value); }
		if { key == 'angleDeg' } then { angleDeg: value; }
		if { key == 'blendWidth' || key == 'colorVariation' || key == 'contrast' } then { blendWidth: clamp01(v: value); }
		if { key == 'smooth' || key == 'edgeSoftness' || key == 'smoothness' || key == 'borderBlend' } then { smooth: clamp01(v: value); }
		if { key == 'hueVariation' } then { hueVariation: clamp01(v: value); }
		if { key == 'roughness' } then { roughness: clampRange(v: value, lo: 0.1, hi: 1.5); }
		if { key == 'persistence' } then { persistence: clampRange(v: value, lo: 0.1, hi: 0.9); }
		if { key == 'lacunarity' } then { lacunarity: clampRange(v: value, lo: 1.2, hi: 3.5); }
		if { key == 'jitter' } then { jitter: clamp01(v: value); }
		if { key == 'borderWidth' } then { borderWidth: clampRange(v: value, lo: 0.0, hi: 0.3); }
	}

	## Returns int prop for [key].
	replace Function of Int is getIntProp(String is key){
		if { key == 'octaves' } then { return octaves; }
		if { key == 'distanceMetric' } then { return distanceMetric; }
		if { key == 'bounds' } then { return gradientBounds; }
		if { key == 'seed' } then { return seed; }
		return 0;
	}

	## Sets int prop using [key], [value].
	replace Function is setIntProp(String is key, Int is value){
		if { key == 'octaves' } then {
			local Int is maxOct: if({ mode == FillMode:PERLIN }, { 4 }, { 6 });
			octaves: if({ value < 1 }, { 1 }, { if({ value > maxOct }, { maxOct }, { value }) });
		}
		if { key == 'distanceMetric' } then {
			distanceMetric: if({ value < 0 }, { 0 }, { if({ value > 2 }, { 2 }, { value }) });
		}
		if { key == 'bounds' } then {
			gradientBounds: if({ value < 0 }, { 0 }, { if({ value > 1 }, { 1 }, { value }) });
		}
		if { key == 'seed' } then {
			seed: if({ value < 0 }, { 0 }, { value });
		}
	}

	## Computes/returns to fill style (`FillStyle`).
	replace Function of FillStyle is toFillStyle(){
		local GradientBounds is gb: if({ gradientBounds == 1 }, { GradientBounds:CIRCUMSCRIBE }, { GradientBounds:INSCRIBE });
		if { mode == FillMode:LINEAR } then {
			return LinearFill(
				bounds: gb, colorA: :colorA, colorB: :colorB, centerX: :centerX, centerY: :centerY,
				angleDeg: :angleDeg, blendWidth: :blendWidth, smooth: :smooth
			) as FillStyle;
		}
		if { mode == FillMode:RADIAL } then {
			return RadialFill(bounds: gb, colorA: :colorA, colorB: :colorB, centerX: :centerX, centerY: :centerY, blendWidth: :blendWidth, smooth: :smooth) as FillStyle;
		}
		if { mode == FillMode:GRAIN } then {
			return GrainFill(
				colorA: :colorA, colorB: :colorB, grainWidth: :centerX, grainHeight: :centerY,
				angleDeg: :angleDeg, colorVariation: :blendWidth, edgeSoftness: :smooth, hueVariation: :hueVariation, seed: :seed
			) as FillStyle;
		}
		if { mode == FillMode:VORONOI } then {
			return VoronoiFill(
				colorA: :colorA, colorB: :colorB, cellWidth: :centerX, cellHeight: :centerY, angleDeg: :angleDeg,
				colorVariation: :blendWidth, borderBlend: :smooth, jitter: :jitter, distanceMetric: :distanceMetric,
				borderWidth: :borderWidth, borderColor: :borderColor, seed: :seed
			) as FillStyle;
		}
		if { mode == FillMode:CLOUDS } then {
			return CloudsFill(
				colorA: :colorA, colorB: :colorB, cloudWidth: :centerX, cloudHeight: :centerY, angleDeg: :angleDeg,
				contrast: :blendWidth, smoothness: :smooth, octaves: :octaves, persistence: :persistence, lacunarity: :lacunarity, seed: :seed
			) as FillStyle;
		}
		if { mode == FillMode:NOISE } then {
			return NoiseFill(
				colorA: :colorA, colorB: :colorB, tileWidth: :centerX, tileHeight: :centerY, angleDeg: :angleDeg,
				colorVariation: :blendWidth, smoothness: :smooth, roughness: :roughness, seed: :seed
			) as FillStyle;
		}
		if { mode == FillMode:PERLIN } then {
			return PerlinFill(
				colorA: :colorA, colorB: :colorB, scaleX: :centerX, scaleY: :centerY, angleDeg: :angleDeg,
				contrast: :blendWidth, smoothness: :smooth, octaves: :octaves, seed: :seed
			) as FillStyle;
		}
		return SolidFill(colorA: :colorA) as FillStyle;
	}

	local Function is addNoisePropSpecs(Map of FillPropSpec is specs){
		specs:set(key: 'tileWidth', value: FillPropSpec(key: 'tileWidth', label: 'Tile Width', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(key: 'tileHeight', value: FillPropSpec(key: 'tileHeight', label: 'Tile Height', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(key: 'angleDeg', value: FillPropSpec(key: 'angleDeg', label: 'Angle Deg', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 360.0, step: 5.0));
		specs:set(
			key: 'colorVariation',
			value: FillPropSpec(key: 'colorVariation', label: 'Color Variation', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02)
		);
		specs:set(key: 'smoothness', value: FillPropSpec(key: 'smoothness', label: 'Smoothness', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(
			key: 'roughness',
			value: FillPropSpec(key: 'roughness', label: 'Roughness', kind: FillPropKind:FLOAT, minVal: 0.1, maxVal: 1.5, step: 0.05, advanced: true)
		);
		specs:set(key: 'seed', value: FillPropSpec(key: 'seed', label: 'Seed', kind: FillPropKind:INT, minVal: 0.0, maxVal: 999.0, step: 1.0, advanced: true));
	}

	local Function is addCloudsPropSpecs(Map of FillPropSpec is specs){
		specs:set(key: 'cloudWidth', value: FillPropSpec(key: 'cloudWidth', label: 'Cloud Width', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(
			key: 'cloudHeight',
			value: FillPropSpec(key: 'cloudHeight', label: 'Cloud Height', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02)
		);
		specs:set(key: 'angleDeg', value: FillPropSpec(key: 'angleDeg', label: 'Angle Deg', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 360.0, step: 5.0));
		specs:set(key: 'contrast', value: FillPropSpec(key: 'contrast', label: 'Contrast', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(key: 'smoothness', value: FillPropSpec(key: 'smoothness', label: 'Smoothness', kind: FillPropKind:FLOAT, minVal: 0.0, maxVal: 1.0, step: 0.02));
		specs:set(
			key: 'octaves',
			value: FillPropSpec(key: 'octaves', label: 'Octaves', kind: FillPropKind:INT, minVal: 1.0, maxVal: 6.0, step: 1.0, advanced: true)
		);
		specs:set(
			key: 'persistence',
			value: FillPropSpec(key: 'persistence', label: 'Persistence', kind: FillPropKind:FLOAT, minVal: 0.1, maxVal: 0.9, step: 0.05, advanced: true)
		);
		specs:set(
			key: 'lacunarity',
			value: FillPropSpec(key: 'lacunarity', label: 'Lacunarity', kind: FillPropKind:FLOAT, minVal: 1.2, maxVal: 3.5, step: 0.05, advanced: true)
		);
		specs:set(key: 'seed', value: FillPropSpec(key: 'seed', label: 'Seed', kind: FillPropKind:INT, minVal: 0.0, maxVal: 999.0, step: 1.0, advanced: true));
	}
}
