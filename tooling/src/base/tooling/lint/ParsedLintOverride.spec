#! Package base:tooling:lint
#! Internal parsed representation of a `LintOverride` entry for [LintOverrideFilter].

Class is ParsedLintOverride{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	merge [[String]] is using: [
		['base', 'struct', Map]
	];

	String is ruleId: '';
	String is targetKind: 'all';
	String is targetName: '';
	Int is targetLine: 0;
	Int is classStart: 0;
	Int is classEnd: 0;
	Map of Int is memberStarts: Map();
	Map of Int is memberEnds: Map();
}
