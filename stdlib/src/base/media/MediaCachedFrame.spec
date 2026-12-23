#! Package base:media
#! Pooled decoded video frame stored inside [MediaEffectCoordinator]'s sliding A/V cache.

Class is MediaCachedFrame{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas]
	];

	PixelCanvas is canvas: PixelCanvas:EMPTY;
	Int is ptsMs: 0;
	Int is gen: 0;

	## Releases the underlying [PixelCanvas] pixel buffer.
	Function is dispose(){
		canvas:dispose();
		canvas: PixelCanvas:EMPTY;
	}
}
