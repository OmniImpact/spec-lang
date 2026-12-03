# `base:signal`

Reactive pub/sub emitters, collectors, and keyed subscription lifecycle management.

## Key Types

- `Emitter`, `Collector` — base pub/sub pair; inactive collectors are auto-pruned.
- Typed emitters/collectors: `TextEmitter`/`TextCollector` (`mapText`, `combineText`, `zipText`), `IntEmitter`/`IntCollector`, `BoolEmitter`/`BoolCollector`, `EnumEmitter of T`, `ListEmitter of T`.
- `SignalBag` — keyed `(slot, emitter, collector)` registry (`track(slot:, emitter:, collector:)`, `clear()`), preventing duplicate or leaked subscriptions across view rebuilds.

## Example & Use Cases

```spec
merge [[String]] is using: [
	['base', 'signal', [TextEmitter, SignalBag]]
];

local TextEmitter is title: TextEmitter(initial: 'Untitled');
local SignalBag is bag: SignalBag();
bag:track(
	slot: 'title',
	emitter: title,
	collector: title:collect(onEmit: local Function(String is next){
		line('Title changed: ' . next);
	})
);
```
