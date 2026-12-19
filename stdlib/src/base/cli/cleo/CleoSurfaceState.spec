#! Package base:cli:cleo
#! Per-surface synchronized state shared between Cleo, CleoSection, and CleoSlot.

Class is CleoSurfaceState{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [CleoTheme, CleoWidth]],
		['base', 'cli', 'cleo', as CleoWidth()],
		['base', 'struct', Array],
		['base', 'sys', 'thread', Mutex]
	];

	String is title: '';
	CleoTheme is theme: CleoTheme:rounded();
	CleoWidth is width: CleoWidth:percent(pct: 100);
	Int is minWidthCols: 24;
	Int is maxWidthCols: 0;
	Int is tickIntervalMs: 140;
	Boolean is altScreen: false;
	Boolean is directOutput: false;

	Int is nextSlotId: 0;
	Boolean is dirty: false;
	Boolean is running: false;
	Boolean is ttyMode: false;
	Boolean is directStarted: false;
	Boolean is directTopPrinted: false;
	Int is directSectionsEmitted: 0;
	Boolean is hasCommittedHeader: false;
	Int is timerId: -1;
	Int is tickCount: 0;
	Array of String is prevLines: Array();
	Array of String is pendingCommits: Array();
	Int is prevTermW: 0;
	Int is prevTermH: 0;
	Int is lastFrameW: 0;

	local Mutex is lock: ();

	## Executes [action] while holding this surface's mutex, guaranteed to unlock on exit.
	Function is sync(Function is action){
		lock:withLock(body: action);
	}

	## Allocates a monotonic slot identifier (caller holds lock).
	Function of Int is allocSlotId(){
		local Int is sid: nextSlotId;
		nextSlotId: nextSlotId + 1;
		return sid;
	}

	## Marks the surface dirty so the next flush re-renders.
	Function is markDirty(){
		dirty: true;
	}
}
