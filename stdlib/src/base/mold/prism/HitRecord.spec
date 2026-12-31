#! Package base:mold:prism
#! Ray-surface intersection result returned by [PrismIntersector].

## Immutable ray intersection record holding hit status, distance [t], surface [point], [normal], and [color].
Form is HitRecord{
	replace [String] is namespace: ['base', 'mold', 'prism'];

	merge [[String]] is using: [
		['base', 'mold', 'topo', [Color3, Vec3]]
	];

	Boolean is hit: false;
	Float is t: 0.0;
	Vec3 is point: ();
	Vec3 is normal: ();
	Color3 is color: ();
	Float is reflection: 0.0;
	Float is refraction: 1.0;
	Float is specularity: 0.15;
	Float is density: 0.10;
}
