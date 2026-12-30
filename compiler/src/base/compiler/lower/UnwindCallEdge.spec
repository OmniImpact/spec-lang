#! Package base:compiler:lower
#! Structural call-graph edge for static error-unwind reachability analysis.

Enum is UnwindCallEdge {
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	Direct(String is sym),
	Dynamic(String is methodName),
	Closure(String is sigKey),
	SeedKind(String is errorKind),
	Seed
}
