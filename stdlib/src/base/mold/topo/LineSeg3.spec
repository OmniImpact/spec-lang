#! Package base:mold:topo
#! Colored 3D line segment primitive for GPU line-list rendering (grids, wireframes, axes, gizmos).

## 3D line segment from [a] to [b] with uniform [color].
Form is LineSeg3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'mold', 'topo', [Color3, Vec3]]
	];

	Vec3 is a: ();
	Vec3 is b: ();
	Color3 is color: (r: 1.0, g: 1.0, b: 1.0);
}
