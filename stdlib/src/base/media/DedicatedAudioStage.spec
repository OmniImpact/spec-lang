#! Package base:media
#! Dedicated worker-thread stage hosting an [AudioEffect] that opted into
#! `preferDedicatedThread() == true`.

Class is DedicatedAudioStage{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'audio', AudioEffect],
		['base', 'struct', List],
		['base', 'sys', as Thread()],
		['base', 'sys', 'thread', [Mutex, ThreadScope]]
	];

	AudioEffect is effect;
	local Mutex is mtx: ();
	local Int is cvWork: 0;
	local Int is cvDone: 0;
	local Boolean is running: false;
	local Boolean is workerExited: true;
	local Boolean is hasJob: false;
	local Boolean is jobDone: false;
	local List of Float is workIn: [];
	local List of Float is workOut: [];
	local Int is workSr: 44100;
	local Int is workCh: 2;

	## Creates a dedicated worker stage wrapping [effect].
	replace Function is init(AudioEffect is effect){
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
			local DedicatedAudioStage is selfRef: :;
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
				workOut:clear();
				effect:process(inSamples: workIn, outSamples: workOut, sampleRate: workSr, channels: workCh);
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

	## Processes [inSamples] into [outSamples] on this stage's dedicated worker thread (or inline if not started).
	Function is process(List of Float is inSamples, List of Float is outSamples, Int is sampleRate, Int is channels){
		if { effect:isBypassed() } then {
			local Int is bi: 0;
			while { bi < inSamples:length() } {
				outSamples:push(item: inSamples:get(index: bi, default: 0.0));
				bi++;
			}
			return;
		}
		local Boolean is runInline: false;
		mtx:withLock(body: local Function(){
			if { !running } then {
				runInline: true;
			} else {
				workIn:clear();
				local Int is i: 0;
				while { i < inSamples:length() } {
					workIn:push(item: inSamples:get(index: i, default: 0.0));
					i++;
				}
				workSr: sampleRate;
				workCh: channels;
				hasJob: true;
				jobDone: false;
				Thread:condSignal(cond: cvWork);
				while { running && !jobDone } {
					Thread:condWait(cond: cvDone, mutex: mtx:rawHandle());
				}
				if { jobDone } then {
					local Int is oi: 0;
					while { oi < workOut:length() } {
						outSamples:push(item: workOut:get(index: oi, default: 0.0));
						oi++;
					}
				}
			}
		});
		if { runInline } then {
			effect:process(inSamples: inSamples, outSamples: outSamples, sampleRate: sampleRate, channels: channels);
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
			workIn:clear();
			workOut:clear();
		});
	}

	replace Function is destroy(){
		stop();
		if { cvWork != 0 } then { Thread:condDestroy(handle: cvWork); cvWork: 0; }
		if { cvDone != 0 } then { Thread:condDestroy(handle: cvDone); cvDone: 0; }
	}
}
