# ARCHITECTURE-SPEC.md — Spec Software Architecture Standard

This document defines Spec's official architecture standards for:
- **Applications** (Sections 1–6): **CIMV (Coordinator–Interface–Model–View)** for desktop GUI (`base:suit`, `base:scrap`, `base:stitch`, `base:wardrobe`), terminal UI (`base:theo`), CLI tools (`base:cli`, `base:cli:cleo`), and network services/daemons (`base:net`, LSP, RPC).
- **Libraries & Utilities** (Sections 7–9): **Pure Utilities & Data Libraries**, **Resource, I/O & Concurrency Libraries**, and **UI & Output Toolkits**.

For language-level API conventions (`Interface` vs. `Partial` vs. concrete inheritance, `Enum`s, naming, formatting, and SpecDoc), see [docs/STYLE-GUIDE.md](docs/STYLE-GUIDE.md).

CIMV enforces two non-negotiable rules tailored to Spec's language model:
1. **Interface hoisting over field hoisting**: Views never depend on concrete Coordinators and never take dozens of loose field/callback parameters. Views take cohesive **Interfaces** that group related reactive `Emitter`s and intent methods.
2. **Strict View (boundary) purity**: A View — whether a GUI widget tree, TUI screen, CLI entrypoint, or HTTP/RPC router — is a pure declarative boundary. It **never** contains business logic, state branching, collection transforms, or mutable state.

---

## 1. The Four Layers & Unidirectional Ownership

```mermaid
flowchart LR
    View["View (view/)<br/>Pure external boundary<br/>Zero logic, zero domain I/O"]
    Iface["Interface (coordinator/interfaces/)<br/>Cohesive capability contracts<br/>Emitters + intent methods"]
    Coord["Coordinator (coordinator/)<br/>State, Emitters, orchestration<br/>All application & interaction logic"]
    Model["Model (model/)<br/>Pure domain state & rules<br/>Zero UI/transport, zero I/O"]

    View -->|"binds to / invokes"| Iface
    Coord -.->|"implements / exposes"| Iface
    Coord -->|"mutates & queries"| Model
    Iface -.->|"reactive Emitters / Results"| View
```

| Layer | Directory | Owns | Forbidden |
|---|---|---|---|
| **Model** | `model/` | Domain entities, invariants, pure domain operations | UI/transport imports (`suit`/`scrap`/`stitch`/`theo`/`net`), filesystem/process I/O |
| **Interface** | `coordinator/interfaces/` | Cohesive capability contracts grouping related `Emitter`s, queries, and intent methods (`ITabsCoordinator`, `IFindReplaceCoordinator`, plus narrow outbound host/I/O ports like `IEditorHost`, `IFileStore`) | Implementation logic, concrete widget or transport types |
| **Coordinator** | `coordinator/` | Application/feature state, `base:signal` emitters, user/request intent handlers, lifecycle orchestration, I/O coordination via ports | Direct `SuitView` / `Node` / CLI / socket-handler references |
| **View** | `view/` | Pure external boundary: GUI/TUI widget composition, CLI arg-to-intent dispatch & output rendering, or HTTP/RPC route-to-intent mapping | `if`/`match` on domain state, loops over domain data, mutable state fields, inline logic closures, direct domain I/O |
| **Utilities** | `util/` | Stateless helpers, `Enum`s, `held` string/numeric constants, concrete host/storage/transport adapters | Mixing boundary layout/routing with domain mutations |

### Unidirectional Ownership (ARC-Safe by Construction)

Spec uses pure-Spec Automatic Reference Counting (`base:sysinternal:Arc`) with no tracing GC. CIMV's dependency direction guarantees cycle-free ownership:
- **View → Interface (Coordinator) → Model**.
- A **Coordinator or Model never holds a reference to a View**. Coordinator-to-View updates flow exclusively through reactive `Emitter`s (`TextEmitter`, `BoolEmitter`, `IntEmitter`, `EnumEmitter`, `StringListEmitter`, `ListEmitter`, `Emitter of T`) or return values (`Result[T, E]`).
- When a Coordinator must invoke a platform, window, or external I/O capability (window title, clipboard, filesystem, network socket), it depends on a narrow **port interface** (e.g., `IEditorHost`, `IFileStore`) implemented by a thin adapter — never on a concrete View.

---

