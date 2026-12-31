#! Package base:mold:topo
#! Normalized RGBA color value type shared by Vulkan meshes and ray tracers.

## Floating-point RGBA color (`0.0..1.0` per channel, default opaque `a: 1.0`) with ARGB8888 conversion helpers.
Form is Color3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'math', as Math()]
	];

	Float is r: 0.0;
	Float is g: 0.0;
	Float is b: 0.0;
	Float is a: 1.0;

	## Constructs a [Color3] from a packed `0xAARRGGBB` integer, preserving the alpha channel.
	held Function of Color3 is fromArgb(Int is argb){
		return Color3(
			r: (((argb >> 16) & 0xFF) as Float) / 255.0,
			g: (((argb >> 8) & 0xFF) as Float) / 255.0,
			b: ((argb & 0xFF) as Float) / 255.0,
			a: (((argb >> 24) & 0xFF) as Float) / 255.0
		);
	}

	## Packs this color into an `0xAARRGGBB` integer (uses [a] unless [alpha] `0..255` is explicitly supplied).
	Function of Int is toArgb(Int is alpha: -1){
		local Int is ai: if({ alpha >= 0 }, { alpha & 0xFF }, { (Math:clamp01(val: a) * 255.0 + 0.5) as Int });
		local Int is ri: (Math:clamp01(val: r) * 255.0 + 0.5) as Int;
		local Int is gi: (Math:clamp01(val: g) * 255.0 + 0.5) as Int;
		local Int is bi: (Math:clamp01(val: b) * 255.0 + 0.5) as Int;
		return (ai << 24) | (ri << 16) | (gi << 8) | bi;
	}

	## Linearly interpolates between `this` and [other] by [t].
	Function of Color3 is lerp(Color3 is other, Float is t){
		return Color3(
			r: Math:lerp(a: r, b: other:r, t: t),
			g: Math:lerp(a: g, b: other:g, t: t),
			b: Math:lerp(a: b, b: other:b, t: t),
			a: Math:lerp(a: a, b: other:a, t: t)
		);
	}

	## Scales RGB channels by [s] while preserving alpha [a].
	Function of Color3 is scale(Float is s){
		return Color3(r: r * s, g: g * s, b: b * s, a: a);
	}
}
