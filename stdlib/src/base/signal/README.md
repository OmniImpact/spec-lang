# `base:signal`

Lightweight reactive emitters, collectors, and lifecycle bags for MVVM data binding in Spec.

## Overview

`base:signal` connects ViewModels to Views without widget dependencies:

- **Typed Emitters**: [TextEmitter](TextEmitter.spec), [IntEmitter](IntEmitter.spec), [BoolEmitter](BoolEmitter.spec), [EnumEmitter](EnumEmitter.spec), and [ListEmitter](ListEmitter.spec) (all extending [Emitter](Emitter.spec)) hold a current value, replay it to new subscribers by default (`replay: 1`), and broadcast updates via `emit(value:)`.
- **Collectors & Cleanup**: Subscribing via `collect(onEmit:)` returns a typed [Collector](Collector.spec) ([TextCollector](TextCollector.spec), [IntCollector](IntCollector.spec), [BoolCollector](BoolCollector.spec)). Store them in a [SignalBag](SignalBag.spec) to dispose all subscriptions together cleanly.
- **Derived Signals**: Use `TextEmitter:mapText`, `combineText`, `zipText`, or `IntEmitter:mapText` to compute derived UI labels declaratively.

## Example

```spec
merge [[String]] is using: [
	['base', 'signal', [TextEmitter, BoolEmitter, SignalBag]]
];

local TextEmitter is fileName: TextEmitter(initial: 'Untitled.spec');
local BoolEmitter is isDirty: BoolEmitter(initial: false);
local TextEmitter is title: fileName:mapText(transform: local Function of String(String is name){
	return name . ' — SpecEdit';
});

local SignalBag is bag: SignalBag();
bag:track(slot: 'title', emitter: title, collector: title:collect(onEmit: local Function(String is next){
	# Update window/bar title
}));
fileName:emit(value: 'Main.spec');
bag:clear();
```
