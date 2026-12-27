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
- **Ultra-Lean Compiler**: The entire grammar is the nine-keyword table (`local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`), plus the unboxed scalar primitives (`Int`, `Int8`/`Int16`/`Int32`/`Int128`, `ISize`, `Byte`/`UInt8`, `UInt16`/`UInt32`/`UInt64`/`UInt128`, `USize`, `Float`/`Float32`, `Boolean`, `Rune`, `RawPtr`, `Void`) and core reference types (`Str`, `String`, `Function`, `Any`). `[T]` is shorthand syntax for `List of T` (`base:struct:List`), and structural conventions such as `using` and `namespace` are Loader-recognized typed metadata fields, not keywords.
- **Userland Implementation**: Rich language features live in the standard library (`stdlib/src/`) written in pure Spec — including dynamic collections (`Array`, `Map`, `List`), filesystem operations (`File`), process management (`Process`), the conditional provider (`Conditional` — `if`, `unless`, `try`, `noneOf`, and `match` tables), and concurrency/iteration runners (`Loops`, `Loop`, `Parallel`, `ThreadScope`, `ThreadPool`, `ServiceWorker`).
- **Plugin-Based OOP & Value-Type Model**: Even Spec's standard object-oriented and value-type rules are not hardcoded into the core compiler. The compiler provides `Any`, inheritance mechanics, and `ICompilerPlugin` hooks; the sibling statically linked `specobj` plugin (`plugins/specobj/`) registers and enforces `Object`, `Class`, `Partial`, `Interface`, `Enum`, and `Form` (via `valueTypeHeaders()` — interface purity, abstract method enforcement, instantiation rules, flat value-type rules, and enum desugaring). Projects can add or swap model extensions statically via `"plugins"` (and `"includeDefaultPlugins"`) in `specbuild` manifests.
- **No Magic**: Language abstractions are not compiler special cases; they can be inspected, extended, or replaced using ordinary Spec code.

### 2. Classes, Forms, and Functions as First-Class Types (Uniform Declarations)

In Spec, `Class`, `Form`, and `Function` are **types**, not keywords. This establishes two vital design characteristics:

- **Capitalization Discipline**: Keywords are lowercase (`local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`), while declaration types are PascalCase (`Any`, `Object`, `Class`, `Partial`, `Interface`, `Enum`, `Form`, `Int`, `String`, `Function`). Structural conventions such as `using` and `namespace` are Loader-recognized pseudo-fields on `Object`, not keywords.

- **Symmetrical Declaration Grammar**: Classes, forms, variables, and methods share the exact same structural pattern — `<modifiers> <Type> is <name>`:
  - Class declaration: parents use the pre-name `of` slot, generic type parameters use the post-name `of` slot:
    ```spec
    Class of Greeter is EnglishGreeter { ... }
    Class is Box of T { ... }
    ```
  - Form (inline value type) declaration: flat, inheritance-free value aggregate with copy-by-value semantics, read-only methods, and structural `==`/`!=`:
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

- **First-Class Callables & Method References**: Because `Function` is a type, functions, closures, bound instance methods (`vm:onAppInput`), bare self methods (`handleClick`), `held` methods (`Math:clamp`), and constructor factories (`Point:init`) are all first-class `Function` values. Function types carry optional parameter and return signatures (`Function()`, `Function(InputEvent)`, `Function of Boolean(String, Int)`) with covariant returns, contravariant parameters, overload disambiguation via expected signature, and compile-time call checking (while bare `Function` / `Function of R` remains supported for untyped interop).

- **The Root Type Lattice & Plugin-Enforced Model (`plugins/specobj/`)**: `Any` (`Any is Any{}`) is the universal top type for heterogeneous containers (`Map[String, Any]`). `Object` (`Any of Stringable is Object`) defines the standard metadata (`namespace`, `using`, `castable`, `toString()`, `raiseError()`). `Class` (`Object of Loadable is Class`), `Partial` (`Object of Class is Partial`), `Interface` (`Object is Interface`), `Enum` (`Object is Enum`), and `Form` (`Object is Form`) inherit from `Object`. All behavioral enforcement — forbidding instance fields, method bodies, instantiation, and non-`Interface` parents on `Interface`; allowing abstract `;` methods and forbidding direct instantiation on `Partial`; forbidding abstract `;` methods and requiring transitive implementation of inherited abstract methods on concrete `Class`; enforcing flat, acyclic, read-only-method value semantics on `Form`; and desugaring `Enum` — lives in the statically linked `specobj` compiler plugin (`plugins/specobj/`) rather than hardcoded compiler logic, with matching cross-file lint rules (`abstract-class-header`, `interface-parent`, `unimplemented-abstract`, `pure-layer-capability`, `cimv-boundary`, `unwind-guard-mismatch`) in `speclint`. Projects can statically link custom `ICompilerPlugin` extensions via `"plugins"` in `specbuild` manifests.

