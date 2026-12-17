#! Package theosynth:coordinator
#! No-op [IAudioOutputPort] implementation used when audio output is disabled or in headless tests.

## Default silent [IAudioOutputPort] that performs no audio device or thread operations.
Class of IAudioOutputPort is NoOpAudioOutput{
	replace [String] is namespace: ['theosynth', 'coordinator'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['theosynth', 'coordinator', 'interfaces', IAudioOutputPort],
		['theosynth', 'model', SynthEngine]
	];

	replace Function is start(SynthEngine is engine, ThreadScope is scope){}

	replace Function is stop(){}
}
