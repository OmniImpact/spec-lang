#! Package theosynth:util
#! Concrete [IAudioOutputPort] adapter wrapping [base:audio:Audio] and [ThreadScope].

## Streams mixed PCM chunks from [SynthEngine] to the system audio device on a background thread.
Class of IAudioOutputPort is AudioOutputAdapter{
	replace [String] is namespace: ['theosynth', 'util'];

	merge [[String]] is using: [
		['base', 'audio', as Audio()],
		['base', 'struct', List],
		['base', 'sys', 'thread', [Mutex, ThreadScope]],
		['theosynth', 'coordinator', 'interfaces', IAudioOutputPort],
		['theosynth', 'model', SynthEngine]
	];

	Mutex is mutex: ();
	Boolean is running: false;

	replace Function is start(SynthEngine is engine, ThreadScope is scope){
		local Boolean is alreadyRunning: false;
		mutex:withLock(body: local Function(){
			if { running } then {
				alreadyRunning: true;
			} else {
				running: true;
			}
		});
		if { alreadyRunning } then { return; }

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
			if { !dev:isOpen() } then {
				adapter:mutex:withLock(body: local Function(){
					adapter:running: false;
				});
				return;
			}

			local List of Byte is chunkBuf;
			local Int is chunkFrames: 220;
			while { true } {
				adapter:mutex:lock();
				local Boolean is keepGoing: adapter:running;
				adapter:mutex:unlock();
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
		mutex:withLock(body: local Function(){
			running: false;
		});
	}

	## Stops playback (native mutex is released automatically by ARC).
	Function is destroy(){
		stop();
	}
}
