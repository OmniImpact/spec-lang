#! specunit: suite

Class of SpecUnitTest is TestTheoSynth{
	replace [String] is namespace: ['theosynth', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'theo', '*'],
		['base', 'struct', List],
		['theosynth', 'model', [Waveform, Instrument, InstrumentRegistry, SynthEngine]],
		['theosynth', 'util', SynthStrings],
		['theosynth', 'coordinator', SynthCoordinator],
		['theosynth', 'view', SynthFrame]
	];

	replace [Str] is testGroup: ['examples', 'theosynth'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testWaveformsAndPcmSynthesis(){
		local SynthEngine is eng: ();
		Assert:isTrue(eng:midiToFreq(midi: 69) > 439.9 && eng:midiToFreq(midi: 69) < 440.1);

		local InstrumentRegistry is reg: ();
		Assert:isTrue(SynthStrings:instrumentOptions():length() == 5);
		local Instrument is sqInst: reg:findByWaveform(wave: Waveform:SQUARE);
		Assert:isTrue(sqInst:waveform() == Waveform:SQUARE);
		Assert:isTrue(SynthStrings:waveformLabel(wave: sqInst:waveform()) == SynthStrings:WAVE_SQUARE);

		local List of Byte is sinePcm: eng:synthesize(wave: Waveform:SINE, freqHz: 440.0, durationMs: 20, rate: 22050);
		local List of Byte is sqPcm: eng:synthesize(wave: Waveform:SQUARE, freqHz: 440.0, durationMs: 20, rate: 22050);
		local List of Byte is sawPcm: eng:synthesize(wave: Waveform:SAWTOOTH, freqHz: 440.0, durationMs: 20, rate: 22050);
		local List of Byte is pluckPcm: eng:synthesize(wave: Waveform:PLUCK, freqHz: 440.0, durationMs: 20, rate: 22050);
		local List of Byte is pianoPcm: eng:synthesize(wave: Waveform:PIANO, freqHz: 440.0, durationMs: 20, rate: 22050);
		Assert:isTrue(sinePcm:length() == 441 * 4);
		Assert:isTrue(sqPcm:length() == 441 * 4);
		Assert:isTrue(sawPcm:length() == 441 * 4);
		Assert:isTrue(pluckPcm:length() == 441 * 4);
		Assert:isTrue(pianoPcm:length() == 441 * 4);

		eng:noteOn(midi: 60, wave: Waveform:PIANO);
		eng:noteOn(midi: 64, wave: Waveform:PLUCK);
		local List of Byte is polyPcm;
		eng:mixChunk(outBuf: polyPcm, frames: 220);
		Assert:isTrue(polyPcm:length() == 220 * 4);
		eng:noteOff(midi: 60);
		eng:noteOff(midi: 64);
	}

	Function is testThreeOctaveKeyboardLayoutAndTriggering(){
		local SynthCoordinator is coord: (audioEnabled: false);
		Assert:isTrue(coord:keys():length() == 21);
		Assert:isTrue(coord:selectedWaveform == Waveform:SINE);
		Assert:isTrue(coord:playMode);

		# Row 0 = Oct 5 ('q' -> C5 = MIDI 72)
		# Row 1 = Oct 4 ('a' -> C4 = MIDI 60)
		# Row 2 = Oct 3 ('z' -> C3 = MIDI 48)
		Assert:isTrue(coord:handleKeyAction(key: 'q', ctrl: false, isPress: true, isRepeat: false, isRelease: false));
		Assert:isTrue(coord:keys():get(index: coord:lastPlayedIdx):midi == 72);
		# Repeat while held is rejected without retriggering
		Assert:isTrue(coord:handleKeyAction(key: 'q', ctrl: false, isPress: false, isRepeat: true, isRelease: false));
		Assert:isTrue(coord:heldFlags:get(index: 0) == 1);
		Assert:isTrue(coord:handleKeyAction(key: 'a', ctrl: false, isPress: true, isRepeat: false, isRelease: false));
		Assert:isTrue(coord:keys():get(index: coord:lastPlayedIdx):midi == 60);
		Assert:isTrue(coord:handleKeyAction(key: 'z', ctrl: false, isPress: true, isRepeat: false, isRelease: false));
		Assert:isTrue(coord:keys():get(index: coord:lastPlayedIdx):midi == 48);

		coord:selectInstrument(name: SynthStrings:WAVE_SQUARE);
		Assert:isTrue(coord:selectedWaveform == Waveform:SQUARE);
		coord:selectInstrument(name: SynthStrings:WAVE_SAWTOOTH);
		Assert:isTrue(coord:selectedWaveform == Waveform:SAWTOOTH);
		coord:selectInstrument(name: SynthStrings:WAVE_PLUCK);
		Assert:isTrue(coord:selectedWaveform == Waveform:PLUCK);
		coord:selectInstrument(name: SynthStrings:WAVE_PIANO);
		Assert:isTrue(coord:selectedWaveform == Waveform:PIANO);
	}

	Function is testFrameBottomBarAndHeadlessApp(){
		local Boolean is quitCalled: false;
		local SynthCoordinator is coord: (audioEnabled: false, onQuit: { quitCalled: true; });
		local SynthFrame is frame: (coord: coord);
		local TheoScreen is screen: (root: frame);
		local TheoApp is app: ();

		local [KeyEvent] is keys: [
			KeyEvent(kind: KeyKind:CHAR, key: 'a', action: KeyAction:PRESS),
			KeyEvent(kind: KeyKind:CHAR, key: 'a', action: KeyAction:RELEASE),
			KeyEvent(kind: KeyKind:CHAR, key: 's', action: KeyAction:PRESS),
			KeyEvent(kind: KeyKind:CHAR, key: 'p', ctrl: true, action: KeyAction:PRESS),
			KeyEvent(kind: KeyKind:CHAR, key: '?', action: KeyAction:PRESS),
			KeyEvent(kind: KeyKind:ESC),
			KeyEvent(kind: KeyKind:CHAR, key: 'q', ctrl: true)
		];
		local TheoBuffer is buf: app:runHeadless(screen: screen, keys: keys, width: 90, height: 24);
		Assert:isTrue(quitCalled);
		Assert:isTrue(coord:keys():get(index: coord:lastPlayedIdx):noteName == 'D4');
		Assert:isTrue(coord:heldFlags:get(index: 7) == 0);
		Assert:isTrue(coord:heldFlags:get(index: 8) == 0);
		Assert:isFalse(coord:playMode);
		Assert:isFalse(coord:aboutOpen():current());

		local String is row0: buf:rowText(y: 0);
		Assert:isTrue(row0:contains(needle: 'TheoSynth'));
		local String is botRow: buf:rowText(y: 22);
		Assert:isTrue(botRow:contains(needle: 'Quit'));
		Assert:isTrue(botRow:contains(needle: 'Instrument:'));
		Assert:isTrue(botRow:contains(needle: 'About'));

		# Verify Dropdown opens, navigates with Down, and selects Square via Enter
		local SynthCoordinator is coord2: (audioEnabled: false);
		local SynthFrame is frame2: (coord: coord2);
		local TheoScreen is screen2: (root: frame2);
		local TheoApp is app2: ();
		local [KeyEvent] is ddKeys: [
			KeyEvent(kind: KeyKind:CHAR, key: 'p', ctrl: true, action: KeyAction:PRESS),
			KeyEvent(kind: KeyKind:ENTER, action: KeyAction:PRESS),
			KeyEvent(kind: KeyKind:ENTER, action: KeyAction:RELEASE),
			KeyEvent(kind: KeyKind:DOWN, action: KeyAction:PRESS),
			KeyEvent(kind: KeyKind:ENTER, action: KeyAction:PRESS)
		];
		app2:runHeadless(screen: screen2, keys: ddKeys, width: 90, height: 24);
		Assert:isTrue(coord2:selectedWaveform == Waveform:SQUARE);

		# Verify Tabbing off PianoBoard exits Play Mode cleanly
		local SynthCoordinator is coord3: (audioEnabled: false);
		local SynthFrame is frame3: (coord: coord3);
		local TheoScreen is screen3: (root: frame3);
		local TheoApp is app3: ();
		app3:runHeadless(screen: screen3, keys: [KeyEvent(kind: KeyKind:TAB, action: KeyAction:PRESS)], width: 90, height: 24);
		Assert:isFalse(coord3:playMode);
	}

	Function is testMouseHoldAndDrag(){
		local SynthCoordinator is coord: (audioEnabled: false);
		local SynthFrame is frame: (coord: coord);
		frame:layout(x: 0, y: 0, w: 90, h: 24);

		# Press left mouse button on a key in the top octave row
		local Boolean is pressed: frame:handleMouse(event: MouseEvent(kind: MouseKind:PRESS, x: 15, y: 4, button: 0));
		Assert:isTrue(pressed);
		local Int is firstIdx: coord:lastPlayedIdx;
		Assert:isTrue(firstIdx >= 0);
		if { firstIdx < 0 } then { return; }
		Assert:isTrue(coord:heldFlags:get(index: firstIdx) == 1);

		# Tick decay many times: held mouse button must not auto-release
		repeat 25 {
			coord:tickDecay();
		}
		Assert:isTrue(coord:heldFlags:get(index: firstIdx) == 1);

		# Drag onto another key in the same row
		frame:handleMouse(event: MouseEvent(kind: MouseKind:MOVE, x: 37, y: 4, button: 0));
		local Int is secondIdx: coord:lastPlayedIdx;
		Assert:isTrue(secondIdx >= 0 && secondIdx != firstIdx);
		if { secondIdx < 0 } then { return; }
		Assert:isTrue(coord:heldFlags:get(index: firstIdx) == 0);
		Assert:isTrue(coord:heldFlags:get(index: secondIdx) == 1);

		# Release left mouse button (even outside the board)
		local Boolean is released: frame:handleMouse(event: MouseEvent(kind: MouseKind:RELEASE, x: 37, y: 23, button: 0));
		Assert:isTrue(released);
		Assert:isTrue(coord:heldFlags:get(index: secondIdx) == 0);
		frame:dispose();
	}
}