## 2. Interface Hoisting vs. Field Hoisting

In traditional MVVM or state-hoisting frameworks, Views either:
- accept the entire concrete Coordinator/ViewModel (breaking reuse and isolation), or
- hoist 10–25 individual state values and callbacks (parameter explosion / prop-drilling).

In **CIMV**, you **hoist Interfaces**, not individual fields. Each Interface represents one cohesive capability group — the emitters/queries a View observes and the intent methods it invokes.

`Interface is ...` (and `Partial is ...` for abstract/partial base classes) are first-class `base:core` types enforced at compile time by the default `specobj` compiler plugin (`plugins/specobj/`): interfaces cannot declare instance fields or concrete method bodies and cannot be instantiated directly.

### Example: Interface and Pure View

```spec
#! Interface: cohesive capability group for a Find & Replace bar
Interface is IFindReplaceCoordinator{
	Function of BoolEmitter is isOpen();
	Function of TextEmitter is query();
	Function of TextEmitter is matchSummary();

	Function is onQueryChanged(String is text);
	Function is findNext();
	Function is findPrev();
	Function is close();
}
```

With Spec's **typed `Function(...)` signatures** and **first-class method references**, the View wires widgets directly to the Interface with zero wrapper closures and zero logic:

```spec
Class of SuitView is FindReplaceBarView{
	merge [[String]] is using: [
		['base', 'suit', [SuitView, Node]],
		['base', 'suit', 'layout', [Row, Padding]],
		['base', 'stitch', [TextInput, Label, Button]],
		['app', 'coordinator', 'interfaces', IFindReplaceCoordinator]
	];

	IFindReplaceCoordinator is coord;

	replace Function is init(IFindReplaceCoordinator is coord){
		:coord: coord;
	}

	replace Function of Node is onCreate(){
		Padding(padPt: 6, visible: coord:isOpen(), child:
			Row(gapPt: 6, children: [
				TextInput(text: coord:query(), onChange: coord:onQueryChanged),
				Label(text: coord:matchSummary()),
				Button(label: 'Prev', onClick: coord:findPrev),
				Button(label: 'Next', onClick: coord:findNext),
				Button(label: 'Close', onClick: coord:close)
			])
		)
	}
}
```

---

## 3. Two Coordinator Patterns for Exposing Interfaces

Coordinators may expose their interfaces in two ways depending on feature complexity:

### Pattern A: Direct Multiple-Inheritance Implementation
When several capability groups share tightly coupled state, a Coordinator implements the interfaces directly via Spec's multiple inheritance:

```spec
Class of IEditorCoordinator, ISyntaxCoordinator is EditorCoordinator{
	...
}
```

A parent View passes the same instance to child Views typed to their narrower interfaces (`SyntaxPickerView(coord: coord)` where `SyntaxPickerView` only accepts `ISyntaxCoordinator`).

### Pattern B: Managed Sub-Coordinators / Emitter Collections
When a feature is self-contained (e.g., tabs, find/replace, file search, undo history, dialogs, or a service sub-domain), the root Coordinator either:
- **delegates to a dedicated sub-Coordinator** (`TabsCoordinator`, `FindReplaceCoordinator`) that implements its own interface (`ITabsCoordinator`, `IFindReplaceCoordinator`), or
- **owns and exposes a simple emitter-collection class** implementing the interface — by convention, emitter-collection sub-classes hold **emitters only**; all mutation, validation, and orchestration logic lives in the managing Coordinator.

In both patterns, **Views only ever import the Interface**, never the concrete Coordinator or emitter-collection class.

---

## 4. The Pure-View Contract

CIMV enforces a hard boundary between View and Coordinator:

| Allowed in a View (`view/`) | Forbidden in a View (`view/`) |
|---|---|
| Declarative widget tree construction (`Column`, `Row`, `Stack`, `Grid`, `Padding`, `Panel`) | `if` / `unless` / `match` branching on domain/application state |
| Binding widget properties to Interface `Emitter`s (`text: coord:title()`, `visible: coord:isOpen()`) | `while` / `times` / `each` loops over domain collections |
| Wiring events/routes directly via first-class method references (`onClick: coord:save`, `onInput: coord:onAppInput`) | Inline `local Function(...)` closures containing logic or state manipulation |
| Composing child Views and passing hoisted Interfaces | Mutable state fields or cached domain copies |
| Parsing/serializing boundary formats (CLI flags, HTTP/JSON-RPC envelopes) and forwarding to Interface methods | Direct domain file/network/process I/O or Model mutations |

