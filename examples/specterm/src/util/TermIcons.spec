#! Package specterm:util
#! Bundled SVG icon loader for [SpecTerm].

Class is TermIcons{
	replace [String] is namespace: ['specterm', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [Bundle, as File()]]
	];

	held TermIcons is shared: TermIcons();

	Bundle is bundle: Bundle();
	String is appIcon: '';

	local Function of String is loadIcon(String is relPath){
		local String is bundled: bundle:readText(path: relPath);
		if { bundled != '' } then { return bundled; }
		return fileRead(path: "examples/specterm/{{relPath}}", default: '', onSuccess: {}, onError: {});
	}

	replace Function is init(){
		bundle: Bundle();
		appIcon: loadIcon(relPath: 'resources/icons/app-icon.svg');
	}
}
