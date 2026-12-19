#! Package base:fabric
#! Immutable work item queued to [PatchWorkerPool:workerLoop] for off-thread [Patch] rendering.

## Carries target pixel dimensions, generation sequence, and draw callback for one async [Patch] frame.
Class is PatchJob{
	replace [String] is namespace: ['base', 'fabric'];

	Int is patchId: 0;
	Int is seq: 0;
	Int is widthPx: 0;
	Int is heightPx: 0;
	Float is scaleFactor: 1.0;
	Boolean is isStop: false;
	Function is drawFn: local Function(Any is _ctx, Int is _w, Int is _h, Float is _sf){};

	## Initializes a [PatchJob].
	replace Function is init(
		Int is patchId: 0,
		Int is seq: 0,
		Int is widthPx: 0,
		Int is heightPx: 0,
		Float is scaleFactor: 1.0,
		Boolean is isStop: false,
		Function is drawFn: local Function(Any is _ctx, Int is _w, Int is _h, Float is _sf){}
	){
		:patchId: patchId;
		:seq: seq;
		:widthPx: widthPx;
		:heightPx: heightPx;
		:scaleFactor: scaleFactor;
		:isStop: isStop;
		:drawFn: drawFn;
	}
}
