#! Package base:mold:topo
#! Directional or point light source primitive for [base:mold:topo:SceneTopology] and [base:mold:prism:PrismTracer].

## Environmental light source (`directional: true` for sun/distant light, `false` for positional point light).
Form is Light3{
	replace [String] is namespace: ['base', 'mold', 'topo'];

	merge [[String]] is using: [
		['base', 'mold', 'topo', [Color3, Vec3]]
	];

	String is name: 'Sun';
	Boolean is directional: true;
	## Direction vector (toward light) when [directional] is `true`, or world position when `false`.
	Vec3 is position: (x: 0.45, y: 0.80, z: 0.39);
	Color3 is color: (r: 1.0, g: 0.98, b: 0.92);
	Float is intensity: 0.85;
}
