# CleoWeather (`examples/cleoweather`)

Interactive two-step US state & city National Weather Service forecast viewer built with `base:cleo`, async `base:net:Http`, `base:data:Json`, and `base:sys:Bundle`.

## Architecture (CIMV)

- **Composition Root ([src/CleoWeather.spec](src/CleoWeather.spec)):** Parses CLI flags (`cli.json`) and wires `WeatherCoordinator` with `CleoSelectorView` and `CleoForecastView`.
- **Model ([src/model/](src/model/)):** `LocationLoader` (bundled `locations.json`), `StateGroup`, `CityLocation`, `ForecastParser` (`Result[ForecastReport, JsonError]`), `ForecastReport`, `ForecastPeriod`, `FetchStatus`, `MenuRow`, and `ForecastRow`.
- **Interface ([src/coordinator/interfaces/IWeatherCoordinator.spec](src/coordinator/interfaces/IWeatherCoordinator.spec)):** Cohesive contract hoisted into both views.
- **Coordinator ([src/coordinator/WeatherCoordinator.spec](src/coordinator/WeatherCoordinator.spec)):** Owns location selection, async `Http:get` execution, `FetchStatus` mapping, and pre-formatted menu/forecast rows.
- **Views ([src/view/](src/view/)):** Pure `CleoSelectorView` (two-step menu + prompt) and `CleoForecastView` (live throbber + forecast table).
- **Constants ([src/util/CleoWeatherConstants.spec](src/util/CleoWeatherConstants.spec)):** Centralized paths, layout columns, temperature thresholds, and ANSI palette codes.

## Build & Test

```bash
bin/specbuild examples/cleoweather/cleoweather.json
bin/specunit -t examples/cleoweather/tests
bin/speclint -t examples/cleoweather/src -t examples/cleoweather/tests
```

## Usage & CLI Options

```bash
cleoweather [options]
```

| Flag | Argument | Description |
|---|---|---|
| `-s`, `--state` | `state` | US state number, 2-letter abbreviation (e.g. `CA`), or full name |
| `-c`, `--city` | `city` | City number or name within the selected state |
| `-h`, `--help` | — | Show CLI usage and options |

### Examples

```bash
# 1. Interactive two-step selection (prompts for state, then city)
bin/cleoweather

# 2. Pre-select state, prompt only for city
bin/cleoweather --state=CA

# 3. Non-interactive forecast lookup for a specific state and city
bin/cleoweather --state=CA --city="San Francisco"
bin/cleoweather -s NC -c Raleigh
```

### Notes

- `locations.json` is bundled into `bin/cleoweather` via `SPECBNDL` (`cleoweather.json`), so the binary works from any directory.
- Forecast data is fetched live from `https://api.weather.gov/gridpoints/<office>/<x>,<y>/forecast` (requires network access).
