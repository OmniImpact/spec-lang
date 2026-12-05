#! Package suitshowcase:util
#! Shared numeric layout, window, and control constants for Suit2 Showcase.

Class is ShowcaseNumerics{
	replace [String] is namespace: ['suitshowcase', 'util'];

	held Int is WINDOW_MIN_WIDTH_PX: 720;
	held Int is WINDOW_MIN_HEIGHT_PX: 480;

	held Float is SIDEBAR_PAD_PT: 8.0;
	held Float is SIDEBAR_WIDTH_PT: 165.0;
	held Float is SIDEBAR_MIN_WIDTH_PT: 100.0;
	held Float is SIDEBAR_MAX_WIDTH_PT: 360.0;
	held Float is CONTENT_MIN_WIDTH_PT: 200.0;
	held Float is SPLIT_SPACING_PT: 4.0;

	held Float is STATUS_BAR_PAD_X_PT: 12.0;
	held Float is STATUS_BAR_PAD_Y_PT: 5.0;
	held Float is STATUS_FONT_MULT: 0.9;

	held Float is ABOUT_MIN_WIDTH_PT: 340.0;
	held Float is ABOUT_MIN_HEIGHT_PT: 220.0;
	held Float is ABOUT_PAD_PT: 20.0;
	held Float is ABOUT_GAP_PT: 10.0;
	held Float is ABOUT_ICON_SIZE_PT: 64.0;
	held Float is ABOUT_TITLE_MULT: 1.15;
	held Float is ABOUT_DESC_MAX_WIDTH_PT: 360.0;
	held Float is ABOUT_OK_PAD_X_PT: 18.0;

	held Float is PROGRESS_DEFAULT_LEVEL: 65.0;
	held Float is PROGRESS_DEFAULT_NORM: 0.65;
	held Float is PROGRESS_MAX_LEVEL: 100.0;
	held Float is STEPPED_DEFAULT_LEVEL: 4.0;
	held Float is STEPPED_DEFAULT_NORM: 0.4;
	held Float is STEPPED_MAX_LEVEL: 10.0;
	held Float is SPEED_DEFAULT_MULT: 1.0;
}
