#! Package cleoweather:model
#! Parses raw NWS `/gridpoints/.../forecast` JSON into [ForecastReport] models.

## Converts raw NWS JSON payloads into [ForecastReport] values using `Result` propagation.
Class is ForecastParser{
	replace [String] is namespace: ['cleoweather', 'model'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', [JsonError, as Json()]],
		['base', 'struct', [Array, Map]],
		['cleoweather', 'model', [ForecastPeriod, ForecastReport]]
	];

	## Parses [rawJson] into a `Result[ForecastReport, JsonError]`, propagating JSON errors via `:try()`.
	##
	## @param rawJson: Raw JSON response body from `api.weather.gov`.
	## @return: `Result:Ok` with [ForecastReport], or `Result:Err` on invalid JSON.
	Function of Result[ForecastReport, JsonError] is parseResult(String is rawJson){
		local Map of Any is root: parseMapResult(text: rawJson):try();

		local Map is props: getObject(obj: root, key: 'properties');
		local String is updated: getString(obj: props, key: 'updateTime', default: getString(obj: props, key: 'updated', default: 'unknown'));
		local Array is rawPeriods: getArray(obj: props, key: 'periods');
		local [ForecastPeriod] is periods: [];
		times rawPeriods:length() { (Int is i)
			local Map is p: getObjectAt(arr: rawPeriods, index: i);
			periods:push(item: ForecastPeriod(
				name: getString(obj: p, key: 'name', default: '?'),
				temperature: getInt(obj: p, key: 'temperature', default: 0),
				temperatureUnit: getString(obj: p, key: 'temperatureUnit', default: 'F'),
				windSpeed: getString(obj: p, key: 'windSpeed'),
				windDirection: getString(obj: p, key: 'windDirection'),
				shortForecast: getString(obj: p, key: 'shortForecast')
			));
		}
		return Result:Ok(value: ForecastReport(updatedAt: updated, periods: periods));
	}

	## Parses [rawJson] into a [ForecastReport], capturing any JSON error in [ForecastReport:errorMessage].
	##
	## @param rawJson: Raw JSON response body from `api.weather.gov`.
	## @return: Parsed [ForecastReport] (check `isOk()` for parse errors).
	Function of ForecastReport is parse(String is rawJson){
		return match(on: parseResult(rawJson: rawJson), when: [
			Result:Ok: local Function of ForecastReport(ForecastReport is rep){ return rep; },
			Result:Err: local Function of ForecastReport(SpecError of JsonError is e){
				return ForecastReport(errorMessage: "JSON parse error: {{e:description}}");
			}
		]);
	}
}
