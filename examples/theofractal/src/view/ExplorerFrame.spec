#! Package theofractal:view
#! Pure view frame bound to [ExplorerViewModel]: empty main canvas, bottom control bar, and Help overlay sync.

Class of Frame is ExplorerFrame{
	replace [String] is namespace: ['theofractal', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theofractal', 'util', FractalStrings],
		['theofractal', 'vm', ExplorerViewModel],
		['theofractal', 'view', [FractalCanvas, HelpDialog]]
	];

	ExplorerViewModel is vm: ExplorerViewModel();
	FocusTarget is quitFocus: FocusTarget();
	FocusTarget is fractalFocus: FocusTarget(initial: true);
	FocusTarget is themeFocus: FocusTarget();
	FocusTarget is aaFocus: FocusTarget();
	FocusTarget is rotateFocus: FocusTarget();
	FocusTarget is helpFocus: FocusTarget();
	FocusTarget is helpCloseFocus: FocusTarget(initial: true);

	Array of Dropdown is fractalPickers: Array();
	Array of Dropdown is themePickers: Array();
	Array of Switch is aaSwitches: Array();
	Array of Switch is rotateSwitches: Array();
	Array of Button is helpButtons: Array();
	Array of Panel is bottomPanels: Array();
	Array of Overlay is helpOverlays: Array();

	replace Function is init(ExplorerViewModel is vm: ExplorerViewModel()){
		:vm: vm;
		vm:onRenderChanged: {
			syncRotateSwitch();
			invalidate();
		};
		vm:onHelpChanged: {
			syncHelpOverlay();
		};
		vm:onMetricsChanged: {
			syncMetricsTitle();
		};
		fractalPickers: Array([
			Dropdown(
				host: :,
				options: vm:fractalOptions(),
				selected: FractalStrings:OPT_SELECT_FRACTAL,
				focusTarget: fractalFocus,
				onSelect: local Function(String is chosen){
					:vm:selectFractal(name: chosen);
				}
			)
		]);
		themePickers: Array([
			Dropdown(
				host: :,
				options: FractalStrings:themeOptions(),
				selected: FractalStrings:THEME_GRAYSCALE,
				focusTarget: themeFocus,
				onSelect: local Function(String is chosen){
					:vm:selectTheme(name: chosen);
				}
			)
		]);
		aaSwitches: Array([
			Switch(
				label: FractalStrings:LABEL_ANTIALIASING,
				checked: vm:antialiasing,
				focusTarget: aaFocus,
				onChange: local Function(Boolean is enabled){
					:vm:setAntialiasing(enabled: enabled);
				}
			)
		]);
		rotateSwitches: Array([
			Switch(
				label: FractalStrings:LABEL_ROTATE,
				checked: vm:paletteRotate,
				focusTarget: rotateFocus,
				onChange: local Function(Boolean is enabled){
					:vm:setPaletteRotate(enabled: enabled);
				}
			)
		]);
		helpButtons: Array([
			Button(
				label: FractalStrings:ACTION_HELP,
				focusTarget: helpFocus,
				onClick: { :vm:openHelp(); }
			)
		]);
		local Overlay is hOv: Overlay(
			closeOnEsc: true,
			closeOnBackdrop: true,
			onClose: { :vm:closeHelp(); },
			content: HelpDialog:build(closeFocus: helpCloseFocus, onClose: { :vm:closeHelp(); })
		);
		helpOverlays: Array([hOv]);
		addOverlay(overlay: hOv);
	}

	local Function is syncHelpOverlay(){
		if { helpOverlays:length() == 0 || helpButtons:length() == 0 } then { return; }
		local Overlay is hOv: helpOverlays:get(index: 0);
		if { vm:helpOpen } then {
			if { !hOv:open } then {
				showOverlay(overlay: hOv, anchor: helpButtons:get(index: 0));
			}
		} else {
			if { hOv:open } then {
				closeOverlay(overlay: hOv);
			}
		}
	}

	local Function is syncRotateSwitch(){
		if { rotateSwitches:length() == 0 } then { return; }
		rotateSwitches:get(index: 0):checked: vm:paletteRotate;
	}

	local Function is syncMetricsTitle(){
		if { bottomPanels:length() == 0 } then { return; }
		bottomPanels:get(index: 0):topTitle: vm:metricsTitle();
	}

	replace Function of Boolean is onTick(){
		return vm:tickPalette();
	}

	replace Function of Widget is ui(){
		local Panel is bottomPanel: Panel(
			border: true,
			padX: 1,
			padY: 0,
			topTitle: vm:metricsTitle(),
			topTitleAlign: TitleAlign:RIGHT,
			child: Row(
				gap: 1,
				arrowFocus: true,
				children: Array([
					Button(
						label: FractalStrings:ACTION_QUIT,
						focusTarget: quitFocus,
						onClick: { vm:quit(); }
					),
					Spacer(weight: 1.0),
					fractalPickers:get(index: 0),
					TextLine(value: FractalStrings:LABEL_THEME),
					themePickers:get(index: 0),
					aaSwitches:get(index: 0),
					rotateSwitches:get(index: 0),
					Spacer(weight: 1.0),
					helpButtons:get(index: 0)
				])
			)
		);
		bottomPanels: Array([bottomPanel]);
		return Col(
			gap: 0,
			children: Array([
				FractalCanvas(vm: vm),
				bottomPanel
			])
		);
	}

	replace Function of Boolean is onKey(KeyEvent is event){
		return vm:handleShortcut(key: event:key, ctrl: event:ctrl);
	}
}
