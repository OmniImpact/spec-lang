#! Package theosynth:coordinator:interfaces
#! Interface contract driving [SynthFrame] and [PianoBoard].

## Cohesive CIMV interface exposing keyboard layout, instrument selection, playback triggers, and dialog/quit intents.
Interface is ISynthCoordinator{
	replace [String] is namespace: ['theosynth', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['theosynth', 'model', PianoKey]
	];

	## Registers UI refresh callbacks invoked when synth state, play mode, or About state changes.
	##
	## @param onStateChanged: Callback invoked on any key/instrument/mode update.
	## @param onPlayModeChanged: Callback invoked when Play Mode vs. Controls focus changes.
	## @param onAboutChanged: Callback invoked when the About overlay opens or closes.
	Function is bindCallbacks(Function() is onStateChanged, Function() is onPlayModeChanged, Function() is onAboutChanged);

	## Clears registered UI callbacks to break reference cycles on teardown.
	Function is unbind();

	## Returns all 21 piano keys across the 3 octave rows.
	##
	## @return: Array of [PianoKey] definitions.
	Function of Array of PianoKey is keys();

	## Returns `true` when key [idx] is currently active/illuminated.
	##
	## @param idx: Zero-based key index.
	## @return: Active flag.
	Function of Boolean is isKeyActive(Int is idx);

	## Returns `true` when keyboard Play Mode is active.
	##
	## @return: Play Mode flag.
	Function of Boolean is isPlayMode();

	## Sets Play Mode to [enabled], releasing held keys when leaving Play Mode.
	##
	## @param enabled: Target Play Mode state.
	Function is setPlayMode(Boolean is enabled);

	## Synchronizes [playMode] with [PianoBoard] focus without triggering focus-change recursion.
	##
	## @param focused: Current focus state of [PianoBoard].
	Function is syncFocusPlayMode(Boolean is focused);

	## Returns `true` when the About overlay is currently open.
	##
	## @return: About overlay visibility flag.
	Function of Boolean is isAboutOpen();

	## Returns the status label for the last played note and active instrument.
	##
	## @return: Formatted note/instrument status string.
	Function of String is lastNoteLabel();

	## Returns the display names of all registered synthesizer instruments.
	##
	## @return: List of instrument names.
	Function of [String] is instrumentOptions();

	## Selects the active instrument by display [name].
	##
	## @param name: Instrument display name.
	Function is selectInstrument(String is name);

	## Opens the About overlay.
	Function is openAbout();

	## Closes the About overlay.
	Function is closeAbout();

	## Stops audio and exits the application.
	Function is quit();

	## Triggers a note for key [idx].
	##
	## @param idx: Zero-based key index.
	## @param autoRelease: When `true`, schedules automatic note-off decay.
	## @param holdUntilRelease: When `true`, holds until explicit [releaseKeyIndex].
	Function is triggerKeyIndex(Int is idx, Boolean is autoRelease: true, Boolean is holdUntilRelease: false);

	## Releases key [idx] immediately.
	##
	## @param idx: Zero-based key index.
	Function is releaseKeyIndex(Int is idx);

	## Advances auto-release fallback timers by one tick; returns `true` if any key released.
	##
	## @return: `true` if a redraw is needed.
	Function of Boolean is tickDecay();

	## Processes a keyboard event from [SynthFrame].
	##
	## @param key: Key character or name.
	## @param ctrl: Whether Ctrl modifier is held.
	## @param isPress: Whether event is a key press.
	## @param isRepeat: Whether event is a key repeat.
	## @param isRelease: Whether event is a key release.
	## @return: `true` if the event was handled.
	Function of Boolean is handleKeyAction(String is key, Boolean is ctrl, Boolean is isPress, Boolean is isRepeat, Boolean is isRelease);
}
