#! Package base:lint
#! Target selector for a `LintOverride` entry.

Enum is LintTarget{
	replace [String] is namespace: ['base', 'lint'];

	All,
	Member(String is name),
	Local(String is name),
	AtLine(Int is line)
}
