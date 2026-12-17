#! Package specdraw:util
#! Maps toolkit key codes and modifier bitmasks into pure [CanvasKey] intents.

## View-boundary mapper translating [KeyCode] and [KeyMod] values for [ICanvasCoordinator].
Class is DrawInputUtil{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'suit', [KeyCode, KeyMod]],
		['specdraw', 'model', CanvasKey]
	];

	held Int is KEY_LOWER_Z: 122;
	held Int is KEY_UPPER_Z: 90;
	held Int is KEY_CTRL_Z: 26;

	## Maps a raw [KeyCode] integer [key] into a pure [CanvasKey] enum value.
	held Function of CanvasKey is mapKey(Int is key){
		if { key == KeyCode:ESC } then { return CanvasKey:ESC; }
		if { KeyCode:isEnter(key: key) } then { return CanvasKey:ENTER; }
		if { key == KeyCode:DELETE } then { return CanvasKey:DELETE; }
		if { key == KeyCode:BACKSPACE } then { return CanvasKey:BACKSPACE; }
		if { key == KeyCode:LEFT } then { return CanvasKey:LEFT; }
		if { key == KeyCode:RIGHT } then { return CanvasKey:RIGHT; }
		if { key == KeyCode:HOME } then { return CanvasKey:HOME; }
		if { key == KeyCode:END } then { return CanvasKey:END; }
		if { key == DrawInputUtil:KEY_LOWER_Z || key == DrawInputUtil:KEY_UPPER_Z || key == DrawInputUtil:KEY_CTRL_Z } then {
			return CanvasKey:Z;
		}
		return CanvasKey:NONE;
	}

	## Returns `true` when Ctrl is active in [mods].
	held Function of Boolean is hasCtrl(Int is mods){
		return KeyMod:hasCtrl(mods: mods);
	}

	## Returns `true` when Shift is active in [mods].
	held Function of Boolean is hasShift(Int is mods){
		return KeyMod:hasShift(mods: mods);
	}

	## Returns `true` when Alt is active in [mods].
	held Function of Boolean is hasAlt(Int is mods){
		return KeyMod:hasAlt(mods: mods);
	}

	## Returns `true` when Ctrl is currently held according to [KeyMod].
	held Function of Boolean is isCurrentCtrlHeld(){
		return KeyMod:hasCtrl(mods: KeyMod:shared:currentMods);
	}
}
