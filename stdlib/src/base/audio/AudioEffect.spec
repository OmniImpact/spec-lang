#! Package base:audio
#! Composable audio DSP effect contract operating on interleaved normalized `Float` PCM (`-1.0..1.0`).

Interface is AudioEffect{
	replace [String] is namespace: ['base', 'audio'];

	merge [[String]] is using: [
		['base', 'struct', List]
	];

	## Returns the human-readable name of this effect (e.g. `'pitch_shift'`, `'playback_speed'`, `'eq'`).
	Function of String is effectName();

	## Returns `true` when this effect is currently a no-op and can be skipped by [AudioEffectStack].
	Function of Boolean is isBypassed();

	## Clears internal delay lines, overlap buffers, and phase accumulators (e.g. on seek or track switch).
	Function is reset();

	## Transforms interleaved [inSamples] (`-1.0..1.0`) and appends processed samples into [outSamples].
	Function is process(List of Float is inSamples, List of Float is outSamples, Int is sampleRate, Int is channels);
}
