#! Package specedit:view:settings
#! Locations settings category view using Row, Column, Frame, and PinnedLocationsList.

Class of BaseView is LocationsSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'scrap', Frame],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', SettingsViewModel],
		['specedit', 'view', 'settings', PinnedLocationsList]
	];

	SettingsViewModel is vm: SettingsViewModel();
	PinnedLocationsList is listView: PinnedLocationsList(vm: SettingsViewModel());

	## Initializes the Locations settings view with [vm].
	##
	## @param vm: Parent [SettingsViewModel].
	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
		:listView: PinnedLocationsList(vm: vm);
	}

	## Builds the Locations category layout with Pin Current / Add Location actions and reorderable list.
	##
	## @return: Root [SewNode] for the Locations route.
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

	## Invalidates the pinned-locations list so newly added/reordered entries repaint.
	Function is sync(){
		listView:invalidate();
	}
}