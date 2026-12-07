#! Package base:scrap
#! Conservative scroll acceleration and frame-rate-independent exponential damping
#! for trackpad (`precise`) and discrete mouse-wheel scrolling.

Class is ScrollPhysics{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'math', as Math()]
	];

	Float is pos: 0.0;
	Float is target: 0.0;
	Boolean is active: false;
	Int is lastStepMs: 0;

	local Int is lastWheelMs: 0;
	local Int is lastWheelDir: 0;

	local Int is lastPreciseMs: 0;
	local Int is lastPreciseDir: 0;
	local Float is emaSpeedPxSec: 0.0;
	local Float is preciseRem: 0.0;

	## Synchronizes physics state to an explicit [pos] and stops active wheel smoothing.
	Function is sync(Int is pos){
		local Float is f: toFloat(value: pos);
		:pos: f;
		target: f;
		active: false;
		lastStepMs: 0;
	}

	## Resets trackpad velocity/remainder state.
	Function is resetPrecise(){
		lastPreciseMs: 0;
		lastPreciseDir: 0;
		emaSpeedPxSec: 0.0;
		preciseRem: 0.0;
	}

	## Applies a moderate velocity-based gain curve to a `precise` trackpad [delta]
	## (1.5x at slow speeds for responsive tracking, ramping smoothly up to 2.6x on fast swipes).
	Function of Int is applyPrecise(Int is delta, Int is nowMs){
		if { delta == 0 } then { return 0; }
		local Int is dir: if({ delta > 0 }, { 1 }, { -1 });
		local Int is dtMs: nowMs - lastPreciseMs;
		if { lastPreciseMs <= 0 || dtMs <= 0 || dtMs > 120 || dir != lastPreciseDir } then {
			emaSpeedPxSec: 0.0;
			preciseRem: 0.0;
		} else {
			local Float is absD: toFloat(value: if({ delta < 0 }, { -delta }, { delta }));
			local Float is instSpeed: (absD * 1000.0) / toFloat(value: dtMs);
			if { emaSpeedPxSec <= 0.0 } then {
				emaSpeedPxSec: instSpeed;
			} else {
				emaSpeedPxSec: (emaSpeedPxSec * 0.65) + (instSpeed * 0.35);
			}
		}
		lastPreciseMs: nowMs;
		lastPreciseDir: dir;

		local Float is gain: 1.5;
		if { emaSpeedPxSec > 180.0 } then {
			local Float is t: (emaSpeedPxSec - 180.0) / 1220.0;
			if { t > 1.0 } then { t: 1.0; }
			gain: 1.5 + (1.1 * t);
		}

		preciseRem: preciseRem + (toFloat(value: delta) * gain);
		local Int is outPx: toInt(value: preciseRem);
		preciseRem: preciseRem - toFloat(value: outPx);
		if { outPx == 0 } then {
			outPx: dir;
			preciseRem: 0.0;
		}
		return outPx;
	}

	## Adds a discrete wheel [rawDelta] with conservative cadence acceleration (1.0x to 2.2x)
	## to the smoothed target, clamped to `[0, maxScroll]`. Returns the new integer target.
	Function of Int is applyWheel(Int is currentPos, Int is rawDelta, Int is maxScroll, Int is nowMs, Boolean is smooth){
		if { rawDelta == 0 } then { return currentPos; }
		local Int is dir: if({ rawDelta > 0 }, { 1 }, { -1 });
		local Int is dtMs: nowMs - lastWheelMs;
		local Float is gain: 1.0;
		if { lastWheelMs > 0 && dtMs >= 0 && dtMs <= 180 && dir == lastWheelDir } then {
			local Float is t: toFloat(value: 180 - dtMs) / 140.0;
			if { t > 1.0 } then { t: 1.0; }
			if { t < 0.0 } then { t: 0.0; }
			gain: 1.0 + (1.2 * t);
		}
		lastWheelMs: nowMs;
		lastWheelDir: dir;

		local Int is scaledDelta: toInt(value: round(value: toFloat(value: rawDelta) * gain));
		if { scaledDelta == 0 } then { scaledDelta: dir; }

		local Float is baseTarget: if({ smooth && active && dir == lastWheelDir }, { target }, { toFloat(value: currentPos) });
		if { !active } then {
			pos: toFloat(value: currentPos);
		}
		local Float is nextT: baseTarget + toFloat(value: scaledDelta);
		local Float is maxF: toFloat(value: if({ maxScroll > 0 }, { maxScroll }, { 0 }));
		if { nextT < 0.0 } then { nextT: 0.0; }
		if { nextT > maxF } then { nextT: maxF; }
		target: nextT;

		if { !smooth } then {
			pos: target;
			active: false;
			return toInt(value: round(value: target));
		}
		local Float is rem: target - pos;
		if { rem < 0.0 } then { rem: -rem; }
		if { rem < 0.5 } then {
			pos: target;
			active: false;
		} else {
			active: true;
			lastStepMs: nowMs;
		}
		return toInt(value: round(value: target));
	}

	## Advances exponential smoothing to [nowMs], returning `true` while still moving.
	Function of Boolean is step(Int is nowMs){
		if { !active } then { return false; }
		local Int is dtMs: if({ lastStepMs > 0 }, { nowMs - lastStepMs }, { 16 });
		if { dtMs < 1 } then { dtMs: 1; }
		if { dtMs > 100 } then { dtMs: 100; }
		lastStepMs: nowMs;

		local Float is alpha: 1.0 - exp(value: -toFloat(value: dtMs) / 70.0);
		pos: pos + ((target - pos) * alpha);
		local Float is diff: target - pos;
		if { diff < 0.0 } then { diff: -diff; }
		if { diff < 0.5 } then {
			pos: target;
			active: false;
			return false;
		}
		return true;
	}

	## Returns the current rounded integer scroll offset.
	Function of Int is currentInt(){
		return toInt(value: round(value: pos));
	}
}
