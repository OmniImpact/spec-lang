#! Package specdocbrowser:util
#! Shared UI labels, initial Markdown copy, and status formatting helpers for [SpecDocBrowser].

Class is BrowserStrings{
	replace [String] is namespace: ['specdocbrowser', 'util'];

	held String is APP_TITLE: 'SpecDocBrowser';
	held String is APP_VERSION: '0.1.0';
	held String is INITIAL_NAV_TITLE: 'Welcome';
	held String is INITIAL_INDEX_SUMMARY: 'No project indexed';
	held String is INITIAL_STATUS: 'Ready — File -> Open Project to select a directory';
	held String is SEARCH_PLACEHOLDER: 'Search (Enter)...';

	held String is BTN_BACK: '← Back';
	held String is BTN_FORWARD: 'Forward →';
	held String is BTN_OPEN_PROJECT: 'Open Project...';
	held String is OPEN_PROJECT_DIALOG_TITLE: 'Open Project Directory';
	held String is INDEXING_TOOLTIP: 'Indexing project documentation...';
	held String is OPEN_SEARCH_TAB_TOOLTIP: 'Open search results in a new tab';
	held String is SEARCHING_LABEL: 'Searching...';
	held String is NO_MATCHES_LABEL: '(No matches)';
	held String is NO_SEARCH_RESULTS_TAB: 'No matching documents or symbols found.';
	held String is RECENT_PROJECTS_HEADER: 'Recent Projects';
	held String is NO_RECENT_PROJECTS: 'No recent projects yet.';
	held String is WELCOME_SUBTITLE: 'Open a Spec project or package directory to browse documentation, symbols, and guides.';

	held String is MENU_FILE: 'File';
	held String is MENU_OPEN_RECENT: 'Open Recent';
	held String is MENU_CLOSE_PROJECT: 'Close Project';
	held String is MENU_EMPTY: '(Empty)';
	held String is MENU_EXIT: 'Exit';
	held String is MENU_VIEW: 'View';
	held String is MENU_THEME: 'Theme';
	held String is MENU_THEME_LIGHT: 'Light';
	held String is MENU_THEME_DARK: 'Dark';
	held String is MENU_FULL_COLOR_EMOJI: 'Full Color Emoji';
	held String is MENU_HELP: 'Help';
	held String is MENU_ABOUT: 'About';

	## Builds the initial welcome Markdown document shown before a project is opened.
	held Function of String is welcomeMarkdown(){
		local String is lf: String:fromCodePoint(code: 10);
		return '# SpecDocBrowser' . lf . lf . 'Use **File -> Open Project** to select a Spec project or package directory.' . lf . lf . '> Tip: Try opening `spec/` to index all `.spec` docblocks, `README.md` overviews, `DOCS.md` anchors, and linked guides.';
	}

	## Formats the compact index summary shown in the top navigation bar.
	held Function of String is formatIndexSummary(Int is packages, Int is specs, Int is symbols){
		return (packages as String) . ' pkgs · ' . (specs as String) . ' specs · ' . (symbols as String) . ' syms';
	}

	## Formats the Search Results tab header label.
	held Function of String is formatSearchTabHeader(String is query, Int is count){
		return 'Search Results: "' . query . '" (' . (count as String) . ')';
	}
}
