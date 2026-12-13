#! Package base:fabric
#! ARGB8888 color value and manipulation library (lighten, darken, mix, tint, hue rotation, alpha).

Class is Color{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', [Conditional, Loops]],
		['base', 'math', as Math()]
	];

	Int is argb: -16777216;

	## Initializes a new [Color] instance with [r], [g], [b], [a].
	replace Function is init(Int is r: 0, Int is g: 0, Int is b: 0, Int is a: 255){
		local Int is ca: Color:clampByte(v: a);
		local Int is cr: Color:clampByte(v: r);
		local Int is cg: Color:clampByte(v: g);
		local Int is cb: Color:clampByte(v: b);
		argb: (ca << 24) | (cr << 16) | (cg << 8) | cb;
	}

	## Computes/returns clamp byte (`Int`) from [v].
	held Function of Int is clampByte(Int is v){
		return Math:clamp(val: v, minVal: 0, maxVal: 255);
	}

	## Computes/returns clamp01 (`Float`) from [v].
	held Function of Float is clamp01(Float is v){
		return Math:clamp01(val: v);
	}

	## Computes/returns from argb (`Color`) from [argb].
	held Function of Color is fromArgb(Int is argb){
		local Color is c: ();
		c:argb: argb;
		return c;
	}

	## Computes/returns rgba (`Color`) from [r], [g], [b], [a].
	held Function of Color is rgba(Int is r, Int is g, Int is b, Float is a: 1.0){
		local Int is ab: ((Color:clamp01(v: a) * 255.0) + 0.5) as Int;
		return Color(r: r, g: g, b: b, a: ab);
	}

	## Computes/returns alpha (`Int`).
	Function of Int is alpha(){ return (argb >> 24) & 255; }
	## Computes/returns red (`Int`).
	Function of Int is red(){ return (argb >> 16) & 255; }
	## Computes/returns green (`Int`).
	Function of Int is green(){ return (argb >> 8) & 255; }
	## Computes/returns blue (`Int`).
	Function of Int is blue(){ return argb & 255; }
	## Computes/returns to argb (`Int`).
	Function of Int is toArgb(){ return argb; }

	## Computes/returns alpha f (`Float`).
	Function of Float is alphaF(){
		return (:alpha() as Float) / 255.0;
	}

	## Computes/returns with alpha byte (`Color`) from [a].
	Function of Color is withAlphaByte(Int is a){
		local Int is ca: Color:clampByte(v: a);
		return Color:fromArgb(argb: (ca << 24) | (argb & 16777215));
	}

	## Computes/returns with alpha (`Color`) from [a].
	Function of Color is withAlpha(Float is a){
		local Int is ab: ((Color:clamp01(v: a) * 255.0) + 0.5) as Int;
		return withAlphaByte(a: ab);
	}

	## Computes/returns luminance (`Float`).
	Function of Float is luminance(){
		local Float is r: (:red() as Float) / 255.0;
		local Float is g: (:green() as Float) / 255.0;
		local Float is b: (:blue() as Float) / 255.0;
		return 0.2126 * r + 0.7152 * g + 0.0722 * b;
	}

	## Returns `true` when is light.
	Function of Boolean is isLight(){
		return luminance() >= 0.5;
	}

	## Computes/returns mix (`Color`) from [other], [t].
	Function of Color is mix(Color is other, Float is t){
		local Float is k: Color:clamp01(v: t);
		local Float is inv: 1.0 - k;
		local Int is r: (((:red() as Float) * inv + (other:red() as Float) * k) + 0.5) as Int;
		local Int is g: (((:green() as Float) * inv + (other:green() as Float) * k) + 0.5) as Int;
		local Int is b: (((:blue() as Float) * inv + (other:blue() as Float) * k) + 0.5) as Int;
		local Int is a: (((:alpha() as Float) * inv + (other:alpha() as Float) * k) + 0.5) as Int;
		return Color(r: r, g: g, b: b, a: a);
	}

	## Computes/returns tint (`Color`) from [target], [amount].
	Function of Color is tint(Color is target, Float is amount){
		local Color is blended: mix(other: target, t: amount);
		return blended:withAlphaByte(a: alpha());
	}

	## Computes/returns lighten (`Color`) from [amount].
	Function of Color is lighten(Float is amount){
		return tint(target: Color(r: 255, g: 255, b: 255, a: alpha()), amount: amount);
	}

	## Computes/returns darken (`Color`) from [amount].
	Function of Color is darken(Float is amount){
		return tint(target: Color(r: 0, g: 0, b: 0, a: alpha()), amount: amount);
	}

	## Computes/returns rotate hue (`Color`) from [degrees].
	Function of Color is rotateHue(Float is degrees){
		local Float is r: (:red() as Float) / 255.0;
		local Float is g: (:green() as Float) / 255.0;
		local Float is b: (:blue() as Float) / 255.0;
		local Float is maxC: Math:max(a: r, b: Math:max(a: g, b: b));
		local Float is minC: Math:min(a: r, b: Math:min(a: g, b: b));
		local Float is l: (maxC + minC) * 0.5;
		local Float is d: maxC - minC;
		if { d <= 0.00001 } then {
			return Color:fromArgb(argb: argb);
		}
		local Float is s: if({ l > 0.5 }, { d / (2.0 - maxC - minC) }, { d / (maxC + minC) });
		local Float is h: (hueDeg() / 360.0) + (degrees / 360.0);
		while { h < 0.0 } { h: h + 1.0; }
		while { h >= 1.0 } { h: h - 1.0; }

		local Float is q: if({ l < 0.5 }, { l * (1.0 + s) }, { l + s - l * s });
		local Float is p: 2.0 * l - q;
		local Int is nr: ((Color:hslChan(p: p, q: q, tRaw: h + (1.0 / 3.0)) * 255.0) + 0.5) as Int;
		local Int is ng: ((Color:hslChan(p: p, q: q, tRaw: h) * 255.0) + 0.5) as Int;
		local Int is nb: ((Color:hslChan(p: p, q: q, tRaw: h - (1.0 / 3.0)) * 255.0) + 0.5) as Int;
		return Color(r: nr, g: ng, b: nb, a: alpha());
	}

	## Computes/returns saturate (`Color`) from [amount].
	Function of Color is saturate(Float is amount){
		local Int is avg: (red() + green() + blue()) / 3;
		if { amount < 0.0 } then {
			local Float is k: Color:clamp01(v: 0.0 - amount);
			local Int is r: Color:clampByte(v: red() + ((((avg - red()) as Float) * k) + 0.5) as Int);
			local Int is g: Color:clampByte(v: green() + ((((avg - green()) as Float) * k) + 0.5) as Int);
			local Int is b: Color:clampByte(v: blue() + ((((avg - blue()) as Float) * k) + 0.5) as Int);
			return Color(r: r, g: g, b: b, a: alpha());
		}
		local Float is k: Color:clamp01(v: amount) * 2.0;
		local Int is r: Color:clampByte(v: red() + ((((red() - avg) as Float) * k) + 0.5) as Int);
		local Int is g: Color:clampByte(v: green() + ((((green() - avg) as Float) * k) + 0.5) as Int);
		local Int is b: Color:clampByte(v: blue() + ((((blue() - avg) as Float) * k) + 0.5) as Int);
		return Color(r: r, g: g, b: b, a: alpha());
	}

	## Computes/returns hsl chan (`Float`) from [p], [q], [tRaw].
	held Function of Float is hslChan(Float is p, Float is q, Float is tRaw){
		local Float is t: tRaw;
		Conditional:if(check: { t < 0.0 }, then: { t: t + 1.0; });
		Conditional:if(check: { t > 1.0 }, then: { t: t - 1.0; });
		Conditional:if(check: { t < (1.0 / 6.0) }, then: { return p + (q - p) * 6.0 * t; });
		Conditional:if(check: { t < 0.5 }, then: { return q; });
		Conditional:if(check: { t < (2.0 / 3.0) }, then: { return p + (q - p) * ((2.0 / 3.0) - t) * 6.0; });
		return p;
	}

	## Computes/returns from hsl (`Color`) from [hDeg], [s], [l], [a].
	held Function of Color is fromHsl(Float is hDeg, Float is s, Float is l, Int is a: 255){
		local Float is hh: hDeg / 360.0;
		Loops:while(check: { hh < 0.0 }, body: { hh: hh + 1.0; });
		Loops:while(check: { hh >= 1.0 }, body: { hh: hh - 1.0; });
		local Float is cs: Color:clamp01(v: s);
		local Float is cl: Color:clamp01(v: l);
		Conditional:if(check: { cs <= 0.00001 }, then: {
			local Int is gv: ((cl * 255.0) + 0.5) as Int;
			return Color(r: gv, g: gv, b: gv, a: a);
		});
		local Float is q: Conditional:if(check: { cl < 0.5 }, then: { cl * (1.0 + cs) }, else: { cl + cs - cl * cs });
		local Float is p: 2.0 * cl - q;
		local Int is nr: ((Color:hslChan(p: p, q: q, tRaw: hh + (1.0 / 3.0)) * 255.0) + 0.5) as Int;
		local Int is ng: ((Color:hslChan(p: p, q: q, tRaw: hh) * 255.0) + 0.5) as Int;
		local Int is nb: ((Color:hslChan(p: p, q: q, tRaw: hh - (1.0 / 3.0)) * 255.0) + 0.5) as Int;
		return Color(r: nr, g: ng, b: nb, a: a);
	}

	## Computes/returns hue deg (`Float`).
	Function of Float is hueDeg(){
		local Float is r: (:red() as Float) / 255.0;
		local Float is g: (:green() as Float) / 255.0;
		local Float is b: (:blue() as Float) / 255.0;
		local Float is maxC: Math:max(a: r, b: Math:max(a: g, b: b));
		local Float is minC: Math:min(a: r, b: Math:min(a: g, b: b));
		local Float is d: maxC - minC;
		if { d <= 0.00001 } then { return 0.0; }
		local Float is h: match(when: [
			{ maxC == r }: { ((g - b) / d) + if({ g < b }, { 6.0 }, { 0.0 }) },
			{ maxC == g }: { ((b - r) / d) + 2.0 },
			else:          { ((r - g) / d) + 4.0 }
		]);
		return h * 60.0;
	}

	## Computes/returns saturation (`Float`).
	Function of Float is saturation(){
		local Float is r: (:red() as Float) / 255.0;
		local Float is g: (:green() as Float) / 255.0;
		local Float is b: (:blue() as Float) / 255.0;
		local Float is maxC: Math:max(a: r, b: Math:max(a: g, b: b));
		local Float is minC: Math:min(a: r, b: Math:min(a: g, b: b));
		local Float is d: maxC - minC;
		if { d <= 0.00001 } then { return 0.0; }
		local Float is l: (maxC + minC) * 0.5;
		return if({ l > 0.5 }, { d / (2.0 - maxC - minC) }, { d / (maxC + minC) });
	}

	## Computes/returns lightness (`Float`).
	Function of Float is lightness(){
		local Float is r: (:red() as Float) / 255.0;
		local Float is g: (:green() as Float) / 255.0;
		local Float is b: (:blue() as Float) / 255.0;
		local Float is maxC: Math:max(a: r, b: Math:max(a: g, b: b));
		local Float is minC: Math:min(a: r, b: Math:min(a: g, b: b));
		return (maxC + minC) * 0.5;
	}

	local Function of String is byteHex(Int is v){
		local String is digits: '0123456789ABCDEF';
		local Int is hi: (v >> 4) & 15;
		local Int is lo: v & 15;
		return digits:substring(start: hi, end: hi + 1) . digits:substring(start: lo, end: lo + 1);
	}

	## Computes/returns to hex (`String`).
	Function of String is toHex(){
		return "#{{byteHex(v: red())}}{{byteHex(v: green())}}{{byteHex(v: blue())}}";
	}

	## Computes/returns to hex alpha (`String`).
	Function of String is toHexAlpha(){
		return toHex() . byteHex(v: alpha());
	}

	## Computes/returns hex val (`Int`) from [b].
	held Function of Int is hexVal(Int is b){
		Conditional:if(check: { b >= 48 && b <= 57 }, then: { return b - 48; });
		Conditional:if(check: { b >= 65 && b <= 70 }, then: { return 10 + (b - 65); });
		Conditional:if(check: { b >= 97 && b <= 102 }, then: { return 10 + (b - 97); });
		return -1;
	}

	## Computes/returns a byte (`Int`) from two hex chars in [s] at [idx], or -1 if invalid.
	held Function of Int is hexByteAt(String is s, Int is idx){
		local Int is hi: Color:hexVal(b: s:byteAt(index: idx));
		local Int is lo: Color:hexVal(b: s:byteAt(index: idx + 1));
		Conditional:if(check: { hi < 0 || lo < 0 }, then: { return -1; });
		return (hi << 4) | lo;
	}

	## Computes/returns from hex (`Color`) from [hex], [fallback].
	held Function of Color is fromHex(String is hex, Color is fallback){
		local String is t: hex:trim();
		Conditional:if(check: { t:length() > 0 && t:byteAt(index: 0) == 35 }, then: {
			t: t:substring(start: 1, end: t:length());
		});
		local Int is len: t:length();
		Conditional:if(check: { len == 3 }, then: {
			local Int is r: Color:hexVal(b: t:byteAt(index: 0));
			local Int is g: Color:hexVal(b: t:byteAt(index: 1));
			local Int is b: Color:hexVal(b: t:byteAt(index: 2));
			Conditional:if(check: { r < 0 || g < 0 || b < 0 }, then: { return fallback; });
			return Color(r: (r << 4) | r, g: (g << 4) | g, b: (b << 4) | b);
		});
		Conditional:if(check: { len != 6 && len != 8 }, then: { return fallback; });
		local Int is r: Color:hexByteAt(s: t, idx: 0);
		local Int is g: Color:hexByteAt(s: t, idx: 2);
		local Int is b: Color:hexByteAt(s: t, idx: 4);
		Conditional:if(check: { r < 0 || g < 0 || b < 0 }, then: { return fallback; });
		local Int is a: 255;
		Conditional:if(check: { len == 8 }, then: {
			a: Color:hexByteAt(s: t, idx: 6);
			Conditional:if(check: { a < 0 }, then: { return fallback; });
		});
		return Color(r: r, g: g, b: b, a: a);
	}
}
