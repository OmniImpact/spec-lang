#! specunit: suite
#! Comprehensive CIMV tests for [cleoweather] models, [WeatherCoordinator], and views.

Class of SpecUnitTest is TestCleoWeather{
	replace [String] is namespace: ['cleoweather', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'core', [Result, SpecError]],
		['base', 'data', JsonError],
		['base', 'net', [HttpError, HttpResponse]],
		['cleoweather', 'coordinator', WeatherCoordinator],
		['cleoweather', 'model', [CityLocation, FetchStatus, ForecastParser, ForecastPeriod, ForecastReport, ForecastRow, LocationLoader, MenuRow, StateGroup]],
		['cleoweather', 'util', CleoWeatherConstants],
		['cleoweather', 'view', [CleoForecastView, CleoSelectorView]]
	];

	replace [Str] is testGroup: ['examples', 'cleoweather'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testLoadLocationsJsonAndMissingFallback(){
		local LocationLoader is loader: ();
		local [StateGroup] is states: loader:loadStates();
		Assert:areEqualInt(50, states:length());

		local StateGroup is first: states:get(index: 0);
		Assert:isTrue(first:code != '');
		Assert:isTrue(first:displayLabel():contains(needle: ' - '));
		Assert:isTrue(first:cities:length() >= 3);
		local CityLocation is city: first:cities:get(index: 0);
		Assert:isTrue(city:forecastUrl():startsWith(prefix: 'https://api.weather.gov/gridpoints/'));
		Assert:isTrue(city:gridLabel():contains(needle: '('));

		# Missing locations file returns an empty list safely
		local LocationLoader is missingLoader: (filePath: '/nonexistent/cleoweather_missing.json');
		Assert:areEqualInt(0, missingLoader:loadStates():length());
	}

	Function is testStateAndCitySelectionAndMenus(){
		local WeatherCoordinator is coord: ();
		Assert:isTrue(coord:hasStates());
		Assert:isTrue(coord:selectStateByInput(input: 'nc'));
		Assert:areEqualString('NC', coord:selectedState():code);
		Assert:isTrue(coord:selectCityByInput(input: 'raleigh'));
		Assert:areEqualString('Raleigh', coord:selectedCity():name);
		Assert:areEqualString('https://api.weather.gov/gridpoints/RAH/74,58/forecast', coord:forecastUrl());
		Assert:areEqualString(' Raleigh, NC · RAH (74,58) Forecast ', coord:forecastTitle());

		# Full state name + whitespace trimming + 1-based index selection
		Assert:isTrue(coord:selectStateByInput(input: '  North Carolina  '));
		Assert:areEqualString('NC', coord:selectedState():code);
		Assert:isTrue(coord:selectStateByInput(input: '1'));
		Assert:isTrue(coord:selectCityByInput(input: '1'));

		# Out-of-bounds & unknown inputs
		Assert:isFalse(coord:selectStateByInput(input: ''));
		Assert:isFalse(coord:selectStateByInput(input: '0'));
		Assert:isFalse(coord:selectStateByInput(input: '51'));
		Assert:isFalse(coord:selectStateByInput(input: 'ZZ'));
		Assert:isFalse(coord:selectCityByInput(input: ''));
		Assert:isFalse(coord:selectCityByInput(input: '999'));
		Assert:isFalse(coord:selectCityByInput(input: 'Atlantis'));

		# Validation helpers and menu rows
		Assert:areEqualString('', coord:trySelectStateInput(input: ''));
		Assert:areEqualString('', coord:trySelectStateInput(input: 'CA'));
		Assert:isTrue(coord:trySelectStateInput(input: 'ZZ'):contains(needle: 'Unknown state'));
		Assert:areEqualString('', coord:trySelectCityInput(input: ''));
		Assert:isTrue(coord:trySelectCityInput(input: 'Atlantis'):contains(needle: 'Unknown city'));

		local Array of MenuRow is sRows: coord:stateMenuRows();
		local Array of MenuRow is cRows: coord:cityMenuRows();
		Assert:areEqualInt(10, sRows:length());
		Assert:isTrue(cRows:length() >= 1);
		Assert:isTrue(coord:statePrompt():contains(needle: 'CA'));
		Assert:isTrue(coord:cityMenuTitle():contains(needle: 'CA'));
		Assert:isTrue(coord:cityPrompt():contains(needle: 'Select city'));
	}

	Function is testParseAndFormatNwsForecast(){
		local String is sample: '{"properties":{"updateTime":"2026-11-19T06:30:00Z","periods":[{"name":"Today","temperature":85,"temperatureUnit":"F","windSpeed":"5 mph","windDirection":"NE","shortForecast":"Sunny"},{"name":"Tonight","temperature":35,"temperatureUnit":"F","windSpeed":"10 mph","windDirection":"","shortForecast":"Clear"},{"name":"Tomorrow","temperature":65,"temperatureUnit":"F","windSpeed":"","windDirection":"","shortForecast":"Mild"}]}}';
		local ForecastParser is parser: ();
		local ForecastReport is report: parser:parse(rawJson: sample);
		Assert:isTrue(report:isOk());
		Assert:areEqualString('2026-11-19T06:30:00Z', report:updatedAt);
		Assert:areEqualInt(3, report:periods:length());

		local ForecastPeriod is p0: report:periods:get(index: 0);
		Assert:areEqualString('Today: 85°F · Sunny', p0:summaryText());
		Assert:areEqualString('Wind NE 5 mph', p0:windText());

		local ForecastPeriod is p1: report:periods:get(index: 1);
		Assert:areEqualString('Wind 10 mph', p1:windText());

		local ForecastPeriod is p2: report:periods:get(index: 2);
		Assert:areEqualString('', p2:windText());

		# Fallback 'updated' timestamp + parseResult error path
		local ForecastReport is fallbackRep: parser:parse(rawJson: '{"properties":{"updated":"2026-11-20T00:00:00Z","periods":[]}}');
		Assert:isTrue(fallbackRep:isOk());
		Assert:areEqualString('2026-11-20T00:00:00Z', fallbackRep:updatedAt);

		local Result[ForecastReport, JsonError] is badRes: parser:parseResult(rawJson: '{bad json');
		Assert:isTrue(badRes:isErr());
		local ForecastReport is badRep: parser:parse(rawJson: '{bad json');
		Assert:isFalse(badRep:isOk());
		Assert:isTrue(badRep:errorMessage:contains(needle: 'JSON parse error:'));
	}

	Function is testCoordinatorFetchStatusAndForecastRows(){
		local WeatherCoordinator is coord: ();
		Assert:isTrue(coord:status == FetchStatus:PENDING);
		Assert:areEqualString('✖', coord:statusBadge());
		Assert:areEqualString('pending', coord:statusRightText());

		# 1. HTTP OK + valid NWS JSON
		local String is body: '{"properties":{"updateTime":"2026-11-19T06:30:00Z","periods":[{"name":"Today","temperature":85,"temperatureUnit":"F","windSpeed":"5 mph","windDirection":"NE","shortForecast":"Sunny"},{"name":"Tonight","temperature":35,"temperatureUnit":"F","windSpeed":"","windDirection":"","shortForecast":"Cold"},{"name":"Friday","temperature":62,"temperatureUnit":"F","windSpeed":"","windDirection":"","shortForecast":"Mild"},{"name":"Friday Night","temperature":32,"temperatureUnit":"F","windSpeed":"","windDirection":"","shortForecast":"Frost"}]}}';
		coord:applyForecastResult(result: Result:Ok(value: HttpResponse(status: 200, body: body)));
		Assert:isTrue(coord:status == FetchStatus:OK);
		Assert:areEqualString('●', coord:statusBadge());
		Assert:areEqualString('HTTP 200', coord:statusRightText());
		Assert:areEqualInt(CleoWeatherConstants:COLOR_OK_FG, coord:statusColorCode());

		local Array of ForecastRow is rows: coord:forecastRows();
		Assert:areEqualInt(5, rows:length());
		Assert:areEqualString('Updated: 2026-11-19T06:30:00Z', rows:get(index: 0):text);
		Assert:isTrue(rows:get(index: 1):bold);
		Assert:areEqualInt(CleoWeatherConstants:COLOR_WARM_FG, rows:get(index: 1):colorCode);
		Assert:areEqualInt(CleoWeatherConstants:COLOR_BODY_FG, rows:get(index: 2):colorCode);
		Assert:areEqualInt(CleoWeatherConstants:COLOR_MILD_FG, rows:get(index: 3):colorCode);

		# 2. HTTP OK + malformed JSON -> PARSE_ERROR
		coord:applyForecastResult(result: Result:Ok(value: HttpResponse(status: 200, body: '{not-json')));
		Assert:isTrue(coord:status == FetchStatus:PARSE_ERROR);
		Assert:areEqualString('✖', coord:statusBadge());
		Assert:areEqualString('parse error', coord:statusRightText());
		Assert:areEqualInt(CleoWeatherConstants:COLOR_ERROR_FG, coord:statusColorCode());
		Assert:areEqualInt(1, coord:forecastRows():length());
		Assert:isTrue(coord:forecastRows():get(index: 0):text:contains(needle: 'JSON parse error:'));

		# 3. HTTP error -> HTTP_ERROR
		local SpecError of HttpError is netErr: (kind: HttpError:CONNECTION_FAILED, description: 'timed out');
		coord:applyForecastResult(result: Result:Err(error: netErr));
		Assert:isTrue(coord:status == FetchStatus:HTTP_ERROR);
		Assert:areEqualString('✖', coord:statusBadge());
		Assert:areEqualString('failed', coord:statusRightText());
		Assert:areEqualInt(CleoWeatherConstants:COLOR_ERROR_FG, coord:statusColorCode());
		Assert:isTrue(coord:forecastRows():get(index: 0):text:contains(needle: 'timed out'));
	}

	Function is testCoordinatorRunFlowAndViewConstruction(){
		local WeatherCoordinator is missingCoord: (locationsPath: '/nonexistent/locations.json');
		local Boolean is missingCalled: false;
		missingCoord:runFlow(
			stateArg: 'CA',
			cityArg: 'San Francisco',
			onMissingLocations: local Function(){ missingCalled: true; },
			onChooseState: local Function(){},
			onChooseCity: local Function(){},
			onShowForecast: local Function(){}
		);
		Assert:isTrue(missingCalled);

		local WeatherCoordinator is coord: ();
		local CleoSelectorView is sel: (coord: coord);
		local CleoForecastView is fc: (coord: coord);
		Assert:isTrue(sel:coord:hasStates());
		Assert:isTrue(fc:coord:hasStates());

		# Both state and city provided: skips both interactive prompts
		local Int is sCount: 0;
		local Int is cCount: 0;
		local Int is fCount: 0;
		coord:runFlow(
			stateArg: 'NC',
			cityArg: 'Raleigh',
			onMissingLocations: local Function(){},
			onChooseState: local Function(){ sCount: sCount + 1; },
			onChooseCity: local Function(){ cCount: cCount + 1; },
			onShowForecast: local Function(){ fCount: fCount + 1; }
		);
		Assert:areEqualInt(0, sCount);
		Assert:areEqualInt(0, cCount);
		Assert:areEqualInt(1, fCount);

		# Valid state, missing city: prompts only for city
		coord:runFlow(
			stateArg: 'CA',
			cityArg: '',
			onMissingLocations: local Function(){},
			onChooseState: local Function(){ sCount: sCount + 1; },
			onChooseCity: local Function(){ cCount: cCount + 1; },
			onShowForecast: local Function(){ fCount: fCount + 1; }
		);
		Assert:areEqualInt(0, sCount);
		Assert:areEqualInt(1, cCount);
		Assert:areEqualInt(2, fCount);

		# Missing state: prompts for both state and city
		coord:runFlow(
			stateArg: '',
			cityArg: '',
			onMissingLocations: local Function(){},
			onChooseState: local Function(){ sCount: sCount + 1; },
			onChooseCity: local Function(){ cCount: cCount + 1; },
			onShowForecast: local Function(){ fCount: fCount + 1; }
		);
		Assert:areEqualInt(1, sCount);
		Assert:areEqualInt(2, cCount);
		Assert:areEqualInt(3, fCount);
	}
}
