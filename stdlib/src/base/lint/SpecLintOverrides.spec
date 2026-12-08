#! Package base:lint
#! Mixin base class for declaring typed, in-language speclint overrides on a class.
#! Inherit via multi-inheritance (e.g. `Class of SpecUnitTest, SpecLintOverrides is MyTest`)
#! and override `lintOverrides` with the specific [LintOverride] entries to ignore.

Class is SpecLintOverrides{
	replace [String] is namespace: ['base', 'lint'];

	merge [[String]] is using: [
		['base', 'lint', LintOverride]
	];

	## Rule overrides active for this class (defaults to empty).
	[LintOverride] is lintOverrides: [];
}
