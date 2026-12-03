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

	## Builds the initial welcome Markdown document shown before a project is opened.
	held Function of String is welcomeMarkdown(){
		local String is lf: String:fromCodePoint(code: 10);
		return '# SpecDocBrowser' . lf . lf . 'Use **File -> Open Project** to select a Spec project or package directory.' . lf . lf . '> Tip: Try opening `spec/` to index all `.spec` docblocks, `README.md` overviews, `DOCS.md` anchors, and linked guides.';
	}

	## Formats the compact index summary shown in the top navigation bar.
	held Function of String is formatIndexSummary(Int is packages, Int is specs, Int is symbols){
		return (packages as String) . ' pkgs · ' . (specs as String) . ' specs · ' . (symbols as String) . ' syms';
	}
}
