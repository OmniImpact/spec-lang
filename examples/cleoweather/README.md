# CleoWeather

Interactive two-step US state & city National Weather Service forecast viewer built with `base:cleo`, async `base:net:Http`, and `base:data:Json`.

## Highlights

- Bundled `locations.json` loaded via `base:sys:Bundle` / `File`.
- Typed `Result`/`SpecError` JSON and HTTP error handling (`ForecastParser`, `WeatherViewModel`).
- Live throbber and styled forecast table in `CleoForecastView`.

## Build, Run & Test

```bash
bin/specbuild examples/cleoweather/cleoweather.json
bin/cleoweather --state=CA --city="San Francisco"
bin/specunit --spec=bin/spec --tests=examples/cleoweather/tests
```
