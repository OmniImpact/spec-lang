#! Package base:mold:topo
#! Axis-aligned 3D box primitive (voxels, blocks, sub-voxels) shared by Vulkan and ray tracing.

## Axis-aligned 3D box defined by minimum and maximum corners and material [color].
Form is Box3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'mold', 'topo', [Color3, Vec3]]
	];

	Vec3 is min: ();
	Vec3 is max: (x: 1.0, y: 1.0, z: 1.0);
	Color3 is color: (r: 0.75, g: 0.75, b: 0.78);
	Boolean is selected: false;
	## 6-bit visible face mask: bit 0=+X, 1=-X, 2=+Y, 3=-Y, 4=+Z, 5=-Z (63 = all faces visible).
	Int is faceMask: 63;
	Float is reflection: 0.0;
	Float is refraction: 1.0;
	Float is specularity: 0.15;
	Float is density: 0.10;
}
