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
	held String is TAB_CODE: 'Utilities';
	held String is LINT_SECTION_TITLE: 'Spec Lint';
	held String is LINT_IDLE: 'Open a project to run lint.';
	held String is LINT_RUNNING: 'Linting project...';
	held String is LINT_OPEN_ANALYSIS: 'Open Analysis';
	held String is LINT_TAB_TITLE: 'Spec Lint Analysis';
	held String is LINT_CLEAN_MSG: 'All standard checks passed.';
	held String is LINT_ALL_LINTERS: 'All Linters';
	held String is LINT_ALL_FILES: 'All Files';
	held String is LINT_ALL_TYPES: 'All Types';
	held String is LINT_TYPE_WARNING: 'Warning';
	held String is LINT_TYPE_NOTICE: 'Notice';
	held String is LINT_TYPE_BROKEN: 'Broken';
	held String is LINT_BREAKDOWN_COL_TYPE: 'Type';
	held String is LINT_BREAKDOWN_COL_COUNT: 'Count';
	held String is LINT_BREAKDOWN_WARNINGS: 'Warnings';
	held String is LINT_BREAKDOWN_NOTICES: 'Notices';
	held String is LINT_BREAKDOWN_BROKEN: 'Broken';
	held String is LINT_BREAKDOWN_FILES: 'Files';
	held String is LINT_PREVIEW_PLACEHOLDER: 'Select a lint item to preview the file.';
	held String is LINT_COL_SEVERITY: 'Severity';
	held String is LINT_COL_RULE: 'Rule';
	held String is LINT_COL_FILE: 'File';
	held String is LINT_COL_LINE: 'Line';
	held String is LINT_COL_MESSAGE: 'Message';
	held String is LINT_SEV_WARNING: 'Warning';
	held String is LINT_SEV_NOTICE: 'Notice';
	held String is LINT_SEV_ERROR: 'Error';
	held String is LINT_RULE_SYNTAX_ERROR: 'Syntax Error';
	held String is LINT_RULE_OTHER: 'Other';
	held String is LINT_NO_LINE: '-';
	held String is LINT_FIX_BEFORE: 'Before';
	held String is LINT_FIX_AFTER: 'After';
	held String is LINT_FIX_APPLY: 'Apply';
	held String is UNIT_SECTION_TITLE: 'Spec Unit';
	held String is UNIT_IDLE: 'Open a project to discover tests.';
	held String is UNIT_DISCOVERING: 'Discovering test suites...';
	held String is UNIT_NO_TESTS: 'No test suites found.';
	held String is UNIT_OPEN_RUNNER: 'Open Test Runner';
	held String is UNIT_TAB_TITLE: 'SpecUnit Test Runner';
	held String is UNIT_BTN_RUN: 'Run';
	held String is UNIT_BTN_STOP: 'Stop';
	held String is UNIT_COL_SUITE: 'Suite';
	held String is UNIT_COL_PROGRESS: 'Progress';
	held String is UNIT_COL_RESULTS: 'Results';
	held String is UNIT_STATE_PENDING: 'Pending';
	held String is UNIT_STATE_COMPILING: 'Compiling...';
	held String is UNIT_STATE_STOPPED: 'Stopped';
	held String is UNIT_CASE_PASSED: 'Passed.';
	held String is UNIT_CASE_FAILED: 'Failed.';
	held String is UNIT_OUTPUT_PLACEHOLDER: 'Click a completed test suite to view test output.';
	held String is BTN_CLOSE_GLYPH: '×';
	held String is BTN_OK: 'OK';
	held String is DROPDOWN_ALL: 'All';
	held String is ABOUT_DESCRIPTION: 'Documentation browser, code linter, and test runner for Spec projects. Built with Suit, Scrap, Stitch, and Wardrobe.';

	# Semantic tint kind values for TableView rows and Accordion headers
	held Int is TINT_NEUTRAL: 0;
	held Int is TINT_PASS: 1;
	held Int is TINT_FAIL: -1;

	# DocSymbol kinds
	held String is SYM_CLASS: 'class';
	held String is SYM_ENUM: 'enum';
	held String is SYM_METHOD: 'method';
	held String is SYM_FIELD: 'field';

	# Navigation target prefixes
	held String is TARGET_MD: 'md:';
	held String is TARGET_PKG: 'pkg:';
	held String is TARGET_SPEC: 'spec:';
	held String is TARGET_GROUP: 'group:';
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

	## Formats the compact Spec Unit suite tally shown in the Code sidebar.
	held Function of String is formatUnitFound(Int is suites){
		return "{{suites}} test suite(s) found";
	}

	## Formats the running status cell text `"Running: x of y (p/f)"`.
	held Function of String is formatSuiteRunning(Int is done, Int is total, Int is passed, Int is failed){
		return "Running: {{done}} of {{total}} ({{passed}}/{{failed}})";
	}

	## Formats the completed status cell text `"Passed xxx%, p/f"`.
	held Function of String is formatSuiteDone(Int is passed, Int is failed){
		local Int is total: passed + failed;
		local Int is pct: Conditional:if({ total > 0 }, { (passed * 100) / total }, { 0 });
		return "Passed {{pct}}%, {{passed}}/{{failed}}";
	}

	## Formats the About dialog title.
	held Function of String is formatAboutTitle(){
		return "About {{BrowserStrings:APP_TITLE}}";
	}

	## Formats a multi-select dropdown summary when zero items are selected.
	held Function of String is formatDropdownNone(Int is total){
		return "None ({{total}})";
	}

	## Formats a multi-select dropdown summary when a subset of items is selected.
	held Function of String is formatDropdownCount(Int is count, Int is total){
		return "{{count}}/{{total}} selected";
	}

	## Formats the Lint Analysis tab filter summary tally.
	held Function of String is formatLintFilterSummary(Int is showing, Int is totalIssues, Int is warnings, Int is notices, Int is files, Int is broken){
		local String is tally: BrowserStrings:formatLintTally(warnings: warnings, notices: notices, files: files, broken: broken);
		return Conditional:if({ showing < totalIssues }, {
			"Showing {{showing}} of {{totalIssues}} · {{tally}}"
		}, {
			tally
		});
	}
}
