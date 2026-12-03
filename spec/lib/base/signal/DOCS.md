# `base:signal` Symbol Guides

<!-- @before base:signal:SignalBag:track -->
Tracks emitter-collector subscriptions by slot name so UI widgets and viewmodels can clean up or replace bindings without leaks.
<!-- @after base:signal:SignalBag:track -->
```spec
merge [[String]] is using: [
	['base', 'signal', [TextEmitter, SignalBag]]
];

local TextEmitter is title: TextEmitter(initial: 'Ready');
local SignalBag is bag: SignalBag();
bag:track(
	slot: 'title',
	emitter: title,
	collector: title:collect(onEmit: local Function(String is next){
		# React to title changes
	})
);
title:emit(value: 'Indexed');
```
<!-- @end -->
