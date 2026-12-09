#! Package cleoweather:model
#! Parsed NWS forecast response containing update timestamp, periods, and optional error message.

## Holds the parsed NWS forecast periods, update timestamp, and any parse error message.
Class is ForecastReport{
	replace [String] is namespace: ['cleoweather', 'model'];

	merge [[String]] is using: [
		['cleoweather', 'model', ForecastPeriod]
	];

	String is updatedAt: '';
	[ForecastPeriod] is periods: [];
	String is errorMessage: '';

	## Returns `true` when parsing succeeded with no [errorMessage].
	##
	## @return: `true` if [errorMessage] is empty.
	Function of Boolean is isOk(){ errorMessage == '' }
}
