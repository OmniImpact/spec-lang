#! Package base:theo
#! Decoded keyboard input event for Theo frames and widgets.

Class is KeyEvent{
	replace [String] is namespace: ['base', 'theo'];

	replace [[String]] is using: [
		['base', 'theo', [KeyKind, KeyAction]]
	];

	KeyKind is kind: KeyKind:NONE;
	KeyAction is action: KeyAction:PRESS;
	String is key: '';
	Boolean is ctrl: false;
	Boolean is alt: false;

	## Initializes a new [KeyEvent] instance with [kind], [key], [ctrl], [alt], ....
	replace Function is init(
		KeyKind is kind: KeyKind:NONE,
		String is key: '',
		Boolean is ctrl: false,
		Boolean is alt: false,
		KeyAction is action: KeyAction:PRESS
	){
		:kind: kind;
		:action: action;
		:key: key;
		:ctrl: ctrl;
		:alt: alt;
	}

	## Returns `true` when is press.
	Function of Boolean is isPress(){ action == KeyAction:PRESS }
	## Returns `true` when is repeat.
	Function of Boolean is isRepeat(){ action == KeyAction:REPEAT }
	## Returns `true` when is release.
	Function of Boolean is isRelease(){ action == KeyAction:RELEASE }

	## Returns `true` when is none.
	Function of Boolean is isNone(){ kind == KeyKind:NONE }
	## Returns `true` when is char.
	Function of Boolean is isChar(){ kind == KeyKind:CHAR }
	## Returns `true` when is enter.
	Function of Boolean is isEnter(){ kind == KeyKind:ENTER }
	## Returns `true` when is esc.
	Function of Boolean is isEsc(){ kind == KeyKind:ESC }
	## Returns `true` when is tab.
	Function of Boolean is isTab(){ kind == KeyKind:TAB }
	## Returns `true` when is back tab.
	Function of Boolean is isBackTab(){ kind == KeyKind:BACKTAB }
	## Returns `true` when is backspace.
	Function of Boolean is isBackspace(){ kind == KeyKind:BACKSPACE }
	## Returns `true` when is delete.
	Function of Boolean is isDelete(){ kind == KeyKind:DELETE }
	## Returns `true` when is up.
	Function of Boolean is isUp(){ kind == KeyKind:UP }
	## Returns `true` when is down.
	Function of Boolean is isDown(){ kind == KeyKind:DOWN }
	## Returns `true` when is left.
	Function of Boolean is isLeft(){ kind == KeyKind:LEFT }
	## Returns `true` when is right.
	Function of Boolean is isRight(){ kind == KeyKind:RIGHT }
	## Returns `true` when is home.
	Function of Boolean is isHome(){ kind == KeyKind:HOME }
	## Returns `true` when is end.
	Function of Boolean is isEnd(){ kind == KeyKind:END }
	## Returns `true` when is page up.
	Function of Boolean is isPageUp(){ kind == KeyKind:PAGE_UP }
	## Returns `true` when is page down.
	Function of Boolean is isPageDown(){ kind == KeyKind:PAGE_DOWN }
	## Returns `true` when is mouse.
	Function of Boolean is isMouse(){ kind == KeyKind:MOUSE }
}
