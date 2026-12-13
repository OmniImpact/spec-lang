#! Package specdraw:model
#! Touchpad/touchscreen pinch gesture lifecycle phase.

## Pinch gesture phase (`BEGIN`, `UPDATE`, `END`, or `UNKNOWN`).
Enum is PinchPhase{
	replace [String] is namespace: ['specdraw', 'model'];

	BEGIN,
	UPDATE,
	END,
	UNKNOWN,

	## Maps raw Suit pinch phase integer (`0/1/2`) to [PinchPhase].
	held Function of PinchPhase is fromInt(Int is phase){
		if { phase == 0 } then { return PinchPhase:BEGIN; }
		if { phase == 1 } then { return PinchPhase:UPDATE; }
		if { phase == 2 } then { return PinchPhase:END; }
		return PinchPhase:UNKNOWN;
	}
}
