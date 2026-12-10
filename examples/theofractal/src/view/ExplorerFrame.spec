#! Package theofractal:view
#! Pure CIMV view frame bound to [IExplorerCoordinator]: fractal canvas, bottom control bar, and declarative Help overlay.

## Renders the fractal canvas, bottom controls, and Help overlay via [IExplorerCoordinator].
Class of Frame is ExplorerFrame{
	replace [String] is namespace: ['theofractal', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theofractal', 'coordinator', 'interfaces', IExplorerCoordinator],
		['theofractal', 'util', FractalStrings],
		['theofractal', 'view', [FractalCanvas, HelpDialog]]
	];

	IExplorerCoordinator is coord;
	FocusTarget is quitFocus: ();
	FocusTarget is fractalFocus: (initial: true);
	FocusTarget is themeFocus: ();
	FocusTarget is aaFocus: ();
	FocusTarget is rotateFocus: ();
	FocusTarget is helpFocus: ();
	FocusTarget is helpCloseFocus: (initial: true);

	## Initializes the explorer frame with its hoisted [IExplorerCoordinator].
	replace Function is init(IExplorerCoordinator is coord){
		:coord: coord;
		trackBinding(slot: 'renderVersion', emitter: coord:renderVersion(), collector: coord:renderVersion():collect(onEmit: {
			invalidate();
		}));
	}

	replace Function of Boolean is onTick(){
		return coord:tickPalette();
	}

	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isChar() } then {
			return coord:handleShortcut(key: event:key, ctrl: event:ctrl);
		}
		return false;
	}

	replace Function of Widget is ui(){
		local Widget is bottomPanel: Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: coord:metricsTitle(),
			topTitleAlign: TitleAlign:RIGHT,
			child: Row(
				gap: 1,
				arrowFocus: true,
				children: Array([
					Button(
						label: FractalStrings:ACTION_QUIT,
						focusTarget: quitFocus,
						onClick: coord:quit
					),
					Spacer(weight: 1.0),
					Dropdown(
						options: coord:fractalOptions(),
						selected: FractalStrings:OPT_SELECT_FRACTAL,
						focusTarget: fractalFocus,
						onSelect: coord:selectFractal
					),
					TextLine(value: FractalStrings:LABEL_THEME),
					Dropdown(
						options: FractalStrings:themeOptions(),
						selected: FractalStrings:THEME_GRAYSCALE,
						focusTarget: themeFocus,
						onSelect: coord:selectTheme
					),
					Switch(
						label: FractalStrings:LABEL_ANTIALIASING,
						checked: coord:antialiasing(),
						focusTarget: aaFocus,
						onChange: coord:setAntialiasing
					),
					Switch(
						label: FractalStrings:LABEL_ROTATE,
						checked: coord:paletteRotate(),
						focusTarget: rotateFocus,
						onChange: coord:setPaletteRotate
					),
					Spacer(weight: 1.0),
					Button(
						label: FractalStrings:ACTION_HELP,
						focusTarget: helpFocus,
						onClick: coord:openHelp
					)
				])
			)
		);
		return Col(
			gap: 0,
			children: Array([
				FractalCanvas(coord: coord),
				bottomPanel,
				Overlay(
					open: coord:helpOpen(),
					closeOnEsc: true,
					closeOnBackdrop: true,
					onClose: coord:closeHelp,
					content: HelpDialog:build(closeFocus: helpCloseFocus, onClose: coord:closeHelp)
				)
			])
		);
	}
}
