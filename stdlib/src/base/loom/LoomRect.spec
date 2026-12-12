#! Package base:loom
#! Rectangle and rounded-rectangle rasterization primitives targeting [FiberTarget].

## Stateless rectangle, border, and anti-aliased rounded-rectangle rasterizers.
Class is LoomRect{
	replace [String] is namespace: ['base', 'loom'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'fiber', [FiberBlend, FiberTarget, RenderQuality]]
	];

	## Signed distance to an axis-aligned rounded rectangle centered at ([cx], [cy]).
	held Function of Float is roundBoxSd(Float is px, Float is py, Float is cx, Float is cy, Float is halfW, Float is halfH, Float is r){
		local Float is dxAbs: Math:abs(value: px - cx);
		local Float is dyAbs: Math:abs(value: py - cy);
		local Float is dx: dxAbs - (halfW - r);
		local Float is dy: dyAbs - (halfH - r);
		local Float is qx: Math:max(a: dx, b: 0.0);
		local Float is qy: Math:max(a: dy, b: 0.0);
		local Float is outD: Math:sqrt(value: qx * qx + qy * qy);
		local Float is maxD: Math:max(a: dx, b: dy);
		local Float is inD: Math:min(a: maxD, b: 0.0);
		return outD + inD - r;
	}

	## Fills a clipped axis-aligned rectangle ([x], [y], [w], [h]) with Porter-Duff src-over [color].
	held Function is fillRect(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is color){
		if { !target:isValid() || w <= 0 || h <= 0 } then { return; }
		local Int is srcA: (color >> 24) & 255;
		if { srcA == 0 } then { return; }

		local Int is rx: target:minX();
		local Int is ry: target:minY();
		local Int is x1: target:maxX();
		local Int is y1: target:maxY();
		if { x > rx } then { rx: x; }
		if { y > ry } then { ry: y; }
		if { x + w < x1 } then { x1: x + w; }
		if { y + h < y1 } then { y1: y + h; }
		local Int is rw: x1 - rx;
		local Int is rh: y1 - ry;
		if { rw <= 0 || rh <= 0 } then { return; }

		local Int is ptr: target:pixelsPtr;
		local Int is bw: target:width;
		if { srcA >= 255 } then {
			local Int is row0Off: (ry * bw + rx) * 4;
			local Int is row0Addr: ptr + row0Off;
			Mem:storeI32(ptr: row0Addr, byteOffset: 0, val: color);
			local Int is filled: 1;
			while { filled < rw } {
				local Int is chunk: if({ filled <= rw - filled }, { filled }, { rw - filled });
				Mem:copy(dst: row0Addr + filled * 4, src: row0Addr, bytes: chunk * 4);
				filled: filled + chunk;
			}
			local Int is rowBytes: rw * 4;
			local Int is strideBytes: bw * 4;
			local Int is py: 1;
			while { py < rh } {
				Mem:copy(dst: row0Addr + py * strideBytes, src: row0Addr, bytes: rowBytes);
				py: py + 1;
			}
			return;
		}

		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;
		local Int is py: ry;
		while { py < y1 } {
			local Int is px: rx;
			while { px < x1 } {
				local Int is off: (py * bw + px) * 4;
				local Int is dst: Mem:loadI32(ptr: ptr, byteOffset: off);
				Mem:storeI32(ptr: ptr, byteOffset: off, val: FiberBlend:srcOver(dst: dst, srcA: srcA, srcR: srcR, srcG: srcG, srcB: srcB));
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Strokes an axis-aligned rectangle outline with fractional [thicknessF] inset inside ([x], [y], [w], [h]).
	held Function is strokeRectF(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is color, Float is thicknessF){
		if { w <= 0 || h <= 0 || thicknessF <= 0.0 || color == 0 } then { return; }
		local Int is whole: Math:floor(value: thicknessF) as Int;
		local Float is frac: thicknessF - (whole as Float);
		local Int is maxT: if({ w < h }, { w / 2 }, { h / 2 });
		if { whole > maxT } then {
			whole: maxT;
			frac: 0.0;
		}
		if { whole > 0 } then {
			LoomRect:fillRect(target: target, x: x, y: y, w: w, h: whole, color: color);
			LoomRect:fillRect(target: target, x: x, y: y + h - whole, w: w, h: whole, color: color);
			LoomRect:fillRect(target: target, x: x, y: y + whole, w: whole, h: h - 2 * whole, color: color);
			LoomRect:fillRect(target: target, x: x + w - whole, y: y + whole, w: whole, h: h - 2 * whole, color: color);
		}
		if { frac > 0.001 && (whole * 2) < w && (whole * 2) < h } then {
			local Int is aaCol: FiberBlend:scaleAlpha(color: color, cov: frac);
			if { aaCol != 0 } then {
				local Int is iw: w - 2 * whole;
				local Int is ih: h - 2 * whole;
				local Int is ix: x + whole;
				local Int is iy: y + whole;
				LoomRect:fillRect(target: target, x: ix, y: iy, w: iw, h: 1, color: aaCol);
				if { ih > 1 } then {
					LoomRect:fillRect(target: target, x: ix, y: iy + ih - 1, w: iw, h: 1, color: aaCol);
				}
				if { ih > 2 } then {
					LoomRect:fillRect(target: target, x: ix, y: iy + 1, w: 1, h: ih - 2, color: aaCol);
					if { iw > 1 } then {
						LoomRect:fillRect(target: target, x: ix + iw - 1, y: iy + 1, w: 1, h: ih - 2, color: aaCol);
					}
				}
			}
		}
	}

	## Strokes an axis-aligned rectangle outline with integer pixel [thickness].
	held Function is strokeRect(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is color, Int is thickness: 1){
		if { w <= 0 || h <= 0 || thickness <= 0 } then { return; }
		local Int is t: thickness;
		if { t * 2 > w } then { t: w / 2; }
		if { t * 2 > h } then { t: h / 2; }
		if { t <= 0 } then { t: 1; }
		LoomRect:fillRect(target: target, x: x, y: y, w: w, h: t, color: color);
		LoomRect:fillRect(target: target, x: x, y: y + h - t, w: w, h: t, color: color);
		LoomRect:fillRect(target: target, x: x, y: y, w: t, h: h, color: color);
		LoomRect:fillRect(target: target, x: x + w - t, y: y, w: t, h: h, color: color);
	}

	## Fills a rounded rectangle with optional anti-aliased corners using solid [color] and [quality].
	held Function is fillRoundRect(
		FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is radius, Int is color,
		RenderQuality is quality: RenderQuality:HIGH
	){
		if { w <= 0 || h <= 0 } then { return; }
		if { radius <= 0 } then {
			LoomRect:fillRect(target: target, x: x, y: y, w: w, h: h, color: color);
			return;
		}
		local Int is maxR: if({ w < h }, { w / 2 }, { h / 2 });
		local Int is r: if({ radius > maxR }, { maxR }, { radius });
		if { r <= 0 } then {
			LoomRect:fillRect(target: target, x: x, y: y, w: w, h: h, color: color);
			return;
		}
		LoomRect:fillRect(target: target, x: x + r, y: y, w: w - 2 * r, h: h, color: color);
		LoomRect:fillRect(target: target, x: x, y: y + r, w: r, h: h - 2 * r, color: color);
		LoomRect:fillRect(target: target, x: x + w - r, y: y + r, w: r, h: h - 2 * r, color: color);

		local Int is baseA: (color >> 24) & 255;
		local Int is rgb: color & 16777215;
		local Float is rf: r as Float;
		local Int is dy: 0;
		while { dy < r } {
			local Float is cyf: rf - 0.5 - (dy as Float);
			local Int is dx: 0;
			while { dx < r } {
				local Float is cxf: rf - 0.5 - (dx as Float);
				local Float is d: Math:sqrt(value: cxf * cxf + cyf * cyf);
				local Float is cov: Math:clamp01(val: rf - d + 0.5);
				if { quality == RenderQuality:LOW } then {
					cov: if({ d <= rf }, { 1.0 }, { 0.0 });
				}
				local Int is ab: (((baseA as Float) * cov) + 0.5) as Int;
				if { ab > 0 } then {
					local Int is pxCol: if({ ab >= baseA }, { color }, { (ab << 24) | rgb });
					LoomRect:fillRect(target: target, x: x + dx, y: y + dy, w: 1, h: 1, color: pxCol);
					LoomRect:fillRect(target: target, x: x + w - 1 - dx, y: y + dy, w: 1, h: 1, color: pxCol);
					LoomRect:fillRect(target: target, x: x + dx, y: y + h - 1 - dy, w: 1, h: 1, color: pxCol);
					LoomRect:fillRect(target: target, x: x + w - 1 - dx, y: y + h - 1 - dy, w: 1, h: 1, color: pxCol);
				}
				dx: dx + 1;
			}
			dy: dy + 1;
		}
	}
}
