# Spec — AI Agent Reference

Strictly typed, class-based, never-null, tab-indented, self-hosted (`compiler/src/base/compiler/` -> LLVM IR + C OS PAL `compiler/runtime/`, converged via `./bootstrap.sh`). Memory: pure-Spec ARC (`base:sysinternal:Arc`) + thread-local claim pools (`Pool`) + 64 KiB slab cartons (`Slab`) + VM heap (`Heap`), zero GC.

## Repository Layout
- `stdlib/` (`stdlib/stdlib.json`, `stdlib/src/base/`, `stdlib/tests/`) — dependency-free stdlib (declared `namespace` IS the package; directories are organization):
  - `core`: `Any`, `Stringable`, `Class`, `Str`, `String`, `Enum`, `Mergeable`, `SpecError`, `Result` (`Ok(value)`, `Err(SpecError of E)`).
  - `sys`: `Loadable`, `AudioError`, `Conditional`, `Loops`, `Output`, `Input`, `Stderr`, `File`, `Dir`, `Path`, `Process`, `Parallel` (`run`, `runScoped`, `sync`, `syncWith`), `sys:thread` (`ThreadScope`, `Task`, `Channel`, `Flow`, `Shared`, `ReadOnly`), `Time`, `DateTime`, `Uri`, `Ansi`, `CliArgs`, `Mem`, `Buf`, `Box`, `OsDispatch`, `Introspection`, `Reflection`, `StackFrame`, `SourceLocation`, `SpinLock`, `Defer`, `Lazy`, `FileWatcher`, `Window`, `Font`, `Vulkan`, `AudioDevice`, `OpenTypeGpos`.
  - `struct`: `Array`, `Map`, `List` (`[T]`, `List of Byte` binary helpers), `Deque`, `Stack`, `HashSet`, `PriorityQueue`, `Tree`, `TreeNode`, `TreeMap`, `TreeSet`, `Sort`.
  - `iterator`: `Loop`, `LoopControl`, `LoopCallback`.
  - `math` (+ `math:crypto`): `Math`, `Sha256`, `X25519`, `ChaCha20Poly1305`, `Aes128Gcm`, `X509`, `X509Cert`.
  - `data`: `Json`, `JsonNull`, `JsonBool`, `JsonNumber`, `JsonError`.
  - `cli`, `compress`, `regex`, `unicode`: `Cli`/`CliOption`, `Crc32`/`Deflate`/`Gzip`, `Arex`/`ArexPattern`/`RegexError`, `Unicode`.
  - `net` (+ `net:tls`): `Socket`, `Url`, `Http`, `HttpRequest`, `HttpResponse`, `HttpError`, `NetError`, `TlsClient`, `TlsVerifier`, `TlsError`.
  - `audio`: `Audio` (`AudioError` lives in `base:sys`).
  - `signal`: `Emitter`, `Collector`, `TextEmitter`/`TextCollector`, `IntEmitter`/`IntCollector`, `BoolEmitter`/`BoolCollector`, `EnumEmitter`, `ListEmitter`, `SignalBag`.
  - `fabric`: 2D vector/theme rendering (`DrawContext`, `Color`, `Theme`, `ThemePreset`, `TextStyle`, fills, gradients, `AnimTrack`, `svg`).
  - `suit` (+ `suit:layout`): retained GUI runtime (`SuitApp`, `SuitWindow`, `SuitCanvas`, `SuitFont`, `InputEvent`, `KeyCode`, `KeyMod`, `MouseButton`, `FocusNav`, `LayerCompositor`, `Theme`, `Node`, `Column`, `Row`, `Stack`, `Grid`, `NavStack`, `NavRoute`, `Padding`, `Spacer`, `Align`, `Axis`, `Scale`, `Rect`, `Size`, `Constraints`).
  - `scrap`: GUI widgets (`Button`, `Label`, `TextInput`, `TextArea`, `ScrollView`, `MenuBar`, `MenuEntry`, `MenuContext`, `SelectDropdown`, `TabBar`, `TabContainer`, `Dialog`, `Panel`, `Bar`, `Slider`, `Switch`, `Checkbox`, `RadioGroup`, `ProgressBar`, `Spinner`, `Tooltip`, `Accordion`, `Draggable`, `DropTarget`, `Gripper`, `VulkanViewport`, etc.).
  - `wardrobe` (+ `wardrobe:file`, `wardrobe:highlighter`): high-level views (`CodeEditorView`, `TextView`, `TreeView`, `FileTreeView`, `ListView`, `TableView`, `Popover`, `Toast`, `FileDialog`, syntax highlighters).
  - `mold`: 3D helpers (`CubeMesh`, `SphereMesh`, `Mat4`, `SpirvBuilder`).
  - `theo` / `cleo`: terminal UI frameworks (`TheoApp`/`TheoScreen`/`Frame`/`Widget`, `Cleo` progress/sections).
