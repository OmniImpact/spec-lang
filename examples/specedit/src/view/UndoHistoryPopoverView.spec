#! Package specedit:view
#! Pure CIMV floating popover displaying the Undo History timeline driven by [IUndoHistoryCoordinator].

Class of SuitView is UndoHistoryPopoverView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', [Label, SuitView]],
		['base', 'wardrobe', [Popover, TableView, TextAlign]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', 'interfaces', IUndoHistoryCoordinator]
	];

	## Builds the reactive Undo History popover anchored to [anchor].
	held Function of Popover is build(IUndoHistoryCoordinator is coord, Node is anchor){
		Popover(
			anchor: anchor,
			open: coord:getOpen(),
			content: Column(
				gapPt: 6.0,
				flexFlags: Array([false, true]),
				children: Array([
					Row(
						gapPt: 6.0,
						children: Array([Label(text: SpecEditStrings:UNDO_HISTORY_TITLE, bold: true)])
					),
					TableView(
						columns: Array(['Time', 'Type', 'Change', 'Action']),
						colWidthsPt: Array([56.0, 64.0, 200.0, 68.0]),
						rowsEmitter: coord:getRows(),
						sortable: false,
						autoSort: false,
						headerAlign: TextAlign:CENTER,
						flexCol: 2,
						emptyText: SpecEditStrings:UNDO_HISTORY_EMPTY,
						rowHeightPt: 26.0,
						minWidthPt: 380.0,
						heightPt: 240.0,
						onSelect: coord:restoreRow
					)
				])
			),
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: false,
			resizable: true,
			maxWidthPt: 432.0,
			maxHeightPt: 320.0,
			onOpenChange: coord:setOpen
		)
	}
}
