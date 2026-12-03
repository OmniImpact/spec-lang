#! Package base:suit
#! Uniform interaction-state effect configuration shared across hover, focus, press, and active states.

Class is EffectConfig{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, FillStyle, SolidFill]]
	];

	Float is brightness: 0.0;
	Float is saturationShift: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is glowBoostPt: 0.0;
	Color is accentColor: Color(r: 0, g: 0, b: 0, a: 0);

	## Initializes a new [EffectConfig] instance with [brightness], [saturationShift], [tintShiftDeg], [glowBoostPt], ....
	replace Function is init(
		Float is brightness: 0.0,
		Float is saturationShift: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is glowBoostPt: 0.0,
		Color is accentColor: Color(r: 0, g: 0, b: 0, a: 0)
	){
		:brightness: brightness;
		:saturationShift: saturationShift;
		:tintShiftDeg: tintShiftDeg;
		:glowBoostPt: glowBoostPt;
		:accentColor: accentColor;
	}

	## True when this effect has no visual adjustments.
	Function of Boolean is isIdentity(){
		return :brightness == 0.0 && :saturationShift == 0.0 && :tintShiftDeg == 0.0 && :glowBoostPt == 0.0 && :accentColor:alpha() == 0;
	}

	## Applies this effect's brightness, saturation, and tint shifts to [c].
	Function of Color is applyToColor(Color is c){
		if({ :brightness == 0.0 && :saturationShift == 0.0 && :tintShiftDeg == 0.0 }, { return c; });
		local FillStyle is fx: SolidFill(
			colorA: c,
			brightness: :brightness,
			tintShiftDeg: :tintShiftDeg,
			saturationShift: :saturationShift
		);
		return fx:applyEffects(c: c);
	}
}
