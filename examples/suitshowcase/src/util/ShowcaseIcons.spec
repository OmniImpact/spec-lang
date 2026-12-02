#! Package suitshowcase:util
#! Shared inline SVG icon and vector constants for the Suit2 Showcase.

Class is ShowcaseIcons{
	replace [String] is namespace: ['suitshowcase', 'util'];

	held String is COPY_SVG: "<svg viewBox=\"0 0 16 16\"><rect x=\"5\" y=\"5\" width=\"8\" height=\"9\" rx=\"1.2\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\"/><path d=\"M3 11V3.2C3 2.5 3.5 2 4.2 2H10\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\" stroke-linecap=\"round\"/></svg>";
	held String is PASTE_SVG: "<svg viewBox=\"0 0 16 16\"><rect x=\"3\" y=\"3.5\" width=\"10\" height=\"10.5\" rx=\"1.2\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\"/><rect x=\"5.5\" y=\"1.5\" width=\"5\" height=\"2.8\" rx=\"0.8\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.3\"/><path d=\"M5.5 7.5h5M5.5 10.2h3.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.3\" stroke-linecap=\"round\"/></svg>";
	held String is STAR_SVG: "<svg viewBox=\"0 0 16 16\"><path d=\"M8 1.5 L10 5.6 L14.5 6.2 L11.2 9.4 L12 13.9 L8 11.7 L4 13.9 L4.8 9.4 L1.5 6.2 L6 5.6 Z\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\" stroke-linejoin=\"round\"/></svg>";
	held String is GEAR_SVG: "<svg viewBox=\"0 0 16 16\"><circle cx=\"8\" cy=\"8\" r=\"2.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\"/><path d=\"M8 1.5 V3.2 M8 12.8 V14.5 M1.5 8 H3.2 M12.8 8 H14.5 M3.4 3.4 L4.6 4.6 M11.4 11.4 L12.6 12.6 M12.6 3.4 L11.4 4.6 M4.6 11.4 L3.4 12.6\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\" stroke-linecap=\"round\"/></svg>";
	held String is SEARCH_SVG: "<svg viewBox=\"0 0 16 16\"><circle cx=\"7\" cy=\"7\" r=\"4.2\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.4\"/><path d=\"M10.2 10.2 L14 14\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.6\" stroke-linecap=\"round\"/></svg>";
	held String is COLOR_BADGE_SVG: "<svg viewBox=\"0 0 24 24\"><rect x=\"2\" y=\"2\" width=\"20\" height=\"20\" rx=\"4\" fill=\"#3b82f6\"/><circle cx=\"12\" cy=\"12\" r=\"5\" fill=\"#f59e0b\"/></svg>";
	held String is FILLED_STAR_SVG: "<svg viewBox=\"0 0 24 24\"><path d=\"M12 2 L15.1 8.3 L22 9.3 L17 14.2 L18.2 21 L12 17.8 L5.8 21 L7 14.2 L2 9.3 L8.9 8.3 Z\" fill=\"#ffffff\"/></svg>";
	held String is APP_ICON_SVG: "<svg viewBox=\"0 0 24 24\"><rect x=\"2\" y=\"2\" width=\"20\" height=\"20\" rx=\"4\" fill=\"#2a3346\" stroke=\"#64d2ff\" stroke-width=\"1.6\"/><rect x=\"5\" y=\"5\" width=\"14\" height=\"3.5\" rx=\"1\" fill=\"#64d2ff\"/><rect x=\"5\" y=\"10.5\" width=\"5.5\" height=\"8.5\" rx=\"1\" fill=\"#8fa8c8\"/><rect x=\"12.5\" y=\"10.5\" width=\"6.5\" height=\"3.5\" rx=\"1\" fill=\"#e8edf5\"/><rect x=\"12.5\" y=\"15.5\" width=\"6.5\" height=\"3.5\" rx=\"1\" fill=\"#64d2ff\"/></svg>";
	held String is CALENDAR_SVG: "<svg viewBox=\"0 0 16 16\"><rect x=\"2\" y=\"3\" width=\"12\" height=\"11\" rx=\"1.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.5\"/><path d=\"M2 6.5h12M5 1.5v2.5M11 1.5v2.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.5\" stroke-linecap=\"round\"/></svg>";
}
