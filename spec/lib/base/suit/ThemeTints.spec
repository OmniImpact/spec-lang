#! Package base:suit
#! Semantic desaturated tint fills (`positive`, `negative`, `neutral`, `alert`, `hint`, `passive`) for [Theme].

Class is ThemeTints{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, FillStyle, SolidFill]]
	];

	FillStyle is positive: SolidFill(colorA: Color(r: 186, g: 222, b: 194)) as FillStyle;
	FillStyle is negative: SolidFill(colorA: Color(r: 230, g: 186, b: 186)) as FillStyle;
	FillStyle is neutral: SolidFill(colorA: Color(r: 232, g: 222, b: 176)) as FillStyle;
	FillStyle is alert: SolidFill(colorA: Color(r: 235, g: 204, b: 172)) as FillStyle;
	FillStyle is hint: SolidFill(colorA: Color(r: 210, g: 194, b: 228)) as FillStyle;
	FillStyle is passive: SolidFill(colorA: Color(r: 186, g: 208, b: 232)) as FillStyle;

	## Initializes a new [ThemeTints] instance with [positive].
	replace Function is init(
		FillStyle is positive: SolidFill(colorA: Color(r: 186, g: 222, b: 194)) as FillStyle,
		FillStyle is negative: SolidFill(colorA: Color(r: 230, g: 186, b: 186)) as FillStyle,
		FillStyle is neutral: SolidFill(colorA: Color(r: 232, g: 222, b: 176)) as FillStyle,
		FillStyle is alert: SolidFill(colorA: Color(r: 235, g: 204, b: 172)) as FillStyle,
		FillStyle is hint: SolidFill(colorA: Color(r: 210, g: 194, b: 228)) as FillStyle,
		FillStyle is passive: SolidFill(colorA: Color(r: 186, g: 208, b: 232)) as FillStyle
	){
		:positive: positive;
		:negative: negative;
		:neutral: neutral;
		:alert: alert;
		:hint: hint;
		:passive: passive;
	}

	## Looks up a tint [FillStyle] by name (`'positive'`, `'negative'`, `'neutral'`, `'alert'`, `'hint'`, `'passive'`).
	Function of FillStyle is byName(String is name){
		if({ name == 'positive' }, { return :positive; });
		if({ name == 'negative' }, { return :negative; });
		if({ name == 'neutral' }, { return :neutral; });
		if({ name == 'alert' }, { return :alert; });
		if({ name == 'hint' }, { return :hint; });
		if({ name == 'passive' }, { return :passive; });
		return :neutral;
	}

	## Updates a tint [FillStyle] by name (`'positive'`, `'negative'`, `'neutral'`, `'alert'`, `'hint'`, `'passive'`).
	Function is setByName(String is name, FillStyle is fill){
		if({ name == 'positive' }, { :positive: fill; });
		if({ name == 'negative' }, { :negative: fill; });
		if({ name == 'neutral' }, { :neutral: fill; });
		if({ name == 'alert' }, { :alert: fill; });
		if({ name == 'hint' }, { :hint: fill; });
		if({ name == 'passive' }, { :passive: fill; });
	}
}
