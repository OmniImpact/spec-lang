#! Package specedit:util
#! Lazy-cached bundled [SvgAsset] loader for SpecEdit.

Class is EditorIcons{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'sys', Bundle],
		['base', 'fabric', 'svg', SvgAsset],
		['specedit', 'util', EditorIcon]
	];

	Bundle is bundle: ();
	Map of SvgAsset is cache: Map:init();

	## Initializes the bundle reader and icon cache.
	replace Function is init(){
		bundle: Bundle();
		cache: Map:init();
	}

	## Returns the cached [SvgAsset] for [icon], loading and parsing it on first request.
	Function of SvgAsset is get(EditorIcon is icon){
		local String is path: icon:value();
		if { cache:has(key: path) } then {
			return cache:get(key: path, default: SvgAsset());
		}
		local SvgAsset is asset: (svgSrc: bundle:readText(path: path));
		cache:set(key: path, value: asset);
		return asset;
	}
}
