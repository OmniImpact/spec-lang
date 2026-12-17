#! Package theosynth:coordinator
#! Coordinator managing the 3-octave white-key letter-row map, Play Mode, key-down/up state, and polyphonic audio.

## Implements [ISynthCoordinator] with unidirectional reactive emitters and zero View references.
Class of ISynthCoordinator is SynthCoordinator{
	replace [String] is namespace: ['theosynth', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', 'thread', ThreadScope],
		['theosynth', 'coordinator', 'interfaces', [IAudioOutputPort, ISynthCoordinator, PianoKeyDisplay]],
		['theosynth', 'coordinator', NoOpAudioOutput],
		['theosynth', 'model', [PianoKey, SynthEngine, Waveform]],
		['theosynth', 'util', SynthStrings]
	];

	Array of PianoKey is keyList: Array();
	Map of Int is keyIndexByChar: Map();
	[Int] is activeTicks: [];
	[Int] is heldFlags: [];
	[Int] is fallbackTicks: [];

	Waveform is selectedWaveform: Waveform:SINE;
	Int is lastPlayedIdx: -1;
	Int is mousePressedIdx: -1;
	Boolean is playMode: true;
	Boolean is seenKittyRelease: false;
	Boolean is audioEnabled: true;

	Function() is onQuit: {};
	IAudioOutputPort is audioPort: NoOpAudioOutput();

	local IntEmitter is stateVersionEm: (initial: 0);
	local BoolEmitter is playModeFocusedEm: (initial: true);
	local BoolEmitter is controlsFocusedEm: (initial: false);
	local BoolEmitter is aboutOpenEm: (initial: false);

	SynthEngine is engine: ();

	## Initializes the coordinator with [onQuit] callback, [audioEnabled] flag, and [audioPort].
	replace Function is init(Function() is onQuit: {}, Boolean is audioEnabled: true, IAudioOutputPort is audioPort: NoOpAudioOutput()){
		:onQuit: onQuit;
		:audioEnabled: audioEnabled;
		:audioPort: audioPort;
		buildKeyboard();
	}

	## Starts the background audio mixer thread on [scope] when [audioEnabled] is `true`.
	Function is startAudio(ThreadScope is scope){
		if { audioEnabled } then {
			audioPort:start(engine: engine, scope: scope);
		}
	}

	## Signals the audio output port to stop background playback.
	Function is stopAudio(){
		audioPort:stop();
	}

	replace Function of IntEmitter is stateVersion(){ stateVersionEm }
	replace Function of BoolEmitter is playModeFocused(){ playModeFocusedEm }
	replace Function of BoolEmitter is controlsFocused(){ controlsFocusedEm }
	replace Function of BoolEmitter is aboutOpen(){ aboutOpenEm }

	local Function is notifyStateChanged(){
		stateVersionEm:emit(value: stateVersionEm:current() + 1);
	}

	local Function is buildOctave(Int is row, Int is baseMidi, String is octStr, [String] is chars){
		local [String] is noteNames: ['C', 'D', 'E', 'F', 'G', 'A', 'B'];
		local [Int] is offsets: [0, 2, 4, 5, 7, 9, 11];
		times 7 { (Int is col)
			local String is ch: chars:get(index: col);
			local String is name: "{{noteNames:get(index: col)}}{{octStr}}";
			local Int is idx: keyList:length();
			keyList:add(item: PianoKey(
				midi: baseMidi + offsets:get(index: col),
				noteName: name,
				keyChar: ch,
				isSharp: false,
				octaveRow: row,
				semitoneCol: col
			));
			keyIndexByChar:set(key: ch, value: idx);
			activeTicks:push(item: 0);
			heldFlags:push(item: 0);
			fallbackTicks:push(item: 0);
		}
	}

	local Function is buildKeyboard(){
		keyList: Array();
		keyIndexByChar: Map();
		activeTicks: [];
		heldFlags: [];
		fallbackTicks: [];
		buildOctave(row: 0, baseMidi: 72, octStr: '5', chars: ['q', 'w', 'e', 'r', 't', 'y', 'u']);
		buildOctave(row: 1, baseMidi: 60, octStr: '4', chars: ['a', 's', 'd', 'f', 'g', 'h', 'j']);
		buildOctave(row: 2, baseMidi: 48, octStr: '3', chars: ['z', 'x', 'c', 'v', 'b', 'n', 'm']);
	}

	Function of Array of PianoKey is keys(){ keyList }

	replace Function of [String] is octaveLabels(){ ['Oct 5', 'Oct 4', 'Oct 3'] }

	replace Function of [PianoKeyDisplay] is keyDisplays(){
		local [PianoKeyDisplay] is out: [];
		local Int is idx: 0;
		keyList:each(action: local Function(PianoKey is pk){
			out:push(item: PianoKeyDisplay(
				row: pk:octaveRow,
				col: pk:semitoneCol,
				noteName: pk:noteName,
				keyChar: pk:keyChar,
				active: isKeyActive(idx: idx)
			));
			idx++;
		});
		out;
	}

	replace Function of Boolean is isKeyActive(Int is idx){
		if { idx < 0 || idx >= activeTicks:length() } then { return false; }
		return activeTicks:get(index: idx) > 0;
	}

	replace Function of Boolean is isPlayMode(){ playMode }

	replace Function is syncFocusPlayMode(Boolean is focused){
		if { playMode != focused } then {
			playMode: focused;
		}
	}

	replace Function is setPlayMode(Boolean is enabled){
		if { playMode == enabled } then { return; }
		playMode: enabled;
		if { !enabled } then {
			releaseAllKeys();
		}
		playModeFocusedEm:emit(value: enabled);
		controlsFocusedEm:emit(value: !enabled);
		notifyStateChanged();
	}

	## Toggles between Play Mode and bottom-bar Controls focus.
	Function is togglePlayMode(){
		setPlayMode(enabled: !playMode);
	}

	replace Function of [String] is instrumentOptions(){ SynthStrings:instrumentOptions() }

	replace Function is selectInstrument(String is name){
		selectedWaveform: SynthStrings:waveformByLabel(label: name);
		notifyStateChanged();
	}

	## Returns the display name of the currently selected waveform.
	Function of String is selectedInstrumentName(){
		return SynthStrings:waveformLabel(wave: selectedWaveform);
	}

	replace Function of String is lastNoteLabel(){
		if { lastPlayedIdx < 0 || lastPlayedIdx >= keyList:length() } then { return 'Ready'; }
		local PianoKey is k: keyList:get(index: lastPlayedIdx);
		return "{{k:noteName}} ({{k:keyChar}}) · {{selectedInstrumentName()}}";
	}

	replace Function is triggerKeyIndex(Int is idx, Boolean is autoRelease: true, Boolean is holdUntilRelease: false){
		if { idx < 0 || idx >= keyList:length() } then { return; }
		lastPlayedIdx: idx;
		heldFlags:set(index: idx, item: 1);
		activeTicks:set(index: idx, item: 1);
		if { holdUntilRelease } then {
			fallbackTicks:set(index: idx, item: 0);
		} else {
			if { autoRelease } then {
				fallbackTicks:set(index: idx, item: 10);
			} else {
				fallbackTicks:set(index: idx, item: if({ seenKittyRelease }, { 0 }, { 10 }));
			}
		}
		notifyStateChanged();
		if { audioEnabled } then {
			engine:noteOn(midi: keyList:get(index: idx):midi, wave: selectedWaveform);
		}
	}

	replace Function is releaseKeyIndex(Int is idx){
		if { idx < 0 || idx >= keyList:length() } then { return; }
		if { heldFlags:get(index: idx) == 0 && activeTicks:get(index: idx) == 0 } then { return; }
		heldFlags:set(index: idx, item: 0);
		activeTicks:set(index: idx, item: 0);
		fallbackTicks:set(index: idx, item: 0);
		notifyStateChanged();
		if { audioEnabled } then {
			engine:noteOff(midi: keyList:get(index: idx):midi);
		}
	}

	## Releases all currently held keys.
	Function is releaseAllKeys(){
		times keyList:length() { (Int is i)
			if { heldFlags:get(index: i) == 1 } then {
				releaseKeyIndex(idx: i);
			}
		}
	}

	## Triggers a note by keyboard character [ch] with auto-release.
	Function of Boolean is triggerChar(String is ch){
		if { !keyIndexByChar:has(key: ch) } then { return false; }
		local Int is idx: keyIndexByChar:get(key: ch, default: -1);
		triggerKeyIndex(idx: idx, autoRelease: true);
		return true;
	}

	replace Function of Boolean is tickDecay(){
		local Boolean is changed: false;
		times fallbackTicks:length() { (Int is i)
			local Int is ft: fallbackTicks:get(index: i);
			if { ft > 0 } then {
				local Int is next: ft - 1;
				fallbackTicks:set(index: i, item: next);
				if { next == 0 } then {
					heldFlags:set(index: i, item: 0);
					activeTicks:set(index: i, item: 0);
					if { audioEnabled } then {
						engine:noteOff(midi: keyList:get(index: i):midi);
					}
					changed: true;
				}
			}
		}
		return changed;
	}

	replace Function is openAbout(){
		if { aboutOpenEm:current() } then { return; }
		aboutOpenEm:emit(value: true);
	}

	replace Function is closeAbout(){
		if { !aboutOpenEm:current() } then { return; }
		aboutOpenEm:emit(value: false);
	}

	replace Function is quit(){
		stopAudio();
		onQuit();
	}

	replace Function of Boolean is handleKeyAction(String is key, Boolean is ctrl, Boolean is isPress, Boolean is isRepeat, Boolean is isRelease){
		if { ctrl && (key == 'q' || key == 'Q') } then {
			if { isPress } then { quit(); }
			return true;
		}
		if { ctrl && (key == 'p' || key == 'P') } then {
			if { isPress } then { togglePlayMode(); }
			return true;
		}
		if { key == '?' } then {
			if { isPress } then { openAbout(); }
			return true;
		}
		if { !playMode } then { return false; }
		if { !keyIndexByChar:has(key: key) } then { return false; }
		local Int is idx: keyIndexByChar:get(key: key, default: -1);
		if { isRelease } then {
			seenKittyRelease: true;
			releaseKeyIndex(idx: idx);
			return true;
		}
		if { isRepeat } then {
			if { heldFlags:get(index: idx) == 1 } then {
				if { !seenKittyRelease } then {
					fallbackTicks:set(index: idx, item: 10);
				}
				return true;
			}
			return true;
		}
		if { isPress } then {
			if { !seenKittyRelease && heldFlags:get(index: idx) == 1 } then {
				fallbackTicks:set(index: idx, item: 10);
				return true;
			}
			triggerKeyIndex(idx: idx, autoRelease: false);
			return true;
		}
		return false;
	}

	local Function is releaseMouseKey(){
		if { mousePressedIdx >= 0 } then {
			releaseKeyIndex(idx: mousePressedIdx);
			mousePressedIdx: -1;
		}
	}

	replace Function of Boolean is handleBoardMouse(Boolean is isRelease, Boolean is isMove, Boolean is isLeftPress, Int is button, Int is idx, Boolean is inside){
		if { isRelease } then {
			if { mousePressedIdx >= 0 && button == 0 } then {
				releaseMouseKey();
				return true;
			}
			return false;
		}
		if { isMove } then {
			if { mousePressedIdx < 0 } then { return false; }
			if { button != 0 } then {
				releaseMouseKey();
				return true;
			}
			if { idx != mousePressedIdx } then {
				releaseMouseKey();
				if { idx >= 0 } then {
					mousePressedIdx: idx;
					triggerKeyIndex(idx: idx, autoRelease: false, holdUntilRelease: true);
				}
			}
			return true;
		}
		if { !isLeftPress || !inside } then { return false; }
		setPlayMode(enabled: true);
		if { idx >= 0 } then {
			if { mousePressedIdx >= 0 && mousePressedIdx != idx } then {
				releaseMouseKey();
			}
			mousePressedIdx: idx;
			triggerKeyIndex(idx: idx, autoRelease: false, holdUntilRelease: true);
		}
		true;
	}
}
