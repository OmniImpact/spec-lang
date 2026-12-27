[Documentation](../README.md) > **Standard Packages**

# Spec Standard Library Packages

This document details the standard library packages available in the Spec runtime.

---

## Package Summary

| Package | Key Types & Functions | Description |
|---|---|---|
| **`base:core`** | `Any`, `Object`, `Class`, `Partial`, `Interface`, `Enum`, `Stringable`, `Equatable`, `Comparable`, `Str`, `String`, `SpecError`, `Result` (`Form` via `plugins/specobj/`) | The root lattice, value contracts, `Str`/`String`, enums, `Result` ADTs, and structured errors. |
| **`base:math`** | `Math` (`round`, `floor`, `ceil`, `toInt`, `toFloat`, `sqrt`, `pow`, `log`, `log2`, `sin`, `cos`, `tan`, `atan2`, `random`, `fastRandom`, `abs`, `min`, `max`, `clamp`), `Vector`, `Matrix`, `Stats` | Math primitives, linear algebra, statistics, conversions, and transcendental functions. |
| **`base:math:crypto`** | `Sha1`, `Sha256`, `Sha512`, `Pbkdf2`, `Ed25519`, `X25519`, `P256`, `ChaCha20Poly1305`, `Aes128Gcm`, `Aes256Gcm`, `Base64Url`, `Jwt`, `Pem`, `X509`, `X509Cert`, `CryptoRandom`, `CryptoError` | Pure-Spec cryptographic primitives, AEAD ciphers, JWT, and X.509 DER/PEM/CA chain verification. |
| **`base:struct`** | `Array` (`length`, `get`, `set`, `add`, `pop`, `removeAt`, `slice`, `clear`, `indexOf`, `join`, `isEmpty`, `each`, `map`, `fold`, `filter`, `count`, `any`, `arr[i]`) · `Map` (`get*`, `set`, `has`, `remove`, `keys`, `length`, `each`, `filter`, `any`, `count`, literals, `m[k]`) · `List` (`[T]`, `push`, `appendBytes`, `appendRange`, `slice`, `pushU16BE/U32BE/U32LE`, `readU16BE/U32BE/U32LE`) · `Deque` · `Stack` · `HashSet` · `PriorityQueue` · `Tree` · `TreeMap` · `TreeSet` · `Sort` | Generic collections, binary byte-buffer helpers, trees, and functional combinators (wrap in `\|\|T\|\|` for cross-thread mutation). |
| **`base:iterator`** | `Loop`, `LoopControl`, `LoopCallback` | The decoupled iteration abstractions the runners drive. |
| **`base:data`** | `Json`, `JsonMapper`, `JsonModel`, `JsonMapOptions`, `JsonNull`, `JsonBool`, `JsonNumber`, `JsonError`, `Csv`, `Xml`, `XmlNode`, `XmlError`, `BinaryCodable`, `BinaryCodecRegistry`, `BinaryReader`, `BinaryWriter`, `BinaryError`, `AppConfig`, `ToolchainConfig` | JSON/CSV/XML parsers & serializers, object mapping, binary codecs, and app/toolchain config. |
| **`base:cli`** | `Cli`, `CliOption` | Declarative command-line argument and flag parser. |
| **`base:compress`** | `Crc32`, `Deflate`, `Gzip`, `CompressError` | Pure-Spec streaming CRC32, DEFLATE, and Gzip compression/decompression. |
| **`base:regex`** | `Arex`, `ArexPattern`, `RegexError` | Pure-Spec regular expression engine with `SpecError of RegexError` reporting. |
| **`base:unicode`** | `Unicode` | Unicode codepoint classification and case/UTF-8 helpers. |
| **`base:signal`** | `Emitter`, `Collector`, `TextEmitter`/`IntEmitter`/`FloatEmitter`/`BoolEmitter`/`EnumEmitter`/`ListEmitter`, `SignalBag` | Reactive pub/sub emitters, typed collectors, and keyed lifecycle tracking. |
| **`base:net`** | `Socket`, `UdpSocket`, `UdpPacket`, `Url`, `Http`, `HttpServer`, `HttpRouter`, `HttpMiddleware`, `HttpRequest`, `HttpResponse`, `HttpError`, `WebSocket`, `WsHub`, `WsMessage`, `WsOpcode`, `FtpClient`, `FtpServer`, `NetError`, `base:net:tls` (`TlsClient`, `TlsServer`, `TlsServerSession`, `TlsVerifier`, `TlsError`) | Cross-platform TCP/UDP sockets, pure-Spec TLS 1.3 (`AES-128-GCM` & `ChaCha20-Poly1305`), HTTP client/server/router, WebSockets, and FTP. |
| **`base:theo`** | `TheoApp`, `TheoScreen`, `Frame`, `Widget`, `Grid`, `Row`, `Col`, `Panel`, `Button`, `TextInput`, `TextArea`, `CodeTextArea`, `ListView`, `Dropdown`, `Overlay`, `TheoTheme` | Retained + reactive terminal UI framework. |
| **`base:cli:cleo`** | `Cleo`, `CleoTheme`, `CleoSection`, `CleoSlot`, `CleoSlotKind`, `CleoSurfaceState`, `CleoColor`, `CleoWidth`, `CleoImage`, `BorderStyle`, `ThrobberShape`, `ThrobberEffect`, `TitlePlacement` | Thread-safe themed CLI/terminal UI framework with typed slot handles and reactive `base:signal` bindings. |
| **`base:fabric`** | `DrawContext`, `Color`, `Theme`, `ThemePreset`, `TextStyle`, fills, gradients, `AnimTrack`, `base:fabric:svg` (`SvgAsset`, `SvgDoc`, `SvgImage`, `SvgRenderer`) | 2D vector, text, SVG, animation, and theme rendering engine. |
| **`base:fiber`** | `FiberTarget`, `FiberBlend`, `FiberBlit`, `FiberFilter`, `RenderQuality` | Low-level pure-Spec ARGB8888 pixel blending, blitting, and filtering primitives backing `base:loom` and `base:fabric`. |
| **`base:loom`** | `LoomRect`, `LoomLine`, `LoomCurve`, `LoomPolygon`, `LoomShadow` | Low-level pure-Spec 2D geometry rasterizers with Active Edge Table, SIMD spans, and SDF shadows. |
| **`base:suit`** | `SuitApp`, `SuitWindow`, `SuitCanvas`, `SuitFont`, `InputEvent`, `KeyCode`, `KeyMod`, `FocusNav`, `LayerCompositor`, `Theme`, `base:suit:layout` (`Node`, `Column`, `Row`, `Stack`, `Grid`, `NavStack`, `Padding`, `Spacer`, `Align`, `Scale`, `Size`, `Rect`, `Constraints` as `Form`s) | Retained desktop GUI runtime, windowing/input/DPI PAL, and declarative layout engine. |
| **`base:scrap`** | `Button`, `Clickable`, `Label`, `TextInput`, `TextArea`, `ScrollView`, `MenuBar`, `MenuEntry`, `SelectDropdown`, `TabBar`, `Dialog`, `Panel`, `Slider`, `Switch`, `Checkbox`, `RadioGroup`, `ProgressBar`, `Spinner`, `Tooltip`, `VulkanViewport`, etc. | Composable desktop GUI widget library over `base:suit` and `base:fabric`. |
| **`base:stitch`** | `SuitView`, `StitchBind`, reactive `Button`, `Clickable`, `Checkbox`, `TextInput`, `Label`, `ProgressBar`, `TabBar`, `Accordion`, `Dialog`, `Chart` + layer wrappers, etc. | Declarative reactive widget wrappers binding `base:signal` emitters to `base:scrap`, `base:chart`, and `base:suit`. |
| **`base:wardrobe`** | `AboutDialog`, `RecentDocumentsView`, `CodeEditorView`, `TextView`, `MarkdownView`, `TreeView`, `FileTreeView`, `ListView`, `TableView`, `Popover`, `Toast`, `base:wardrobe:file` (`FileDialog`, `FileBrowserView`), `base:wardrobe:canvas`, `base:wardrobe:terminal` (`TerminalView`), `base:wardrobe:highlighter` | High-level composite desktop views, file dialogs/browser, terminal emulator, canvas, and syntax highlighters. |
| **`base:chart`** | `Chart`, `ChartSeries`, `ChartLegend`, `ChartAnnotation`, `ChartThreshold`, `ChartViewport`, `IChartLayer`, `base:chart:layer` (`GridLayer`, `AnnotationLayer`), `base:chart:layer:graph` (`LineLayer`, `StackedLineLayer`, `BarLayer`, `ArcGaugeLayer`) | Layered, theme-aware, reactive vector chart widget with crosshair and tooltip overlay. |
| **`base:mold`** | `CubeMesh`, `SphereMesh`, `Mat4`, `SpirvBuilder` | 3D mesh, matrix math, and SPIR-V shader builder helpers for Vulkan viewports. |
| **`base:text`** | `TextEdit`, `PatchHunk`, `Patch` | 1-based line/0-based col text edits and unified diff generation, parsing, and application. |
| **`base:lint`** | `SpecLintOverrides`, `LintOverride`, `LintRuleId`, `LintTarget` | In-source lint override declarations consumed by `speclint` and `base:tooling:lint`. |
| **`base:media`** | `MediaRegistry`, `MediaImage`, `MediaImageCache`, `MediaStream` | Opt-in third-party image, audio, and video decoding (`stb_image`, `miniaudio`, `ffmpeg` including `"external": true` sidecar `libs/`). |
| **`base:audio`** | `Audio` (`open`, `write`, `drain`, `close`, `isOpen`), `AudioEffect`, `AudioEffectStack`, `AudioWsola`, `PitchShiftEffect`, `PlaybackSpeedEffect` (`AudioError` lives in `base:sys`) | Cross-platform raw PCM audio playback and DSP effects. |
| **`base:sys`** | `Loadable`, `AudioError`, `Conditional` (`if`, `unless`, `try`, `noneOf`, `match`), `Loops` (`while`, `loop`, `repeat`, `until`, `times`, `range`, `downto`, `rangeStep`, `each`, `forever`, `run`), `Output`, `Stderr`, `Input`, `File`, `Dir`, `Path`, `IpcChannel`, `Time`, `DateTime`, `Uri`, `OsDispatch`, `Box`, `Mem`, `Buf`, `CliArgs`, `AudioDevice`, `Ansi`, `Process`, `Parallel`, `SpinLock`, `Defer`, `Lazy`, `FileWatcher`, `Window`, `Font`, `Vulkan`, `SyncQueue`, `Locked`, `base:sys:thread` (`ThreadScope`, `Task`, `TaskWorker`, `ServiceWorker`, `ServiceHandle`, `ThreadControl`, `ThreadPool`, `Mutex`, `ItemVisitor`, `ItemMapper`, `QueueHandler`, `ThreadPriority`, `ThreadError`, `RowSlice`), `SourceLocation`, `StackFrame` | Control-flow providers, system I/O, IPC, CSPRNG, structured concurrency, timing, paths, OS dispatch, and windowing/font/Vulkan wrappers over `base:sysinternal`. |

