# `base:iterator`

Cooperative loop and iteration control primitives backing Spec's custom iterable protocols.

## Components

- [Loop](Loop.spec): Protocol defining `evaluate()` and `iteration(control:)`.
- [LoopControl](LoopControl.spec): Mutable iteration handle passed to `iteration(control:)` for early exit (`stop()`, `isStopped()`) and completion dispatch (`complete()`).
- [LoopCallback](LoopCallback.spec): Post-loop completion callback (`onComplete(control:)`).

## Example

```spec
merge [[String]] is using: [
	['base', 'iterator', LoopControl]
];

local LoopControl is ctrl: LoopControl(onComplete: local Function(){
	# Runs after loop exits
});
ctrl:stop();
local Boolean is stopped: ctrl:isStopped();
```
