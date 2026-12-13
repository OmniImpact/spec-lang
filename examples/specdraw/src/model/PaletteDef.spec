#! Package specdraw:model
#! Named color palette entry with ARGB swatch list and read-only protection flag.

## Named color palette entry used by SpecDraw's Palette panel and editor.
Class is PaletteDef{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	String is name: 'Custom';
	Array of Int is colors: Array();
	Boolean is readOnly: false;

	## Initializes a [PaletteDef] with [name], [colors], and [readOnly].
	replace Function is init(
		String is name: 'Custom',
		Array of Int is colors: Array(),
		Boolean is readOnly: false
	){
		:name: name;
		:colors: colors;
		:readOnly: readOnly;
	}
}
