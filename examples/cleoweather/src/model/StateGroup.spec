#! Package cleoweather:model
#! US state entry containing major cities and their NWS grid coordinates.

## Represents a US state with its 2-letter [code], full [name], and [cities].
Class is StateGroup{
	replace [String] is namespace: ['cleoweather', 'model'];

	merge [[String]] is using: [
		['cleoweather', 'model', CityLocation]
	];

	String is code: '';
	String is name: '';
	[CityLocation] is cities: [];

	## Returns a formatted `<code> - <name>` label for this state.
	##
	## @return: State display label.
	Function of String is displayLabel(){ "{{code}} - {{name}}" }
}
