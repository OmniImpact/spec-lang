#! Package base:cli:cleo
#! Per-surface synchronized state shared between Cleo, CleoSection, and CleoSlot.

Class is CleoSurfaceState{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [CleoTheme, CleoWidth]],
		['base', 'cli', 'cleo', as CleoWidth()],
		['base', 'struct', Array],
		['base', 'sys', as Defer()],
		['base', 'sys', as Thread()]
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

	Int is lockHandle: 0;

	## Initializes a new per-surface state with its own OS mutex.
	replace Function is init(){
		lockHandle: Thread:mutexCreate();
	}

	## Destroys the surface mutex when the state is freed.
	replace Function is destroy(){
		if { lockHandle != 0 } then {
			Thread:mutexDestroy(handle: lockHandle);
			lockHandle: 0;
		}
	}

	## Executes [action] while holding this surface's mutex, guaranteed to unlock on exit.
	Function is sync(Function is action){
		if { lockHandle != 0 } then {
			Thread:mutexLock(handle: lockHandle);
			local Function is cleanup: local Function(){
				Thread:mutexUnlock(handle: lockHandle);
			};
			Defer:push(action: cleanup);
		}
		action();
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