Full API reference by package below.

## Table of Contents
1. [`base:core`](#1-basecore)
2. [`base:math` & `base:math:crypto`](#2-basemath)
3. [`base:struct`](#3-basestruct)
4. [`base:iterator`](#4-baseiterator)
5. [`base:sys`](#5-basesys)
6. [String Inspection Primitives](#6-string-inspection-primitives)
7. [`base:data`, `base:cli`, `base:compress`, `base:regex`, `base:unicode`](#7-data-cli-compression-regex--unicode)
8. [`base:signal`, `base:net`, `base:audio`](#8-signals-networking--audio)
9. [`base:theo` & `base:cli:cleo` (Terminal UI)](#9-terminal-ui-basetheo--baseclicleo)
10. [`base:fabric`, `base:suit`, `base:scrap`, `base:wardrobe`, `base:mold` (Desktop GUI & 3D)](#10-desktop-gui--3d-basefabric-basesuit-basescrap-basewardrobe-basemold)

---

## Package-author guidance: type vs instance imports

Consumers import your classes in one of two forms, and the shape of your
API decides which they should use:

- **Stateful handles** (`File`, `Input`, `InputHandler`) — consumers
  construct them with `X:init(...)` and hold the instance; ship a
  **type-import** surface (`['your', 'pkg', X]`).
- **Services and namespaces** (`Output`, `Stderr`, `Math`, `Process`) —
  stateless or runtime-managed; consumers instance-import them
  (`['your', 'pkg', as X()]`) and call members through the class-name
  prefix. Keep these classes field-less so the dispatch allocates nothing.
- **Stateful services** — a class with fields can also be instance-imported
  with literal constructor arguments (`as Connection(host: "db")`); each
  importing-class instance then owns one. Design `init` for it.


## 1. `base:core`

The root class lattice (`stdlib/src/base/core/`): `Any`, `Object`, `Class`, `Partial`, `Interface`, `Enum`, `Stringable`, `Equatable`, `Comparable`, `Str`, `String`, `Mergeable`, `SpecError`, and `Result[T, E]` (`Loadable` lives in `base:sys`; `Form` is registered by `plugins/specobj/`).

- **Use cases**: Root contract (`toString()`, `typeName()`, `init()`), value/sum-type enums (`Enum`), and structured error transport (`Result` + `SpecError`).

```spec
Enum is ParseOutcome {
	Ok(Int is value),
	Failed(String is reason)
}

local ParseOutcome is out: ParseOutcome:Ok(value: 42);
match out when [
	ParseOutcome:Ok:     { (Int is value) line("Parsed: {{value}}"); },
	ParseOutcome:Failed: { (String is reason) line("Error: {{reason}}"); }
]
```

---

## 2. `base:math`

Importing:
```spec
replace [[String]] is using: [
	['base', 'math']
];
```

### Rounding & Flooring

- **`Math:round(Float is value) -> Float`**:
  Rounds a floating point number to the nearest integer value.
  ```spec
  local Float is r: Math:round(value: 3.7); # 4.0
  ```

- **`Math:floor(Float is value) -> Float`**:
  Returns the largest integer value less than or equal to `value`.
  ```spec
  local Float is f: Math:floor(value: 3.7); # 3.0
  ```

- **`Math:ceil(Float is value) -> Float`** / **`Math:ceiling(Float is value) -> Float`**:
  Returns the smallest integer value greater than or equal to `value`.
  ```spec
  local Float is c: Math:ceil(value: 3.2); # 4.0
  ```

### Random Number Generation

- **`Math:random() -> Float`**:
  Generates pseudo-random double precision floating point numbers seeded with high-resolution epoch time in the range `[0.0, 1.0)`.
  ```spec
  local Float is r: Math:random();
  ```

- **`Math:random(min: Float, max: Float) -> Float`**:
  Generates a pseudo-random floating point number in `[min, max)`.
  ```spec
  local Float is roll: Math:random(min: 1.0, max: 6.0);
  ```

### Pure Spec Math Primitives
Implemented in pure Spec (`stdlib/src/base/math/Math.spec`):

- **`Math:abs(Float is value) -> Float`**: Returns the absolute value of a number.
- **`Math:min(Float is a, Float is b) -> Float`**: Returns the minimum of two values.
- **`Math:max(Float is a, Float is b) -> Float`**: Returns the maximum of two values.
- **`Math:clamp(Float is val, Float is minVal, Float is maxVal) -> Float`**: Clamps `val` to `[minVal, maxVal]`.

### `base:math:crypto` (`stdlib/src/base/math/crypto/`)
Pure-Spec cryptographic primitives (`Sha256`, `X25519`, `ChaCha20Poly1305`, `Aes128Gcm`, `X509`, `X509Cert`) backing `base:net:tls` and general hashing/AEAD use cases.

```spec
local List of Byte is digest: Sha256:digest(data: 'hello':toBytes());
```

---

## 3. `base:struct`

Importing:
```spec
replace [[String]] is using: [
	['base', 'struct', Array],
	['base', 'struct', Map]
];
```

### `base:struct:Array`
A dynamic, auto-resizing array container (`stdlib/src/base/struct/Array.spec`).

#### Literal Initialization
```spec
local Array of String is fruits: Array(["Apple", "Banana", "Cherry"]);
local Array of Int is primes: Array([2, 3, 5, 7]);
```

#### Methods

- **`length() -> Int`**:
  Returns the count of elements.
  ```spec
  local Int is count: fruits:length();
  ```

- **`get(Int is index) -> Any`**:
  Fetches the item at index `index`. Alternatively, use bracket indexing `fruits[index]`.
  ```spec
  local String is item: fruits:get(index: 0);
  local String is same: fruits[0];
  ```

- **`set(Int is index, Any is item)`**:
  Replaces the element at zero-based `index` with `item`. Alternatively, use bracket assignment `fruits[index]: item;`.
  ```spec
  fruits:set(index: 0, item: "Apple");
  fruits[1]: "Banana";
  ```

- **`add(item: Any)` / `push(item: Any)`**:
  Appends an element to the dynamic array. Supports single items or array batches:
  ```spec
  fruits:add(item: "Mango");
  fruits:add(["Orange", "Grape"]);
  ```

- **`isEmpty() -> Boolean`** *(Pure Spec)*:
  Returns `true` if the array contains 0 elements, `false` otherwise.
  ```spec
  local Boolean is empty: fruits:isEmpty();
  ```

- **`pop(Any is default) -> Any`**:
  Removes and returns the last element from the array, or returns `default` if the array is empty.
  ```spec
  local String is lastItem: fruits:pop(default: "");
  ```

- **`removeAt(Int is index, Any is default) -> Any`**:
  Removes and returns the element at `index`, shifting subsequent elements left. Returns `default` if `index` is out of bounds.
  ```spec
  local String is removed: fruits:removeAt(index: 1, default: "");
  ```

- **`slice(Int is start, Int is end) -> Array`**:
  Returns a new array containing elements from `start` (inclusive) to `end` (exclusive).
  ```spec
  local Array of String is subset: fruits:slice(start: 0, end: 2);
  ```

- **`clear()`**:
  Clears all elements from the array.
  ```spec
  fruits:clear();
  ```

- **`indexOf(String is search, Int is default) -> Int`**:
  Returns the index of the first matching string element, or `default` if not found.
  ```spec
  local Int is idx: fruits:indexOf(search: "Apple", default: -1);
  ```

- **`each(Function is action)`**:
  Iterates through each element in the array, invoking `action` with the item.
  ```spec
  fruits:each(action: { (String is item)
  	line(item);
  });
  ```

- **`any(Function is predicate) -> Boolean`**:
  Returns `true` if any element satisfies the `predicate`.
  ```spec
  local Boolean is hasApple: fruits:any(predicate: { (String is item) of Boolean
  	return item is "Apple";
  });
  ```

- **`count(Function is predicate) -> Int`**:
  Counts how many elements satisfy the `predicate`.
  ```spec
  local Int is count: fruits:count(predicate: { (String is item) of Boolean
  	return item:startsWith(prefix: "A");
  });
  ```

- **`filter(Function is predicate) -> Array`**:
  Returns a new array containing all elements that satisfy the `predicate`.
  ```spec
  local [String] is filtered: fruits:filter(predicate: { (String is item) of Boolean
  	return item:startsWith(prefix: "A");
  });
  ```

- **`map(Function is transform) -> Array`**:
  Transforms each element in the array using `transform`, returning a new mapped array.
  ```spec
  local [Int] is nums: [1, 2, 3, 4];
  local [Int] is doubled: nums:map(transform: { (Int is x) of Int
  	return x * 2;
  });
  ```

- **`fold(Any is initial, Function is accumulate) -> Any`**:
  Reduces all elements of the array to a single accumulated value starting from `initial`.
  ```spec
  local Int is sum: nums:fold(initial: 0, accumulate: { (Int is acc, Int is x) of Int
  	return acc + x;
  });
  ```

- **`join(String is separator) -> String`**:
  Joins all string elements in the array using `separator`.
  ```spec
  local String is csv: fruits:join(separator: ", ");
  ```

---

### `base:struct:Map`
A thread-safe, dynamically growing FNV-1a key-value hash table container (starting at 8 buckets and doubling on load) supporting `String`, `Int`, `Float`, `Boolean`, and arbitrary object key and value types (`stdlib/src/base/struct/Map.spec`).

#### Literal Initialization & Bracket Syntax
Maps can be initialized with inline map literals and accessed via bracket notation:

```spec
# Map literal
local Map of Int is scores: ["alice": 95, "bob": 88];

# Empty map literal
local Map of String is cache: [:];

# Bracket indexing (R-value)
local Int is aScore: scores["alice"];

# Bracket assignment (L-value)
scores["charlie"]: 100; # Inserts new key-value pair
scores["alice"]: 98;   # Updates existing entry
```

#### Methods

- **`getString(String is key, String is default) -> String`**:
  Looks up a key. If found, returns its string value; otherwise returns the provided default.
  ```spec
  local String is username: args:getString(key: "user", default: "Guest");
  ```

- **`getInt(String is key, Int is default) -> Int`**:
  Looks up a key and returns its `Int` value, or `default` if absent.

- **`getFloat(String is key, Float is default) -> Float`**:
  Looks up a key and returns its `Float` value, or `default` if absent.

- **`getBool(String is key, Boolean is default) -> Boolean`**:
  Looks up a key and returns its `Boolean` value, or `default` if absent.

- **`get(String is key, Any is default) -> Any`**:
  Looks up a key and returns its typed object or primitive value, or `default` if absent.

- **`set(String is key, Any is value)`**:
  Sets or updates the value associated with `key`.
  ```spec
  symbolTable:set(key: "count", value: "10");
  classRegistry:set(key: "User", value: userClass);
  ```

- **`has(String is key) -> Boolean`**:
  Returns `true` if the key exists in the map, `false` otherwise.
  ```spec
  local Boolean is exists: symbolTable:has(key: "count");
  ```

- **`remove(String is key) -> Boolean`**:
  Removes the key from the map. Returns `true` if the key was found and removed, `false` otherwise.
  ```spec
  local Boolean is ok: symbolTable:remove(key: "count");
  ```

- **`keys() -> Array of String`**:
  Returns an array of all keys stored in the map.
  ```spec
  local Array of String is allKeys: symbolTable:keys();
  ```

- **`length() -> Int`**:
  Returns the number of key-value pairs stored in the map.
  ```spec
  local Int is count: symbolTable:length();
  ```

- **`each(Function is action)`**:
  Iterates through each entry in the map, invoking `action` with `(key, value)`.
  ```spec
  scores:each(action: { (String is name, Int is score)
  	line("Student: {{name}} => {{score}}");
  });
  ```

---

## 4. `base:iterator`

Importing:
```spec
replace [[String]] is using: [
	['base', 'iterator']
];
```

The iterator package decouples iteration state and termination logic from loop execution bodies. The loop CONSTRUCTS (the `Loops` provider) live in `base:sys` beside the conditional — see package 5.

### `base:iterator:Loop` (`stdlib/src/base/iterator/Loop.spec`)
Base class for iterator implementations:
- **`evaluate() -> Boolean`**: Evaluated before each step. Returns `true` to continue, `false` to end.
- **`iteration(LoopControl is control) -> Boolean`**: Executes a single step.

### `base:iterator:LoopControl` (`stdlib/src/base/iterator/LoopControl.spec`)
Controls loop continuation and completion triggers:
- **`stop()`**: Halts iteration.
- **`isStopped() -> Boolean`**: Whether a halt was requested.
- **`complete()`**: Fires the completion callback registered at init.

---

## 5. `base:sys`

Importing:
```spec
replace [[String]] is using: [
	['base', 'sys']
];
```

The system package: the control-flow providers (the conditional and the loop constructs — same-name wrappers over their `base:sysinternal` floors), the console/file/terminal surfaces, process execution, timing, and parallelism.

### `base:sys:Conditional` (`stdlib/src/base/sys/Conditional.spec`)
The conditional provider — served bare through the as-import (`['base', 'sys', as Conditional()]`, inherited by subclasses of `Class`):
- **`if { cond } then { ... }`** / **`if { cond } then { ... } else if { ... } then { ... } else { ... }`** / **`... finally { ... }`**: Single-branch, chained `else if`, two-branch (value-yielding when both arms unify), and `finally` forms (parenthesized calls `if(check:, then:, else:, finally:)` are also supported).
- **`unless { cond } then { ... }`** / **`unless { cond } then { ... } else { ... }`**: Negated condition form.
- **`try { body } guard { (SpecError is err) of Any fallback }`**: Inline `SpecError` unwind guard.
- **`noneOf(checks: [...])`**: Returns `true` iff every boolean in `checks` is `false` (literal arrays inline to short-circuiting C `&&` checks).
- **`match val when [ ... ]`** (with optional **`default { ... }`**): The arm-table dispatch — a map literal whose keys are held-member references (an array key matches several) and whose values are the arm bodies; `else` names the fallback. Literal tables lower at compile time (exhaustiveness-checked for value-yielding matches over enum subjects); a runtime-built Map flows to the held dispatch scan (string keys, `else` fallback).
- **`match [ ... ]` — the predicate table**: omitting the subject makes the keys closures and the first that holds runs its arm — the else-if ladder without the pyramid. The value form requires `else`; compile-time only (a runtime map can neither preserve scan order nor carry closure keys).

### `base:sys:Loops` (`stdlib/src/base/sys/Loops.spec`)
The loop provider — served bare through the as-import (`['base', 'sys', as Loops()]`, inherited by subclasses of `Class`):
- **`while { cond } { ... }`** (or `while(evaluate:, iteration:)`): The bare predicate loop; inlines directly to native LLVM IR basic blocks with zero closures and zero heap allocations for literal closures.
- **`repeat n { ... }`**: Executes the worker `n` times.
- **`until { cond } { ... }`**: The body-always-runs-once form (do-while).
- **`times n { (Int is i) ... }`, `range start end { (Int is i) ... }`, `downto start end { (Int is i) ... }`, `rangeStep start end step { (Int is i) ... }`**: Indexed range loops passing each `Int` index to the worker block.
- **`each list { (String is s) ... }`**: Iterates `[String]` elements in order.
- **`forever { () of Boolean ... }`**: Repeats until the block returns `false`.
- **`Loops:run(Loop is loop, LoopControl is control)`**: Decoupled `base:iterator:Loop` runner.

### `Output:line` / `Output:consOut`
Writes a string representation of an expression to standard output: `line` follows it with a newline; `consOut` writes inline and flushes. The console functions are named `consOut`/`consIn` so the generic I/O verbs (`read`/`write`) stay unambiguous for File under the merged as-import scope:

```spec
line("Text message");
line("Result: " . (10 + 20));
consOut("no newline");
```

### `Input:consIn`
Registers an input handler for interactive console entries — the console-in half of the console I/O pair (`consOut`/`consIn`):

```spec
Class is InputExample{
	replace Function is init(Map of String is args){
		consIn(handler);
	}
}
```

### File Operations
Available via `base:sys:File` (`stdlib/src/base/sys/File.spec`):

- **`File:fileRead(path: String, default: String) -> String`**:
  Reads the full contents of the file at `path`. If reading fails or the file does not exist, returns `default`.
  ```spec
  local String is content: fileRead(path: "main.spec", default: "");
  ```
- **`File:fileWrite(path: String, content: String) -> Boolean`**:
  Writes string content to disk at `path`. Returns `true` on success, `false` on failure.
  ```spec
  local Boolean is ok: fileWrite(path: "out.c", content: generatedCode);
  ```
- **`File:fileExists(path: String) -> Boolean`**:
  Checks if a file exists on disk.
  ```spec
  local Boolean is exists: fileExists(path: "main.spec");
  ```
- **`File:fileRemove(path: String) -> Boolean`**:
  Deletes the file at `path` from disk. Returns `true` on success, `false` otherwise.
  ```spec
  local Boolean is removed: fileRemove(path: "/tmp/temp.c");
  ```

### `Ansi:terminalWidth` / `Ansi:terminalHeight`
- `Ansi:terminalWidth() -> Int` — console width in columns; `0` when stdout is not a terminal.
- `Ansi:terminalHeight() -> Int` — console height in rows; `0` when stdout is not a terminal.

Detection order: `ioctl(TIOCGWINSZ)`, then the `COLUMNS`/`LINES` environment variables, then built-in defaults (78/24). The zero-when-piped contract lets programs fall back to explicit defaults under redirection and in CI.

### `base:sys:Process` (`stdlib/src/base/sys/Process.spec`)
Provides external process execution and operating system invocation:

- **`Process:execute(command: String, args: Array of String) -> Int`**:
  Executes an external system command with arguments and returns the process exit status code (`0` for success).
  ```spec
  local Int is code: Process:execute(command: "gcc", args: ["--version"]);
  ```
- **`Process:getPid() -> Int`**:
  Returns the operating system process identifier (PID) of the current running process.

### `base:sys:OsDispatch` (`stdlib/src/base/sys/OsDispatch.spec`)
Base class for OS-specific value dispatch (`linux()`, `macos()`, `windows()`):
- **`value() -> String`**: Returns the overridden string for the current host OS (`Process:osName()`).
- **`forOs(String is os) -> String`**: Returns the overridden string for an explicit target OS name (`'linux'`, `'macos'`, or `'windows'`).
- **`getOsBlock(Boolean is separatePosix: false) -> String`**: Joins the OS-specific strings inside `#if defined(_WIN32)` / `#elif defined(__APPLE__) && defined(__MACH__)` / `#else` / `#endif` blocks.

### `base:sys:SourceLocation` (`stdlib/src/base/sys/SourceLocation.spec`)
Encapsulates source file provenance, line numbers, and column offsets (`Form`):
- `SourceLocation(file: String, line: Int, col: Int, length: Int)`
- `loc:file -> String`
- `loc:line -> Int`
- `loc:col -> Int`
- `loc:length -> Int`
- `loc:toString() -> String` (e.g. `"Player.spec:42:15"`)

### `base:sys:StackFrame` (`stdlib/src/base/sys/StackFrame.spec`)
Represents a call frame in a runtime call stack or debugging trace (`Form`):
- `StackFrame(location: SourceLocation, className: String, methodName: String)`
- `frame:location -> SourceLocation`
- `frame:className -> String`
- `frame:methodName -> String`
- `frame:toString() -> String` (e.g. `"Player:takeDamage (Player.spec:42:15)"`)

---

### Process Introspection
- `Process:clockMs() -> Int` — monotonic wall-clock milliseconds (measure elapsed time as a difference of two calls).
- `Process:peakMemoryKb() -> Int` — peak resident set size in kilobytes (`getrusage`), `0` when unavailable.
- `Process:threadCount() -> Int` — hardware thread / logical CPU count for the host machine, `1` when unavailable.

## 6. String Inspection Primitives

Strings in Spec provide built-in methods for lexical scanning, text transformation, and parsing:

- **`str:length() -> Int`**: Returns the character count of the string.
- **`str:charAt(index: Int, default: String) -> String`**: Returns a single-character string at the zero-based index, or `default` if the index is out of bounds.
- **`str:substring(start: Int, end: Int) -> String`**: Returns the substring between `start` (inclusive) and `end` (exclusive).
- **`str:indexOf(search: String, default: Int) -> Int`**: Finds the first occurrence of `search`, or returns `default` if not found.
- **`str:isDigit() -> Boolean`**: Returns `true` if the string is non-empty and contains only numeric digits (`0`-`9`).
- **`str:isAlpha() -> Boolean`**: Returns `true` if the string is non-empty and contains ASCII letters or underscores (`_`).
- **`str:isWhitespace() -> Boolean`**: Returns `true` if the string is non-empty and contains only whitespace characters (` `, `\t`, `\n`, `\r`).
- **`str:lines() -> Array of String`**: Splits the string on newline boundaries (`\n`, `\r\n`), returning an array of lines.
- **`str:startsWith(prefix: String) -> Boolean`**: Returns `true` if the string begins with `prefix`.
- **`str:endsWith(suffix: String) -> Boolean`**: Returns `true` if the string ends with `suffix`.
- **`str:contains(needle: String) -> Boolean`**: Returns `true` if `needle` appears anywhere within the string.
- **`str:replaceAll(search: String, replacement: String) -> String`**: Returns a new string with all occurrences of `search` replaced by `replacement`.
- **`str:split(delimiter: String) -> Array of String`**: Splits the string on `delimiter` into an `Array of String`.
- **`str:countLeading(search: String) -> Int`**: Counts consecutive occurrences of `search` at the start of the string (e.g. leading spaces or tabs).
- **`str:trim() -> String`**: Strips leading and trailing whitespace characters (` `, `\t`, `\n`, `\r`).

## 7. Data, CLI, Compression, Regex & Unicode

### `base:data` (`Json`, `AppConfig`, `ToolchainConfig`)
Recursive-descent JSON parser and serializer (`parseObjectText`, `parseArrayText`, `stringify`, `format`), per-app config persistence (`AppConfig`), and toolchain path resolution (`ToolchainConfig`). Used by `specbuild.json`, `speclsp`, `specinit`, and `specedit` config persistence.
```spec
merge [[String]] is using: [
	['base', 'data', as Json()],
	['base', 'struct', Map]
];

local Map of Any is cfg: Json:parseObjectText(text: '{"port":8080}');
local Int is port: cfg:getInt(key: 'port', default: 80);
```

### `base:cli` (`Cli`, `CliOption`)
Declarative command-line flag, option, and positional argument parser.
```spec
local Cli is cli: Cli():parseOrExit();
local Int is durationMs: cli:getInt(name: 'duration-ms', default: 0);
local Array of String is files: cli:positionals();
```

### `base:compress` (`Crc32`, `Deflate`, `Gzip`)
Pure-Spec CRC32 checksums, DEFLATE streams, and Gzip compression/decompression (used by HTTP content decoding and archive tools).

### `base:regex` (`Arex`, `ArexPattern`, `RegexError`)
Pure-Spec regular expression engine with `SpecError of RegexError` reporting (`Arex:compile`, `Arex:matches`, `Arex:find`).

### `base:unicode` (`Unicode`)
Unicode codepoint classification (`isLetter`, `isDigit`, `isWhitespace`) and UTF-8 case/character utilities.

---

## 8. Signals, Networking, Audio & Media

### `base:signal`
Reactive pub/sub primitives (`Emitter`, `Collector`, `TextEmitter`, `IntEmitter`, `BoolEmitter`, `EnumEmitter`, `ListEmitter`, `SignalBag`). Used across CIMV Coordinators and UI widgets to push state changes without tight coupling.
```spec
local TextEmitter is status: TextEmitter(initial: 'Ready');
local SignalBag is bag: SignalBag();
bag:track(
	slot: 'status',
	emitter: status,
	collector: status:collect(onEmit: { (String is next)
		line('Status: ' . next);
	})
);
```

### `base:net` & `base:net:tls`
Cross-platform TCP `Socket`, `Url`, async HTTP/1.1 `Http` client (`get`, `post`, `send`), and pure-Spec TLS 1.3 (`TlsClient`, `TlsVerifier` with X.509/RFC 6125 hostname verification).

### `base:audio`
Cross-platform raw PCM audio playback (`Audio:open`, `write`, `drain`, `close`, `isOpen`) over ALSA (Linux), AudioToolbox (macOS), and WinMM (Windows).

### `base:media`
Opt-in third-party media codec discovery and decoding (`MediaRegistry`, `MediaImage`, `MediaImageCache`, `MediaStream`) backed by `"libs"` in a project's build manifest (`stb_image`, `miniaudio`, `ffmpeg`). Powers `examples/specmedia` and embedded SVG raster images in `examples/specdraw`.

---

## 9. Terminal UI (`base:theo` & `base:cli:cleo`)

### `base:theo`
Retained + reactive terminal UI framework (`TheoApp`, `TheoScreen`, `Frame`, `Widget`, `Grid`, `Row`, `Col`, `Panel`, `Button`, `TextInput`, `TextArea`, `CodeTextArea`, `ListView`, `Dropdown`, `Tooltip`, `Overlay`, `TheoTheme`). Powers `examples/theoedit`, `examples/theojack`, `examples/theofractal`, and `examples/theosynth`.

### `base:cli:cleo`
Thread-safe terminal output framework (`Cleo`, `CleoSection`, `BorderStyle`, `ThrobberShape`) with bordered sections, live spinners, and two-stage progress bars. Used by `spec`, `specbuild`, `specunit`, `speclint`, `examples/cleoweather`, and `examples/cleopi`.

---

## 10. Desktop GUI & 3D (`base:fabric`, `base:suit`, `base:scrap`, `base:wardrobe`, `base:mold`)

Spec's native desktop UI stack uses a layered architecture:
- **`base:fabric`**: 2D vector graphics, `Color`, `DrawContext`, gradients/procedural fills, SVG rasterization (`base:fabric:svg`, including `SvgImage`), `AnimTrack` transitions, `TextStyle`, and `ThemePreset` / `Theme`.
- **`base:suit` & `base:suit:layout`**: Native windowing (`SuitWindow`, Wayland/X11/macOS/Win32 with DPI-aware `scaleFactor`, custom hardware/software `CursorSpec` and cursor visibility), `SuitApp` multi-threaded compositor (`LayerCompositor`), input/focus routing (`InputEvent`, `FocusNav`), `ThemeSizes` (including `keyRepeatDelayMs` and `keyRepeatIntervalMs`), and declarative layout (`Node`, `Column`, `Row`, `Stack`, `Grid`, `NavStack`, `Padding`, `Spacer`, `Align`, `Scale`).
- **`base:scrap`**: Composable widget library (`Button`, `Label`, `TextInput`, `TextArea`, `NumberInput`, `KeyRepeatState`, `TextEditUtil`, `ColorSwatch`, `IconButton`, `ScrollView`, `MenuBar`, `MenuEntry`, `SelectDropdown`, `TabBar`, `Dialog`, `Panel`, `Slider`, `Switch`, `Checkbox`, `RadioGroup`, `ProgressBar`, `Tooltip`, `VulkanViewport`).
- **`base:stitch`**: Reactive declarative wrappers (`StitchBind`, reactive `Button`, `Label`, `TextInput`, `TabContainer`, `SelectDropdown`, `Icon`, `ImageSvg`, `Panel`) binding `scrap`/`wardrobe` widgets directly to `base:signal` emitters.
- **`base:wardrobe`**: High-level composite views (`CodeEditorView` with syntax highlighters in `base:wardrobe:highlighter`, `TextView`, `TreeView`, `FileTreeView`, `ListView`, `TableView`, `Popover`, `Toast`, `GradientStopBar`, `GradientStopTable`, `base:wardrobe:canvas` (`CanvasView`, `CanvasOverlayPrimitives`, crisp vector zooming via `applyLayerZoomVisual`, and async stage rendering — see `stdlib/src/base/wardrobe/canvas/README.md`), `base:wardrobe:file:FileDialog`). Powers `examples/specedit`, `examples/specdraw`, `examples/specwidgets`, and `examples/suitshowcase`.
- **`base:mold`**: 3D meshes (`CubeMesh`, `SphereMesh`), `Mat4` transforms, and `SpirvBuilder` for `VulkanViewport` (used in `examples/suitshape3d` and `examples/suitshowcase`).

```spec
merge [[String]] is using: [
	['base', 'suit', SuitApp],
	['base', 'suit', 'layout', [Column, Padding, Align]],
	['base', 'scrap', [Label, Button]]
];

local SuitApp is app: SuitApp(title: 'Hello GUI', width: 480, height: 320, centerOnOpen: true);
app:setRoot(root: Padding(
	all: 16.0,
	child: Column(
		gapPt: 8.0,
		crossAlign: Align:START,
		children: Array([
			Label(text: 'Welcome to Suit'),
			Button(label: 'Quit', onClick: { app:stop(); })
		])
	)
));
app:run();
```

---

## Quick Navigation

| Target | Description | Path |
|---|---|---|
| 🏠 **Repository Root** | Project home & overview | [README.md](../../README.md) |
| 📚 **Documentation Portal** | Docs index | [docs/README.md](../README.md) |
| 📖 **Language Guide** | Syntax, types, and control flow | [docs/language/README.md](../language/README.md) |
| 🛠️ **Tooling Guide** | Compiler CLI, linter, editor plugins | [docs/tooling/README.md](../tooling/README.md) |
| 📂 **Examples** | Demo programs | [examples/](../../examples) |
| 🧪 **Tests** | Compiler and stdlib test suites | [compiler/tests/](../../compiler/tests), [stdlib/tests/](../../stdlib/tests) |

