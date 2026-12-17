#! Package cleoweather:coordinator:interfaces
#! Outbound port for reading raw location JSON data.

## Port interface for loading location definitions from disk or embedded bundles.
Interface is ILocationStore{
	replace [String] is namespace: ['cleoweather', 'coordinator', 'interfaces'];

	## Reads raw JSON location text for [filePath], returning `''` when unavailable.
	##
	## @param filePath: Path or bundle key for `locations.json`.
	## @return: Raw JSON string, or `''` if missing or unreadable.
	Function of String is readLocationsText(String is filePath);
}
