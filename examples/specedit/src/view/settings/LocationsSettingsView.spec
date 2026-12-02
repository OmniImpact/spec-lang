#! Package specedit:view:settings
#! Locations settings category view using Row, Column, Panel, and PinnedLocationsList.

Class of BaseView is LocationsSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', Node],
		['base', 'scrap', Panel],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', PinnedLocationsList]
	];

	SettingsViewModel is vm: SettingsViewModel();
	PinnedLocationsList is listView: PinnedLocationsList(vm: SettingsViewModel());

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:listView: PinnedLocationsList(vm: vm);
	}

	Function of Node is build(){
		:listView: PinnedLocationsList(vm: :vm);
		local Button is pinCurBtn: Button(
			label: SpecEditStrings:BTN_PIN_CURRENT,
			onClick: local Function(){ :vm:pinCurrentDirectory(); }
		);
		pinCurBtn:tooltip: SpecEditStrings:TOOLTIP_PIN_CURRENT;

		local Button is addLocBtn: Button(
			label: SpecEditStrings:BTN_ADD_LOCATION,
			onClick: local Function(){ :vm:requestAddLocation(); }
		);
		addLocBtn:tooltip: SpecEditStrings:TOOLTIP_ADD_LOCATION;

		Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				Row(
					gapPt: SpecEditNumerics:SECTION_HEADER_GAP_PT,
					flexFlags: Array([true, false]),
					children: Array([
						Label(text: SpecEditStrings:SETTINGS_LABEL_LOCATIONS, bold: true, sizeMultiplier: 1.15),
						Row(
							gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
							children: Array([pinCurBtn, addLocBtn])
						)
					])
				),
				Label(text: SpecEditStrings:SECTION_PINNED_LOCATIONS, bold: true),
				Panel(
					paddingPt: SpecEditNumerics:PINNED_FRAME_PAD_PT,
					child: :listView
				),
				Label(
					text: SpecEditStrings:HINT_REORDER_PINNED,
					style: TextStyle:CAPTION,
					useTextStyle: true,
					muted: true
				)
			])
		)
	}

	Function is sync(){
		:listView:markLayoutDirty();
	}
}
