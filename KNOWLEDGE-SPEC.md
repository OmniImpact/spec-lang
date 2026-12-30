# Spec — AI Agent Reference

Strictly typed, class-based, never-null, tab-indented, self-hosted (`compiler/src/base/compiler/` -> LLVM IR, pure-Spec `base:sysabi` OS layer, and pure-LLVM runtime floor `spec_rt_*`, converged via `./bootstrap.sh` with zero C source). Memory: pure-Spec ARC (`base:sysinternal:Arc` with non-atomic single-threaded fast path) + escape-analyzed stack allocation (`StackAllocPass`) + thread-local claim pools (`Pool`) + 64 KiB slab cartons (`Slab`) + VM heap (`Heap`), zero GC.

## Repository Layout
- `stdlib/` (`stdlib/stdlib.json`, `stdlib/src/base/`, `stdlib/tests/`) — dependency-free stdlib (declared `namespace` IS the package; directories are organization):
  - `core`: `Any`, `Stringable`, `Equatable`, `Comparable`, `Object`, `Class`, `Partial`, `Interface`, `Enum`, `Str`, `String`, `Mergeable`, `SpecError`, `Result` (`Ok(value)`, `Err(SpecError of E)`). Type lattice: `Any` -> `Object` (`namespace`/`using`/`castable`) -> `{Class, Partial, Interface, Enum, Form}`.
  - `sys`: `Loadable`, `AudioError`, `Conditional`, `Loops`, `Output`, `Input`, `Stderr`, `File`, `Dir`, `Path`, `Process`, `Parallel` (`run`, `runScoped`, `sync`, `syncWith`), `SyncQueue` (backing `>>T<<`; uses a lock-free Vyukov atomic sequence-slot ring buffer when configured with an exact power-of-2 `setCapacity(limit:)` on an empty queue, and a resizable mutex+condvar ring buffer otherwise), `Locked` (backing `||T||`), `sys:thread` (`ThreadScope`, `Task`, `TaskWorker`, `ServiceWorker`, `ServiceHandle`, `ThreadControl`, `ThreadPool`, `Mutex`, `ItemVisitor`, `ItemMapper`, `QueueHandler`, `ThreadPriority`, `ThreadError`, `RowSlice`), `Time`, `DateTime`, `Uri`, `Ansi`, `CliArgs`, `Mem`, `Buf`, `Box`, `OsDispatch`, `Introspection`, `Reflection`, `StackFrame`, `SourceLocation`, `SpinLock`, `Defer`, `Lazy`, `FileWatcher`, `Window`, `Font`, `Vulkan`, `AudioDevice`, `OpenTypeGpos`.
  - `struct`: `Array`, `Map`, `List` (`[T]`, `List of Byte` binary helpers), `Deque`, `Stack`, `HashSet`, `PriorityQueue`, `Tree`, `TreeNode`, `TreeMap`, `TreeSet`, `Sort`.
  - `iterator`: `Loop`, `LoopControl`, `LoopCallback`.
  - `math` (+ `math:crypto`): `Math`, `Sha256`, `X25519`, `ChaCha20Poly1305`, `Aes128Gcm`, `X509`, `X509Cert`.
  - `data`: `Json`, `JsonNull`, `JsonBool`, `JsonNumber`, `JsonError`, `AppConfig`, `ToolchainConfig`.
  - `cli` (+ `cli:cleo`), `compress`, `regex`, `unicode`: `Cli`/`CliOption`, `Cleo`/`CleoTheme`/`CleoSection`/`CleoSlot`/`CleoSlotKind`/`CleoSurfaceState` (flicker-free themed terminal UI with reactive `base:signal` bindings and `Cleo:open`), `Crc32`/`Deflate`/`Gzip`, `Arex`/`ArexPattern`/`RegexError`, `Unicode`.
  - `net` (+ `net:tls`): `Socket`, `Url`, `Http`, `HttpRequest`, `HttpResponse`, `HttpError`, `NetError`, `TlsClient`, `TlsVerifier`, `TlsError`.
  - `audio`: `Audio` (`AudioError` lives in `base:sys`).
  - `media`: opt-in third-party media registry & decoders (`MediaRegistry`, `MediaImage`, `MediaImageCache`, `MediaStream`) backed by `"libs"` (`stb_image`, `miniaudio`, `ffmpeg`).
  - `signal`: `Emitter`, `Collector`, `TextEmitter`/`TextCollector`, `IntEmitter`/`IntCollector`, `BoolEmitter`/`BoolCollector`, `EnumEmitter`, `ListEmitter`, `StringListEmitter`, `SignalBag`.
  - `fabric`: 2D vector/theme rendering (`DrawContext`, `Color`, `Theme`, `ThemePreset`, `TextStyle`, fills, gradients, `AnimTrack`, `svg`, `SvgAsset`, `SvgImage`).
  - `suit` (+ `suit:layout`): retained GUI runtime (`SuitApp`, `SuitView`, `SuitWindow`, `SuitCanvas`, `SuitFont`, `InputEvent`, `KeyCode`, `KeyMod`, `MouseButton`, `CursorKind`, `CursorSpec`, `FocusNav`, `LayerCompositor`, `Theme`, `Node`, `Column`, `Row`, `Stack`, `Grid`, `GridFlex`, `GridFlexPanel`, `NavStack`, `NavRoute`, `Padding`, `Spacer`, `Align`, `Axis`, `Scale`, `Rect`, `Size`, `Constraints`).
  - `scrap`: GUI widgets (`Button`, `Label`, `TextInput`, `TextArea`, `NumberInput`, `KeyRepeatState`, `TextEditUtil`, `ColorSwatch`, `IconButton`, `ScrollView`, `MenuBar`, `MenuEntry`, `MenuContext`, `SelectDropdown`, `TabBar`, `TabContainer`, `Dialog`, `Panel`, `Bar`, `Slider`, `Switch`, `Checkbox`, `RadioGroup`, `ProgressBar`, `Spinner`, `Tooltip`, `Accordion`, `Draggable`, `DropTarget`, `Gripper`, `VulkanViewport`, etc.).
  - `stitch`: reactive declarative wrappers (`StitchBind`, reactive `Button`, `Label`, `TextInput`, `TabContainer`, `SelectDropdown`, `Icon`, `ImageSvg`, etc.) binding `scrap`/`wardrobe` widgets directly to `base:signal` emitters.
  - `wardrobe` (+ `wardrobe:file`, `wardrobe:highlighter`, `wardrobe:canvas`, `wardrobe:terminal`): high-level views (`CodeEditorView`, `TextView`, `TreeView`, `FileTreeView`, `ListView`, `TableView`, `Popover`, `Toast`, `AboutDialog`, `RecentDocumentsView`, `MarkdownView`, `GradientStopBar`, `GradientStopTable`, `FileDialog`, `FileBrowserView`, `CanvasView`, `ICanvasLayer`, `TerminalView`, syntax highlighters).
  - `chart` (+ `chart:layer`, `chart:layer:graph`): layered reactive vector charts (`Chart`, `ChartSeries`, `ChartLegend`, `GridLayer`, `AnnotationLayer`, `LineLayer`, `StackedLineLayer`, `BarLayer`, `ArcGaugeLayer`).
  - `mold`: 3D helpers (`CubeMesh`, `SphereMesh`, `Mat4`, `SpirvBuilder`).
  - `theo`: full-screen terminal UI framework (`TheoApp`/`TheoScreen`/`Frame`/`Widget`). (For rich CLI progress/sections, see `base:cli:cleo`.)
