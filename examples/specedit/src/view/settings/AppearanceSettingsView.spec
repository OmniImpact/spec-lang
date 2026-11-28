#! Package specedit:view:settings
#! Appearance settings category view composing ThemeScaleSection and TypographySection.

Class is AppearanceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'sew', Row],
		['base', 'scrap', Label],
		['base', 'scrap', ScrapButton],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', ThemeScaleSection],
		['specedit', 'view', 'settings', TypographySection]
	];

	SettingsViewModel is vm: SettingsViewModel();
	ThemeScaleSection is themeScaleSection: ThemeScaleSection(vm: SettingsViewModel());
	TypographySection is typographySection: TypographySection(vm: SettingsViewModel());

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:themeScaleSection: ThemeScaleSection(vm: vm);
		:typographySection: TypographySection(vm: vm);
	}

	Function of SewNode is build(){
		return Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Row(
					gapPt: SpecEditNumerics:SECTION_HEADER_GAP_PT,
					flexFlags: Array([true, false]),
					children: Array([
						Label(text: SpecEditStrings:SETTINGS_LABEL_APPEARANCE, heading: true),
						ScrapButton(
							label: SpecEditStrings:BTN_RESET_ALL,
							minWidthPt: SpecEditNumerics:RESET_ALL_BTN_WIDTH_PT,
							tooltip: SpecEditStrings:TOOLTIP_RESET_APPEARANCE,
							onClick: local Function(){ vm:resetAppearance(); }
						)
					])
				),
				themeScaleSection:build(),
				typographySection:build()
			])
		);
	}

	Function is sync(){
		themeScaleSection:sync();
		typographySection:sync();
	}
}
