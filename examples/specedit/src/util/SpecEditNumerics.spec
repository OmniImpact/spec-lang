#! Package specedit:util
#! Centralized layout metrics, dialog dimensions, and settings bounds/defaults for SpecEdit.

Class is SpecEditNumerics{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Application window
	held Int is WINDOW_MIN_WIDTH_PX: 500;
	held Int is WINDOW_MIN_HEIGHT_PX: 300;
	held Float is WINDOW_SCREEN_WIDTH_RATIO: 0.80;
	held Float is WINDOW_SCREEN_HEIGHT_RATIO: 0.90;

	## Main editor workspace layout
	held Float is FILE_TREE_WIDTH_PT: 132.0;
	held Float is FILE_TREE_MIN_WIDTH_PT: 100.0;
	held Float is FILE_TREE_MAX_WIDTH_PT: 480.0;
	held Float is EDITOR_MIN_WIDTH_PT: 200.0;
	held Float is SPLIT_SPACING_PT: 6.0;
	held Float is WELCOME_BTN_GAP_PT: 14.0;

	## About dialog
	held Float is ABOUT_ICON_SIZE_PT: 48.0;
	held Float is ABOUT_GAP_PT: 8.0;
	held Float is ABOUT_PAD_PT: 20.0;

	## Settings dialog shell
	held Float is SETTINGS_WIDTH_PT: 580.0;
	held Float is SETTINGS_HEIGHT_PT: 400.0;
	held Float is SETTINGS_MIN_WIDTH_PT: 480.0;
	held Float is SETTINGS_MIN_HEIGHT_PT: 320.0;
	held Float is SETTINGS_NAV_WIDTH_PT: 96.0;
	held Float is SETTINGS_NAV_HEIGHT_PT: 24.0;
	held Float is SETTINGS_SIDEBAR_GAP_PT: 4.0;
	held Float is SETTINGS_COLUMNS_GAP_PT: 6.0;
	held Float is SETTINGS_FOOTER_GAP_PT: 8.0;
	held Float is SETTINGS_CLOSE_WIDTH_PT: 72.0;
	held Float is SETTINGS_CLOSE_HEIGHT_PT: 24.0;
	held Float is SETTINGS_ROOT_GAP_PT: 8.0;
	held Float is SETTINGS_DIALOG_PAD_SCALE: 1.5;

	## Settings sections & controls
	held Float is SECTION_GAP_PT: 10.0;
	held Float is SECTION_HEADER_GAP_PT: 8.0;
	held Float is GRID_COL_GAP_PT: 12.0;
	held Float is GRID_ROW_GAP_PT: 8.0;
	held Float is INTERFACE_ROW_GAP_PT: 10.0;
	held Float is LABEL_PAIR_GAP_PT: 1.0;
	held Float is CONTROL_ROW_GAP_PT: 6.0;

	held Float is THEME_OPT_MIN_WIDTH_PT: 64.0;
	held Float is ZOOM_OPT_MIN_WIDTH_PT: 46.0;
	held Float is RESET_ALL_BTN_WIDTH_PT: 68.0;
	held Float is RESET_BTN_WIDTH_PT: 48.0;
	held Float is NUMBER_INPUT_MIN_WIDTH_PT: 100.0;

	held Float is PIN_CURRENT_BTN_WIDTH_PT: 110.0;
	held Float is ADD_LOCATION_BTN_WIDTH_PT: 96.0;
	held Float is PINNED_FRAME_PAD_PT: 4.0;
	held Float is PINNED_TEXT_PT: 14.0;
	held Int is PINNED_MIN_FONT_PX: 10;
	held Float is PINNED_ROW_PAD_MULT: 1.75;
	held Int is PINNED_MIN_ROW_PX: 24;
	held Float is PINNED_REMOVE_WIDTH_PT: 68.0;
	held Int is PINNED_REMOVE_MIN_HEIGHT_PX: 16;

	## Typography & zoom bounds / defaults
	held Float is DOC_DELTA_DEFAULT_PT: 0.0;
	held Float is DOC_DELTA_MIN_PT: -6.0;
	held Float is DOC_DELTA_MAX_PT: 16.0;
	held Float is FONT_STEP_PT: 1.0;

	held Int is DEFAULT_UI_ZOOM_PCT: 100;
	held Int is DEFAULT_ZOOM_PRESET_IDX: 1;
	held Int is KEY_F3: 292;
	held Int is FILE_MONITOR_INTERVAL_MS: 500;
	held Int is TREE_MONITOR_INTERVAL_MS: 2000;

	## Undo history bounds / default
	held Int is UNDO_LIMIT_DEFAULT: 200;
	held Int is UNDO_LIMIT_MIN: 10;
	held Int is UNDO_LIMIT_MAX: 1000;
	held Int is UNDO_LIMIT_STEP: 25;

	held Function of Array of Int is zoomPresets(){
		return Array([70, 100, 115, 130]);
	}
}
