#! Package specedit:util
#! Bundled [SvgAsset] lookup for SpecEdit.

Class is EditorIcons{
	replace [String] is namespace: ['specedit', 'util'];

	merge [[String]] is using: [
		['base', 'fabric', 'svg', SvgAsset],
		['specedit', 'util', EditorIcon]
	];

	## Returns the cached [SvgAsset] for [icon].
	held Function of SvgAsset is get(EditorIcon is icon){
		SvgAsset:fromBundle(path: icon:value())
	}
}
