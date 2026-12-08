#! Package specterm:util
#! Bundled SVG icon loader for [SpecTerm].

Class is TermIcons{
	replace [String] is namespace: ['specterm', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [Bundle, as File()]]
	];

	held TermIcons is shared: ();

	Bundle is bundle: ();
	String is appIcon: '';

	local Function of String is loadIcon(String is relPath){
		local String is bundled: bundle:readText(path: relPath);
		if { bundled != '' } then { return bundled; }
		return fileReadResult(path: "examples/specterm/{{relPath}}"):unwrapOr(default: '');
	}

	replace Function is init(){
		bundle: Bundle();
		appIcon: loadIcon(relPath: 'resources/icons/app-icon.svg');
	}
}
