# `base:text` Symbol Guides

<!-- @before base:text:TextEdit -->
`TextEdit` is an inline value `Form` representing a replacement over **1-based lines** (`startLine`, `endLine`) and **0-based character columns** (`startCol`, exclusive `endCol`). Use `applyAll` to sort, overlap-check, and apply multiple edits in a single bottom-up pass without shifting earlier offsets.
<!-- @after base:text:TextEdit -->
```spec
local TextEdit is ed: TextEdit(
	startLine: 1, startCol: 0,
	endLine: 1, endCol: 5,
	newText: 'hello'
);
local Result[String, String] is res: TextEdit():applyAll(source: "world!\n", edits: [ed]);
```
<!-- @end -->

<!-- @before base:text:TextEdit:compare -->
Returns a negative integer if `a` precedes `b` in document order (`startLine`, `startCol`, `endLine`, `endCol`), `0` when equal, or positive otherwise.
<!-- @end -->

<!-- @before base:text:TextEdit:overlaps -->
Returns `true` when `a` and `b` (ordered with `compare(a, b) <= 0`) overlap. Adjacent spans (`a:endLine == b:startLine && a:endCol == b:startCol`) do **not** overlap and apply cleanly together.
<!-- @end -->

<!-- @before base:text:TextEdit:applyAll -->
Sorts `edits` ascending, rejects overlaps (`kind: 'edit-overlap'`) and out-of-range coordinates (`kind: 'edit-bounds'`), and applies replacements bottom-up. An empty `edits` list returns `Result:Ok(value: source)` immediately.
<!-- @end -->

<!-- @before base:text:PatchHunk -->
`PatchHunk` holds one contiguous unified diff hunk (`@@ -oldStart,oldCount +newStart,newCount @@`). Each entry in `lines` is prefixed with `' '` (context), `'-'` (removed), or `'+'` (added). Call `toString()` to render the hunk header and body.
<!-- @end -->

<!-- @before base:text:Patch -->
`Patch` stores the unified diff for one file (`oldPath`, `newPath`, `hunks`). Use `Patch():diff` to generate a patch, `Patch():parse` to read single- or multi-file unified diffs, `applyTo` to verify context and apply hunks, `toUnifiedString` for `git apply`-compatible output, and `toColoredString` for ANSI 256-color terminal previews.
<!-- @after base:text:Patch -->
```spec
local Patch is p: Patch():diff(
	oldPath: 'a/Foo.spec',
	newPath: 'b/Foo.spec',
	original: "one\ntwo\nthree\n",
	updated: "one\nTWO\nthree\n"
);
local String is text: p:toUnifiedString();
local Result[String, String] is applied: p:applyTo(original: "one\ntwo\nthree\n");
```
<!-- @end -->

<!-- @before base:text:Patch:diff -->
Skips matching prefix and suffix lines before computing the minimal edit diff over the changed middle section, then merges changes separated by at most `contextLines * 2` unchanged lines into contiguous `PatchHunk`s. Identical inputs return an empty `Patch` (`isEmpty() == true`).
<!-- @end -->

<!-- @before base:text:Patch:parse -->
Parses one or more file diffs from unified diff text, tolerating leading `diff ` headers and `\ No newline at end of file` markers. Returns `Result:Err` with `kind: 'patch-parse'` on missing `+++` headers or invalid hunk headers.
<!-- @end -->

<!-- @before base:text:Patch:applyTo -->
Applies every hunk in order against `original`, preserving whether `original` ended with a trailing newline. Any out-of-range hunk target or context/removal line mismatch returns `Result:Err` with `kind: 'patch-mismatch'`.
<!-- @end -->

<!-- @before base:text:Patch:toColoredString -->
Renders headers in bold, `@@` hunk headers in cyan (ANSI 45), removals in red (ANSI 203), additions in green (ANSI 114), and context lines in muted gray (ANSI 245). Returns `''` when `isEmpty()` is `true`.
<!-- @end -->
