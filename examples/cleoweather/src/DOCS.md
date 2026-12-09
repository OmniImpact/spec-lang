# `cleoweather` Symbol Guides

Composition root for the CleoWeather interactive US forecast viewer.

<!-- @before cleoweather:CleoWeather -->
`CleoWeather` parses `--state` and `--city` via `base:cli:Cli` (`cli.json`), creates [WeatherCoordinator], [CleoSelectorView], and [CleoForecastView], and delegates flow orchestration to `coord:runFlow(...)`.
<!-- @after cleoweather:CleoWeather -->
```bash
bin/specbuild examples/cleoweather/cleoweather.json
bin/cleoweather --state=CA --city="San Francisco"
```
<!-- @end -->
