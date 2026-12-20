#! Package base:sysabi:interfaces
#! Standard OS cursor shapes supported by [WindowAbi] implementations.

Enum is CursorKind{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	ARROW(0),
	IBEAM(1),
	POINTER(2),
	CROSSHAIR(3),
	H_RESIZE(4),
	V_RESIZE(5),
	NWSE_RESIZE(6),
	NESW_RESIZE(7),
	COL_RESIZE(8),
	ROW_RESIZE(9),
	GRAB(10),
	HIDDEN(11),
	GRABBING(12),
	WAIT(13),
	PROGRESS(14),
	NOT_ALLOWED(15),
	ALL_SCROLL(16),
	ZOOM_IN(17),
	ZOOM_OUT(18);

	Int is value;

	replace Function is init(Int is value){
		:value: value;
	}

	## Returns the integer cursor code passed to native OS cursor APIs.
	Function of Int is value(){
		return value;
	}
}
