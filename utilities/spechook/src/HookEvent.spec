#! Package spechook
#! Antigravity lifecycle hook event kinds handled by [ReviewHookProcessor].

## Lifecycle hook event kinds recognized by `spechook`.
Enum is HookEvent{
	replace [String] is namespace: ['spechook'];

	POST_TOOL_USE,
	POST_INVOCATION,
	STOP,
	UNKNOWN
}
