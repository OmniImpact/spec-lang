#! Package specdraw:util
#! User-facing UI strings for SpecDraw.

## Shared UI string constants.
Class is SpecDrawStrings{
	replace [String] is namespace: ['specdraw', 'util'];

	held String is APP_TITLE: 'SpecDraw';
	held String is WELCOME_TITLE: 'Welcome to SpecDraw';
	held String is WELCOME_SUBTITLE: 'Create a new drawing or open a recent document.';
	held String is RECENT_EMPTY: 'No recent drawings';

	held String is MENU_FILE: 'File';
	held String is MENU_EDIT: 'Edit';
	held String is MENU_VIEW: 'View';
	held String is MENU_DOCUMENT: 'Document';
	held String is MENU_HELP: 'Help';

	held String is ITEM_NEW: 'New Drawing';
	held String is ITEM_OPEN: 'Open...';
	held String is ITEM_OPEN_RECENT: 'Open Recent';
	held String is ITEM_WELCOME: 'Welcome Screen...';
	held String is ITEM_SAVE: 'Save';
	held String is ITEM_SAVE_AS: 'Save As...';
	held String is ITEM_EXPORT_SVG: 'Export SVG...';
	held String is ITEM_CLOSE_TAB: 'Close Tab';
	held String is ITEM_QUIT: 'Quit';
	held String is ITEM_UNDO: 'Undo';
	held String is ITEM_REDO: 'Redo';
	held String is ITEM_CUT: 'Cut';
	held String is ITEM_COPY: 'Copy';
	held String is ITEM_PASTE: 'Paste';
	held String is ITEM_THEME: 'Theme';
	held String is ITEM_THEME_LIGHT: 'Light Theme';
	held String is ITEM_THEME_DARK: 'Dark Theme';
	held String is ITEM_QUALITY: 'Quality';
	held String is ITEM_QUALITY_LOW: 'Low';
	held String is ITEM_QUALITY_MEDIUM: 'Medium';
	held String is ITEM_QUALITY_HIGH: 'High';
	held String is ITEM_PAGE: 'Page';
	held String is ITEM_ABOUT: 'About SpecDraw';

	held String is PALETTE_BASIC: 'Default';
	held String is BTN_EDIT: 'Edit';
	held String is BTN_FIT: 'Fit';
	held String is PROP_EMPTY_HINT: 'Open or create a document.';
	held String is PROP_PAGE_HEADER: 'Page';
	held String is PROP_SHAPE_HEADER: 'Shape';
	held String is PROP_WIDTH: 'Width';
	held String is PROP_HEIGHT: 'Height';
	held String is PROP_UNITS: 'Units';
	held String is PROP_BACKGROUND: 'Background';
	held String is PROP_GRID_SHOW: 'Show Grid';
	held String is PROP_GRID_SNAP: 'Snap to Grid';
	held String is PROP_GRID_SPACING: 'Grid Spacing';
	held String is PROP_FILL_COLOR: 'Fill';
	held String is PROP_FILL_COLOR2: 'Fill 2';
	held String is PROP_FILL_MODE: 'Fill Mode';
	held String is PROP_GRAD_ANGLE: 'Angle';
	held String is PROP_CORNER_RADIUS: 'Corner Radius';
	held String is PROP_BORDER_COLOR: 'Border';
	held String is PROP_BORDER_WIDTH: 'Thickness';
	held String is PROP_TEXT_CONTENT: 'Text';
	held String is PROP_FONT_SIZE: 'Size';
	held String is PROP_TEXT_BOLD: 'Bold';
	held String is PROP_TEXT_ITALIC: 'Italic';
	held String is PROP_TEXT_MONO: 'Mono';
	held String is PROP_TEXT_ALIGN: 'Align';
	held String is ALIGN_LEFT: 'Left';
	held String is ALIGN_CENTER: 'Center';
	held String is ALIGN_RIGHT: 'Right';
	held String is FILL_SOLID: 'Solid';
	held String is FILL_LINEAR: 'Linear';
	held String is FILL_RADIAL: 'Radial';
	held String is FILL_CONICAL: 'Conical';
	held String is UNIT_PIXELS: 'Pixels (px)';
	held String is UNIT_POINTS: 'Points (pt)';

	held String is PANEL_TOOLBOX: 'Toolbox';
	held String is PANEL_LAYERS: 'Layers';
	held String is PANEL_PROPERTIES: 'Properties';
	held String is PANEL_PALETTE: 'Palette';

	held String is TOOL_TOUCH: 'Touch';
	held String is TOOL_SELECT: 'Select';
	held String is TOOL_MANIPULATE: 'Manipulate';
	held String is TOOL_CIRCLE: 'Circle';
	held String is TOOL_RECTANGLE: 'Rectangle';
	held String is TOOL_POLYGON: 'Polygon';
	held String is TOOL_CURVE: 'Curve';
	held String is TOOL_IMAGE: 'Image';
	held String is TOOL_TEXT: 'Text';
	held String is TOOL_TEXT_BOX: 'Text Box';

	held String is CANVAS_PLACEHOLDER_TITLE: 'No Drawing Open';
	held String is CANVAS_PLACEHOLDER_HINT: 'Use File -> New Drawing or Open to start.';

	held String is UNTITLED_PREFIX: 'Untitled';
	held String is UNTITLED_FILENAME: 'drawing.sdraw';
	held String is UNTITLED_SVG_FILENAME: 'drawing.svg';

	held String is ABOUT_TITLE: 'About SpecDraw';
	held String is ABOUT_BODY: 'SpecDraw is a 2D vector drawing application built with Spec, Suit, Stitch, and Loom.';
	held String is DIALOG_OK: 'OK';
	held String is DIALOG_CLOSE: 'Close';
	held String is DIALOG_OPEN_TITLE: 'Open Drawing';
	held String is DIALOG_SAVE_TITLE: 'Save Drawing';
}
