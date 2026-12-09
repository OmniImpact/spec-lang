#! Package cleoweather:model
#! Single NWS forecast period (e.g., Today, Tonight, Wednesday).

## Represents one time period from an NWS `/gridpoints/.../forecast` response.
Class is ForecastPeriod{
	replace [String] is namespace: ['cleoweather', 'model'];

	String is name: '';
	Int is temperature: 0;
	String is temperatureUnit: 'F';
	String is windSpeed: '';
	String is windDirection: '';
	String is shortForecast: '';

	## Returns a one-line summary (`<name>: <temp>°<unit> · <shortForecast>`).
	##
	## @return: Formatted period summary string.
	Function of String is summaryText(){ "{{name}}: {{temperature}}°{{temperatureUnit}} · {{shortForecast}}" }

	## Returns a formatted wind description, or empty string when [windSpeed] is absent.
	##
	## @return: Wind summary string (e.g. `Wind NE 5 mph`), or `''`.
	Function of String is windText(){
		if { windSpeed == '' } then { return ''; }
		if { windDirection == '' } then { return "Wind {{windSpeed}}"; }
		return "Wind {{windDirection}} {{windSpeed}}";
	}
}
