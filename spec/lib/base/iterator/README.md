# `base:iterator`

Decoupled iteration protocol driven by `base:sys:Loops:run`.

## Key Types

- `Loop` — base class implementing `evaluate() -> Boolean` and `iteration(LoopControl is control) -> Boolean`.
- `LoopControl` — non-blocking halt (`stop()`, `isStopped()`) and completion callback (`complete()`).
- `LoopCallback` — completion callback holder.

## Example & Use Cases

Use when an iterative algorithm or background stepper needs external cancellation (`stop()`) and completion hooks rather than an inline `while` loop.
