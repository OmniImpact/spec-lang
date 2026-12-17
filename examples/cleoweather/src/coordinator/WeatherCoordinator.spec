#! Package cleoweather:coordinator
#! CIMV Coordinator managing US state/city selection, NWS forecast fetching, and presentation state.

## Owns location state, selection logic, async NWS HTTP fetching, and formatted rows for [IWeatherCoordinator].
Class of IWeatherCoordinator is WeatherCoordinator{
	replace [String] is namespace: ['cleoweather', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'net', [HttpError, HttpResponse]],
		['base', 'signal', StringListEmitter],
		['base', 'struct', Array],
		['base', 'sys', as Defer()],
		['base', 'sys', 'thread', [Task, ThreadScope]],
		['cleoweather', 'coordinator', 'interfaces', [ILocationStore, IWeatherClient, IWeatherCoordinator]],
		['cleoweather', 'model', [CityLocation, FetchStatus, ForecastParser, ForecastPeriod, ForecastReport, ForecastRow, LocationLoader, MenuRow, StateGroup]],
		['cleoweather', 'util', CleoWeatherConstants]
	];

	ILocationStore is locationStore;
	IWeatherClient is weatherClient;
	[StateGroup] is states: [];
	Int is selectedStateIdx: -1;
	Int is selectedCityIdx: -1;
	Int is httpStatusCode: 0;
	FetchStatus is status: FetchStatus:PENDING;
	String is errorDetail: '';
	ForecastReport is report: ();
	local ForecastParser is parser: ();
	local StringListEmitter is stateMenuEm: (initial: []);
	local StringListEmitter is cityMenuEm: (initial: []);
	local StringListEmitter is forecastEm: (initial: []);

	## Initializes the coordinator by loading US states and cities from [locationStore].
	##
	## @param locationStore: Outbound port supplying `locations.json` text.
	## @param weatherClient: Outbound port executing async forecast HTTP requests.
	## @param locationsPath: Path or bundle key for `locations.json`.
	replace Function is init(
		ILocationStore is locationStore,
		IWeatherClient is weatherClient,
		String is locationsPath: CleoWeatherConstants:DEFAULT_LOCATIONS_PATH
	){
		:locationStore: locationStore;
		:weatherClient: weatherClient;
		local LocationLoader is loader: ();
		states: loader:parseStates(rawJson: locationStore:readLocationsText(filePath: locationsPath));
		if { states:length() > 0 } then {
			selectedStateIdx: 0;
			if { states:get(index: 0):cities:length() > 0 } then {
				selectedCityIdx: 0;
			}
		}
	}

	## Orchestrates the CLI/interactive flow using boundary callbacks.
	##
	## @param stateArg: Optional `--state` CLI flag value.
	## @param cityArg: Optional `--city` CLI flag value.
	## @param onMissingLocations: Callback invoked when `locations.json` failed to load.
	## @param onChooseState: Callback invoked when interactive state selection is needed.
	## @param onChooseCity: Callback invoked when interactive city selection is needed.
	## @param onShowForecast: Callback invoked to fetch and render the forecast.
	Function is runFlow(
		String is stateArg,
		String is cityArg,
		Function() is onMissingLocations,
		Function() is onChooseState,
		Function() is onChooseCity,
		Function() is onShowForecast
	){
		if { !hasStates() } then {
			onMissingLocations();
			return;
		}
		if { stateArg != '' && selectStateByInput(input: stateArg) } then {
			if { cityArg == '' || !selectCityByInput(input: cityArg) } then {
				onChooseCity();
			}
		} else {
			onChooseState();
			onChooseCity();
		}
		onShowForecast();
	}

	## Returns `true` when at least one state is loaded.
	##
	## @return: `true` if states are available.
	replace Function of Boolean is hasStates(){ states:length() > 0 }

	## Returns the currently selected [StateGroup], or an empty [StateGroup] if out of range.
	##
	## @return: Selected [StateGroup].
	Function of StateGroup is selectedState(){
		if { selectedStateIdx >= 0 && selectedStateIdx < states:length() } then {
			return states:get(index: selectedStateIdx);
		}
		return StateGroup();
	}

	## Returns the currently selected [CityLocation], or an empty [CityLocation] if out of range.
	##
	## @return: Selected [CityLocation].
	Function of CityLocation is selectedCity(){
		local StateGroup is st: selectedState();
		if { selectedCityIdx >= 0 && selectedCityIdx < st:cities:length() } then {
			return st:cities:get(index: selectedCityIdx);
		}
		return CityLocation();
	}

	## Returns the NWS forecast endpoint URL for the currently selected city.
	##
	## @return: Gridpoint forecast URL.
	replace Function of String is forecastUrl(){ selectedCity():forecastUrl() }

	## Returns the formatted header for the forecast section.
	##
	## @return: Section title showing city, state, and NWS grid coordinates.
	replace Function of String is forecastTitle(){
		local StateGroup is st: selectedState();
		local CityLocation is city: selectedCity();
		return " {{city:name}}, {{st:code}} · {{city:gridLabel()}} Forecast ";
	}

	## Parses a 1-based integer index within `[1, limit]`, returning `-1` if invalid.
	##
	## @param raw: Trimmed user input string.
	## @param limit: Maximum valid 1-based index.
	## @return: Zero-based index, or `-1` when invalid.
	local Function of Int is parseOneBasedIndex(String is raw, Int is limit){
		local String is trimmed: raw:trim();
		if { trimmed == '' } then { return -1; }
		local Int is n: trimmed:parseInt(default: 0);
		if { n >= 1 && n <= limit } then { return n - 1; }
		return -1;
	}

	## Selects a state by 1-based number, 2-letter code, or full name.
	##
	## @param input: User-supplied state query.
	## @return: `true` if a matching state was selected.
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

	## Selects a city in the current state by 1-based number or name.
	##
	## @param input: User-supplied city query.
	## @return: `true` if a matching city was selected.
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

	## Returns pre-formatted multi-column rows for the state selection menu.
	##
	## @return: Array of [MenuRow] entries.
	replace Function of Array of MenuRow is stateMenuRows(){
		local Array of MenuRow is rows: Array();
		local Int is total: states:length();
		local Int is cols: CleoWeatherConstants:STATE_MENU_COLUMNS;
		local Int is i: 0;
		while { i < total } {
			local String is row: '';
			local Int is col: 0;
			while { col < cols && i + col < total } {
				local Int is idx: i + col;
				local StateGroup is st: states:get(index: idx);
				local Int is num: idx + 1;
				local String is numPad: if({ num < 10 }, { " {{num}}" }, { "{{num}}" });
				local String is cell: "{{numPad}}. {{st:code}}";
				if { col > 0 } then { row: "{{row}}    {{cell}}"; } else { row: "  {{cell}}"; }
				col++;
			}
			rows:add(item: MenuRow(text: row));
			i: i + cols;
		}
		return rows;
	}

	## Returns the input prompt string for state selection.
	##
	## @return: Prompt string with default state code.
	replace Function of String is statePrompt(){
		"Select state [{{selectedState():code}}]: "
	}

	## Validates and applies a state selection input, returning `''` on success or an error message.
	##
	## @param input: Raw user input (empty keeps default).
	## @return: Empty string on success, or error message.
	replace Function of String is trySelectStateInput(String is input){
		local String is trimmed: input:trim();
		if { trimmed == '' || selectStateByInput(input: trimmed) } then {
			return '';
		}
		return "  Unknown state '{{trimmed}}'. Enter a number (1-{{states:length()}}), code, or name.";
	}

	## Returns the section title for the city selection menu.
	##
	## @return: City menu header string.
	replace Function of String is cityMenuTitle(){
		local StateGroup is st: selectedState();
		" Choose a City in {{st:name}} ({{st:code}}) "
	}

	## Returns pre-formatted rows for all cities in the currently selected state.
	##
	## @return: Array of [MenuRow] entries.
	replace Function of Array of MenuRow is cityMenuRows(){
		local StateGroup is st: selectedState();
		local Array of MenuRow is rows: Array();
		times st:cities:length() { (Int is i)
			local CityLocation is city: st:cities:get(index: i);
			rows:add(item: MenuRow(text: "  {{i + 1}}. {{city:name}}", rightText: city:gridLabel()));
		}
		return rows;
	}

	## Returns the input prompt string for city selection.
	##
	## @return: Prompt string with default city name.
	replace Function of String is cityPrompt(){
		"Select city [{{selectedCity():name}}]: "
	}

	## Validates and applies a city selection input, returning `''` on success or an error message.
	##
	## @param input: Raw user input (empty keeps default).
	## @return: Empty string on success, or error message.
	replace Function of String is trySelectCityInput(String is input){
		local String is trimmed: input:trim();
		if { trimmed == '' || selectCityByInput(input: trimmed) } then {
			return '';
		}
		local StateGroup is st: selectedState();
		return "  Unknown city '{{trimmed}}'. Enter a number (1-{{st:cities:length()}}) or city name.";
	}

	local Function of [String] is formatMenuLines(Array of MenuRow is rows){
		local [String] is out: [];
		times rows:length() { (Int is i)
			local MenuRow is r: rows:get(index: i);
			if { r:rightText != '' } then {
				out:push(item: "{{r:text}}  ({{r:rightText}})");
			} else {
				out:push(item: r:text);
			}
		}
		return out;
	}

	## Returns a reactive [StringListEmitter] of formatted state menu lines.
	##
	## @return: State menu line emitter.
	replace Function of StringListEmitter is stateMenuLineEmitter(){
		stateMenuEm:emit(value: formatMenuLines(rows: stateMenuRows()));
		return stateMenuEm;
	}

	## Returns a reactive [StringListEmitter] of formatted city menu lines.
	##
	## @return: City menu line emitter.
	replace Function of StringListEmitter is cityMenuLineEmitter(){
		cityMenuEm:emit(value: formatMenuLines(rows: cityMenuRows()));
		return cityMenuEm;
	}

	local Function is promptUntilValid(
		String is prompt,
		Function of String(String) is trySelect,
		Function of String(String) is onPrompt,
		Function(String) is onInvalid
	){
		local Boolean is picked: false;
		until { picked } {
			local String is errMsg: trySelect(onPrompt(prompt));
			if { errMsg == '' } then {
				picked: true;
			} else {
				onInvalid(errMsg);
			}
		}
	}

	## Prompts and retries state selection via [onPrompt] and [onInvalid] until valid.
	##
	## @param onPrompt: Boundary callback displaying a prompt and returning one input line.
	## @param onInvalid: Boundary callback displaying a validation message.
	replace Function is promptSelectState(Function of String(String) is onPrompt, Function(String) is onInvalid){
		promptUntilValid(
			prompt: statePrompt(),
			trySelect: trySelectStateInput,
			onPrompt: onPrompt,
			onInvalid: onInvalid
		);
	}

	## Prompts and retries city selection via [onPrompt] and [onInvalid] until valid.
	##
	## @param onPrompt: Boundary callback displaying a prompt and returning one input line.
	## @param onInvalid: Boundary callback displaying a validation message.
	replace Function is promptSelectCity(Function of String(String) is onPrompt, Function(String) is onInvalid){
		promptUntilValid(
			prompt: cityPrompt(),
			trySelect: trySelectCityInput,
			onPrompt: onPrompt,
			onInvalid: onInvalid
		);
	}

	## Starts an async forecast request for the selected city via [weatherClient] on [scope].
	##
	## @param scope: Active [ThreadScope] hosting the request task.
	## @return: Async [Task] yielding `Result[HttpResponse, HttpError]`.
	Function of Task of Result[HttpResponse, HttpError] is fetchForecast(ThreadScope is scope){
		local String is url: forecastUrl();
		httpStatusCode: 0;
		status: FetchStatus:PENDING;
		errorDetail: '';
		return weatherClient:fetchForecast(scope: scope, url: url);
	}

	## Applies a completed HTTP [result] to [status], [report], and [errorDetail].
	##
	## @param result: Completed `Result[HttpResponse, HttpError]` from [fetchForecast].
	Function is applyForecastResult(Result[HttpResponse, HttpError] is result){
		match result when [
			Result:Ok: local Function(HttpResponse is resp){
				httpStatusCode: resp:status;
				report: parser:parse(rawJson: resp:body);
				if { report:isOk() } then {
					status: FetchStatus:OK;
					errorDetail: '';
				} else {
					status: FetchStatus:PARSE_ERROR;
					errorDetail: report:errorMessage;
				}
			},
			Result:Err: local Function(SpecError of HttpError is err){
				status: FetchStatus:HTTP_ERROR;
				errorDetail: "Error fetching forecast: {{err:description}}";
			}
		]
	}

	## Fetches and parses the NWS forecast on [scope], updating status and [forecastRows].
	##
	## @param scope: Active [ThreadScope] used to execute the async HTTP request.
	replace Function is fetchAndApply(ThreadScope is scope){
		local Task of Result[HttpResponse, HttpError] is fetchTask: fetchForecast(scope: scope);
		applyForecastResult(result: fetchTask:await());
		syncForecastEmitter();
	}

	## Returns the status badge glyph (`●` or `✖`) for the resolved request slot.
	##
	## @return: Status badge glyph.
	replace Function of String is statusBadge(){
		match status when [
			FetchStatus:OK: { '●' },
			else:           { '✖' }
		]
	}

	## Returns the right-aligned status label (`HTTP <code>`, `failed`, `parse error`, or `pending`).
	##
	## @return: Status label string.
	replace Function of String is statusRightText(){
		match status when [
			FetchStatus:OK:          { "HTTP {{httpStatusCode}}" },
			FetchStatus:HTTP_ERROR:  { 'failed' },
			FetchStatus:PARSE_ERROR: { 'parse error' },
			FetchStatus:PENDING:     { 'pending' }
		]
	}

	## Returns the ANSI 256-color code for the resolved request status slot.
	##
	## @return: ANSI color code.
	replace Function of Int is statusColorCode(){
		match status when [
			FetchStatus:OK: { CleoWeatherConstants:COLOR_OK_FG },
			else:           { CleoWeatherConstants:COLOR_ERROR_FG }
		]
	}

	## Maps temperature [temp] and alternating row [index] to an ANSI 256-color code.
	##
	## @param temp: Period temperature in degrees Fahrenheit.
	## @param index: Zero-based period index.
	## @return: ANSI color code.
	local Function of Int is periodColorCode(Int is temp, Int is index){
		if { index % 2 == 0 } then {
			if { temp >= CleoWeatherConstants:TEMP_WARM_F } then { return CleoWeatherConstants:COLOR_WARM_FG; }
			if { temp <= CleoWeatherConstants:TEMP_COOL_F } then { return CleoWeatherConstants:COLOR_COOL_FG; }
			return CleoWeatherConstants:COLOR_MILD_FG;
		}
		return CleoWeatherConstants:COLOR_BODY_FG;
	}

	## Returns pre-formatted forecast period rows (or an error row when fetching/parsing failed).
	##
	## @return: Array of [ForecastRow] entries ready for display.
	replace Function of Array of ForecastRow is forecastRows(){
		local Array of ForecastRow is rows: Array();
		if { status != FetchStatus:OK } then {
			rows:add(item: ForecastRow(text: errorDetail, colorCode: CleoWeatherConstants:COLOR_ERROR_FG));
			return rows;
		}
		rows:add(item: ForecastRow(text: "Updated: {{report:updatedAt}}", colorCode: CleoWeatherConstants:COLOR_META_FG));
		times report:periods:length() { (Int is i)
			local ForecastPeriod is p: report:periods:get(index: i);
			rows:add(item: ForecastRow(
				text: p:summaryText(),
				rightText: p:windText(),
				colorCode: periodColorCode(temp: p:temperature, index: i),
				bold: i == 0
			));
		}
		return rows;
	}

	## Returns a reactive [StringListEmitter] of formatted forecast lines.
	##
	## @return: Forecast line emitter.
	replace Function of StringListEmitter is forecastLineEmitter(){ forecastEm }

	local Function is syncForecastEmitter(){
		local Array of ForecastRow is rows: forecastRows();
		local [String] is out: [];
		times rows:length() { (Int is i)
			local ForecastRow is r: rows:get(index: i);
			if { r:rightText != '' } then {
				out:push(item: "{{r:text}}  ({{r:rightText}})");
			} else {
				out:push(item: r:text);
			}
		}
		forecastEm:emit(value: out);
	}

	## Opens a [ThreadScope], runs [onStart], guards [onFinish] with [Defer], fetches the forecast, and invokes [onResolved].
	##
	## @param onStart: Boundary callback receiving the open [ThreadScope].
	## @param onResolved: Boundary callback invoked after the forecast has been fetched and applied.
	## @param onFinish: Cleanup callback guaranteed to run when the session scope exits.
	replace Function is runForecastSession(Function(ThreadScope) is onStart, Function() is onResolved, Function() is onFinish){
		ThreadScope:open(
			body: local Function(ThreadScope is scope){
				onStart(scope);
				Defer:push(action: onFinish);
				fetchAndApply(scope: scope);
				onResolved();
			},
			onError: local Function of Boolean(SpecError is err){ false }
		);
	}
}
