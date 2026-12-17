#! Package theosynth:view
#! Main TheoSynth frame: pure reactive CIMV view bound to [ISynthCoordinator].

## Renders the 3-octave [PianoBoard], bottom control bar, and declarative About overlay via [ISynthCoordinator].
Class of Frame is SynthFrame{
	replace [String] is namespace: ['theosynth', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theosynth', 'coordinator', 'interfaces', ISynthCoordinator],
		['theosynth', 'util', SynthStrings],
		['theosynth', 'view', [AboutDialog, PianoBoard]]
	];

	ISynthCoordinator is coord;
	FocusTarget is pianoFocus: ();
	FocusTarget is quitFocus: ();
	FocusTarget is instrumentFocus: ();
	FocusTarget is aboutFocus: ();
	FocusTarget is aboutCloseFocus: (initial: true);

	## Initializes the main frame with its hoisted [ISynthCoordinator] interface.
	replace Function is init(ISynthCoordinator is coord){
		:coord: coord;
		pianoFocus: FocusTarget(active: coord:playModeFocused());
		instrumentFocus: FocusTarget(active: coord:controlsFocused());
		quitFocus:onFocus(handler: {
			coord:syncFocusPlayMode(focused: false);
		});
		instrumentFocus:onFocus(handler: {
			coord:syncFocusPlayMode(focused: false);
		});
		aboutFocus:onFocus(handler: {
			coord:syncFocusPlayMode(focused: false);
		});
		trackBinding(slot: 'stateVersion', emitter: coord:stateVersion(), collector: coord:stateVersion():collect(onEmit: {
			invalidate();
		}));
	}

	## Builds the main TheoSynth widget tree.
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
					Dropdown(
						options: coord:instrumentOptions(),
						selected: SynthStrings:WAVE_SINE,
						focusTarget: instrumentFocus,
						onSelect: coord:selectInstrument
					),
					Spacer(weight: 1.0),
					Button(
						label: SynthStrings:ACTION_ABOUT,
						shortcutKey: 'a',
						focusTarget: aboutFocus,
						onClick: coord:openAbout
					)
				])
			)
		);
		return Col(
			gap: 0,
			children: Array([
				PianoBoard(coord: coord, focusTarget: pianoFocus),
				bottomBar,
				Overlay(
					open: coord:aboutOpen(),
					closeOnEsc: true,
					closeOnBackdrop: true,
					restoreFocus: aboutFocus,
					onClose: coord:closeAbout,
					content: AboutDialog:build(closeFocus: aboutCloseFocus, onClose: coord:closeAbout)
				)
			])
		);
	}

	## Requests Kitty key-release events when supported by the terminal.
	replace Function of Boolean is wantsKeyRelease(){ true }

	## Advances key-decay timers on each tick.
	replace Function of Boolean is onTick(){
		return coord:tickDecay();
	}

	## Forwards keyboard events to [coord:handleKeyAction].
	replace Function of Boolean is onKey(KeyEvent is event){
		return coord:handleKeyAction(
			key: event:key,
			ctrl: event:ctrl,
			isPress: event:isPress(),
			isRepeat: event:isRepeat(),
			isRelease: event:isRelease()
		);
	}

	## Releases focus targets, frame bindings, overlays, and the widget tree.
	replace Function is dispose(){
		pianoFocus:dispose();
		instrumentFocus:dispose();
		quitFocus:dispose();
		aboutFocus:dispose();
		aboutCloseFocus:dispose();
		disposeBindings();
		local Int is i: 0;
		while { i < overlays:length() } {
			overlays:get(index: i):dispose();
			i: i + 1;
		}
		overlays: Array();
		if { built } then {
			rootWidget:dispose();
			rootWidget: Widget();
			built: false;
		}
	}
}
