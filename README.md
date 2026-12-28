# Spec Programming Language

**Spec** is a fast, statically typed language that compiles straight to native code with no garbage collector and no C runtime. The compiler, standard library, and OS layer are all written in Spec.

> **[README-FULL.md](README-FULL.md)** for the full deep dive · **[GETTING_STARTED.md](GETTING_STARTED.md)** for setup · **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** for app architecture

---

## Quick Start

```bash
git clone https://github.com/OmniImpact/spec-lang.git && cd spec-lang
./bootstrap.sh install

specinit my_app && cd my_app      # or: --gui / --lib / --agentic
specbuild run
specunit -t tests
speclint .
```

See **[GETTING_STARTED.md](GETTING_STARTED.md)** for platform prerequisites, installation options, packaging installers, and optional media support.

---

## Key Highlights

- **Only 9 keywords** — `local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`.
- **Control flow as libraries** — `if`, `unless`, `try`, `match`, `while`, `repeat`, `times`, `range`, and `each` are ordinary functions that still run at native speed.
- **Copy-by-value data (`Form`)** — Simple data records that copy cleanly, keep methods read-only, and compare by value.
- **Compile-time metaprogramming (`:`)** — Write reusable base methods with `:` self-scope types, `each :variants()`, and `each :fields()` that specialize directly onto subclasses at compile time — no synthesized fields, no runtime reflection.
- **Lean & full-featured collections** — Fast shorthand `[T]` (`List`) and `[K: V]` (`Table`) for everyday data and `['k': v]` literals, plus full-featured `Array` and `Map` with rich combinators and sorting.
- **No `null`** — Missing values must be handled with defaults or explicit results, eliminating null-pointer crashes.
- **Consistent error handling** — One error model works across both normal and background code, with `Result`, `try { ... } guard { ... }`, and error callbacks.
- **Pluggable object system** — Classes, interfaces, mixins (partials), enums, and value types come from a plugin instead of being locked into the core syntax.
- **Functions as values** — Pass functions and object methods (`vm:onClick`) directly as type-checked callbacks.
- **Compiler-checked thread safety** — Dedicated wrappers for shared read-only data (`<<T>>`), message queues (`>>T<<`), atomic counters (`|T|`), and locked state (`||T||`) prevent data races.
- **Safe background tasks** — Spawn self-contained workers that run concurrently without sharing mutable state.
- **One-way value transfers** — Move a value into another thread once; the compiler stops you from accidentally reusing it.
- **Automatic memory, no GC pauses** — Reference counting with cycle cleanup, scoped memory pools, and automatic stack allocation keep memory usage predictable.
- **Zero-C self-hosted compiler** — Integrate with OS and library ABIs without writing a line of C, exposed through typed, memory-managed Spec APIs.
- **Built-in networking & security** — TCP/UDP sockets, HTTP client and server, WebSockets, FTP, and native TLS 1.3 encryption.
- **Built-in cryptography** — Modern hashing, digital signatures, key exchange, authenticated encryption, JWTs, and X.509 certificates, all written in Spec.
- **Data, text & compression** — JSON (with automatic object mapping), CSV, XML, binary formats, regular expressions, and streaming gzip/deflate.
- **Desktop apps, charts & 3D** — Built-in 2D vector drawing, SVG, fonts with emoji support, reactive UI components, charts, and Vulkan 3D.
- **Terminal & CLI apps** — Build full-screen terminal interfaces and live progress dashboards right out of the box.
- **Audio & media** — Play audio with built-in effects, plus optional image, audio, and video decoding.
- **Complete toolchain included** — Project creator, builder, installer packager, binding generator, test runner, auto-fixing linter, debugger, language server, and IDE.

*Technical details, internals, and language comparisons live in **[README-FULL.md](README-FULL.md)**.*

---

## Taste of Spec

```spec
Class is HelloWorld{
	merge [[String]] is using: [
		['base', 'struct', Map],
		['base', 'sys', as Output()]
	];

	replace Function is init(Map[String, String] is args){
		local String is name: args:getString(key: 'name', default: 'World');
		line("Hello, {{name}}!");
	}
}
```

### Value Types, Enums, Matching & Loops

```spec
# Value type: copies cleanly, read-only methods, automatic == and !=
Form is Point{
	Int is x: 0;
	Int is y: 0;

	replace Function of String is toString(){ "({{x}}, {{y}})" }
}

local Point is a: Point(x: 3, y: 4);
local Point is b: a;
b:x: 10;                                    # mutates copy 'b'; 'a' stays (3, 4)

# Enum where the compiler verifies you handle every case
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

# Conditional expressions, tables, array transforms, and simple loops
local String is grade: if { score >= 90 } then { 'A' } else { 'B' };
local [String: Int] is scores: ['alice': 95, 'bob': 88];
local Array of Int is numbers: Array([1, 2, 3]);
local Array of Int is doubled: numbers:map(transform: { (Int is n) of Int return n * 2; });
repeat 3 { line('tick'); }
```

### Thread-Safe Concurrency

```spec
local <<Config>> is cfg: Config(label: 'build', factor: 6);   # read-only shared config
local >>String<< is logs: ();                                # thread-safe queue
local |Int| is hits: 0;                                      # atomic counter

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

See **[docs/language/README.md](docs/language/README.md)** for the full language guide and **[stdlib/src/base/sys/thread/README.md](stdlib/src/base/sys/thread/README.md)** for concurrency details.

---

## App Architecture (CIMV)

Spec uses a simple four-part pattern called **CIMV** across desktop, terminal, CLI, and server apps:

- **Model** (`model/`) — Your app's data structures; no UI or I/O.
- **Interface** (`coordinator/interfaces/`) — The contract of updates and actions between the UI and logic.
- **Coordinator** (`coordinator/`) — App state, event handling, and I/O.
- **View** (`view/`) — The UI or external entry point, wired straight to Interfaces (`coord:onSave`).

Because dependencies only flow one way (**View → Interface → Model**), apps stay easy to test and free of reference cycles. See **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)**.

---

## Common Commands

```bash
bin/specunit -t .                                  # Run all tests
bin/speclint .                                     # Check style and lint rules
bin/specbuild examples/specedit/specedit.json      # Build the SpecEdit editor
bin/specbuild utilities/specifide/specifide.json   # Build the Specifide IDE
bin/specdbg --break src/Main.spec:15 ./app_dbg     # Debug interactively
```

See **[SPEC-DEBUGGING.md](SPEC-DEBUGGING.md)** for scripted debugging, tracepoints, and crash triage.

---

## Documentation

- **[GETTING_STARTED.md](GETTING_STARTED.md)** — Setup, first project, building, installers, and media support
- **[README-FULL.md](README-FULL.md)** — Full technical overview, design philosophy, bootstrapping, and language comparison
- **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** — App structure guide (CIMV), library patterns, and design rules
- **[SPEC-AGENTS.md](SPEC-AGENTS.md)** — Setting up AI coding agents (`specinit --agentic`, hooks, and guidelines)
- **[Documentation Portal](docs/README.md)** — [Language Guide](docs/language/README.md) · [Standard Library](docs/packages/README.md) · [Tooling](docs/tooling/README.md) · [Style Guide](docs/STYLE-GUIDE.md)
- **[Utilities](utilities/README.md)** — Build tools, packager, test runner, linter, debugger, language server, and IDE
- **[Examples](examples/README.md)** — 18 sample apps covering CLI, terminal, web, audio, 3D, and desktop GUIs
- **[README-PERFORMANCE.md](README-PERFORMANCE.md)** — Benchmarks comparing Spec against other languages

---

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).
