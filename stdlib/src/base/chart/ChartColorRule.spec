#! Package base:chart
#! Reusable value-based color rule blending a neutral base color with threshold tints.

## Resolves a mark color from a semantic [baseColor] and optional [ChartThreshold] overrides.
Class is ChartColorRule{
	replace [String] is namespace: ['base', 'chart'];

	merge [[String]] is using: [
		['base', 'chart', [ChartColor, ChartThreshold, ChartViewport]],
		['base', 'fabric', Color],
		['base', 'struct', Array],
		['base', 'suit', Theme]
	];

	ChartColor is baseColor: ChartColor:MUTED;
	Array of ChartThreshold is thresholds: Array();

	## Initializes a [ChartColorRule] with semantic [baseColor] and ordered [thresholds].
	replace Function is init(
		ChartColor is baseColor: ChartColor:MUTED,
		Array of ChartThreshold is thresholds: Array()
	){
		:baseColor: baseColor;
		:thresholds: thresholds;
	}

	local held Function of Color is blendColors(Color is a, Color is b, Float is t){
		local Float is k: t;
		if { k < 0.0 } then { k: 0.0; }
		if { k > 1.0 } then { k: 1.0; }
		local Float is inv: 1.0 - k;
		local Int is r: Color:clampByte(v: ((a:red() as Float) * inv + (b:red() as Float) * k + 0.5) as Int);
		local Int is g: Color:clampByte(v: ((a:green() as Float) * inv + (b:green() as Float) * k + 0.5) as Int);
		local Int is bl: Color:clampByte(v: ((a:blue() as Float) * inv + (b:blue() as Float) * k + 0.5) as Int);
		return Color(r: r, g: g, b: bl, a: 255);
	}

	## Resolves the color for [value] against [theme], applying the highest matching threshold tint.
	Function of Color is resolve(Float is value, Theme is theme){
		local Color is base: ChartViewport:resolveColor(theme: theme, color: baseColor);
		local Int is bestIdx: -1;
		local Float is bestVal: 0.0;
		times thresholds:length() { (Int is i)
			local ChartThreshold is th: thresholds:get(index: i);
			if { value >= th:value && (bestIdx < 0 || th:value >= bestVal) } then {
				bestIdx: i;
				bestVal: th:value;
			}
		}
		if { bestIdx < 0 } then { return base; }
		local ChartThreshold is hit: thresholds:get(index: bestIdx);
		local Color is tint: ChartViewport:resolveColor(theme: theme, color: hit:color);
		return ChartColorRule:blendColors(a: base, b: tint, t: hit:blend);
	}
}
