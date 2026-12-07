#! Package theofractal:model:fractals
#! Koch Snowflake fractal implementation using exact KIFS signed-distance interior & edge shading.

Class of Fractal is SnowflakeFractal{
	replace [String] is namespace: ['theofractal', 'model', 'fractals'];

	merge [[String]] is using: [
		['theofractal', 'model', [Fractal, FractalViewport, SampleGrid]],
		['theofractal', 'util', [FractalStrings, as GridRasterizer()]],
		['base', 'math', [as Math(), Vector]],
		['base', 'sys', [Parallel, Process]]
	];

	replace Function of String is name(){ FractalStrings:OPT_SNOWFLAKE }

	replace Function of Boolean is isYUp(){ true }

	replace Function of FractalViewport is defaultViewport(){
		FractalViewport(centerX: 0.0, centerY: 0.0, baseSpan: 2.4, zoom: 1.0)
	}

	local Function of Float is evaluateSnowflake(Float is wx, Float is wy, Int is folds){
		local Float is halfSqrt3: 0.86602540378;
		local Float is sqrt3: 1.73205080757;

		local Float is x: if({ wx < 0.0 }, { -wx }, { wx });
		local Float is y: wy;

		# Fold into the bottom-edge 60-degree sector (outward normal = -Y)
		local Float is fold: 0.5 * x + halfSqrt3 * y;
		if { fold > 0.0 } then {
			x: x - fold;
			y: y - sqrt3 * fold;
			if { x < 0.0 } then { x: -x; }
		}

		# Map bottom edge [-halfSqrt3, +halfSqrt3] at y = -0.5 to [-1, 1] at py = 0 (py > 0 is outside)
		local Float is px: x / halfSqrt3;
		local Float is py: (-0.5 - y) / halfSqrt3;

		local Float is scale: 1.0;
		local Int is k: 0;
		while { k < folds } {
			if { px < 0.0 } then { px: -px; }
			local Float is dx: px - 0.33333333333;
			local Float is dot: -halfSqrt3 * dx + 0.5 * py;
			if { dot > 0.0 } then {
				px: px - 2.0 * dot * (-halfSqrt3);
				py: py - 2.0 * dot * 0.5;
			}
			px: 3.0 * (px - 0.66666666667);
			py: 3.0 * py;
			scale: scale * 3.0;
			k: k + 1;
		}

		local Float is cx: px;
		if { cx < -1.0 } then { cx: -1.0; }
		if { cx > 1.0 } then { cx: 1.0; }
		local Float is ex: px - cx;
		local Float is dist: sqrt(value: ex * ex + py * py) / scale;

		if { py > 0.0 } then {
			return -1.0;
		}

		# Signed distance from the Koch boundary: 0.0 at rim, increasing toward the core
		return dist;
	}

	replace Function of [Float] is sampleGrid(FractalViewport is viewport, Int is w, Int is h){
		local SampleGrid is sg: sampleGridChannels(viewport: viewport, w: w, h: h);
		local [Float] is grid: [];
		local Int is n: sg:length();
		local Int is i: 0;
		while { i < n } {
			if { sg:coverage:get(index: i) <= 0.0 } then {
				grid:push(item: -1.0);
			} else {
				grid:push(item: clamp01(val: 0.18 + 0.82 * sg:edgeGlow:get(index: i)));
			}
			i: i + 1;
		}
		return grid;
	}

	replace Function of SampleGrid is sampleGridChannels(FractalViewport is viewport, Int is w, Int is h){
		if { w <= 0 || h <= 0 } then { return SampleGrid(); }

		local Float is spanY: viewport:spanY();
		local Float is spanX: spanY * (toFloat(value: w) / toFloat(value: h));
		local Float is pixelSpan: spanX / toFloat(value: w);
		local Float is xMin: viewport:centerX - spanX * 0.5;
		local Float is yMax: viewport:centerY + spanY * 0.5;
		local Int is folds: 7;
		if { viewport:zoom > 1.0 } then {
			folds: 7 + toInt(value: ceil(value: log(value: viewport:zoom) / 1.09861228867));
		}
		if { folds > 28 } then { folds: 28; }
		lastIterations: folds;

		local Int is total: w * h;
		local Vector is outBuf: Vector(length: total, initial: -1.0);
		local Int is nThreads: Process():threadCount();
		if { nThreads > h } then { nThreads: h; }
		if { nThreads < 1 } then { nThreads: 1; }
		lastThreadCount: if({ nThreads == 1 || total < 1024 }, { 1 }, { nThreads });

		if { nThreads == 1 || total < 1024 } then {
			local Int is py: 0;
			while { py < h } {
				local Float is wy: yMax - ((toFloat(value: py) + 0.5) / toFloat(value: h)) * spanY;
				local Int is rowOff: py * w;
				local Int is px: 0;
				while { px < w } {
					local Float is wx: xMin + ((toFloat(value: px) + 0.5) / toFloat(value: w)) * spanX;
					outBuf:set(index: rowOff + px, value: evaluateSnowflake(wx: wx, wy: wy, folds: folds));
					px: px + 1;
				}
				py: py + 1;
			}
		} else {
			Parallel():runScoped(
				threads: nThreads,
				iterations: h,
				worker: local Function of Int(Int is tid, Int is cnt){
					local Int is py: tid;
					while { py < h } {
						local Float is wy: yMax - ((toFloat(value: py) + 0.5) / toFloat(value: h)) * spanY;
						local Int is rowOff: py * w;
						local Int is px: 0;
						while { px < w } {
							local Float is wx: xMin + ((toFloat(value: px) + 0.5) / toFloat(value: w)) * spanX;
							outBuf:set(index: rowOff + px, value: evaluateSnowflake(wx: wx, wy: wy, folds: folds));
							px: px + 1;
						}
						py: py + nThreads;
					}
					return 0;
				}
			);
		}

		local [Float] is pal: [];
		local [Float] is cov: [];
		local [Float] is glow: [];
		local Int is k: 0;
		while { k < total } {
			local Float is dist: outBuf:get(index: k);
			if { dist < 0.0 } then {
				pal:push(item: -1.0);
				cov:push(item: 0.0);
				glow:push(item: 0.0);
			} else {
				local Float is edgeCov: if({ pixelSpan > 0.0 }, { clamp01(val: dist / pixelSpan + 0.35) }, { 1.0 });
				local Float is depthT: clamp01(val: 1.0 - exp(value: -dist * 2.4));
				local Float is rimGlow: exp(value: -dist * 3.4);
				pal:push(item: depthT);
				cov:push(item: edgeCov);
				glow:push(item: rimGlow);
			}
			k: k + 1;
		}
		outBuf:destroy();
		return SampleGrid(paletteT: pal, coverage: cov, edgeGlow: glow);
	}
}
