#! Package specedit:view:settings
#! Typography section (document font offset and base UI font size) of Appearance settings.

Class of BaseView is TypographySection{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Node, Column, Grid]],
		['base', 'scrap', [Panel, NumberInput]],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	NumberInput is docDeltaInput: NumberInput();
	NumberInput is baseTextInput: NumberInput();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:docDeltaInput: NumberInput();
		:baseTextInput: NumberInput();
	}

	Function of Node is build(){
		:docDeltaInput: NumberInput(
			value: :vm:model:docTextDeltaPt,
			minVal: SpecEditNumerics:DOC_DELTA_MIN_PT,
			maxVal: SpecEditNumerics:DOC_DELTA_MAX_PT,
			step: SpecEditNumerics:FONT_STEP_PT,
			decimals: 0,
			suffix: SpecEditStrings:UNIT_PT_SUFFIX,
			minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
			tooltip: SpecEditStrings:TOOLTIP_DOC_FONT_OFFSET,
			onChange: local Function(Float is nextVal){ :vm:setDocTextDelta(nextVal: nextVal); }
		);

		:baseTextInput: NumberInput(
			value: :vm:model:baseTextPt,
			minVal: 8.0,
			maxVal: 20.0,
			step: SpecEditNumerics:FONT_STEP_PT,
			decimals: 0,
			suffix: SpecEditStrings:UNIT_PT_SUFFIX,
			minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
			tooltip: SpecEditStrings:TOOLTIP_UI_FONT_SIZE,
			onChange: local Function(Float is nextVal){ :vm:setBaseTextPt(nextVal: nextVal); }
		);

		local Button is resetDocBtn: Button(
			label: SpecEditStrings:BTN_RESET,
			onClick: local Function(){ :vm:resetDocTextDelta(); }
		);
		resetDocBtn:tooltip: SpecEditStrings:TOOLTIP_RESET_DOC_FONT;

		local Button is resetBaseBtn: Button(
			label: SpecEditStrings:BTN_RESET,
			onClick: local Function(){ :vm:resetBaseTextPt(); }
		);
		resetBaseBtn:tooltip: SpecEditStrings:TOOLTIP_RESET_UI_FONT;

		:sync();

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
							:settingLabel(title: SpecEditStrings:LABEL_DOC_FONT_OFFSET, subtitle: SpecEditStrings:DESC_DOC_FONT_OFFSET),
							Row(
								gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
								children: Array([
									:docDeltaInput,
									resetDocBtn
								])
							),
							:settingLabel(title: SpecEditStrings:LABEL_UI_FONT_SIZE, subtitle: SpecEditStrings:DESC_UI_FONT_SIZE),
							Row(
								gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
								children: Array([
									:baseTextInput,
									resetBaseBtn
								])
							)
						])
					)
				)
			])
		)
	}

	Function is sync(){
		:docDeltaInput:setValue(next: :vm:model:docTextDeltaPt);
		:baseTextInput:setValue(next: :vm:model:baseTextPt);
	}
}
