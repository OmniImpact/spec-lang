#! Package base:mold:topo
#! Generic 3D scene topology container shared by Vulkan mesh packing and [base:mold:prism] ray tracing.

## Holds sky/horizon environment colors, solid primitives ([Plane3], [Box3]), and 3D [LineSeg3] overlays.
Class is SceneTopology{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'topo', [Box3, Color3, Light3, LineSeg3, Plane3, Vec3, Wedge3]],
		['base', 'struct', Array]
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

	## Clears all solid geometry primitives ([planes], [boxes], and [wedges]) while keeping [lines].
	Function is clearGeometry(){
		planes:clear();
		boxes:clear();
		wedges:clear();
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
	}
}
