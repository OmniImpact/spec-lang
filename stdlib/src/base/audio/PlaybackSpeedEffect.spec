#! Package base:audio
#! Pitch-preserving playback-speed [AudioEffect] (`-100..200%`, default `100%` = `1.0x`).
#! Negative speeds pair with [base:media:MediaAudioTransport] for reverse playback.

Class of AudioEffect is PlaybackSpeedEffect{
	replace [String] is namespace: ['base', 'audio'];

	merge [[String]] is using: [
		['base', 'audio', [AudioEffect, AudioWsola]],
		['base', 'struct', List]
	];

	local Float is speedPctVal: 100.0;
	local AudioWsola is wsola: ();

	## Sets playback speed percentage in `-100.0..200.0` (`100.0` = normal forward, `-100.0` = full reverse).
	Function is setSpeedPercent(Float is pct){
		local Float is clamped: pct;
		if { clamped < -100.0 } then { clamped: -100.0; }
		if { clamped > 200.0 } then { clamped: 200.0; }
		speedPctVal: clamped;
	}

	## Returns current speed percentage (`-100.0..200.0`).
	Function of Float is speedPercent(){
		return speedPctVal;
	}

	## Returns the absolute playback speed multiplier (`0.0..2.0`).
	Function of Float is speedMagnitude(){
		local Float is mag: if({ speedPctVal < 0.0 }, { -speedPctVal }, { speedPctVal }) / 100.0;
		return mag;
	}

	## Returns `true` when playback direction is reversed (`speedPercent < 0`).
	Function of Boolean is isReverse(){
		return speedPctVal < -1.0;
	}

	## Returns `true` when speed is effectively stopped (`|speedPercent| < 5`).
	Function of Boolean is isPausedSpeed(){
		return speedMagnitude() < 0.05;
	}

	replace Function of String is effectName(){
		return 'playback_speed';
	}

	replace Function of Boolean is isBypassed(){
		local Float is mag: speedMagnitude();
		local Float is diff: mag - 1.0;
		if { diff < 0.0 } then { diff: -diff; }
		return diff < 0.01;
	}

	replace Function of Int is requiredCacheMs(){
		return if({ isReverse() }, { 800 }, { 0 });
	}

	replace Function of Int is latencyMs(){
		return if({ isBypassed() }, { 0 }, { 23 });
	}

	replace Function of Boolean is preferDedicatedThread(){
		return false;
	}

	replace Function is reset(){
		wsola:reset();
	}

	replace Function is process(List of Float is inSamples, List of Float is outSamples, Int is sampleRate, Int is channels){
		if { isPausedSpeed() } then { return; }
		if { isBypassed() } then {
			local Int is i: 0;
			while { i < inSamples:length() } {
				outSamples:push(item: inSamples:get(index: i, default: 0.0));
				i++;
			}
			return;
		}
		wsola:processTimeScale(inSamples: inSamples, outSamples: outSamples, channels: channels, tempo: speedMagnitude());
	}
}
