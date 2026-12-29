#! Package base:suit
#! Interaction-state effect configurations for a [Theme] (hover, focus, press, active).

Class is ThemeEffects{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', EffectConfig]
	];

	EffectConfig is hover: (brightness: -0.08);
	EffectConfig is focus: (brightness: -0.04);
	EffectConfig is containerFocus: (brightness: -0.02);
	EffectConfig is press: (brightness: -0.18);
	EffectConfig is active: (brightness: -0.14);
}
