#! Package base:loom
#! Soft drop-shadow and inner-shadow rasterizers targeting [FiberTarget].

## Stateless 9-slice and corner-SDF shadow rasterizers.
Class is LoomShadow{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Cpu()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Simd()],
		['base', 'math', as Math()],
		['base', 'fiber', [FiberBlend, FiberTarget]],
		['base', 'loom', LoomRect]
	];

	local held Function is blendDirect(
		Int is pixelsPtr, Int is strideW, Int is px, Int is py,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is srcR, Int is srcG, Int is srcB, Int is srcA
	){
		if { srcA <= 0 || px < cX0 || px >= cX1 || py < cY0 || py >= cY1 } then { return; }
		local Int is off: (py * strideW + px) * 4;
		if { srcA >= 255 } then {
			Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (srcR << 16) | (srcG << 8) | srcB);
			return;
		}
		local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
		Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: FiberBlend:srcOver(dst: dst, srcA: srcA, srcR: srcR, srcG: srcG, srcB: srcB));
	}

	local held Function is blendShadowCorner4Way(
		Int is pixelsPtr, Int is strideW, Int is sx, Int is sy, Int is w, Int is h, Int is blur,
		Int is dx, Int is dy, Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is srcR, Int is srcG, Int is srcB, Int is baseA, Float is u
	){
		if { u <= 0.0 } then { return; }
		local Float is smooth: u * u * (3.0 - 2.0 * u);
		local Int is ab: (((baseA as Float) * smooth) + 0.5) as Int;
		if { ab <= 0 } then { return; }
		local Int is lx: sx - blur + dx;
		local Int is rx: sx + w + blur - 1 - dx;
		local Int is ty: sy - blur + dy;
		local Int is by: sy + h + blur - 1 - dy;
		LoomShadow:blendDirect(
			pixelsPtr: pixelsPtr, strideW: strideW, px: lx, py: ty,
			cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab
		);
		LoomShadow:blendDirect(
			pixelsPtr: pixelsPtr, strideW: strideW, px: rx, py: ty,
			cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab
		);
		LoomShadow:blendDirect(
			pixelsPtr: pixelsPtr, strideW: strideW, px: lx, py: by,
			cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab
		);
		LoomShadow:blendDirect(
			pixelsPtr: pixelsPtr, strideW: strideW, px: rx, py: by,
			cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, srcA: ab
		);
	}

	local held Function is drawShadowCorners(
		Int is pixelsPtr, Int is strideW, Int is sx, Int is sy, Int is w, Int is h, Int is blur, Int is r, Int is inset,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1, Int is srcR, Int is srcG, Int is srcB, Int is baseA, Float is blurF, Float is denom
	){
		local Int is cornerW: inset + blur;
		local Float is rf: r as Float;
		local Float is cornerPivot: (blur + r) as Float;
		local Boolean is useCornerSimd: Cpu:hasSimd() && cornerW >= 4;
		local Int is cScratch: 0;
		local Int is sOx: 0;
		local Int is sOy2: 0;
		local Int is sInD: 0;
		local Int is sSd: 0;
		local Int is sBaseU: 0;
		local Int is sU: 0;
		local Float is negInvDenom: (0.0 - 1.0) / denom;
		if { useCornerSimd } then {
			cScratch: Mem:alloc(bytes: 192);
			sOx: cScratch;
			sOy2: cScratch + 32;
			sInD: cScratch + 64;
			sSd: cScratch + 96;
			sBaseU: cScratch + 128;
			sU: cScratch + 160;
			Simd:fill4(dst: sBaseU, val: 1.0 - (blurF * 0.25 - rf) / denom);
		}
		local Int is dy: 0;
		while { dy < cornerW } {
			local Float is qy: cornerPivot - ((dy as Float) + 0.5);
			local Float is oyRow: if({ qy > 0.0 }, { qy }, { 0.0 });
			if { useCornerSimd } then {
				Simd:fill4(dst: sOy2, val: oyRow * oyRow);
			}
			local Int is dx: 0;
			if { useCornerSimd } then {
				while { dx + 4 <= cornerW } {
					local Int is lane: 0;
					while { lane < 4 } {
						local Float is qxl: cornerPivot - (((dx + lane) as Float) + 0.5);
						local Float is oxl: if({ qxl > 0.0 }, { qxl }, { 0.0 });
						local Float is maxDl: if({ qxl > qy }, { qxl }, { qy });
						local Float is inDl: if({ maxDl < 0.0 }, { maxDl }, { 0.0 });
						Mem:storeF64(ptr: sOx, byteOffset: lane * 8, val: oxl);
						Mem:storeF64(ptr: sInD, byteOffset: lane * 8, val: inDl);
						lane: lane + 1;
					}
					Simd:mul4(dst: sSd, a: sOx, b: sOx);
					Simd:add4(dst: sSd, a: sSd, b: sOy2);
					Simd:sqrt4(dst: sSd, a: sSd);
					Simd:add4(dst: sSd, a: sSd, b: sInD);
					Simd:axpy4(dst: sU, a: sSd, scalar: negInvDenom, c: sBaseU);
					Simd:clamp4(dst: sU, a: sU, lo: 0.0, hi: 1.0);
					lane: 0;
					while { lane < 4 } {
						LoomShadow:blendShadowCorner4Way(
							pixelsPtr: pixelsPtr, strideW: strideW, sx: sx, sy: sy, w: w, h: h, blur: blur,
							dx: dx + lane, dy: dy, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
							srcR: srcR, srcG: srcG, srcB: srcB, baseA: baseA, u: Mem:loadF64(ptr: sU, byteOffset: lane * 8)
						);
						lane: lane + 1;
					}
					dx: dx + 4;
				}
			}
			while { dx < cornerW } {
				local Float is qx: cornerPivot - ((dx as Float) + 0.5);
				local Float is ox: if({ qx > 0.0 }, { qx }, { 0.0 });
				local Float is oy: oyRow;
				local Float is maxD: if({ qx > qy }, { qx }, { qy });
				local Float is inD: if({ maxD < 0.0 }, { maxD }, { 0.0 });
				local Float is sd: Math:sqrt(value: ox * ox + oy * oy) + inD - rf;
				local Float is u: Math:clamp01(val: 1.0 - (sd + blurF * 0.25) / denom);
				LoomShadow:blendShadowCorner4Way(
					pixelsPtr: pixelsPtr, strideW: strideW, sx: sx, sy: sy, w: w, h: h, blur: blur,
					dx: dx, dy: dy, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
					srcR: srcR, srcG: srcG, srcB: srcB, baseA: baseA, u: u
				);
				dx: dx + 1;
			}
			dy: dy + 1;
		}
		if { cScratch != 0 } then {
			Mem:free(ptr: cScratch);
		}
	}

	## Draws a soft drop shadow for a rounded rectangle onto [target].
	held Function is drawShadow(
		FiberTarget is target,
		Int is x, Int is y, Int is w, Int is h,
		Int is radius: 0, Int is offsetX: 0, Int is offsetY: 4, Int is blurRadius: 8,
		Int is color: 1426063360, Int is spread: 0
	){
		if { !target:isValid() } then { return; }
		if { spread != 0 } then {
			local Int is ew: w + spread * 2;
			local Int is eh: h + spread * 2;
			local Int is er: if({ radius > 0 }, { Math:max(a: 0, b: radius + spread) }, { 0 });
			LoomShadow:drawShadow(
				target: target, x: x - spread, y: y - spread, w: ew, h: eh,
				radius: er, offsetX: offsetX, offsetY: offsetY, blurRadius: blurRadius, color: color, spread: 0
			);
			return;
		}
		if { w <= 0 || h <= 0 || color == 0 } then { return; }
		local Int is sx: x + offsetX;
		local Int is sy: y + offsetY;
		if { blurRadius <= 0 } then {
			LoomRect:fillRoundRect(target: target, x: sx, y: sy, w: w, h: h, radius: radius, color: color);
			return;
		}
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is strideW: target:width;
		local Int is cX0: target:minX();
		local Int is cY0: target:minY();
		local Int is cX1: target:maxX();
		local Int is cY1: target:maxY();

		local Int is blur: blurRadius;
		local Int is maxR: if({ w < h }, { w / 2 }, { h / 2 });
		local Int is r: if({ radius > maxR }, { maxR }, { if({ radius < 0 }, { 0 }, { radius }) });
		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;
		local Int is baseA: (color >> 24) & 255;
		local Float is blurF: blur as Float;
		local Float is denom: blurF * 1.25;
		local Int is inset: if({ r > blur }, { r }, { blur });
		if { inset * 2 > w } then { inset: w / 2; }
		if { inset * 2 > h } then { inset: h / 2; }

		local Int is midX0: sx + inset;
		local Int is midX1: sx + w - inset;
		local Int is midY0: sy + inset;
		local Int is midY1: sy + h - inset;
		local Int is midW: midX1 - midX0;
		local Int is midH: midY1 - midY0;

		if { midW > 0 && midH > 0 } then {
			LoomRect:fillRect(target: target, x: midX0, y: midY0, w: midW, h: midH, color: color);
		}
		if { midW > 0 } then {
			local Int is ey: sy - blur;
			while { ey < midY0 } {
				local Float is sd: (sy as Float) - ((ey as Float) + 0.5);
				local Float is u: Math:clamp01(val: 1.0 - (sd + blurF * 0.25) / denom);
				if { u > 0.0 } then {
					local Float is smooth: u * u * (3.0 - 2.0 * u);
					local Int is ab: (((baseA as Float) * smooth) + 0.5) as Int;
					if { ab > 0 } then {
						local Int is rowCol: (ab << 24) | (srcR << 16) | (srcG << 8) | srcB;
						LoomRect:fillRect(target: target, x: midX0, y: ey, w: midW, h: 1, color: rowCol);
						local Int is botY: sy + h - 1 - (ey - sy);
						LoomRect:fillRect(target: target, x: midX0, y: botY, w: midW, h: 1, color: rowCol);
					}
				}
				ey: ey + 1;
			}
		}
		if { midH > 0 } then {
			local Int is ex: sx - blur;
			while { ex < midX0 } {
				local Float is sd: (sx as Float) - ((ex as Float) + 0.5);
				local Float is u: Math:clamp01(val: 1.0 - (sd + blurF * 0.25) / denom);
				if { u > 0.0 } then {
					local Float is smooth: u * u * (3.0 - 2.0 * u);
					local Int is ab: (((baseA as Float) * smooth) + 0.5) as Int;
					if { ab > 0 } then {
						local Int is colC: (ab << 24) | (srcR << 16) | (srcG << 8) | srcB;
						LoomRect:fillRect(target: target, x: ex, y: midY0, w: 1, h: midH, color: colC);
						local Int is rightX: sx + w - 1 - (ex - sx);
						LoomRect:fillRect(target: target, x: rightX, y: midY0, w: 1, h: midH, color: colC);
					}
				}
				ex: ex + 1;
			}
		}
		LoomShadow:drawShadowCorners(
			pixelsPtr: pixelsPtr, strideW: strideW, sx: sx, sy: sy, w: w, h: h, blur: blur, r: r, inset: inset,
			cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: srcR, srcG: srcG, srcB: srcB, baseA: baseA, blurF: blurF, denom: denom
		);
	}

	## Returns the inner-shadow ramp factor (`0.0..1.0`) for shifted signed distance [sdShift].
	held Function of Float is innerShadowFactor(Float is sdShift, Int is blur, Float is blurF){
		if { blur <= 0 } then {
			return if({ sdShift >= 0.0 }, { 1.0 }, { 0.0 });
		}
		return Math:clamp01(val: (sdShift + blurF) / (blurF * 1.25));
	}
}
