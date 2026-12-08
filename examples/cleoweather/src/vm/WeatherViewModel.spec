#! Package cleoweather:vm
#! ViewModel managing US state/city selection, NWS forecast fetching, and presentation state.

Class of SpecLintOverrides is WeatherViewModel{
	replace [String] is namespace: ['cleoweather', 'vm'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'lint', [LintOverride, LintRuleId, LintTarget, SpecLintOverrides]],
		['base', 'net', [HttpError, HttpResponse, as Http()]],
		['base', 'sys', 'thread', [Task, ThreadScope]],
		['cleoweather', 'model', [CityLocation, ForecastParser, ForecastReport, LocationLoader, StateGroup]]
	];

	replace [LintOverride] is lintOverrides: [
		LintOverride(rule: LintRuleId:HELD_ERROR_STATE, targets: [LintTarget:Member(name: 'fetchError')])
	];

	[StateGroup] is states: [];
	Int is selectedStateIdx: -1;
	Int is selectedCityIdx: -1;
	Int is httpStatusCode: 0;
	String is fetchError: '';
	ForecastReport is report: ();
	local ForecastParser is parser: ();

	replace Function is init(String is locationsPath: 'locations.json'){
		local LocationLoader is loader: (filePath: locationsPath);
		states: loader:loadStates();
		if { states:length() > 0 } then {
			selectedStateIdx: 0;
			if { states:get(index: 0):cities:length() > 0 } then {
				selectedCityIdx: 0;
			}
		}
	}

	Function of Boolean is hasStates(){ states:length() > 0 }

	Function of StateGroup is selectedState(){
		if { selectedStateIdx >= 0 && selectedStateIdx < states:length() } then {
			return states:get(index: selectedStateIdx);
		}
		return StateGroup();
	}

	Function of CityLocation is selectedCity(){
		local StateGroup is st: selectedState();
		if { selectedCityIdx >= 0 && selectedCityIdx < st:cities:length() } then {
			return st:cities:get(index: selectedCityIdx);
		}
		return CityLocation();
	}

	Function of String is forecastUrl(){ selectedCity():forecastUrl() }

	Function of String is forecastTitle(){
		local StateGroup is st: selectedState();
		local CityLocation is city: selectedCity();
		return " {{city:name}}, {{st:code}} · {{city:gridLabel()}} Forecast ";
	}

	local Function of Int is parseOneBasedIndex(String is raw, Int is limit){
		local String is trimmed: raw:trim();
		if { trimmed == '' } then { return -1; }
		local Int is n: trimmed:parseInt(default: 0);
		if { n >= 1 && n <= limit } then { return n - 1; }
		return -1;
	}

	## Selects a state by 1-based number, 2-letter code, or full name. Returns true on match.
	Function of Boolean is selectStateByInput(String is input){
		local String is q: input:trim():toLower();
		if { q == '' } then { return false; }
		local Int is idx: parseOneBasedIndex(raw: q, limit: states:length());
		if { idx >= 0 } then {
			selectedStateIdx: idx;
			selectedCityIdx: 0;
			return true;
		}
		local Int is i: 0;
		while { i < states:length() } {
			local StateGroup is st: states:get(index: i);
			if { st:code:toLower() == q || st:name:toLower() == q } then {
				selectedStateIdx: i;
				selectedCityIdx: 0;
				return true;
			}
			i++;
		}
		return false;
	}

	## Selects a city in the current state by 1-based number or name. Returns true on match.
	Function of Boolean is selectCityByInput(String is input){
		local StateGroup is st: selectedState();
		local String is q: input:trim():toLower();
		if { q == '' } then { return false; }
		local Int is idx: parseOneBasedIndex(raw: q, limit: st:cities:length());
		if { idx >= 0 } then {
			selectedCityIdx: idx;
			return true;
		}
		local Int is i: 0;
		while { i < st:cities:length() } {
			if { st:cities:get(index: i):name:toLower() == q } then {
				selectedCityIdx: i;
				return true;
			}
			i++;
		}
		return false;
	}

	## Fetches the NWS forecast for the selected city on [scope], updating ViewModel state.
	Function of Task of Result[HttpResponse, HttpError] is fetchForecast(ThreadScope is scope){
		local String is url: forecastUrl();
		httpStatusCode: 0;
		fetchError: '';
		return get(scope: scope, url: url);
	}

	## Applies a completed HTTP [result] to the ViewModel state.
	Function is applyForecastResult(Result[HttpResponse, HttpError] is result){
		match result when [
			Result:Ok: local Function(HttpResponse is resp){
				httpStatusCode: resp:status;
				report: parser:parse(rawJson: resp:body);
			},
			Result:Err: local Function(SpecError of HttpError is err){
				fetchError: err:description;
			}
		]
	}
}
