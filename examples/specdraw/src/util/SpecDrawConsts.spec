#! Package specdraw:util
#! Shared numeric constants for SpecDraw.

## Application-wide layout and document constants.
Class is SpecDrawConsts{
	replace [String] is namespace: ['specdraw', 'util'];

	held Int is DEFAULT_WIN_WIDTH: 1200;
	held Int is DEFAULT_WIN_HEIGHT: 760;
	held Int is MIN_WIN_WIDTH: 820;
	held Int is MIN_WIN_HEIGHT: 540;

	held Float is LEFT_PANEL_WIDTH_PT: 220.0;
	held Float is RIGHT_PANEL_WIDTH_PT: 250.0;
	held Float is PANEL_MIN_WIDTH_PT: 140.0;
	held Float is PANEL_MAX_WIDTH_PT: 420.0;
	held Float is SUB_PANEL_MIN_HEIGHT_PT: 100.0;

	held Int is MAX_RECENT_FILES: 10;
	held Int is MAX_UNDO_STEPS: 50;
	held Int is DEFAULT_DOC_WIDTH: 800;
	held Int is DEFAULT_DOC_HEIGHT: 600;
	held Int is MAX_DOC_DIM: 16384;
	held Int is MIN_GRID_SPACING: 4;
	held Int is MAX_GRID_SPACING: 256;
	held Int is MAX_BORDER_WIDTH: 64;
	held Int is MAX_CORNER_RADIUS: 512;
	held Int is CANVAS_PAD_PX: 32;
	held Int is HANDLE_RADIUS_PX: 4;
	held Int is HANDLE_HIT_PX: 7;
	held Int is MIN_SHAPE_SIZE_PX: 4;
	held Float is BEZIER_CIRCLE_KAPPA: 0.5522847498;

	held Int is COLOR_CANVAS_SURROUND: 0xFF1E1E22;
	held Int is COLOR_CANVAS_BG: 0xFFFFFFFF;
	held Int is COLOR_CANVAS_BORDER: 0xFF3E3E46;
	held Int is COLOR_OVERLAY_ACCENT: 0xFF3898FF;
	held Int is COLOR_HANDLE_FILL: 0xFFFFFFFF;
	held Int is COLOR_DRAFT_STROKE: 0xFF3898FF;
	held Int is COLOR_DRAFT_FILL: 0x333898FF;
}
