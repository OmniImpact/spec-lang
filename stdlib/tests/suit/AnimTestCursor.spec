#! Package stdlib:tests:suit
#! Animated test [ICursor] helper for [TestSuitCursor].

Class of ICursor is AnimTestCursor{
	replace [String] is namespace: ['stdlib', 'tests', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', [ICursor, SuitCanvas]]
	];

	Boolean is softwareCursor: true;
	Int is lastStepMs: -1;
	Int is stepCount: 0;
	Int is renderCount: 0;

	replace Function of Int is width(){ return 16; }
	replace Function of Int is height(){ return 16; }
	replace Function of Int is hotX(){ return 8; }
	replace Function of Int is hotY(){ return 8; }
	replace Function of Boolean is isSoftwareCursor(){ return softwareCursor; }
	replace Function of Boolean is isAnimated(){ return true; }

	replace Function of Boolean is step(Int is nowMs){
		if { nowMs - lastStepMs >= 16 } then {
			lastStepMs: nowMs;
			stepCount: stepCount + 1;
			return true;
		}
		return false;
	}

	replace Function is renderFrame(SuitCanvas is target, Float is _scale, Int is _nowMs){
		renderCount: renderCount + 1;
		target:resize(width: 16, height: 16);
		target:clear(color: if({ (renderCount & 1) == 1 }, { 0xFFFF0000 }, { 0xFF00FF00 }));
	}
}
