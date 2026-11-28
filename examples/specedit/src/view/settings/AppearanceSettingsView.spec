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
	ThemeScaleSection is themeScaleSection: ThemeScaleSection(vm: SettingsViewModel());
	TypographySection is typographySection: TypographySection(vm: SettingsViewModel());

	## Initializes the Appearance view with the shared [SettingsViewModel].
	##
	## @param vm: Parent [SettingsViewModel].
	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:themeScaleSection: ThemeScaleSection(vm: vm);
		:typographySection: TypographySection(vm: vm);
	}

	## Builds the Appearance category layout composing Theme & Scale and Typography sections.
	##
	## @return: Root [SewNode] for the Appearance route.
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

	## Syncs both child sections with the latest model state.
	Function is sync(){
		themeScaleSection:sync();
		typographySection:sync();
	}
}
