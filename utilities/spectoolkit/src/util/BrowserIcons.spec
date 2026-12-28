#! Package spectoolkit:util
#! Bundled SVG icon loader for [SpecToolkit] (app icon, search result kind glyphs, and open-in-tab).

Class is BrowserIcons{
	replace [String] is namespace: ['spectoolkit', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [Bundle, as File()]],
		['base', 'struct', Map],
		['spectoolkit', 'model', SearchHitKind]
	];

	held BrowserIcons is shared: ();

	Bundle is bundle: ();
	String is appIcon: '';
	String is classPkg: '';
	String is fnIcon: '';
	String is docIcon: '';
	String is openTab: '';

	local Function of String is loadIcon(String is relPath){
		local String is bundled: bundle:readText(path: relPath);
		if { bundled != '' } then { return bundled; }
		return fileReadResult(path: "utilities/spectoolkit/{{relPath}}"):unwrapOr(default: '');
	}

	replace Function is init(){
		bundle: Bundle();
		appIcon: loadIcon(relPath: 'resources/icons/app-icon.svg');
		classPkg: loadIcon(relPath: 'resources/icons/class-pkg.svg');
		fnIcon: loadIcon(relPath: 'resources/icons/function.svg');
		docIcon: loadIcon(relPath: 'resources/icons/doc.svg');
		openTab: loadIcon(relPath: 'resources/icons/open-tab.svg');
	}

	## Returns the monochrome SVG icon matching a [SearchHitKind].
	Function of String is iconForKind(SearchHitKind is kind){
		if { kind == SearchHitKind:CLASS || kind == SearchHitKind:PACKAGE } then {
			return classPkg;
		}
		if { kind == SearchHitKind:METHOD || kind == SearchHitKind:FIELD } then {
			return fnIcon;
		}
		return docIcon;
	}

	## Returns a kind-keyed map of monochrome SVG icons for [MarkdownView] headings.
	Function of Map of String is headingIconMap(){
		local Map of String is out: (table: [
			'class': classPkg,
			'package': classPkg,
			'method': fnIcon,
			'field': fnIcon,
			'doc': docIcon
		]);
		return out;
	}
}
