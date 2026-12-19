#! Package base:fabric
#! Completed off-thread [Patch] raster buffer returned by [PatchWorkerPool:workerLoop].

## Pairs a rendered [PixelCanvas] with the [patchId] and [seq] generation it satisfies.
Class is PatchResult{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas]
	];

	Int is patchId: 0;
	Int is seq: 0;
	PixelCanvas is canvas: (width: 0, height: 0);

	## Initializes a [PatchResult].
	replace Function is init(
		Int is patchId: 0,
		Int is seq: 0,
		PixelCanvas is canvas: (width: 0, height: 0)
	){
		:patchId: patchId;
		:seq: seq;
		:canvas: canvas;
	}
}
