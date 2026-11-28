#! Package specedit:view:settings
#! Locations settings category view using Row, Column, Frame, and PinnedLocationsList.

Class is LocationsSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'sew', Row],
		['base', 'fabric', TextStyle],
		['base', 'scrap', Frame],
		['base', 'scrap', Label],
		['base', 'scrap', ScrapButton],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', PinnedLocationsList]
	];

	SettingsViewModel is vm: SettingsViewModel();
	PinnedLocationsList is listView: PinnedLocationsList(vm: SettingsViewModel());

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:listView: PinnedLocationsList(vm: vm);
	}

	Function of SewNode is build(){
		:listView: PinnedLocationsList(vm: vm);

		local Row is headerRow: Row(
			gapPt: SpecEditNumerics:SECTION_HEADER_GAP_PT,
			flexFlags: Array([true, false]),
			children: Array([
				Label(text: SpecEditStrings:SETTINGS_LABEL_LOCATIONS, heading: true),
				Row(
					gapPt: SpecEditNumerics:CONTROL_ROW_GAP_PT,
					children: Array([
						ScrapButton(
							label: SpecEditStrings:BTN_PIN_CURRENT,
							minWidthPt: SpecEditNumerics:PIN_CURRENT_BTN_WIDTH_PT,
							tooltip: SpecEditStrings:TOOLTIP_PIN_CURRENT,
							onClick: local Function(){ vm:pinCurrentDirectory(); }
						),
						ScrapButton(
							label: SpecEditStrings:BTN_ADD_LOCATION,
							minWidthPt: SpecEditNumerics:ADD_LOCATION_BTN_WIDTH_PT,
							tooltip: SpecEditStrings:TOOLTIP_ADD_LOCATION,
							onClick: local Function(){ vm:requestAddLocation(); }
						)
					])
				)
			])
		);

		return Column(
			gapPt: SpecEditNumerics:SECTION_GAP_PT,
			children: Array([
				headerRow,
				Frame(
					title: SpecEditStrings:SECTION_PINNED_LOCATIONS,
					fillBg: true,
					padPt: SpecEditNumerics:PINNED_FRAME_PAD_PT,
					child: listView
				),
				Label(
					text: SpecEditStrings:HINT_REORDER_PINNED,
					style: TextStyle:CAPTION,
					muted: true
				)
			])
		);
	}

	Function is sync(){
		listView:invalidate();
	}
}