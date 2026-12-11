#! Package specwidgets:util
#! Centralized numeric constants for Spectacular Widgets.

## Holds layout dimensions, zoom bounds, and default colors.
Class is SpecWidgetsConsts{
	replace [String] is namespace: ['specwidgets', 'util'];

	held Int is DEFAULT_WIN_WIDTH: 1180;
	held Int is DEFAULT_WIN_HEIGHT: 760;
	held Int is MIN_WIN_WIDTH: 820;
	held Int is MIN_WIN_HEIGHT: 560;
	held Int is CONTROLLER_WIN_WIDTH: 380;
	held Int is CONTROLLER_WIN_HEIGHT: 420;

	held Float is LEFT_PANEL_WIDTH_PT: 210.0;
	held Float is RIGHT_PANEL_WIDTH_PT: 330.0;
	held Float is BOTTOM_BAR_HEIGHT_PT: 40.0;
	held Float is PANEL_PAD_PT: 8.0;
	held Float is SECTION_GAP_PT: 8.0;
	held Float is ROW_GAP_PT: 6.0;

	held Float is ZOOM_MIN: 0.25;
	held Float is ZOOM_MAX: 4.0;
	held Float is ZOOM_STEP: 0.25;
	held Float is ZOOM_DEFAULT: 1.0;

	held Int is MAX_RECENT_FILES: 8;
	held Int is IPC_POLL_MS: 60;

	held Int is COLOR_CANVAS_OUTSIDE: -14868698;
	held Int is COLOR_WIDGET_PAPER: -14078916;
	held Int is COLOR_GRID_LINE: -13420732;
	held Int is COLOR_WIDGET_FRAME: -9868951;
	held Int is COLOR_SELECTION: -12541697;
}
