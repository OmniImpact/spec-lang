#! Package specedit:view:settings
#! Interface settings category view using Grid, Panel, Label, and Switch.

Class of BaseView is InterfaceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
	}

	Function of Node is build(){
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
							Switch(
								checked: :vm:defaultMonospace,
								tooltip: SpecEditStrings:TOOLTIP_DEFAULT_MONO,
								onChange: local Function(Boolean is _next){ :vm:toggleDefaultMonospace(); }
							),
							:settingLabel(title: SpecEditStrings:LABEL_DEFAULT_WRAP, subtitle: SpecEditStrings:DESC_DEFAULT_WRAP),
							Switch(
								checked: :vm:defaultWrap,
								tooltip: SpecEditStrings:TOOLTIP_DEFAULT_WRAP,
								onChange: local Function(Boolean is _next){ :vm:toggleDefaultWrap(); }
							),
							:settingLabel(title: SpecEditStrings:LABEL_SHOW_TREE, subtitle: SpecEditStrings:DESC_SHOW_TREE),
							Switch(
								checked: :vm:defaultShowFileTree,
								tooltip: SpecEditStrings:TOOLTIP_SHOW_TREE,
								onChange: local Function(Boolean is _next){ :vm:toggleDefaultShowFileTree(); }
							),
							:settingLabel(title: SpecEditStrings:LABEL_UNDO_LIMIT, subtitle: SpecEditStrings:DESC_UNDO_LIMIT),
							Row(
								gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
								children: Array([
									NumberInput(
										value: :vm:undoLimit,
										minVal: SpecEditNumerics:UNDO_LIMIT_MIN as Float,
										maxVal: SpecEditNumerics:UNDO_LIMIT_MAX as Float,
										step: SpecEditNumerics:UNDO_LIMIT_STEP as Float,
										decimals: 0,
										minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
										tooltip: SpecEditStrings:TOOLTIP_UNDO_LIMIT,
										onChange: local Function(Float is nextVal){ :vm:setUndoLimit(nextVal: (nextVal + 0.5) as Int); }
									),
									Button(
										label: SpecEditStrings:BTN_RESET,
										tooltip: SpecEditStrings:TOOLTIP_RESET_UNDO_LIMIT,
										onClick: local Function(){ :vm:resetUndoLimit(); }
									)
								])
							)
						])
					)
				)
			])
		)
	}
}
