# `base:iterator` Symbol Guides

<!-- @before base:iterator:Loop -->
`Loop` and `LoopControl` provide decoupled iteration primitives used by `base:sys:Loops` (`while`, `each`, `range`, `repeat`).
<!-- @after base:iterator:Loop -->
```spec
merge [[String]] is using: [
	['base', 'sys', as Loops()]
];

range(from: 0, to: 5, body: local Function(Int is i){
	# Runs for i = 0, 1, 2, 3, 4
});
```
<!-- @end -->

<!-- @before base:iterator:LoopControl:stop -->
Stops a custom `Loop` iteration cleanly from inside `iteration(control:)` and triggers `LoopCallback:onComplete(control:)`.
<!-- @after base:iterator:LoopControl:stop -->
```spec
local LoopControl is ctrl: LoopControl(onComplete: local Function(){
	# Runs after loop exits
});
ctrl:stop();
local Boolean is stopped: ctrl:isStopped();
```
<!-- @end -->

<!-- @before base:iterator:LoopControl -->
`LoopControl` is the mutable control handle passed into each iteration of a [Loop] (`iteration(control:)`). It allows a loop body to stop iteration cleanly (`stop()`), query cancellation (`isStopped()`), and run an `onComplete` callback once the loop exits.

Use `LoopControl` when building custom iterators or cooperative loops that need early exit without throwing errors.
<!-- @after base:iterator:LoopControl -->
```spec
local LoopControl is ctrl: LoopControl(onComplete: local Function(){
	# Cleanup after loop finishes
});
ctrl:stop();
```

<!-- @before base:iterator:LoopCallback -->
`LoopCallback` defines the completion hook (`onComplete(control:)`) invoked after a [Loop] finishes iterating, whether it completed naturally or stopped early via [LoopControl].
<!-- @after base:iterator:LoopCallback -->
```spec
# Implement LoopCallback:onComplete(LoopControl is control) for post-loop cleanup.
```
<!-- @end -->
