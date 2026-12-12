#! Package cleoweather:model
#! Loads US states and major cities with NWS grid coordinates from `locations.json`.

## Reads and parses bundled or disk `locations.json` into [StateGroup] entries.
Class is LocationLoader{
	replace [String] is namespace: ['cleoweather', 'model'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', [JsonError, as Json()]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [Bundle, as File()]],
		['cleoweather', 'model', [CityLocation, StateGroup]],
		['cleoweather', 'util', CleoWeatherConstants]
	];

	String is filePath: CleoWeatherConstants:DEFAULT_LOCATIONS_PATH;

	## Resolves [filePath] locally or relative to the repository root.
	##
	## @return: Existing filesystem path, or [filePath] as fallback for bundle lookup.
	Function of String is resolvePath(){
		if { fileExists(path: filePath) } then { return filePath; }
		if {
			filePath == CleoWeatherConstants:DEFAULT_LOCATIONS_PATH
				&& fileExists(path: CleoWeatherConstants:REPO_LOCATIONS_PATH)
		} then {
			return CleoWeatherConstants:REPO_LOCATIONS_PATH;
		}
		return filePath;
	}

	## Loads all states and their cities from the configured JSON file or embedded bundle.
	##
	## @return: List of valid [StateGroup] entries (empty when unreadable or malformed).
	Function of [StateGroup] is loadStates(){
		local [StateGroup] is out: [];
		local String is raw: '';
		local String is diskPath: resolvePath();
		if { fileExists(path: diskPath) } then {
			raw: fileRead(path: diskPath, default: '');
		}
		if { raw == '' } then {
			raw: Bundle():readText(path: filePath, default: '');
		}
		if { raw == '' } then { return out; }

		local Result[Map of Any, JsonError] is rootR: parseMapResult(text: raw);
		local Map of Any is root: Map();
		local Boolean is ok: false;
		match rootR when [
			Result:Ok: local Function of Void(Map of Any is v){
				root: v;
				ok: true;
			},
			Result:Err: local Function of Void(SpecError of JsonError is err){ }
		]
		if { !ok } then { return out; }

		local Array is statesArr: getArray(obj: root, key: 'states');
		times statesArr:length() { (Int is si)
			local Map is stObj: getObjectAt(arr: statesArr, index: si);
			local String is code: getString(obj: stObj, key: 'code');
			local String is name: getString(obj: stObj, key: 'name');
			local Array is citiesArr: getArray(obj: stObj, key: 'cities');
			local [CityLocation] is cities: [];
			times citiesArr:length() { (Int is ci)
				local Map is cObj: getObjectAt(arr: citiesArr, index: ci);
				cities:push(item: CityLocation(
					name: getString(obj: cObj, key: 'name'),
					office: getString(obj: cObj, key: 'office'),
					gridX: getInt(obj: cObj, key: 'gridX', default: 0),
					gridY: getInt(obj: cObj, key: 'gridY', default: 0)
				));
			}
			if { code != '' && name != '' && cities:length() > 0 } then {
				out:push(item: StateGroup(code: code, name: name, cities: cities));
			}
		}
		return out;
	}
}
