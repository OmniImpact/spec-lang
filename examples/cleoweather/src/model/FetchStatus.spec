#! Package cleoweather:model
#! Fetch lifecycle states for NWS forecast requests.

## Represents the outcome state of an NWS forecast fetch and parse cycle.
Enum is FetchStatus{
	replace [String] is namespace: ['cleoweather', 'model'];

	PENDING,
	OK,
	HTTP_ERROR,
	PARSE_ERROR
}
