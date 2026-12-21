#! Package base:media
#! Temporal video effect contract operating on bracketing decoded [PixelCanvas] frames.

Interface is VideoEffect{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'media', EffectExecutionMode]
	];

	## Returns the human-readable name of this video effect (e.g. `'video_interpolation'`).
	Function of String is effectName();

	## Returns `true` when this effect is currently neutral and can be skipped.
	Function of Boolean is isBypassed();

	## Returns the minimum decoded frame-cache window in milliseconds required by this effect.
	Function of Int is requiredCacheMs();

	## Returns the target presentation frame rate in FPS (`0` when not retargeting frame rate).
	Function of Int is targetFps();

	## Returns whether this effect runs inline on the video worker or on its own dedicated thread.
	Function of EffectExecutionMode is executionMode();

	## Resets internal temporal state (e.g. on seek or stream switch).
	Function is reset();

	## Produces [outFrame] for [targetPtsMs] from bracketing frames [prevFrame] ([prevPtsMs]) and [nextFrame] ([nextPtsMs]).
	Function is applyFrame(
		PixelCanvas is prevFrame,
		PixelCanvas is nextFrame,
		Int is prevPtsMs,
		Int is nextPtsMs,
		Float is targetPtsMs,
		PixelCanvas is outFrame
	);
}
