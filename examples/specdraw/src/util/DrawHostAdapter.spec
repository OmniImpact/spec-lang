#! Package specdraw:util
#! Concrete [ISpecDrawHost] adapter managing drop-cursor registration on [SuitApp].

## Bridges [ISpecDrawHost] cursor-override operations onto a live [SuitApp].
Class of ISpecDrawHost is DrawHostAdapter{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'suit', [ICursor, SuitApp, SvgCursor]],
		['specdraw', 'util', DropCursorUtil],
		['specdraw', 'coordinator', 'interfaces', ISpecDrawHost]
	];

	SuitApp is app: ();
	local Int is dropCursorId: -1;

	replace Function is init(SuitApp is app){
		:app: app;
	}

	replace Function is setDropCursor(String is payload){
		clearDropCursor();
		local SvgCursor is cur: DropCursorUtil:buildDropCursor(payload: payload);
		dropCursorId: app:registerCursor(cursor: cur as ICursor);
		app:setCursorOverride(cursorId: dropCursorId);
	}

	replace Function is clearDropCursor(){
		app:clearCursorOverride();
		if { dropCursorId >= 100 } then {
			app:unregisterCursor(id: dropCursorId);
			dropCursorId: -1;
		}
	}
}
