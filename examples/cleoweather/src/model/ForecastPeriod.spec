#! Package cleoweather:model
#! Single NWS forecast period (e.g., Today, Tonight, Wednesday).

Class is ForecastPeriod{
	replace [String] is namespace: ['cleoweather', 'model'];

	String is name: '';
	Int is temperature: 0;
	String is temperatureUnit: 'F';
	String is windSpeed: '';
	String is windDirection: '';
	String is shortForecast: '';

	Function of String is summaryText(){ "{{name}}: {{temperature}}°{{temperatureUnit}} · {{shortForecast}}" }

	Function of String is windText(){
		if { windSpeed == '' } then { return ''; }
		if { windDirection == '' } then { return "Wind {{windSpeed}}"; }
		return "Wind {{windDirection}} {{windSpeed}}";
	}
}
