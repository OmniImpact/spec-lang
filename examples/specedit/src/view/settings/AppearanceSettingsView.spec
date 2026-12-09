#! Package specedit:view:settings
#! Pure CIMV Appearance settings category view composing [ThemeScaleSection] and [TypographySection].

Class of BaseView is AppearanceSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'coordinator', 'interfaces', ISettingsCoordinator],
		['specedit', 'view', 'settings', [ThemeScaleSection, TypographySection]]
	];

	## Builds the reactive Appearance settings category view.
	Function of Node is build(ISettingsCoordinator is coord){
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
							onClick: coord:resetAppearance
						)
					])
				),
				ThemeScaleSection():build(coord: coord),
				TypographySection():build(coord: coord)
			])
		)
	}
}
