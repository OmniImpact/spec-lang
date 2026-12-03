#! Package base:suit
#! Interaction-state effect configurations for a [Theme] (hover, focus, press, active).

Class is ThemeEffects{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', EffectConfig]
	];

	EffectConfig is hover: EffectConfig(brightness: -0.08);
	EffectConfig is focus: EffectConfig(brightness: -0.10);
	EffectConfig is press: EffectConfig(brightness: -0.18);
	EffectConfig is active: EffectConfig(brightness: -0.14);

	## Initializes a new [ThemeEffects] instance with [hover].
	replace Function is init(
		EffectConfig is hover: EffectConfig(brightness: -0.08),
		EffectConfig is focus: EffectConfig(brightness: -0.10),
		EffectConfig is press: EffectConfig(brightness: -0.18),
		EffectConfig is active: EffectConfig(brightness: -0.14)
	){
		:hover: hover;
		:focus: focus;
		:press: press;
		:active: active;
	}
}
