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
}
