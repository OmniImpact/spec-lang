#! Package cleoweather:model
#! Formatted forecast display row model for [CleoForecastView].

## Display row carrying pre-formatted [text], [rightText], ANSI [colorCode], and [bold] flag.
Class is ForecastRow{
	replace [String] is namespace: ['cleoweather', 'model'];

	String is text: '';
	String is rightText: '';
	Int is colorCode: 250;
	Boolean is bold: false;
}
