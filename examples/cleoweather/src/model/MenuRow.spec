#! Package cleoweather:model
#! Formatted menu row model for [CleoSelectorView].

## Immutable display row pairing primary [text] with optional right-aligned [rightText].
Form is MenuRow{
	replace [String] is namespace: ['cleoweather', 'model'];

	String is text: '';
	String is rightText: '';
}