### 3. The "Never Null" Safety Standard
In Spec, `null` does not exist as a runtime value, pointer, or type:
- **No Null Keywords or Types**: Functions returning nothing are declared simply as `Function is action()` (no `of null` needed).
- **Concrete Values Required**: Variables and fields cannot be null. If something would be null, the program will not compile. Union types carrying `Nothing` (e.g., `MyService | Nothing`) cannot have fields or methods accessed until narrowed.
- **Empty Collections**: Collections like `Array` and `Map` can be empty (`[]`, length 0).
- **Deferred Initialization**: Class fields may be declared without inline values provided they are assigned in `init(...)` before use.
- **Default Fallbacks**: Any operation reading from a source that could be empty requires an explicit default fallback argument (e.g., `getString(key, default)`, `pop(default)`, `charAt(index, default)`).

### 4. Concurrency-First Iteration
Spec has no primitive loop keywords (`while`, `for`, `do`). Iteration is decoupled into lifecycle objects or inlined scoped loops through the `Loops` provider (`['base', 'sys', as Loops()]`):
- **`while { cond } { step }`**: The bare predicate loop (`as Function` infix call), inlined directly to native LLVM IR basic blocks with zero closures and zero heap allocations:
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
- **`times n { (Int is i) ... }`, `range start end { (Int is i) ... }`, `downto start end { (Int is i) ... }`, `rangeStep start end step { (Int is i) ... }`, `each list { (String is item) ... }`, `forever { () of Boolean ... }`, and `until { cond } { step }`**: Complete zero-allocation `as Function` infix loop combinators in `base:sys:Loops`.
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
- **Guaranteed LIFO Unwinding**: Nested `as` statements unwind in reverse stack order on exit, matching RAII, Python `with`, and Go `defer` with zero runtime machinery.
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

- **First-Class Capturing Closures, Typed Function Signatures & Method References**: Anonymous function expressions (including the concise block-parameter shorthand `{ (Type is param) [of Ret] ... }`), bound instance methods (`vm:onAppInput`), `held` methods (`Math:clamp`), and constructors (`Point:init`) are all first-class `Function` values. Bound instance methods resolve vtable dispatch once at bind time with zero extra environment allocation:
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

- **Inline Value Types (`Form`) & Value Contracts (`Equatable`, `Comparable`, `Stringable`)**: `Form` declares flat, inheritance-free value aggregates (registered by `specobj` via `ICompilerPlugin:valueTypeHeaders()`). Assignments and parameter bindings copy by value; methods are read-only (field mutation forbidden outside `init`); field mutation is allowed on local lvalues (forbidden on temporaries and `<<T>>`); and `==`/`!=` compare structurally across nested `Form`s and `Equatable` fields (such as `Str`/`String`, which implement `Equatable of Str` and `Comparable of Str`). Field types are validated purely structurally: scalar primitives, simple value `Enum`s, acyclic `Form`s, `<<T>>`, or structurally immutable classes (`TypeChecker:isImmutableClass`). Prefer public fields on `Form` without trivial getters or boilerplate `init`s — used across the stdlib for DTOs such as `SourceLocation`, `StackFrame`, `TextEdit`, and `base:suit:layout`'s `Size`, `Rect`, and `Constraints`.

