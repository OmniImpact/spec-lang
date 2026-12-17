#! Package cleoweather:coordinator:interfaces
#! Cohesive CIMV interface contract driving [CleoSelectorView] and [CleoForecastView].

## Exposes pre-formatted state/city menus, selection validation, and NWS forecast rows to pure views.
Interface is IWeatherCoordinator{
	replace [String] is namespace: ['cleoweather', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', StringListEmitter],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope],
		['cleoweather', 'model', [ForecastRow, MenuRow]]
	];

	## Returns `true` when at least one state was loaded from `locations.json`.
	##
	## @return: `true` if states are available.
	Function of Boolean is hasStates();

	## Returns pre-formatted multi-column rows for the state selection menu.
	##
	## @return: Array of [MenuRow] entries.
	Function of Array of MenuRow is stateMenuRows();

	## Returns the input prompt string for state selection.
	##
	## @return: Prompt text including the default state code.
	Function of String is statePrompt();

	## Validates and applies a state selection input, returning `''` on success/default or an error message.
	##
	## @param input: Raw user input (empty string keeps the default state).
	## @return: Empty string on success, or a human-readable validation message.
	Function of String is trySelectStateInput(String is input);

	## Returns the section title for the city selection menu.
	##
	## @return: City menu header including the selected state's name and code.
	Function of String is cityMenuTitle();

	## Returns pre-formatted rows for all cities in the currently selected state.
	##
	## @return: Array of [MenuRow] entries.
	Function of Array of MenuRow is cityMenuRows();

	## Returns the input prompt string for city selection.
	##
	## @return: Prompt text including the default city name.
	Function of String is cityPrompt();

	## Validates and applies a city selection input, returning `''` on success/default or an error message.
	##
	## @param input: Raw user input (empty string keeps the default city).
	## @return: Empty string on success, or a human-readable validation message.
	Function of String is trySelectCityInput(String is input);

	## Returns a reactive [StringListEmitter] of formatted state menu lines.
	##
	## @return: State menu line emitter.
	Function of StringListEmitter is stateMenuLineEmitter();

	## Returns a reactive [StringListEmitter] of formatted city menu lines.
	##
	## @return: City menu line emitter.
	Function of StringListEmitter is cityMenuLineEmitter();

	## Prompts and retries state selection via [onPrompt] and [onInvalid] until valid.
	##
	## @param onPrompt: Boundary callback displaying a prompt and returning one input line.
	## @param onInvalid: Boundary callback displaying a validation message.
	Function is promptSelectState(Function of String(String) is onPrompt, Function(String) is onInvalid);

	## Prompts and retries city selection via [onPrompt] and [onInvalid] until valid.
	##
	## @param onPrompt: Boundary callback displaying a prompt and returning one input line.
	## @param onInvalid: Boundary callback displaying a validation message.
	Function is promptSelectCity(Function of String(String) is onPrompt, Function(String) is onInvalid);

	## Returns the NWS forecast endpoint URL for the currently selected city.
	##
	## @return: Gridpoint forecast URL.
	Function of String is forecastUrl();

	## Returns the formatted header for the forecast section.
	##
	## @return: Section title showing city, state, and NWS grid coordinates.
	Function of String is forecastTitle();

	## Fetches and parses the NWS forecast on [scope], updating status and [forecastRows].
	##
	## @param scope: Active [ThreadScope] used to execute the async HTTP request.
	Function is fetchAndApply(ThreadScope is scope);

	## Returns the status badge glyph (`●` or `✖`) for the resolved request slot.
	##
	## @return: Status badge string.
	Function of String is statusBadge();

	## Returns the right-aligned status label (e.g. `HTTP 200`, `failed`, `parse error`).
	##
	## @return: Status label string.
	Function of String is statusRightText();

	## Returns the ANSI 256-color code for the resolved request status slot.
	##
	## @return: ANSI color code.
	Function of Int is statusColorCode();

	## Returns pre-formatted forecast period rows (or an error row when fetching/parsing failed).
	##
	## @return: Array of [ForecastRow] entries ready for display.
	Function of Array of ForecastRow is forecastRows();

	## Returns a reactive [StringListEmitter] of formatted forecast lines.
	##
	## @return: Forecast line emitter.
	Function of StringListEmitter is forecastLineEmitter();

	## Opens a [ThreadScope], runs [onStart], guards [onFinish] with [Defer], fetches the forecast, and invokes [onResolved].
	##
	## @param onStart: Boundary callback receiving the open [ThreadScope].
	## @param onResolved: Boundary callback invoked after the forecast has been fetched and applied.
	## @param onFinish: Cleanup callback guaranteed to run when the session scope exits.
	Function is runForecastSession(Function(ThreadScope) is onStart, Function() is onResolved, Function() is onFinish);
}
