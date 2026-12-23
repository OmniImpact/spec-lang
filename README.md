# Spec Programming Language

**Spec** is a statically typed, class-based language that compiles to native machine code via LLVM IR. It is **100% self-hosted with zero C runtime/PAL source**: the compiler and OS layer (`base:sysabi`) are written in Spec, bootstrap from pure-LLVM IR seeds (`bootstrap/spec.ll.gz`, `bootstrap/sysabi-<os>.ll.gz`, and `bootstrap/runtime-<os>.ll.gz`), and verify their emitted LLVM IR byte-for-byte. Memory is managed with automatic reference counting (`Arc`) over thread-local claim pools (`Pool`) and 64 KiB slab cartons (`Slab`) instead of a garbage collector.

> See **[README-FULL.md](README-FULL.md)** for the full language reference and **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** for **CIMV**, Spec's application architecture standard.

---

## Quick Start

```bash
# 1. Clone and install the Spec toolchain + standard library
git clone https://github.com/OmniImpact/spec-lang.git && cd spec-lang
./bootstrap.sh install

# 2. Create and run a project anywhere
specinit my_app && cd my_app      # or: specinit --gui my_gui / specinit --lib my_lib
specbuild run
specunit -t tests
speclint .
```

Check out **[GETTING_STARTED.md](GETTING_STARTED.md)** for platform prerequisites on Linux, macOS, and Windows, step-by-step setup commands, guidance on the built-in utilities for building, testing, linting, and debugging, and how to enable advanced multimedia support with third-party libraries such as FFmpeg.

---

## Key Highlights

- **Constructs Are Libraries, Not Keywords**: The grammar is frozen at **9 keywords**. Control flow (`if`, `unless`, `try`, `noneOf`, `match`, `while`, `repeat`, `until`, `times`, `range`, `each`) enters as ordinary standard-library `as Function` facility methods (`as Conditional()`, `as Loops()`) whose infix and literal-closure calls inline directly to native LLVM IR basic blocks with zero allocation.
- **First-Class Functions & Method References**: `Function` types carry full parameter and return signatures (`Function(InputEvent)`, `Function of Boolean(String, Int)`) with covariant returns, contravariant parameters, and compile-time call checking. Instance methods (`vm:onAppInput`), self methods (`handleClick`), `held` methods (`Math:clamp`), and constructors (`Point:init`) are all first-class `Function` values with bind-time vtable resolution.
- **Never Null**: `null` does not exist. Fallible lookups require explicit `default:` fallbacks or structured `Result` / `SpecError` handling, and member/method access on un-narrowed union types (`T | Nothing`) fails to compile.
- **One Error Currency**: Sync expected failures return `Result[T, E]`, async/scoped operations invoke `onError(SpecError of E)`, and `try` catches unwinds inline.
- **Thread-Safe Concurrency by Design**: Four language-level thread-safe type forms — deeply read-only `<<T>>` (compile-time purity checked), buffered FIFO queues `>>T<<`, lock-free atomic scalars `|Scalar|`, and mutex-guarded shared mutable objects `||T||` (value-returning, compile-time escape-checked `with(action:)`, and `set(value:)`) — paired with isolated anonymous classes (`Class of TaskWorker of R { (<<Config>> is cfg: cfg) ... }`) and structured `base:sys:thread` lifetimes (`ThreadScope`, `Task`, `ThreadPool`, `ServiceWorker`, `Mutex`).
- **Full-Stack Standard Library**: Pure-Spec networking & TLS 1.3 (`base:net`), cryptography (`base:math:crypto`), JSON (`base:data`), regex & compression (`base:regex`, `base:compress`), text editing & diffs (`base:text`), structured concurrency (`base:sys:thread`), reactive signals (`base:signal`), audio & opt-in media decoding (`base:audio`, `base:media`), pure-Spec TrueType/emoji fonts (`base:sys:font`), TUI & CLI (`base:theo`, `base:cli:cleo`), and a retained GPU/software-composited desktop GUI stack (`base:fiber`, `base:loom`, `base:fabric`, `base:fabric:svg`, `base:suit`, `base:scrap`, `base:stitch`, `base:wardrobe`, `base:mold`).
- **Batteries-Included Tooling & IDE**: Self-hosted `specbuild`, `specbind`, `specinit`, `specunit` (pipelined multi-scope test runner), `speclint` (auto-fixing linter), `specdbg` (DAP debugger), `speclsp` (LSP server), `spectoolkit` (docs/lint/test GUI), and **`specifide`** — Spec's native desktop IDE.

