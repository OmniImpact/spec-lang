# `cleoweather:coordinator` Symbol Guides

Coordinator layer managing US state/city selection, async NWS HTTP requests, and formatted forecast rows.

<!-- @before cleoweather:coordinator:WeatherCoordinator:runFlow -->
Routes execution between missing-locations reporting, interactive state/city selection, and forecast rendering based on optional `--state` and `--city` CLI arguments.
<!-- @after cleoweather:coordinator:WeatherCoordinator:runFlow -->
```spec
local WeatherCoordinator is coord: ();
local CleoSelectorView is selector: (coord: coord);
local CleoForecastView is forecastView: (coord: coord);
coord:runFlow(
	stateArg: 'NC',
	cityArg: 'Raleigh',
	onMissingLocations: selector:showMissingLocations,
	onChooseState: selector:chooseState,
	onChooseCity: selector:chooseCity,
	onShowForecast: forecastView:show
);
```
<!-- @end -->

<!-- @before cleoweather:coordinator:WeatherCoordinator:fetchAndApply -->
Executes an async `base:net:Http:get` inside `ThreadScope`, awaits the `Result[HttpResponse, HttpError]`, parses the JSON payload via [ForecastParser], and updates `FetchStatus` and `forecastRows()`.
<!-- @after cleoweather:coordinator:WeatherCoordinator:fetchAndApply -->
```spec
ThreadScope:open(
	body: local Function(ThreadScope is scope){
		coord:fetchAndApply(scope: scope);
		local Array of ForecastRow is rows: coord:forecastRows();
	},
	onError: local Function of Boolean(SpecError is _err){ false }
);
```
<!-- @end -->
