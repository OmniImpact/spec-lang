#! Package specedit:coordinator
#! Coordinator owning Undo History timeline formatting, open state, and step restoration.

Class of BaseCoordinator, IUndoHistoryCoordinator is UndoHistoryCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, ListEmitter]],
		['base', 'sys', [DateTime, Time]],
		['base', 'sys', as DateTime()],
		['base', 'scrap', [TextEditOp, UndoHistory]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', IUndoHistoryCoordinator]
	];

	BoolEmitter is open: (initial: false);
	ListEmitter of Array of String is rowsEmitter: ();
	Time is clock: ();

	Array of Int is cachedStepIndices: Array();
	Int is cachedCursorIdx: 0;

	Function is openChangedHandler: local Function(Boolean is _open){};
	Function is restoreHandler: local Function(Int is _stepIdx){};
	Function of UndoHistory is historyProvider: local Function of UndoHistory(){ UndoHistory() };

	replace Function is init(
		Function is onOpenChanged: local Function(Boolean is _open){},
		Function is onRestore: local Function(Int is _stepIdx){},
		Function of UndoHistory is historyProvider: local Function of UndoHistory(){ UndoHistory() }
	){
		openChangedHandler: onOpenChanged;
		restoreHandler: onRestore;
		:historyProvider: historyProvider;
	}

	replace Function of BoolEmitter is getOpen(){ open }
	replace Function of ListEmitter of Array of String is getRows(){ rowsEmitter }

	local Function of String is formatHistoryTime(Int is tsMs, Int is nowMs){
		if { tsMs <= 0 } then { return '—'; }
		local Int is diffSec: (nowMs - tsMs) / 1000;
		if { diffSec < 1 } then { return 'now'; }
		if { diffSec < 60 } then { return "{{diffSec}}s"; }
		if { diffSec <= 600 } then { return "{{diffSec / 60}}m"; }
		local DateTime is dt: DateTime:fromLocalEpochMs(epochMs: tsMs);
		local Int is h24: dt:getHour();
		local Int is min: dt:getMinute();
		local String is ampm: if({ h24 >= 12 }, { 'pm' }, { 'am' });
		local Int is h12: dt:hour12();
		local String is minStr: if({ min < 10 }, { "0{{min}}" }, { min as String });
		return "{{h12}}:{{minStr}} {{ampm}}";
	}

	local Function of String is actionLabel(Int is stepIdx, Int is cursorIdx){
		return match(when: [
			{ stepIdx == cursorIdx }: { 'Current' },
			{ stepIdx < cursorIdx }:  { 'Revert' },
			else:                     { 'Apply' }
		]);
	}

	## Rebuilds formatted timeline rows from the active [UndoHistory] and emits them.
	Function is refresh(){
		local UndoHistory is hist: historyProvider();
		local Array of TextEditOp is ops: hist:ops;
		local Int is nowMs: clock:nowMs();
		cachedCursorIdx: hist:cursor;
		local [Array of String] is nextRows: [];
		local Array of Int is nextSteps: Array();
		if { ops:length() > 0 } then {
			downto (ops:length() - 1) 0 { (Int is i)
				local Int is stepIdx: i + 1;
				local TextEditOp is op: ops:get(index: i);
				local String is tStr: formatHistoryTime(tsMs: op:timestampMs, nowMs: nowMs);
				local String is cStr: if({ op:changeSummary != '' }, { op:changeSummary }, { op:label });
				local String is actStr: actionLabel(stepIdx: stepIdx, cursorIdx: cachedCursorIdx);
				nextRows:push(item: Array([tStr, op:changeType, cStr, actStr]));
				nextSteps:add(item: stepIdx);
			}
			local String is initAct: actionLabel(stepIdx: 0, cursorIdx: cachedCursorIdx);
			nextRows:push(item: Array(['—', 'Initial', SpecEditStrings:UNDO_HISTORY_INITIAL, initAct]));
			nextSteps:add(item: 0);
		}
		cachedStepIndices: nextSteps;
		rowsEmitter:emit(value: nextRows);
	}

	## Refreshes the timeline only when the popover is currently open.
	Function is refreshIfOpen(){
		if { open:current() } then { refresh(); }
	}

	## Toggles popover visibility.
	Function is toggle(){
		setOpen(next: !open:current());
	}

	replace Function is setOpen(Boolean is next){
		if { next } then { refresh(); }
		if { open:current() != next } then {
			open:emit(value: next);
		}
		openChangedHandler(next);
	}

	replace Function is restoreRow(Int is rowIdx){
		if { rowIdx < 0 || rowIdx >= cachedStepIndices:length() } then { return; }
		local Int is stepIdx: cachedStepIndices:get(index: rowIdx);
		if { stepIdx == cachedCursorIdx } then { return; }
		restoreHandler(stepIdx);
		refresh();
	}
}
