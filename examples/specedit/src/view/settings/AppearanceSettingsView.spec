#! Package specedit:view:settings
#! Appearance settings category view composing ThemeScaleSection and TypographySection.

Class of BaseView is AppearanceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', [ThemeScaleSection, TypographySection]]
	];

	SettingsViewModel is vm: SettingsViewModel();
	ThemeScaleSection is themeScaleSection: ThemeScaleSection(vm: SettingsViewModel());
	TypographySection is typographySection: TypographySection(vm: SettingsViewModel());

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:themeScaleSection: ThemeScaleSection(vm: vm);
		:typographySection: TypographySection(vm: vm);
	}

	Function of Node is build(){
		local Button is resetAllBtn: Button(
			label: SpecEditStrings:BTN_RESET_ALL,
			onClick: local Function(){ :vm:resetAppearance(); }
		);
		resetAllBtn:tooltip: SpecEditStrings:TOOLTIP_RESET_APPEARANCE;

		Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Row(
					gapPt: SpecEditNumerics:SECTION_HEADER_GAP_PT,
					flexFlags: Array([true, false]),
					children: Array([
						Label(text: SpecEditStrings:SETTINGS_LABEL_APPEARANCE, bold: true, sizeMultiplier: 1.15),
						resetAllBtn
					])
				),
				:themeScaleSection:build(),
				:typographySection:build()
			])
		)
	}

	Function is sync(){
		:themeScaleSection:sync();
		:typographySection:sync();
	}
}
