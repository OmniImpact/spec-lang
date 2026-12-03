# `base:regex` Symbol Guides

<!-- @before base:regex:Arex:rContains -->
Checks whether `input` contains a match for `pattern` (either a raw pattern string or a precompiled `ArexPattern`), invoking `result` with match details.
<!-- @after base:regex:Arex:rContains -->
```spec
merge [[String]] is using: [
	['base', 'regex', Arex]
];

local Arex is rx: Arex();
rx:rContains(input: 'Spec v0.1.0', pattern: '[0-9]+\\.[0-9]+', result: local Function(Boolean is matched){
	# Handle match result
});
```
<!-- @end -->

<!-- @before base:regex:ArexPattern:compile -->
Precompiles a regex pattern once into a reusable `ArexPattern` so repeated `rContainsSync`, `rEqualsSync`, and `rFindSync` calls avoid re-parsing the pattern.
<!-- @after base:regex:ArexPattern:compile -->
```spec
local ArexPattern is pat: ArexPattern:compile(pattern: '[0-9]+');
if({ !pat:hasError() }, {
	pat:rContainsSync(input: 'order-42', result: local Function(Boolean is matched, Int is start, Int is end){
		# matched = true, start = 6, end = 8
	});
});
```

<!-- @before base:regex:Arex:rEquals -->
Checks whether the entire `input` string matches `pattern`, invoking `result(matched, start, end)`.
<!-- @after base:regex:Arex:rEquals -->
```spec
local Arex is rx: Arex();
rx:rEquals(input: 'v1.2.3', pattern: 'v[0-9]+\\.[0-9]+\\.[0-9]+', result: local Function(Boolean is matched, Int is _s, Int is _e){
	# matched = true
});
```

<!-- @before base:regex:Arex:setFlags -->
Configures regex matching flags (such as `'i'` for case-insensitive or `'m'` for multiline) on an `Arex` instance before matching.
<!-- @after base:regex:Arex:setFlags -->
```spec
local Arex is rx: Arex();
rx:setFlags(flags: 'i');
rx:rContains(input: 'Hello Spec', pattern: 'spec', result: local Function(Boolean is matched, Int is _s, Int is _e){
	# matched = true
});
```
<!-- @end -->

<!-- @before base:regex:Arex -->
`Arex` is Spec's native regular-expression engine supporting literal matching, character classes, quantifiers, groups, alternation, case-insensitive/multiline flags (`setFlags`), and optional lookaround or backreference extensions (`enableLookaround`, `enableBackreference`).

Use `Arex` for one-off pattern checks (`rContains`, `rEquals`, `rStartsWith`, `rFind`, `rReplaceFirst`, `rReplaceAll`), or precompile hot patterns once with [ArexPattern] to avoid repeated compilation overhead.
<!-- @after base:regex:Arex -->
```spec
local Arex is rx: Arex();
rx:setFlags(flags: 'i');
rx:rContains(input: 'Spec Language', pattern: 'spec', result: local Function(Boolean is matched, Int is start, Int is end){
	# matched = true, start = 0, end = 4
});
```

<!-- @before base:regex:ArexPattern -->
`ArexPattern` represents a compiled, reusable regular expression created via `ArexPattern:compile(...)`. Precompiling once and calling synchronous methods (`rContainsSync`, `rEqualsSync`, `rFindSync`, `rStartsWithSync`, `rEndsWithSync`) is much faster than recompiling a pattern string inside loops.

Always check `hasError()` (and `errorMessage()`) after compiling untrusted or user-supplied patterns.
<!-- @after base:regex:ArexPattern -->
```spec
local ArexPattern is pat: ArexPattern:compile(pattern: '[a-z]+_[0-9]+');
if({ !pat:hasError() }, {
	pat:rContainsSync(input: 'item_42', result: local Function(Boolean is matched, Int is _s, Int is _e){
		# matched = true
	});
});
```
<!-- @end -->
