#! Package theosynth
#! Composition root for TheoSynth: interactive 3-octave terminal synthesizer built with Theo and base:audio.

## Entry point wiring CLI parsing, [SynthCoordinator], [SynthFrame], and [ThreadScope].
Class is TheoSynth{
	replace [String] is namespace: ['theosynth'];

	merge [[String]] is using: [
		['base', 'cli', Cli],
		['base', 'core', SpecError],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'theo', [TheoApp, TheoScreen]],
		['theosynth', 'coordinator', SynthCoordinator],
		['theosynth', 'util', AudioOutputAdapter],
		['theosynth', 'view', SynthFrame]
	];

	## Parses CLI flags, starts the audio thread, and runs the Theo TUI loop.
	##
	## @param args: Raw process argument map (parsed via [Cli]).
	replace Function is init(Map of String is args){
		Cli():parseOrExit();
		local TheoApp is app: ();
		local AudioOutputAdapter is audioPort: ();
		local SynthCoordinator is coord: (onQuit: app:quit, audioPort: audioPort);
		local SynthFrame is frame: (coord: coord);
		local TheoScreen is screen: (root: frame);
		ThreadScope:open(
			body: local Function(ThreadScope is scope){
				coord:startAudio(scope: scope);
				app:run(screen: screen);
				coord:stopAudio();
			},
			onError: local Function of Boolean(SpecError is err){ false }
		);
	}
}
