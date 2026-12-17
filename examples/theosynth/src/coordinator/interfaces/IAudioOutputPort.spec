#! Package theosynth:coordinator:interfaces
#! Outbound audio output port interface for starting and stopping background PCM playback.

## Port interface decoupling [SynthCoordinator] from [base:audio:Audio] and [ThreadScope].
Interface is IAudioOutputPort{
	replace [String] is namespace: ['theosynth', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', ThreadScope],
		['theosynth', 'model', SynthEngine]
	];

	## Starts background PCM playback for [engine] within [scope].
	Function is start(SynthEngine is engine, ThreadScope is scope);

	## Signals the background audio playback loop to stop.
	Function is stop();
}
