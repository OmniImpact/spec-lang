#! Package suitshowcase:model
#! Pure domain enum representing the active light/dark theme mode.

## Pure domain theme mode selection.
Enum is ShowcaseThemeMode{
	replace [String] is namespace: ['suitshowcase', 'model'];

	LIGHT,
	DARK
}
