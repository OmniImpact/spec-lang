#! Package base:mold:topo
#! Slanted triangular-prism wedge primitive shared by Vulkan mesh packing and [base:mold:prism] ray tracing.

## Axis-aligned 3D triangular wedge (ramp) within `[min..max]`, rotated in 90-degree steps by [rotXDeg], [rotYDeg], [rotZDeg].
Form is Wedge3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'topo', [Color3, Vec3]]
	];

	Vec3 is min: ();
	Vec3 is max: (x: 1.0, y: 1.0, z: 1.0);
	Int is rotXDeg: 0;
	Int is rotYDeg: 0;
	Int is rotZDeg: 0;
	Boolean is flipY: false;
	Color3 is color: (r: 0.75, g: 0.75, b: 0.78);
	Boolean is selected: false;
	## 5-bit visible face mask: bit 0=left cap(u=0), 1=right cap(u=1), 2=bottom(v=0), 3=back(w=0), 4=slope (31 = all).
	Int is faceMask: 31;
	Float is reflection: 0.0;
	Float is refraction: 1.0;
	Float is specularity: 0.15;
	Float is density: 0.10;

	local held Function of Int is norm90(Int is deg){
		local Int is r: ((deg % 360) + 360) % 360;
		if { r == 90 || r == 180 || r == 270 } then { return r; }
		return 0;
	}

	local held Function of Vec3 is rotAxisX(Vec3 is v, Int is deg){
		local Int is r: Wedge3:norm90(deg: deg);
		if { r == 90 } then { return Vec3(x: v:x, y: -v:z, z: v:y); }
		if { r == 180 } then { return Vec3(x: v:x, y: -v:y, z: -v:z); }
		if { r == 270 } then { return Vec3(x: v:x, y: v:z, z: -v:y); }
		return v;
	}

	local held Function of Vec3 is rotAxisY(Vec3 is v, Int is deg){
		local Int is r: Wedge3:norm90(deg: deg);
		if { r == 90 } then { return Vec3(x: v:z, y: v:y, z: -v:x); }
		if { r == 180 } then { return Vec3(x: -v:x, y: v:y, z: -v:z); }
		if { r == 270 } then { return Vec3(x: -v:z, y: v:y, z: v:x); }
		return v;
	}

	local held Function of Vec3 is rotAxisZ(Vec3 is v, Int is deg){
		local Int is r: Wedge3:norm90(deg: deg);
		if { r == 90 } then { return Vec3(x: -v:y, y: v:x, z: v:z); }
		if { r == 180 } then { return Vec3(x: -v:x, y: -v:y, z: v:z); }
		if { r == 270 } then { return Vec3(x: v:y, y: -v:x, z: v:z); }
		return v;
	}

	## Returns `true` only when legacy mirrored `flipY` is active without explicit X/Z rotations.
	Function of Boolean is usesLegacyFlip(){
		return flipY && Wedge3:norm90(deg: rotXDeg) == 0 && Wedge3:norm90(deg: rotZDeg) == 0;
	}

	## Rotates a centered vector [v] from local wedge space into world space (`Rx -> Ry -> Rz`).
	Function of Vec3 is rotateVec(Vec3 is v){
		local Vec3 is cur: v;
		if { usesLegacyFlip() } then {
			cur: Vec3(x: cur:x, y: -cur:y, z: cur:z);
		} else {
			cur: Wedge3:rotAxisX(v: cur, deg: rotXDeg);
		}
		cur: Wedge3:rotAxisY(v: cur, deg: rotYDeg);
		if { !usesLegacyFlip() } then {
			cur: Wedge3:rotAxisZ(v: cur, deg: rotZDeg);
		}
		return cur;
	}

	## Rotates a centered vector [v] from world space into local wedge space (`-Rz -> -Ry -> -Rx`).
	Function of Vec3 is invRotateVec(Vec3 is v){
		local Vec3 is cur: v;
		if { !usesLegacyFlip() } then {
			cur: Wedge3:rotAxisZ(v: cur, deg: -rotZDeg);
		}
		cur: Wedge3:rotAxisY(v: cur, deg: -rotYDeg);
		if { usesLegacyFlip() } then {
			cur: Vec3(x: cur:x, y: -cur:y, z: cur:z);
		} else {
			cur: Wedge3:rotAxisX(v: cur, deg: -rotXDeg);
		}
		return cur;
	}

	## Maps unit wedge coordinates ([u], [v], [w]) in `[0, 1]` to world space applying 90-degree XYZ rotations.
	Function of Vec3 is cornerPoint(Float is u, Float is v, Float is w){
		local Vec3 is rv: rotateVec(v: Vec3(x: u - 0.5, y: v - 0.5, z: w - 0.5));
		return Vec3(
			x: Math:lerp(a: min:x, b: max:x, t: rv:x + 0.5),
			y: Math:lerp(a: min:y, b: max:y, t: rv:y + 0.5),
			z: Math:lerp(a: min:z, b: max:z, t: rv:z + 0.5)
		);
	}
}
