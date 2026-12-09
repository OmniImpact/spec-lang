#! Package suitshape3d:util
#! Centralized window, viewport, FPS, and UI string constants for SuitShape3D.

## Holds layout dimensions, FPS/speed defaults, and menu/dialog strings as `held` constants.
Class is Shape3DConstants{
	replace [String] is namespace: ['suitshape3d', 'util'];

	## Window and viewport dimensions.
	held Int is WINDOW_WIDTH_PX: 800;
	held Int is WINDOW_HEIGHT_PX: 600;
	held Int is WINDOW_MIN_WIDTH_PX: 480;
	held Int is WINDOW_MIN_HEIGHT_PX: 360;
	held Float is VIEWPORT_WIDTH_PT: 640.0;
	held Float is VIEWPORT_HEIGHT_PT: 480.0;
	held Float is ABOUT_WIDTH_PT: 440.0;
	held Float is ABOUT_HEIGHT_PT: 160.0;
	held Float is ABOUT_PAD_PT: 18.0;
	held Float is ABOUT_GAP_PT: 10.0;
	held Float is ABOUT_DESC_MAX_WIDTH_PT: 360.0;
	held Float is ABOUT_TITLE_SCALE: 1.15;

	## Framerate, rotation speed, and FPS averaging constants.
	held Int is FPS_30: 30;
	held Int is FPS_60: 60;
	held Int is FPS_UNLOCKED: 0;
	held Int is SPEED_50: 50;
	held Int is SPEED_100: 100;
	held Int is SPEED_200: 200;
	held Int is FPS_WINDOW_MS: 200;
	held Float is FPS_EMA_PREV_WEIGHT: 0.6;
	held Float is FPS_EMA_CURR_WEIGHT: 0.4;

	## UI labels and tooltips.
	held String is DEFAULT_APP_NAME: 'SuitShape3D';
	held String is DEFAULT_VERSION: '0.1.0';
	held String is DEFAULT_DESCRIPTION: 'Minimal Vulkan 3D spinning cube example using Suit, Mold, and Scrap';
	held String is INITIAL_FPS_TEXT: 'FPS: --';
	held String is VIEWPORT_TOOLTIP: 'Spinning Vulkan 3D cube';
}
