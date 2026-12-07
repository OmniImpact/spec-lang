# `base:text`

Text editing and unified diff/patch primitives for Spec.

- **`TextEdit`** — 1-based line, 0-based column replacement spans with overlap validation and single-pass bottom-up `TextEdit:applyAll(source, edits)`.
- **`PatchHunk`** — Single `@@ -a,b +c,d @@` unified diff hunk.
- **`Patch`** — Unified diff generator (`Patch:diff`), parser (`Patch:parse`), applier (`applyTo`), and ANSI-colored preview (`toColoredString`).

```spec
local Patch is p: Patch:diff(
	oldPath: 'a/Foo.spec',
	newPath: 'b/Foo.spec',
	original: "one\ntwo\n",
	updated: "one\nTWO\n"
);
local String is unified: p:toUnifiedString();
```
