#! Package theosynth:coordinator
#! Coordinator managing the 3-octave white-key letter-row map, Play Mode, key-down/up state, and polyphonic audio.

## Implements [ISynthCoordinator] to drive [SynthFrame] and [PianoBoard].
Class of ISynthCoordinator is SynthCoordinator{
	replace [String] is namespace: ['theosynth', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'sys', 'thread', ThreadScope],
		['theosynth', 'coordinator', 'interfaces', ISynthCoordinator],
		['theosynth', 'model', [Instrument, InstrumentRegistry, PianoKey, SynthEngine, Waveform]]
	];

	Array of PianoKey is keyList: Array();
	Map of Int is keyIndexByChar: Map();
	[Int] is activeTicks: [];
	[Int] is heldFlags: [];
	[Int] is fallbackTicks: [];

	InstrumentRegistry is registry: ();
	Waveform is selectedWaveform: Waveform:SINE;
	Int is lastPlayedIdx: -1;
	Boolean is playMode: true;
	Boolean is seenKittyRelease: false;
	Boolean is aboutOpen: false;
	Boolean is audioEnabled: true;

	Function() is onStateChanged: local Function(){};
	Function() is onPlayModeChanged: local Function(){};
	Function() is onAboutChanged: local Function(){};
	Function() is onQuit: local Function(){};

	SynthEngine is engine: ();

	## Initializes the coordinator with [onQuit] callback and [audioEnabled] flag.
	##
	## @param onQuit: Callback invoked when quitting the application.
	## @param audioEnabled: When `true`, starts and drives the [SynthEngine] audio thread.
	replace Function is init(Function() is onQuit: local Function(){}, Boolean is audioEnabled: true){
		:onQuit: onQuit;
		:audioEnabled: audioEnabled;
		buildKeyboard();
	}

	## Starts the background audio mixer thread on [scope] when [audioEnabled] is `true`.
	##
	## @param scope: Active [ThreadScope] hosting the audio worker.
	Function is startAudio(ThreadScope is scope){
		if { audioEnabled } then {
			engine:startAudio(scope: scope);
		}
	}

	## Registers UI refresh callbacks invoked when synth state, play mode, or About state changes.
	##
	## @param onStateChanged: Callback invoked on any key/instrument/mode update.
	## @param onPlayModeChanged: Callback invoked when Play Mode vs. Controls focus changes.
	## @param onAboutChanged: Callback invoked when the About overlay opens or closes.
	replace Function is bindCallbacks(Function() is onStateChanged, Function() is onPlayModeChanged, Function() is onAboutChanged){
		:onStateChanged: onStateChanged;
		:onPlayModeChanged: onPlayModeChanged;
		:onAboutChanged: onAboutChanged;
	}

	## Clears UI callback bindings to break the coordinator/frame reference cycle.
	replace Function is unbind(){
		onStateChanged: local Function(){};
		onPlayModeChanged: local Function(){};
		onAboutChanged: local Function(){};
		onQuit: local Function(){};
	}

	## Populates one 7-key octave row into [keyList] and [keyIndexByChar].
	##
	## @param row: Zero-based row index (`0..2`).
	## @param baseMidi: MIDI note number for `C` of this octave.
	## @param octStr: Octave display digit (`'5'`, `'4'`, `'3'`).
	## @param chars: Seven keyboard characters mapped left-to-right.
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

	## Builds all three octave rows (`Oct 5`, `Oct 4`, `Oct 3`).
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

	## Returns all 21 piano keys across the 3 octave rows.
	##
	## @return: Array of [PianoKey] definitions.
	replace Function of Array of PianoKey is keys(){ keyList }

	## Returns `true` when key [idx] is currently active/illuminated.
	##
	## @param idx: Zero-based key index.
	## @return: Active flag.
	replace Function of Boolean is isKeyActive(Int is idx){
		if { idx < 0 || idx >= activeTicks:length() } then { return false; }
		return activeTicks:get(index: idx) > 0;
	}

	## Returns `true` when keyboard Play Mode is active.
	##
	## @return: Play Mode flag.
	replace Function of Boolean is isPlayMode(){ playMode }

	## Synchronizes [playMode] with [PianoBoard] focus.
	##
	## @param focused: Current focus state of [PianoBoard].
	replace Function is syncFocusPlayMode(Boolean is focused){
		if { playMode != focused } then {
			playMode: focused;
		}
	}

	## Returns `true` when the About overlay is currently open.
	##
	## @return: About overlay visibility flag.
	replace Function of Boolean is isAboutOpen(){ aboutOpen }

	## Sets Play Mode to [enabled], releasing held keys when leaving Play Mode.
	##
	## @param enabled: Target Play Mode state.
	replace Function is setPlayMode(Boolean is enabled){
		if { playMode == enabled } then { return; }
		playMode: enabled;
		if { !enabled } then {
			releaseAllKeys();
		}
		onPlayModeChanged();
		onStateChanged();
	}

	## Toggles between Play Mode and bottom-bar Controls focus.
	Function is togglePlayMode(){
		setPlayMode(enabled: !playMode);
	}

	## Returns the display names of all registered synthesizer instruments.
	##
	## @return: List of instrument names.
	replace Function of [String] is instrumentOptions(){ registry:optionNames() }

	## Selects the active instrument by display [name].
	##
	## @param name: Instrument display name.
	replace Function is selectInstrument(String is name){
		local Instrument is inst: registry:findByName(name: name);
		selectedWaveform: inst:waveform();
		onStateChanged();
	}

	## Returns the display name of the currently selected waveform.
	##
	## @return: Active instrument name.
	Function of String is selectedInstrumentName(){
		return registry:findByWaveform(wave: selectedWaveform):name();
	}

	## Returns the status label for the last played note and active instrument.
	##
	## @return: Formatted note/instrument status string.
	replace Function of String is lastNoteLabel(){
		if { lastPlayedIdx < 0 || lastPlayedIdx >= keyList:length() } then { return 'Ready'; }
		local PianoKey is k: keyList:get(index: lastPlayedIdx);
		return "{{k:noteName}} ({{k:keyChar}}) · {{selectedInstrumentName()}}";
	}

	## Triggers a note on key press (or mouse click with short auto-release, or held until explicit release).
	##
	## @param idx: Zero-based key index.
	## @param autoRelease: When `true`, schedules automatic note-off decay.
	## @param holdUntilRelease: When `true`, holds until explicit [releaseKeyIndex].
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
		onStateChanged();
		if { audioEnabled } then {
			engine:noteOn(midi: keyList:get(index: idx):midi, wave: selectedWaveform);
		}
	}

	## Releases a note immediately on key-up.
	##
	## @param idx: Zero-based key index.
	replace Function is releaseKeyIndex(Int is idx){
		if { idx < 0 || idx >= keyList:length() } then { return; }
		if { heldFlags:get(index: idx) == 0 && activeTicks:get(index: idx) == 0 } then { return; }
		heldFlags:set(index: idx, item: 0);
		activeTicks:set(index: idx, item: 0);
		fallbackTicks:set(index: idx, item: 0);
		onStateChanged();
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
	##
	## @param ch: Lowercase key character.
	## @return: `true` if [ch] maps to a piano key.
	Function of Boolean is triggerChar(String is ch){
		if { !keyIndexByChar:has(key: ch) } then { return false; }
		local Int is idx: keyIndexByChar:get(key: ch, default: -1);
		triggerKeyIndex(idx: idx, autoRelease: true);
		return true;
	}

	## Advances auto-release fallback timers by one tick; returns `true` if any key released.
	##
	## @return: `true` if a redraw is needed.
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

	## Opens the About overlay and notifies listeners.
	replace Function is openAbout(){
		if { aboutOpen } then { return; }
		aboutOpen: true;
		onAboutChanged();
	}

	## Closes the About overlay and notifies listeners.
	replace Function is closeAbout(){
		if { !aboutOpen } then { return; }
		aboutOpen: false;
		onAboutChanged();
	}

	## Closes the audio engine and invokes [onQuit].
	replace Function is quit(){
		engine:close();
		onQuit();
	}

	## Processes a keyboard event from [SynthFrame].
	##
	## @param key: Key character or name.
	## @param ctrl: Whether Ctrl modifier is held.
	## @param isPress: Whether event is a key press.
	## @param isRepeat: Whether event is a key repeat.
	## @param isRelease: Whether event is a key release.
	## @return: `true` if the event was handled.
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
