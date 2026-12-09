# `cleoweather:util` Symbol Guides

Centralized configuration, temperature thresholds, and ANSI 256-color constants for CleoWeather.

<!-- @before cleoweather:util:CleoWeatherConstants -->
`CleoWeatherConstants` stores `locations.json` fallback paths, state-grid column count, warm/cool Fahrenheit thresholds, and Cleo palette codes as `held` members.
<!-- @after cleoweather:util:CleoWeatherConstants -->
```spec
local String is defaultPath: CleoWeatherConstants:DEFAULT_LOCATIONS_PATH;
local Int is cols: CleoWeatherConstants:STATE_MENU_COLUMNS;
```
<!-- @end -->
