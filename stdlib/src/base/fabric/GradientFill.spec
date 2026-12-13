#! Package base:fabric
#! Multi-stop SVG-compatible gradient fill supporting linear endpoints, radial focal points, conical sweeps, and spread modes.

## Multi-band gradient [FillStyle] with pre-baked 256-entry ARGB lookup table.
Class of FillStyle, FillStyleBase is GradientFill{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', [Array, Map]],
		['base', 'data', JsonNumber],
		['base', 'fabric', [Color, FillMode, FillStyle, FillStyleBase, GradientKind, GradientSpread, GradientStop]]
	];

	GradientKind is kind: GradientKind:LINEAR;
	GradientSpread is spread: GradientSpread:PAD;
	Array of GradientStop is stops: Array();
	Float is x1: 0.0;
	Float is y1: 0.5;
	Float is x2: 1.0;
	Float is y2: 0.5;
	Float is cx: 0.5;
	Float is cy: 0.5;
	Float is r: 0.5;
	Float is rx: 0.5;
	Float is ry: 0.5;
	Float is fx: 0.5;
	Float is fy: 0.5;
	Float is angleDeg: 0.0;
	Float is smooth: 1.0;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	local Array of Int is lut: Array();

	## Initializes a multi-stop [GradientFill] and pre-bakes its 256-entry color LUT.
	replace Function is init(
		GradientKind is kind: GradientKind:LINEAR,
		GradientSpread is spread: GradientSpread:PAD,
		Array of GradientStop is stops: Array(),
		Float is x1: 0.0,
		Float is y1: 0.5,
		Float is x2: 1.0,
		Float is y2: 0.5,
		Float is cx: 0.5,
		Float is cy: 0.5,
		Float is r: 0.5,
		Float is rx: -1.0,
		Float is ry: -1.0,
		Float is fx: 0.5,
		Float is fy: 0.5,
		Float is angleDeg: 0.0,
		Float is smooth: 1.0,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:kind: kind;
		:spread: spread;
		:stops: stops;
		:x1: x1;
		:y1: y1;
		:x2: x2;
		:y2: y2;
		:cx: cx;
		:cy: cy;
		:r: if({ r > 0.0001 }, { r }, { 0.0001 });
		:rx: if({ rx > 0.0001 }, { rx }, { :r });
		:ry: if({ ry > 0.0001 }, { ry }, { :r });
		:fx: fx;
		:fy: fy;
		:angleDeg: angleDeg;
		:smooth: Color:clamp01(v: smooth);
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
		bakeLut();
	}

	local Function is bakeLut(){
		lut:clear();
		local Array of GradientStop is sorted: Array();
		local Int is i: 0;
		while { i < stops:length() } {
			sorted:add(item: stops:get(index: i));
			local Int is j: sorted:length() - 1;
			while { j > 0 && sorted:get(index: j):offset < sorted:get(index: j - 1):offset } {
				local GradientStop is tmp: sorted:get(index: j - 1);
				sorted:set(index: j - 1, item: sorted:get(index: j));
				sorted:set(index: j, item: tmp);
				j: j - 1;
			}
			i: i + 1;
		}
		if { sorted:length() == 0 } then {
			sorted:add(item: GradientStop(offset: 0.0, color: Color(r: 40, g: 44, b: 56)));
			sorted:add(item: GradientStop(offset: 1.0, color: Color(r: 90, g: 150, b: 235)));
		}
		local Int is idx: 0;
		while { idx < 256 } {
			local Float is t: (idx as Float) / 255.0;
			local Color is rawCol: evalSortedStops(sorted: sorted, t: t);
			local Color is effCol: applyEffects(c: rawCol);
			lut:add(item: effCol:toArgb());
			idx: idx + 1;
		}
	}

	local Function of Color is lerpColor(Color is ca, Color is cb, Float is f){
		return Color(
			r: ((ca:red() as Float) + ((cb:red() - ca:red()) as Float) * f + 0.5) as Int,
			g: ((ca:green() as Float) + ((cb:green() - ca:green()) as Float) * f + 0.5) as Int,
			b: ((ca:blue() as Float) + ((cb:blue() - ca:blue()) as Float) * f + 0.5) as Int,
			a: ((ca:alpha() as Float) + ((cb:alpha() - ca:alpha()) as Float) * f + 0.5) as Int
		);
	}

	local Function of Color is evalSortedStops(Array of GradientStop is sorted, Float is t){
		local Int is n: sorted:length();
		local GradientStop is first: sorted:get(index: 0);
		local GradientStop is last: sorted:get(index: n - 1);
		if { kind == GradientKind:CONICAL && n >= 2 && (first:offset > 0.0001 || last:offset < 0.9999) } then {
			local Float is gap: (1.0 - last:offset) + first:offset;
			if { t < first:offset && gap > 0.00001 } then {
				local Float is f: ((1.0 - last:offset) + t) / gap;
				return lerpColor(ca: last:color, cb: first:color, f: f);
			}
			if { t > last:offset && gap > 0.00001 } then {
				local Float is f: (t - last:offset) / gap;
				return lerpColor(ca: last:color, cb: first:color, f: f);
			}
		}
		if { t <= first:offset } then { return first:color; }
		if { t >= last:offset } then { return last:color; }
		local Int is i: 0;
		while { i + 1 < n } {
			local GradientStop is a: sorted:get(index: i);
			local GradientStop is b: sorted:get(index: i + 1);
			if { t <= b:offset } then {
				local Float is span: b:offset - a:offset;
				if { span <= 0.00001 } then { return b:color; }
				local Float is f: (t - a:offset) / span;
				return lerpColor(ca: a:color, cb: b:color, f: f);
			}
			i: i + 1;
		}
		return last:color;
	}

	replace Function of FillMode is fillMode(){
		if { kind == GradientKind:RADIAL } then { return FillMode:RADIAL; }
		return FillMode:LINEAR;
	}

	replace Function of Boolean is isSolid(){ return false; }
	replace Function of Boolean is isScreenSpace(){ return false; }

	replace Function of String is cacheKey(){
		return "grad_{{kind}}_{{stops:length()}}_{{x1}}_{{y1}}_{{x2}}_{{y2}}_{{cx}}_{{cy}}_{{rx}}_{{ry}}_{{angleDeg}}";
	}

	replace Function of Color is baseColorA(){
		if { stops:length() > 0 } then { return stops:get(index: 0):color; }
		return Color(r: 40, g: 44, b: 56);
	}

	replace Function of Color is baseColorB(){
		if { stops:length() > 0 } then { return stops:get(index: stops:length() - 1):color; }
		return Color(r: 90, g: 150, b: 235);
	}

	replace Function of Float is effectBrightness(){ return brightness; }
	replace Function of Float is effectTintShiftDeg(){ return tintShiftDeg; }
	replace Function of Float is effectSaturationShift(){ return saturationShift; }
	replace Function of Float is effectSmooth(){ return smooth; }

	replace Function of Color is applyEffects(Color is c){
		return applyColorEffects(c: c, effTintDeg: tintShiftDeg, effSat: saturationShift, effBri: brightness);
	}

	local Function of Float is evalT(Float is u, Float is v){
		if { kind == GradientKind:LINEAR } then {
			local Float is dx: x2 - x1;
			local Float is dy: y2 - y1;
			local Float is lenSq: dx * dx + dy * dy;
			if { lenSq <= 0.000001 } then { return 0.0; }
			return ((u - x1) * dx + (v - y1) * dy) / lenSq;
		}
		if { kind == GradientKind:RADIAL } then {
			local Float is rad: angleDeg * 3.141592653589793 / 180.0;
			local Float is cosA: Math:cos(value: rad);
			local Float is sinA: Math:sin(value: rad);
			local Float is du: u - cx;
			local Float is dv: v - cy;
			local Float is nu: (du * cosA + dv * sinA) / rx;
			local Float is nv: (-du * sinA + dv * cosA) / ry;
			local Float is dfx0: fx - cx;
			local Float is dfy0: fy - cy;
			if { dfx0 * dfx0 + dfy0 * dfy0 <= 0.000001 } then {
				return Math:sqrt(value: nu * nu + nv * nv);
			}
			local Float is nfx: (dfx0 * cosA + dfy0 * sinA) / rx;
			local Float is nfy: (-dfx0 * sinA + dfy0 * cosA) / ry;
			local Float is pdx: nu - nfx;
			local Float is pdy: nv - nfy;
			local Float is a: pdx * pdx + pdy * pdy;
			if { a <= 0.000001 } then { return 0.0; }
			local Float is b: 2.0 * (pdx * nfx + pdy * nfy);
			local Float is c: (nfx * nfx + nfy * nfy) - 1.0;
			local Float is disc: b * b - 4.0 * a * c;
			if { disc < 0.0 } then { return 1.0; }
			local Float is s: (-b + Math:sqrt(value: disc)) / (2.0 * a);
			if { s <= 0.000001 } then { return 1.0; }
			return 1.0 / s;
		}
		local Float is ang: Math:atan2(y: v - cy, x: u - cx) - (angleDeg * 3.141592653589793 / 180.0);
		local Float is twoPi: 6.283185307179586;
		local Float is norm: ang / twoPi;
		return norm - Math:floor(value: norm);
	}

	local Function of Float is applySpread(Float is t){
		if { spread == GradientSpread:PAD } then { return Color:clamp01(v: t); }
		if { spread == GradientSpread:REPEAT } then { return t - Math:floor(value: t); }
		local Float is m: t - 2.0 * Math:floor(value: t * 0.5);
		if { m > 1.0 } then { return 2.0 - m; }
		return m;
	}

	## Fast ARGB lookup at normalized ([u], [v]).
	Function of Int is sampleArgbAt(Float is u, Float is v){
		local Float is t: applySpread(t: evalT(u: u, v: v));
		local Float is q: quantizeSmooth(t: t, smooth: smooth);
		local Int is idx: (q * 255.0 + 0.5) as Int;
		if { idx < 0 } then { idx: 0; }
		if { idx > 255 } then { idx: 255; }
		return lut:get(index: idx);
	}

	replace Function of Color is sampleAt(Float is u, Float is v){
		local Int is argb: sampleArgbAt(u: u, v: v);
		return Color(
			r: (argb >> 16) & 255,
			g: (argb >> 8) & 255,
			b: argb & 255,
			a: (argb >> 24) & 255
		);
	}

	replace Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h){
		local Float is u: if({ w > 1 }, { (lx as Float) / ((w - 1) as Float) }, { 0.5 });
		local Float is v: if({ h > 1 }, { (ly as Float) / ((h - 1) as Float) }, { 0.5 });
		return sampleAt(u: u, v: v);
	}

	replace Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift){
		return GradientFill(
			kind: kind, spread: spread, stops: stops,
			x1: x1, y1: y1, x2: x2, y2: y2,
			cx: cx, cy: cy, r: r, rx: rx, ry: ry, fx: fx, fy: fy,
			angleDeg: angleDeg, smooth: smooth,
			brightness: brightness, tintShiftDeg: tintShiftDeg, saturationShift: saturationShift
		) as FillStyle;
	}

	replace Function of Map of Any is toJsonMap(){
		local Map of Any is m: Map();
		m:set(key: 'mode', value: 'gradient');
		local Array of Any is sArr: Array();
		stops:each(action: local Function(GradientStop is st){
			local Map of Any is sm: Map();
			sm:set(key: 'offset', value: JsonNumber(rawText: "{{st:offset}}", isFloating: true));
			sm:set(key: 'color', value: colorToJsonMap(c: st:color));
			sArr:add(item: sm);
		});
		m:set(key: 'stops', value: sArr);
		return m;
	}

	replace Function is renderRows(
		Int is pixelsPtr, Int is strideW,
		Int is x, Int is y, Int is w, Int is h,
		Int is yStart, Int is yEnd,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is r
	){
		renderRowsSampled(
			style: : as FillStyle,
			pixelsPtr: pixelsPtr, strideW: strideW, x: x, y: y, w: w, h: h,
			yStart: yStart, yEnd: yEnd, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r
		);
	}
}