- `compiler/` (`compiler/compiler.json`, `compiler/src/base/{compiler,sysinternal}/`, `compiler/tests/`) — self-hosted compiler (`lexer`, `parser`, `ast`, `checker`, `ir`, `lower`, `opt`, `loader`, `driver`, `plugin`), runtime floor (`Arc`, `Slab`, `Heap`, `Pool`, `Arena`, `Intern`, `Mem`, `Introspection`, `Conditional`, `Loops`, `Console:rt_error_line`, `Process:rt_*`), and compiler/language/negative test suites.
- `plugins/` — modular compiler & backend plugins:
  - `plugins/specobj/` (`SpecObjPlugin`, `EnumDesugar`) — `ICompilerPlugin` supplying `Object`, `Class`, `Partial`, `Interface`, `Enum`, and `Form`.
  - `plugins/specstruct/` (`SpecStructPlugin`) — `ICompilerPlugin` gating `[T]` (`List`) and `[K: V]` (`Table`) shorthand syntax (without it, core Spec uses long-hand `List(...)` / `Table(...)` and `Any` + `init()`, as shown in `examples/helloworld-core/`).
  - `plugins/specllvm/` (`SpecLlvmPlugin`, `LlvmEmitter`, `Llvm*Runtime`) — `IBackendPlugin` providing LLVM IR + `clang` native code generation (`--backend specllvm`).
  - Raw `bin/spec` requires explicit `--plugin <name>` / `--dir-plugin <dir=plugins>` (defaults to core-only `Any`, no magic). `specbuild` manifests declare `"plugins"`, `"libraries"` (auto-scoping each library's plugins to its source dirs), `"sourcePlugins"`, and `"backend"`.
- `tooling/` (`tooling/tooling.json`, `tooling/src/base/tooling/`) — pure-Spec developer tooling libraries (`analysis`, `build`, `init`, `lint`, `lsp`, `unit`, `debug`). `analysis` (`ProjectSourceResolver`, `WorkspaceIndex`) provides shared cross-file class/inheritance indexing for `speclint`, `speclsp`, and IDE tooling.
- `utilities/` — `specbind`, `specbuild`, `specunit`, `speclint`, `specinit`, `speclsp`, `specdbg`, `spechook`, `specinstaller`, `specinstall-helper`, `spectoolkit`, `specifide` (each a `<tool>/{<tool>.json, src/, tests/}` project).
- `docs/` — language, package, tooling, and style documentation.
- `support/` — non-Spec editor/IDE plugins (`jetbrains/`, `textmate/`, `spec-kate.xml`), GDB/DAP scripts, and cross-language benchmarks.

## Grammar, Types & Metadata
- **Keywords (frozen at 9)**: `local` `contained` `replace` `merge` `held` `is` `as` `of` `return`.
- **Declaration types (not keywords)**: `Any`, `Object`, `Class`, `Partial`, `Interface`, `Enum`, `Form` (registered by the default `specobj` compiler plugin; `Interface` forbids instance fields, method bodies, instantiation, and non-`Interface` parents; `Partial` extends `Class`, allows abstract `;` methods, and forbids direct instantiation; concrete `Class` forbids declaring abstract `;` methods and must implement all transitive inherited abstract methods; `Form` is a flat value type registered via `ICompilerPlugin:valueTypeHeaders()`). Conversion targets of `as`: `Hex`, `Bin`, `Oct`.
- **Value types (`Form`)**: flat, inheritance-free value aggregates with copy-by-value semantics on assignment/parameter binding, read-only methods (mutations forbidden outside `init`), Option 2 lvalue mutability (mutating fields on a local variable is allowed; mutating temporaries or `<<T>>` is a compile error), and structural `==`/`!=` (recursing into nested `Form`s and dispatching `Equatable:isEqual` on `Equatable` fields such as `String`/`Str`). Field types are validated purely structurally: scalar primitives, simple value `Enum`s, acyclic `Form`s, `<<T>>`, or structurally immutable classes (`TypeChecker:isImmutableClass`, e.g. `Str`/`String`). Prefer public fields on `Form` without trivial getters or boilerplate field-assigning `init`s.
- **Scalar primitives (unboxed)**: `Int` `Int8` `Int16` `Int32` `Int128` `ISize` `Byte` `UInt8` `UInt16` `UInt32` `UInt64` `UInt128` `USize` `Float` `Float32` `Boolean` `Rune` `RawPtr` `Void`. **Heap/reference types**: `Str`, `String` (both implement `Equatable of Str` and `Comparable of Str`), `Function`, `Any`, `[T]` (`List of T`), classes, and interfaces.
- **Syntax**: `<modifiers> <Type> is <name>`.
  - Class: `Class of Parent1, Parent2 is Name of T { ... }` or `Class is Name[T1, T2: Default] { ... }` (`of` before name = parents; `of` or `[...]` after name = generics).
  - Field/local: `local Int is count: 0;` (uninitialized fields must be set in `init`; `[T]` auto-initializes to `[]`).
  - Default & merged `init`: omitting `init` inherits `Class:init(Map[String, Any] is *args)`, which auto-assigns named arguments matching field names & types (`Issue(line: 42, message: 'err')`). Use `merge Function is init(Map[String, Any] is *args){ (args); ... }` to keep auto-assignment and run post-init setup; use `replace Function is init(...)` for strict typed constructors with explicit `:field: param;` assignments.
  - Method / `as Function` infix: `replace Function of Ret is name(Type is param: defaultVal){ ... }`, method-level generics `Function of T is name[T](T is x){ ... }`, or `as Function is ...` for infix-callable DSL methods (`if { c } then { ... } else { ... }`). Single/trailing expression before `}` auto-returns and may omit `;` (parenthesized `||` at block start needs explicit `return`). Multiline method chaining (`expr\n\t:next()\n\t:finish()`) is supported on unclosed expressions.
  - Block-parameter shorthand: `{ (Type is name) [of Ret] ... }` (alternative to `local Function [of Ret](Type is name){ ... }`).
  - **Typed `Function` signatures & first-class method references**:
    - Function types carry optional parameter and return signatures: `Function()`, `Function(InputEvent)`, `Function of Boolean(String, Int)` (covariant return, contravariant params, compile-time call checking; bare `Function` / `Function of R` remains valid for untyped interop).
    - Instance methods (`vm:onAppInput`, `expr():method`), bare self methods (`handleClick`), `held` methods (`Math:clamp`), and constructors (`Point:init`) are all first-class `Function` values. Virtual instance methods resolve vtable dispatch once at bind time with zero extra environment allocation; overloads and trailing defaults disambiguate against an expected typed `Function(...)` signature.
    - Never-null union receivers (`MyService | Nothing`) cannot have fields or methods accessed until narrowed.
  - **Typed loader metadata** (use `[[String]]`, not `Array of Array of String`):
    - `replace [String] is namespace: ['pkg', 'sub'];`
    - `replace [[String]] is using: [...];` or `merge [[String]] is using: [...];` (subclasses of `Class` inherit `as Conditional()` + `as Loops()` via `merge`)
    - `replace [Any: Function] is castable: [Target: method];`
- **Operators**: `++ --`; `+ - * / %`; `& | ^ << >> ~`; `.` (concat); `== != < <= > >= is`; `&& || !`; `as`.
  - `x is ClassName`: runtime `instanceof` check against a class/interface/subclass with flow-sensitive type narrowing in `if`/`unless`/`&&`/early-return guards (invalidated on reassignment).
  - `expr as TargetType`: supports parameterized container targets (e.g., `val as Map[String, String]`, `val as [Int]`, `val as Array of String`).
- **Strings**: `"..."` (escapes + `{{expr}}`), `'...'` (raw), `'''...'''` (raw multiline), ```` ```...{{expr}}...``` ```` (interpolated multiline).
- **Visibility & Overrides**: none = public; `local` = private; `contained` = protected + final on members, or package-private (exact namespace) on type declarations (`contained Class`/`Partial`/`Interface`/`Enum`). `replace` mandatory on public overrides. `merge` concatenates Array/List fields or delegates methods via `(args...)`. `held` = class-scoped singleton (`ClassName:member`); `held` functions support full `Conditional`/`Loops`/`match` control flow while still forbidding instance fields/`self`.

## Imports & Resolution
```spec
merge [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'sys', as Conditional()],
	['base', 'sys', as Loops()],
	['base', 'suit', 'layout', [Node, Column, Row]],
	['base', 'scrap', '*']
];
```
- `as ClassName()` instance imports may be written standalone (`['base', 'sys', as Output()]`) or grouped inside import lists (`['specunit', [SpecUnitTest, TestScope, as Assert()]]`). Grants bare calls + `ClassName:fn(...)` as well as type/construction access.
- `['pkg', '*']` imports all classes in a namespace. Directories are organization only; `namespace` is identity.

## Control Flow (`base:sys:Conditional` & `base:sys:Loops`)
**Always use bare `Conditional` and `Loops` constructs via `as Conditional()` / `as Loops()` (inherited from `Class`!). Prefer infix notation for `as Function` control-flow methods; never mix positional and named args in parenthesized calls.**
- **Conditionals (`Conditional`)**:
  - `if { cond } then { ... }` / `if { cond } then { ... } else if { ... } then { ... } else { ... }` / `... finally { ... }` — value-yielding when both arms yield same type.
  - `unless { cond } then { ... }` / `unless { cond } then { ... } else { ... }` — negated condition.
  - `try { body } guard { (SpecError is err) of Any fallback }` — inline unwind guard.
  - `noneOf(checks: [a, b, c])` — true iff all booleans are false (short-circuits on literal arrays).
  - `match val when [ A: { ... }, [B, C]: { ... }, else: { ... } ]` (or `... default { ... }`) — enum match is exhaustiveness-checked; payload arms bind variant fields (`Enum:Variant: { (T is x) ... }`).
  - `match [ { x < 0 }: { ... }, { x == 0 }: { ... }, else: { ... } ]` — flat predicate ladder (replaces nested `if/else`).
- **Loops (`Loops` — literal closures inline to zero-alloc LLVM IR loops)**:
  - `while { cond } { body }`
  - `repeat n { ... }` — fixed count, no index.
  - `until { cond } { body }` — post-test (runs body at least once).
  - `times n { (Int is i) ... }` — `0..n-1`.
  - `range a b { (Int is i) ... }` — `[a, b)`.
  - `downto a b { (Int is i) ... }` — `[a, b]` descending.
  - `rangeStep a b s { (Int is i) ... }` — stepped range.
  - `each xs { (T is x) ... }` — generic `[T]` iteration (inlined to zero-alloc LLVM IR loops).
  - `breakLoop()` / `continueLoop()` — early exit / next-iteration control inside any `Loops` body (compile-time checked; lowers to direct LLVM `br` with per-iteration pool cleanup).
  - `forever { () of Boolean ... }` — repeats until `false`.
  - `run(loop: myLoop, control: myCtrl)` — `base:iterator:Loop` + `LoopControl`.
  - `Parallel:run(scope: s, threads: n, iterations: count, worker: { (Int is threadIndex, Int is count) ... })` (or `Parallel:runScoped(threads: n, iterations: count, worker: ...)`).
- **Target-typed shorthand initializers**: `Type is x: ()`, `Type is x: (k: v)`, `Type is x: (a, b)` omit the redundant constructor name on variables, fields, and parameter defaults (supported for classes, primitives, and `>>T<<` queues).
- **Thread-safe types & compile-time safety (`AliasingChecker`, `ThreadingChecker`)**:
  - `<<T>>`: deeply read-only reference; field reads and indexing propagate `<<...>>`; mutating methods fail to compile. Binding a mutable local to a `<<T>>` variable or field (or passing it to an escaping `<<T>>` parameter) **permanently moves** an unaliased mutable local into `<<T>>` (marking it moved until reassigned, rejecting aliased locals/fields); passing a mutable value to a **non-escaping** `<<T>>` parameter acts as a temporary scoped read-only borrow (mutable use resumes after the call, while concurrent mutation of the borrowed variable inside a callback of the same call is rejected).
  - **Local mutable aliasing & callback re-entrancy**: the compiler rejects mutating a variable inside a synchronous callback passed to that same variable (e.g. `each xs { xs:push(...); }`, `t:each { t:remove(...); }`, `t:update { t:clear(); }`), passing the same mutable variable as both receiver and argument to a mutating method (`t:merge(other: t)`), and passing overlapping mutable arguments when at least one is mutated (`pointAdd(p: p, q: p)`). Pure read-only calls (`a:isEqual(other: a)`) remain allowed.
  - `>>T<<`: thread-safe FIFO message queue (`push`, `transfer`, `pop`, `take`, `tryPop`, `tryTake`, `drain`, `close`, `isClosed`, `isEmpty`, `length`), shorthand init `()` or `(item, ...)`, bound refs `q:push` / `q:close`. `q:transfer(item: localVar)` moves an unaliased mutable local into the queue and marks `localVar` moved until reassigned.
  - `|Scalar|`: lock-free atomic scalar cell (`get`, `set`, `add`, `sub`, `cas`).
  - `||T||`: mutex-guarded shared mutable object for non-scalar types (`with(action:)` with guaranteed unlock on normal return or unwind, value-returning for any `R`, and compile-time escape checking for inline closures and statically resolved method references — allowing copy-by-value `Form`s, scalars, `String`/`Str`, simple enums, `>>T<<`, `|Scalar|`, `||U||`, and fresh unaliased objects, while rejecting `<<T>>` aliases derived from the locked value; `set(value:)`), backed by `base:sys:Locked`. Plain containers (`[T]`, `Array of T`, `Map[K, V]`) are lock-free on their owning thread; wrap them in `||T||` for shared cross-thread mutation.
  - Anonymous class: `Class [of Parent1, Parent2] { [(Type is field: outerExpr, ...)] member* }` — isolated from outer scope (only explicit thread-safe header inputs allowed), hidden from runtime reflection, directly dispatchable to `ThreadScope:spawn` / `spawnService` / `ThreadPool:forEach` / `ThreadPool:map`.
  - **Single-transfer ownership into `ThreadScope:spawn` / `spawnTyped`**: unaliased mutable locals (declared in the current scope or inside the same loop iteration) can be transferred directly into `scope:spawn(task: { ... })` without wrapping in a channel; subsequent uses in the outer scope are compile-time errors (`Use of moved variable`) until reassigned, branch moves union conservatively across `if`/`else`/`match`, and outer-loop or aliased locals are rejected at compile time.
- **Scoped region desugaring (`as`)**: `as: call(...);` or `as (T is x): call(...);` passes the rest of the block as the trailing callback arg.

## Enums & Constants Discipline
**Prefer `Enum` and `held` constants over raw strings or magic numbers.**
- **Simple / Value Enums**:
  ```spec
  Enum is Route { APPEARANCE, LOCATIONS, INTERFACE }
  Enum of String is Mime { SPEC: 'text/x-spec', JSON: 'application/json' }
  ```
  Provides `:name()`, `:ordinal()`, `:value()`, `:of(v:)`, `:values()`. Value enums also support user-defined methods while retaining `:value()` / `:of(v:)` (only payload-bearing variants trigger Enhanced/Sum-Type Enum desugaring).
- **Enhanced / Sum-Type Enums**:
  ```spec
  Enum is Result[T, E: Any] {
  	Ok(T is value),
  	Err(SpecError of E is error)
  }
  ```
  Consume with `match r when [ ... ]` for compile-time exhaustiveness and payload destructuring.
- **Centralized constants**: put shared UI labels, route IDs, keys, and numeric constants in `held` members on a dedicated `util/` class (e.g. `SpecEditStrings`, `SpecEditNumerics`) or `Enum`s — never scatter magic strings/numbers across views and viewmodels.

## Collections & Data
- **`[T]` (`List of T`) vs `Array of T` — when to use each:**
  - **`[T]` (`List of T`)** — lean, lock-free contiguous vector (`[]`, `['a', 'b']`, `push(item:)`, `get(index:)`, `get(index:, default:)`, `set(index:, item:)`, `pop()`, `length()`, `clear()`). Zero locking or `frozen` checks; `[Byte]` is a compact 1-byte buffer. **Use `[T]` by default** for single-owner sequences, hot loops, parser/compiler buffers, and typed metadata (`[[String]]`).
  - **`Array of T`** — dynamic collection (`Array()`, `Array(['a'])`, `add(item:)`, `get(index:, default:)`, `set(index:, item:)`, `removeAt(index:, default:)`, `slice(start:, end:)`, `pop(default:)`, `length()`, `clear()`, `freeze()`, `join(separator:)`, `each(action:)`, `map(transform:)`, `filter(predicate:)`, `fold(initial:, accumulate:)`, `count(predicate:)`, `any(predicate:)`). Lock-free on its owning thread (wrap in `||Array of T||` for cross-thread mutable sharing). **Use `Array of T`** when you need higher-order utilities (`join`/`each`/`map`/`filter`/`fold`/`slice`/`removeAt`) or `freeze()`. *(Note: `Array:add` with an `Array` concatenates elements — use indexed `set` on pre-sized slots for nested arrays.)*
- **`[K: V]` (`Table[K, V]`) vs `Map[K, V]` — when to use each:**
  - **`[K: V]` (`Table[K, V]`)** — lean, open-addressing hash table (`Table()`, `['k': v]`, `t['k']`, `get(key:, default:)`, `getChecked(key:)`, `set(key:, value:)`, `update(key:, default:, fn:)`, `has(key:)`, `remove(key:)`, `keys() -> [K]`, `length()`, `isEmpty()`, `each(action:)`, `clear()`, `merge(other:)`, `freeze()`). Inline key-value literals (`['a': 1]`) and `match` arm tables produce `Table`. Empty map literal `[:]` has been removed — use `Table()` or `Map()`.
  - **`Map[K, V]`** (`K` defaults to `String` via `Map[K: String, V]`; composes `Table[K, V]`): `Map()`, `Map(table: ['k': v])`, `toTable()`, `getString(key:, default:)`, `getInt`, `getFloat`, `getBool`, `get(key:, default:)`, `getChecked(key:)`, `getOrPut(key:, fallback:)`, `set(key:, value:)`, `has(key:)`, `remove(key:)`, `keys() -> Array of K`, `values()`, `sortedKeys(compare:)`, `eachSorted(compare:, action:)`, `mapValues(transform:)`, `length()`, `each(action:)`, `filter(predicate:)`, `any(predicate:)`, `count(predicate:)`.
- **Self scope type (`:`) & bounded compile-time specialization**: `:` in type position denotes the enclosing/concrete type (`Function of : is clone()`, `Function of [:] is values()`, `: is other`). Base classes and `Object` roots (such as `Enum`) can write concrete methods using `each :variants()`, `each :fields()`, `:firstVariant()`, and `BackingType`; the compiler specializes them onto concrete subclasses at compile time with zero synthesized fields and zero reflection overhead.
- **`Json`** (`['base', 'data', as Json()]`): `parseObjectText(text:) -> Map[String, Any]`, `parseArrayText(text:) -> Array of Any`, `stringify(value:) -> String`, `format(value:) -> String`.

## Application Architecture & CIMV (`ARCHITECTURE-SPEC.md`)
**Follow [ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md) (CIMV: Coordinator–Interface–Model–View) for Spec applications (GUI, TUI, CLI, and services).**
- **Interface hoisting over field hoisting**: Views never depend on concrete Coordinators and never hoist dozens of loose fields/callbacks. Views accept cohesive **Interfaces** (`coordinator/interfaces/`) grouping related emitters and intent methods.
- **Strict Pure Views (`view/`)**: Views — whether GUI/TUI trees, CLI entrypoints, or HTTP/RPC routers — are pure boundaries with **zero** business logic, **zero** `if`/`match` on domain state, **zero** loops over domain data, **zero** mutable fields, and **zero** direct domain I/O. Bind UI properties to `base:signal` emitters via `base:stitch` and wire events directly with first-class method references (`onClick: coord:save`, `onInput: coord:onAppInput`).
- **CIMV layer layout (`model/` -> `util/` -> `coordinator/interfaces/` -> `coordinator/` -> `view/`)**:
  - `model/`: pure state & domain logic; zero I/O, zero UI/transport imports.
  - `util/`: stateless helpers, persistence/host/transport adapters, `Enum`s, `held` constants.
  - `coordinator/interfaces/`: cohesive capability interfaces (`ITabsCoordinator`, `IFindReplaceCoordinator`, narrow outbound ports like `IEditorHost`, `IFileStore`).
  - `coordinator/`: owns state, `base:signal` emitters (`TextEmitter`, `BoolEmitter`, `IntEmitter`, `EnumEmitter`, `StringListEmitter`, `ListEmitter`), and all orchestration/interaction logic. Coordinators either implement interfaces directly via multiple inheritance or manage sub-Coordinators / emitter-collection sub-objects (where emitter-collection sub-objects hold emitters only and all logic stays in the Coordinator).
  - `view/`: pure external boundary; unidirectional ownership (`View -> Interface/Coordinator -> Model`; Coordinators never hold Views).
- **Fractal CIMV widgets**: complex widgets (lists, tab containers, editors) accept an `Emitter` externally (e.g., `StringListEmitter` / `Emitter of Array of T`) and pair an internal widget Coordinator + structural View.
- **Units & DPI**: in `suit`/`scrap`/`stitch`, specify sizes in points (`*Pt`), letting `Scale` (`win:scaleFactor()` = `dpi / 72.0`) and `ThemeSizes:uiScaleFactor` convert to physical pixels.

## Error Discipline & Hard Rules
- **One error currency & must-use `Result`**: `SpecError of E` across `Result` (sync expected failures), callbacks (`onError: local Function(SpecError of E is e)` — absent handler re-raises), and unwind (`Conditional:try`). Never flatten errors to `String` or store `hasError()`/`errorMessage()` on public APIs. Bare expression-statements producing a `Result[T, E]` (not returned, bound, matched, or unwrapped) are compile-time errors — handle the `Result` or explicitly discard with `expr as Void;`. The compiler computes transitive `SpecError[E]` unwind summaries across calls (`LibMetaSummary` / `UnwindAnalyzer`), surfaced in `speclsp` hover and checked by `speclint` (`unwind-guard-mismatch`, alongside CIMV rules `pure-layer-capability` and `cimv-boundary`).
- **No hardcoded limits**: use growable structures (`[T]`, `Array`, `Map`, visited sets), never fixed capacity caps.
- **Formatting**: tabs only; `:` on self-fields only when shadowed (`speclint` flags redundant `:`); never null (fallible reads take `default:`).
- **Commands**:
  - `bin/spec -i file.spec -o binary [-s dir] [-j threads] [-O level] [--lto] [--cpu arch] [--no-opt] [--clean-cache] [--link-arg flag] [--emit-llvm out.ll] [--emit-runtime out.ll] [--debug] [--quiet]`
  - `bin/specbuild <manifest.json> [build|run|bundle|install|test|lint|clean]`
  - `bin/specunit -t . [--scope surface|structure|behavior|stress|deep] [-g group:prefix]`
  - `bin/speclint .`
  - `./bootstrap.sh` (verifies self-hosting fixed point byte-for-byte)
