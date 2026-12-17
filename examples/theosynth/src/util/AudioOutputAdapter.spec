#! Package theosynth:util
#! Concrete [IAudioOutputPort] adapter wrapping [base:audio:Audio] and [ThreadScope].

## Streams mixed PCM chunks from [SynthEngine] to the system audio device on a background thread.
Class of IAudioOutputPort is AudioOutputAdapter{
	replace [String] is namespace: ['theosynth', 'util'];

	merge [[String]] is using: [
		['base', 'audio', as Audio()],
		['base', 'struct', List],
		['base', 'sys', as Thread()],
		['base', 'sys', 'thread', ThreadScope],
		['theosynth', 'coordinator', 'interfaces', IAudioOutputPort],
		['theosynth', 'model', SynthEngine]
	];

	Int is mutex: 0;
	Boolean is running: false;

	replace Function is init(){
		mutex: mutexCreate();
	}

	replace Function is start(SynthEngine is engine, ThreadScope is scope){
		mutexLock(handle: mutex);
		if { running } then {
			mutexUnlock(handle: mutex);
			return;
		}
		running: true;
		mutexUnlock(handle: mutex);

		local >>AudioOutputAdapter<< is selfQ: ();
		local >>SynthEngine<< is engQ: ();
		selfQ:push(item: :);
		engQ:push(item: engine);
		scope:spawn(task: local Function(){
			local AudioOutputAdapter is adapter: selfQ:pop(default: AudioOutputAdapter());
			local SynthEngine is eng: engQ:pop(default: SynthEngine());
			local Audio is dev: Audio:open(
				sampleRate: eng:sampleRate,
				channels: 2,
				format: 1
			):unwrapOr(default: Audio());
			if { !dev:isOpen() } then { return; }

			local List of Byte is chunkBuf;
			local Int is chunkFrames: 220;
			while { true } {
				Thread:mutexLock(handle: adapter:mutex);
				local Boolean is keepGoing: adapter:running;
				Thread:mutexUnlock(handle: adapter:mutex);
				if { !keepGoing } then {
					dev:close();
					return;
				}
				eng:mixChunk(outBuf: chunkBuf, frames: chunkFrames);
				local Int is _written: dev:write(samples: chunkBuf):unwrapOr(default: 0);
			}
		});
	}

	replace Function is stop(){
		if { mutex != 0 } then {
			mutexLock(handle: mutex);
			running: false;
			mutexUnlock(handle: mutex);
		}
	}

	## Destroys native mutex resources owned by this adapter.
	Function is destroy(){
		if { mutex != 0 } then {
			mutexDestroy(handle: mutex);
			mutex: 0;
		}
	}
}
