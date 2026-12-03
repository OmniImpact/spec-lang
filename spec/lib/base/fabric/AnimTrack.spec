#! Package base:fabric
#! Single-channel float tween with lazy start timestamp and interruption support.

Class is AnimTrack{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', AnimEasing]
	];

	Float is fromVal: 0.0;
	Float is toVal: 0.0;
	Float is current: 0.0;
	Int is startMs: -1;
	Int is durationMs: 150;
	AnimEasing is easing: AnimEasing:EASE_OUT;
	Boolean is active: false;
	Function is onComplete: local Function(){};

	## Initializes a new [AnimTrack] instance with [initial].
	replace Function is init(Float is initial: 0.0){
		:fromVal: initial;
		:toVal: initial;
		:current: initial;
		:startMs: -1;
		:durationMs: 150;
		:easing: AnimEasing:EASE_OUT;
		:active: false;
		:onComplete: local Function(){};
	}

	## Executes animate with [startVal], [endVal], [durationMs], [easing], ....
	Function is animate(
		Float is startVal,
		Float is endVal,
		Int is durationMs: 150,
		AnimEasing is easing: AnimEasing:EASE_OUT,
		Function is onComplete: local Function(){}
	){
		:fromVal: startVal;
		:toVal: endVal;
		:current: startVal;
		:startMs: -1;
		:durationMs: if({ durationMs > 0 }, { durationMs }, { 1 });
		:easing: easing;
		:onComplete: onComplete;
		:active: (startVal != endVal);
		if({ !active }, {
			:current: endVal;
			local Function is cb: :onComplete;
			cb();
		});
	}

	## Executes animate to with [target], [durationMs], [easing], [onComplete].
	Function is animateTo(
		Float is target,
		Int is durationMs: 150,
		AnimEasing is easing: AnimEasing:EASE_OUT,
		Function is onComplete: local Function(){}
	){
		if({ !active && current == target }, {
			:fromVal: target;
			:toVal: target;
			return;
		});
		if({ active && toVal == target }, {
			:onComplete: onComplete;
			return;
		});
		:animate(startVal: current, endVal: target, durationMs: durationMs, easing: easing, onComplete: onComplete);
	}

	## Executes stop with [snapVal].
	Function is stop(Float is snapVal){
		:fromVal: snapVal;
		:toVal: snapVal;
		:current: snapVal;
		:startMs: -1;
		:active: false;
	}

	local Function of Float is applyEasing(Float is t){
		if({ easing == AnimEasing:LINEAR }, { return t; });
		if({ easing == AnimEasing:EASE_OUT }, {
			local Float is inv: 1.0 - t;
			return 1.0 - inv * inv * inv;
		});
		if({ t < 0.5 }, { return 4.0 * t * t * t; });
		local Float is f: -2.0 * t + 2.0;
		return 1.0 - (f * f * f) * 0.5;
	}

	## Performs step ([nowMs]), returning `true` on success.
	Function of Boolean is step(Int is nowMs){
		if({ !active }, { return false; });
		if({ startMs < 0 }, { :startMs: nowMs; });
		local Int is elapsed: nowMs - startMs;
		if({ elapsed < 0 }, { elapsed: 0; });
		local Float is t: (elapsed as Float) / (durationMs as Float);
		if({ t >= 1.0 }, {
			:current: toVal;
			:active: false;
			:startMs: -1;
			local Function is cb: onComplete;
			:onComplete: local Function(){};
			cb();
			return true;
		});
		local Float is e: :applyEasing(t: t);
		:current: fromVal + (toVal - fromVal) * e;
		return true;
	}
}
