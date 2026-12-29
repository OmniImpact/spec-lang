#! Package base:scrap
#! Conservative scroll acceleration and frame-rate-independent exponential damping
#! for trackpad (`precise`) and discrete mouse-wheel scrolling.

Class is ScrollPhysics{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'suit', ThemeScroll]
	];

	Float is pos: 0.0;
	Float is target: 0.0;
	Boolean is active: false;
	Boolean is coasting: false;
	Float is velocityPxSec: 0.0;
	Int is lastStepMs: 0;

	local Int is lastWheelMs: 0;
	local Int is lastWheelDir: 0;

	local Int is lastPreciseMs: 0;
	local Int is lastPreciseDir: 0;
	local Float is emaSpeedPxSec: 0.0;
	local Float is lastSignedSpeedPxSec: 0.0;
	local Float is preciseRem: 0.0;
	local Boolean is preciseArmed: false;
	local Int is coastMaxScroll: 0;
	local Float is carriedVelocityPxSec: 0.0;
	local Int is lastCoastMs: 0;

	## Returns `true` when wheel smoothing or momentum coasting is moving the scroll offset.
	Function of Boolean is isMoving(){
		return active || coasting;
	}

	## Synchronizes physics state to an explicit [pos] and stops active smoothing and momentum.
	Function is sync(Int is pos){
		local Float is f: toFloat(value: pos);
		:pos: f;
		target: f;
		active: false;
		coasting: false;
		velocityPxSec: 0.0;
		carriedVelocityPxSec: 0.0;
		lastCoastMs: 0;
		preciseArmed: false;
		lastStepMs: 0;
	}

	## Resets trackpad velocity/remainder state and stops momentum.
	Function is resetPrecise(){
		lastPreciseMs: 0;
		lastPreciseDir: 0;
		emaSpeedPxSec: 0.0;
		lastSignedSpeedPxSec: 0.0;
		preciseRem: 0.0;
		preciseArmed: false;
		coasting: false;
		velocityPxSec: 0.0;
		carriedVelocityPxSec: 0.0;
		lastCoastMs: 0;
	}

	## Arms post-release momentum tracking at [pos] with hard-stop bound [maxScroll].
	Function is trackPrecise(Int is pos, Int is maxScroll, Int is nowMs, ThemeScroll is cfg: ()){
		local Float is f: toFloat(value: pos);
		:pos: f;
		target: f;
		active: false;
		coasting: false;
		velocityPxSec: 0.0;
		coastMaxScroll: if({ maxScroll > 0 }, { maxScroll }, { 0 });
		lastPreciseMs: nowMs;
		preciseArmed: cfg:momentumEnabled && coastMaxScroll > 0;
	}

	## Applies a moderate velocity-based gain curve to a `precise` trackpad [delta]
	## using [cfg] gain, EMA, and momentum-carry parameters for smooth chained scrolling.
	Function of Int is applyPrecise(Int is delta, Int is nowMs, ThemeScroll is cfg: ()){
		if { delta == 0 } then { return 0; }
		local Int is dir: if({ delta > 0 }, { 1 }, { -1 });
		local Float is activeV: if({ coasting }, { velocityPxSec }, {
			if({ lastCoastMs > 0 && (nowMs - lastCoastMs) <= cfg:momentumBufferMs }, { carriedVelocityPxSec }, { 0.0 })
		});
		local Int is activeDir: if({ activeV > 0.0 }, { 1 }, { if({ activeV < 0.0 }, { -1 }, { 0 }) });
		local Float is activeAbsV: if({ activeV < 0.0 }, { -activeV }, { activeV });
		local Boolean is sameDirCarry: activeDir == dir && activeAbsV > 0.0;

		coasting: false;
		velocityPxSec: 0.0;
		local Int is rawDtMs: nowMs - lastPreciseMs;
		local Int is minDtMs: if({ cfg:minSampleDtMs > 1 }, { cfg:minSampleDtMs }, { 1 });
		local Int is dtMs: if({ rawDtMs < minDtMs }, { minDtMs }, { rawDtMs });
		local Float is emaAlpha: cfg:velocityEmaAlpha;
		if { emaAlpha < 0.01 } then { emaAlpha: 0.01; }
		if { emaAlpha > 1.0 } then { emaAlpha: 1.0; }

		local Boolean is newGesture: lastPreciseMs <= 0 || rawDtMs <= 0 || rawDtMs > cfg:gestureIdleResetMs || dir != lastPreciseDir;
		local Float is absD: toFloat(value: if({ delta < 0 }, { -delta }, { delta }));
		local Float is instSpeed: (absD * 1000.0) / toFloat(value: dtMs);
		if { newGesture } then {
			preciseRem: 0.0;
			if { sameDirCarry } then {
				local Float is carry: activeAbsV * cfg:momentumCarryFactor;
				emaSpeedPxSec: (carry * (1.0 - emaAlpha)) + (instSpeed * emaAlpha);
			} else {
				emaSpeedPxSec: 0.0;
				lastSignedSpeedPxSec: 0.0;
				carriedVelocityPxSec: 0.0;
				lastCoastMs: 0;
			}
		} else {
			if { emaSpeedPxSec <= 0.0 } then {
				emaSpeedPxSec: instSpeed;
			} else {
				emaSpeedPxSec: (emaSpeedPxSec * (1.0 - emaAlpha)) + (instSpeed * emaAlpha);
			}
		}
		lastPreciseMs: nowMs;
		lastPreciseDir: dir;

		local Float is gain: cfg:preciseMinGain;
		if { emaSpeedPxSec > 180.0 } then {
			local Float is t: (emaSpeedPxSec - 180.0) / 1220.0;
			if { t > 1.0 } then { t: 1.0; }
			gain: cfg:preciseMinGain + ((cfg:preciseMaxGain - cfg:preciseMinGain) * t);
		}
		local Float is targetSpeed: emaSpeedPxSec * gain;
		if { sameDirCarry } then {
			local Float is boosted: activeAbsV * cfg:momentumCarryFactor + (instSpeed * emaAlpha);
			if { boosted > targetSpeed } then { targetSpeed: boosted; }
			carriedVelocityPxSec: targetSpeed * toFloat(value: dir);
			lastCoastMs: nowMs;
		}
		local Float is maxV: cfg:momentumMaxVelocityPxSec;
		if { maxV > 0.0 && targetSpeed > maxV } then { targetSpeed: maxV; }
		lastSignedSpeedPxSec: targetSpeed * toFloat(value: dir);

		preciseRem: preciseRem + (toFloat(value: delta) * gain);
		local Int is outPx: toInt(value: preciseRem);
		preciseRem: preciseRem - toFloat(value: outPx);
		if { outPx == 0 } then {
			outPx: dir;
			preciseRem: 0.0;
		}
		return outPx;
	}

	## Adds a discrete wheel [rawDelta] with cadence acceleration to the smoothed target,
	## clamped to `[0, maxScroll]`. Returns the new integer target.
	Function of Int is applyWheel(Int is currentPos, Int is rawDelta, Int is maxScroll, Int is nowMs, Boolean is smooth, ThemeScroll is cfg: ()){
		if { rawDelta == 0 } then { return currentPos; }
		coasting: false;
		velocityPxSec: 0.0;
		preciseArmed: false;
		local Int is dir: if({ rawDelta > 0 }, { 1 }, { -1 });
		local Int is dtMs: nowMs - lastWheelMs;
		local Float is gain: 1.0;
		local Int is winMs: cfg:wheelAccelWindowMs;
		if { lastWheelMs > 0 && winMs > 0 && dtMs >= 0 && dtMs <= winMs && dir == lastWheelDir } then {
			local Float is denom: toFloat(value: if({ winMs > 40 }, { winMs - 40 }, { winMs }));
			local Float is t: toFloat(value: winMs - dtMs) / denom;
			if { t > 1.0 } then { t: 1.0; }
			if { t < 0.0 } then { t: 0.0; }
			gain: 1.0 + ((cfg:wheelMaxGain - 1.0) * t);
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

	local Function of Boolean is stepWheel(Int is nowMs, ThemeScroll is cfg){
		local Int is dtMs: if({ lastStepMs > 0 }, { nowMs - lastStepMs }, { 16 });
		if { dtMs < 1 } then { dtMs: 1; }
		if { dtMs > cfg:maxStepDtMs } then { dtMs: cfg:maxStepDtMs; }
		lastStepMs: nowMs;

		local Float is tau: if({ cfg:wheelTauMs > 1.0 }, { cfg:wheelTauMs }, { 1.0 });
		local Float is alpha: 1.0 - exp(value: -toFloat(value: dtMs) / tau);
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

	local Function of Boolean is stepCoast(Int is nowMs, ThemeScroll is cfg){
		local Int is dtMs: if({ lastStepMs > 0 }, { nowMs - lastStepMs }, { 16 });
		if { dtMs < 1 } then { dtMs: 1; }
		if { dtMs > cfg:maxStepDtMs } then { dtMs: cfg:maxStepDtMs; }
		lastStepMs: nowMs;

		local Float is tau: if({ cfg:decelerationTauMs > 1.0 }, { cfg:decelerationTauMs }, { 1.0 });
		local Float is decay: exp(value: -toFloat(value: dtMs) / tau);
		local Float is dx: velocityPxSec * (tau / 1000.0) * (1.0 - decay);
		velocityPxSec: velocityPxSec * decay;
		carriedVelocityPxSec: velocityPxSec;
		lastCoastMs: nowMs;
		pos: pos + dx;

		local Float is maxF: toFloat(value: coastMaxScroll);
		if { pos <= 0.0 } then {
			pos: 0.0;
			target: 0.0;
			coasting: false;
			velocityPxSec: 0.0;
			carriedVelocityPxSec: 0.0;
			lastCoastMs: 0;
			return false;
		}
		if { pos >= maxF } then {
			pos: maxF;
			target: maxF;
			coasting: false;
			velocityPxSec: 0.0;
			carriedVelocityPxSec: 0.0;
			lastCoastMs: 0;
			return false;
		}
		target: pos;
		local Float is absV: if({ velocityPxSec < 0.0 }, { -velocityPxSec }, { velocityPxSec });
		if { absV < cfg:momentumStopVelocityPxSec } then {
			coasting: false;
			velocityPxSec: 0.0;
			return false;
		}
		return true;
	}

	## Advances wheel smoothing, release detection, or momentum coasting to [nowMs],
	## returning `true` while still active.
	Function of Boolean is step(Int is nowMs, ThemeScroll is cfg: ()){
		if { active } then {
			return stepWheel(nowMs: nowMs, cfg: cfg);
		}
		if { preciseArmed } then {
			if { !cfg:momentumEnabled } then {
				preciseArmed: false;
				return false;
			}
			if { (nowMs - lastPreciseMs) < cfg:releaseTimeoutMs } then {
				return true;
			}
			preciseArmed: false;
			local Float is launchV: lastSignedSpeedPxSec * cfg:momentumScale;
			local Float is maxV: cfg:momentumMaxVelocityPxSec;
			if { maxV > 0.0 } then {
				if { launchV > maxV } then { launchV: maxV; }
				if { launchV < -maxV } then { launchV: -maxV; }
			}
			local Float is absV: if({ launchV < 0.0 }, { -launchV }, { launchV });
			if { absV >= cfg:momentumMinVelocityPxSec && coastMaxScroll > 0 } then {
				coasting: true;
				velocityPxSec: launchV;
				lastStepMs: nowMs;
				return true;
			}
			velocityPxSec: 0.0;
			return false;
		}
		if { coasting } then {
			return stepCoast(nowMs: nowMs, cfg: cfg);
		}
		return false;
	}

	## Returns the current rounded integer scroll offset.
	Function of Int is currentInt(){
		return toInt(value: round(value: pos));
	}
}
