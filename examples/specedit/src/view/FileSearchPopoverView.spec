#! Package specedit:view
#! Pure CIMV floating popover for Find Across Files driven by [IFileSearchCoordinator].

Class of SuitView is FileSearchPopoverView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', [Button, Label, SelectDropdown, Spinner, SuitView, TextInput]],
		['base', 'wardrobe', [Popover, TableView, TextAlign]],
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
					Row(
						gapPt: 6.0,
						flexFlags: Array([false, true]),
						children: Array([
							Spinner(
								active: coord:getSearching(),
								visible: coord:getSearching(),
								indeterminate: true,
								sizePt: 14.0
							),
							Label(text: coord:getStatusText(), muted: true)
						])
					),
					TableView(
						columns: Array([
							SpecEditStrings:FILE_SEARCH_COL_LOCATION,
							SpecEditStrings:FILE_SEARCH_COL_LINE,
							SpecEditStrings:FILE_SEARCH_COL_PREVIEW
						]),
						colWidthsPt: Array([180.0, 48.0, 260.0]),
						rowsEmitter: coord:getResultRows(),
						sortable: false,
						autoSort: false,
						headerAlign: TextAlign:LEFT,
						headerAligns: Array([TextAlign:LEFT, TextAlign:RIGHT, TextAlign:LEFT]),
						flexCol: 2,
						minWidthPt: 488.0,
						heightPt: 220.0,
						onSelect: coord:selectResult
					)
				])
			),
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: false,
			closeOnEscape: false,
			resizable: true,
			maxWidthPt: 640.0,
			maxHeightPt: 420.0,
			onOpenChange: coord:setOpen
		)
	}
}
