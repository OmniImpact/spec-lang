# `base:iterator`

Decoupled iteration protocols used by [`Loops`](../sys/Loops.spec) (`while`, `each`, `range`, `repeat`, `until`) to keep loop bodies composable and unblockable.

> Related guides: [Control Flow (`base:sys`)](../sys/README.md) · [Collections (`base:struct`)](../struct/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Loop`](Loop.spec) — Base iteration provider (`evaluate()`, `iteration(control:)`).
- [`LoopControl`](LoopControl.spec) — Loop state controller (`break`, `continue`, iteration count).
- [`LoopCallback`](LoopCallback.spec) — Callback-driven loop adapter.
