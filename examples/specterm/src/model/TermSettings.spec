#! Package specterm:model
#! Pure domain model for [SpecTerm] user preferences and clamping invariants.

Class is TermSettings{
	replace [String] is namespace: ['specterm', 'model'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset]
	];

	held Float is DEFAULT_SCALE: 1.0;
	held Float is MIN_SCALE: 0.5;
	held Float is MAX_SCALE: 2.5;
	held Float is DEFAULT_FONT_PT: 13.0;
	held Float is MIN_FONT_PT: 8.0;
	held Float is MAX_FONT_PT: 32.0;

	## Active theme preset (`DARK` or `LIGHT`).
	ThemePreset is themePreset: ThemePreset:DARK;

	## UI scale multiplier clamped to `[0.5, 2.5]`.
	Float is uiScale: TermSettings:DEFAULT_SCALE;

	## Terminal font size in points clamped to `[8.0, 32.0]`.
	Float is fontPt: TermSettings:DEFAULT_FONT_PT;

	## Clamps [scale] to `[MIN_SCALE, MAX_SCALE]`.
	held Function of Float is clampScale(Float is scale){
		if { scale < TermSettings:MIN_SCALE } then { return TermSettings:MIN_SCALE; }
		if { scale > TermSettings:MAX_SCALE } then { return TermSettings:MAX_SCALE; }
		return scale;
	}

	## Clamps [pt] to `[MIN_FONT_PT, MAX_FONT_PT]`.
	held Function of Float is clampFontPt(Float is pt){
		if { pt < TermSettings:MIN_FONT_PT } then { return TermSettings:MIN_FONT_PT; }
		if { pt > TermSettings:MAX_FONT_PT } then { return TermSettings:MAX_FONT_PT; }
		return pt;
	}

	## Returns `true` when [themePreset] is `ThemePreset:DARK`.
	Function of Boolean is isDark(){
		return themePreset == ThemePreset:DARK;
	}
}