- `compiler/` (`compiler/compiler.json`, `compiler/src/base/{compiler,sysinternal}/`, `compiler/runtime/`, `compiler/tests/`) — self-hosted compiler (`lexer`, `parser`, `ast`, `checker`, `ir`, `opt`, `llvm`, `pal`, `loader`, `driver`), runtime floor (`Arc`, `Slab`, `Heap`, `Pool`, `Arena`, `Intern`, `Mem`, `Introspection`, `Conditional`, `Loops`, scalar OS PAL bindings), C OS PAL, and compiler/language/negative test suites.
- `tooling/` (`tooling/tooling.json`, `tooling/src/base/tooling/`) — pure-Spec developer tooling libraries (`build`, `init`, `lint`, `lsp`, `unit`, `debug`).
- `utilities/` — `specbuild`, `specunit`, `speclint`, `specinit`, `speclsp`, `spectoolkit` (each a `<tool>/{<tool>.json, cli.json, src/, tests/}` project).
- `docs/` — language, package, tooling, and style documentation.
- `support/` — non-Spec editor/IDE plugins (`jetbrains/`, `textmate/`, `spec-kate.xml`), GDB/DAP scripts, and cross-language benchmarks.

## Grammar, Types & Metadata
- **Keywords (frozen at 9)**: `local` `contained` `replace` `merge` `held` `is` `as` `of` `return`.
- **Declaration types (not keywords)**: `Class`, `Enum`. Conversion targets of `as`: `Hex`, `Bin`, `Oct`.
- **Primitives**: `Int` `Int8` `Int16` `Int32` `Int128` `ISize` `Byte` `UInt8` `UInt16` `UInt32` `UInt64` `UInt128` `USize` `Float` `Float32` `Boolean` `Rune` `RawPtr` `Void` `Str` `String` `Function` `Any` `[T]` (`List of T`).
- **Syntax**: `<modifiers> <Type> is <name>`.
  - Class: `Class of Parent1, Parent2 is Name of T { ... }` or `Class is Name[T1, T2: Default] { ... }` (`of` before name = parents; `of` or `[...]` after name = generics).
  - Field/local: `local Int is count: 0;` (uninitialized fields must be set in `init`; `[T]` auto-initializes to `[]`).
  - Default & merged `init`: omitting `init` inherits `Class:init(Map[String, Any] is *args)`, which auto-assigns named arguments matching field names & types (`Issue(line: 42, message: 'err')`). Use `merge Function is init(Map[String, Any] is *args){ (args); ... }` to keep auto-assignment and run post-init setup; use `replace Function is init(...)` for strict typed constructors with explicit `:field: param;` assignments.
  - Method / `as Function` infix: `replace Function of Ret is name(Type is param: defaultVal){ ... }`, or `as Function is ...` for infix-callable DSL methods (`if { c } then { ... } else { ... }`). Single/trailing expression before `}` auto-returns and may omit `;` (parenthesized `||` at block start needs explicit `return`).
  - Block-parameter shorthand: `{ (Type is name) [of Ret] ... }` (alternative to `local Function [of Ret](Type is name){ ... }`).
  - **Typed loader metadata** (use `[[String]]`, not `Array of Array of String`):
    - `replace [String] is namespace: ['pkg', 'sub'];`
    - `replace [[String]] is using: [...];` or `merge [[String]] is using: [...];` (subclasses of `Class` inherit `as Conditional()` + `as Loops()` via `merge`)
    - `replace Map[Any, Function] is castable: [Target: method];`
- **Operators**: `++ --`; `+ - * / %`; `& | ^ << >> ~`; `.` (concat); `== != < <= > >= is`; `&& || !`; `as`.
- **Strings**: `"..."` (escapes + `{{expr}}`), `'...'` (raw), `'''...'''` (raw multiline), ```` ```...{{expr}}...``` ```` (interpolated multiline).
- **Visibility & Overrides**: none = public; `local` = private; `contained` = protected + final. `replace` mandatory on public overrides. `merge` concatenates Array/List fields or delegates methods via `(args...)`. `held` = class-scoped singleton (`ClassName:member`).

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
- `as ClassName()` instance imports **must** be separate entries (never `[as A(), as B()]`). Grants bare calls + `ClassName:fn(...)` as well as type/construction access.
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
  - `each xs { (String is s) ... }` — `[String]` iteration.
  - `forever { () of Boolean ... }` — repeats until `false`.
  - `run(loop: myLoop, control: myCtrl)` — `base:iterator:Loop` + `LoopControl`.
  - `Parallel:run(scope: s, threads: n, iterations: count, worker: { (Int is threadIndex, Int is count) ... })` (or `Parallel:runScoped(threads: n, iterations: count, worker: ...)`).
