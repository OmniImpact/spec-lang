# Spec — The Full Breakdown

[README.md](README.md) > **Full Breakdown**

The detailed companion to the overview: design philosophies, the complete
feature list, module resolution, editor support, building, and how Spec
compares to the languages it draws on.

---

## Table of Contents
1. [Key Design Philosophies](#key-design-philosophies)
   - [Minimal Core & Maximum Standard Library](#1-minimal-core--maximum-standard-library)
   - [Classes, Forms, and Functions as First-Class Types](#2-classes-forms-and-functions-as-first-class-types-uniform-declarations)
   - [The "Never Null" Safety Standard](#3-the-never-null-safety-standard)
   - [Concurrency-First Iteration](#4-concurrency-first-iteration)
   - [Scoped Region Desugaring (`as`)](#5-scoped-region-desugaring-as)
   - [Tab-Based Indentation Standard](#6-tab-based-indentation-standard)
   - [Multi-File Module Resolution](#7-multi-file-module-resolution)
   - [Language Features](#8-language-features)
2. [The Call Model & Conditional Provider](#the-call-model--conditional-provider)
3. [Application Architecture (CIMV)](#application-architecture-cimv)
4. [Editor, IDE & Debugging Support](#editor-ide--debugging-support)
5. [Building and Bootstrapping](#building-and-bootstrapping)
6. [How Spec Compares](#how-spec-compares)

---

## Key Design Philosophies

### 1. Minimal Core & Maximum Standard Library
Spec is architected with a strict philosophy: **keep the compiler minimal, and build the language in the standard library**.
- **Lean Core Compiler**: The entire language grammar has only nine keywords (`local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`), along with built-in scalar types (integers, floats, `Boolean`, `Rune`, `RawPtr`, `Void`) and core reference types (`Str`, `String`, `Function`, `Any`). `[T]` is shorthand for `List of T`, `[K: V]` is shorthand for `Table[K, V]` (both wired through `ICompilerPlugin`), and metadata fields like `using` and `namespace` are regular typed fields recognized during loading rather than extra keywords.
- **Library-First Design**: Most features developers expect from a modern language live in the standard library written in Spec itself — lean collections (`List`, `Table`) and full-featured collections (`Array`, `Map`), files (`File`), processes (`Process`), conditionals (`if`, `unless`, `try`, `noneOf`, `match`), loops (`Loops`, `Loop`), and concurrency (`Parallel`, `ThreadScope`, `ThreadPool`, `ServiceWorker`).
- **Pluggable Object, Shorthand, and Backend Architecture**: Even Spec's OOP model, collection shorthand, and code generation are modular plugins rather than hardcoded compiler magic. Core Spec provides `Any`, multiple inheritance, bare abstract methods, and `init()` (see `examples/helloworld-core/`). Four built-in plugins compose standard Spec: `specobj` (`plugins/specobj/`) supplies `Object`, `Class`, `Partial`, `Interface`, `Enum`, and `Form`; `specstruct` (`plugins/specstruct/`) supplies `[T]` / `[K: V]` shorthand; `specllvm` (`plugins/specllvm/`, implementing `IBackendPlugin`) provides LLVM IR + `clang` release code generation; and `specnative` (`plugins/specnative/`, implementing `IBackendPlugin`) provides fast direct Linux x86-64 ELF64 native emission with no LLVM or external linker dependency. Plugins are opt-in and scoped per package via `"plugins"`, `"libraries"`, `"libDirs"`, `"sourceDirs"`, `"sourcePlugins"`, and `"backend"` in `specbuild` manifests (or `--plugin` / `--dir-plugin` / `--lib-dir` / `--backend` on `bin/spec`).
- **No Hidden Magic**: Language features aren't special compiler tricks; you can inspect, extend, or replace them using ordinary Spec code.

### 2. Classes, Forms, and Functions as First-Class Types (Uniform Declarations)

In Spec, `Class`, `Form`, and `Function` are **types**, not keywords. This establishes two vital design characteristics:

- **Capitalization Discipline**: Keywords are lowercase (`local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`), while declaration types are PascalCase (`Any`, `Object`, `Class`, `Partial`, `Interface`, `Enum`, `Form`, `Int`, `String`, `Function`). Structural conventions such as `using` and `namespace` are Loader-recognized pseudo-fields on `Object`, not keywords.

- **Symmetrical Declaration Grammar**: Classes, forms, variables, and methods share the exact same structural pattern — `<modifiers> <Type> is <name>`:
  - Class declaration: parents use the pre-name `of` slot, generic type parameters use the post-name `of` slot:
    ```spec
    Class of Greeter is EnglishGreeter { ... }
    Class is Box of T { ... }
    ```
  - Form (value type) declaration: flat data record that copies by value, keeps methods read-only, and compares with `==`/`!=` by its fields:
    ```spec
    Form is Point {
    	Int is x: 0;
    	Int is y: 0;

    	replace Function of String is toString(){ "({{x}}, {{y}})" }
    }
    ```
  - Variable: `<modifiers> <Type> is <name>: <value>;`
    ```spec
    local Int is score: 100;
    local Point is origin: Point(x: 0, y: 0);
    local Function of Boolean is validator;
    ```
  - Method: `<modifiers> <Type> is <name>(<parameters>) { <body> }`
    ```spec
    replace Function is init(Map[String, String] is args){ ... }
    replace Function of Boolean is evaluate(){ ... }
    ```

- **First-Class Functions & Method References**: Because `Function` is a type, functions, closures, bound object methods (`vm:onAppInput`), self methods (`handleClick`), class-level methods (`Math:clamp`), and constructors (`Point:init`) can all be passed as values. Function types support full parameter and return signatures (`Function()`, `Function(InputEvent)`, `Function of Boolean(String, Int)`) so mismatched callbacks are caught at compile time.

- **Shared Root Hierarchy (Provided by `specobj`)**: Every type descends from `Any` (used for mixed collections like `Map[String, Any]`). `Object` adds shared behavior (`namespace`, `using`, `castable`, `toString()`, `raiseError()`). `Class`, `Partial`, `Interface`, `Enum`, and `Form` inherit from `Object`. The default `specobj` plugin (`plugins/specobj/`) enforces their rules — keeping interfaces free of fields and implementations, requiring subclasses to implement abstract methods, keeping `Form` values flat and copy-safe, and validating enums — with matching checks in `speclint`. Projects can extend this model via `"plugins"` in `specbuild` manifests.

### 3. The "Never Null" Safety Standard
In Spec, `null` does not exist as a runtime value, pointer, or type:
- **No Null Keywords or Types**: Functions returning nothing are declared simply as `Function is action()` (no `of null` needed).
- **Concrete Values Required**: Variables and fields cannot be null. If something would be null, the program will not compile. Union types carrying `Nothing` (e.g., `MyService | Nothing`) cannot have fields or methods accessed until narrowed.
- **Empty Collections**: `List` has the empty literal `[]`, while empty tables, maps, and arrays are constructed explicitly with `Table()`, `Map()`, and `Array()`.
- **Deferred Initialization**: Class fields may be declared without inline values provided they are assigned in `init(...)` before use.
- **Default Fallbacks**: Any operation reading from a source that could be empty requires an explicit default fallback argument (e.g., `getString(key, default)`, `pop(default)`, `charAt(index, default)`).

### 4. Concurrency-First Iteration
Spec has no primitive loop keywords (`while`, `for`, `do`). Iteration is decoupled into lifecycle objects or inlined scoped loops through the `Loops` provider (`['base', 'sys', as Loops()]`):
- **`while { cond } { step }`**: A condition-based loop provided by `Loops`, compiled directly into a tight native loop with no closure or heap overhead:
  ```spec
  replace [[String]] is using: [
  	['base', 'sys', as Loops()]
  ];

  local Int is i: 0;
  local Int is total: 0;
  while { i < 10 } {
  	total: total + i;
  	i++;
  }
  ```
- **`repeat n { ... }`**: The fixed counting loop for index-independent repetitions:
  ```spec
  replace [[String]] is using: [
  	['base', 'sys', as Loops()]
  ];

  repeat 4 {
  	deck:add(item: drawCard());
  }
  ```
- **`times`, `range`, `downto`, `rangeStep`, `each`, `forever`, and `until`**: Complete set of fast loop helpers in `base:sys:Loops` with zero heap overhead.
- **Mixed Scope & Operator Ergonomics**: Scoped loops freely read and mutate outer variables and collections, paired with prefix and postfix increment/decrement operators (`++`, `--`).
- **`base:iterator:Loop`**: Implements `evaluate() -> Boolean` and `iteration(LoopControl is control) -> Boolean`. Returning `false` from `iteration` or `evaluate` cleanly terminates the loop.
- **`base:iterator:LoopControl`**: Supports non-blocking halts (`stop()`) and asynchronous completion triggers (`onComplete`).
- **`Loops:run(loop, control)`**: Drives the iterator lifecycle without blocking threads.

### 5. Scoped Region Desugaring (`as`)
Managing lifecycles, locks, transactions, and file handles often creates deeply nested callback pyramids ("rightward drift"). Spec solves this by repurposing the existing keyword `as` at statement position to desugar the remainder of the block into an anonymous callback passed to the trailing positional argument of a function:
```spec
replace [[String]] is using: [
	['base', 'sys', as Output()]
];

# Parameterless: acquires lock/transaction, runs remainder, unwinds on exit
as: withTransaction(name: "OrderProcessing");

# With parameter bindings: typed or untyped
as (String is path): withTempFile(path: "/tmp/data.csv", content: rawData);

# Clean, linear pipeline — path is in scope, zero indentation drift!
line("Processing: " . path);
```
- **Zero New Keywords**: Reuses `as` unambiguously at statement start.
- **Guaranteed Reverse-Order Cleanup**: Nested `as` statements clean up in reverse order when exiting the block — similar to Python's `with` or Go's `defer` — without extra runtime overhead.
- **Top-to-Bottom Flow**: Flattens nested callbacks into clean, sequential code.

### 6. Tab-Based Indentation Standard
Spec establishes a standard indentation convention using **tabs**. The standalone linter (`bin/speclint`, built from `utilities/speclint/`) enforces indentation, style, and idiomatic Spec patterns:
```bash
bin/speclint .
```

### 7. Multi-File Module Resolution
Dependencies declared in `using: [...]` are **pure package segments** — the
namespace declared inside a file is what makes it the package; directories are
organization, not identity. The loader scans two trees (the directory of the
`.spec` file being compiled and the compiler executable's directory, walking up
while a location holds no `.spec` content), builds a map of where every class
lives, and resolves each import by loading the candidate and verifying its
declared namespace. The trailing segment names a class; omitting it imports the
whole package:
```spec
replace [[String]] is using: [
	['base', 'struct', Array],
	['base', 'struct', Map],
	['base', 'math', as Math()],
	['base', 'sys', as Output()],
	['base', 'sys', as Conditional()],
	['base', 'sys', as Loops()]
];
```

### 8. Language Features

- **Instance-Based Call Model**: members are callable only through instances; `['pkg', as ClassName()]` imports materialize an owned instance whose members answer to the class-name prefix, with bare calls for unambiguous names and compile-time collision enforcement. No NULL receivers, no hidden allocations — enforced by the compiler, not by convention.

- **User-Defined Generic Classes**: Express reusable parametric types (`of T` for single parameters or `[T1, T2, ...]` with optional defaults) with automated type parameter substitution and casting:
  ```spec
  Class is Box of T {
  	local T is item;
  	replace Function is init(T is item){ :item: item; }
  	Function of T is get(){ return item; }
  }

  Class is Pair[A, B: String] {
  	local A is first;
  	local B is second;
  }
  ```

- **First-Class Closures & Method References**: Anonymous functions (including the concise `{ (Type is param) [of Ret] ... }` form), bound object methods (`vm:onAppInput`), class-level methods (`Math:clamp`), and constructors (`Point:init`) are all first-class `Function` values you can store and pass around without extra wrapper boilerplate:
  ```spec
  local Int is factor: 2;
  local Function of Int(Int) is multiplier: { (Int is x) of Int
  	return x * factor;
  };
  local Int is result: multiplier(4);

  # First-class bound method and constructor factory references
  local Function(InputEvent) is handler: vm:onAppInput;
  local Function of Point(Int, Int) is makePoint: Point:init;
  ```

- **Copy-by-Value Data (`Form`) & Value Contracts (`Equatable`, `Comparable`, `Stringable`)**: `Form` defines simple, flat data records that copy when assigned or passed to functions. Methods on a `Form` are read-only so they can't unexpectedly mutate state, local variables can update fields directly, and `==`/`!=` automatically compare field values (including nested `Form`s and `Str`/`String`). Fields must be safe value types (scalars, simple enums, other `Form`s, or read-only/immutable objects), making `Form` ideal for lightweight data like coordinates, sizes, rectangles, source locations, and text edits.

- **Built-In Thread Safety (`<<T>>`, `>>T<<`, `|Scalar|`, `||T||`) & Safe Value Moves**: Thread safety is enforced directly by the type system so data races fail to compile instead of showing up at runtime:
  - `<<T>>` makes a value and everything inside it read-only; calling a mutating method is a compile error.
  - `>>T<<` is a thread-safe FIFO queue (`push`, `transfer`, `pop`, `take`, `tryPop`, `tryTake`, `drain`, `close`, `isClosed`, `isEmpty`, `length`). It resizes automatically by default, and switches to a fast fixed-size lock-free ring buffer when you set a power-of-2 capacity on an empty queue.
  - `|Scalar|` is a lock-free atomic scalar cell (`get`, `set`, `add`, `sub`, `cas`) for fast shared counters and flags.
  - `||T||` protects a mutable object or collection (such as `||Array of String||`, `||Map[String, Int]||`, or a domain object) with a mutex. Calling `with(action:)` gives scoped access and always unlocks on exit or error, while plain collections remain fast and lock-free on their own thread.
  - **One-way value moves**: Unaliased local variables can be transferred directly into background tasks (`ThreadScope:spawn`) or queues (`q:transfer(item:)`). The compiler rejects any later use of that variable until you reassign it.
  ```spec
  local <<Config>> is cfg: Config(label: 'build', workers: 4);
  local >>String<< is events: ();
  local |Int| is completed: 0;
  local ||Map[String, Int]|| is counts: Map();
  ```

- **Isolated, Thread-Safe Anonymous Classes**: Inline anonymous classes (`Class of Parent { (Type is field: outerExpr, ...) member* }`) are self-contained instances that cannot implicitly reach into outer scope. Any state passed through the optional header must be thread-safe (`<<T>>`, `>>T<<`, `|Scalar|`, `||T||`, scalars, or `base:sys:thread` handles), making anonymous classes directly dispatchable to `ThreadScope:spawn`, `ThreadScope:spawnService`, `ThreadPool:forEach`, and `ThreadPool:map`:
  ```spec
  local Task of Int is t: scope:spawn(
  	priority: ThreadPriority:HIGH,
  	worker: Class of TaskWorker of Int {
  		(<<Config>> is cfg: cfg, >>String<< is out: events, |Int| is done: completed)
  		replace Function of Int is run(){
  			out:push(item: cfg:label);
  			done:add(delta: 1);
  			return cfg:workers * 2;
  		}
  	}
  );
  ```

- **Self-Scope Types (`:`) & Bounded Compile-Time Metaprogramming**: In type position, `:` refers to the enclosing (or concrete specialized) type (`Function of : is clone()`, `Function of [:] is values()`, `Function of Boolean is isEqual(: is other)`). Base classes and `Object` roots can use `each :variants()`, `each :fields()`, `:firstVariant()`, and `BackingType` to write reusable structural logic directly in readable Spec — the compiler specializes those methods onto each concrete subclass at compile time with full type checking, zero synthesized fields, and zero runtime reflection overhead. Spec's own `Enum` root (`stdlib/src/base/core/Enum.spec`) uses this to implement `values()`, `of(value:)`, `name()`, `value()`, and `toString()` without compiler-synthesized fields:
  ```spec
  # In Enum.spec — specialized directly onto every concrete value Enum at compile time:
  held Function of [:] is values(){
  	local [:] is out: [];
  	each :variants() { (v)
  		out:push(item: v);
  	}
  	return out;
  }
  ```

- **Tagged Enums**: Enums can carry data inside each variant as well as simple named values, letting you model states and outcomes clearly without extra class boilerplate:
  ```spec
  Enum is Result {
  	Ok(String is data),
  	Err(Int is code, String is msg),
  	Pending
  }
  ```

- **`match` with Payload Destructuring**: Match any value against held-member keys (array keys match several cases at once); payload arms are closures whose parameters bind the variant's fields:
  ```spec
  replace [[String]] is using: [
  	['base', 'sys', as Output()],
  	['base', 'sys', as Conditional()]
  ];

  match res when [
  	Result:Ok: { (String is data) line("Success: {{data}}"); },
  	Result:Err: { (Int is code, String is msg) line("Error {{code}}: {{msg}}"); },
  	Result:Pending: { line("Pending..."); }
  ]
  ```

- **Held Members (Class-Scoped State)**: One copy per class, reached through the class-name prefix; lazily constructed behind a CAS once-guard with pointer identity forever, and strictly resolved (an instance reference never reaches a held member):
  ```spec
  held String is appName: 'HeldApp';
  held Function of Int is triple(Int is n){ return n * HeldRegistry:scale; }
  ```

- **The Resolution Hook (`resolveHeld`)**: A class declaring `held Function of <T> is resolveHeld(String is name, Function of <T> is missing)` admits any undeclared name through its class-name prefix — the runtime resolves, caches, and hands the mandatory missing-branch as the safe failure path.

- **Default Parameter Values & Call-Site Reordering**: Functions declare optional parameters with default values; call sites may omit defaults and pass named arguments in any order:
  ```spec
  Function of Int is connect(String is host, Int is port: 8080, Int is timeout: 30){ ... }
  local Int is sock: connect(timeout: 10, host: "localhost");
  ```

- **Table Literals (`[K: V]`), `Map`, & Index Assignment**: Inline key-value literals (`['k': v]`) produce Spec's lean open-addressing `Table[K, V]` (`[K: V]`), which also backs `match` branch tables and `castable` (`[Any: Function]`). Wrap a `Table` in `Map(table: ...)` when you want full-featured collection helpers (`sortedKeys`, `eachSorted`, `mapValues`, `getOrPut`, `filter`, `any`, `count`, typed getters). Both support bracket indexing and assignment:
  ```spec
  local [String: Int] is scores: ['alice': 95, 'bob': 88];
  scores['charlie']: 100;
  local Int is top: scores['alice'];

  # Upgrade to full-featured Map when you need sorting or combinators:
  local Map[String, Int] is rich: Map(table: scores);
  local Array of String is ordered: rich:sortedKeys();
  ```

- **Functional Collection Combinators**: Transform and reduce collections fluently using higher-order combinators:
  ```spec
  local Array of Int is doubled: numbers:map(transform: { (Int is n) of Int return n * 2; });
  local Int is total: numbers:fold(initial: 0, accumulate: { (Int is acc, Int is n) of Int return acc + n; });
  ```

- **Parser Error Recovery & Source Provenance**: Syntax errors report precise source coordinates with recovery, while type errors retain multi-file provenance and abort cleanly:
  ```text
  [SyntaxError] [src/main.spec:42:15] Expected ';' after expression
  ```

- **Type Casts (`as`) & Scalar `:toString()`**: Unifies class up/downcasts, numeric casts, and base conversions. Non-`Void` scalar primitives (`Int`, `held Int`, `Float`, `Boolean`, `Byte`, etc.) also support direct 0-arg `:toString()` calls:
  ```spec
  local Animal is a: dog as Animal;
  local String is hexStr: value as Hex;
  local String is binStr: flags as Bin(8);
  local String is label: count:toString();
  ```

- **Visibility Model**: `local` (private), `contained` (protected + final on members; package-private to the declaring namespace on `Class`/`Partial`/`Interface`/`Enum`), and public by default — enforced by the compiler:
  ```spec
  local Int is secretId;
  contained Function is internalHook(){ ... }
  Function is publicApi(){ ... }
  ```

- **Root Contract**: `Any`-typed references may only invoke root members (`toString`, `typeName`, `init`); everything else requires a cast:
  ```spec
  local Any is obj: getUnknownObject();
  line(obj:toString());
  local Greeter is g: obj as Greeter;
  g:greet();
  ```

- **Bitwise Operators & Base Literals**: Full bitwise arithmetic with C precedence, prefixed base literals with separators, and conversions:
  ```spec
  local Int is mask: 0xFF_00 & (0b1010_1010 | ~flags);
  local Int is shifted: mask << 4;
  ```

- **Prefix & Postfix Increment/Decrement (`++` / `--`)**: Expressive, zero-overhead mutation for identifiers, fields, and index expressions:
  ```spec
  counter++;
  local Int is next: ++index;
  scores[idx]--;
  ```

- **Parallel Execution**: Fans pure worker closures across pthreads with lock-free per-thread RNG and atomic coordination:
  ```spec
  Parallel:runScoped(
  	threads: 4,
  	iterations: 1000000,
  	worker: local Function(Int is threadIndex, Int is count){ ... }
  );
  ```

- **Fast Native Code Generation & Caching**: Spec compiles directly to optimized native machine code via either `specllvm` (LLVM + `clang` for `-O 2 --lto` releases) or `specnative` (direct ELF64 x86-64 emission for fast `-O 0`/`-O 1` development loops), with short strings stored inline without heap allocation, fast hash maps, a custom slab-based memory allocator written in Spec, multi-core IR optimization passes (devirtualization, loop-aware inlining, dominator mem2reg, cold-aware LICM, unused-allocation removal, stack allocation, and string-concatenation fusion), and incremental library caching (`.a` archives for `specllvm`, `.specnc` lowered chunks + `.specir` inline sidecars for `specnative`) so rebuilds stay fast.
- **Predictable Automatic Memory (No GC)**: Memory is managed automatically through reference counting with cycle cleanup, scoped memory pools drained at scope exit, and automatic stack allocation when values don't escape. There is no garbage collector and no stop-the-world pauses — and the compiler itself runs on the exact same memory manager it generates for your apps.

- **Scope-Merged Imports (`as ClassName()`)**: Instance imports materialize an owned singleton instance scoped to the declaring class, merging its methods directly into bare scope with zero global namespace pollution:
  ```spec
  replace [[String]] is using: [
  	['base', 'sys', as Output()],
  	['base', 'sys', as Conditional()],
  	['base', 'sys', as Loops()]
  ];

  # Members are directly available bare (and `as Function` methods work in infix form):
  line('Hello, Spec!');
  if { score > 50 } then { line('Pass'); }
  local Int is i: 0;
  while { i < 3 } { i++; }
  ```
  Where collisions occur, the qualified class-name prefix (`Output:line(...)`, `Loops:while(...)`) remains fully supported for unambiguous resolution.

- **Multiple Inheritance & Diamond Ambiguity Prevention**: Classes may inherit from multiple parents (`Class of Reader, Writer is ReadWriter`). If multiple parents declare conflicting concrete implementations and the child does not resolve the conflict with an explicit override, the compiler emits a compile-time diamond ambiguity error.

- **Strict Override & Composition Discipline (`replace` & `merge`)**: Overrides are never silent or accidental:
  - `replace`: Mandatory and compiler-verified when overriding any ancestor field or method (including root contracts `toString()`, `typeName()`, and `init()`).
  - `merge`: Enables structured composition. On methods, the body forwards delegation to the parent implementation via `(args...);`. On Array fields, child items automatically concatenate after parent elements.

- **Shorthand Initializers**: When a variable, field, or default parameter already specifies its type, you can skip repeating the type name and write `Type is x: ()`, `Type is x: (k: v)`, or `Type is x: (a, b)`.

- **Decision Tables (`match [ ... ]`)**: Omitting the subject turns `match` into a flat list of conditions evaluated top to bottom. The first matching condition runs, giving you a clean alternative to deeply nested `if`/`else if` chains:
  ```spec
  replace [[String]] is using: [
  	['base', 'sys', as Conditional()]
  ];

  local String is rating: match [
  	{ score >= 90 }: { 'Outstanding' },
  	{ score >= 75 }: { 'Good' },
  	{ score >= 50 }: { 'Pass' },
  	else:            { 'Retry' }
  ];
  ```

- **Isolated Low-Level System Layer**: Raw memory helpers and low-level OS bindings live inside restricted internal packages (`base:sysinternal:*`). Normal application code cannot call them directly — the compiler enforces that only standard-library wrappers may touch them, keeping everyday Spec code safe and clean.

---

## The Call Model & Conditional Provider

Members are callable only through instances; class-name receivers admit only
construction — except the type-level strata: the primitives and containers, the
desugared enums (whose contract methods and variant constructors dispatch
through the class name by design), held functions, and the providers.

The **`Conditional` provider** replaces `if`/`else` keywords the same way `Loops` replaces loop keywords: conditionals are ordinary library calls that compile into tight native branches with no closure overhead.

- **Statement form**: `if { cond } then { ... } else { ... }` (and single-branch `if { cond } then { ... }`, plus optional `finally { ... }`) — served bare through the `as Conditional()` import — the check closure returns `Boolean`; the branch bodies are statements that may read and mutate the enclosing scope. Parenthesized calls (`if({ ... }, { ... })`) are equally valid.
- **Value form**: a value-yielding call supplies both branches, and the arms' yields unify into the call's type:
  ```spec
  replace [[String]] is using: [
  	['base', 'sys', as Conditional()]
  ];

  local String is grade: if { score >= 90 } then { 'A' } else { 'B' };
  ```
- **Match tables**: `match value when [key: { body }, ...]` (with optional `default { ... }`) — the arm-table form with held-member keys, array keys for multiple matching, `else` as a plain identifier key, and payload arms whose closure parameters bind a tagged variant's fields. See the [Language Guide](docs/language/README.md#matching-with-match).
- **`match` with conditions**: `match [{ cond }: { body }, ...]` — omits the subject so each key is a condition; the first matching branch runs, replacing nested `if`/`else if` chains with flat, fast decision tables.

---

## Application Architecture (CIMV)

Spec formalizes **CIMV (Coordinator–Interface–Model–View)** as its official application architecture standard for desktop GUI (`base:suit`, `base:scrap`, `base:stitch`, `base:wardrobe`), terminal UI (`base:theo`), CLI tools (`base:cli`, `base:cli:cleo`), and network services/daemons (`base:net`, LSP, RPC).

### The Four Layers & Unidirectional Ownership

| Layer | Directory | Owns | Forbidden |
|---|---|---|---|
| **Model** | `model/` | Domain entities, invariants, pure domain operations | UI/transport imports, filesystem/process I/O |
| **Interface** | `coordinator/interfaces/` | Cohesive `Interface` capability contracts (`Emitter`s + intent methods) and narrow outbound host/I/O ports | Implementation logic, concrete widget or transport types |
| **Coordinator** | `coordinator/` | Application/feature state, `base:signal` emitters, intent handlers, lifecycle & I/O orchestration | Concrete View / widget / socket-handler references |
| **View** | `view/` | Pure external boundary (GUI/TUI composition, CLI arg-to-intent dispatch, HTTP/RPC routing) | `if`/`match` on domain state, loops over domain data, mutable state, direct domain I/O |

Because Spec uses automatic reference counting with no garbage collector, CIMV's strict **View → Interface (Coordinator) → Model** ownership direction avoids reference cycles automatically. Coordinators never hold references to Views; updates flow outward through typed reactive `Emitter`s (`TextEmitter`, `BoolEmitter`, `IntEmitter`, `EnumEmitter`, `ListEmitter`, `Emitter of T`) or `Result[T, E]` return values, and platform/I/O calls go through narrow outbound port interfaces (`IEditorHost`, `IFileStore`).

### Interface Hoisting & Pure Views

Rather than passing concrete Coordinators into Views or prop-drilling dozens of individual state values and callbacks, CIMV **hoists cohesive Interfaces** (`Interface is ...`, enforced at compile time by `plugins/specobj/`). Paired with Spec's typed `Function(...)` signatures and first-class method references, Views wire directly to Interfaces with zero wrapper closures and zero logic:

```spec
Interface is IFindReplaceCoordinator{
	Function of BoolEmitter is isOpen();
	Function of TextEmitter is query();
	Function is onQueryChanged(String is text);
	Function is findNext();
	Function is close();
}

Class of SuitView is FindReplaceBarView{
	IFindReplaceCoordinator is coord;
	replace Function is init(IFindReplaceCoordinator is coord){ :coord: coord; }

	replace Function of Node is onCreate(){
		Padding(padPt: 6, visible: coord:isOpen(), child:
			Row(gapPt: 6, children: [
				TextInput(text: coord:query(), onChange: coord:onQueryChanged),
				Button(label: 'Next', onClick: coord:findNext),
				Button(label: 'Close', onClick: coord:close)
			])
		)
	}
}
```

Coordinators expose interfaces either directly via multiple inheritance (`Class of IEditorCoordinator, ISyntaxCoordinator is EditorCoordinator`) or by delegating to sub-coordinators when features grow complex.

See **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** for the full specification:
- [The Four Layers & Unidirectional Ownership](ARCHITECTURE-SPEC.md#1-the-four-layers--unidirectional-ownership)
- [Interface Hoisting vs. Field Hoisting](ARCHITECTURE-SPEC.md#2-interface-hoisting-vs-field-hoisting)
- [Coordinator Patterns](ARCHITECTURE-SPEC.md#3-two-coordinator-patterns-for-exposing-interfaces) & [Pure View Rules](ARCHITECTURE-SPEC.md#4-strict-view-purity-rules)
- Application profiles (GUI, TUI, CLI, Services) and Library/Utility architecture guidelines

For AI-assisted development, Spec also provides a default `AGENTS.md` and companion reference documents; see **[SPEC-AGENTS.md](SPEC-AGENTS.md)**.

---

## Editor, IDE & Debugging Support

- **`specifide` (`utilities/specifide/`)**: Spec's native desktop IDE with a project explorer, tabbed code editor with syntax highlighting, integrated terminals, live `speclint` checks with side-by-side auto-fix diffs, `specunit` test runner, and fast searchable documentation.
- **`spectoolkit` (`utilities/spectoolkit/`)**: Native desktop developer toolkit for browsing documentation, running live lint analysis with auto-fix diffs, and executing test suites.
- **`speclsp` (`utilities/speclsp/`)**: Language server providing live diagnostics, hover docs, go-to-definition, document symbols, and completions (used by the JetBrains plugin in `support/jetbrains/`).
- **`specdbg` (`utilities/specdbg/`)**: Native debugger built in Spec supporting interactive debugging, scripted batch triage, tracepoints, and JSON output (paired with `--debug` builds). See [SPEC-DEBUGGING.md](SPEC-DEBUGGING.md).
- **Kate / KWrite syntax highlighting**:
  ```bash
  ./support/install-kate-syntax.sh
  ```
  *Installs `spec.xml` to `~/.local/share/org.kde.syntax-highlighting/syntax/` with priority association for `*.spec`.*

---

## Building and Bootstrapping

Spec is **100% self-hosted**. Bootstrapping runs in parallel across your CPU cores (overridable via `BS_JOBS=<N>`), verifies byte-for-byte self-hosting convergence, and requires only `clang` and standard system threads (see [GETTING_STARTED.md](GETTING_STARTED.md) for platform prerequisites and third-party media libraries):

```bash
# Bootstrap the compiler and install the full toolchain (specbuild, specinit, specunit, speclint, specdbg, spechook)
./bootstrap.sh install

# Or bootstrap the compiler alone for in-repo work:
./bootstrap.sh

# Start a new standalone project anywhere:
specinit my_app && cd my_app
specbuild run              # dev build (-Og) + run; use --release (-Os + ThinLTO) for production
specbuild bundle --zip     # platform bundle (.zip / .dmg) or `specbuild install`

# Run the full test suite and linter:
specunit -t .
speclint .
```

Optional third-party media libraries (`stb_image`, `miniaudio`, `ffmpeg`) are enabled per manifest via `"libs"` for `base:media`. Use `{ "name": "ffmpeg", "external": true }` to place FFmpeg's shared libraries next to the executable in `libs/` instead of embedding them inside the binary.

---

## How Spec Compares

Spec is a statically typed, class-based language that compiles directly to native
code and is 100% self-hosted with no C runtime source. Here is how it compares to the systems languages it draws on:

| Dimension | **Spec** | **C** | **Java** | **Rust** |
|---|---|---|---|---|
| **Typing** | Static, compiler-enforced (narrowing, container elements, call sites, exhaustiveness, explicit casts from `Any`) | Static, weak — unchecked casts, implicit conversions | Static, strong, runtime-checked casts | Static, strongest: affine types, full inference |
| **Null safety** | Never-null: no null value; fallible reads require explicit defaults | `NULL` everywhere | `null` everywhere; `Optional` opt-in | `Option<T>`, compiler-enforced |
| **Memory** | Automatic reference counting with cycle cleanup, scoped memory pools, and automatic stack placement — no GC pauses; the compiler uses the same memory manager as user apps | Fully manual (`malloc`/`free`) | Tracing GC | Ownership, compile-time frees |
| **OOP & value model** | Classes, copy-by-value `Form`s (field-wise `==`/`!=`, read-only methods), multiple inheritance with **ambiguity errors**, interfaces, partials, four-tier visibility (public / `local` / `contained` / `held`) | Structs and function pointers | Single inheritance + interfaces + records | Structs + traits + composition |
| **Dispatch** | Dynamic method dispatch (most-derived override wins); `Any` values require explicit casts for subclass methods; class-level methods and enum constructors (`of`/`values`) dispatch through the class name | Whatever you build — switches or hand-made vtables | All methods virtual by default | Static by default; `dyn` trait objects |
| **Override safety** | `replace` mandatory on overrides; `merge` for data/behavior composition; non-public members cannot be shadowed | None — nothing to override | `@Override` optional (advisory) | No override concept (no inheritance) |
| **Enums & matching** | Tagged and value enums (zero-field value-enum contracts via `:` compile-time specialization); `match` takes a `[Any: Any]` table, enforces handling every case, and supports `default:` and nested early returns | Plain `int` constants, no namespacing or checking | Enums + pattern `switch` (recent) | Enums + `match`, exhaustiveness enforced |
| **Generics & metaprogramming** | `Class is Name of T` or `Class is Name[T1, T2: Default]` specialized per concrete type, plus `:` self-scope types and compile-time `each :variants()` / `each :fields()` specialization | None — macro and `_Generic` tricks | Erasure with bounds | Monomorphized generics + proc macros |
| **Error handling** | Required defaults, callback pairs, `Result[T, E]`, `SpecError` / `SpecErrorHandler` | Return codes and `errno`, trivially ignored | Checked / unchecked exceptions | `Result<T, E>` + `?` propagation |
| **Iteration & scopes** | Library-provided loops (`while`, `repeat`, `until`, `times`, `range`, `downto`, `rangeStep`, `each`, `forever`) that compile to tight native loops; scoped `as` flattens nested callbacks | Primitive `while`/`for`/`break`; callbacks drift rightward | Primitive loops; `try-with-resources` | Primitive loops; `Drop` RAII |
| **Conditionals** | Library-provided `if`/`else`/`unless`/`try`/`match` compiled to native branches; flat condition tables replace nested `else if` chains | Primitive `if`/`else` | Primitive `if`/`else` | Primitive `if`/`else`, expression-form |
| **Concurrency** | Built-in thread-safe types (`<<T>>` read-only, `>>T<<` queues, `\|Scalar\|` atomics, `\|\|T\|\|` locked objects) + isolated workers (`TaskWorker`, `ServiceWorker`); structured task lifetimes via `ThreadScope` and `ThreadPool`; compiler rejects unsafe sharing and escaping references | pthreads; no memory-model guarantees | Memory model + `java.util.concurrent` | Data races are compile errors |
| **Build model** | Direct native compilation with zero C runtime source, incremental library caching, and a complete built-in CLI/GUI toolchain; self-hosted across Linux, macOS, and Windows | Native compilers, headers, make | Bytecode + JIT on the JVM | Native, Cargo ecosystem |
| **Runtime footprint** | Single static binary, no VM | Single binary, no VM | JVM required | Single binary, no VM |

Spec stands out for combining strict compile-time safety (mandatory `replace`/`merge` overrides, never-null defaults, exhaustive matching, explicit casts from `Any`, and thread-safe types) with copy-by-value `Form`s, a self-hosted zero-C compiler, and a rich built-in standard library and toolchain covering everything from networking and cryptography to terminal UIs, desktop GUIs, charts, audio, and 3D — see [docs/packages/README.md](docs/packages/README.md) and [utilities/README.md](utilities/README.md) for the full catalog.
