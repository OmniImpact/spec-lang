#! Package base:mold:topo
#! 3D plane primitive shared by Vulkan scene packing and ray-plane intersection.

## Oriented 3D plane defined by [origin], unit [normal], material [color], and rasterization [halfExtent].
Form is Plane3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'mold', 'topo', [Color3, Vec3]]
	];

	Vec3 is origin: ();
	Vec3 is normal: (x: 0.0, y: 1.0, z: 0.0);
	Color3 is color: (r: 0.55, g: 0.57, b: 0.61);
	Float is halfExtent: 360.0;
	Boolean is infinite: true;
	Boolean is selected: false;
	Float is reflection: 0.0;
	Float is refraction: 1.0;
	Float is specularity: 0.15;
	Float is density: 0.10;
}
