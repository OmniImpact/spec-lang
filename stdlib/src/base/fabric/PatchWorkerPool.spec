#! Package base:fabric
#! Shared bounded worker pool rendering async [Patch] surfaces onto [PixelCanvas] buffers.

## Coordinates off-thread rendering for all [Patch], [Icon], [ImageSvg], and [IconButton] widgets.
Class is PatchWorkerPool{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, PatchJob, PatchResult, PixelCanvas]],
		['base', 'struct', Map],
		['base', 'sys', SpinLock]
	];

	held PatchWorkerPool is shared: ();

	local SpinLock is idLock: ();
	local Int is nextPatchId: 1;
	local Boolean is asyncEnabled: false;
	local >>PatchJob<< is reqChannel: ();
	local >>PatchResult<< is doneChannel: ();
	local Map of PatchResult is readyById: Map();

	## Allocates a unique widget ID for tracking async results in [readyById].
	Function of Int is allocateId(){
		idLock:lock();
		local Int is id: nextPatchId;
		nextPatchId: nextPatchId + 1;
		idLock:unlock();
		return id;
	}

	## Enables or disables asynchronous off-thread [Patch] rendering.
	Function is enableAsync(Boolean is enabled){
		asyncEnabled: enabled;
		if { !enabled } then {
			clearReady();
		}
	}

	## Returns `true` when background worker threads are active.
	Function of Boolean is isAsyncEnabled(){ return asyncEnabled; }

	## Enqueues [job] for off-thread rendering.
	Function is submit(PatchJob is job){
		reqChannel:push(item: job);
	}

	## Signals [workerCount] worker loops to exit cleanly.
	Function is stopWorkers(Int is workerCount){
		local Int is n: if({ workerCount < 1 }, { 1 }, { workerCount });
		times n { (Int is _i)
			reqChannel:push(item: PatchJob(isStop: true));
		}
	}

	## Background worker loop executing queued [PatchJob] callbacks into fresh [PixelCanvas] buffers.
	Function is workerLoop(){
		local Boolean is keepGoing: true;
		while { keepGoing } {
			local PatchJob is job: reqChannel:take(default: PatchJob(isStop: true));
			if { job:isStop } then {
				keepGoing: false;
			} else if { job:widthPx > 0 && job:heightPx > 0 } then {
				local PixelCanvas is pc: (width: job:widthPx, height: job:heightPx);
				pc:clear(color: 0);
				local DrawContext is ctx: (canvas: pc);
				local Function is fn: job:drawFn;
				fn(ctx, job:widthPx, job:heightPx, job:scaleFactor);
				doneChannel:push(item: PatchResult(patchId: job:patchId, seq: job:seq, canvas: pc));
			}
		}
	}

	## Drains completed worker buffers into [readyById] on the UI thread, returning `true` if any arrived.
	Function of Boolean is drainCompleted(){
		local Boolean is any: false;
		local PatchResult is res: doneChannel:pop(default: PatchResult());
		while { res:patchId > 0 } {
			local String is key: "{{res:patchId}}";
			if { readyById:has(key: key) } then {
				local PatchResult is prev: readyById:get(key: key, default: PatchResult());
				if { res:seq >= prev:seq } then {
					prev:canvas:dispose();
					readyById:set(key: key, value: res);
				} else {
					res:canvas:dispose();
				}
			} else {
				readyById:set(key: key, value: res);
			}
			any: true;
			res: doneChannel:pop(default: PatchResult());
		}
		return any;
	}

	## Consumes and returns the ready [PatchResult] for [patchId] if present.
	Function of PatchResult is takeResult(Int is patchId){
		local String is key: "{{patchId}}";
		if { !readyById:has(key: key) } then { return PatchResult(); }
		local PatchResult is res: readyById:get(key: key, default: PatchResult());
		readyById:remove(key: key);
		return res;
	}

	## Discards any unclaimed completed buffer for [patchId] during widget disposal.
	Function is discardPatch(Int is patchId){
		local String is key: "{{patchId}}";
		if { readyById:has(key: key) } then {
			readyById:get(key: key, default: PatchResult()):canvas:dispose();
			readyById:remove(key: key);
		}
	}

	local Function is clearReady(){
		local Array of String is keys: readyById:keys();
		times keys:length() { (Int is i)
			local String is k: keys:get(index: i);
			readyById:get(key: k, default: PatchResult()):canvas:dispose();
		}
		readyById:clear();
	}
}
