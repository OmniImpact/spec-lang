#! Package theosynth:coordinator:interfaces
#! Interface contract driving [SynthFrame] and [PianoBoard].

## Cohesive CIMV interface exposing reactive state emitters, keyboard layout, playback triggers, and dialog/quit intents.
Interface is ISynthCoordinator{
	replace [String] is namespace: ['theosynth', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, IntEmitter]],
		['theosynth', 'coordinator', 'interfaces', PianoKeyDisplay]
	];

	## Monotonic revision emitter incremented on key/instrument/mode changes.
	Function of IntEmitter is stateVersion();

	## Reactive focus flag: `true` when Play Mode (piano board) is focused.
	Function of BoolEmitter is playModeFocused();

	## Reactive focus flag: `true` when bottom controls are focused.
	Function of BoolEmitter is controlsFocused();

	## Reactive About overlay visibility flag.
	Function of BoolEmitter is aboutOpen();

	## Returns all 21 piano key display DTOs across the 3 octave rows.
	Function of [PianoKeyDisplay] is keyDisplays();

	## Returns the octave row labels (`Oct 5`, `Oct 4`, `Oct 3`).
	Function of [String] is octaveLabels();

	## Returns `true` when key [idx] is currently active/illuminated.
	Function of Boolean is isKeyActive(Int is idx);

	## Returns `true` when keyboard Play Mode is active.
	Function of Boolean is isPlayMode();

	## Sets Play Mode to [enabled], releasing held keys when leaving Play Mode.
	Function is setPlayMode(Boolean is enabled);

	## Synchronizes [playMode] with [PianoBoard] focus without triggering focus-change recursion.
	Function is syncFocusPlayMode(Boolean is focused);

	## Returns the status label for the last played note and active instrument.
	Function of String is lastNoteLabel();

	## Returns the display names of all registered synthesizer instruments.
	Function of [String] is instrumentOptions();

	## Selects the active instrument by display [name].
	Function is selectInstrument(String is name);

	## Opens the About overlay.
	Function is openAbout();

	## Closes the About overlay.
	Function is closeAbout();

	## Stops audio and exits the application.
	Function is quit();

	## Triggers a note for key [idx].
	Function is triggerKeyIndex(Int is idx, Boolean is autoRelease: true, Boolean is holdUntilRelease: false);

	## Releases key [idx] immediately.
	Function is releaseKeyIndex(Int is idx);

	## Advances auto-release fallback timers by one tick; returns `true` if any key released.
	Function of Boolean is tickDecay();

	## Processes a keyboard event from [SynthFrame].
	Function of Boolean is handleKeyAction(String is key, Boolean is ctrl, Boolean is isPress, Boolean is isRepeat, Boolean is isRelease);

	## Processes a mouse event on [PianoBoard] at hit-tested key index [idx].
	Function of Boolean is handleBoardMouse(Boolean is isRelease, Boolean is isMove, Boolean is isLeftPress, Int is button, Int is idx, Boolean is inside);
}