- **Target-typed shorthand initializers**: `Type is x: ()`, `Type is x: (k: v)`, `Type is x: (a, b)` omit the redundant constructor name on variables, fields, and parameter defaults (supported for classes and primitives).
- **Scoped region desugaring (`as`)**: `as: call(...);` or `as (T is x): call(...);` passes the rest of the block as the trailing callback arg.

## Enums & Constants Discipline
**Prefer `Enum` and `held` constants over raw strings or magic numbers.**
- **Simple / Value Enums**:
  ```spec
  Enum is Route { APPEARANCE, LOCATIONS, INTERFACE }
  Enum of String is Mime { SPEC: 'text/x-spec', JSON: 'application/json' }
  ```
  Provides `:name()`, `:ordinal()`, `:value()`, `:of(v:)`, `:values()`. Do NOT add methods to a value enum if you need `:value()` (methods trigger Enhanced Enum desugaring).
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
- **`[T]` (`List of T`)**: `[]`, `['a', 'b']`, `push(item:)`, `get(index:)`, `set(index:, item:)`, `pop()`, `length()`, `clear()` (for `join`/`each`/`map`/`filter`/`fold`, use `Array of T`).
- **`Array of T`**: `Array()`, `Array(['a'])`, `add(item:)`, `get(index:, default:)`, `set(index:, item:)`, `removeAt(index:, default:)`, `slice(start:, end:)`, `pop(default:)`, `length()`, `clear()`, `join(separator:)`, `each(action:)`, `map(transform:)`, `filter(predicate:)`, `fold(initial:, accumulate:)`, `count(predicate:)`, `any(predicate:)`. *(Note: `Array:add` with an `Array` concatenates elements — use indexed `set` on pre-sized slots for nested arrays.)*
- **`Map[K, V]`** (`K` defaults to `String` via `Map[K: String, V]`): `[:]`, `['k': v]`, `getString(key:, default:)`, `getInt`, `getFloat`, `getBool`, `get(key:, default:)`, `getChecked(key:)`, `set(key:, value:)`, `has(key:)`, `remove(key:)`, `keys()`, `length()`, `each(action:)`, `filter(predicate:)`, `any(predicate:)`, `count(predicate:)`.
- **`Json`** (`['base', 'data', as Json()]`): `parseObjectText(text:) -> Map[String, Any]`, `parseArrayText(text:) -> Array of Any`, `stringify(value:) -> String`, `format(value:) -> String`.

## UI Architecture & Composition (`suit`/`scrap`/`wardrobe` & `theo`)
- **Composition over monoliths**: break views into small, focused view classes and private `local Function of Node` (or `Widget` for Theo) builder helpers so `build()` / `ui()` stays a flat declarative layout tree (`Column`, `Row`, `Stack`, `Grid`, `Padding`, `NavStack`, `Panel`, `ScrollView`).
- **MVVM separation (`model/` -> `util/` -> `vm/` -> `view/`)**:
  - `model/`: pure state & domain logic; zero I/O, zero UI imports.
  - `util/`: stateless helpers, persistence, `Enum`s, `held` constants.
  - `vm/`: owns state, `base:signal` emitters (`TextEmitter`, `BoolEmitter`, `IntEmitter`, `EnumEmitter`, `ListEmitter`), and user intent methods.
  - `view/`: pure UI composition; zero business logic or direct I/O; bind reactive updates with `SignalBag:track(slot:, emitter:, collector:)` and hoist actions to VM (`onClick: { vm:save(); }`).
- **Units & DPI**: in `suit`/`scrap`, specify sizes in points (`*Pt`), letting `Scale` (`win:scaleFactor()` = `dpi / 72.0`) and `ThemeSizes:uiScaleFactor` convert to physical pixels.

## Error Discipline & Hard Rules
- **One error currency**: `SpecError of E` across `Result` (sync expected failures), callbacks (`onError: local Function(SpecError of E is e)` — absent handler re-raises), and unwind (`Conditional:try`). Never flatten errors to `String` or store `hasError()`/`errorMessage()` on public APIs.
- **No hardcoded limits**: use growable structures (`[T]`, `Array`, `Map`, visited sets), never fixed capacity caps.
- **Formatting**: tabs only; `:` on self-fields only when shadowed (`speclint` flags redundant `:`); never null (fallible reads take `default:`).
- **Commands**:
  - `bin/spec -i file.spec -o binary [-s dir] [-j threads] [--release|--prod] [--cpu arch] [--no-opt] [--clean-cache] [--link-arg flag] [--emit-llvm out.ll] [--emit-runtime out.c] [--debug] [--quiet]`
  - `bin/specbuild <manifest.json> [build|run|bundle|install|test|lint|clean]`
  - `bin/specunit -s bin/spec -t compiler/tests -t stdlib/tests -t utilities`
  - `bin/speclint -t compiler -t stdlib -t tooling -t utilities -t examples`
  - `./bootstrap.sh` (verifies self-hosting fixed point byte-for-byte)