- **Language-Level Thread-Safe Types (`<<T>>`, `>>T<<`, `|Scalar|`, `||T||`) & Single-Transfer Moves**: Thread safety is built directly into the type system with zero wrapper boilerplate:
  - `<<T>>` marks a reference deeply read-only; field reads and collection indexing recursively propagate `<<...>>`, and calling any mutating method fails at compile time.
  - `>>T<<` declares a thread-safe FIFO queue (`push`, `transfer`, `pop`, `take`, `tryPop`, `tryTake`, `drain`, `close`, `isClosed`, `isEmpty`, `length`), backed by a lock-free Vyukov bounded ring buffer when configured with a power-of-2 `setCapacity(limit:)` on an empty queue and a resizable mutex+condvar ring buffer otherwise. Supports shorthand init `()` / `(item1, ...)` and bound method references (`q:push`, `q:close`).
  - `|Scalar|` declares a lock-free atomic scalar cell (`get`, `set`, `add`, `sub`, `cas`) backed by inline LLVM atomic instructions.
  - `||T||` declares a mutex-guarded shared mutable object (for non-scalar types such as `||Array of String||`, `||[Int]||`, `||Map[String, Int]||`, or domain classes) backed by `base:sys:Locked`, exposing scoped `with(action:)` (value-returning, compile-time escape-checked, guaranteed `Defer` unlock on exit/unwind) and atomic `set(value:)`. Plain containers (`List`, `Array`, `Map`) stay lock-free and fast on their owning thread; wrap them in `||T||` whenever cross-thread mutable sharing is needed.
  - **Single-transfer moves**: Unaliased mutable locals can be transferred directly into `ThreadScope:spawn` / `spawnTyped` or `q:transfer(item: localVar)`. Subsequent uses in the outer scope are compile-time errors (`Use of moved variable`) until reassigned.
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

- **Tagged Union Enums (Algebraic Data Types)**: Enums support payload-carrying variants as well as plain enumeration members. Every enum desugars to the class model — value variants become held members holding shared instances; payload variants become nested subclasses with real payload fields:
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

