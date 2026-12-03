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
