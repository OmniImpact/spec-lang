#! Package spectoolkit:util
#! Shared UI labels, initial Markdown copy, and status formatting helpers for [SpecToolkit].

Class is BrowserStrings{
	replace [String] is namespace: ['spectoolkit', 'util'];

	merge [[String]] is using: [
		['base', 'sys', Conditional]
	];

	held String is APP_TITLE: 'Spec Toolkit';
	held String is APP_VERSION: '0.1.0';
	held String is TAB_DOCS: 'Docs';
	held String is TAB_CODE: 'Code';
	held String is LINT_SECTION_TITLE: 'Spec Lint';
	held String is LINT_IDLE: 'Open a project to run lint.';
	held String is LINT_RUNNING: 'Linting project...';
	held String is LINT_OPEN_ANALYSIS: 'Open Analysis';
	held String is LINT_TAB_TITLE: 'Spec Lint Analysis';
	held String is LINT_CLEAN_MSG: 'All standard checks passed.';
	held String is LINT_ALL_LINTERS: 'All Linters';
	held String is LINT_ALL_FILES: 'All Files';
	held String is LINT_PREVIEW_PLACEHOLDER: 'Select a lint item to preview the file.';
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
	held String is MENU_SCALE: 'Scale';
	held String is MENU_FULL_COLOR_EMOJI: 'Full Color Emoji';
	held String is MENU_HELP: 'Help';
	held String is MENU_ABOUT: 'About';

	## Builds the initial welcome Markdown document shown before a project is opened.
	held Function of String is welcomeMarkdown(){
		local String is lf: String:fromCodePoint(code: 10);
		return "# Spec Toolkit{{lf}}{{lf}}Use **File -> Open Project** to select a Spec project or package directory.{{lf}}{{lf}}> Tip: Try opening `spec/` to index all `.spec` docblocks, `README.md` overviews, `DOCS.md` anchors, and linked guides.";
	}

	## Formats the compact index summary shown in the top navigation bar.
	held Function of String is formatIndexSummary(Int is packages, Int is specs, Int is symbols){
		return "{{packages}} pkgs · {{specs}} specs · {{symbols}} syms";
	}

	## Formats the Search Results tab header label.
	held Function of String is formatSearchTabHeader(String is query, Int is count){
		return "Search Results: \"{{query}}\" ({{count}})";
	}

	## Formats the compact Spec Lint tally shown in the Code sidebar.
	held Function of String is formatLintTally(Int is warnings, Int is notices, Int is files, Int is broken){
		local String is summary: "{{warnings}} warnings · {{notices}} notices ({{files}} files)";
		return Conditional:if({ broken > 0 }, {
			"{{summary}} · {{broken}} broken"
		}, {
			summary
		});
	}
}
