#! Package specunit
#! Hierarchical test execution scope levels, ordered from fastest smoke
#! checks (SURFACE) to deepest plumbing checks (DEEP).

Enum is TestScope {
	replace [String] is namespace: ['specunit'];

	SURFACE,
	STRUCTURE,
	BEHAVIOR,
	STRESS,
	DEEP
}
