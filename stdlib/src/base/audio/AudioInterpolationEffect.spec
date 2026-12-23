#! Package base:audio
#! Sample-rate retargeting interpolation [AudioEffect] using linear interpolation via [AudioWsola].

Class of AudioEffect is AudioInterpolationEffect{
	replace [String] is namespace: ['base', 'audio'];

	merge [[String]] is using: [
		['base', 'audio', [AudioEffect, AudioWsola]],
		['base', 'struct', List]
	];

	local Int is targetRateVal: 0;
	local AudioWsola is resampler: ();

	## Sets the target output sample rate in Hz (`0` disables retargeting / bypasses).
	Function is setTargetSampleRate(Int is rateHz){
		targetRateVal: if({ rateHz > 0 }, { rateHz }, { 0 });
	}

	## Returns the configured target output sample rate in Hz (`0` = bypassed).
	Function of Int is targetSampleRate(){
		return targetRateVal;
	}

	replace Function of String is effectName(){
		return 'audio_interpolation';
	}

	replace Function of Boolean is isBypassed(){
		return targetRateVal <= 0;
	}

	replace Function of Int is requiredCacheMs(){
		return 0;
	}

	replace Function of Int is latencyMs(){
		return 0;
	}

	replace Function of Boolean is preferDedicatedThread(){
		return false;
	}

	replace Function is reset(){
		resampler:reset();
	}

	replace Function is process(List of Float is inSamples, List of Float is outSamples, Int is sampleRate, Int is channels){
		if { isBypassed() || sampleRate <= 0 || sampleRate == targetRateVal } then {
			local Int is i: 0;
			while { i < inSamples:length() } {
				outSamples:push(item: inSamples:get(index: i, default: 0.0));
				i++;
			}
			return;
		}
		local Float is ratio: (sampleRate as Float) / (targetRateVal as Float);
		resampler:processResample(inSamples: inSamples, outSamples: outSamples, channels: channels, ratio: ratio);
	}
}
