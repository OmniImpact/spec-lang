#! Package specterm:model
#! Pure domain model representing a single shell tab's metadata and mode flags.

Class is TermTabModel{
	replace [String] is namespace: ['specterm', 'model'];

	## Unique monotonic identifier for matching view instances across reorders.
	Int is id: 0;

	## Display title shown in the tab strip.
	String is title: '';

	## Whether auto-scroll to bottom on new PTY output is paused.
	Boolean is scrollLocked: false;

	## Whether keyboard input overwrites characters ahead of the cursor.
	Boolean is overwriteMode: false;

	## Toggles [scrollLocked] and returns the updated state.
	Function of Boolean is toggleScrollLock(){
		scrollLocked: !scrollLocked;
		return scrollLocked;
	}

	## Toggles [overwriteMode] and returns the updated state.
	Function of Boolean is toggleOverwriteMode(){
		overwriteMode: !overwriteMode;
		return overwriteMode;
	}
}
