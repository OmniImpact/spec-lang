#! Package theosynth:vm
#! ViewModel managing the 3-octave white-key letter-row map, Play Mode, key-down/up state, and polyphonic audio.

Class is SynthViewModel{
	replace [String] is namespace: ['theosynth', 'vm'];

	merge [[String]] is using: [
		['theosynth', 'model', [Waveform, PianoKey, Instrument, InstrumentRegistry, SynthEngine]],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'struct', Map]
	];

	Array of PianoKey is keys: Array();
	Map of Int is keyIndexByChar: Map();
	[Int] is activeTicks: [];
	[Int] is heldFlags: [];
	[Int] is fallbackTicks: [];

	InstrumentRegistry is registry: InstrumentRegistry();
	Waveform is selectedWaveform: Waveform:SINE;
	Int is lastPlayedIdx: -1;
	Boolean is playMode: true;
	Boolean is seenKittyRelease: false;
	Boolean is aboutOpen: false;
	Boolean is audioEnabled: true;

	Function is onStateChanged: {};
	Function is onPlayModeChanged: {};
	Function is onAboutChanged: {};
	Function is onQuit: {};

	SynthEngine is engine: SynthEngine();

	replace Function is init(Function is onQuit: {}, Boolean is audioEnabled: true){
		:onQuit: onQuit;
		:audioEnabled: audioEnabled;
		buildKeyboard();
	}

	Function is startAudio(ThreadScope is scope){
		if { audioEnabled } then {
			engine:startAudio(scope: scope);
		}
	}

	## Clears UI callback bindings to break the view-model/frame reference cycle.
	Function is unbind(){
		onStateChanged: {};
		onPlayModeChanged: {};
		onAboutChanged: {};
		onQuit: {};
	}

	local Function is buildOctave(Int is row, Int is baseMidi, String is octStr, [String] is chars){
		local [String] is noteNames: ['C', 'D', 'E', 'F', 'G', 'A', 'B'];
		local [Int] is offsets: [0, 2, 4, 5, 7, 9, 11];
		times 7 { (Int is col)
			local String is ch: chars:get(index: col);
			local String is name: "{{noteNames:get(index: col)}}{{octStr}}";
			local Int is idx: keys:length();
			keys:add(item: PianoKey(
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
		keys: Array();
		keyIndexByChar: Map();
		activeTicks: [];
		heldFlags: [];
		fallbackTicks: [];
		buildOctave(row: 0, baseMidi: 72, octStr: '5', chars: ['q', 'w', 'e', 'r', 't', 'y', 'u']);
		buildOctave(row: 1, baseMidi: 60, octStr: '4', chars: ['a', 's', 'd', 'f', 'g', 'h', 'j']);
		buildOctave(row: 2, baseMidi: 48, octStr: '3', chars: ['z', 'x', 'c', 'v', 'b', 'n', 'm']);
	}

	Function is setPlayMode(Boolean is enabled){
		if { playMode == enabled } then { return; }
		playMode: enabled;
		if { !enabled } then {
			releaseAllKeys();
		}
		onPlayModeChanged();
		onStateChanged();
	}

	Function is togglePlayMode(){
		setPlayMode(enabled: !playMode);
	}

	Function of [String] is instrumentOptions(){ registry:optionNames() }

	Function is selectInstrument(String is name){
		local Instrument is inst: registry:findByName(name: name);
		selectedWaveform: inst:waveform();
		onStateChanged();
	}

	Function of String is selectedInstrumentName(){
		return registry:findByWaveform(wave: selectedWaveform):name();
	}

	Function of String is lastNoteLabel(){
		if { lastPlayedIdx < 0 || lastPlayedIdx >= keys:length() } then { return 'Ready'; }
		local PianoKey is k: keys:get(index: lastPlayedIdx);
		return "{{k:noteName}} ({{k:keyChar}}) · {{selectedInstrumentName()}}";
	}

	## Triggers a note on key press (or mouse click with short auto-release, or held until explicit release).
	Function is triggerKeyIndex(Int is idx, Boolean is autoRelease: true, Boolean is holdUntilRelease: false){
		if { idx < 0 || idx >= keys:length() } then { return; }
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
		onStateChanged();
		if { audioEnabled } then {
			engine:noteOn(midi: keys:get(index: idx):midi, wave: selectedWaveform);
		}
	}

	## Releases a note immediately on key-up.
	Function is releaseKeyIndex(Int is idx){
		if { idx < 0 || idx >= keys:length() } then { return; }
		if { heldFlags:get(index: idx) == 0 && activeTicks:get(index: idx) == 0 } then { return; }
		heldFlags:set(index: idx, item: 0);
		activeTicks:set(index: idx, item: 0);
		fallbackTicks:set(index: idx, item: 0);
		onStateChanged();
		if { audioEnabled } then {
			engine:noteOff(midi: keys:get(index: idx):midi);
		}
	}

	Function is releaseAllKeys(){
		times keys:length() { (Int is i)
			if { heldFlags:get(index: i) == 1 } then {
				releaseKeyIndex(idx: i);
			}
		}
	}

	Function of Boolean is triggerChar(String is ch){
		if { !keyIndexByChar:has(key: ch) } then { return false; }
		local Int is idx: keyIndexByChar:get(key: ch, default: -1);
		triggerKeyIndex(idx: idx, autoRelease: true);
		return true;
	}

	Function of Boolean is tickDecay(){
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
						engine:noteOff(midi: keys:get(index: i):midi);
					}
					changed: true;
				}
			}
		}
		return changed;
	}

	Function is openAbout(){
		if { aboutOpen } then { return; }
		aboutOpen: true;
		onAboutChanged();
	}

	Function is closeAbout(){
		if { !aboutOpen } then { return; }
		aboutOpen: false;
		onAboutChanged();
	}

	Function is quit(){
		engine:close();
		onQuit();
	}

	Function of Boolean is handleKeyAction(String is key, Boolean is ctrl, Boolean is isPress, Boolean is isRepeat, Boolean is isRelease){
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
			# Reject key-repeat while already in key-down state.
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
				# Non-Kitty OS key-repeat arrives as PRESS every ~30ms; sustain without re-plucking.
				fallbackTicks:set(index: idx, item: 10);
				return true;
			}
			triggerKeyIndex(idx: idx, autoRelease: false);
			return true;
		}
		return false;
	}
}
