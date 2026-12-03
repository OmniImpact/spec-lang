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
