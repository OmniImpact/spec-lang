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
	Color is accentColor: (r: 0, g: 0, b: 0, a: 0);

	## True when this effect has no visual adjustments.
	Function of Boolean is isIdentity(){
		return brightness == 0.0 && saturationShift == 0.0 && tintShiftDeg == 0.0 && glowBoostPt == 0.0 && accentColor:alpha() == 0;
	}

	## Returns a new [EffectConfig] combining this effect with [other].
	Function of EffectConfig is combine(EffectConfig is other){
		return EffectConfig(
			brightness: brightness + other:brightness,
			saturationShift: saturationShift + other:saturationShift,
			tintShiftDeg: tintShiftDeg + other:tintShiftDeg,
			glowBoostPt: glowBoostPt + other:glowBoostPt,
			accentColor: if({ other:accentColor:alpha() > 0 }, { other:accentColor }, { accentColor })
		);
	}

	## Applies this effect's brightness, saturation, and tint shifts to [c].
	Function of Color is applyToColor(Color is c){
		if { brightness == 0.0 && saturationShift == 0.0 && tintShiftDeg == 0.0 } then { return c; }
		local FillStyle is fx: SolidFill(
			colorA: c,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
		return fx:applyEffects(c: c);
	}
}
