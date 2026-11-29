#! Package specedit:view:settings
#! Typography section (document font offset and base UI font size) of Appearance settings.

Class of BaseView is TypographySection{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'fabric', Theme],
		['base', 'sew', Grid],
		['base', 'scrap', [Frame, NumberInput]],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	NumberInput is docDeltaInput: NumberInput();
	NumberInput is baseTextInput: NumberInput();

	## Initializes the Typography section with [vm].
	##
	## @param vm: Parent [SettingsViewModel].
	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:docDeltaInput: NumberInput();
		:baseTextInput: NumberInput();
	}

	## Builds the Typography frame with document font-offset and base UI font-size inputs.
	##
	## @return: Configured [Frame] node.
	Function of SewNode is build(){
		:docDeltaInput: NumberInput(
			value: vm:model:docTextDeltaPt,
			minVal: SpecEditNumerics:DOC_DELTA_MIN_PT,
			maxVal: SpecEditNumerics:DOC_DELTA_MAX_PT,
			step: SpecEditNumerics:FONT_STEP_PT,
			decimals: 0,
			suffix: SpecEditStrings:UNIT_PT_SUFFIX,
			minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
			tooltip: SpecEditStrings:TOOLTIP_DOC_FONT_OFFSET,
			onChange: local Function(Float is nextVal){ vm:setDocTextDelta(nextVal: nextVal); }
		);

		:baseTextInput: NumberInput(
			value: vm:model:baseTextPt,
			minVal: Theme:MIN_BASE_TEXT_PT,
			maxVal: Theme:MAX_BASE_TEXT_PT,
			step: SpecEditNumerics:FONT_STEP_PT,
			decimals: 0,
			suffix: SpecEditStrings:UNIT_PT_SUFFIX,
			minWidthPt: SpecEditNumerics:NUMBER_INPUT_MIN_WIDTH_PT,
			tooltip: SpecEditStrings:TOOLTIP_UI_FONT_SIZE,
			onChange: local Function(Float is nextVal){ vm:setBaseTextPt(nextVal: nextVal); }
		);

		local Row is docSizeRow: Row(
			gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
			children: Array([
				docDeltaInput,
				ScrapButton(
					label: SpecEditStrings:BTN_RESET,
					minWidthPt: SpecEditNumerics:RESET_BTN_WIDTH_PT,
					tooltip: SpecEditStrings:TOOLTIP_RESET_DOC_FONT,
					onClick: local Function(){ vm:resetDocTextDelta(); }
				)
			])
		);

		local Row is baseTextRow: Row(
			gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
			children: Array([
				baseTextInput,
				ScrapButton(
					label: SpecEditStrings:BTN_RESET,
					minWidthPt: SpecEditNumerics:RESET_BTN_WIDTH_PT,
					tooltip: SpecEditStrings:TOOLTIP_RESET_UI_FONT,
					onClick: local Function(){ vm:resetBaseTextPt(); }
				)
			])
		);

		:sync();

		return Frame(
			title: SpecEditStrings:SECTION_TYPOGRAPHY,
			fillBg: true,
			child: Grid(
				columns: 2,
				colGapPt: SpecEditNumerics:GRID_COL_GAP_PT,
				rowGapPt: SpecEditNumerics:GRID_ROW_GAP_PT,
				flexCols: Array([true, false]),
				children: Array([
					:settingLabel(title: SpecEditStrings:LABEL_DOC_FONT_OFFSET, subtitle: SpecEditStrings:DESC_DOC_FONT_OFFSET),
					docSizeRow,
					:settingLabel(title: SpecEditStrings:LABEL_UI_FONT_SIZE, subtitle: SpecEditStrings:DESC_UI_FONT_SIZE),
					baseTextRow
				])
			)
		);
	}

	## Syncs both font-size inputs with the current model values.
	Function is sync(){
		docDeltaInput:setValue(next: vm:model:docTextDeltaPt);
		baseTextInput:setValue(next: vm:model:baseTextPt);
	}
}
