#! Package base:tooling:lint
#! Result of planning or applying lint fixes for a single source file.

## Holds the original source, updated source, unified [Patch], and applied/skipped counts.
Class is LintFixFileResult{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	replace [[String]] is using: [
		['base', 'text', Patch],
		['base', 'tooling', 'lint', LintFix],
		['base', 'struct', Array]
	];

	## Path of the linted file.
	String is path: '';

	## Original file source text.
	String is originalSource: '';

	## Updated source text after applying non-overlapping fixes.
	String is updatedSource: '';

	## Unified diff patch between [originalSource] and [updatedSource].
	Patch is patch: Patch();

	## Fixes that were included in [updatedSource] and [patch].
	[LintFix] is appliedFixes: [];

	## Fixes skipped due to overlapping spans.
	[LintFix] is skippedFixes: [];

	## `true` if the file had syntax errors and could not be parsed.
	Boolean is broken: false;

	## Syntax error messages if [broken] is `true`.
	[String] is syntaxErrors: [];

	## Returns `true` when any edits were produced.
	Function of Boolean is hasChanges(){
		return !:patch:isEmpty();
	}
}
