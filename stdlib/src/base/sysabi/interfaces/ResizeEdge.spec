#! Package base:sysabi:interfaces
#! Window border/corner edges for interactive client-side-decorated (CSD) resizing.

Enum is ResizeEdge{
	replace [String] is namespace: ['base', 'sysabi', 'interfaces'];

	TOP(1),
	BOTTOM(2),
	LEFT(4),
	TOP_LEFT(5),
	BOTTOM_LEFT(6),
	RIGHT(8),
	TOP_RIGHT(9),
	BOTTOM_RIGHT(10);

	Int is value;

	replace Function is init(Int is value){
		:value: value;
	}

	## Returns the integer edge bitmask (`top=1, bottom=2, left=4, right=8`).
	Function of Int is value(){
		return value;
	}
}