If a View appears to need an `if` (e.g., "close whichever overlay is open" or "choose exit behavior based on status"), that decision belongs in the Coordinator and is exposed as a `BoolEmitter`, a `Result[T, E]`, or a single intent method.

---

## 5. Application Profiles

CIMV adapts cleanly to each class of Spec application without forcing UI-only primitives where they do not fit:

| Application Type | View (`view/`) | Coordinator (`coordinator/`) | Data Flow |
|---|---|---|---|
| **GUI & TUI** (`suit`, `stitch`, `theo`) | Pure retained widget/frame tree (`SuitView`, `Theo` view) | Interactive state & UI orchestration | Push-driven via `base:signal` `Emitter`s + first-class method references |
| **CLI Tools** (`base:cli`, `cleo`) | Thin CLI arg dispatcher + stdout/progress renderer | Command execution, validation, orchestration | Request-response via `Result[T, E]` / `SpecError`; optional `Emitter`s for streaming progress (`Cleo`) |
| **Services, Daemons & Protocol Servers** (`base:net`, LSP, RPC) | Thin transport/router mapping requests/frames to Interface calls & serializing responses | Session/request orchestration, domain coordination | Request-response via `Result[T, E]`; `Emitter`s for push events/notifications; I/O behind narrow ports |

### Fractal CIMV Widgets (GUI & TUI)
Complex interactive widgets — such as a virtualized list, tab container, dropdown selector, or code editor — are self-contained CIMV units:
- **External API**: Accepts reactive `Emitter`s (e.g., `Emitter of Array of T` or `StringListEmitter`, plus selection/action callbacks) so the caller's View stays 100% pure and loop-free.
- **Internal Structure**: Pairs its own internal Coordinator (scroll offset, hover/focus, virtualization, keyboard navigation) with its own structural View.

### When Not to Use CIMV
Libraries, utilities, and staged batch pipelines (such as the `spec` compiler) do **not** use CIMV internally. Libraries and utilities follow Sections 7–9 so they stay minimal while composing cleanly with CIMV applications; compiler/pipeline internals are covered in [KNOWLEDGE-SPECDEV.md](KNOWLEDGE-SPECDEV.md).

---

## 6. Headless Testing Strategy

Because Views contain zero logic, **100% of application behavior is unit-testable without creating a window, GPU context, terminal, or live socket**:
- Instantiate the Coordinator with mock/fake port interfaces (`MockEditorHost`, `InMemoryFileStore`).
- Call intent methods directly (`coord:openFile(...)`, `findCoord:setQuery(...)`).
- Assert on `Emitter` values or returned `Result[T, E]` values via `bin/specunit`.
- Run `bin/speclint` to statically enforce CIMV layer boundaries (`pure-layer-capability` flags I/O or UI imports in `model/` and `view/`; `cimv-boundary` flags domain conditionals/loops/mutable fields in `view/`).

---

## 7. Pure Utilities & Data Libraries

*Reference packages: `base:struct`, `base:math`, `base:text`, `base:data:Json`, `base:compress`, `base:regex`*

- **Stateless helpers vs. value `Form`s vs. stateful `Class`es**: Stateless utilities expose `held` functions (`Math`, `Path`, `Json:parse`) with zero hidden module state. Immutable value records and DTOs (such as `SourceLocation`, `StackFrame`, `TextEdit`, `Size`, `Rect`, `Constraints`, `Card`, `CityLocation`) should be declared as **`Form`** with public fields and no trivial getters or boilerplate field-assigning `init`s — gaining copy-by-value safety, structural `==`/`!=`, and read-only methods. Stateful entities, inheritance hierarchies, and containers owning mutable storage remain `Class`.
- **No I/O, no UI, no ambient globals**: Pure libraries take data in and return data out; callers handle filesystem, network, or terminal I/O at the boundary.
- **Explicit error & fallback semantics**: Return `Result[T, E]` (with a typed `Enum` or `SpecError`) or require a caller-supplied `default:` fallback — never silent fallbacks or ambiguous sentinel values (`-1`, `''`) when failure is distinct from a valid result.
- **Collection boundaries**: Prefer `[T]` (`List`) for small, fixed, or return-value sequences and `Array of T` for mutable/resizable buffers and indexed loops.

