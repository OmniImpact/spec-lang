#! Package specedit:view
#! Pure CIMV floating popover for Find Across Files driven by [IFileSearchCoordinator].

Class of SuitView is FileSearchPopoverView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', [Button, Label, SelectDropdown, SuitView, TextInput]],
		['base', 'wardrobe', [ListView, Popover]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', 'interfaces', IFileSearchCoordinator]
	];

	## Builds the reactive Find Across Files popover anchored to [anchor].
	held Function of Popover is build(IFileSearchCoordinator is coord, Node is anchor){
		Popover(
			anchor: anchor,
			open: coord:getOpen(),
			content: Column(
				gapPt: 6.0,
				flexFlags: Array([false, false, false, false, true]),
				children: Array([
					Row(
						gapPt: 6.0,
						children: Array([Label(text: SpecEditStrings:FILE_SEARCH_TITLE, bold: true)])
					),
					Row(
						gapPt: 4.0,
						flexFlags: Array([true, false, false, false]),
						children: Array([
							TextInput(
								placeholder: SpecEditStrings:FILE_SEARCH_QUERY_PLACEHOLDER,
								clearable: true,
								focused: coord:getQueryInputFocused(),
								onChange: coord:onQueryChanged,
								onSubmit: coord:onSearchSubmit
							),
							Button(
								label: 'Aa',
								compact: true,
								tooltip: 'Match Case',
								onClick: coord:toggleMatchCase
							),
							Button(
								label: 'W',
								compact: true,
								tooltip: 'Whole Word',
								onClick: coord:toggleWholeWord
							),
							Button(
								label: SpecEditStrings:FILE_SEARCH_BTN_LABEL,
								compact: true,
								onClick: coord:runSearch
							)
						])
					),
					Row(
						gapPt: 6.0,
						flexFlags: Array([false, false, true]),
						children: Array([
							Label(text: SpecEditStrings:FILE_SEARCH_IN_LABEL, muted: true),
							SelectDropdown(
								compact: true,
								optionsEmitter: coord:getLocationLabels(),
								selectedIndex: coord:getSelectedLocationIndex(),
								onSelect: coord:selectLocation
							),
							TextInput(
								placeholder: SpecEditStrings:FILE_SEARCH_FILTER_PLACEHOLDER,
								clearable: true,
								focused: coord:getFilterInputFocused(),
								onChange: coord:onFilterChanged,
								onSubmit: coord:onSearchSubmit
							)
						])
					),
					Label(text: coord:getStatusText(), muted: true),
					ListView(
						itemsEmitter: coord:getResultLabels(),
						minWidthPt: 460.0,
						heightPt: 220.0,
						onSelect: coord:selectResult
					)
				])
			),
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: true,
			resizable: true,
			maxWidthPt: 580.0,
			maxHeightPt: 420.0
		)
	}
}
