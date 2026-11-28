#! Package specedit:view:settings
#! Interface settings category view using Grid, Frame, Label, and Switch.

Class of BaseView is InterfaceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'sew', [Grid, Row]],
		['base', 'scrap', [Frame, NumberInput, ScrapButton, Switch]],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	Switch is monoSwitch: Switch();
	Switch is wrapSwitch: Switch();
	Switch is treeSwitch: Switch();
	NumberInput is undoLimitInput: NumberInput();

	## Initializes the Interface settings view with [vm].
	##
	## @param vm: Parent [SettingsViewModel].
	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
	}

	## Builds the Interface defaults frame with monospace, wrap, and file-tree switches.
	##
	## @return: Root [SewNode] for the Interface route.
	Function of SewNode is build(){
		:monoSwitch: Switch(
			checked: vm:model:defaultMonospace,
			tooltip: SpecEditStrings:TOOLTIP_DEFAULT_MONO,
			onToggle: local Function(Boolean is _next){ vm:toggleDefaultMonospace(); }
		);
		:wrapSwitch: Switch(
			checked: vm:model:defaultWrap,
			tooltip: SpecEditStrings:TOOLTIP_DEFAULT_WRAP,
			onToggle: local Function(Boolean is _next){ vm:toggleDefaultWrap(); }
		);
		:treeSwitch: Switch(
			checked: vm:model:defaultShowFileTree,
			tooltip: SpecEditStrings:TOOLTIP_SHOW_TREE,
			onToggle: local Function(Boolean is _next){ vm:toggleDefaultShowFileTree(); }
		);
		:undoLimitInput: NumberInput(
			value: vm:model:undoLimit as Float,
			minVal: SpecEditNumerics:UNDO_LIMIT_MIN as Float,
			maxVal: SpecEditNumerics:UNDO_LIMIT_MAX as Float,
			step: SpecEditNumerics:UNDO_LIMIT_STEP as Float,
			decimals: 0,
			minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
			tooltip: SpecEditStrings:TOOLTIP_UNDO_LIMIT,
			onChange: local Function(Float is nextVal){ vm:setUndoLimit(nextVal: (nextVal + 0.5) as Int); }
		);

		local Row is undoLimitRow: Row(
			gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
			children: Array([
				undoLimitInput,
				ScrapButton(
					label: SpecEditStrings:BTN_RESET,
					minWidthPt: SpecEditNumerics:RESET_BTN_WIDTH_PT,
					tooltip: SpecEditStrings:TOOLTIP_RESET_UNDO_LIMIT,
					onClick: local Function(){ vm:resetUndoLimit(); }
				)
			])
		);

		local Grid is defaultsGrid: Grid(
			columns: 2,
			colGapPt: SpecEditNumerics:GRID_COL_GAP_PT,
			rowGapPt: SpecEditNumerics:INTERFACE_ROW_GAP_PT,
			flexCols: Array([true, false]),
			children: Array([
				:settingLabel(title: SpecEditStrings:LABEL_DEFAULT_MONO, subtitle: SpecEditStrings:DESC_DEFAULT_MONO),
				monoSwitch,
				:settingLabel(title: SpecEditStrings:LABEL_DEFAULT_WRAP, subtitle: SpecEditStrings:DESC_DEFAULT_WRAP),
				wrapSwitch,
				:settingLabel(title: SpecEditStrings:LABEL_SHOW_TREE, subtitle: SpecEditStrings:DESC_SHOW_TREE),
				treeSwitch,
				:settingLabel(title: SpecEditStrings:LABEL_UNDO_LIMIT, subtitle: SpecEditStrings:DESC_UNDO_LIMIT),
				undoLimitRow
			])
		);

		return Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Label(text: SpecEditStrings:SETTINGS_LABEL_INTERFACE, heading: true),
				Frame(
					title: SpecEditStrings:SECTION_INTERFACE_DEFAULTS,
					fillBg: true,
					child: defaultsGrid
				)
			])
		);
	}

	## Syncs all three default switches with the current model flags.
	Function is sync(){
		monoSwitch:setChecked(next: vm:model:defaultMonospace);
		wrapSwitch:setChecked(next: vm:model:defaultWrap);
		treeSwitch:setChecked(next: vm:model:defaultShowFileTree);
		undoLimitInput:setValue(next: vm:model:undoLimit as Float);
	}
}