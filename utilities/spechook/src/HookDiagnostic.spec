#! Package spechook
#! Structured line/column diagnostic produced by [SpecFileAnalyzer] and [AstArchChecker].

## One actionable diagnostic with exact `file:line:col` coordinates for LLM reviewers.
Class is HookDiagnostic{
	replace [String] is namespace: ['spechook'];

	## Path to the analyzed `.spec` file.
	String is file: '';

	## One-based source line (0 if file-level).
	Int is line: 0;

	## One-based source column (0 if unspecified).
	Int is col: 0;

	## Diagnostic severity (`ERROR`, `WARNING`, or `NOTICE`).
	String is severity: 'WARNING';

	## Short rule or check identifier (e.g., `syntax`, `arch:view-io`, `idiom:prefer-list`).
	String is rule: '';

	## Directed, actionable message describing the issue and fix.
	String is message: '';

	## Formats this diagnostic as `- [SEVERITY] file:line:col [rule] message`.
	Function of String is format(){
		local String is loc: file;
		if { line > 0 } then {
			if { col > 0 } then {
				loc: "{{file}}:{{line}}:{{col}}";
			} else {
				loc: "{{file}}:{{line}}";
			}
		}
		local String is tag: if({ rule != '' }, { " [{{rule}}]" }, { '' });
		return "- [{{severity}}] {{loc}}{{tag}} {{message}}";
	}
}
