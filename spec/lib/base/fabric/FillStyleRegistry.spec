#! Package base:fabric
#! Registry mapping fill mode keys to [FillStyleProvider] factories for extensible fill creation and JSON loading.

Class is FillStyleRegistry{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', FillStyle],
		['base', 'fabric', FillStyleParams],
		['base', 'fabric', FillStyleProvider],
		['base', 'fabric', SolidFill],
		['base', 'fabric', LinearFill],
		['base', 'fabric', RadialFill],
		['base', 'fabric', GrainFill],
		['base', 'fabric', VoronoiFill],
		['base', 'fabric', CloudsFill],
		['base', 'fabric', NoiseFill],
		['base', 'fabric', PerlinFill]
	];

	held Array of FillStyleProvider is providers: Array();

	## Registers the built-in fill providers once on first use.
	Function is ensureDefaults(){
		local Array of FillStyleProvider is list: FillStyleRegistry:providers;
		if({ list:length() > 0 }, { return; });
		list:add(item: FillStyleProvider(
			key: 'solid',
			label: 'Solid',
			creator: local Function of FillStyle(FillStyleParams is p){
				return SolidFill(colorA: p:colorA, brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift);
			}
		));
		list:add(item: FillStyleProvider(
			key: 'linear',
			label: 'Linear',
			creator: local Function of FillStyle(FillStyleParams is p){
				return LinearFill(
					bounds: p:bounds, colorA: p:colorA, colorB: p:colorB,
					centerX: p:centerX, centerY: p:centerY, angleDeg: p:angleDeg,
					blendWidth: p:blendWidth, reflected: p:reflected, smooth: p:smooth,
					brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift
				);
			}
		));
		list:add(item: FillStyleProvider(
			key: 'radial',
			label: 'Radial',
			creator: local Function of FillStyle(FillStyleParams is p){
				return RadialFill(
					bounds: p:bounds, colorA: p:colorA, colorB: p:colorB,
					centerX: p:centerX, centerY: p:centerY,
					blendWidth: p:blendWidth, reflected: p:reflected, smooth: p:smooth,
					brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift
				);
			}
		));
		list:add(item: FillStyleProvider(
			key: 'grain',
			label: 'Grain',
			creator: local Function of FillStyle(FillStyleParams is p){
				return GrainFill(
					colorA: p:colorA, colorB: p:colorB,
					grainWidth: p:centerX, grainHeight: p:centerY, angleDeg: p:angleDeg,
					colorVariation: p:blendWidth, edgeSoftness: p:smooth,
					brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift
				);
			}
		));
		list:add(item: FillStyleProvider(
			key: 'voronoi',
			label: 'Voronoi',
			creator: local Function of FillStyle(FillStyleParams is p){
				return VoronoiFill(
					colorA: p:colorA, colorB: p:colorB,
					cellWidth: p:centerX, cellHeight: p:centerY, angleDeg: p:angleDeg,
					colorVariation: p:blendWidth, borderBlend: p:smooth,
					brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift
				);
			}
		));
		list:add(item: FillStyleProvider(
			key: 'clouds',
			label: 'Clouds',
			creator: local Function of FillStyle(FillStyleParams is p){
				return CloudsFill(
					colorA: p:colorA, colorB: p:colorB,
					cloudWidth: p:centerX, cloudHeight: p:centerY, angleDeg: p:angleDeg,
					contrast: p:blendWidth, smoothness: p:smooth,
					brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift
				);
			}
		));
		list:add(item: FillStyleProvider(
			key: 'noise',
			label: 'Noise',
			creator: local Function of FillStyle(FillStyleParams is p){
				return NoiseFill(
					colorA: p:colorA, colorB: p:colorB,
					tileWidth: p:centerX, tileHeight: p:centerY, angleDeg: p:angleDeg,
					colorVariation: p:blendWidth, smoothness: p:smooth,
					brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift
				);
			}
		));
		list:add(item: FillStyleProvider(
			key: 'perlin',
			label: 'Perlin',
			creator: local Function of FillStyle(FillStyleParams is p){
				return PerlinFill(
					colorA: p:colorA, colorB: p:colorB,
					scaleX: p:centerX, scaleY: p:centerY, angleDeg: p:angleDeg,
					contrast: p:blendWidth, smoothness: p:smooth,
					brightness: p:brightness, tintShiftDeg: p:tintShiftDeg, saturationShift: p:saturationShift
				);
			}
		));
	}

	## Registers or replaces a [FillStyleProvider] by its [key].
	Function is register(FillStyleProvider is provider){
		:ensureDefaults();
		local Array of FillStyleProvider is list: FillStyleRegistry:providers;
		local Int is i: 0;
		while({ i < list:length() }, {
			if({ list:get(index: i):key == provider:key }, {
				list:set(index: i, item: provider);
				return;
			});
			i: i + 1;
		});
		list:add(item: provider);
	}

	## Returns all registered [FillStyleProvider] entries.
	Function of Array of FillStyleProvider is allProviders(){
		:ensureDefaults();
		return FillStyleRegistry:providers;
	}

	## Looks up a provider by [key], falling back to the first registered provider (`solid`).
	Function of FillStyleProvider is findByKey(String is key){
		:ensureDefaults();
		local Array of FillStyleProvider is list: FillStyleRegistry:providers;
		local Int is i: 0;
		while({ i < list:length() }, {
			local FillStyleProvider is p: list:get(index: i);
			if({ p:key == key }, { return p; });
			i: i + 1;
		});
		return list:get(index: 0);
	}

	## Creates a [FillStyle] by [key] and [params].
	Function of FillStyle is create(String is key, FillStyleParams is params){
		local FillStyleProvider is p: :findByKey(key: key);
		return p:create(params: params);
	}
}
