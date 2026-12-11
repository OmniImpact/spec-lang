#! Package base:suit
#! Modifier key bitmasks dispatched with Suit keyboard and pointer events.

Class is KeyMod{
	replace [String] is namespace: ['base', 'suit'];

	held Int is NONE: 0;
	held Int is SHIFT: 1;
	held Int is CTRL: 2;
	held Int is ALT: 4;
	held Int is SUPER: 8;
	held KeyMod is shared: ();

	Int is currentMods: 0;

	## Updates the live modifier bitmask from the active window.
	Function is setCurrentMods(Int is mods){
		currentMods: mods;
	}

	## Returns `true` when Shift is currently held according to [shared:currentMods].
	held Function of Boolean is isShiftDown(){
		return KeyMod:hasShift(mods: KeyMod:shared:currentMods);
	}

	## Returns `true` when has shift ([mods]).
	held Function of Boolean is hasShift(Int is mods){
		return (mods & KeyMod:SHIFT) != 0;
	}

	## Returns `true` when has ctrl ([mods]).
	held Function of Boolean is hasCtrl(Int is mods){
		return (mods & KeyMod:CTRL) != 0;
	}

	## Returns `true` when has alt ([mods]).
	held Function of Boolean is hasAlt(Int is mods){
		return (mods & KeyMod:ALT) != 0;
	}

	## Returns `true` when has super ([mods]).
	held Function of Boolean is hasSuper(Int is mods){
		return (mods & KeyMod:SUPER) != 0;
	}
}
