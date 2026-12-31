#! Package base:mold:topo
#! Packs a [SceneTopology] into Vulkan-ready 24-byte/vertex (`xyz + rgb`) triangle and line-list native buffers.

## Compiles [SceneTopology] primitives (sky dome, planes, boxes, wedges, 3D lines) into reusable GPU-uploadable buffers.
Class is MeshBuffer{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'topo', [Box3, Color3, LineSeg3, Plane3, SceneTopology, Vec3, Wedge3]],
		['base', 'sys', [CStructBuf, as Mem()]]
	];

	Int is vertAddr: 0;
	Int is vertBytes: 0;
	Int is idxAddr: 0;
	Int is idxBytes: 0;
	Int is idxCount: 0;

	Int is lineVertAddr: 0;
	Int is lineVertBytes: 0;
	Int is lineVertCount: 0;

	Int is selVertAddr: 0;
	Int is selVertBytes: 0;
	Int is selIdxAddr: 0;
	Int is selIdxBytes: 0;
	Int is selIdxCount: 0;

	Int is transVertAddr: 0;
	Int is transVertBytes: 0;
	Int is transIdxAddr: 0;
	Int is transIdxBytes: 0;
	Int is transIdxCount: 0;

	local Int is vertCap: 0;
	local Int is idxCap: 0;
	local Int is lineCap: 0;
	local Int is selVertCap: 0;
	local Int is selIdxCap: 0;
	local Int is transVertCap: 0;
	local Int is transIdxCap: 0;
	local Boolean is curEnableSpec: false;
	local Vec3 is curEyePos: (x: 0.0, y: 15.0, z: 90.0);
	local Vec3 is curSunDir: (x: 0.45, y: 0.80, z: 0.39);

	local Function of Boolean is ensureTriCapacity(Int is needVBytes, Int is needIBytes){
		if { needVBytes > vertCap || vertAddr == 0 } then {
			if { vertAddr != 0 } then { Mem:free(ptr: vertAddr); vertAddr: 0; vertCap: 0; }
			vertAddr: Mem:alloc(bytes: needVBytes);
			if { vertAddr == 0 } then { return false; }
			vertCap: needVBytes;
		}
		if { needIBytes > idxCap || idxAddr == 0 } then {
			if { idxAddr != 0 } then { Mem:free(ptr: idxAddr); idxAddr: 0; idxCap: 0; }
			idxAddr: Mem:alloc(bytes: needIBytes);
			if { idxAddr == 0 } then { return false; }
			idxCap: needIBytes;
		}
		return true;
	}

	local Function of Boolean is ensureLineCapacity(Int is needBytes){
		if { needBytes <= lineCap && lineVertAddr != 0 } then { return true; }
		if { lineVertAddr != 0 } then { Mem:free(ptr: lineVertAddr); lineVertAddr: 0; lineCap: 0; }
		lineVertAddr: Mem:alloc(bytes: needBytes);
		if { lineVertAddr == 0 } then { return false; }
		lineCap: needBytes;
		return true;
	}

	local Function of Boolean is ensureTransCapacity(Int is needVBytes, Int is needIBytes){
		if { needVBytes > transVertCap || transVertAddr == 0 } then {
			if { transVertAddr != 0 } then { Mem:free(ptr: transVertAddr); transVertAddr: 0; transVertCap: 0; }
			transVertAddr: Mem:alloc(bytes: needVBytes);
			if { transVertAddr == 0 } then { return false; }
			transVertCap: needVBytes;
		}
		if { needIBytes > transIdxCap || transIdxAddr == 0 } then {
			if { transIdxAddr != 0 } then { Mem:free(ptr: transIdxAddr); transIdxAddr: 0; transIdxCap: 0; }
			transIdxAddr: Mem:alloc(bytes: needIBytes);
			if { transIdxAddr == 0 } then { return false; }
			transIdxCap: needIBytes;
		}
		return true;
	}

	local held Function is writeVert(Int is dstAddr, Int is byteOff, Float is x, Float is y, Float is z, Float is r, Float is g, Float is b){
		CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOff, val: x);
		CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOff + 4, val: y);
		CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOff + 8, val: z);
		CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOff + 12, val: r);
		CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOff + 16, val: g);
		CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOff + 20, val: b);
	}

	local held Function is writeVertStride(
		Int is dstAddr, Int is byteOff, Int is stride,
		Float is x, Float is y, Float is z, Float is r, Float is g, Float is b, Float is a
	){
		MeshBuffer:writeVert(dstAddr: dstAddr, byteOff: byteOff, x: x, y: y, z: z, r: r, g: g, b: b);
		if { stride == 28 } then {
			CStructBuf:packF32At(dstAddr: dstAddr, byteOffset: byteOff + 24, val: a);
		}
	}

	local Function of Color3 is shadeFaceSpecular(Color3 is col, Vec3 is p0, Vec3 is p1, Vec3 is p2, Float is specularity){
		if { !curEnableSpec || specularity <= 0.005 } then { return col; }
		local Vec3 is e1: p1:sub(other: p0);
		local Vec3 is e2: p2:sub(other: p0);
		local Vec3 is n: e1:cross(other: e2):normalize();
		if { n:lengthSq() < 0.0001 || n:dot(other: curSunDir) <= 0.0 } then { return col; }
		local Vec3 is center: p0:add(other: p2):scale(s: 0.5);
		local Vec3 is vDir: curEyePos:sub(other: center):normalize();
		local Vec3 is hVec: curSunDir:add(other: vDir):normalize();
		local Float is ndoth: n:dot(other: hVec);
		if { ndoth <= 0.0 } then { return col; }
		local Float is p2s: ndoth * ndoth;
		local Float is p4s: p2s * p2s;
		local Float is p16s: p4s * p4s * p4s * p4s;
		local Float is s: p16s * Math:clamp01(val: specularity) * 0.75;
		return Color3(
			r: Math:clamp01(val: col:r + s),
			g: Math:clamp01(val: col:g + s),
			b: Math:clamp01(val: col:b + s),
			a: col:a
		);
	}

	local held Function is writeQuadIndices(Int is dstIdx, Int is iOff, Int is a, Int is b, Int is c, Int is d){
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 0, v: a);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 2, v: b);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 4, v: c);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 6, v: a);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 8, v: c);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 10, v: d);
	}

	local Function is writeSkyDome(Color3 is sky, Color3 is hor, Float is radius, Int is stacks, Int is slices){
		local Float is pi: 3.14159265359;
		local Int is vOff: 0;
		times stacks + 1 { (Int is st)
			local Float is v: (st as Float) / (stacks as Float);
			local Float is phi: v * pi;
			local Float is yDir: Math:cos(value: phi);
			local Float is ringR: Math:sin(value: phi);
			local Float is inv: 1.0 - Math:abs(value: yDir);
			local Float is band: inv * inv * inv;
			local Float is r: Math:lerp(a: sky:r, b: hor:r, t: band);
			local Float is g: Math:lerp(a: sky:g, b: hor:g, t: band);
			local Float is b: Math:lerp(a: sky:b, b: hor:b, t: band);
			times slices + 1 { (Int is sl)
				local Float is u: (sl as Float) / (slices as Float);
				local Float is theta: u * 2.0 * pi;
				local Float is x: radius * ringR * Math:cos(value: theta);
				local Float is y: radius * yDir;
				local Float is z: radius * ringR * Math:sin(value: theta);
				MeshBuffer:writeVert(dstAddr: vertAddr, byteOff: vOff, x: x, y: y, z: z, r: r, g: g, b: b);
				vOff: vOff + 24;
			}
		}
		local Int is rowStride: slices + 1;
		local Int is iOff: 0;
		times stacks { (Int is st)
			times slices { (Int is sl)
				local Int is a: st * rowStride + sl;
				local Int is b: a + rowStride;
				local Int is c0: a + 1;
				local Int is d0: b + 1;
				Mem:storeI32(ptr: idxAddr, byteOffset: iOff, val: (b * 65536) + a);
				Mem:storeI32(ptr: idxAddr, byteOffset: iOff + 4, val: (a * 65536) + d0);
				Mem:storeI32(ptr: idxAddr, byteOffset: iOff + 8, val: (c0 * 65536) + d0);
				iOff: iOff + 12;
			}
		}
	}

	local Function of Boolean is ensureSelCapacity(Int is needVBytes, Int is needIBytes){
		if { needVBytes > selVertCap || selVertAddr == 0 } then {
			if { selVertAddr != 0 } then { Mem:free(ptr: selVertAddr); selVertAddr: 0; selVertCap: 0; }
			selVertAddr: Mem:alloc(bytes: needVBytes);
			if { selVertAddr == 0 } then { return false; }
			selVertCap: needVBytes;
		}
		if { needIBytes > selIdxCap || selIdxAddr == 0 } then {
			if { selIdxAddr != 0 } then { Mem:free(ptr: selIdxAddr); selIdxAddr: 0; selIdxCap: 0; }
			selIdxAddr: Mem:alloc(bytes: needIBytes);
			if { selIdxAddr == 0 } then { return false; }
			selIdxCap: needIBytes;
		}
		return true;
	}

	local Function is writePlaneTo(Int is dstVert, Int is dstIdx, Plane3 is pl, Int is baseVert, Int is iOff, Int is stride: 24){
		local Vec3 is n: pl:normal:normalize();
		if { n:lengthSq() < 0.0001 } then { n: Vec3(x: 0.0, y: 1.0, z: 0.0); }
		local Vec3 is upRef: if({ Math:abs(value: n:y) < 0.9 }, { Vec3(x: 0.0, y: 1.0, z: 0.0) }, { Vec3(x: 0.0, y: 0.0, z: 1.0) });
		local Vec3 is uAxis: upRef:cross(other: n):normalize():scale(s: pl:halfExtent);
		local Vec3 is vAxis: n:cross(other: uAxis):normalize():scale(s: pl:halfExtent);

		local Vec3 is p0: pl:origin:sub(other: uAxis):sub(other: vAxis);
		local Vec3 is p1: pl:origin:add(other: uAxis):sub(other: vAxis);
		local Vec3 is p2: pl:origin:add(other: uAxis):add(other: vAxis);
		local Vec3 is p3: pl:origin:sub(other: uAxis):add(other: vAxis);

		local Color3 is topCol: pl:color;
		if { pl:selected } then {
			topCol: Color3(
				r: Math:lerp(a: topCol:r, b: 0.90, t: 0.18),
				g: Math:lerp(a: topCol:g, b: 0.94, t: 0.18),
				b: Math:lerp(a: topCol:b, b: 1.00, t: 0.18),
				a: topCol:a
			);
		}
		local Color3 is botCol: topCol:scale(s: 0.80);
		topCol: shadeFaceSpecular(col: topCol, p0: p0, p1: p1, p2: p2, specularity: pl:specularity);
		botCol: shadeFaceSpecular(col: botCol, p0: p0, p1: p3, p2: p2, specularity: pl:specularity);
		local Int is vOff: baseVert * stride;
		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 0 * stride, stride: stride,
			x: p0:x, y: p0:y, z: p0:z, r: topCol:r, g: topCol:g, b: topCol:b, a: topCol:a
		);
		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 1 * stride, stride: stride,
			x: p1:x, y: p1:y, z: p1:z, r: topCol:r, g: topCol:g, b: topCol:b, a: topCol:a
		);
		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 2 * stride, stride: stride,
			x: p2:x, y: p2:y, z: p2:z, r: topCol:r, g: topCol:g, b: topCol:b, a: topCol:a
		);
		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 3 * stride, stride: stride,
			x: p3:x, y: p3:y, z: p3:z, r: topCol:r, g: topCol:g, b: topCol:b, a: topCol:a
		);

		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 4 * stride, stride: stride,
			x: p0:x, y: p0:y, z: p0:z, r: botCol:r, g: botCol:g, b: botCol:b, a: botCol:a
		);
		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 5 * stride, stride: stride,
			x: p1:x, y: p1:y, z: p1:z, r: botCol:r, g: botCol:g, b: botCol:b, a: botCol:a
		);
		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 6 * stride, stride: stride,
			x: p2:x, y: p2:y, z: p2:z, r: botCol:r, g: botCol:g, b: botCol:b, a: botCol:a
		);
		MeshBuffer:writeVertStride(
			dstAddr: dstVert, byteOff: vOff + 7 * stride, stride: stride,
			x: p3:x, y: p3:y, z: p3:z, r: botCol:r, g: botCol:g, b: botCol:b, a: botCol:a
		);

		MeshBuffer:writeQuadIndices(dstIdx: dstIdx, iOff: iOff, a: baseVert, b: baseVert + 1, c: baseVert + 2, d: baseVert + 3);
		MeshBuffer:writeQuadIndices(dstIdx: dstIdx, iOff: iOff + 12, a: baseVert + 4, b: baseVert + 7, c: baseVert + 6, d: baseVert + 5);
	}

	local Function is writeBoxFaceTo(
		Int is dstVert, Int is dstIdx, Int is baseVert, Int is iOff,
		Vec3 is p0, Vec3 is p1, Vec3 is p2, Vec3 is p3,
		Color3 is col, Int is stride: 24, Float is specularity: 0.0
	){
		local Color3 is sc: shadeFaceSpecular(col: col, p0: p0, p1: p1, p2: p2, specularity: specularity);
		local Int is vOff: baseVert * stride;
		MeshBuffer:writeVertStride(dstAddr: dstVert, byteOff: vOff + 0 * stride, stride: stride, x: p0:x, y: p0:y, z: p0:z, r: sc:r, g: sc:g, b: sc:b, a: sc:a);
		MeshBuffer:writeVertStride(dstAddr: dstVert, byteOff: vOff + 1 * stride, stride: stride, x: p1:x, y: p1:y, z: p1:z, r: sc:r, g: sc:g, b: sc:b, a: sc:a);
		MeshBuffer:writeVertStride(dstAddr: dstVert, byteOff: vOff + 2 * stride, stride: stride, x: p2:x, y: p2:y, z: p2:z, r: sc:r, g: sc:g, b: sc:b, a: sc:a);
		MeshBuffer:writeVertStride(dstAddr: dstVert, byteOff: vOff + 3 * stride, stride: stride, x: p3:x, y: p3:y, z: p3:z, r: sc:r, g: sc:g, b: sc:b, a: sc:a);
		MeshBuffer:writeQuadIndices(dstIdx: dstIdx, iOff: iOff, a: baseVert, b: baseVert + 1, c: baseVert + 2, d: baseVert + 3);
	}

	local held Function of Int is countMaskFaces(Int is mask){
		local Int is count: 0;
		times 6 { (Int is b)
			if { (mask & (1 << b)) != 0 } then { count: count + 1; }
		}
		return count;
	}

	local Function of Int is writeBoxTo(Int is dstVert, Int is dstIdx, Box3 is bx, Int is baseVert, Int is iOff, Int is mask, Int is stride: 24){
		local Float is x0: bx:min:x;
		local Float is y0: bx:min:y;
		local Float is z0: bx:min:z;
		local Float is x1: bx:max:x;
		local Float is y1: bx:max:y;
		local Float is z1: bx:max:z;
		local Color3 is base: bx:color;
		if { bx:selected } then {
			base: Color3(
				r: Math:lerp(a: base:r, b: 0.90, t: 0.18),
				g: Math:lerp(a: base:g, b: 0.94, t: 0.18),
				b: Math:lerp(a: base:b, b: 1.00, t: 0.18),
				a: base:a
			);
		}
		local Int is written: 0;
		# bit 4: +Z
		if { (mask & 16) != 0 } then {
			writeBoxFaceTo(
				dstVert: dstVert, dstIdx: dstIdx, baseVert: baseVert + written * 4, iOff: iOff + written * 12,
				p0: Vec3(x: x0, y: y0, z: z1), p1: Vec3(x: x1, y: y0, z: z1),
				p2: Vec3(x: x1, y: y1, z: z1), p3: Vec3(x: x0, y: y1, z: z1),
				col: base:scale(s: 0.92), stride: stride, specularity: bx:specularity
			);
			written: written + 1;
		}
		# bit 5: -Z
		if { (mask & 32) != 0 } then {
			writeBoxFaceTo(
				dstVert: dstVert, dstIdx: dstIdx, baseVert: baseVert + written * 4, iOff: iOff + written * 12,
				p0: Vec3(x: x1, y: y0, z: z0), p1: Vec3(x: x0, y: y0, z: z0),
				p2: Vec3(x: x0, y: y1, z: z0), p3: Vec3(x: x1, y: y1, z: z0),
				col: base:scale(s: 0.82), stride: stride, specularity: bx:specularity
			);
			written: written + 1;
		}
		# bit 1: -X
		if { (mask & 2) != 0 } then {
			writeBoxFaceTo(
				dstVert: dstVert, dstIdx: dstIdx, baseVert: baseVert + written * 4, iOff: iOff + written * 12,
				p0: Vec3(x: x0, y: y0, z: z0), p1: Vec3(x: x0, y: y0, z: z1),
				p2: Vec3(x: x0, y: y1, z: z1), p3: Vec3(x: x0, y: y1, z: z0),
				col: base:scale(s: 0.86), stride: stride, specularity: bx:specularity
			);
			written: written + 1;
		}
		# bit 0: +X
		if { (mask & 1) != 0 } then {
			writeBoxFaceTo(
				dstVert: dstVert, dstIdx: dstIdx, baseVert: baseVert + written * 4, iOff: iOff + written * 12,
				p0: Vec3(x: x1, y: y0, z: z1), p1: Vec3(x: x1, y: y0, z: z0),
				p2: Vec3(x: x1, y: y1, z: z0), p3: Vec3(x: x1, y: y1, z: z1),
				col: base:scale(s: 0.96), stride: stride, specularity: bx:specularity
			);
			written: written + 1;
		}
		# bit 2: +Y
		if { (mask & 4) != 0 } then {
			writeBoxFaceTo(
				dstVert: dstVert, dstIdx: dstIdx, baseVert: baseVert + written * 4, iOff: iOff + written * 12,
				p0: Vec3(x: x0, y: y1, z: z1), p1: Vec3(x: x1, y: y1, z: z1),
				p2: Vec3(x: x1, y: y1, z: z0), p3: Vec3(x: x0, y: y1, z: z0),
				col: base, stride: stride, specularity: bx:specularity
			);
			written: written + 1;
		}
		# bit 3: -Y
		if { (mask & 8) != 0 } then {
			writeBoxFaceTo(
				dstVert: dstVert, dstIdx: dstIdx, baseVert: baseVert + written * 4, iOff: iOff + written * 12,
				p0: Vec3(x: x0, y: y0, z: z0), p1: Vec3(x: x1, y: y0, z: z0),
				p2: Vec3(x: x1, y: y0, z: z1), p3: Vec3(x: x0, y: y0, z: z1),
				col: base:scale(s: 0.72), stride: stride, specularity: bx:specularity
			);
			written: written + 1;
		}
		return written;
	}

	local held Function of Int is wedgeVertCount(Int is mask){
		local Int is v: 0;
		if { (mask & 4) != 0 } then { v: v + 4; }
		if { (mask & 8) != 0 } then { v: v + 4; }
		if { (mask & 16) != 0 } then { v: v + 4; }
		if { (mask & 1) != 0 } then { v: v + 3; }
		if { (mask & 2) != 0 } then { v: v + 3; }
		return v;
	}

	local held Function of Int is wedgeIdxCount(Int is mask){
		local Int is idx: 0;
		if { (mask & 4) != 0 } then { idx: idx + 6; }
		if { (mask & 8) != 0 } then { idx: idx + 6; }
		if { (mask & 16) != 0 } then { idx: idx + 6; }
		if { (mask & 1) != 0 } then { idx: idx + 3; }
		if { (mask & 2) != 0 } then { idx: idx + 3; }
		return idx;
	}

	local held Function is storeIdx16(Int is dstIdx, Int is byteOff, Int is v){
		Mem:storeByte(ptr: dstIdx, byteOffset: byteOff, val: v & 0xFF);
		Mem:storeByte(ptr: dstIdx, byteOffset: byteOff + 1, val: (v >> 8) & 0xFF);
	}

	local Function is writeTriFaceTo(
		Int is dstVert, Int is dstIdx, Int is baseVert, Int is iOff,
		Vec3 is p0, Vec3 is p1, Vec3 is p2, Color3 is col, Int is stride: 24, Float is specularity: 0.0
	){
		local Color3 is sc: shadeFaceSpecular(col: col, p0: p0, p1: p1, p2: p2, specularity: specularity);
		local Int is vOff: baseVert * stride;
		MeshBuffer:writeVertStride(dstAddr: dstVert, byteOff: vOff + 0 * stride, stride: stride, x: p0:x, y: p0:y, z: p0:z, r: sc:r, g: sc:g, b: sc:b, a: sc:a);
		MeshBuffer:writeVertStride(dstAddr: dstVert, byteOff: vOff + 1 * stride, stride: stride, x: p1:x, y: p1:y, z: p1:z, r: sc:r, g: sc:g, b: sc:b, a: sc:a);
		MeshBuffer:writeVertStride(dstAddr: dstVert, byteOff: vOff + 2 * stride, stride: stride, x: p2:x, y: p2:y, z: p2:z, r: sc:r, g: sc:g, b: sc:b, a: sc:a);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 0, v: baseVert);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 2, v: baseVert + 1);
		MeshBuffer:storeIdx16(dstIdx: dstIdx, byteOff: iOff + 4, v: baseVert + 2);
	}

	local Function is writeWedgeTo(Int is dstVert, Int is dstIdx, Wedge3 is wg, Int is baseVert, Int is iOff, Int is mask, Int is stride: 24){
		local Color3 is base: wg:color;
		if { wg:selected } then {
			base: Color3(
				r: Math:lerp(a: base:r, b: 0.90, t: 0.18),
				g: Math:lerp(a: base:g, b: 0.94, t: 0.18),
				b: Math:lerp(a: base:b, b: 1.00, t: 0.18),
				a: base:a
			);
		}
		local Vec3 is p000: wg:cornerPoint(u: 0.0, v: 0.0, w: 0.0);
		local Vec3 is p100: wg:cornerPoint(u: 1.0, v: 0.0, w: 0.0);
		local Vec3 is p101: wg:cornerPoint(u: 1.0, v: 0.0, w: 1.0);
		local Vec3 is p001: wg:cornerPoint(u: 0.0, v: 0.0, w: 1.0);
		local Vec3 is p010: wg:cornerPoint(u: 0.0, v: 1.0, w: 0.0);
		local Vec3 is p110: wg:cornerPoint(u: 1.0, v: 1.0, w: 0.0);
		local Float is sp: wg:specularity;

		local Int is cv: baseVert;
		local Int is ci: iOff;
		local Boolean is legFlip: wg:usesLegacyFlip();
		# bit 2: bottom (v=0)
		if { (mask & 4) != 0 } then {
			if { !legFlip } then {
				writeBoxFaceTo(
					dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci,
					p0: p000, p1: p100, p2: p101, p3: p001, col: base:scale(s: 0.72), stride: stride, specularity: sp
				);
			} else {
				writeBoxFaceTo(
					dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci,
					p0: p000, p1: p001, p2: p101, p3: p100, col: base, stride: stride, specularity: sp
				);
			}
			cv: cv + 4; ci: ci + 12;
		}
		# bit 3: back (w=0)
		if { (mask & 8) != 0 } then {
			if { !legFlip } then {
				writeBoxFaceTo(
					dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci,
					p0: p100, p1: p000, p2: p010, p3: p110, col: base:scale(s: 0.84), stride: stride, specularity: sp
				);
			} else {
				writeBoxFaceTo(
					dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci,
					p0: p000, p1: p100, p2: p110, p3: p010, col: base:scale(s: 0.84), stride: stride, specularity: sp
				);
			}
			cv: cv + 4; ci: ci + 12;
		}
		# bit 4: slope
		if { (mask & 16) != 0 } then {
			if { !legFlip } then {
				writeBoxFaceTo(
					dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci,
					p0: p010, p1: p001, p2: p101, p3: p110, col: base, stride: stride, specularity: sp
				);
			} else {
				writeBoxFaceTo(
					dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci,
					p0: p010, p1: p110, p2: p101, p3: p001, col: base:scale(s: 0.78), stride: stride, specularity: sp
				);
			}
			cv: cv + 4; ci: ci + 12;
		}
		# bit 0: left triangle cap (u=0)
		if { (mask & 1) != 0 } then {
			local Color3 is cL: base:scale(s: 0.88);
			if { !legFlip } then {
				writeTriFaceTo(dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci, p0: p000, p1: p001, p2: p010, col: cL, stride: stride, specularity: sp);
			} else {
				writeTriFaceTo(dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci, p0: p000, p1: p010, p2: p001, col: cL, stride: stride, specularity: sp);
			}
			cv: cv + 3; ci: ci + 6;
		}
		# bit 1: right triangle cap (u=1)
		if { (mask & 2) != 0 } then {
			local Color3 is cR: base:scale(s: 0.94);
			if { !legFlip } then {
				writeTriFaceTo(dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci, p0: p100, p1: p110, p2: p101, col: cR, stride: stride, specularity: sp);
			} else {
				writeTriFaceTo(dstVert: dstVert, dstIdx: dstIdx, baseVert: cv, iOff: ci, p0: p100, p1: p101, p2: p110, col: cR, stride: stride, specularity: sp);
			}
		}
	}

	## Packs the sky dome (optional) and all opaque/translucent [Plane3]/[Box3]/[Wedge3] geometry in [topo].
	Function of Boolean is packTriangles(
		SceneTopology is topo,
		Boolean is includeSkyDome: true,
		Float is skyRadius: 420.0,
		Int is skyStacks: 16,
		Int is skySlices: 24,
		Boolean is enableOpacity: false,
		Boolean is enableSpecular: false,
		Vec3 is eyePos: (x: 0.0, y: 15.0, z: 90.0),
		Vec3 is sunDir: (x: 0.45, y: 0.80, z: 0.39)
	){
		if { includeSkyDome && (skyStacks <= 0 || skySlices <= 0) } then { return false; }
		curEnableSpec: enableSpecular;
		curEyePos: eyePos;
		curSunDir: sunDir:normalize();
		local Int is domeVerts: if({ includeSkyDome }, { (skyStacks + 1) * (skySlices + 1) }, { 0 });
		local Int is domeIdxs: if({ includeSkyDome }, { skyStacks * skySlices * 6 }, { 0 });
		local Int is planeCount: topo:planes:length();
		local Int is boxCount: topo:boxes:length();
		local Int is wedgeCount: topo:wedges:length();
		local Int is opVerts: domeVerts;
		local Int is opIdxs: domeIdxs;
		local Int is trVerts: 0;
		local Int is trIdxs: 0;
		times planeCount { (Int is i)
			if { enableOpacity && topo:planes:get(index: i):color:a < 0.99 } then {
				trVerts: trVerts + 8; trIdxs: trIdxs + 12;
			} else {
				opVerts: opVerts + 8; opIdxs: opIdxs + 12;
			}
		}
		times boxCount { (Int is i)
			local Box3 is bx: topo:boxes:get(index: i);
			local Int is bf: MeshBuffer:countMaskFaces(mask: bx:faceMask);
			if { enableOpacity && bx:color:a < 0.99 } then {
				trVerts: trVerts + bf * 4; trIdxs: trIdxs + bf * 6;
			} else {
				opVerts: opVerts + bf * 4; opIdxs: opIdxs + bf * 6;
			}
		}
		times wedgeCount { (Int is i)
			local Wedge3 is wg: topo:wedges:get(index: i);
			local Int is wv: MeshBuffer:wedgeVertCount(mask: wg:faceMask);
			local Int is wi: MeshBuffer:wedgeIdxCount(mask: wg:faceMask);
			if { enableOpacity && wg:color:a < 0.99 } then {
				trVerts: trVerts + wv; trIdxs: trIdxs + wi;
			} else {
				opVerts: opVerts + wv; opIdxs: opIdxs + wi;
			}
		}
		if { opVerts > 65536 || trVerts > 65536 } then { return false; }
		if { opVerts > 0 && opIdxs > 0 } then {
			if { !ensureTriCapacity(needVBytes: opVerts * 24, needIBytes: opIdxs * 2) } then { return false; }
		}
		if { trVerts > 0 && trIdxs > 0 } then {
			if { !ensureTransCapacity(needVBytes: trVerts * 28, needIBytes: trIdxs * 2) } then { return false; }
		}
		if { includeSkyDome && opVerts > 0 } then {
			writeSkyDome(sky: topo:skyColor, hor: topo:horizonColor, radius: skyRadius, stacks: skyStacks, slices: skySlices);
		}
		local Int is curV: domeVerts;
		local Int is curI: domeIdxs * 2;
		local Int is curTV: 0;
		local Int is curTI: 0;
		times planeCount { (Int is i)
			local Plane3 is pl: topo:planes:get(index: i);
			if { enableOpacity && pl:color:a < 0.99 } then {
				writePlaneTo(dstVert: transVertAddr, dstIdx: transIdxAddr, pl: pl, baseVert: curTV, iOff: curTI, stride: 28);
				curTV: curTV + 8; curTI: curTI + 24;
			} else {
				writePlaneTo(dstVert: vertAddr, dstIdx: idxAddr, pl: pl, baseVert: curV, iOff: curI, stride: 24);
				curV: curV + 8; curI: curI + 24;
			}
		}
		times boxCount { (Int is i)
			local Box3 is bx: topo:boxes:get(index: i);
			if { enableOpacity && bx:color:a < 0.99 } then {
				local Int is tw: writeBoxTo(dstVert: transVertAddr, dstIdx: transIdxAddr, bx: bx, baseVert: curTV, iOff: curTI, mask: bx:faceMask, stride: 28);
				curTV: curTV + tw * 4; curTI: curTI + tw * 12;
			} else {
				local Int is ow: writeBoxTo(dstVert: vertAddr, dstIdx: idxAddr, bx: bx, baseVert: curV, iOff: curI, mask: bx:faceMask, stride: 24);
				curV: curV + ow * 4; curI: curI + ow * 12;
			}
		}
		times wedgeCount { (Int is i)
			local Wedge3 is wg: topo:wedges:get(index: i);
			local Int is wv2: MeshBuffer:wedgeVertCount(mask: wg:faceMask);
			local Int is wi2: MeshBuffer:wedgeIdxCount(mask: wg:faceMask) * 2;
			if { enableOpacity && wg:color:a < 0.99 } then {
				writeWedgeTo(dstVert: transVertAddr, dstIdx: transIdxAddr, wg: wg, baseVert: curTV, iOff: curTI, mask: wg:faceMask, stride: 28);
				curTV: curTV + wv2; curTI: curTI + wi2;
			} else {
				writeWedgeTo(dstVert: vertAddr, dstIdx: idxAddr, wg: wg, baseVert: curV, iOff: curI, mask: wg:faceMask, stride: 24);
				curV: curV + wv2; curI: curI + wi2;
			}
		}
		vertBytes: opVerts * 24;
		idxBytes: opIdxs * 2;
		idxCount: opIdxs;
		transVertBytes: trVerts * 28;
		transIdxBytes: trIdxs * 2;
		transIdxCount: trIdxs;
		return true;
	}

	## Packs only selected [Plane3]/[Box3]/[Wedge3] primitives in [topo] into [selVertAddr]/[selIdxAddr] for GPU silhouette masking.
	Function of Boolean is packSelectedTriangles(SceneTopology is topo){
		local Int is selPlanes: 0;
		local Int is pCount: topo:planes:length();
		times pCount { (Int is i)
			if { topo:planes:get(index: i):selected } then { selPlanes: selPlanes + 1; }
		}
		local Int is selBoxes: 0;
		local Int is bCount: topo:boxes:length();
		times bCount { (Int is i)
			if { topo:boxes:get(index: i):selected } then { selBoxes: selBoxes + 1; }
		}
		local Int is selWedges: 0;
		local Int is wCount: topo:wedges:length();
		times wCount { (Int is i)
			if { topo:wedges:get(index: i):selected } then { selWedges: selWedges + 1; }
		}
		local Int is totalVerts: selPlanes * 8 + selBoxes * 24 + selWedges * 18;
		local Int is totalIdxs: selPlanes * 12 + selBoxes * 36 + selWedges * 24;
		if { totalVerts == 0 || totalIdxs == 0 } then {
			selVertBytes: 0;
			selIdxBytes: 0;
			selIdxCount: 0;
			return true;
		}
		if { totalVerts > 65536 } then { return false; }
		local Int is needVBytes: totalVerts * 24;
		local Int is needIBytes: totalIdxs * 2;
		if { !ensureSelCapacity(needVBytes: needVBytes, needIBytes: needIBytes) } then { return false; }
		local Int is curVert: 0;
		local Int is curIdxByte: 0;
		times pCount { (Int is i)
			local Plane3 is pl: topo:planes:get(index: i);
			if { pl:selected } then {
				writePlaneTo(dstVert: selVertAddr, dstIdx: selIdxAddr, pl: pl, baseVert: curVert, iOff: curIdxByte);
				curVert: curVert + 8;
				curIdxByte: curIdxByte + 24;
			}
		}
		times bCount { (Int is i)
			local Box3 is bx: topo:boxes:get(index: i);
			if { bx:selected } then {
				local Int is written: writeBoxTo(
					dstVert: selVertAddr, dstIdx: selIdxAddr, bx: bx, baseVert: curVert, iOff: curIdxByte, mask: 63
				);
				curVert: curVert + written * 4;
				curIdxByte: curIdxByte + written * 12;
			}
		}
		times wCount { (Int is i)
			local Wedge3 is wg: topo:wedges:get(index: i);
			if { wg:selected } then {
				writeWedgeTo(dstVert: selVertAddr, dstIdx: selIdxAddr, wg: wg, baseVert: curVert, iOff: curIdxByte, mask: 31);
				curVert: curVert + 18;
				curIdxByte: curIdxByte + 48;
			}
		}
		selVertBytes: needVBytes;
		selIdxBytes: needIBytes;
		selIdxCount: totalIdxs;
		return true;
	}

	## Packs all [LineSeg3] entries in [topo] into a 24-byte/vertex GPU line-list buffer.
	Function of Boolean is packLines(SceneTopology is topo){
		local Int is segCount: topo:lines:length();
		if { segCount == 0 } then {
			lineVertBytes: 0;
			lineVertCount: 0;
			return true;
		}
		local Int is vCount: segCount * 2;
		local Int is needBytes: vCount * 24;
		if { !ensureLineCapacity(needBytes: needBytes) } then { return false; }
		local Int is off: 0;
		times segCount { (Int is i)
			local LineSeg3 is seg: topo:lines:get(index: i);
			MeshBuffer:writeVert(
				dstAddr: lineVertAddr, byteOff: off,
				x: seg:a:x, y: seg:a:y, z: seg:a:z,
				r: seg:color:r, g: seg:color:g, b: seg:color:b
			);
			MeshBuffer:writeVert(
				dstAddr: lineVertAddr, byteOff: off + 24,
				x: seg:b:x, y: seg:b:y, z: seg:b:z,
				r: seg:color:r, g: seg:color:g, b: seg:color:b
			);
			off: off + 48;
		}
		lineVertBytes: needBytes;
		lineVertCount: vCount;
		return true;
	}

	## Packs both triangles and line-list buffers from [topo].
	Function of Boolean is packAll(
		SceneTopology is topo,
		Boolean is includeSkyDome: true,
		Float is skyRadius: 420.0,
		Int is skyStacks: 16,
		Int is skySlices: 24
	){
		local Boolean is okTri: packTriangles(
			topo: topo, includeSkyDome: includeSkyDome,
			skyRadius: skyRadius, skyStacks: skyStacks, skySlices: skySlices
		);
		local Boolean is okLines: packLines(topo: topo);
		return okTri && okLines;
	}

	## Releases all native vertex and index buffers.
	Function is dispose(){
		if { vertAddr != 0 } then { Mem:free(ptr: vertAddr); vertAddr: 0; vertBytes: 0; vertCap: 0; }
		if { idxAddr != 0 } then { Mem:free(ptr: idxAddr); idxAddr: 0; idxBytes: 0; idxCount: 0; idxCap: 0; }
		if { lineVertAddr != 0 } then { Mem:free(ptr: lineVertAddr); lineVertAddr: 0; lineVertBytes: 0; lineVertCount: 0; lineCap: 0; }
		if { selVertAddr != 0 } then { Mem:free(ptr: selVertAddr); selVertAddr: 0; selVertBytes: 0; selVertCap: 0; }
		if { selIdxAddr != 0 } then { Mem:free(ptr: selIdxAddr); selIdxAddr: 0; selIdxBytes: 0; selIdxCount: 0; selIdxCap: 0; }
		if { transVertAddr != 0 } then { Mem:free(ptr: transVertAddr); transVertAddr: 0; transVertBytes: 0; transVertCap: 0; }
		if { transIdxAddr != 0 } then { Mem:free(ptr: transIdxAddr); transIdxAddr: 0; transIdxBytes: 0; transIdxCount: 0; transIdxCap: 0; }
	}

	## Destroys native buffers owned by this mesh buffer.
	Function is destroy(){
		dispose();
	}
}
