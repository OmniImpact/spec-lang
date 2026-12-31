#! Package base:mold:topo
#! Generic 3D scene topology container shared by Vulkan mesh packing and [base:mold:prism] ray tracing.

## Holds sky/horizon environment colors, solid primitives ([Plane3], [Box3]), and 3D [LineSeg3] overlays.
Class is SceneTopology{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'topo', [Box3, Color3, Light3, LineSeg3, Plane3, Vec3, Wedge3]],
		['base', 'struct', Array],
		['base', 'sys', as Mem()]
	];

	Color3 is skyColor: (r: 0.23, g: 0.49, b: 0.85);
	Color3 is horizonColor: (r: 0.65, g: 0.85, b: 0.99);
	Color3 is ambientColor: (r: 1.0, g: 1.0, b: 1.0);
	Float is ambientIntensity: 0.45;
	Array of Light3 is lights: Array([Light3()]);
	Array of Plane3 is planes: Array();
	Array of Box3 is boxes: Array();
	Array of Wedge3 is wedges: Array();
	Array of LineSeg3 is lines: Array();
	Int is boxSoaAddr: 0;
	Int is boxSoaGroups: 0;
	Int is simdScratchAddr: 0;

	## Updates the environment sky and horizon colors.
	Function is setSky(Color3 is sky, Color3 is horizon){
		skyColor: sky;
		horizonColor: horizon;
	}

	## Updates scene ambient lighting color and intensity (`0.0..1.0`).
	Function is setAmbient(Color3 is color, Float is intensity){
		ambientColor: color;
		ambientIntensity: intensity;
	}

	## Clears all environmental light sources.
	Function is clearLights(){
		lights:clear();
	}

	## Appends a directional or point [light] to the scene.
	Function is addLight(Light3 is light){
		lights:add(item: light);
	}

	## Appends a [Plane3] primitive to the scene.
	Function is addPlane(Plane3 is plane){
		planes:add(item: plane);
	}

	## Appends a [Box3] primitive to the scene.
	Function is addBox(Box3 is box){
		boxes:add(item: box);
	}

	## Appends a [Wedge3] primitive to the scene.
	Function is addWedge(Wedge3 is wedge){
		wedges:add(item: wedge);
	}

	## Appends a 3D line segment to the scene's line list.
	Function is addLine(LineSeg3 is seg){
		lines:add(item: seg);
	}

	## Appends a 3D line segment from [a] to [b] with [color].
	Function is addLinePts(Vec3 is a, Vec3 is b, Color3 is color){
		lines:add(item: LineSeg3(a: a, b: b, color: color));
	}

	## Appends a 3D world-space coordinate grid with minor/major spacing and colored X/Y/Z axes.
	Function is addGrid3D(
		Int is extent,
		Float is step: 1.0,
		Int is majorEvery: 10,
		Color3 is minorColor: (r: 0.50, g: 0.56, b: 0.65),
		Color3 is majorColor: (r: 0.78, g: 0.83, b: 0.90),
		Color3 is vertColor: (r: 0.56, g: 0.62, b: 0.70),
		Color3 is axisXColor: (r: 0.88, g: 0.32, b: 0.32),
		Color3 is axisYColor: (r: 0.31, g: 0.75, b: 0.42),
		Color3 is axisZColor: (r: 0.27, g: 0.53, b: 1.00)
	){
		if { extent <= 0 || step <= 0.0 } then { return; }
		local Int is major: if({ majorEvery > 0 }, { majorEvery }, { 10 });
		local Float is maxCoord: (extent as Float) * step;
		local Int is count: extent * 2 + 1;
		times count { (Int is i)
			local Int is rel: i - extent;
			if { rel != 0 } then {
				local Float is off: (rel as Float) * step;
				local Boolean is isMajor: rel % major == 0;
				local Color3 is col: if({ isMajor }, { majorColor }, { minorColor });
				addLinePts(a: Vec3(x: -maxCoord, y: 0.0, z: off), b: Vec3(x: maxCoord, y: 0.0, z: off), color: col);
				addLinePts(a: Vec3(x: off, y: 0.0, z: -maxCoord), b: Vec3(x: off, y: 0.0, z: maxCoord), color: col);
				if { isMajor } then {
					addLinePts(a: Vec3(x: off, y: -maxCoord, z: 0.0), b: Vec3(x: off, y: maxCoord, z: 0.0), color: vertColor);
					addLinePts(a: Vec3(x: -maxCoord, y: off, z: 0.0), b: Vec3(x: maxCoord, y: off, z: 0.0), color: vertColor);
					addLinePts(a: Vec3(x: 0.0, y: -maxCoord, z: off), b: Vec3(x: 0.0, y: maxCoord, z: off), color: vertColor);
					addLinePts(a: Vec3(x: 0.0, y: off, z: -maxCoord), b: Vec3(x: 0.0, y: off, z: maxCoord), color: vertColor);
				}
			}
		}
		addLinePts(a: Vec3(x: -maxCoord, y: 0.0, z: 0.0), b: Vec3(x: maxCoord, y: 0.0, z: 0.0), color: axisXColor);
		addLinePts(a: Vec3(x: 0.0, y: -maxCoord, z: 0.0), b: Vec3(x: 0.0, y: maxCoord, z: 0.0), color: axisYColor);
		addLinePts(a: Vec3(x: 0.0, y: 0.0, z: -maxCoord), b: Vec3(x: 0.0, y: 0.0, z: maxCoord), color: axisZColor);
	}

	## Appends a full 3D cubic voxel-boundary lattice (`X`, `Y`, `Z` edges) centered at ([centerX], [centerY], [centerZ])
	## with half-radius [radius] voxels, highlighting lines every [majorEvery] voxels and world origin axes.
	Function is addVolumeGrid3D(
		Int is centerX,
		Int is centerY,
		Int is centerZ,
		Int is radius: 14,
		Float is step: 1.0,
		Int is majorEvery: 10
	){
		if { radius <= 0 || step <= 0.0 } then { return; }
		local Int is r: if({ radius > 12 }, { 12 }, { radius });
		local Int is major: if({ majorEvery > 0 }, { majorEvery }, { 10 });
		local Color3 is minorCol: (r: 0.28, g: 0.31, b: 0.36);
		local Color3 is sheetCol: (r: 0.56, g: 0.60, b: 0.68);
		local Color3 is majorCol: (r: 0.94, g: 0.97, b: 1.00);
		local Color3 is axisXCol: (r: 0.95, g: 0.34, b: 0.34);
		local Color3 is axisYCol: (r: 0.34, g: 0.90, b: 0.44);
		local Color3 is axisZCol: (r: 0.38, g: 0.64, b: 0.98);
		local Float is xMin: ((centerX - r) as Float) * step;
		local Float is xMax: ((centerX + r) as Float) * step;
		local Float is yMin: ((centerY - r) as Float) * step;
		local Float is yMax: ((centerY + r) as Float) * step;
		local Float is zMin: ((centerZ - r) as Float) * step;
		local Float is zMax: ((centerZ + r) as Float) * step;
		local Int is span: r * 2 + 1;
		times span { (Int is a)
			local Int is da: a - r;
			times span { (Int is b)
				local Int is db: b - r;
				# X-parallel line at (y = centerY + da, z = centerZ + db)
				local Int is yi: centerY + da;
				local Int is zi: centerZ + db;
				local Float is yf: (yi as Float) * step;
				local Float is zf: (zi as Float) * step;
				local Boolean is ym: (yi % major) == 0;
				local Boolean is zm: (zi % major) == 0;
				local Color3 is xCol: if({ yi == 0 && zi == 0 }, { axisXCol }, {
					if({ ym && zm }, { majorCol }, { if({ ym || zm }, { sheetCol }, { minorCol }) })
				});
				addLinePts(a: Vec3(x: xMin, y: yf, z: zf), b: Vec3(x: xMax, y: yf, z: zf), color: xCol);

				# Y-parallel line at (x = centerX + da, z = centerZ + db)
				local Int is xi: centerX + da;
				local Float is xf: (xi as Float) * step;
				local Boolean is xm: (xi % major) == 0;
				local Color3 is yCol: if({ xi == 0 && zi == 0 }, { axisYCol }, {
					if({ xm && zm }, { majorCol }, { if({ xm || zm }, { sheetCol }, { minorCol }) })
				});
				addLinePts(a: Vec3(x: xf, y: yMin, z: zf), b: Vec3(x: xf, y: yMax, z: zf), color: yCol);

				# Z-parallel line at (x = centerX + da, y = centerY + db)
				local Int is y2i: centerY + db;
				local Float is y2f: (y2i as Float) * step;
				local Boolean is y2m: (y2i % major) == 0;
				local Color3 is zCol: if({ xi == 0 && y2i == 0 }, { axisZCol }, {
					if({ xm && y2m }, { majorCol }, { if({ xm || y2m }, { sheetCol }, { minorCol }) })
				});
				addLinePts(a: Vec3(x: xf, y: y2f, z: zMin), b: Vec3(x: xf, y: y2f, z: zMax), color: zCol);
			}
		}
	}

	## Appends GPU line-list outline edges in [accentColor] for all selected [Plane3] and [Box3] primitives.
	Function is addSelectionOutlines(Color3 is accentColor){
		local Int is pCount: planes:length();
		times pCount { (Int is i)
			local Plane3 is pl: planes:get(index: i);
			if { pl:selected } then {
				local Vec3 is n: pl:normal:normalize();
				if { n:lengthSq() < 0.0001 } then { n: Vec3(x: 0.0, y: 1.0, z: 0.0); }
				local Vec3 is upRef: if({ Math:abs(value: n:y) < 0.9 }, { Vec3(x: 0.0, y: 1.0, z: 0.0) }, { Vec3(x: 0.0, y: 0.0, z: 1.0) });
				local Vec3 is uAxis: upRef:cross(other: n):normalize():scale(s: pl:halfExtent);
				local Vec3 is vAxis: n:cross(other: uAxis):normalize():scale(s: pl:halfExtent);
				local Vec3 is lift: n:scale(s: 0.08);
				local Vec3 is p0: pl:origin:sub(other: uAxis):sub(other: vAxis):add(other: lift);
				local Vec3 is p1: pl:origin:add(other: uAxis):sub(other: vAxis):add(other: lift);
				local Vec3 is p2: pl:origin:add(other: uAxis):add(other: vAxis):add(other: lift);
				local Vec3 is p3: pl:origin:sub(other: uAxis):add(other: vAxis):add(other: lift);
				addLinePts(a: p0, b: p1, color: accentColor);
				addLinePts(a: p1, b: p2, color: accentColor);
				addLinePts(a: p2, b: p3, color: accentColor);
				addLinePts(a: p3, b: p0, color: accentColor);
			}
		}
		local Int is bCount: boxes:length();
		times bCount { (Int is i)
			local Box3 is bx: boxes:get(index: i);
			if { bx:selected } then {
				local Float is pad: 0.02;
				local Float is x0: bx:min:x - pad;
				local Float is y0: bx:min:y - pad;
				local Float is z0: bx:min:z - pad;
				local Float is x1: bx:max:x + pad;
				local Float is y1: bx:max:y + pad;
				local Float is z1: bx:max:z + pad;
				local Vec3 is c000: (x: x0, y: y0, z: z0);
				local Vec3 is c100: (x: x1, y: y0, z: z0);
				local Vec3 is c110: (x: x1, y: y1, z: z0);
				local Vec3 is c010: (x: x0, y: y1, z: z0);
				local Vec3 is c001: (x: x0, y: y0, z: z1);
				local Vec3 is c101: (x: x1, y: y0, z: z1);
				local Vec3 is c111: (x: x1, y: y1, z: z1);
				local Vec3 is c011: (x: x0, y: y1, z: z1);
				addLinePts(a: c000, b: c100, color: accentColor);
				addLinePts(a: c100, b: c110, color: accentColor);
				addLinePts(a: c110, b: c010, color: accentColor);
				addLinePts(a: c010, b: c000, color: accentColor);
				addLinePts(a: c001, b: c101, color: accentColor);
				addLinePts(a: c101, b: c111, color: accentColor);
				addLinePts(a: c111, b: c011, color: accentColor);
				addLinePts(a: c011, b: c001, color: accentColor);
				addLinePts(a: c000, b: c001, color: accentColor);
				addLinePts(a: c100, b: c101, color: accentColor);
				addLinePts(a: c110, b: c111, color: accentColor);
				addLinePts(a: c010, b: c011, color: accentColor);
			}
		}
	}

	## Packs all [boxes] into 4-wide SoA `Float` (`f64`) AABB slabs (192 bytes per 4 boxes) and allocates
	## a reusable 288-byte SIMD scratch buffer for fast 4-box ray slab culling. Call [dispose] when done.
	Function is prepareSimdBounds(){
		if { boxSoaAddr != 0 } then { Mem:free(ptr: boxSoaAddr); boxSoaAddr: 0; boxSoaGroups: 0; }
		local Int is bCount: boxes:length();
		if { bCount < 4 } then { return; }
		local Int is groups: (bCount + 3) / 4;
		local Int is addr: Mem:alloc(bytes: groups * 192);
		if { addr == 0 } then { return; }
		if { simdScratchAddr == 0 } then {
			simdScratchAddr: Mem:alloc(bytes: 288);
			if { simdScratchAddr == 0 } then {
				Mem:free(ptr: addr);
				return;
			}
		}
		times groups { (Int is g)
			local Int is baseOff: g * 192;
			times 4 { (Int is k)
				local Int is bi: g * 4 + k;
				local Int is laneOff: k * 8;
				if { bi < bCount } then {
					local Box3 is b: boxes:get(index: bi);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 0 + laneOff, val: b:min:x);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 32 + laneOff, val: b:max:x);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 64 + laneOff, val: b:min:y);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 96 + laneOff, val: b:max:y);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 128 + laneOff, val: b:min:z);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 160 + laneOff, val: b:max:z);
				} else {
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 0 + laneOff, val: 1000000000.0);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 32 + laneOff, val: -1000000000.0);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 64 + laneOff, val: 1000000000.0);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 96 + laneOff, val: -1000000000.0);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 128 + laneOff, val: 1000000000.0);
					Mem:storeF64(ptr: addr, byteOffset: baseOff + 160 + laneOff, val: -1000000000.0);
				}
			}
		}
		boxSoaAddr: addr;
		boxSoaGroups: groups;
	}

	## Releases native SIMD SoA bounds and scratch buffers allocated by [prepareSimdBounds].
	Function is dispose(){
		if { boxSoaAddr != 0 } then {
			Mem:free(ptr: boxSoaAddr);
			boxSoaAddr: 0;
			boxSoaGroups: 0;
		}
		if { simdScratchAddr != 0 } then {
			Mem:free(ptr: simdScratchAddr);
			simdScratchAddr: 0;
		}
	}

	## Clears all solid geometry primitives ([planes], [boxes], and [wedges]) while keeping [lines].
	Function is clearGeometry(){
		planes:clear();
		boxes:clear();
		wedges:clear();
		if { boxSoaAddr != 0 } then { Mem:free(ptr: boxSoaAddr); boxSoaAddr: 0; boxSoaGroups: 0; }
	}

	## Clears all 3D line segments while keeping solid geometry.
	Function is clearLines(){
		lines:clear();
	}

	## Clears all geometry and line segments.
	Function is clear(){
		planes:clear();
		boxes:clear();
		wedges:clear();
		lines:clear();
		if { boxSoaAddr != 0 } then { Mem:free(ptr: boxSoaAddr); boxSoaAddr: 0; boxSoaGroups: 0; }
	}
}