---

## 8. Resource, I/O & Concurrency Libraries

*Reference packages: `base:sys:thread`, `base:net`, `base:sys:FileWatcher`, `base:sys:Process`, `base:audio`*

- **Lexically scoped lifecycles**: Prefer `*:open(...)` blocks (`ThreadScope:open`) backed by `Defer` or scope-exit join/cancel so threads, file descriptors, sockets, and locks cannot leak on early return or error.
- **Narrow, capability-specific handles**: Return typed handles (`Task of R`, `ServiceHandle`, `ThreadControl`) rather than raw OS descriptors, integer IDs, or mutable internal structures.
- **Compiler-checked concurrency**: Build on Spec's language-level concurrency primitives — `<<T>>` (deep read-only), `>>T<<` (thread-safe FIFO queue), `|Scalar|` (lock-free atomics), and isolated anonymous classes implementing narrow `Interface` contracts (`TaskWorker of R`, `ServiceWorker`, `ItemMapper[T, R]`, `ItemVisitor of T`).
- **Explicit supervision & cooperative cancellation**: Long-running workers accept a cancellation handle (`ThreadControl:isCancelled()`, `sleepMs`); failures surface via `Result[T, E]` or explicit `onError:` supervision callbacks.
- **Per-instance synchronization**: Keep mutexes and queues per instance rather than in process-wide mutable globals (private internal runtime registries such as `ThreadScopeRegistry` are the rare exception and must never expose mutable global state to callers).

---

## 9. UI & Output Toolkits

*Reference packages: `base:theo`, `base:suit`, `base:stitch`, `base:cli:cleo`*

Toolkits are designed so application Views can compose them declaratively with zero logic:

- **Dual static / reactive inputs**: Accept `T | *Emitter` union props (`String | TextEmitter`, `Boolean | BoolEmitter`, `[String] | StringListEmitter`) through a shared binding helper (`TheoBind`) so call sites stay concise whether values are static or reactive.
- **Host-free, declarative composition**: Widgets, popups, and overlays compose inline in the tree without back-references to a host `Frame` or window (e.g., `base:theo`'s `Dropdown`, `Tooltip`, and inline `Overlay` participate in the widget tree's overlay pass).
- **ARC-safe subscription ownership**: Track every reactive subscription in an instance-owned `SignalBag` and clear it in `dispose()`. Avoid retain cycles between parent/child handles and callbacks; callbacks flow *up* to Coordinators/Interfaces, never storing View references in Coordinators or Models.
- **Thread-safe UI boundary**: Toolkits with background render loops (`Cleo`) guard per-surface state with an instance mutex (`CleoSurfaceState`). Application background workers push events into `>>T<<` queues that the UI/coordinator thread drains into `base:signal` `Emitter`s — never mutating UI state directly from worker threads.

> For API-level conventions shared across all library types (`Interface` vs. `Partial` vs. concrete inheritance, `Enum`s, shallow dependencies, and SpecDoc), see [docs/STYLE-GUIDE.md](docs/STYLE-GUIDE.md#architecture--api-design).

---

## 10. Comparison to Other Ecosystems

| Dimension | **Kotlin / Jetpack Compose** | **Rust (Iced / Elm / egui)** | **Spec CIMV** |
|---|---|---|---|
| **Hoisting Unit** | Individual `state` + `onEvent` params (prop drilling) or concrete `ViewModel` | Centralized `Message` enum wrapped at each nesting layer | **Interfaces** grouping cohesive emitters + intent methods |
| **Boundary Purity** | Advisory; `remember`, `LaunchedEffect`, and `if`/`for` mix into `@Composable`s | Mixed in immediate-mode (`egui`); pure in Elm (`Iced`) with message boilerplate | **Strict**: Views are pure, logic-free boundaries across GUI, TUI, CLI, and services |
| **Callback Wiring** | Lambdas / method refs across recompositions | `Rc<RefCell<...>>` or `Message` enums | ARC + bind-time first-class method references (`coord:onSave`) |
| **Headless Testing** | Often requires Compose UI test runtime | Strong in Elm `update()` tests; harder in immediate-mode | 100% headless in `SpecUnit` against Coordinators & Interfaces |
