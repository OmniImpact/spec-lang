#! Package specedit:view:settings
#! Theme preset and UI zoom section of Appearance settings.

Class of BaseView is ThemeScaleSection{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'sew', Grid],
		['base', 'scrap', [Frame, SectionH]],
		['base', 'fabric', [Theme, ThemePreset]],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	SectionH is themeSection: SectionH();
	SectionH is zoomSection: SectionH();
	Array of Int is zoomValues: SpecEditNumerics:zoomPresets();

	## Initializes the Theme & Scale section with [vm].
	##
	## @param vm: Parent [SettingsViewModel].
	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:themeSection: SectionH();
		:zoomSection: SectionH();
	}

	local Function of Int is presetIndex(ThemePreset is preset){
		local Array of ThemePreset is presets: Theme:presets();
		local Int is i: 0;
		while({ i < presets:length() }, {
			if({ presets:get(index: i) == preset }, { return i; });
			i: i + 1;
		});
		return 0;
	}

	local Function of Int is zoomIndex(Int is pct){
		local Int is i: 0;
		while({ i < zoomValues:length() }, {
			if({ zoomValues:get(index: i) == pct }, { return i; });
			i: i + 1;
		});
		return SpecEditNumerics:DEFAULT_ZOOM_PRESET_IDX;
	}

	## Builds the Theme & Scale frame with theme preset and UI zoom segmented controls.
	##
	## @return: Configured [Frame] node.
	Function of SewNode is build(){
		local Array of ThemePreset is presets: Theme:presets();
		local Array of String is themeLabels: Array();
		presets:each(action: local Function(ThemePreset is p){
			themeLabels:add(item: Theme:presetLabel(preset: p));
		});
		:themeSection: SectionH(
			segmented: true,
			options: themeLabels,
			selectedIndex: :presetIndex(preset: vm:model:themePreset),
			itemMinWidthPt: SpecEditNumerics:THEME_OPT_MIN_WIDTH_PT,
			onSelect: local Function(Int is idx){
				local Array of ThemePreset is ps: Theme:presets();
				if({ idx >= 0 && idx < ps:length() }, {
					vm:selectTheme(preset: ps:get(index: idx));
				});
			}
		);

		local Array of String is zoomLabels: Array();
		zoomValues:each(action: local Function(Int is z){
			zoomLabels:add(item: (z as String) . SpecEditStrings:UNIT_PERCENT);
		});
		:zoomSection: SectionH(
			segmented: true,
			options: zoomLabels,
			selectedIndex: :zoomIndex(pct: vm:model:uiZoomPct),
			itemMinWidthPt: SpecEditNumerics:ZOOM_OPT_MIN_WIDTH_PT,
			onSelect: local Function(Int is idx){
				if({ idx >= 0 && idx < zoomValues:length() }, {
					vm:selectZoomPct(pct: zoomValues:get(index: idx));
				});
			}
		);

		:sync();

		return Frame(
			title: SpecEditStrings:SECTION_THEME_SCALE,
			fillBg: true,
			child: Grid(
				columns: 2,
				colGapPt: SpecEditNumerics:GRID_COL_GAP_PT,
				rowGapPt: SpecEditNumerics:GRID_ROW_GAP_PT,
				flexCols: Array([true, false]),
				children: Array([
					:settingLabel(title: SpecEditStrings:LABEL_COLOR_THEME, subtitle: SpecEditStrings:DESC_COLOR_THEME),
					themeSection,
					:settingLabel(title: SpecEditStrings:LABEL_UI_ZOOM, subtitle: SpecEditStrings:DESC_UI_ZOOM),
					zoomSection
				])
			)
		);
	}

	## Syncs theme and zoom segmented controls with the current model values.
	Function is sync(){
		themeSection:setSelectedIndex(index: :presetIndex(preset: vm:model:themePreset));
		zoomSection:setSelectedIndex(index: :zoomIndex(pct: vm:model:uiZoomPct));
	}
}
