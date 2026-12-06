#! Package base:suit
#! Cached rendered texture entry for a [Material] at a specific pixel size and key.

Class is MaterialTexEntry{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', SuitCanvas]
	];

	Int is width: 0;
	Int is height: 0;
	String is key: '';
	SuitCanvas is canvas: SuitCanvas:EMPTY;

	## Initializes a new [MaterialTexEntry] instance with [width], [height], [key], [canvas].
	replace Function is init(Int is width: 1, Int is height: 1, String is key: '', SuitCanvas is canvas: SuitCanvas:EMPTY){
		:width: width;
		:height: height;
		:key: key;
		:canvas: canvas;
	}
}
