#! Package base:mold:prism
#! 3D ray value type for [base:mold:prism] intersection and ray tracing.

## 3D ray defined by world-space [origin] and unit direction [dir].
Form is Ray3{
	replace [String] is namespace: ['base', 'mold', 'prism'];

	merge [[String]] is using: [
		['base', 'mold', 'topo', Vec3]
	];

	Vec3 is origin: ();
	Vec3 is dir: (x: 0.0, y: 0.0, z: -1.0);

	## Evaluates the point along this ray at parametric distance [t].
	Function of Vec3 is at(Float is t){
		return origin:add(other: dir:scale(s: t));
	}
}
