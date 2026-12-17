#! Package cleoweather:model
#! Parses US states and major cities with NWS grid coordinates from `locations.json` text.

## Parses raw `locations.json` text into [StateGroup] entries.
Class is LocationLoader{
	replace [String] is namespace: ['cleoweather', 'model'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', [JsonError, as Json()]],
		['base', 'struct', [Array, Map]],
		['cleoweather', 'model', [CityLocation, StateGroup]]
	];

	## Parses all states and their cities from [rawJson].
	##
	## @param rawJson: Raw JSON text for `locations.json`.
	## @return: List of valid [StateGroup] entries (empty when blank or malformed).
	Function of [StateGroup] is parseStates(String is rawJson){
		local [StateGroup] is out: [];
		if { rawJson == '' } then { return out; }

		local Result[Map of Any, JsonError] is rootR: parseMapResult(text: rawJson);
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
