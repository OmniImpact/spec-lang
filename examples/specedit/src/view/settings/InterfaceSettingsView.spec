#! Package specedit:view:settings
#! Interface settings category view using Grid, Panel, Label, and Switch.

Class of BaseView is InterfaceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Node, Column, Grid, Row]],
		['base', 'scrap', [Panel, NumberInput, Switch]],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	Switch is monoSwitch: Switch();
	Switch is wrapSwitch: Switch();
	Switch is treeSwitch: Switch();
	NumberInput is undoLimitInput: NumberInput();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
	}

	Function of Node is build(){
		:monoSwitch: Switch(
			checked: :vm:model:defaultMonospace,
			onChange: local Function(Boolean is _next){ :vm:toggleDefaultMonospace(); }
		);
		:monoSwitch:tooltip: SpecEditStrings:TOOLTIP_DEFAULT_MONO;
		:wrapSwitch: Switch(
			checked: :vm:model:defaultWrap,
			onChange: local Function(Boolean is _next){ :vm:toggleDefaultWrap(); }
		);
		:wrapSwitch:tooltip: SpecEditStrings:TOOLTIP_DEFAULT_WRAP;
		:treeSwitch: Switch(
			checked: :vm:model:defaultShowFileTree,
			onChange: local Function(Boolean is _next){ :vm:toggleDefaultShowFileTree(); }
		);
		:treeSwitch:tooltip: SpecEditStrings:TOOLTIP_SHOW_TREE;
		:undoLimitInput: NumberInput(
			value: :vm:model:undoLimit as Float,
			minVal: SpecEditNumerics:UNDO_LIMIT_MIN as Float,
			maxVal: SpecEditNumerics:UNDO_LIMIT_MAX as Float,
			step: SpecEditNumerics:UNDO_LIMIT_STEP as Float,
			decimals: 0,
			minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
			tooltip: SpecEditStrings:TOOLTIP_UNDO_LIMIT,
			onChange: local Function(Float is nextVal){ :vm:setUndoLimit(nextVal: (nextVal + 0.5) as Int); }
		);

		local Button is resetUndoBtn: Button(
			label: SpecEditStrings:BTN_RESET,
			onClick: local Function(){ :vm:resetUndoLimit(); }
		);
		resetUndoBtn:tooltip: SpecEditStrings:TOOLTIP_RESET_UNDO_LIMIT;

		Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Label(text: SpecEditStrings:SETTINGS_LABEL_INTERFACE, bold: true, sizeMultiplier: 1.15),
				Label(text: SpecEditStrings:SECTION_INTERFACE_DEFAULTS, bold: true),
				Panel(
					child: Grid(
						columns: 2,
						colGapPt: SpecEditNumerics:GRID_COL_GAP_PT,
						rowGapPt: SpecEditNumerics:INTERFACE_ROW_GAP_PT,
						fitColumns: true,
						children: Array([
							:settingLabel(title: SpecEditStrings:LABEL_DEFAULT_MONO, subtitle: SpecEditStrings:DESC_DEFAULT_MONO),
							:monoSwitch,
							:settingLabel(title: SpecEditStrings:LABEL_DEFAULT_WRAP, subtitle: SpecEditStrings:DESC_DEFAULT_WRAP),
							:wrapSwitch,
							:settingLabel(title: SpecEditStrings:LABEL_SHOW_TREE, subtitle: SpecEditStrings:DESC_SHOW_TREE),
							:treeSwitch,
							:settingLabel(title: SpecEditStrings:LABEL_UNDO_LIMIT, subtitle: SpecEditStrings:DESC_UNDO_LIMIT),
							Row(
								gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
								children: Array([
									:undoLimitInput,
									resetUndoBtn
								])
							)
						])
					)
				)
			])
		)
	}

	Function is sync(){
		:monoSwitch:checked: :vm:model:defaultMonospace;
		:wrapSwitch:checked: :vm:model:defaultWrap;
		:treeSwitch:checked: :vm:model:defaultShowFileTree;
		:undoLimitInput:setValue(next: :vm:model:undoLimit as Float);
	}
}
