#! Package specifide:model
#! Severity filter modes for the `Lint` runner tab.

## Enumerates diagnostic filter modes displayed in [LintView].
Enum is LintFilterMode{
	replace [String] is namespace: ['specifide', 'model'];

	ALL,
	WARNINGS,
	NOTICES,
	ERRORS
}
