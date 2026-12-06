#! Package base:theo
#! Decoded mouse input event for Theo frames and widgets.

Class is MouseEvent{
	replace [String] is namespace: ['base', 'theo'];

	replace [[String]] is using: [
		['base', 'theo', MouseKind]
	];

	MouseKind is kind: MouseKind:NONE;
	Int is x: 0;
	Int is y: 0;
	Int is button: 0;
	Boolean is ctrl: false;
	Boolean is alt: false;
	Boolean is shift: false;

	## Returns `true` when is none.
	Function of Boolean is isNone(){ kind == MouseKind:NONE }
	## Returns `true` when is press.
	Function of Boolean is isPress(){ kind == MouseKind:PRESS }
	## Returns `true` when is release.
	Function of Boolean is isRelease(){ kind == MouseKind:RELEASE }
	## Returns `true` when is move.
	Function of Boolean is isMove(){ kind == MouseKind:MOVE }
	## Returns `true` when is wheel up.
	Function of Boolean is isWheelUp(){ kind == MouseKind:WHEEL_UP }
	## Returns `true` when is wheel down.
	Function of Boolean is isWheelDown(){ kind == MouseKind:WHEEL_DOWN }
	## Returns `true` when is left press.
	Function of Boolean is isLeftPress(){ kind == MouseKind:PRESS && button == 0 }
}

