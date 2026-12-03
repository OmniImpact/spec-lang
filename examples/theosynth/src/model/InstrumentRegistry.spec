#! Package theosynth:model
#! Registry of available [Instrument] implementations for TheoSynth.

Class is InstrumentRegistry{
	replace [String] is namespace: ['theosynth', 'model'];

	merge [[String]] is using: [
		['theosynth', 'model', [Instrument, Waveform]],
		['theosynth', 'model', 'instruments', [SineInstrument, SquareInstrument, SawtoothInstrument, PluckInstrument, PianoInstrument]]
	];

	Array of Instrument is instruments: Array();

	replace Function is init(){
		instruments: Array([
			SineInstrument(),
			SquareInstrument(),
			SawtoothInstrument(),
			PluckInstrument(),
			PianoInstrument()
		]);
	}

	Function of [String] is optionNames(){
		local [String] is names: [];
		times(count: instruments:length(), worker: local Function(Int is i){
			names:push(item: instruments:get(index: i):name());
		});
		return names;
	}

	Function of Instrument is findByName(String is name){
		while([Int is i: 0], { i < instruments:length() }, {
			local Instrument is inst: instruments:get(index: i);
			if({ inst:name() == name }, { return inst; });
			i++;
		});
		return instruments:get(index: 0);
	}

	Function of Instrument is findByWaveform(Waveform is wave){
		while([Int is i: 0], { i < instruments:length() }, {
			local Instrument is inst: instruments:get(index: i);
			if({ inst:waveform() == wave }, { return inst; });
			i++;
		});
		return instruments:get(index: 0);
	}
}
