#! Package base:chart
#! Plot-area geometry, color resolution, and coordinate mapping for [IChartLayer] renderers.

## Immutable viewport describing pixel plot bounds, value range, and theme color lookup.
Class is ChartViewport{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', ChartColor],
		['base', 'fabric', Color],
		['base', 'suit', Theme]
	];

	Int is originX: 0;
	Int is originY: 0;
	Int is widthPx: 0;
	Int is heightPx: 0;
	Float is scaleFactor: 1.0;
	Int is plotX: 0;
	Int is plotY: 0;
	Int is plotW: 0;
	Int is plotH: 0;
	Float is minY: 0.0;
	Float is maxY: 100.0;
	Float is shiftPhase: 0.0;
	Boolean is slidingX: false;

	local held Function of Color is boostTintForContrast(Color is tint, Color is surface){
		local Int is r: tint:red();
		local Int is g: tint:green();
		local Int is b: tint:blue();
		local Int is maxC: r;
		if { g > maxC } then { maxC: g; }
		if { b > maxC } then { maxC: b; }
		local Int is minC: r;
		if { g < minC } then { minC: g; }
		if { b < minC } then { minC: b; }
		local Int is mid: (maxC + minC) / 2;
		if { surface:luminance() < 0.5 } then {
			# Dark surface: preserve hue while lifting muted background tints to crisp foreground brightness.
			r: Color:clampByte(v: (r - mid) * 2 + 165);
			g: Color:clampByte(v: (g - mid) * 2 + 165);
			b: Color:clampByte(v: (b - mid) * 2 + 165);
		} else {
			# Light surface: deepen pastel background tints for strong contrast.
			r: Color:clampByte(v: (r - mid) * 2 + 95);
			g: Color:clampByte(v: (g - mid) * 2 + 95);
			b: Color:clampByte(v: (b - mid) * 2 + 95);
		}
		return Color(r: r, g: g, b: b, a: 255);
	}

	## Resolves semantic [color] against [theme] with foreground-readable contrast for tints.
	held Function of Color is resolveColor(Theme is theme, ChartColor is color){
		local Color is surf: theme:surface:background:fill:baseColorA();
		return match(on: color, when: [
			ChartColor:POSITIVE:   { ChartViewport:boostTintForContrast(tint: theme:tints:positive:baseColorA(), surface: surf) },
			ChartColor:NEGATIVE:   { ChartViewport:boostTintForContrast(tint: theme:tints:negative:baseColorA(), surface: surf) },
			ChartColor:NEUTRAL:    { ChartViewport:boostTintForContrast(tint: theme:tints:neutral:baseColorA(), surface: surf) },
			ChartColor:ALERT:      { ChartViewport:boostTintForContrast(tint: theme:tints:alert:baseColorA(), surface: surf) },
			ChartColor:HINT:       { ChartViewport:boostTintForContrast(tint: theme:tints:hint:baseColorA(), surface: surf) },
			ChartColor:PASSIVE:    { ChartViewport:boostTintForContrast(tint: theme:tints:passive:baseColorA(), surface: surf) },
			ChartColor:ACCENT:     { theme:accent:background:fill:baseColorA() },
			ChartColor:FOREGROUND: { theme:foreground:background:fill:baseColorA() },
			ChartColor:MUTED:      { theme:foreground:edge:color }
		]);
	}

	## Returns the cycling default palette entry for series/bar index [idx].
	held Function of ChartColor is paletteAt(Int is idx){
		local [ChartColor] is pal: [
			ChartColor:PASSIVE,
			ChartColor:POSITIVE,
			ChartColor:NEUTRAL,
			ChartColor:ALERT,
			ChartColor:HINT,
			ChartColor:NEGATIVE
		];
		local Int is safeIdx: if({ idx < 0 }, { 0 }, { idx });
		return pal:get(index: safeIdx % pal:length(), default: ChartColor:PASSIVE);
	}

	## Returns the horizontal pixel coordinate for sample [index] out of [total].
	Function of Float is xForIndex(Int is index, Int is total){
		if { total <= 1 || plotW <= 0 } then { return (plotX + plotW) as Float; }
		if { slidingX && total >= 3 } then {
			local Float is stepS: (plotW as Float) / ((total - 2) as Float);
			return (plotX as Float) + ((index as Float) + shiftPhase - 1.0) * stepS;
		}
		local Float is step: (plotW as Float) / ((total - 1) as Float);
		return (plotX as Float) + (index as Float) * step;
	}

	## Returns the nearest sample index for horizontal pixel [x] relative to the plot origin.
	Function of Int is indexForX(Int is x, Int is total){
		if { total <= 1 || plotW <= 0 } then { return 0; }
		local Float is t: ((x - plotX) as Float) / (plotW as Float);
		if { t < 0.0 } then { t: 0.0; }
		if { t > 1.0 } then { t: 1.0; }
		local Int is idx: (t * ((total - 1) as Float) + 0.5) as Int;
		if { idx < 0 } then { return 0; }
		if { idx >= total } then { return total - 1; }
		return idx;
	}

	## Returns the vertical pixel coordinate for data [value], clamped to the plot bounds.
	Function of Float is yForValue(Float is value){
		local Float is span: maxY - minY;
		if { span <= 0.0 || plotH <= 0 } then { return (plotY + plotH) as Float; }
		local Float is norm: (value - minY) / span;
		if { norm < 0.0 } then { norm: 0.0; }
		if { norm > 1.0 } then { norm: 1.0; }
		return ((plotY + plotH) as Float) - norm * (plotH as Float);
	}
}
