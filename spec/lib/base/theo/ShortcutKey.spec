#! Package base:theo
#! Typed keyboard shortcut descriptor for [Button]s and key-matching widgets.

Class is ShortcutKey{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [KeyEvent, KeyKind]]
	];

	String is key: '';
	Boolean is ctrl: true;
	Boolean is alt: false;

	## Initializes a new [ShortcutKey] instance with [key], [ctrl], [alt].
	replace Function is init(String is key: '', Boolean is ctrl: true, Boolean is alt: false){
		:key: key:toLower();
		:ctrl: ctrl;
		:alt: alt;
	}

	## Computes/returns none (`ShortcutKey`).
	held Function of ShortcutKey is none(){ ShortcutKey(key: '', ctrl: false, alt: false) }

	## Computes/returns ctrl (`ShortcutKey`) from [key].
	held Function of ShortcutKey is ctrl(String is key){ ShortcutKey(key: key, ctrl: true, alt: false) }

	## Computes/returns alt (`ShortcutKey`) from [key].
	held Function of ShortcutKey is alt(String is key){ ShortcutKey(key: key, ctrl: false, alt: true) }

	## Computes/returns plain (`ShortcutKey`) from [key].
	held Function of ShortcutKey is plain(String is key){ ShortcutKey(key: key, ctrl: false, alt: false) }

	## Returns `true` when is set.
	Function of Boolean is isSet(){ key != '' }

	## Performs matches ([event]), returning `true` on success.
	Function of Boolean is matches(KeyEvent is event){
		if({ !isSet() }, { return false; });
		if({ event:ctrl != ctrl || event:alt != alt }, { return false; });
		return event:key:toLower() == key || event:kind:value():toLower() == key;
	}

	## Performs matches char ([ch]), returning `true` on success.
	Function of Boolean is matchesChar(String is ch){
		if({ !isSet() }, { return false; });
		return ch:toLower() == key;
	}

	## Computes/returns display text (`String`).
	Function of String is displayText(){
		if({ !isSet() }, { return ''; });
		local String is up: key:toUpper();
		if({ ctrl && alt }, { return "Ctrl+Alt+{{up}}"; });
		if({ ctrl }, { return "Ctrl+{{up}}"; });
		if({ alt }, { return "Alt+{{up}}"; });
		return up;
	}
}
