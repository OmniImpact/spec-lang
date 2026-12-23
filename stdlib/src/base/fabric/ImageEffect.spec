#! Package base:fabric
#! Composable image/video-frame effect contract operating on ARGB32 [PixelCanvas] surfaces.

Interface is ImageEffect{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas]
	];

	## Returns the human-readable name of this effect (e.g. `'brightness'`, `'contrast'`).
	Function of String is effectName();

	## Returns `true` when this effect is currently neutral and can be skipped by [ImageEffectStack].
	Function of Boolean is isBypassed();

	## Returns `true` when this effect requests execution on its own dedicated worker thread stage.
	Function of Boolean is preferDedicatedThread();

	## Applies this effect in place to the ARGB32 pixels of [canvas].
	Function is apply(PixelCanvas is canvas);
}
