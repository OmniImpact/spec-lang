# `base:text`

Source-span text editing and standard unified diff (`git apply`-compatible) generation, parsing, application, and ANSI terminal preview.

> Related guides: [Core Types (`base:core`)](../core/README.md) · [Code Editor (`base:wardrobe`)](../wardrobe/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Types

| Type | Kind | Role | File |
|---|---|---|---|
| `TextEdit` | `Form` | 1-based line, 0-based column replacement span with document-order sorting, overlap detection, and single-pass bottom-up `applyAll` | [TextEdit.spec](TextEdit.spec) |
| `PatchHunk` | `Class` | Single contiguous `@@ -oldStart,oldCount +newStart,newCount @@` hunk with `' '`, `'-'`, `'+'` body lines | [PatchHunk.spec](PatchHunk.spec) |
| `Patch` | `Class` | Single-file unified diff container with `diff`, `parse`, `applyTo`, `toUnifiedString`, `toColoredString`, and `isEmpty` | [Patch.spec](Patch.spec) |

---

## Error Kinds

All fallible operations return `Result[T, String]` carrying structured `SpecError` values:

| Operation | `SpecError:kind` | When |
|---|---|---|
| `TextEdit:applyAll` | `'edit-overlap'` | Two edits share a character/line range after sorting |
| `TextEdit:applyAll` | `'edit-bounds'` | Line range falls outside `1..lineCount` or column range exceeds string length |
| `Patch:parse` | `'patch-parse'` | Missing `+++` header after `---` or malformed `@@ -a,b +c,d @@` hunk header |
| `Patch:applyTo` | `'patch-mismatch'` | Hunk target line is out of range or a `' '`/`'-'` line does not match `original` |

---

## Workflows

### 1. Generate, Format & Apply a Unified Diff (`Patch`)

`Patch():diff` trims common prefix and suffix lines before running an LCS dynamic-programming diff on only the changed middle slice, then groups changes with `contextLines` (default `3`). Both `Patch` and `TextEdit` helpers are instance methods: invoke them on `Patch()` / `TextEdit()`, or instance-import them (`as Patch()`, `as TextEdit()`).

```spec
merge [[String]] is using: [
	['base', 'core', [Result, SpecError]],
	['base', 'sys', as Output()],
	['base', 'text', Patch]
];

local String is before: "alpha\nbeta\ngamma\n";
local String is after: "alpha\nBETA\ngamma\n";

local Patch is p: Patch():diff(
	oldPath: 'a/Main.spec',
	newPath: 'b/Main.spec',
	original: before,
	updated: after,
	contextLines: 3
);

if { !p:isEmpty() } then {
	line(p:toUnifiedString());      # git-apply compatible text
	line(p:toColoredString());      # ANSI 256-color preview for terminals
}

match p:applyTo(original: before) when [
	Result:Ok:  { (String is patched) line("Applied:\n{{patched}}"); },
	Result:Err: { (SpecError of String is err) line("Patch failed [{{err:kind}}]: {{err:description}}"); }
]
```

### 2. Parse Multi-File Unified Diff Text

`Patch():parse` accepts unified diff text covering one or more files (including `diff ` and `\ No newline at end of file` lines) and returns `Result[[Patch], String]`.

```spec
match Patch():parse(patchText: rawDiff) when [
	Result:Ok:  { ([Patch] is patches) line("Parsed {{patches:length()}} file patch(es)"); },
	Result:Err: { (SpecError of String is err) line("Parse error: {{err:description}}"); }
]
```

### 3. Batch Non-Overlapping Source Edits (`TextEdit`)

`TextEdit` is an inline value `Form` using **1-based lines** and **0-based character columns** (exclusive `endCol`). `applyAll` accepts edits in any order, validates they do not overlap, and applies them bottom-up so earlier offsets stay valid.

```spec
merge [[String]] is using: [
	['base', 'core', [Result, SpecError]],
	['base', 'sys', as Output()],
	['base', 'text', TextEdit]
];

local [TextEdit] is edits: [
	TextEdit(startLine: 1, startCol: 0, endLine: 1, endCol: 3, newText: 'Int'),
	TextEdit(startLine: 2, startCol: 0, endLine: 2, endCol: 4, newText: 'done')
];

match TextEdit():applyAll(source: "foo is a;\nwait();\n", edits: edits) when [
	Result:Ok:  { (String is updated) line(updated); },
	Result:Err: { (SpecError of String is err) line("Edit failed [{{err:kind}}]: {{err:description}}"); }
]
```
