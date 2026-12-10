# Spec Programming Language

**Spec** is a statically typed, class-based programming language that compiles directly to native machine code via LLVM IR — and is **100% self-hosted**: the compiler is written in Spec and reproduces its own LLVM IR (`bootstrap/spec.ll`) and C OS PAL (`bootstrap/spec_runtime.c`) seeds byte-for-byte on every build. Memory is managed by pure-Spec automatic reference counting (`Arc`) over thread-local claim pools (`Pool`) and 64 KiB slab cartons (`Slab`) — no garbage collector and no GC pauses.

> **[README-FULL.md](README-FULL.md)** has the complete breakdown — design philosophies, full feature reference, module resolution, editor integration, and language comparison table. **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** defines **CIMV**, Spec's official application architecture standard.

---

## Key Highlights

- **Constructs Are Libraries, Not Keywords**: The grammar is frozen at **9 keywords**. Control flow (`if`, `unless`, `try`, `noneOf`, `match`, `while`, `repeat`, `until`, `times`, `range`, `each`) enters as ordinary standard-library `as Function` facility methods (`as Conditional()`, `as Loops()`) whose infix and literal-closure calls inline directly to native LLVM IR basic blocks with zero allocation.
- **First-Class Functions & Method References**: `Function` types carry full parameter and return signatures (`Function(InputEvent)`, `Function of Boolean(String, Int)`) with covariant returns, contravariant parameters, and compile-time call checking. Instance methods (`vm:onAppInput`), self methods (`handleClick`), `held` methods (`Math:clamp`), and constructors (`Point:init`) are all first-class `Function` values with bind-time vtable resolution.
- **Never Null**: `null` does not exist. Fallible lookups require explicit `default:` fallbacks or structured `Result` / `SpecError` handling, and member/method access on un-narrowed union types (`T | Nothing`) fails to compile.
- **One Error Currency**: Sync expected failures return `Result[T, E]`, async/scoped operations invoke `onError(SpecError of E)`, and `try` catches unwinds inline.
- **Thread-Safe Concurrency by Design**: Three language-level thread-safe type forms — deeply read-only `<<T>>` (compile-time purity checked), buffered FIFO queues `>>T<<`, and lock-free atomic scalars `|Scalar|` — paired with isolated anonymous classes (`Class of TaskWorker of R { (<<Config>> is cfg: cfg) ... }`) and structured `base:sys:thread` lifetimes (`ThreadScope`, `Task`, `ThreadPool`, `ParallelMapper`, `ServiceWorker`).
- **Full-Stack Standard Library**: Pure-Spec networking & TLS 1.3 (`base:net`), cryptography (`base:math:crypto`), JSON (`base:data`), regex & compression (`base:regex`, `base:compress`), structured concurrency (`base:sys:thread`), reactive signals (`base:signal`), audio (`base:audio`), TUI (`base:theo`, `base:cleo`), and a retained GPU/software-composited desktop GUI stack (`base:fabric`, `base:suit`, `base:scrap`, `base:stitch`, `base:wardrobe`, `base:mold`).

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
local [Int] is doubled: numbers:map(transform: { (Int is n) of Int return n * 2; });
```

### Thread-Safe Concurrency & Isolated Anonymous Classes

```spec
local <<Config>> is cfg: Config(label: 'compile', factor: 6);
local >>String<< is logs: ();
local |Int| is hits: 0;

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
| `contained` | Protected and final (visible to subclasses, cannot be overridden) |
| `replace` | Override an ancestor member (mandatory on public overrides) |
| `merge` | Compose with an ancestor member (concatenate `Array`/`List` fields or delegate via `(args...)`) |
| `held` | Class-scoped singleton member (`ClassName:member`) |
| `is` | Bind a name to a declaration/value; equality check in comparisons |
| `as` | Type cast, numeric/base cast (`Hex`/`Bin`/`Oct`), instance import (`as Output()`), infix callable modifier (`as Function`), or scoped region desugaring (`as: call;`) |
| `of` | Parent class list (before name) or single generic type / function return parameter (`Box of T`, `Function of Int`) |
| `return` | Return from a method (optional for a single trailing expression before `}`) |

`Any`, `Object`, `Class`, `Partial`, `Interface`, and `Enum` are declaration types (provided by the default statically linked `specobj` compiler plugin in `plugins/specobj/`), not keywords. Multi-argument generics use square brackets (`Map[K, V]`, `Result[T, E]`, `Pair[A, B]`).

---

## Getting Started

See [DEPENDENCIES.md](DEPENDENCIES.md) for platform prerequisites (`clang` on Linux/macOS/Windows MSYS2).

```bash
# 1. Bootstrap the compiler and verify the self-hosting fixed point
./bootstrap.sh

# 2. Build the core tooling (specbuild, specunit, speclint, specinit, speclsp, specdbg)
bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s plugins/specobj/src -s tooling/src -o bin/specbuild
bin/specbuild utilities/specunit/specunit.json
bin/specbuild utilities/speclint/speclint.json
bin/specbuild utilities/specinit/specinit.json
bin/specbuild utilities/speclsp/speclsp.json
bin/specbuild utilities/specdbg/specdbg.json

# 3. Run the full test suite (all 5 TestScope waves) and linter
bin/specunit -t .
bin/speclint .
```

### Building & Running Examples

```bash
# Hello World
bin/spec -i examples/helloworld/src/HelloWorld.spec -s examples/helloworld/src -o bin/helloworld
./bin/helloworld --name Daniel

# SpecEdit (desktop GUI text editor) & SuitShowcase (GUI widget showcase)
bin/specbuild examples/specedit/specedit.json
bin/specbuild examples/suitshowcase/suitshowcase.json

# CleoWeather (pure-Spec HTTPS + TLS 1.3 terminal app)
bin/specbuild examples/cleoweather/cleoweather.json
```

### Debugging

```bash
bin/spec --debug -i examples/helloworld/src/HelloWorld.spec -s examples/helloworld/src -o helloworld_dbg
bin/specdbg --break examples/helloworld/src/HelloWorld.spec:15 ./helloworld_dbg
```

See [SPEC-DEBUGGING.md](SPEC-DEBUGGING.md) for `specdbg` batch/JSON/tracepoint modes, cross-thread inspection, and `support/spec-gdb.py`.

---

## Documentation

- **[README-FULL.md](README-FULL.md)** — Detailed design philosophies, full feature list, module resolution, and language comparison.
- **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** — Official **CIMV** (Coordinator–Interface–Model–View) application architecture standard for Spec applications (GUI, TUI, CLI, and services).
- **[Documentation Portal](docs/README.md)** — Central index for language, standard library, tooling, and style docs:
  - **[Language Guide](docs/language/README.md)**
  - **[Standard Library Reference](docs/packages/README.md)**
  - **[Tooling & Compiler Guide](docs/tooling/README.md)**
  - **[Code Style & SpecDoc Guide](docs/STYLE_GUIDE.md)**
- **[DEPENDENCIES.md](DEPENDENCIES.md)** — Build and runtime dependencies across Linux, macOS, and Windows.
- **[README-PERFORMANCE.md](README-PERFORMANCE.md)** — Cross-language benchmarks (`support/run_benchmarks.sh`).

---

## License

Licensed under the MIT License. See [LICENSE](LICENSE) for details.
