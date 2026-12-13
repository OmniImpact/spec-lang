#! Package specdraw:coordinator:interfaces
#! Capability contract for persisting SpecDraw application preferences (such as active theme).

## Persistence contract for SpecDraw user preferences.
Interface is ISettingsStore{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset]
	];

	## Loads the saved [ThemePreset], defaulting to `ThemePreset:DARK`.
	Function of ThemePreset is loadThemePreset();

	## Persists the selected [ThemePreset].
	Function is saveThemePreset(ThemePreset is preset);

	## Loads the saved toolbar layout JSON, or `''` if none is saved.
	Function of String is loadToolbarLayout();

	## Persists the serialized toolbar layout [layoutJson].
	Function is saveToolbarLayout(String is layoutJson);

	## Loads the saved custom palettes JSON, or `''` if none is saved.
	Function of String is loadPalettesJson();

	## Persists the serialized custom palettes [palettesJson].
	Function is savePalettesJson(String is palettesJson);
}
