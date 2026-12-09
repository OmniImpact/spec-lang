#! Package specedit:view:settings
#! Pure CIMV Interface settings category view using Grid, Panel, Label, Switch, and NumberInput.

Class of BaseView is InterfaceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'coordinator', 'interfaces', ISettingsCoordinator]
	];

	## Builds the reactive Interface settings category view.
	Function of Node is build(ISettingsCoordinator is coord){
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
							settingLabel(title: SpecEditStrings:LABEL_DEFAULT_MONO, subtitle: SpecEditStrings:DESC_DEFAULT_MONO),
							Switch(
								checked: coord:getDefaultMonospace(),
								tooltip: SpecEditStrings:TOOLTIP_DEFAULT_MONO,
								onChange: coord:onDefaultMonoChanged
							),
							settingLabel(title: SpecEditStrings:LABEL_DEFAULT_WRAP, subtitle: SpecEditStrings:DESC_DEFAULT_WRAP),
							Switch(
								checked: coord:getDefaultWrap(),
								tooltip: SpecEditStrings:TOOLTIP_DEFAULT_WRAP,
								onChange: coord:onDefaultWrapChanged
							),
							settingLabel(title: SpecEditStrings:LABEL_SHOW_TREE, subtitle: SpecEditStrings:DESC_SHOW_TREE),
							Switch(
								checked: coord:getDefaultShowFileTree(),
								tooltip: SpecEditStrings:TOOLTIP_SHOW_TREE,
								onChange: coord:onDefaultShowTreeChanged
							),
							settingLabel(title: SpecEditStrings:LABEL_UNDO_LIMIT, subtitle: SpecEditStrings:DESC_UNDO_LIMIT),
							Row(
								gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
								children: Array([
									NumberInput(
										value: coord:getUndoLimit(),
										minVal: SpecEditNumerics:UNDO_LIMIT_MIN as Float,
										maxVal: SpecEditNumerics:UNDO_LIMIT_MAX as Float,
										step: SpecEditNumerics:UNDO_LIMIT_STEP as Float,
										decimals: 0,
										minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
										tooltip: SpecEditStrings:TOOLTIP_UNDO_LIMIT,
										onChange: coord:setUndoLimitFloat
									),
									Button(
										label: SpecEditStrings:BTN_RESET,
										tooltip: SpecEditStrings:TOOLTIP_RESET_UNDO_LIMIT,
										onClick: coord:resetUndoLimit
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
