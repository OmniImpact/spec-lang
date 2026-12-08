#! Package theosynth:model
#! Synthesizer waveform selection enum.

Class of Enum is Waveform{
	replace [String] is namespace: ['theosynth', 'model'];

	held Waveform is SINE: ();
	held Waveform is SQUARE: ();
	held Waveform is SAWTOOTH: ();
	held Waveform is PLUCK: ();
	held Waveform is PIANO: ();
}
