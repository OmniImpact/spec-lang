#! Package cleoweather:util
#! Filesystem and embedded-bundle adapter implementing [ILocationStore].

## Reads `locations.json` from disk or embedded [Bundle] storage.
Class of ILocationStore is LocationStoreAdapter{
	replace [String] is namespace: ['cleoweather', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [Bundle, as File()]],
		['cleoweather', 'coordinator', 'interfaces', ILocationStore],
		['cleoweather', 'util', CleoWeatherConstants]
	];

	## Resolves [filePath] locally or relative to the repository root.
	##
	## @param filePath: Requested locations file path or bundle key.
	## @return: Existing filesystem path, or [filePath] as fallback for bundle lookup.
	Function of String is resolvePath(String is filePath){
		if { fileExists(path: filePath) } then { return filePath; }
		if {
			filePath == CleoWeatherConstants:DEFAULT_LOCATIONS_PATH
				&& fileExists(path: CleoWeatherConstants:REPO_LOCATIONS_PATH)
		} then {
			return CleoWeatherConstants:REPO_LOCATIONS_PATH;
		}
		return filePath;
	}

	## Reads raw JSON location text from disk or embedded [Bundle] for [filePath].
	##
	## @param filePath: Requested locations file path or bundle key.
	## @return: Raw JSON string, or `''` if missing or unreadable.
	replace Function of String is readLocationsText(String is filePath){
		local String is raw: '';
		local String is diskPath: resolvePath(filePath: filePath);
		if { fileExists(path: diskPath) } then {
			raw: fileRead(path: diskPath, default: '');
		}
		if { raw == '' } then {
			raw: Bundle():readText(path: filePath, default: '');
		}
		return raw;
	}
}
