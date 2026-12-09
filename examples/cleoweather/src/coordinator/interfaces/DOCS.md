# `cleoweather:coordinator:interfaces` Symbol Guides

CIMV interface contract hoisted into [CleoSelectorView] and [CleoForecastView].

<!-- @before cleoweather:coordinator:interfaces:IWeatherCoordinator -->
`IWeatherCoordinator` decouples both Cleo views from `LocationLoader`, `Http`, `ForecastParser`, and selection state, exposing pre-formatted `MenuRow` / `ForecastRow` arrays and input validation methods.
<!-- @after cleoweather:coordinator:interfaces:IWeatherCoordinator -->
```spec
Class is CustomWeatherView{
	IWeatherCoordinator is coord;

	Function is printMenu(){
		local Array of MenuRow is rows: coord:stateMenuRows();
		local String is err: coord:trySelectStateInput(input: 'CA');
	}
}
```
<!-- @end -->
