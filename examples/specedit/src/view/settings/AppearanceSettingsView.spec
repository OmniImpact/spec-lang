#! Package specedit:view:settings
#! Appearance settings category view composing ThemeScaleSection and TypographySection.

Class of BaseView is AppearanceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', [ThemeScaleSection, TypographySection]]
	];

	SettingsViewModel is vm: SettingsViewModel();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
	}

	Function of Node is build(){
		Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Row(
					gapPt: SpecEditNumerics:SECTION_HEADER_GAP_PT,
					flexFlags: Array([true, false]),
					children: Array([
						Label(text: SpecEditStrings:SETTINGS_LABEL_APPEARANCE, bold: true, sizeMultiplier: 1.15),
						Button(
							label: SpecEditStrings:BTN_RESET_ALL,
							tooltip: SpecEditStrings:TOOLTIP_RESET_APPEARANCE,
							onClick: local Function(){ :vm:resetAppearance(); }
						)
					])
				),
				ThemeScaleSection(vm: :vm):build(),
				TypographySection(vm: :vm):build()
			])
		)
	}
}
