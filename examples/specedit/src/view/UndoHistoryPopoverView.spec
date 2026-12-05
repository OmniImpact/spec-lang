#! Package specedit:view
#! Floating popover displaying the active document's undo history timeline with Revert / Apply controls.

Class of BaseView is UndoHistoryPopoverView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sys', [DateTime, Time]],
		['base', 'sys', as DateTime()],
		['base', 'scrap', [TextEditOp, UndoHistory]],
		['base', 'wardrobe', [CodeEditorView, Popover, TableView, TextAlign]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'view', BaseView],
		['specedit', 'viewmodel', EditorViewModel]
	];

	EditorViewModel is vm: EditorViewModel();
	CodeEditorView is editorBody: CodeEditorView();
	TableView is table: TableView();
	Column is panel: Column(gapPt: 6.0);
	Popover is popover: Popover();
	Time is clock: Time();

	replace Function is init(EditorViewModel is vm, CodeEditorView is editorBody, Node is anchor){
		:vm: vm;
		:editorBody: editorBody;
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
		panel: Column(
			gapPt: 6.0,
			flexFlags: Array([true, false]),
			children: Array([
				table,
				Row(
					flexFlags: Array([true, false]),
					children: Array([
						Node(),
						Label(text: SpecEditStrings:UNDO_HISTORY_TITLE, style: TextStyle:OVERLINE, useTextStyle: true, muted: true)
					])
				)
			])
		);
		popover: Popover(
			anchor: anchor,
			content: panel,
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: false,
			resizable: true,
			maxWidthPt: 432.0,
			maxHeightPt: 320.0,
			onOpenChange: local Function(Boolean is isOpen){
				:vm:setUndoHistoryOpen(open: isOpen);
			}
		);
	}

	local Function of String is formatHistoryTime(Int is tsMs, Int is nowMs){
		if({ tsMs <= 0 }, { return '—'; });
		local Int is diffSec: (nowMs - tsMs) / 1000;
		if({ diffSec < 1 }, { return 'now'; });
		if({ diffSec < 60 }, { return (diffSec as String) . 's'; });
		if({ diffSec <= 600 }, { return ((diffSec / 60) as String) . 'm'; });
		local DateTime is dt: DateTime:fromLocalEpochMs(epochMs: tsMs);
		local Int is h24: dt:getHour();
		local Int is min: dt:getMinute();
		local String is ampm: if({ h24 >= 12 }, { 'pm' }, { 'am' });
		local Int is h12: dt:hour12();
		local String is minStr: if({ min < 10 }, { '0' . (min as String) }, { min as String });
		return (h12 as String) . ':' . minStr . ' ' . ampm;
	}

	local Function of Node is historyActionButton(Int is stepIdx, Int is cursorIdx){
		local String is btnLabel: match(when: [
			{ stepIdx == cursorIdx }: { 'Current' },
			{ stepIdx < cursorIdx }:  { 'Revert' },
			else:                     { 'Apply' }
		]);
		Button(
			label: btnLabel,
			enabled: stepIdx != cursorIdx,
			compact: true,
			onClick: local Function(){
				vm:restoreUndoHistory(index: stepIdx);
				refresh();
			}
		)
	}

	## Rebuilds table rows and Revert/Apply action buttons from the active document's [UndoHistory].
	Function is refresh(){
		local UndoHistory is hist: editorBody:undoHistory();
		local Array of TextEditOp is ops: hist:ops;
		local Int is nowMs: clock:nowMs();
		local Int is curIdx: hist:cursor;
		local Array of Array of String is nextRows: Array();
		local Array of Int is stepIndices: Array();
		table:cellWidgets: Array();
		if({ ops:length() > 0 }, {
			downto(start: ops:length() - 1, end: 0, worker: local Function(Int is i){
				local Int is stepIdx: i + 1;
				local TextEditOp is op: ops:get(index: i);
				local String is tStr: formatHistoryTime(tsMs: op:timestampMs, nowMs: nowMs);
				local String is cStr: if({ op:changeSummary != '' }, { op:changeSummary }, { op:label });
				nextRows:add(item: Array([tStr, op:changeType, cStr, '']));
				stepIndices:add(item: stepIdx);
			});
			nextRows:add(item: Array(['—', 'Initial', SpecEditStrings:UNDO_HISTORY_INITIAL, '']));
			stepIndices:add(item: 0);
		});
		table:setRows(next: nextRows);
		times(count: stepIndices:length(), worker: local Function(Int is r){
			local Int is sIdx: stepIndices:get(index: r);
			table:setCellWidget(row: r, col: 3, widget: historyActionButton(stepIdx: sIdx, cursorIdx: curIdx));
		});
		table:markLayoutDirty();
		panel:markLayoutDirty();
	}

	## Refreshes the timeline if the popover is currently open.
	Function is refreshIfOpen(){
		if({ popover:isOpen }, { refresh(); });
	}

	## Toggles the undo-history popover open or closed.
	Function is toggle(){
		if({ popover:isOpen }, {
			popover:setOpen(next: false);
		}, {
			refresh();
			popover:setOpen(next: true);
		});
	}
}
