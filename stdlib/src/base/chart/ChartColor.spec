#! Package base:chart
#! Typed semantic color tokens resolved from [Theme] for [base:chart] layers.

## Semantic chart color resolved against the active [Theme] (`ThemeTints`, `accent`, `foreground`, `foreground:edge`).
Enum is ChartColor{
	replace [String] is namespace: ['base', 'chart'];

	POSITIVE,
	NEGATIVE,
	NEUTRAL,
	ALERT,
	HINT,
	PASSIVE,
	ACCENT,
	FOREGROUND,
	MUTED
}
