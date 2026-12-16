#! Package specwidgets:util
#! Centralized UI labels, menu titles, and constants for Spectacular Widgets.

## Holds all user-facing strings and identifiers for Spectacular Widgets.
Class is SpecWidgetsStrings{
	replace [String] is namespace: ['specwidgets', 'util'];

	held String is APP_TITLE: 'Spectacular Widgets';
	held String is CONTROLLER_TITLE: 'Widget Controller';
	held String is WIDGET_RUNNER_TITLE: 'Widget Preview';
	held String is UNTITLED_NAME: 'Untitled.json';

	held String is MENU_FILE: 'File';
	held String is MENU_EDIT: 'Edit';
	held String is MENU_HELP: 'Help';

	held String is ITEM_NEW: 'New Widget';
	held String is ITEM_OPEN: 'Open...';
	held String is ITEM_OPEN_RECENT: 'Open Recent';
	held String is ITEM_SAVE: 'Save';
	held String is ITEM_SAVE_AS: 'Save As...';
	held String is ITEM_EXIT: 'Exit';

	held String is ITEM_UNDO: 'Undo';
	held String is ITEM_REDO: 'Redo';
	held String is ITEM_COPY: 'Copy';
	held String is ITEM_PASTE: 'Paste';
	held String is ITEM_DUPLICATE: 'Duplicate';
	held String is ITEM_DELETE: 'Delete';

	held String is ITEM_ABOUT: 'About Spectacular Widgets';

	held String is BTN_ADD_SURFACE: 'Add Surface';
	held String is BTN_ADD_LINE: 'Add Line';
	held String is BTN_ADD_TEXT: 'Add Text';
	held String is BTN_RUN: 'Run';
	held String is BTN_CLOSE_RUN: 'Close';
	held String is BTN_ZOOM_IN: '+';
	held String is BTN_ZOOM_OUT: '-';

	held String is WIDGET_PROPERTIES_ITEM: 'Widget Properties';
	held String is WIDGET_VARIABLES_ITEM: 'Widget Variables';
	held String is VAR_NONE_OPTION: '(None)';
	held String is WELCOME_SUBTITLE: 'Design custom desktop widgets with surfaces, gradients, lines, and controllable text.';
	held String is RECENT_EMPTY: 'No recent widget files';

	held String is ABOUT_TITLE: 'About Spectacular Widgets';
	held String is ABOUT_BODY: "Spectacular Widgets (specwidgets)\n\n"
		. "Visual widget designer built in Spec with CIMV, Suit, Stitch, Fabric, and borderless transparent Run windows.";
	held String is DIALOG_OK: 'OK';

	held String is MODE_EDITOR: 'editor';
	held String is MODE_CONTROLLER: 'controller';
	held String is MODE_WIDGET: 'widget';
}
