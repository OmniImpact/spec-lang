# `base:core`

The root class lattice, string hierarchy, algebraic enum base, and error-transport primitives for the Spec language and runtime. Every user-defined and standard-library class in Spec participates in this hierarchy.

> Related guides: [Language Guide](../../../../docs/language/README.md) · [Unicode (`base:unicode`)](../unicode/README.md) · [Control Flow (`base:sys`)](../sys/README.md) · [Collections (`base:struct`)](../struct/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Root Class Lattice & Lifecycle Contracts

Every `Class` in Spec sits on a shared inheritance and mixin spine:

- [`Any`](Any.spec) — Root of the entire object model. Provides identity, runtime type inspection (`typeName()`), and equality/hashing hooks.
- [`Object`](Object.spec) — Base of the `specobj` type lattice carrying metadata (`namespace`, `using`, `castable`) and `Stringable`.
- [`Stringable`](Stringable.spec) — Contract for types convertible to a human-readable `String` via `toString()`.
- [`Equatable`](Equatable.spec) — Generic value-equality contract (`isEqual(other:)`) used by `Str`/`String` and structural `Form` comparison.
- [`Comparable`](Comparable.spec) — Generic ordering contract (`compareTo(other:)`) implemented by `Str`/`String`.
- [`Class`](Class.spec) — Base class for standard `Class is ...` definitions; automatically merges [`Conditional`](../sys/Conditional.spec) (`if`, `unless`, `try`, `match`) and [`Loops`](../sys/Loops.spec) (`while`, `each`, `range`, `repeat`, `until`).
- [`Partial`](Partial.spec) — Abstract base class permitting abstract `;` methods while forbidding direct instantiation.
- [`Interface`](Interface.spec) — Pure behavioral contract forbidding instance fields and method bodies.
- `Form` *(registered by `plugins/specobj/` via `ICompilerPlugin:valueTypeHeaders()`)* — Flat, inheritance-free inline value type with copy-by-value semantics, read-only methods, and structural `==`/`!=`.
- [`Mergeable`](Mergeable.spec) — Contract for classes that can be instance-imported (`as Provider()`) or `merge`d into another class's lexical scope.
- *(Note: [`Loadable`](../sys/Loadable.spec) lives in `base:sys`.)*

---

## Strings (`Str` & `String`)

Spec separates raw UTF-8 byte operations from Unicode scalar-value (rune) indexing so byte-oriented protocols never pay O(n) rune decoding costs, while text processing remains full-Unicode safe:

- [`Str`](Str.spec) — UTF-8-safe byte string (`length()`, `byteAt()`, `substring()`, `trim()`, `startsWith()`, `endsWith()`, `split()`).
- [`String`](String.spec) — Subclass of [`Str`](Str.spec) adding O(1)-amortized checkpointed Unicode rune indexing (`runeCount()`, `runeAt()`, `sliceRunes()`, `codePointAtRune()`, `codePoints()`), linear-time full Unicode case conversion (`toLower()`, `toUpper()`, delegating non-ASCII code points to [`base:unicode:Unicode`](../unicode/Unicode.spec)), and `sFind` / `sSplit` / `sReplaceAll`. See [`base:unicode`](../unicode/README.md) for codepoint classification.

---

## Algebraic Enums & Error Currency

Spec prohibits `null` references. Fallible operations and finite state machines use explicit algebraic types instead of sentinel values or unchecked exceptions:

- [`Enum`](Enum.spec) — Base class for both value enums (`Enum of String is ...`) and tagged-union sum types (`Some(T is value), None`). Exhaustively dispatched with `match val when [ ... ]`.
- [`SpecError`](SpecError.spec) — Structured error currency carrying a typed `kind` enum, human-readable `description`, and captured stack trace.
- [`Result`](Result.spec) (`Result[T, E: Any]`) — Synchronous result-return enum with variants `Ok(T is value)` and `Err(SpecError of E is error)`, consumed via `match` or `try { ... } guard { ... }`.

---

## Examples

### Pattern Matching with `Enum` and `Result`

```spec
merge [[String]] is using: [
	['base', 'core', [Result, SpecError]],
	['base', 'sys', as Output()]
];

Enum is Mode { EDIT, PREVIEW, DIFF }

local Mode is mode: Mode:EDIT;
match mode when [
	Mode:EDIT:    { line('Editing'); },
	Mode:PREVIEW: { line('Previewing'); },
	Mode:DIFF:    { line('Diffing'); }
]
```

### Safe Unicode Slicing with [`String`](String.spec)

```spec
local String is greeting: 'Hello, 世界!';
local Int is runes: greeting:runeCount();
local String is sub: greeting:sliceRunes(start: 7, end: 9);
```
