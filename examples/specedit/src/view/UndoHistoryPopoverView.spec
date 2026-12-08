#! Package specedit:view
#! Pure declarative floating popover displaying the Undo History timeline driven by [IUndoHistoryViewModel].

Class of SuitView is UndoHistoryPopoverView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'stitch', [Button, Label, SuitView]],
		['base', 'wardrobe', [Popover, TableView, TextAlign]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', 'interfaces', IUndoHistoryViewModel]
	];

	IUndoHistoryViewModel is vm: ();
	Popover is popover: ();
	TableView is table: ();
	SignalBag is signalBag: ();

	replace Function is init(IUndoHistoryViewModel is vm: (), Node is anchor: ()){
		:vm: vm;
		table: TableView(
			columns: Array(['Time', 'Type', 'Change', 'Action']),
			colWidthsPt: Array([56.0, 64.0, 200.0, 68.0]),
			sortable: false,
			autoSort: false,
			headerAlign: TextAlign:CENTER,
			flexCol: 2,
			emptyText: SpecEditStrings:UNDO_HISTORY_EMPTY,
			rowHeightPt: 26.0,
			minWidthPt: 380.0,
			heightPt: 240.0
		);
		popover: Popover(
			anchor: anchor,
			open: vm:getOpen(),
			content: Column(
				gapPt: 6.0,
				flexFlags: Array([false, true]),
				children: Array([
					Row(
						gapPt: 6.0,
						children: Array([Label(text: SpecEditStrings:UNDO_HISTORY_TITLE, bold: true)])
					),
					table
				])
			),
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: false,
			resizable: true,
			maxWidthPt: 432.0,
			maxHeightPt: 320.0,
			onOpenChange: local Function(Boolean is isOpen){ vm:setOpen(next: isOpen); }
		);
		signalBag:track(
			slot: 'undo_history_revision',
			emitter: vm:getRevision(),
			collector: vm:getRevision():collect(onEmit: local Function(Int is _rev){ syncTable(); })
		);
	}

	local Function of Node is actionButton(Int is stepIdx, Int is cursorIdx){
		local String is btnLabel: match(when: [
			{ stepIdx == cursorIdx }: { 'Current' },
			{ stepIdx < cursorIdx }:  { 'Revert' },
			else:                     { 'Apply' }
		]);
		Button(
			label: btnLabel,
			enabled: stepIdx != cursorIdx,
			compact: true,
			onClick: local Function(){ vm:restoreStep(stepIdx: stepIdx); }
		)
	}

	local Function is syncTable(){
		local Array of Int is steps: vm:stepIndices();
		local Int is curIdx: vm:currentCursorIndex();
		table:cellWidgets: Array();
		table:setRows(next: vm:rows());
		times steps:length() { (Int is r)
			table:setCellWidget(row: r, col: 3, widget: actionButton(stepIdx: steps:get(index: r), cursorIdx: curIdx));
		}
		table:markLayoutDirty();
	}
}
