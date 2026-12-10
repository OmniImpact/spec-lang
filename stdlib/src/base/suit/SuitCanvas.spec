#! Package base:suit
#! Suit-namespaced alias over [base:fabric:PixelCanvas] for backward compatibility.

Class of PixelCanvas is SuitCanvas{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas]
	];

	## Initializes a new [SuitCanvas] with [width] and [height].
	replace Function is init(Int is width: 800, Int is height: 600){
		resize(width: width, height: height);
	}
}
