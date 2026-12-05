#! Package specedit:view:settings
#! Theme preset and UI zoom section of Appearance settings.

Class of BaseView is ThemeScaleSection{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'fabric', ThemePreset],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	Array of Int is zoomValues: SpecEditNumerics:zoomPresets();

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
	}

	local Function of Array of ThemePreset is allPresets(){
		return Array([ThemePreset:LIGHT, ThemePreset:DARK]);
	}

	local Function of String is labelOfPreset(ThemePreset is p){
		return if({ p == ThemePreset:DARK }, { 'Dark' }, { 'Light' });
	}

	Function of Node is build(){
		local Array of ThemePreset is presets: :allPresets();
		local Array of String is themeLabels: Array();
		presets:each(action: local Function(ThemePreset is p){
			themeLabels:add(item: :labelOfPreset(p: p));
		});
		local SectionH is themeSection: SectionH(
			segmented: true,
			options: themeLabels,
			onSelect: local Function(Int is idx){
				local Array of ThemePreset is ps: :allPresets();
				if({ idx >= 0 && idx < ps:length() }, {
					:vm:selectTheme(preset: ps:get(index: idx));
				});
			}
		);
		themeSection:bindSelectedIndex(emitter: :vm:themePresetIdx);

		local Array of String is zoomLabels: Array();
		:zoomValues:each(action: local Function(Int is z){
			zoomLabels:add(item: (z as String) . SpecEditStrings:UNIT_PERCENT);
		});
		local SectionH is zoomSection: SectionH(
			segmented: true,
			options: zoomLabels,
			onSelect: local Function(Int is idx){
				if({ idx >= 0 && idx < :zoomValues:length() }, {
					:vm:selectZoomPct(pct: :zoomValues:get(index: idx));
				});
			}
		);
		zoomSection:bindSelectedIndex(emitter: :vm:zoomPresetIdx);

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
							:settingLabel(title: SpecEditStrings:LABEL_COLOR_THEME, subtitle: SpecEditStrings:DESC_COLOR_THEME),
							themeSection,
							:settingLabel(title: SpecEditStrings:LABEL_UI_ZOOM, subtitle: SpecEditStrings:DESC_UI_ZOOM),
							zoomSection
						])
					)
				)
			])
		)
	}
}
