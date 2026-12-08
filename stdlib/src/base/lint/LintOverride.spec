#! Package base:lint
#! Pairs a [LintRuleId] with the [LintTarget] selectors it is permitted to ignore.

Class is LintOverride{
	replace [String] is namespace: ['base', 'lint'];

	merge [[String]] is using: [
		['base', 'lint', [LintRuleId, LintTarget]]
	];

	## The lint rule to override.
	LintRuleId is rule: LintRuleId:ALL;

	## Specific targets within the class to ignore (defaults to the whole class).
	[LintTarget] is targets: [LintTarget:All];
}
