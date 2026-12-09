#! Package cleoweather
#! Composition root for CleoWeather: two-step US state & city NWS forecast viewer using Cleo + CIMV.

## Entry point wiring CLI flags, [WeatherCoordinator], [CleoSelectorView], and [CleoForecastView].
Class is CleoWeather{
	replace [String] is namespace: ['cleoweather'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['cleoweather', 'coordinator', WeatherCoordinator],
		['cleoweather', 'view', [CleoForecastView, CleoSelectorView]]
	];

	## Parses CLI flags (`--state`, `--city`) and runs the selection and forecast flow.
	##
	## @param _args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is _args){
		local Cli is cli: Cli():parseOrExit();
		local WeatherCoordinator is coord: ();
		local CleoSelectorView is selector: (coord: coord);
		local CleoForecastView is forecastView: (coord: coord);

		coord:runFlow(
			stateArg: cli:getString(name: 'state'),
			cityArg: cli:getString(name: 'city'),
			onMissingLocations: selector:showMissingLocations,
			onChooseState: selector:chooseState,
			onChooseCity: selector:chooseCity,
			onShowForecast: forecastView:show
		);
	}
}
