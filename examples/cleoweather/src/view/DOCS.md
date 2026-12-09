# `cleoweather:view` Symbol Guides

Pure CIMV `Cleo` terminal views for state/city selection and live forecast display.

<!-- @before cleoweather:view:CleoSelectorView -->
`CleoSelectorView` renders multi-column state menus and city lists from `IWeatherCoordinator` and prompts stdin until a valid selection (or empty default) is entered.
<!-- @after cleoweather:view:CleoSelectorView -->
```spec
local CleoSelectorView is selector: (coord: coord);
selector:chooseState();
selector:chooseCity();
```
<!-- @end -->

<!-- @before cleoweather:view:CleoForecastView -->
`CleoForecastView` displays an animated `Cleo` request throbber while `IWeatherCoordinator:fetchAndApply(scope:)` runs, then resolves the status badge and prints `ForecastRow` entries.
<!-- @after cleoweather:view:CleoForecastView -->
```spec
local CleoForecastView is forecastView: (coord: coord);
forecastView:show();
```
<!-- @end -->
