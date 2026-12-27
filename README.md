# Spec Programming Language

**Spec** is a statically typed, native language that compiles directly to machine code via LLVM IR. It is **100% self-hosted with zero C runtime source**: the compiler and OS layer (`base:sysabi`) are written in Spec, bootstrap from pure-LLVM IR seeds, and reproduce their own seed byte-for-byte.

> **[README-FULL.md](README-FULL.md)** for the complete breakdown · **[GETTING_STARTED.md](GETTING_STARTED.md)** for setup · **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** for **CIMV**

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

See **[GETTING_STARTED.md](GETTING_STARTED.md)** for Linux/macOS/Windows prerequisites, step-by-step installation, installers, and optional media libraries (`ffmpeg`, `stb_image`, `miniaudio`).

---

## Key Highlights

- **9-keyword grammar** — `local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`.
- **Library-defined control flow** — `if`, `unless`, `try`, `match`, `while`, `repeat`, `times`, `range`, and `each` inline to zero-allocation LLVM IR.
- **Inline value `Form`s** — Flat copy-by-value aggregates with read-only methods and structural `==`/`!=`.
- **Never null** — No `null` exists; fallible reads require `default:` or `Result[T, E]`.
- **One error currency** — Sync `Result[T, E]`, async `onError(SpecError of E)`, and inline `try { ... } guard { ... }`.
- **Plugin-based OOP** — `Object`, `Class`, `Partial`, `Interface`, `Enum`, and `Form` live in `plugins/specobj/`.
- **First-class functions & method refs** — Typed `Function of R(A, B)` signatures with bind-time vtable dispatch (`vm:onClick`, `Point:init`).
- **Four thread-safe types** — Deep read-only `<<T>>`, FIFO queues `>>T<<`, lock-free atomics `|Scalar|`, and mutex-guarded `||T||`.
- **Isolated anonymous workers** — Self-contained `Class of TaskWorker of R` dispatched straight to `ThreadScope:spawn`.
- **Single-transfer move checking** — Transfer unaliased locals into `spawn` or `q:transfer(...)` with compile-time use-after-move errors.
- **ARC + escape-analyzed stack alloc** — No GC: pure-Spec `Arc` (with cycle pruning), `Pool`, 64 KiB `Slab` cartons, and `StackAllocPass`.
- **Zero-C self-hosted compiler** — Pure-Spec OS ABI (`base:sysabi`) with Merkle-cached `.a` library archives and byte-identical bootstrap.
- **Networking & TLS 1.3** — `Socket`, `UdpSocket`, `Http`/`HttpServer`, `WebSocket`, `Ftp`, and pure-Spec `TlsClient`/`TlsServer`.
- **Pure-Spec cryptography** — `Sha256`, `Sha512`, `Ed25519`, `X25519`, `P256`, `Aes128Gcm`/`Aes256Gcm`, `ChaCha20Poly1305`, `Jwt`, `X509`.
- **Data, regex & compression** — `Json` (+ `JsonMapper`), `Csv`, `Xml`, binary codecs, `Arex` regex, streaming `Gzip`/`Deflate`/`Crc32`.
- **Desktop GUI & 3D stack** — Pure-Spec SIMD rasterizers (`fiber`, `loom`), SVG, TrueType/emoji fonts, `suit`, `scrap`, `stitch`, `wardrobe`, `chart`, `mold` (Vulkan).
- **Terminal & CLI UI** — Full-screen reactive TUIs (`base:theo`) and themed concurrent CLI dashboards (`base:cli:cleo`).
- **Audio & media codecs** — Raw PCM playback (`base:audio` + effects) and opt-in `base:media` (`stb_image`, `miniaudio`, `ffmpeg`).
- **Batteries-included toolchain** — `specbuild` (`--installer`), `specbind`, `specinit`, `specunit`, `speclint` (auto-fix), `specdbg` (DAP), `speclsp`, `spectoolkit`, `specifide`.

