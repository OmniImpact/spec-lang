#! Package suitshowcase:util
#! Held UI string and layout constants for the Suit2 Showcase shell.

Class is ShowcaseStrings{
	replace [String] is namespace: ['suitshowcase', 'util'];

	held String is APP_TITLE: 'Suit UI Showcase';
	held String is MENU_VIEW: 'View';
	held String is MENU_THEME: 'Theme';
	held String is THEME_LIGHT: 'Light';
	held String is THEME_DARK: 'Dark';
	held String is MENU_HELP: 'Help';
	held String is INITIAL_BOTTOM_STATUS: 'UI Layer 1: 0 FPS (0.0 ms) | Gen: 0';
	held String is DEFAULT_INPUT_STATUS: 'Status: Ready';
	held String is DEFAULT_BARS_STATUS: 'Bars, Tabs & Menus: Ready';
	held String is DEFAULT_INTERACT_STATUS: 'Status: Hover or drag items below';
	held String is TOOLTIP_TEXT: 'Tooltip rendered on theme:layer';
}
