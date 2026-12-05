#! Package suitshowcase:util
#! Held UI string constants for the Suit2 Showcase shell and pages.

Class is ShowcaseStrings{
	replace [String] is namespace: ['suitshowcase', 'util'];

	held String is APP_TITLE: 'Suit UI Showcase';
	held String is APP_VERSION: 'v0.1.0';
	held String is ABOUT_TITLE_PREFIX: 'About ';
	held String is ABOUT_DESCRIPTION: 'Suit2 3-layer multi-threaded showcase with Fabric materials, procedural fills, FocusNav, and offscreen Vulkan 3D.';
	held String is BTN_OK: 'OK';

	held String is MENU_VIEW: 'View';
	held String is MENU_VIEW_SHORTCUT: 'Alt+V';
	held String is MENU_THEME: 'Theme';
	held String is THEME_LIGHT: 'Light';
	held String is THEME_LIGHT_SHORTCUT: 'Ctrl+L';
	held String is THEME_DARK: 'Dark';
	held String is THEME_DARK_SHORTCUT: 'Ctrl+D';
	held String is MENU_KEY_HINTS: 'Menu Bar Key Hints';
	held String is MENU_HELP: 'Help';
	held String is MENU_HELP_SHORTCUT: 'Alt+H';
	held String is MENU_ABOUT: 'About';
	held String is MENU_ABOUT_SHORTCUT: 'Ctrl+A';

	held String is INITIAL_BOTTOM_STATUS: 'UI Layer 1: 0 FPS (0.0 ms) | Gen: 0';
	held String is INITIAL_PROGRESS_ECHO: 'Level: 65%  |  Step: 4 / 10';
	held String is INITIAL_TASK_PROGRESS: 'Task 65% complete';
	held String is INITIAL_STEP_LABEL: 'Step 4 / 10';
	held String is DEFAULT_INPUT_STATUS: 'Status: Ready';
	held String is DEFAULT_BARS_STATUS: 'Bars, Tabs & Menus: Ready';
	held String is DEFAULT_INTERACT_STATUS: 'Status: Hover or drag items below';
	held String is TOOLTIP_TEXT: 'Tooltip rendered on theme:layer';
}
