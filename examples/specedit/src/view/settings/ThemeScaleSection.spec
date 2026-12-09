#! Package specedit:view:settings
#! Pure CIMV theme preset and UI zoom section of Appearance settings.

Class of BaseView is ThemeScaleSection{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'coordinator', 'interfaces', ISettingsCoordinator]
	];

	## Builds the reactive theme preset and UI zoom section.
	Function of Node is build(ISettingsCoordinator is coord){
		Column(
			gapPt: 6.0,
			children: Array([
				Label(text: SpecEditStrings:SECTION_THEME_SCALE, bold: true),
				Panel(
					child: Grid(
						columns: 2,
						colGapPt: SpecEditNumerics:GRID_COL_GAP_PT,
						rowGapPt: SpecEditNumerics:GRID_ROW_GAP_PT,
						fitColumns: true,
						children: Array([
							settingLabel(title: SpecEditStrings:LABEL_COLOR_THEME, subtitle: SpecEditStrings:DESC_COLOR_THEME),
							SectionH(
								segmented: true,
								options: coord:themeLabels(),
								selectedIndex: coord:getThemePresetIdx(),
								onSelect: coord:selectThemeByIndex
							),
							settingLabel(title: SpecEditStrings:LABEL_UI_ZOOM, subtitle: SpecEditStrings:DESC_UI_ZOOM),
							SectionH(
								segmented: true,
								options: coord:zoomLabels(),
								selectedIndex: coord:getZoomPresetIdx(),
								onSelect: coord:selectZoomByIndex
							)
						])
					)
				)
			])
		)
	}
}
