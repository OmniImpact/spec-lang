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

<!-- @before base:core:Str -->
`Str` is Spec's fast ASCII/byte-oriented string class sitting between raw [Buf] memory and full-Unicode [String] (`Buf -> Str -> String`). It stores UTF-8 bytes directly in a contiguous buffer with O(1) `byteLength()` and `byteAt()`, making it ideal for lexers, parsers, protocol framing, and tight text-scanning loops where per-rune decoding is unnecessary.

Use `Str` when you are scanning ASCII tokens, slicing byte offsets, or passing strings through regexes ([Arex]) and formatters. When you need Unicode scalar indexing (`runeCount()`, `sliceRunes()`, `codePointAt()`), use [String] instead.
<!-- @after base:core:Str -->
```spec
local Str is s: 'hello,spec';
local Int is bytes: s:byteLength();
local Int is commaPos: s:find(needle: ',');
local String is upper: s:toUpper();
```

<!-- @before base:core:String -->
`String` is Spec's primary Unicode-aware text type, extending [Str] with full UTF-8 code-point decoding (`runeCount()`, `codePointAt()`, `sliceRunes()`), case-folding, trimming, splitting, and replacement. Every string literal in Spec is a `String`.

Use `String` for user-facing text, file paths, UI labels, and Unicode-safe slicing. Because `String` inherits from [Str], all fast byte helpers remain available alongside rune-level operations.
<!-- @after base:core:String -->
```spec
local String is greeting: '  Hello, Spec!  ':trim();
local Int is runes: greeting:runeCount();
local Boolean is ok: greeting:sStartsWith(prefix: 'Hello');
```

<!-- @before base:core:SpecError -->
`SpecError of T` is Spec's structured error payload used with `Result` and `Conditional:try` / `try` guards. Each error carries an enum `kind`, a human-readable `description`, a `callerClass` captured via [Reflection], and optional chained secondary errors (`addSecondary`).

Use `SpecError` whenever an operation can fail in a predictable domain (I/O, JSON parsing, networking, TLS) so callers can inspect `kind` programmatically or format `description` for logs and UI status bars.
<!-- @after base:core:SpecError -->
```spec
local SpecError of String is err: SpecError(kind: 'IO', description: 'File missing');
local String is msg: err:description;
```

<!-- @before base:core:Stringable -->
`Stringable` is the standard interface for objects that provide a custom human-readable `toString()` representation. Implementing `Stringable` lets containers, formatters, and debuggers convert your type into text consistently.
<!-- @after base:core:Stringable -->
```spec
Class of Stringable is Point {
	Int is x: 0;
	Int is y: 0;
	replace Function of String is toString(){
		return '(' . (:x as String) . ', ' . (:y as String) . ')';
	}
}
```
<!-- @end -->
