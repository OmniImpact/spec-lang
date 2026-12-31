#! Package base:mold:topo
#! Slanted triangular-prism wedge primitive shared by Vulkan mesh packing and [base:mold:prism] ray tracing.

## Axis-aligned 3D triangular wedge (ramp) within `[min..max]`, rotated by [rotYDeg] (`0/90/180/270`) and optional [flipY].
Form is Wedge3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'mold', 'topo', [Color3, Vec3]]
	];

	Vec3 is min: ();
	Vec3 is max: (x: 1.0, y: 1.0, z: 1.0);
	Int is rotYDeg: 0;
	Boolean is flipY: false;
	Color3 is color: (r: 0.75, g: 0.75, b: 0.78);
	Boolean is selected: false;
	## 5-bit visible face mask: bit 0=left cap(u=0), 1=right cap(u=1), 2=bottom(v=0), 3=back(w=0), 4=slope (31 = all).
	Int is faceMask: 31;
	Float is reflection: 0.0;
	Float is refraction: 1.0;
	Float is specularity: 0.15;
	Float is density: 0.10;

	## Maps unit wedge coordinates ([u], [v], [w]) in `[0, 1]` to world space applying [rotYDeg] and [flipY].
	Function of Vec3 is cornerPoint(Float is u, Float is v, Float is w){
		local Float is uu: u;
		local Float is ww: w;
		local Int is r: ((rotYDeg % 360) + 360) % 360;
		if { r == 90 } then {
			uu: w;
			ww: 1.0 - u;
		} else if { r == 180 } then {
			uu: 1.0 - u;
			ww: 1.0 - w;
		} else if { r == 270 } then {
			uu: 1.0 - w;
			ww: u;
		}
		local Float is vv: if({ flipY }, { 1.0 - v }, { v });
		return Vec3(
			x: Math:lerp(a: min:x, b: max:x, t: uu),
			y: Math:lerp(a: min:y, b: max:y, t: vv),
			z: Math:lerp(a: min:z, b: max:z, t: ww)
		);
	}
}
