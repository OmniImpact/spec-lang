# `base:core`

The root class lattice and core runtime contracts for Spec.

## Key Types

- `Any`, `Stringable`, `Class`, `Loadable`, `Mergeable` — root inheritance and lifecycle contracts (`toString()`, `typeName()`, `init()`). Every `Class` automatically inherits `as Conditional()` and `as Loops()`.
- `Str`, `String` — UTF-8-safe byte string (`Str`) and full Unicode text (`String`, subclass of `Str`).
- `Enum` — base class for value enums (`Enum of String is ...`) and tagged-union sum types.
- `SpecError` — structured error currency carrying kind enum, description, and captured stack trace.
- `Result of T to E` — sync result-return enum (`Ok(T is value)`, `Err(SpecError of E is error)`).

## Example & Use Cases

Use `Enum` and `Result` instead of raw strings or sentinel codes:

```spec
Enum is Mode { EDIT, PREVIEW, DIFF }

local Mode is mode: Mode:EDIT;
match(on: mode, when: [
	Mode:EDIT:    { line('Editing'); },
	Mode:PREVIEW: { line('Previewing'); },
	Mode:DIFF:    { line('Diffing'); }
]);
```
