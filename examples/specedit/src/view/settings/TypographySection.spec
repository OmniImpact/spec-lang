#! Package specedit:view:settings
#! Pure CIMV typography section (document font offset and base UI font size) of Appearance settings.

Class of BaseView is TypographySection{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'coordinator', 'interfaces', ISettingsCoordinator]
	];

	## Builds the reactive typography settings section.
	Function of Node is build(ISettingsCoordinator is coord){
		Column(
			gapPt: 6.0,
			children: Array([
				Label(text: SpecEditStrings:SECTION_TYPOGRAPHY, bold: true),
				Panel(
					child: Grid(
						columns: 2,
						colGapPt: SpecEditNumerics:GRID_COL_GAP_PT,
						rowGapPt: SpecEditNumerics:GRID_ROW_GAP_PT,
						fitColumns: true,
						children: Array([
							settingLabel(title: SpecEditStrings:LABEL_DOC_FONT_OFFSET, subtitle: SpecEditStrings:DESC_DOC_FONT_OFFSET),
							Row(
								gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
								children: Array([
									NumberInput(
										value: coord:getDocTextDeltaPt(),
										minVal: SpecEditNumerics:DOC_DELTA_MIN_PT,
										maxVal: SpecEditNumerics:DOC_DELTA_MAX_PT,
										step: SpecEditNumerics:FONT_STEP_PT,
										decimals: 0,
										suffix: SpecEditStrings:UNIT_PT_SUFFIX,
										minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
										tooltip: SpecEditStrings:TOOLTIP_DOC_FONT_OFFSET,
										onChange: coord:setDocTextDelta
									),
									Button(
										label: SpecEditStrings:BTN_RESET,
										tooltip: SpecEditStrings:TOOLTIP_RESET_DOC_FONT,
										onClick: coord:resetDocTextDelta
									)
								])
							),
							settingLabel(title: SpecEditStrings:LABEL_UI_FONT_SIZE, subtitle: SpecEditStrings:DESC_UI_FONT_SIZE),
							Row(
								gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
								children: Array([
									NumberInput(
										value: coord:getBaseTextPt(),
										minVal: 8.0,
										maxVal: 20.0,
										step: SpecEditNumerics:FONT_STEP_PT,
										decimals: 0,
										suffix: SpecEditStrings:UNIT_PT_SUFFIX,
										minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
										tooltip: SpecEditStrings:TOOLTIP_UI_FONT_SIZE,
										onChange: coord:setBaseTextPt
									),
									Button(
										label: SpecEditStrings:BTN_RESET,
										tooltip: SpecEditStrings:TOOLTIP_RESET_UI_FONT,
										onClick: coord:resetBaseTextPt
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
