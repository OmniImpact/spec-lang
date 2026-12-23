#! Package base:media
#! Decoded raster image owned as a [PixelCanvas] returned by a [MediaBackend].

Class is MediaDecodedImage{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas]
	];

	PixelCanvas is canvas: (width: 1, height: 1);
	Int is width: 0;
	Int is height: 0;
	Boolean is valid: false;

	## Returns `true` when [valid] is set and dimensions are positive.
	Function of Boolean is isValid(){
		return valid && width > 0 && height > 0;
	}
}
