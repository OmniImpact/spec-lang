# `base:core` Symbol Guides

Detailed examples for `String`, `Str`, `Enum`, `Result`, and `SpecError`.

<!-- @before base:core:String:sSplit -->
Splits a string by `delimiter` into an `Array of String` (use `limit` to cap split count, or `caseSensitive: false` for case-insensitive matching).
<!-- @after base:core:String:sSplit -->
```spec
local String is csvLine: 'alpha,beta,gamma';
local Array of String is parts: csvLine:sSplit(delimiter: ',');
local String is rejoined: parts:join(separator: ' | ');
```

<!-- @before base:core:String:sliceRunes -->
Slices by Unicode scalar-value (rune) indices `[start, end)` without splitting multi-byte UTF-8 characters.
<!-- @after base:core:String:sliceRunes -->
```spec
local String is text: 'Spec 🚀 Language';
local Int is totalRunes: text:runeCount();
local String is rocket: text:sliceRunes(start: 5, end: 6);
```

<!-- @before base:core:String:sReplaceAll -->
Replaces all occurrences of `search` with `replacement` (supports `caseSensitive: false`).
<!-- @after base:core:String:sReplaceAll -->
```spec
local String is pkg: 'base/sys/thread':sReplaceAll(search: '/', replacement: ':');
```

<!-- @before base:core:Result -->
`Result of T to E` models fallible operations without null: pattern-match with `match(on: res, when: [Result:Ok: ..., Result:Err: ...])` or unwrap with `try(...)`.
<!-- @after base:core:Result -->
```spec
merge [[String]] is using: [
	['base', 'core', Result],
	['base', 'data', [Json, JsonError]]
];

local Result of Map of String to Any to JsonError is parsed: Json():parseMapResult(text: '{"ok":true}');
match(on: parsed, when: [
	Result:Ok: local Function(Map of String to Any is obj){
		# Use obj safely
	},
	Result:Err: local Function(SpecError of JsonError is err){
		# Inspect err:description
	}
]);
```
<!-- @end -->
