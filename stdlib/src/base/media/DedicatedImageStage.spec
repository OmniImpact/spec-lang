#! Package base:media
#! Dedicated worker-thread stage hosting an [ImageEffect] that opted into
#! `preferDedicatedThread() == true` (such as [GaussianBlurEffect]).

Class is DedicatedImageStage{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', [ImageEffect, PixelCanvas]],
		['base', 'sys', [as Mem(), as Thread()]],
		['base', 'sys', 'thread', [Mutex, ThreadScope]]
	];

	ImageEffect is effect;
	local Mutex is mtx: ();
	local Int is cvWork: 0;
	local Int is cvDone: 0;
	local Boolean is running: false;
	local Boolean is workerExited: true;
	local Boolean is hasJob: false;
	local Boolean is jobDone: false;
	local PixelCanvas is workCanvas: PixelCanvas:EMPTY;

	## Creates a dedicated worker stage wrapping [effect].
	replace Function is init(ImageEffect is effect){
		:effect: effect;
		cvWork: Thread:condCreate();
		cvDone: Thread:condCreate();
	}

	## Starts the dedicated worker thread (if inside an active [ThreadScope]).
	Function is start(){
		local Boolean is shouldSpawn: false;
		mtx:withLock(body: local Function(){
			if { !running && ThreadScope:inScope() } then {
				running: true;
				workerExited: false;
				shouldSpawn: true;
			}
		});
		if { shouldSpawn } then {
			local DedicatedImageStage is selfRef: :;
			ThreadScope:dispatch(task: local Function(){
				selfRef:workerLoop();
			});
		}
	}

	local Function is workerLoop(){
		local Boolean is alive: true;
		while { alive } {
			mtx:withLock(body: local Function(){
				while { running && !hasJob } {
					Thread:condWait(cond: cvWork, mutex: mtx:rawHandle());
				}
				if { !running } then { alive: false; }
			});
			if { alive } then {
				effect:apply(canvas: workCanvas);
				mtx:withLock(body: local Function(){
					hasJob: false;
					jobDone: true;
					Thread:condSignal(cond: cvDone);
				});
			}
		}
		mtx:withLock(body: local Function(){
			workerExited: true;
			Thread:condSignal(cond: cvDone);
		});
	}

	## Processes [canvas] in place on this stage's dedicated worker thread (or inline if not started).
	Function is apply(PixelCanvas is canvas){
		if { effect:isBypassed() || canvas:pixelsAddr() == 0 } then { return; }
		local Boolean is runInline: false;
		mtx:withLock(body: local Function(){
			if { !running } then {
				runInline: true;
			} else {
				local Int is bytes: canvas:width * canvas:height * 4;
				if { workCanvas:width != canvas:width || workCanvas:height != canvas:height || workCanvas:pixelsAddr() == 0 } then {
					workCanvas:dispose();
					workCanvas: PixelCanvas(width: canvas:width, height: canvas:height);
				}
				if { workCanvas:pixelsAddr() != 0 && bytes > 0 } then {
					Mem:copy(dst: workCanvas:pixelsAddr(), src: canvas:pixelsAddr(), bytes: bytes);
				}
				hasJob: true;
				jobDone: false;
				Thread:condSignal(cond: cvWork);
				while { running && !jobDone } {
					Thread:condWait(cond: cvDone, mutex: mtx:rawHandle());
				}
				if { jobDone && workCanvas:pixelsAddr() != 0 && bytes > 0 } then {
					Mem:copy(dst: canvas:pixelsAddr(), src: workCanvas:pixelsAddr(), bytes: bytes);
				}
			}
		});
		if { runInline } then {
			effect:apply(canvas: canvas);
		}
	}

	## Stops the dedicated worker thread and releases stage buffers.
	Function is stop(){
		mtx:withLock(body: local Function(){
			running: false;
			Thread:condBroadcast(cond: cvWork);
			Thread:condBroadcast(cond: cvDone);
			while { !workerExited } {
				Thread:condWait(cond: cvDone, mutex: mtx:rawHandle());
			}
			workCanvas:dispose();
			workCanvas: PixelCanvas:EMPTY;
		});
	}

	replace Function is destroy(){
		stop();
		if { cvWork != 0 } then { Thread:condDestroy(handle: cvWork); cvWork: 0; }
		if { cvDone != 0 } then { Thread:condDestroy(handle: cvDone); cvDone: 0; }
	}
}
