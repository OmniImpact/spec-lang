#! Package specedit:coordinator
#! Coordinator owning Undo History timeline formatting, open state, and step restoration.

Class of BaseCoordinator, IUndoHistoryCoordinator is UndoHistoryCoordinator{
	replace [String] is namespace: ['specedit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, ListEmitter]],
		['base', 'sys', [DateTime, Time]],
		['base', 'sys', as DateTime()],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', BaseCoordinator],
		['specedit', 'coordinator', 'interfaces', [IEditorHost, IUndoHistoryCoordinator, NoOpEditorHost]]
	];

	BoolEmitter is open: (initial: false);
	ListEmitter of Array of String is rowsEmitter: ();
	Time is clock: ();

	Array of Int is cachedStepIndices: Array();
	Int is cachedCursorIdx: 0;
	IEditorHost is host: NoOpEditorHost();

	Function is openChangedHandler: local Function(Boolean is _open){};
	Function is restoreHandler: local Function(Int is _stepIdx){};

	replace Function is init(
		Function is onOpenChanged: local Function(Boolean is _open){},
		Function is onRestore: local Function(Int is _stepIdx){}
	){
		openChangedHandler: onOpenChanged;
		restoreHandler: onRestore;
	}

	## Binds the [IEditorHost] port for querying undo history entries.
	Function is bindHost(IEditorHost is host){
		:host: host;
	}

	## Detaches the bound [IEditorHost] port.
	Function is unbindHost(){
		host: NoOpEditorHost();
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
