# `base:regex`

Pure-Spec regular expression engine supporting compiled patterns, flags, lookarounds, backreferences, and search/replace callbacks.

## Choosing Between `Arex` and `ArexPattern`

- **[Arex](Arex.spec)**: Convenient for one-off checks (`rContains`, `rEquals`, `rStartsWith`, `rFind`, `rReplaceFirst`, `rReplaceAll`) with configurable flags (`setFlags(flags: 'im')`), lookarounds (`enableLookaround`), and backreferences (`enableBackreference`).
- **[ArexPattern](ArexPattern.spec)**: Precompile a pattern once with `ArexPattern:compile(...)`, check `hasError()`, and reuse synchronous matchers (`rContainsSync`, `rEqualsSync`, `rFindSync`) inside tight loops.

## Example

```spec
merge [[String]] is using: [
	['base', 'regex', [Arex, ArexPattern]]
];

local ArexPattern is pat: ArexPattern:compile(pattern: '[a-z]+-[0-9]+');
if({ !pat:hasError() }, {
	pat:rContainsSync(input: 'build-123', result: local Function(Boolean is matched, Int is start, Int is end){
		# matched = true, start = 0, end = 9
	});
});
```
