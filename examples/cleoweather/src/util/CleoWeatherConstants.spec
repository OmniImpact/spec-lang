#! Package cleoweather:util
#! Centralized configuration, temperature thresholds, and ANSI color constants for CleoWeather.

## Holds configuration defaults, grid layout constants, temperature thresholds, and ANSI 256-color codes.
Class is CleoWeatherConstants{
	replace [String] is namespace: ['cleoweather', 'util'];

	## Locations data defaults and layout.
	held String is DEFAULT_LOCATIONS_PATH: 'locations.json';
	held String is REPO_LOCATIONS_PATH: 'examples/cleoweather/locations.json';
	held Int is STATE_MENU_COLUMNS: 5;

	## Temperature thresholds (Fahrenheit) for forecast color coding.
	held Int is TEMP_WARM_F: 80;
	held Int is TEMP_COOL_F: 40;

	## ANSI 256-color palette codes for Cleo sections and status badges.
	held Int is COLOR_TITLE_FG: 255;
	held Int is COLOR_TITLE_BG: 24;
	held Int is COLOR_BORDER: 33;
	held Int is COLOR_DIVIDER: 237;
	held Int is COLOR_REQ_TITLE: 254;
	held Int is COLOR_REQ_BG: 237;
	held Int is COLOR_REQ_TEXT: 252;
	held Int is COLOR_STATE_TITLE: 159;
	held Int is COLOR_STATE_BG: 23;
	held Int is COLOR_CITY_TITLE: 120;
	held Int is COLOR_CITY_BG: 22;
	held Int is COLOR_MENU_FG: 252;
	held Int is COLOR_MENU_ROW: 195;
	held Int is COLOR_BODY_FG: 250;
	held Int is COLOR_META_FG: 245;
	held Int is COLOR_ERROR_FG: 203;
	held Int is COLOR_OK_FG: 82;
	held Int is COLOR_WARM_FG: 215;
	held Int is COLOR_COOL_FG: 117;
	held Int is COLOR_MILD_FG: 120;
}
