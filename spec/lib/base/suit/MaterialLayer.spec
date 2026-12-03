#! Package base:suit
#! Layer effects (drop shadow, inner shadow, outer glow, inner glow) for a [Material].

Class is MaterialLayer{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', Color]
	];

	Float is shadowBlurPt: 0.0;
	Float is shadowGrowPt: 0.0;
	Float is shadowOffsetXPt: 0.0;
	Float is shadowOffsetYPt: 0.0;
	Color is shadowColor: Color(r: 0, g: 0, b: 0, a: 90);

	Float is innerShadowBlurPt: 0.0;
	Float is innerShadowOffsetXPt: 0.0;
	Float is innerShadowOffsetYPt: 0.0;
	Color is innerShadowColor: Color(r: 0, g: 0, b: 0, a: 60);

	Float is glowBlurPt: 0.0;
	Float is glowSpreadPt: 0.0;
	Color is glowColor: Color(r: 255, g: 255, b: 255, a: 0);

	Float is innerGlowBlurPt: 0.0;
	Color is innerGlowColor: Color(r: 255, g: 255, b: 255, a: 0);

	Boolean is inheritFromAnchor: false;

	## Initializes a new [MaterialLayer] instance with [shadowBlurPt], [shadowGrowPt], [shadowOffsetXPt], [shadowOffsetYPt], ....
	replace Function is init(
		Float is shadowBlurPt: 0.0,
		Float is shadowGrowPt: 0.0,
		Float is shadowOffsetXPt: 0.0,
		Float is shadowOffsetYPt: 0.0,
		Color is shadowColor: Color(r: 0, g: 0, b: 0, a: 90),
		Float is innerShadowBlurPt: 0.0,
		Float is innerShadowOffsetXPt: 0.0,
		Float is innerShadowOffsetYPt: 0.0,
		Color is innerShadowColor: Color(r: 0, g: 0, b: 0, a: 60),
		Float is glowBlurPt: 0.0,
		Float is glowSpreadPt: 0.0,
		Color is glowColor: Color(r: 255, g: 255, b: 255, a: 0),
		Float is innerGlowBlurPt: 0.0,
		Color is innerGlowColor: Color(r: 255, g: 255, b: 255, a: 0),
		Boolean is inheritFromAnchor: false
	){
		:shadowBlurPt: shadowBlurPt;
		:shadowGrowPt: shadowGrowPt;
		:shadowOffsetXPt: shadowOffsetXPt;
		:shadowOffsetYPt: shadowOffsetYPt;
		:shadowColor: shadowColor;
		:innerShadowBlurPt: innerShadowBlurPt;
		:innerShadowOffsetXPt: innerShadowOffsetXPt;
		:innerShadowOffsetYPt: innerShadowOffsetYPt;
		:innerShadowColor: innerShadowColor;
		:glowBlurPt: glowBlurPt;
		:glowSpreadPt: glowSpreadPt;
		:glowColor: glowColor;
		:innerGlowBlurPt: innerGlowBlurPt;
		:innerGlowColor: innerGlowColor;
		:inheritFromAnchor: inheritFromAnchor;
	}
}
