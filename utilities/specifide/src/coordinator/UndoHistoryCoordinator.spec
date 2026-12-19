#! Package specifide:coordinator
#! Coordinator owning Undo History timeline formatting, open state, and step restoration.

## Implements [IUndoHistoryCoordinator] over the injected [IEditorHost].
Class of IUndoHistoryCoordinator is UndoHistoryCoordinator{
	replace [String] is namespace: ['specifide', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, ListEmitter]],
		['base', 'struct', Array],
		['base', 'sys', [DateTime, Time]],
		['base', 'sys', as DateTime()],
		['specifide', 'coordinator', 'interfaces', [IEditorHost, IUndoHistoryCoordinator, NoOpEditorHost]]
	];

	local BoolEmitter is open: (initial: false);
	local ListEmitter of Array of String is rowsEmitter: ();
	local Time is clock: ();
	local Array of Int is cachedStepIndices: Array();
	local Int is cachedCursorIdx: 0;
	local IEditorHost is host: NoOpEditorHost();
	local Function(Int) is onRestoreCb: local Function(Int is _stepIdx){};

	## Initializes [UndoHistoryCoordinator] with [onRestore].
	replace Function is init(Function(Int) is onRestore: local Function(Int is _stepIdx){}){
		onRestoreCb: onRestore;
	}

	## Binds the [IEditorHost] port for querying undo history entries.
	Function is bindHost(IEditorHost is host){
		:host: host;
	}

	## Detaches the bound [IEditorHost] port.
	Function is unbindHost(){
		host: NoOpEditorHost();
	}

	## Clears callbacks and host references during teardown.
	Function is destroy(){
		onRestoreCb: local Function(Int is _stepIdx){};
		host: NoOpEditorHost();
	}

	replace Function of BoolEmitter is getOpen(){ return open; }
	replace Function of ListEmitter of Array of String is getRows(){ return rowsEmitter; }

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
		if { stepIdx == cursorIdx } then { return 'Current'; }
		if { stepIdx < cursorIdx } then { return 'Revert'; }
		return 'Apply';
	}

	## Rebuilds formatted timeline rows from the active undo history and emits them.
	Function is refresh(){
		local Int is opCount: host:undoOpCount();
		local Int is nowMs: clock:nowMs();
		cachedCursorIdx: host:undoCursor();
		local [Array of String] is nextRows: [];
		local Array of Int is nextSteps: Array();
		if { opCount > 0 } then {
			downto (opCount - 1) 0 { (Int is i)
				local Int is stepIdx: i + 1;
				local String is tStr: formatHistoryTime(tsMs: host:undoOpTimestampMs(index: i), nowMs: nowMs);
				local String is cStr: host:undoOpSummary(index: i);
				local String is actStr: actionLabel(stepIdx: stepIdx, cursorIdx: cachedCursorIdx);
				nextRows:push(item: Array([tStr, host:undoOpChangeType(index: i), cStr, actStr]));
				nextSteps:add(item: stepIdx);
			}
			local String is initAct: actionLabel(stepIdx: 0, cursorIdx: cachedCursorIdx);
			nextRows:push(item: Array(['—', 'Initial', 'Original state', initAct]));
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
	}

	replace Function is restoreRow(Int is rowIdx){
		if { rowIdx < 0 || rowIdx >= cachedStepIndices:length() } then { return; }
		local Int is stepIdx: cachedStepIndices:get(index: rowIdx);
		if { stepIdx == cachedCursorIdx } then { return; }
		local Function is cb: onRestoreCb;
		cb(stepIdx);
		refresh();
	}
}
