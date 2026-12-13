#! Package base:scrap
#! Key-repeat state tracker for text-editing widgets driven by [Node:stepAnimations].

## Tracks a held key or character and fires repeat callbacks after [delayMs] every [intervalMs].
Class is KeyRepeatState{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', KeyCode]
	];

	Boolean is active: false;
	Boolean is isChar: false;
	Int is heldKey: 0;
	Int is heldCodepoint: 0;
	Int is heldMods: 0;
	Int is pressMs: 0;
	Int is lastRepeatMs: 0;

	## Returns `true` if [key] is a repeatable editing/navigation key.
	held Function of Boolean is isRepeatableKey(Int is key){
		return key == KeyCode:BACKSPACE
			|| key == KeyCode:DELETE
			|| key == KeyCode:LEFT
			|| key == KeyCode:RIGHT
			|| key == KeyCode:UP
			|| key == KeyCode:DOWN
			|| key == KeyCode:HOME
			|| key == KeyCode:END
			|| key == KeyCode:PAGE_UP
			|| key == KeyCode:PAGE_DOWN
			|| key == KeyCode:TAB
			|| KeyCode:isEnter(key: key);
	}

	## Records a physical key press at [nowMs], arming repeat when [key] is repeatable.
	Function is onKeyDown(Int is key, Int is mods, Int is nowMs){
		heldKey: key;
		heldMods: mods;
		isChar: false;
		pressMs: nowMs;
		lastRepeatMs: nowMs;
		active: KeyRepeatState:isRepeatableKey(key: key);
	}

	## Records a typed character at [nowMs], arming character repeat until key release.
	Function is onCharDown(Int is codepoint, Int is mods, Int is nowMs){
		heldCodepoint: codepoint;
		heldMods: mods;
		isChar: true;
		pressMs: nowMs;
		lastRepeatMs: nowMs;
		active: true;
	}

	## Stops repeating when the held key is released.
	Function is onKeyUp(Int is key){
		if { active && (key == heldKey || heldKey == 0) } then {
			active: false;
			heldKey: 0;
		}
	}

	## Clears any active key-repeat state (e.g. on focus loss).
	Function is clear(){
		active: false;
		heldKey: 0;
		isChar: false;
	}

	## Advances repeat timing to [nowMs] using [delayMs] and [intervalMs], invoking
	## [onRepeatKey] or [onRepeatChar] when due. Returns `true` while a key is held.
	Function of Boolean is step(
		Int is nowMs,
		Int is delayMs,
		Int is intervalMs,
		Function(Int, Int) is onRepeatKey,
		Function(Int, Int) is onRepeatChar
	){
		if { !active } then { return false; }
		local Int is d: if({ delayMs > 0 }, { delayMs }, { 450 });
		local Int is iv: if({ intervalMs > 0 }, { intervalMs }, { 35 });
		if { (nowMs - pressMs) < d } then { return true; }
		if { (nowMs - lastRepeatMs) >= iv } then {
			lastRepeatMs: nowMs;
			if { isChar } then {
				onRepeatChar(heldCodepoint, heldMods);
			} else {
				onRepeatKey(heldKey, heldMods);
			}
		}
		return active;
	}
}
