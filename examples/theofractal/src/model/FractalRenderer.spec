#! Package theofractal:model
#! Samples any [Fractal] implementation into a [SampleGrid] with optional coverage-weighted 2x2 SSAA.

Class is FractalRenderer{
	replace [String] is namespace: ['theofractal', 'model'];

	merge [[String]] is using: [
		['theofractal', 'model', [Fractal, FractalViewport, SampleGrid]]
	];

	## Samples [fractal] into a `w * h` [SampleGrid] for [viewport], with coverage-weighted 2x2 SSAA.
	Function of SampleGrid is sampleFractal(
		Fractal is fractal,
		FractalViewport is viewport,
		Int is w,
		Int is h,
		Boolean is antialiasing: false,
		Function of Int(Int, Int, Function(Int, Int)) is rowRunner: local Function of Int(Int is rows, Int is total, Function(Int, Int) is worker){
			worker(0, 1);
			return 1;
		}
	){
		if { w <= 0 || h <= 0 } then { return SampleGrid(); }
		fractal:rowRunner: rowRunner;
		if { !antialiasing } then {
			return fractal:sampleGridChannels(viewport: viewport, w: w, h: h);
		}

		local Int is sw: w * 2;
		local Int is sh: h * 2;
		local SampleGrid is sub: fractal:sampleGridChannels(viewport: viewport, w: sw, h: sh);
		local [Float] is pal: [];
		local [Float] is cov: [];
		local [Float] is glow: [];
		local Int is py: 0;
		while { py < h } {
			local Int is row0: (py * 2) * sw;
			local Int is row1: (py * 2 + 1) * sw;
			local Int is px: 0;
			while { px < w } {
				local Int is sx: px * 2;
				local Int is i00: row0 + sx;
				local Int is i10: row0 + sx + 1;
				local Int is i01: row1 + sx;
				local Int is i11: row1 + sx + 1;

				local Float is c00: sub:coverage:get(index: i00);
				local Float is c10: sub:coverage:get(index: i10);
				local Float is c01: sub:coverage:get(index: i01);
				local Float is c11: sub:coverage:get(index: i11);
				local Float is cSum: c00 + c10 + c01 + c11;

				if { cSum <= 0.0 } then {
					pal:push(item: -1.0);
					cov:push(item: 0.0);
					glow:push(item: 0.0);
				} else {
					local Float is p00: if({ c00 > 0.0 }, { sub:paletteT:get(index: i00) }, { 0.0 });
					local Float is p10: if({ c10 > 0.0 }, { sub:paletteT:get(index: i10) }, { 0.0 });
					local Float is p01: if({ c01 > 0.0 }, { sub:paletteT:get(index: i01) }, { 0.0 });
					local Float is p11: if({ c11 > 0.0 }, { sub:paletteT:get(index: i11) }, { 0.0 });
					local Float is g00: if({ c00 > 0.0 }, { sub:edgeGlow:get(index: i00) }, { 0.0 });
					local Float is g10: if({ c10 > 0.0 }, { sub:edgeGlow:get(index: i10) }, { 0.0 });
					local Float is g01: if({ c01 > 0.0 }, { sub:edgeGlow:get(index: i01) }, { 0.0 });
					local Float is g11: if({ c11 > 0.0 }, { sub:edgeGlow:get(index: i11) }, { 0.0 });

					pal:push(item: (p00 * c00 + p10 * c10 + p01 * c01 + p11 * c11) / cSum);
					cov:push(item: cSum * 0.25);
					glow:push(item: (g00 * c00 + g10 * c10 + g01 * c01 + g11 * c11) / cSum);
				}
				px++;
			}
			py++;
		}
		return SampleGrid(paletteT: pal, coverage: cov, edgeGlow: glow);
	}
}
