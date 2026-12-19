#! Package specifide:view:editor
#! Pure CIMV floating popover displaying the Undo History timeline.

## Builds the reactive Undo History popover anchored to [anchor].
Class is UndoHistoryPopoverView{
	replace [String] is namespace: ['specifide', 'view', 'editor'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', Label],
		['base', 'suit', 'layout', [Column, Node, Row]],
		['base', 'wardrobe', [Popover, TableView, TextAlign]],
		['specifide', 'coordinator', 'interfaces', IUndoHistoryCoordinator]
	];

	## Builds the reactive Undo History popover anchored to [anchor].
	held Function of Popover is build(IUndoHistoryCoordinator is coord, Node is anchor){
		return Popover(
			anchor: anchor,
			open: coord:getOpen(),
			content: Column(
				gapPt: 6.0,
				flexFlags: Array([false, true]),
				children: Array([
					Row(
						gapPt: 6.0,
						children: Array([Label(text: 'Undo History', bold: true) as Node])
					) as Node,
					TableView(
						columns: Array(['Time', 'Type', 'Change', 'Action']),
						colWidthsPt: Array([56.0, 64.0, 200.0, 68.0]),
						rowsEmitter: coord:getRows(),
						sortable: false,
						autoSort: false,
						headerAlign: TextAlign:CENTER,
						flexCol: 2,
						emptyText: 'No edit history yet.',
						rowHeightPt: 26.0,
						minWidthPt: 380.0,
						heightPt: 240.0,
						onSelect: coord:restoreRow
					) as Node
				])
			) as Node,
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: false,
			resizable: true,
			maxWidthPt: 432.0,
			maxHeightPt: 320.0,
			onOpenChange: coord:setOpen
		);
	}
}
