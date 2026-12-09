#! Package theosynth:view
#! Main TheoSynth frame: pure CIMV view bound to [ISynthCoordinator].

## Renders the 3-octave [PianoBoard] and bottom control bar via [ISynthCoordinator].
Class of Frame is SynthFrame{
	replace [String] is namespace: ['theosynth', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theosynth', 'coordinator', 'interfaces', ISynthCoordinator],
		['theosynth', 'util', SynthStrings],
		['theosynth', 'view', [AboutDialog, PianoBoard]]
	];

	ISynthCoordinator is coord;
	FocusTarget is pianoFocus: (initial: true);
	FocusTarget is quitFocus: ();
	FocusTarget is instrumentFocus: ();
	FocusTarget is aboutFocus: ();
	FocusTarget is aboutCloseFocus: (initial: true);

	Array of Dropdown is instrumentPickers: Array();
	Array of Button is aboutButtons: Array();
	Array of Overlay is aboutOverlays: Array();

	## Initializes the main frame with its hoisted [ISynthCoordinator] interface.
	##
	## @param coord: Synthesizer coordinator contract.
	replace Function is init(ISynthCoordinator is coord){
		:coord: coord;
		coord:bindCallbacks(
			onStateChanged: invalidate,
			onPlayModeChanged: syncPlayModeFocus,
			onAboutChanged: syncAboutOverlay
		);
		instrumentPickers: Array([
			Dropdown(
				host: :,
				options: coord:instrumentOptions(),
				selected: SynthStrings:WAVE_SINE,
				focusTarget: instrumentFocus,
				onSelect: coord:selectInstrument
			)
		]);
		aboutButtons: Array([
			Button(
				label: SynthStrings:ACTION_ABOUT,
				shortcutKey: 'a',
				focusTarget: aboutFocus,
				onClick: coord:openAbout
			)
		]);
		local Overlay is aOv: (
			closeOnEsc: true,
			closeOnBackdrop: true,
			onClose: coord:closeAbout,
			content: AboutDialog:build(closeFocus: aboutCloseFocus, onClose: coord:closeAbout)
		);
		aboutOverlays: Array([aOv]);
		addOverlay(overlay: aOv);
	}

	## Moves Theo focus between [pianoFocus] and [instrumentFocus] when Play Mode changes.
	local Function is syncPlayModeFocus(){
		if { coord:isPlayMode() } then {
			pianoFocus:requestFocus();
		} else {
			instrumentFocus:requestFocus();
		}
		invalidate();
	}

	## Releases widget/overlay and coordinator bindings to break reference cycles on exit.
	Function is teardown(){
		dispose();
		times instrumentPickers:length() { (Int is i)
			instrumentPickers:get(index: i):detach();
		}
		overlays: Array();
		instrumentPickers: Array();
		aboutButtons: Array();
		aboutOverlays: Array();
		coord:unbind();
	}

	## Synchronizes the About modal overlay with [coord:isAboutOpen].
	local Function is syncAboutOverlay(){
		if { aboutOverlays:length() == 0 || aboutButtons:length() == 0 } then { return; }
		local Overlay is aOv: aboutOverlays:get(index: 0);
		if { coord:isAboutOpen() } then {
			if { !aOv:open } then {
				showOverlay(overlay: aOv, anchor: aboutButtons:get(index: 0));
			}
		} else {
			if { aOv:open } then {
				closeOverlay(overlay: aOv);
			}
		}
	}

	## Builds the main TheoSynth widget tree.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		local Widget is bottomBar: Panel(
			border: true,
			padX: 1,
			padY: 0,
			child: Row(
				gap: 1,
				arrowFocus: true,
				children: Array([
					Button(
						label: SynthStrings:ACTION_QUIT,
						shortcutKey: 'q',
						focusTarget: quitFocus,
						onClick: coord:quit
					),
					Spacer(weight: 1.0),
					TextLine(value: SynthStrings:LABEL_INSTRUMENT),
					instrumentPickers:get(index: 0),
					Spacer(weight: 1.0),
					aboutButtons:get(index: 0)
				])
			)
		);
		return Col(
			gap: 0,
			children: Array([
				PianoBoard(coord: coord, focusTarget: pianoFocus),
				bottomBar
			])
		);
	}

	## Requests Kitty key-release events when supported by the terminal.
	##
	## @return: Always `true`.
	replace Function of Boolean is wantsKeyRelease(){ true }

	## Advances key-decay timers on each tick.
	##
	## @return: `true` if any key released and requires redraw.
	replace Function of Boolean is onTick(){
		return coord:tickDecay();
	}

	## Forwards keyboard events to [coord:handleKeyAction].
	##
	## @param event: Incoming [KeyEvent].
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		return coord:handleKeyAction(
			key: event:key,
			ctrl: event:ctrl,
			isPress: event:isPress(),
			isRepeat: event:isRepeat(),
			isRelease: event:isRelease()
		);
	}
}
