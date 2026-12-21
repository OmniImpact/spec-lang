#! Package base:audio
#! Non-speed-changing pitch-shift [AudioEffect] (`0..100%`, default `50%` = neutral `1.0x`,
#! `0%` = `-1` octave `0.5x`, `100%` = `+1` octave `2.0x`).

Class of AudioEffect is PitchShiftEffect{
	replace [String] is namespace: ['base', 'audio'];

	merge [[String]] is using: [
		['base', 'audio', [AudioEffect, AudioWsola]],
		['base', 'math', as Math()],
		['base', 'struct', List]
	];

	local Float is pitchPctVal: 50.0;
	local AudioWsola is wsola: ();
	local List of Float is stretchBuf: [];

	## Sets pitch percentage in `0.0..100.0` (`50.0` = neutral `1.0x`).
	Function is setPitchPercent(Float is pct){
		local Float is clamped: pct;
		if { clamped < 0.0 } then { clamped: 0.0; }
		if { clamped > 100.0 } then { clamped: 100.0; }
		pitchPctVal: clamped;
	}

	## Returns current pitch percentage (`0.0..100.0`).
	Function of Float is pitchPercent(){
		return pitchPctVal;
	}

	## Returns the pitch multiplier (`0.5x..2.0x`, `1.0x` at `50%`).
	Function of Float is pitchFactor(){
		local Float is octaves: (pitchPctVal - 50.0) / 50.0;
		return Math:pow(base: 2.0, exp: octaves);
	}

	replace Function of String is effectName(){
		return 'pitch_shift';
	}

	replace Function of Boolean is isBypassed(){
		local Float is diff: pitchPctVal - 50.0;
		if { diff < 0.0 } then { diff: -diff; }
		return diff < 0.25;
	}

	replace Function of Int is requiredCacheMs(){
		return 0;
	}

	replace Function of Int is latencyMs(){
		return if({ isBypassed() }, { 0 }, { 23 });
	}

	replace Function of Boolean is preferDedicatedThread(){
		return false;
	}

	replace Function is reset(){
		wsola:reset();
		stretchBuf:clear();
	}

	replace Function is process(List of Float is inSamples, List of Float is outSamples, Int is sampleRate, Int is channels){
		if { isBypassed() } then {
			local Int is i: 0;
			while { i < inSamples:length() } {
				outSamples:push(item: inSamples:get(index: i, default: 0.0));
				i++;
			}
			return;
		}
		local Float is factor: pitchFactor();
		stretchBuf:clear();
		wsola:processTimeScale(inSamples: inSamples, outSamples: stretchBuf, channels: channels, tempo: 1.0 / factor);
		if { stretchBuf:length() > 0 } then {
			wsola:processResample(inSamples: stretchBuf, outSamples: outSamples, channels: channels, ratio: factor);
		}
	}
}
