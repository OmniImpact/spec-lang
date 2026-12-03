# `base:signal`

Reactive typed emitters, collectors, and subscription lifecycle management for decoupled UI and state bindings.

> Related guides: [Suit2 (`base:suit`)](../suit/README.md) · [Structured Concurrency (`base:sys:thread`)](../sys/thread/README.md) · [Symbol Guides (`DOCS.md`)](DOCS.md)

---

## Key Types

- [`Emitter`](Emitter.spec) & [`Collector`](Collector.spec) — Generic reactive value stream and subscriber interface.
- [`TextEmitter`](TextEmitter.spec), [`BoolEmitter`](BoolEmitter.spec), [`IntEmitter`](IntEmitter.spec), [`EnumEmitter`](EnumEmitter.spec), [`ListEmitter`](ListEmitter.spec) — Typed emitters with `current()`, `emit(value:)`, and `collect(onEmit:)`.
- [`IntCollector`](IntCollector.spec), [`BoolCollector`](BoolCollector.spec) — Typed collector adapters.
- [`SignalBag`](SignalBag.spec) — Named slot registry (`track(slot:, emitter:, collector:)`) for clean subscription replacement and disposal.
