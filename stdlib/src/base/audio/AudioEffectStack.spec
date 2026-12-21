#! Package base:audio
#! Composable stack of [AudioEffect] processors supporting both float and S16LE PCM buffers.

Class is AudioEffectStack{
	replace [String] is namespace: ['base', 'audio'];

	merge [[String]] is using: [
		['base', 'audio', AudioEffect],
		['base', 'struct', List]
	];

	local [AudioEffect] is chain: [];
	local List of Float is bufA: [];
	local List of Float is bufB: [];

	## Appends [effect] to the end of the processing stack.
	Function is add(AudioEffect is effect){
		chain:push(item: effect);
	}

	## Removes all effects from the stack.
	Function is clear(){
		chain: [];
	}

	## Resets internal DSP state on every effect in the stack.
	Function is reset(){
		local Int is i: 0;
		while { i < chain:length() } {
			chain:get(index: i):reset();
			i++;
		}
	}

	## Returns `true` when the stack is empty or every effect is currently bypassed.
	Function of Boolean is isAllBypassed(){
		local Int is i: 0;
		while { i < chain:length() } {
			if { !chain:get(index: i):isBypassed() } then { return false; }
			i++;
		}
		return true;
	}

	## Returns the maximum lookahead/reverse cache window in milliseconds declared by effects in this stack.
	Function of Int is maxRequiredCacheMs(){
		local Int is best: 0;
		local Int is i: 0;
		while { i < chain:length() } {
			local Int is req: chain:get(index: i):requiredCacheMs();
			if { req > best } then { best: req; }
			i++;
		}
		return best;
	}

	## Returns the summed algorithmic latency in milliseconds of all active effects in this stack.
	Function of Int is totalLatencyMs(){
		local Int is sum: 0;
		local Int is i: 0;
		while { i < chain:length() } {
			local AudioEffect is fx: chain:get(index: i);
			if { !fx:isBypassed() } then {
				sum: sum + fx:latencyMs();
			}
			i++;
		}
		return sum;
	}

	## Returns the ordered list of effects in this stack.
	Function of [AudioEffect] is effects(){
		return chain;
	}

	## Runs all non-bypassed effects in order on normalized float samples.
	Function is process(List of Float is inSamples, List of Float is outSamples, Int is sampleRate, Int is channels){
		outSamples:clear();
		if { inSamples:length() == 0 } then { return; }
		if { isAllBypassed() } then {
			local Int is i: 0;
			while { i < inSamples:length() } {
				outSamples:push(item: inSamples:get(index: i, default: 0.0));
				i++;
			}
			return;
		}
		bufA:clear();
		local Int is ci: 0;
		while { ci < inSamples:length() } {
			bufA:push(item: inSamples:get(index: ci, default: 0.0));
			ci++;
		}
		local Int is ei: 0;
		while { ei < chain:length() } {
			local AudioEffect is fx: chain:get(index: ei);
			if { !fx:isBypassed() } then {
				bufB:clear();
				fx:process(inSamples: bufA, outSamples: bufB, sampleRate: sampleRate, channels: channels);
				local List of Float is tmp: bufA;
				bufA: bufB;
				bufB: tmp;
			}
			ei++;
		}
		local Int is oi: 0;
		while { oi < bufA:length() } {
			outSamples:push(item: bufA:get(index: oi, default: 0.0));
			oi++;
		}
	}

	## Runs the effect stack on S16LE byte PCM, with zero-overhead passthrough when all effects are bypassed.
	Function is processPcm16(List of Byte is inPcm, List of Byte is outPcm, Int is sampleRate, Int is channels){
		outPcm:clear();
		local Int is nBytes: inPcm:length();
		if { nBytes < 2 } then { return; }
		if { isAllBypassed() } then {
			local Int is pi: 0;
			while { pi < nBytes } {
				outPcm:push(item: inPcm:get(index: pi, default: 0 as Byte));
				pi++;
			}
			return;
		}
		local List of Float is fIn: [];
		local List of Float is fOut: [];
		local Int is bi: 0;
		while { bi + 1 < nBytes } {
			local Int is lo: (inPcm:get(index: bi, default: 0 as Byte) as Int) & 255;
			local Int is hi: (inPcm:get(index: bi + 1, default: 0 as Byte) as Int) & 255;
			local Int is s16: lo | (hi << 8);
			if { s16 >= 32768 } then { s16: s16 - 65536; }
			fIn:push(item: (s16 as Float) / 32768.0);
			bi: bi + 2;
		}
		process(inSamples: fIn, outSamples: fOut, sampleRate: sampleRate, channels: channels);
		local Int is fi: 0;
		while { fi < fOut:length() } {
			local Float is fv: fOut:get(index: fi, default: 0.0);
			if { fv > 1.0 } then { fv: 1.0; }
			if { fv < -1.0 } then { fv: -1.0; }
			local Int is iv: (fv * 32767.0) as Int;
			if { iv > 32767 } then { iv: 32767; }
			if { iv < -32768 } then { iv: -32768; }
			outPcm:push(item: (iv & 255) as Byte);
			outPcm:push(item: ((iv >> 8) & 255) as Byte);
			fi++;
		}
	}
}
