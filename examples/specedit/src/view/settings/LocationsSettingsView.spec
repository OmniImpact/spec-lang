#! Package specedit:view:settings
#! Pure CIMV Locations settings category view backed by reactive [ListView] with grip reordering.

Class of BaseView is LocationsSettingsView{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'wardrobe', ListView],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'coordinator', 'interfaces', ISettingsCoordinator]
	];

	## Builds the reactive Locations settings category view.
	Function of Node is build(ISettingsCoordinator is coord){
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
							children: Array([
								Button(
									label: SpecEditStrings:BTN_PIN_CURRENT,
									tooltip: SpecEditStrings:TOOLTIP_PIN_CURRENT,
									onClick: coord:pinCurrentDirectory
								),
								Button(
									label: SpecEditStrings:BTN_ADD_LOCATION,
									tooltip: SpecEditStrings:TOOLTIP_ADD_LOCATION,
									onClick: coord:requestAddLocation
								),
								Button(
									label: SpecEditStrings:BTN_REMOVE,
									enabled: coord:getCanRemoveSelectedPinned(),
									onClick: coord:removeSelectedPinned
								)
							])
						)
					])
				),
				Label(text: SpecEditStrings:SECTION_PINNED_LOCATIONS, bold: true),
				ListView(
					itemsEmitter: coord:getPinnedLabels(),
					reorderable: true,
					minWidthPt: 260.0,
					heightPt: 200.0,
					onSelect: coord:selectPinned,
					onReorder: coord:movePinned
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
}