---

## Hello World & Taste of Spec

```spec
Class is HelloWorld{
	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', as Output()]
	];

	replace Function is init(Map[String, String] is args){
		local String is name: args:getString(key: 'name', default: 'User');
		line("Hello, {{name}}");
	}
}
```

### Control Flow, Enums, and Collections

```spec
merge [[String]] is using: [
	['base', 'sys', as Output()],
	['base', 'struct', Array]
];

# Subclasses of Class inherit `as Conditional()` and `as Loops()` automatically:
local String is grade: if { score >= 90 } then { 'A' } else if { score >= 70 } then { 'B' } else { 'C' };

# Target-typed shorthand initializers omit redundant constructor names
local Array of Int is numbers: ();

# Predicate table matching (replaces nested if/else pyramids)
match [
	{ score >= 90 }: { line('Excellent'); },
	{ score >= 70 }: { line('Good'); },
	else:            { line('Needs work'); }
]

# Algebraic tagged-union enums with exhaustiveness-checked match
Enum is Outcome {
	Ok(String is data),
	Err(Int is code, String is msg),
	Pending
}

match res when [
	Outcome:Ok:      { (String is data) line("OK: {{data}}"); },
	Outcome:Err:     { (Int is code, String is msg) line("Err {{code}}: {{msg}}"); },
	Outcome:Pending: { line('Pending...'); }
]

# Zero-allocation inlined loops
local Int is i: 0;
while { i < 5 } {
	line("count: {{i}}");
	i++;
}

repeat 3 {
	line('hello!');
}

# Collection combinators with block-parameter shorthand
local Array of Int is doubled: numbers:map(transform: { (Int is n) of Int return n * 2; });
```

### Thread-Safe Concurrency & Isolated Anonymous Classes

```spec
local <<Config>> is cfg: Config(label: 'compile', factor: 6);
local >>String<< is logs: ();
local |Int| is hits: 0;
local ||Map[String, Int]|| is totals: Map();

ThreadScope:open(
	onError: local Function of Boolean(SpecError is err){ return false; },
	body: { (ThreadScope is scope)
		local Task of Int is t: scope:spawn(
			priority: ThreadPriority:HIGH,
			worker: Class of TaskWorker of Int {
				(<<Config>> is cfg: cfg, >>String<< is logs: logs, |Int| is hits: hits)
				replace Function of Int is run(){
					logs:push(item: cfg:label);
					hits:add(delta: 1);
					return cfg:factor * 7;
				}
			}
		);
		local Int is answer: t:await();
	}
);
```

See [stdlib/src/base/sys/thread/README.md](stdlib/src/base/sys/thread/README.md) for pools, background services, parallel mappers, and signal-queue bridges.

### The 9 Keywords

| Keyword | Role |
|---|---|
| `local` | Private to the declaring class |
| `contained` | On members: protected and final (visible to subclasses, cannot be overridden). On types (`contained Class`/`Partial`/`Interface`/`Enum`): package-private to the declaring namespace |
| `replace` | Override an ancestor member (mandatory on public overrides) |
| `merge` | Compose with an ancestor member (concatenate `Array`/`List` fields or delegate via `(args...)`) |
| `held` | Class-scoped singleton member (`ClassName:member`) |
| `is` | Bind a name to a declaration/value; equality check in comparisons |
| `as` | Type cast, numeric/base cast (`Hex`/`Bin`/`Oct`), instance import (`as Output()`), infix callable modifier (`as Function`), or scoped region desugaring (`as: call;`) |
| `of` | Parent class list (before name) or single generic type / function return parameter (`Box of T`, `Function of Int`) |
| `return` | Return from a method (optional for a single trailing expression before `}`) |

