# `base:core`

Core base types, string hierarchy, enums, and structured error handling for Spec. Every user-defined and standard-library class builds on this package.

> Related guides: [Language Guide](../../../../docs/language/README.md) · [Unicode (`base:unicode`)](../unicode/README.md) · [Control Flow (`base:sys`)](../sys/README.md) · [Collections (`base:struct`)](../struct/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Base Types & Contracts

Every `Class` in Spec inherits from a small, shared foundation:

- [`Any`](Any.spec) — Top-level root of the object model, providing identity, runtime type names (`typeName()`), and equality/hashing hooks.
- [`Object`](Object.spec) — Shared base carrying class metadata (`namespace`, `using`, `castable`) and `Stringable`.
- [`Stringable`](Stringable.spec) — Contract for types convertible to a readable `String` via `toString()`.
- [`Equatable`](Equatable.spec) — Value-equality contract (`isEqual(other:)`) used by `Str`/`String` and `Form` comparisons.
- [`Comparable`](Comparable.spec) — Ordering contract (`compareTo(other:)`) implemented by `Str`/`String`.
- [`Class`](Class.spec) — Base class for `Class is ...` definitions; automatically brings in [`List`](../struct/List.spec) (`[T]`), [`Table`](../struct/Table.spec) (`[K: V]`), [`Conditional`](../sys/Conditional.spec) (`if`, `unless`, `try`, `match`), and [`Loops`](../sys/Loops.spec) (`while`, `each`, `range`, `repeat`, `until`).
- [`Enum`](Enum.spec) — Root of `Enum` declarations; implements `name()`, `ordinal()`, `value()`, `toString()`, `values() -> [:]`, and `of(value:) -> :` directly in Spec via `:` scope types and compile-time `each :variants()` specialization (zero synthesized fields on value enums).
- [`Partial`](Partial.spec) — Abstract base class allowing unimplemented `;` methods while preventing direct instantiation.
- [`Interface`](Interface.spec) — Pure contract forbidding instance fields and method bodies.
- `Form` *(provided by the default `specobj` plugin)* — Flat copy-by-value data type with read-only methods and field-wise `==`/`!=`.
- [`Mergeable`](Mergeable.spec) — Contract for classes that can be instance-imported (`as Provider()`) or `merge`d into another class's lexical scope.
- *(Note: [`Loadable`](../sys/Loadable.spec) lives in `base:sys`.)*

---

## Strings (`Str` & `String`)

Spec separates fast UTF-8 byte operations from Unicode character indexing so binary/ASCII code stays fast while human text stays Unicode-safe:

- [`Str`](Str.spec) — Fast UTF-8 byte string (`length()`, `byteAt()`, `substring()`, `trim()`, `startsWith()`, `endsWith()`, `split()`).
- [`String`](String.spec) — Subclass of [`Str`](Str.spec) adding fast Unicode character indexing (`runeCount()`, `runeAt()`, `sliceRunes()`, `codePointAtRune()`, `codePoints()`), full Unicode case conversion (`toLower()`, `toUpper()`), and `sFind` / `sSplit` / `sReplaceAll`. See [`base:unicode`](../unicode/README.md) for character classification.

---

## Enums & Error Handling

Spec has no `null`. Use explicit enums and `Result` values instead of sentinel values or unchecked exceptions:

- [`Enum`](Enum.spec) — Base class for both value enums (`Enum of String is ...`) and enums with data (`Some(T is value), None`), checked for completeness by `match`.
- [`SpecError`](SpecError.spec) — Structured error carrying a typed `kind`, readable `description`, and stack trace.
- [`Result`](Result.spec) (`Result[T, E: Any]`) — Return type with `Ok(T is value)` and `Err(SpecError of E is error)`, handled via `match` or `try { ... } guard { ... }`.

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