*Details, semantics, and language comparisons live in **[README-FULL.md](README-FULL.md)**.*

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

### Value `Form`s, Enums, Matching & Loops

```spec
# Flat value aggregate: copy-by-value, read-only methods, structural == / !=
Form is Point{
	Int is x: 0;
	Int is y: 0;

	replace Function of String is toString(){ "({{x}}, {{y}})" }
}

local Point is a: Point(x: 3, y: 4);
local Point is b: a;
b:x: 10;                                    # mutates copy 'b'; 'a' stays (3, 4)

# Exhaustiveness-checked tagged-union enum + match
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

# Value-yielding conditional, Array combinators, and zero-alloc loops
local String is grade: if { score >= 90 } then { 'A' } else { 'B' };
local Array of Int is numbers: Array([1, 2, 3]);
local Array of Int is doubled: numbers:map(transform: { (Int is n) of Int return n * 2; });
repeat 3 { line('tick'); }
```

### Thread-Safe Concurrency

```spec
local <<Config>> is cfg: Config(label: 'build', factor: 6);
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

See **[docs/language/README.md](docs/language/README.md)** for full syntax and **[stdlib/src/base/sys/thread/README.md](stdlib/src/base/sys/thread/README.md)** for pools, services, and `transfer`.

---

## Application Architecture (CIMV)

Spec apps follow **CIMV (Coordinator–Interface–Model–View)** across GUI, TUI, CLI, and services:

- **Model** (`model/`) — Pure domain state and `Form` value records; zero UI or I/O.
- **Interface** (`coordinator/interfaces/`) — Cohesive capability contracts (`Emitter`s + intents) and outbound ports.
- **Coordinator** (`coordinator/`) — State, signals, intent handlers, and I/O orchestration.
- **View** (`view/`) — Pure declarative boundary wired to Interfaces via method references (`coord:onSave`).

Unidirectional ownership (**View → Interface → Model**) keeps apps cycle-free under ARC. See **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)**.

---

## Common Commands

```bash
bin/specunit -t .                                  # Run full test suite
bin/speclint .                                     # Lint repository
bin/specbuild examples/specedit/specedit.json      # Build SpecEdit
bin/specbuild utilities/specifide/specifide.json   # Build Specifide IDE
bin/specdbg --break src/Main.spec:15 ./app_dbg     # Debug with DAP CLI
```

See **[SPEC-DEBUGGING.md](SPEC-DEBUGGING.md)** for batch, JSON, and tracepoint debugging.

---

## Documentation

- **[GETTING_STARTED.md](GETTING_STARTED.md)** — Prerequisites, install, `specinit`, `specbuild`, media libs
- **[README-FULL.md](README-FULL.md)** — Design philosophy, full feature breakdown, bootstrapping, comparison table
- **[ARCHITECTURE-SPEC.md](ARCHITECTURE-SPEC.md)** — CIMV standard, pure-view rules, library/utility patterns
- **[SPEC-AGENTS.md](SPEC-AGENTS.md)** — Agentic workflow setup (`specinit --agentic`, `AGENTS.md`, hooks)
- **[Documentation Portal](docs/README.md)** — [Language Guide](docs/language/README.md) · [Standard Library](docs/packages/README.md) · [Tooling](docs/tooling/README.md) · [Style & SpecDoc](docs/STYLE-GUIDE.md)
- **[Utilities](utilities/README.md)** — `specbuild`, `specbind`, `specinit`, `specinstaller`, `specunit`, `speclint`, `specdbg`, `speclsp`, `spechook`, `spectoolkit`, `specifide`
- **[Examples](examples/README.md)** — 18 CLI, TUI, HTTP, audio, Vulkan 3D, SVG, media, and desktop GUI apps
- **[README-PERFORMANCE.md](README-PERFORMANCE.md)** — Cross-language benchmarks (`support/run_benchmarks.sh`)

---

## License

Licensed under the Apache License 2.0. See [LICENSE](LICENSE).
