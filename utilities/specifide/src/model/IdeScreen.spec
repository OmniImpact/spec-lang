#! Package specifide:model
#! Active top-level screen in the `specifide` [NavStack].

## Top-level screen variants for `specifide`.
Enum is IdeScreen{
	replace [String] is namespace: ['specifide', 'model'];

	WELCOME,
	WIZARD,
	WORKSPACE
}
