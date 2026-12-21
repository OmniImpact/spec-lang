#! Package base:audio
#! Shared WSOLA (Waveform Similarity Overlap-Add) time-scale and linear resampler
#! engine used by [PitchShiftEffect] and [PlaybackSpeedEffect].

Class is AudioWsola{
	replace [String] is namespace: ['base', 'audio'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', List]
	];

	local Int is winFrames: 1024;
	local Int is hopFrames: 512;
	local Int is searchRadius: 128;

	local List of Float is hann: [];
	local List of Float is inBuf: [];
	local List of Float is prevTail: [];
	local Boolean is hasPrevTail: false;
	local Float is srcFramePos: 0.0;

	local List of Float is resampPrev: [];
	local Boolean is hasResampPrev: false;
	local Float is resampPhase: 0.0;

	replace Function is init(){
		initHann();
	}

	local Function is initHann(){
		if { hann:length() == winFrames } then { return; }
		hann:clear();
		local Float is denom: (winFrames - 1) as Float;
		local Float is twoPi: 6.283185307179586;
		local Int is i: 0;
		while { i < winFrames } {
			local Float is w: 0.5 * (1.0 - Math:cos(value: (twoPi * (i as Float)) / denom));
			hann:push(item: w);
			i++;
		}
	}

	## Resets all WSOLA overlap buffers and resampler phase state.
	Function is reset(){
		inBuf:clear();
		prevTail:clear();
		hasPrevTail: false;
		srcFramePos: 0.0;
		resampPrev:clear();
		hasResampPrev: false;
		resampPhase: 0.0;
	}

	local Function of Int is findBestOffset(Int is baseFrame, Int is totalFrames, Int is channels){
		if { !hasPrevTail || prevTail:length() < hopFrames * channels } then { return 0; }
		local Int is minOff: -searchRadius;
		if { baseFrame + minOff < 0 } then { minOff: -baseFrame; }
		local Int is maxOff: searchRadius;
		if { baseFrame + maxOff + winFrames > totalFrames } then {
			maxOff: totalFrames - winFrames - baseFrame;
		}
		if { minOff >= maxOff } then { return 0; }

		local Int is bestOff: 0;
		local Float is bestScore: -1000000000.0;
		local Int is step: 4;
		local Int is off: minOff;
		while { off <= maxOff } {
			local Float is score: 0.0;
			local Int is f: 0;
			while { f < hopFrames } {
				local Int is aIdx: f * channels;
				local Int is bIdx: (baseFrame + off + f) * channels;
				score: score + prevTail:get(index: aIdx, default: 0.0) * inBuf:get(index: bIdx, default: 0.0);
				f: f + 4;
			}
			if { score > bestScore } then {
				bestScore: score;
				bestOff: off;
			}
			off: off + step;
		}
		return bestOff;
	}

	## Time-stretches [inSamples] by [tempo] (`>1.0` faster/shorter, `<1.0` slower/longer)
	## without changing pitch, appending output frames to [outSamples].
	Function is processTimeScale(List of Float is inSamples, List of Float is outSamples, Int is channels, Float is tempo){
		if { channels <= 0 } then { return; }
		local Float is safeTempo: tempo;
		if { safeTempo < 0.25 } then { safeTempo: 0.25; }
		if { safeTempo > 4.0 } then { safeTempo: 4.0; }

		local Int is nIn: inSamples:length();
		local Int is i: 0;
		while { i < nIn } {
			inBuf:push(item: inSamples:get(index: i, default: 0.0));
			i++;
		}

		local Int is totalFrames: inBuf:length() / channels;
		local Int is minNeeded: winFrames + searchRadius;
		while { Math:toInt(value: srcFramePos) + minNeeded <= totalFrames } {
			local Int is baseFrame: Math:toInt(value: srcFramePos);
			local Int is bestOff: findBestOffset(baseFrame: baseFrame, totalFrames: totalFrames, channels: channels);
			local Int is pickFrame: baseFrame + bestOff;
			if { pickFrame < 0 } then { pickFrame: 0; }
			if { pickFrame + winFrames > totalFrames } then { pickFrame: totalFrames - winFrames; }

			local Int is f: 0;
			while { f < hopFrames } {
				local Float is wHead: hann:get(index: f, default: 0.0);
				local Int is c: 0;
				while { c < channels } {
					local Float is sNew: inBuf:get(index: (pickFrame + f) * channels + c, default: 0.0) * wHead;
					local Float is sPrev: if({ hasPrevTail }, { prevTail:get(index: f * channels + c, default: 0.0) }, { 0.0 });
					outSamples:push(item: sPrev + sNew);
					c++;
				}
				f++;
			}

			prevTail:clear();
			f: 0;
			while { f < hopFrames } {
				local Float is wTail: hann:get(index: hopFrames + f, default: 0.0);
				local Int is c: 0;
				while { c < channels } {
					local Float is sTail: inBuf:get(index: (pickFrame + hopFrames + f) * channels + c, default: 0.0) * wTail;
					prevTail:push(item: sTail);
					c++;
				}
				f++;
			}
			hasPrevTail: true;
			srcFramePos: srcFramePos + (hopFrames as Float) * safeTempo;
		}

		local Int is dropFrames: Math:toInt(value: srcFramePos) - searchRadius;
		if { dropFrames > 0 } then {
			local Int is dropSamples: dropFrames * channels;
			local Int is remSamples: inBuf:length() - dropSamples;
			local List of Float is nextBuf: [];
			local Int is ri: 0;
			while { ri < remSamples } {
				nextBuf:push(item: inBuf:get(index: dropSamples + ri, default: 0.0));
				ri++;
			}
			inBuf: nextBuf;
			srcFramePos: srcFramePos - (dropFrames as Float);
		}
	}

	## Resamples interleaved [inSamples] by [ratio] (`>1.0` pitches up/shortens, `<1.0` pitches down/lengthens)
	## using linear interpolation with phase continuity across chunks.
	Function is processResample(List of Float is inSamples, List of Float is outSamples, Int is channels, Float is ratio){
		if { channels <= 0 || inSamples:length() < channels } then { return; }
		local Float is safeRatio: ratio;
		if { safeRatio < 0.25 } then { safeRatio: 0.25; }
		if { safeRatio > 4.0 } then { safeRatio: 4.0; }

		local Int is inFrames: inSamples:length() / channels;
		local Float is pos: resampPhase;
		while { pos < (inFrames as Float) } {
			local Int is f0: Math:toInt(value: pos);
			local Float is frac: pos - (f0 as Float);
			local Int is c: 0;
			while { c < channels } {
				local Float is s0: if({ f0 == 0 && hasResampPrev && pos < 0.0 }, {
					resampPrev:get(index: c, default: 0.0)
				}, {
					inSamples:get(index: f0 * channels + c, default: 0.0)
				});
				local Int is f1: if({ f0 + 1 < inFrames }, { f0 + 1 }, { inFrames - 1 });
				local Float is s1: inSamples:get(index: f1 * channels + c, default: s0);
				outSamples:push(item: s0 + (s1 - s0) * frac);
				c++;
			}
			pos: pos + safeRatio;
		}
		resampPhase: pos - (inFrames as Float);

		resampPrev:clear();
		local Int is lastBase: (inFrames - 1) * channels;
		local Int is c2: 0;
		while { c2 < channels } {
			resampPrev:push(item: inSamples:get(index: lastBase + c2, default: 0.0));
			c2++;
		}
		hasResampPrev: true;
	}
}
