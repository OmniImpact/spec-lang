# `cleoweather:model` Symbol Guides

Domain models, JSON parsers, and bundled location loader for CleoWeather.

<!-- @before cleoweather:model:LocationLoader:loadStates -->
Reads `locations.json` from the working directory, repository path, or embedded `SPECBNDL` bundle and parses all 50 US states and their cities into `[StateGroup]`.
<!-- @after cleoweather:model:LocationLoader:loadStates -->
```spec
local LocationLoader is loader: ();
local [StateGroup] is states: loader:loadStates();
```
<!-- @end -->

<!-- @before cleoweather:model:ForecastParser:parseResult -->
Parses an NWS `/gridpoints/.../forecast` JSON payload into `Result[ForecastReport, JsonError]`, propagating malformed JSON errors with `:try()`.
<!-- @after cleoweather:model:ForecastParser:parseResult -->
```spec
local ForecastParser is parser: ();
local ForecastReport is report: parser:parse(rawJson: responseBody);
if { report:isOk() } then {
	# Consume report:updatedAt and report:periods
}
```
<!-- @end -->