- **Map Literals & Index Assignment**: First-class map literals, bracket indexing, and index assignment:
  ```spec
  local Map[String, Int] is scores: ["alice": 95, "bob": 88];
  scores["charlie"]: 100;
  local Int is top: scores["alice"];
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

- **High-Efficiency LLVM IR Backend & Pure-Spec Runtime**: 24-byte `SpecBuf` small-buffer optimization (SBO) with zero-allocation immortal empty strings and direct ≤ 23-byte SBO concatenation, flat open-addressing `Map` with cached 64-bit hashes, 16-byte packed `SpecHeader`, 10-class 64 KiB aligned slab cartons (`Slab.spec`, `32..4096` bytes) with single-threaded non-atomic fast paths in `Arc` and `Slab`, general raw heap (`Heap.spec`) over `Slab` and OS virtual memory (`mmap`/`mremap`/`VirtualAlloc`, zero glibc `malloc`/`free` in Spec-managed memory), inlined `IMMORTAL` check + MT atomic fast paths in `spec_rt_retain`/`release`, `!invariant.load` metadata on immutable header/vtable loads, 15 structural `OptimizerPipeline` passes (`ConstantFoldPass`, `DevirtPass`, `ConstFieldPass`, `ClosureSpecPass`, `ArcPeepholePass`, `ArcBorrowPass`, `PoolElisionPass`, `WrapperUnwrapPass`, `ConcatFusionPass`, `StackAllocPass`, `ArcBorrowPass` cleanup, `PoolElisionPass` cleanup, `AllocaPromoPass`, `IrInlinePass`, `InlineHintPass`), per-namespace Merkle package caching with content-addressed `.a` archives and parallel `.speci` wave decoding, and zero-allocation character table lookups.
- **One Uniform Memory Path — Pure-Spec ARC with Claim Pools & Cycle Pruning, Compiler Included**: Memory is automatic reference counting (`base:sysinternal:Arc`) with concurrent cycle pruning (`Arc:prune()`), escape-analyzed stack allocation (`StackAllocPass`), and thread-local claim pools (`base:sysinternal:Pool`) drained at scope exit. `Arc`, `Slab`, `Heap`, `Pool`, `Arena`, and `Intern` are all written in pure Spec over `base:sysinternal:Mem`'s OS virtual memory floor and compiled inside the same `IrModule` as user code. There is no tracing GC and no separate compiler arena: the compiler runs on the exact same ARC machinery it generates for user programs.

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

- **Target-Typed Shorthand Initializers**: When the declared type is already written on the left-hand side of a variable, field, or default parameter, you can omit the redundant constructor name and write `Type is x: ()`, `Type is x: (k: v)`, or `Type is x: (a, b)` (supported for both classes and primitives, with identity-return wrappers unwrapped by the optimizer).

- **Predicate Table Matching (`match [ ... ]`)**: Omitting the subject turns match keys into closures, evaluating each condition in sequence. The first matching predicate executes its arm, returning a value or executing statements with zero allocation and lowering directly to an inlined LLVM IR branch ladder:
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

- **Structural `sysinternal` Floor Isolation**: Low-level memory intrinsics (`Mem`), unmanaged runtime primitives (`Arc`, `Slab`, `Heap`, `Pool`, `Arena`, `Intern`), and scalar/byte-slice OS PAL declarations live in `base:sysinternal:*` floor classes. The compiler structurally enforces that only classes whose declared namespace begins with `['base', 'sys', ...]` (plus `base:core`, `base:struct`, `base:math`, `base:net`, `base:audio` stdlib wrappers) may invoke the floor, ensuring all userland code interacts through clean, type-safe Spec wrappers.

---

## The Call Model & Conditional Provider

Members are callable only through instances; class-name receivers admit only
construction — except the type-level strata: the primitives and containers, the
desugared enums (whose contract methods and variant constructors dispatch
through the class name by design), held functions, and the providers.

The **`Conditional` provider** replaces `if`/`else` keywords the same way
`Loops` replaces loop keywords: conditionals are calls, and the compiler
inlines them into native LLVM IR branches with zero closure allocation.

- **Statement form**: `if { cond } then { ... } else { ... }` (and single-branch `if { cond } then { ... }`, plus optional `finally { ... }`) — served bare through the `as Conditional()` import — the check closure returns `Boolean`; the branch bodies are statements that may read and mutate the enclosing scope. Parenthesized calls (`if({ ... }, { ... })`) are equally valid.
- **Value form**: a value-yielding call supplies both branches, and the arms' yields unify into the call's type:
  ```spec
  replace [[String]] is using: [
  	['base', 'sys', as Conditional()]
  ];

  local String is grade: if { score >= 90 } then { 'A' } else { 'B' };
  ```
- **Match tables**: `match value when [key: { body }, ...]` (with optional `default { ... }`) — the arm-table form with held-member keys, array keys for multiple matching, `else` as a plain identifier key, and payload arms whose closure parameters bind a tagged variant's fields. See the [Language Guide](docs/language/README.md#matching-with-match).
- **Predicate tables**: `match [{ cond }: { body }, ...]` — omits the subject so each key is a closure predicate; the first matching branch runs, replacing nested else-if pyramids with flat, zero-allocation decision tables.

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

Because Spec uses pure-Spec Automatic Reference Counting (`base:sysinternal:Arc`) with no tracing GC, CIMV's strict **View → Interface (Coordinator) → Model** ownership direction is cycle-free by construction. Coordinators never hold references to Views; updates flow outward through typed reactive `Emitter`s (`TextEmitter`, `BoolEmitter`, `IntEmitter`, `EnumEmitter`, `ListEmitter`, `Emitter of T`) or `Result[T, E]` return values, and platform/I/O calls go through narrow outbound port interfaces (`IEditorHost`, `IFileStore`).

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

- **`specifide` (`utilities/specifide/`)**: Spec's native desktop IDE built on `base:suit`/`base:scrap`/`base:stitch`/`base:wardrobe` (CIMV), featuring project explorer, tabbed editor with syntax highlighting, PTY terminals, integrated `speclint` (rule/file `MultiCheckDropdown` filters + side-by-side auto-fix diff preview), `specunit` runner (pass/fail-tinted `Accordion` results + suite docstrings), and cached/ranked docs (`.specifide-docs.idx` + `DocSearchRanker`).
- **`spectoolkit` (`utilities/spectoolkit/`)**: Native Suit GUI developer toolkit for browsing documentation (`README.md`, `DOCS.md`, `.specdoc.idx`), running live `base:tooling:lint` analysis with auto-fix diffs, and executing `base:tooling:unit` suites.
- **`speclsp` (`utilities/speclsp/`)**: Thin stdio LSP server over `base:tooling:lsp` providing live diagnostics, hover, go-to-definition, document symbols, and completions (used by the JetBrains plugin in `support/jetbrains/`).
- **`specdbg` (`utilities/specdbg/`)**: Pure-Spec DAP debugger over `base:tooling:debug` driving `gdb -i dap` / `lldb-dap` with interactive REPL, `--batch` triage, `--trace` hit loops, and `--json` output (paired with `--debug` builds and `support/spec-gdb.py`). See [SPEC-DEBUGGING.md](SPEC-DEBUGGING.md).
- **Kate / KWrite syntax highlighting**:
  ```bash
  ./support/install-kate-syntax.sh
  ```
  *Installs `spec.xml` to `~/.local/share/org.kde.syntax-highlighting/syntax/` with priority association for `*.spec`.*

---

## Building and Bootstrapping

Spec is **100% self-hosted**. Bootstrapping requires only `clang` and standard system threads (see [GETTING_STARTED.md](GETTING_STARTED.md) for platform prerequisites and third-party media libraries):

```bash
# Bootstrap the compiler and install the full toolchain (specbuild, specinit, specunit, speclint, specdbg, spechook)
./bootstrap.sh install

