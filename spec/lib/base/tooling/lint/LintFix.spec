#! Package base:tooling:lint
#! Structured auto-fix produced by a fixable [LintRule].

## Represents a concrete source fix consisting of one or more [TextEdit]s.
##
## ```spec
## local LintFix is fix: LintFix(
## 	ruleId: 'trailing-whitespace',
## 	title: 'Remove trailing whitespace',
## 	safe: true,
## 	edits: [TextEdit(startLine: 1, startCol: 10, endLine: 1, endCol: 12, newText: '')]
## );
## ```
Class is LintFix{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	replace [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'struct', Array]
	];

	## Rule identifier that produced this fix.
	String is ruleId: '';

	## Short human-readable description of the fix.
	String is title: '';

	## `true` if this fix preserves semantics and is safe for batch auto-apply.
	Boolean is safe: true;

	## Source edits that implement this fix.
	[TextEdit] is edits: [];
}