`Any`, `Object`, `Class`, `Partial`, `Interface`, and `Enum` are declaration types (provided by the default statically linked `specobj` compiler plugin in `plugins/specobj/`), not keywords. Multi-argument generics use square brackets (`Map[K, V]`, `Result[T, E]`, `Pair[A, B]`).

---

## Application Architecture (CIMV)

Spec applications follow **CIMV (Coordinator–Interface–Model–View)** across desktop GUI (`base:suit`/`base:stitch`), TUI (`base:theo`), CLI (`base:cli`/`base:cli:cleo`), and network services (`base:net`):

- **Model (`model/`)** — Pure domain state and business rules with zero UI, transport, or I/O dependencies.
- **Interface (`coordinator/interfaces/`)** — Cohesive `Interface` capability contracts grouping reactive `Emitter`s and intent methods (e.g., `IFindReplaceCoordinator`), plus narrow outbound host/I/O ports.
- **Coordinator (`coordinator/`)** — Owns application state, `base:signal` emitters, intent handlers, and I/O orchestration.
- **View (`view/`)** — Pure declarative boundary with zero business logic, state branching, or domain I/O; binds directly to Interfaces via reactive `Emitter`s and first-class method references (`coord:onSave`, `coord:findNext`).

Unidirectional ownership (**View → Interface (Coordinator) → Model**) keeps applications cycle-free under Spec's ARC and avoids prop-drilling by hoisting cohesive **Interfaces** instead of loose field/callback lists. See **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** for the full specification, pure-view rules, and application profiles.

---

## Building, Testing & Debugging

```bash
# Run the repo test suite and linter
bin/specunit -t .
bin/speclint .

# Build & run Specifide (native Spec IDE)
bin/specbuild utilities/specifide/specifide.json

# Build examples
bin/spec -i examples/helloworld/src/HelloWorld.spec -s examples/helloworld/src -o bin/helloworld
./bin/helloworld --name Daniel
bin/specbuild examples/specedit/specedit.json
bin/specbuild examples/suitshowcase/suitshowcase.json
bin/specbuild examples/cleoweather/cleoweather.json

# Debug with specdbg
bin/spec --debug -i examples/helloworld/src/HelloWorld.spec -s examples/helloworld/src -o helloworld_dbg
bin/specdbg --break examples/helloworld/src/HelloWorld.spec:15 ./helloworld_dbg
```

See [SPEC-DEBUGGING.md](SPEC-DEBUGGING.md) for batch, JSON, and tracepoint modes in `specdbg`, cross-thread inspection, and `support/spec-gdb.py`.

---

## Documentation

- **[GETTING_STARTED.md](GETTING_STARTED.md)**: Platform prerequisites, toolchain installation, starting projects with `specinit`, guidance on built-in utilities for building, testing, linting, and debugging, and third-party media library support.
- **[README-FULL.md](README-FULL.md)**: Detailed design philosophies, full feature list, module resolution, and language comparison.
- **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)**: Official **CIMV** (Coordinator-Interface-Model-View) application architecture standard for Spec applications (GUI, TUI, CLI, and services).
- **[Documentation Portal](docs/README.md)**: Central index for language, standard library, tooling, and style docs:
  - **[Language Guide](docs/language/README.md)**
  - **[Standard Library Reference](docs/packages/README.md)**
  - **[Tooling & Compiler Guide](docs/tooling/README.md)**
  - **[Code Style & SpecDoc Guide](docs/STYLE-GUIDE.md)**
- **[Utilities](utilities/README.md)**: `specbuild`, `specbind`, `specinit`, `specunit`, `speclint`, `specdbg`, `speclsp`, `spechook`, `spectoolkit`, and `specifide`.
- **[Examples](examples/README.md)**: 18 CLI, TUI, HTTP, audio, Vulkan 3D, vector/SVG, media, and desktop GUI apps.
- **[README-PERFORMANCE.md](README-PERFORMANCE.md)**: Cross-language benchmarks (`support/run_benchmarks.sh`).

---

## License

Licensed under the Apache License 2.0
See [LICENSE](LICENSE) for details.