# Or bootstrap the compiler alone for in-repo work:
./bootstrap.sh

# Start a new standalone project anywhere:
specinit my_app && cd my_app
specbuild run              # dev build (-Og) + run; use --release (-Os + ThinLTO) for production
specbuild bundle --zip     # platform bundle (.zip / .dmg) or `specbuild install`

# Run tests (pipelined across SURFACE -> STRUCTURE -> BEHAVIOR -> STRESS -> DEEP scopes) and linter:
specunit -t .
speclint .
```

Optional third-party media libraries (`stb_image`, `miniaudio`, `ffmpeg`) are enabled per manifest via `"libs"` for `base:media`. Use `{ "name": "ffmpeg", "external": true }` to stage FFmpeg shared libraries next to the executable in `libs/` instead of embedding them inside `SPECBNDL`.

---

## How Spec Compares

Spec is a statically typed, class-based language that compiles directly to native
code via LLVM IR and is fully self-hosted: the compiler is written in Spec and
rebuilds itself from its canonical LLVM IR (`bootstrap/spec.ll.gz`,
`bootstrap/sysabi-<os>.ll.gz`, `bootstrap/runtime-<os>.ll.gz`) seeds with zero C source files. Where it sits relative to the systems languages it draws on:

| Dimension | **Spec** | **C** | **Java** | **Rust** |
|---|---|---|---|---|
| **Typing** | Static, compiler-enforced (narrowing, container elements, call sites, exhaustiveness, root-contract calls) | Static, weak — unchecked casts, implicit conversions | Static, strong, runtime-checked casts | Static, strongest: affine types, full inference |
| **Null safety** | Never-null: no null value; fallible reads require explicit defaults | `NULL` everywhere | `null` everywhere; `Optional` opt-in | `Option<T>`, compiler-enforced |
| **Memory** | Pure-Spec ARC with cycle pruning (`Arc:prune()`), escape-analyzed stack alloc (`StackAllocPass`), per-scope claim pools, 64 KiB slab cartons, and an OS VM floor (`mmap`/`VirtualAlloc`, no glibc `malloc`/`free` in Spec memory); the compiler runs on the same ARC as its generated programs — verified crash-free under ASan/UBSan | Fully manual (`malloc`/`free`) | Tracing GC | Ownership, compile-time frees |
| **OOP & value model** | Classes, flat copy-by-value `Form`s (structural `==`/`!=`, read-only methods), multiple inheritance with **ambiguity errors**, interfaces, partials, four-tier visibility (public / `local` / `contained` / `held`) | Structs and function pointers | Single inheritance + interfaces + records | Structs + traits + composition |
| **Dispatch** | Virtual tables (vtables), most-derived wins; root-typed `Any` refs dispatch dynamically; held functions and the held enum contract (`of`/`values`) dispatch through the class name; the enum identity contract (`name`/`ordinal`) lives on the shared Enum root, reflectively over the metadata floor | Whatever you build — switches or hand-made vtables | All methods virtual by default | Static by default; `dyn` trait objects |
| **Override safety** | `replace` mandatory on overrides; `merge` for data/behavior composition; non-public members cannot be shadowed | None — nothing to override | `@Override` optional (advisory) | No override concept (no inheritance) |
| **Enums & matching** | Enhanced Enum algebraic sum types with payloads (used throughout the compiler's own AST); `match` with compile-time exhaustiveness, `default:` closures, and nested early returns | Plain `int` constants, no namespacing or checking | Enums + pattern `switch` (recent) | Enums + `match`, exhaustiveness enforced |
| **Generics** | `Class is Name of T` or `Class is Name[T1, T2: Default]`, monomorphized per concrete type argument (`GenericSpecializer`) | None — macro and `_Generic` tricks | Erasure with bounds | Monomorphized, bounds-checked |
| **Error handling** | Required defaults, callback pairs, `Result[T, E]`, `SpecError` / `SpecErrorHandler` | Return codes and `errno`, trivially ignored | Checked / unchecked exceptions | `Result<T, E>` + `?` propagation |
| **Iteration & scopes** | Loop keywords retired; `Loops` `as Function` methods (`while`, `repeat`, `until`, `times`, `range`, `downto`, `rangeStep`, `each`, `forever`) inline to native LLVM IR basic blocks with zero allocation and `Function of Boolean` early break/continue; scoped `as` eliminates callback pyramids | Primitive `while`/`for`/`break`; callbacks drift rightward | Primitive loops; `try-with-resources` | Primitive loops; `Drop` RAII |
| **Conditionals** | `if { ... } then { ... } else if { ... } then { ... } else { ... }`, `unless`, `try { ... } guard { ... }`, `match val when [ ... ]`, and `match [ ... ]` calls through the `Conditional` as-import, inlined to native branches; match tables as arm literals | Primitive `if`/`else` | Primitive `if`/`else` | Primitive `if`/`else`, expression-form |
| **Concurrency** | Language-level thread-safe types (`<<T>>` deep read-only with structural purity checks, `>>T<<` FIFO queues, `\|Scalar\|` lock-free atomics, `\|\|T\|\|` mutex-guarded shared objects) + isolated anonymous classes (`TaskWorker`, `ServiceWorker`, `ItemMapper`, `ItemVisitor`); structured lifetimes via `ThreadScope:open` + `Task` + `ThreadPool` (`forEach`, `map`, `mapFn`, `mapIndices`) + `ThreadPriority` + `Mutex`; compile-time scope-escape and mutable-capture rejection; async `File`/`Time`/`Http` | pthreads; no memory-model guarantees | Memory model + `java.util.concurrent` | Data races are compile errors |
| **Build model** | Compiles directly to LLVM IR with OS-sharded pure-Spec `sysabi` and pure-LLVM runtime objects (`spec_runtime_<os>.o`, zero C source), Merkle-cached `.a` library archives, and `specinit`, `specbuild` (`--installer`), `specinstaller`, `specbind`, `specunit`, `speclint`, `speclsp`, `specdbg`, `spechook`, `spectoolkit`, and `specifide`; self-hosted fixed point verified across Linux, macOS, and Windows | Native compilers, headers, make | Bytecode + JIT on the JVM | Native, Cargo ecosystem |
| **Runtime footprint** | Single static binary, no VM | Single binary, no VM | JVM required | Single binary, no VM |

Spec's distinguishing ground: the override discipline (`replace`/`merge`), flat copy-by-value `Form`s, never-null defaults, enforced exhaustiveness, a strict root contract (`Any`-typed values may only call root members — cast for the rest), and a compiler written in itself that reproduces its own LLVM IR seeds byte-for-byte on every build. Its standard library (`base:data` JSON/CSV/XML/binary codecs, `base:math` + `base:math:crypto` SHA/Ed25519/X25519/P256/AES-GCM/ChaCha20-Poly1305/JWT/X.509, `base:net` TCP/UDP/TLS 1.3/HTTP/WebSocket/FTP, `base:regex`, streaming `base:compress`, `base:unicode`, `base:cli`, `base:signal`, `base:theo`/`base:cli:cleo` TUI & CLI, `base:fabric`/`base:suit`/`base:scrap`/`base:stitch`/`base:wardrobe`/`base:chart`/`base:mold` desktop GUI + charts + 3D, `base:sys:Time`/`DateTime`/`IpcChannel`, `base:audio` PCM + effects, `base:sys:Uri`, `base:sys:font` (pure-Spec TrueType/emoji font engine on Linux and Windows; CoreText on macOS), `base:fiber`/`base:loom` (pure-Spec SIMD rasterizers), `base:fabric:svg`, `base:media` (`stb_image`, `miniaudio`, `ffmpeg`), `base:text` (`TextEdit`, `Patch`), and `base:lint` (`SpecLintOverrides`)) and CLI/GUI toolchain (`specinit`, `specbuild`, `specinstaller`, `specinstall-helper`, `specbind`, `specunit`, `speclint`, `speclsp`, `specdbg`, `spechook`, `spectoolkit`, `specifide`) cover end-to-end systems development with stricter compile-time guarantees than C.
