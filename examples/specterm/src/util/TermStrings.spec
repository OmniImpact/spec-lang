#! Package specterm:util
#! Shared UI strings and formatting helpers for [SpecTerm].

Class is TermStrings{
	replace [String] is namespace: ['specterm', 'util'];

	held String is APP_TITLE: 'SpecTerm';
	held String is APP_VERSION: '0.1.0';
	held String is APP_CONFIG_NAME: 'specterm';
	held String is SETTINGS_FILE: 'settings.json';

	held String is MENU_FILE: 'File';
	held String is MENU_NEW_SHELL: 'New Shell';
	held String is MENU_EXIT: 'Exit';
	held String is MENU_VIEW: 'View';
	held String is MENU_THEME: 'Theme';
	held String is MENU_THEME_LIGHT: 'Light';
	held String is MENU_THEME_DARK: 'Dark';
	held String is MENU_SCALE: 'Scale';
	held String is MENU_TEXT_SIZE: 'Text Size';
	held String is MENU_TEXT_SMALLER: 'Smaller';
	held String is MENU_TEXT_RESET: 'Reset (13pt)';
	held String is MENU_TEXT_LARGER: 'Larger';
	held String is MENU_HELP: 'Help';
	held String is MENU_ABOUT: 'About';

	held String is BTN_OK: 'OK';
	held String is BTN_RENAME: 'Rename';
	held String is BTN_CANCEL: 'Cancel';
	held String is MENU_RENAME_TAB: 'Rename';
	held String is RENAME_TAB_TITLE: 'Rename Tab';
	held String is RENAME_TAB_PLACEHOLDER: 'Tab name';
	held String is TAB_SHELL_PREFIX: 'Shell ';
	held String is STATUS_SCROLL_LOCK: 'Scroll Lock';
	held String is STATUS_INSERT: 'INS';
	held String is STATUS_OVERWRITE: 'OVR';
	held String is ABOUT_DESCRIPTION: 'Interactive VT100/ANSI terminal emulator built in pure Spec with Suit, Scrap, and POSIX Pty.';

	held String is KEY_THEME: 'theme';
	held String is KEY_SCALE: 'scale';
	held String is KEY_FONT_PT: 'fontPt';
	held String is VAL_DARK: 'dark';
	held String is VAL_LIGHT: 'light';

	## Formats the About dialog title.
	held Function of String is formatAboutTitle(){
		return "About {{TermStrings:APP_TITLE}}";
	}
}
