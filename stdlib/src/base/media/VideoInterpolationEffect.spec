#! Package base:media
#! Frame-rate retargeting [VideoEffect] that blends adjacent decoded frames by elapsed
#! percentage when source playback falls below the configured target FPS (default `60`).

Class of VideoEffect is VideoInterpolationEffect{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'math', as Math()],
		['base', 'media', [EffectExecutionMode, VideoEffect]],
		['base', 'sys', as Mem()]
	];

	local Int is targetFpsVal: 60;
	local Boolean is enabledVal: true;

	## Enables or disables frame interpolation.
	Function is setEnabled(Boolean is enabled){
		enabledVal: enabled;
	}

	## Returns `true` when frame interpolation is enabled.
	Function of Boolean is isEnabled(){
		return enabledVal;
	}

	## Sets the target frame rate in FPS (clamped to `0..240`; `0` disables).
	Function is setTargetFps(Int is fps){
		if { fps <= 0 } then {
			targetFpsVal: 0;
		} else if { fps > 240 } then {
			targetFpsVal: 240;
		} else {
			targetFpsVal: fps;
		}
	}

	replace Function of String is effectName(){
		return 'video_interpolation';
	}

	replace Function of Boolean is isBypassed(){
		return !enabledVal || targetFpsVal <= 0;
	}

	replace Function of Int is requiredCacheMs(){
		return if({ isBypassed() }, { 0 }, { 150 });
	}

	replace Function of Int is targetFps(){
		return if({ isBypassed() }, { 0 }, { targetFpsVal });
	}

	replace Function of EffectExecutionMode is executionMode(){
		return EffectExecutionMode:INLINE;
	}

	replace Function is reset(){
	}

	replace Function is applyFrame(
		PixelCanvas is prevFrame,
		PixelCanvas is nextFrame,
		Int is prevPtsMs,
		Int is nextPtsMs,
		Float is targetPtsMs,
		PixelCanvas is outFrame
	){
		local Int is pAddr: prevFrame:pixelsAddr();
		local Int is nAddr: nextFrame:pixelsAddr();
		local Int is oAddr: outFrame:pixelsAddr();
		if { pAddr == 0 || oAddr == 0 } then { return; }
		local Int is w: outFrame:width;
		local Int is h: outFrame:height;
		local Int is bytes: w * h * 4;
		if { bytes <= 0 } then { return; }

		if { isBypassed() || nAddr == 0 || pAddr == nAddr || nextPtsMs == prevPtsMs ||
			prevFrame:width != w || prevFrame:height != h ||
			nextFrame:width != w || nextFrame:height != h } then {
			Mem:copy(dst: oAddr, src: pAddr, bytes: bytes);
			return;
		}

		local Float is span: (nextPtsMs - prevPtsMs) as Float;
		local Float is alpha: (targetPtsMs - (prevPtsMs as Float)) / span;
		if { alpha <= 0.004 } then {
			Mem:copy(dst: oAddr, src: pAddr, bytes: bytes);
			return;
		}
		if { alpha >= 0.996 } then {
			Mem:copy(dst: oAddr, src: nAddr, bytes: bytes);
			return;
		}

		local Int is weight: Math:toInt(value: alpha * 256.0);
		if { weight <= 0 } then {
			Mem:copy(dst: oAddr, src: pAddr, bytes: bytes);
			return;
		}
		if { weight >= 256 } then {
			Mem:copy(dst: oAddr, src: nAddr, bytes: bytes);
			return;
		}
		local Int is inv: 256 - weight;
		local Int is mask: 16711935;
		local Int is pairEnd: bytes - (bytes % 8);
		local Int is off: 0;
		while { off < pairEnd } {
			local Int is q0: Mem:loadI64(ptr: pAddr, byteOffset: off);
			local Int is q1: Mem:loadI64(ptr: nAddr, byteOffset: off);
			if { q0 == q1 } then {
				Mem:storeI64(ptr: oAddr, byteOffset: off, val: q0);
			} else {
				local Int is p0: q0 & 4294967295;
				local Int is p1: q1 & 4294967295;
				local Int is rb0: (((p0 & mask) * inv + (p1 & mask) * weight) >> 8) & mask;
				local Int is ag0: ((((p0 >> 8) & mask) * inv + ((p1 >> 8) & mask) * weight) >> 8) & mask;
				local Int is outLo: (rb0 | (ag0 << 8)) & 4294967295;

				local Int is p2: (q0 >> 32) & 4294967295;
				local Int is p3: (q1 >> 32) & 4294967295;
				local Int is rb1: (((p2 & mask) * inv + (p3 & mask) * weight) >> 8) & mask;
				local Int is ag1: ((((p2 >> 8) & mask) * inv + ((p3 >> 8) & mask) * weight) >> 8) & mask;
				local Int is outHi: (rb1 | (ag1 << 8)) & 4294967295;

				Mem:storeI64(ptr: oAddr, byteOffset: off, val: outLo | (outHi << 32));
			}
			off: off + 8;
		}
		while { off < bytes } {
			local Int is s0: Mem:loadU32(ptr: pAddr, byteOffset: off);
			local Int is s1: Mem:loadU32(ptr: nAddr, byteOffset: off);
			local Int is rb: (((s0 & mask) * inv + (s1 & mask) * weight) >> 8) & mask;
			local Int is ag: ((((s0 >> 8) & mask) * inv + ((s1 >> 8) & mask) * weight) >> 8) & mask;
			Mem:storeI32(ptr: oAddr, byteOffset: off, val: rb | (ag << 8));
			off: off + 4;
		}
	}
}
