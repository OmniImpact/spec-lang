#! Package specifide:util
#! Shared UI labels, dimensions, and configuration constants for `specifide`.

## Constant strings and layout metrics for `specifide`.
Class is IdeConstants{
	replace [String] is namespace: ['specifide', 'util'];

	held String is APP_TITLE: 'Specified';
	held String is APP_SUBTITLE: 'Specified — the Spec IDE';
	held String is CONFIG_APP_NAME: 'specifide';
	held String is RECENT_CONFIG_FILE: 'recent.json';
	held String is LAYOUT_CONFIG_FILE: 'layout.json';

	held Int is DEFAULT_WIDTH: 1080;
	held Int is DEFAULT_HEIGHT: 720;

	held String is BTN_NEW_PROJECT: 'New Project...';
	held String is BTN_OPEN_PROJECT: 'Open Project...';
	held String is RECENT_HEADER: 'Recent Projects';
	held String is NO_RECENT_TEXT: 'No recent projects yet. Open or create a directory to begin.';
	held String is REMOVE_RECENT_LABEL: 'Remove from Recent Projects';
}
