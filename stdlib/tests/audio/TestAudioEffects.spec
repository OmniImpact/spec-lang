#! specunit: suite
#! Unit tests for composable `base:audio` effect stack (`AudioEffectStack`,
#! `PitchShiftEffect`, and `PlaybackSpeedEffect`).

Class of SpecUnitTest is TestAudioEffects{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'audio', [AudioEffect, AudioEffectStack, AudioInterpolationEffect, PitchShiftEffect, PlaybackSpeedEffect]],
		['base', 'math', as Math()],
		['base', 'struct', List]
	];

	replace [Str] is testGroup: ['stdlib', 'audio', 'effects'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of List of Float is makeSineStereo(Int is frames, Int is sampleRate, Float is hz){
		local List of Float is out: [];
		local Float is step: (6.283185307179586 * hz) / (sampleRate as Float);
		local Int is i: 0;
		while { i < frames } {
			local Float is s: Math:sin(value: (i as Float) * step) * 0.5;
			out:push(item: s);
			out:push(item: s);
			i++;
		}
		return out;
	}

	Function is testStackBypassPassthrough(){
		local AudioEffectStack is stack: ();
		local PitchShiftEffect is pitch: ();
		local PlaybackSpeedEffect is speed: ();
		stack:add(effect: speed as AudioEffect);
		stack:add(effect: pitch as AudioEffect);
		Assert:isTrue(stack:isAllBypassed());
		Assert:isTrue(pitch:isBypassed());
		Assert:isTrue(speed:isBypassed());

		local List of Byte is raw: (byteMode: true);
		raw:push(item: 12 as Byte);
		raw:push(item: 34 as Byte);
		raw:push(item: 56 as Byte);
		raw:push(item: 78 as Byte);
		local List of Byte is out: (byteMode: true);
		stack:processPcm16(inPcm: raw, outPcm: out, sampleRate: 44100, channels: 2);
		Assert:areEqualInt(4, out:length());
		Assert:areEqualInt(12, (out:get(index: 0, default: 0 as Byte) as Int) & 255);
		Assert:areEqualInt(78, (out:get(index: 3, default: 0 as Byte) as Int) & 255);
	}

	Function is testPitchShiftPreservesDuration(){
		local PitchShiftEffect is pitch: ();
		pitch:setPitchPercent(pct: 100.0);
		Assert:isFalse(pitch:isBypassed());
		Assert:isTrue(pitch:pitchFactor() > 1.99 && pitch:pitchFactor() < 2.01);

		local List of Float is sine: makeSineStereo(frames: 8192, sampleRate: 44100, hz: 440.0);
		local List of Float is shifted: [];
		pitch:process(inSamples: sine, outSamples: shifted, sampleRate: 44100, channels: 2);
		# Output length should stay close to input length (non-speed-changing, minus WSOLA priming window).
		local Int is outFrames: shifted:length() / 2;
		Assert:isTrue(outFrames > 6000 && outFrames < 8500);
	}

	Function is testPlaybackSpeedScalesDurationAndFlags(){
		local PlaybackSpeedEffect is speed: ();
		speed:setSpeedPercent(pct: 200.0);
		Assert:isFalse(speed:isBypassed());
		Assert:isFalse(speed:isReverse());
		Assert:isFalse(speed:isPausedSpeed());

		local List of Float is sine: makeSineStereo(frames: 8192, sampleRate: 44100, hz: 440.0);
		local List of Float is fast: [];
		speed:process(inSamples: sine, outSamples: fast, sampleRate: 44100, channels: 2);
		local Int is fastFrames: fast:length() / 2;
		Assert:isTrue(fastFrames > 2500 && fastFrames < 4500);

		speed:setSpeedPercent(pct: -100.0);
		Assert:isTrue(speed:isReverse());
		Assert:isTrue(speed:isBypassed());
		Assert:areEqualInt(800, speed:requiredCacheMs());

		speed:setSpeedPercent(pct: 0.0);
		Assert:isTrue(speed:isPausedSpeed());
		Assert:isFalse(speed:isReverse());
	}

	Function is testAudioInterpolationRetargetsSampleRate(){
		local AudioInterpolationEffect is interp: ();
		Assert:isTrue(interp:isBypassed());
		interp:setTargetSampleRate(rateHz: 48000);
		Assert:isFalse(interp:isBypassed());

		local List of Float is sine: makeSineStereo(frames: 4410, sampleRate: 44100, hz: 440.0);
		local List of Float is out: [];
		interp:process(inSamples: sine, outSamples: out, sampleRate: 44100, channels: 2);
		local Int is outFrames: out:length() / 2;
		Assert:isTrue(outFrames > 4750 && outFrames < 4850);
	}
}
