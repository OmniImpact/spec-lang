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

<!-- @before base:signal:TextEmitter:collect -->
Subscribes to a `TextEmitter` (and immediately receives its replayed current value by default) via a `TextCollector`.
<!-- @after base:signal:TextEmitter:collect -->
```spec
local TextEmitter is title: TextEmitter(initial: 'Untitled');
local TextCollector is sub: title:collect(onEmit: local Function(String is next){
	# React to title changes
});
title:emit(value: 'README.md');
sub:dispose();
```

<!-- @before base:signal:TextEmitter:mapText -->
Derives a transformed `TextEmitter` that updates automatically whenever the source `TextEmitter` emits a new value.
<!-- @after base:signal:TextEmitter:mapText -->
```spec
local TextEmitter is fileName: TextEmitter(initial: 'App.spec');
local TextEmitter is windowTitle: fileName:mapText(transform: local Function of String(String is name){
	return name . ' — SpecEdit';
});
```

<!-- @before base:signal:IntEmitter:collect -->
Subscribes to an `IntEmitter` and tracks numeric state changes or maps them to formatted text via `mapText`.
<!-- @after base:signal:IntEmitter:collect -->
```spec
local IntEmitter is lineCount: IntEmitter(initial: 1);
local TextEmitter is status: lineCount:mapText(prefix: 'Lines: ', suffix: '');
lineCount:emit(value: 42);
```

<!-- @before base:signal:BoolEmitter:collect -->
Subscribes to a `BoolEmitter` to drive boolean UI state such as button `enabled` or panel `visible` flags.
<!-- @after base:signal:BoolEmitter:collect -->
```spec
local BoolEmitter is isDirty: BoolEmitter(initial: false);
isDirty:collect(onEmit: local Function(Boolean is dirty){
	# Update save button enabled state
});
isDirty:emit(value: true);
```
<!-- @end -->

<!-- @before base:signal:Emitter -->
`Emitter` is the base reactive signal source (`replay` cache, `attach`, `detach`, `notifyCollectors`). Concrete typed emitters ([TextEmitter], [IntEmitter], [BoolEmitter], [EnumEmitter], [ListEmitter]) extend `Emitter` to power MVVM data binding in Suit.
<!-- @after base:signal:Emitter -->
```spec
local TextEmitter is e: TextEmitter(initial: 'ready');
e:emit(value: 'running');
```

<!-- @before base:signal:Collector -->
`Collector` is the base subscription handle returned by emitters (`dispose()` to unsubscribe). Track collectors in a [SignalBag] to cancel all subscriptions together on teardown.
<!-- @after base:signal:Collector -->
```spec
local SignalBag is bag: SignalBag();
local TextEmitter is status: TextEmitter(initial: 'OK');
bag:track(slot: 'status', emitter: status, collector: status:collect(onEmit: local Function(String is _s){}));
bag:clear();
```

<!-- @before base:signal:TextEmitter -->
`TextEmitter` broadcasts `String` updates to UI widgets (such as `Label`, `MarkdownView`, and `CodeEditorView`) and supports reactive transformations (`mapText`, `combineText`, `zipText`).
<!-- @after base:signal:TextEmitter -->
```spec
local TextEmitter is name: TextEmitter(initial: 'World');
local TextEmitter is msg: name:mapText(transform: local Function of String(String is n){ return 'Hello, ' . n; });
```

<!-- @before base:signal:TextCollector -->
`TextCollector` is the typed subscription handle returned by [TextEmitter]`::collect(...)`. Call `dispose()` when the listener is no longer needed.
<!-- @after base:signal:TextCollector -->
```spec
local TextCollector is c: myText:collect(onEmit: local Function(String is s){});
c:dispose();
```

<!-- @before base:signal:IntEmitter -->
`IntEmitter` broadcasts `Int` state changes and can derive formatted text emitters via `mapText(prefix:, suffix:)`.
<!-- @after base:signal:IntEmitter -->
```spec
local IntEmitter is count: IntEmitter(initial: 0);
count:emit(value: 5);
```

<!-- @before base:signal:IntCollector -->
`IntCollector` is the typed subscription handle returned by [IntEmitter]`::collect(...)`.
<!-- @after base:signal:IntCollector -->
```spec
local IntCollector is c: myInt:collect(onEmit: local Function(Int is n){});
c:dispose();
```

<!-- @before base:signal:BoolEmitter -->
`BoolEmitter` broadcasts `Boolean` state (dialog `open`, button `enabled`, progress `visible`, checkbox `checked`) to reactive Suit views.
<!-- @after base:signal:BoolEmitter -->
```spec
local BoolEmitter is isOpen: BoolEmitter(initial: false);
isOpen:emit(value: true);
```

<!-- @before base:signal:BoolCollector -->
`BoolCollector` is the typed subscription handle returned by [BoolEmitter]`::collect(...)`.
<!-- @after base:signal:BoolCollector -->
```spec
local BoolCollector is c: myBool:collect(onEmit: local Function(Boolean is b){});
c:dispose();
```

<!-- @before base:signal:EnumEmitter -->
`EnumEmitter of T` broadcasts enum variant updates (`ThemePreset`, tab modes, etc.) with replay support.
<!-- @after base:signal:EnumEmitter -->
```spec
# local EnumEmitter of ThemePreset is preset: EnumEmitter(initial: ThemePreset:LIGHT);
```

<!-- @before base:signal:ListEmitter -->
`ListEmitter of T` broadcasts `[T]` list snapshots when collection state changes.
<!-- @after base:signal:ListEmitter -->
```spec
local ListEmitter of String is items: ListEmitter(initial: []);
items:emit(value: ['one', 'two']);
```

<!-- @before base:signal:SignalBag -->
`SignalBag` owns named `slot` subscriptions (`track(slot:, emitter:, collector:)`) and disposes them cleanly on `clear()` or re-binding, preventing stale ViewModel callbacks.
<!-- @after base:signal:SignalBag -->
```spec
local SignalBag is bag: SignalBag();
bag:clear();
```
<!-- @end -->
