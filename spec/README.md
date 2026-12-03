# Spec Documentation

Welcome to the **Spec** language documentation portal. Use the links below to explore language features, standard library packages, compiler tooling, and architectural specifications.

---

## Documentation Sections

### 1. [Language Guide](language/README.md)
Comprehensive reference for the Spec language syntax, typing rules, and execution semantics:
- **[Syntax & Structure](language/README.md#language-syntax--structure)**: Classes, entrypoints, variable declarations, monomorphized generic classes (`Class is Box of T`), default parameter values, capturing closures, and `using` imports.
- **[Types & Literals](language/README.md#types--literals)**: `Int`, `Byte`/`UInt8`/`UInt16`/`UInt32`/`UInt64`, `Float`, `Str`/`String` (double vs single quote), `Boolean`, `Any`, generic collections (`Array of T`, `List of T`, `Map of K to V`), map literals (`['k': v]`), and algebraic tagged union `Enum`s.
- **[Never Null Philosophy](language/README.md#the-never-null-standard)**: Why `null` values do not exist in Spec, deferred initialization, and default fallbacks.
- **[Control Flow & Iteration](language/README.md#control-flow--branching)**: `if` branching, pattern and predicate `match` with payload destructuring, and the decoupled iterator model (`Loops`).
- **[Unblockable Concurrency Model](language/README.md#unblockable-concurrency--iteration-model)**: Decoupled iterators (`Loop`, `LoopControl`) and event-driven I/O (`InputHandler`).

---

### 2. [Standard Library Packages](packages/README.md)
Reference manual for the standard library implemented in Spec (`spec/lib/`):
- **[`base:math`](packages/README.md#2-basemath)** & **`base:math:crypto`**: Trigonometry, rounding, random generation, pure Spec helpers (`abs`, `min`, `max`, `clamp`), plus SHA-256/HMAC/HKDF, X25519, ChaCha20-Poly1305, AES-128-GCM, and X.509 DER/PEM/CA verification.
- **[`base:struct`](packages/README.md#3-basestruct)**: Dynamic arrays (`Array` with `map`, `fold`, `filter`, `each`), growing hash tables (`Map` with `each`, literals, and bracket indexing), and typed `List` (with `List of Byte` binary helpers).
- **[`base:iterator`](packages/README.md#4-baseiterator)**: The decoupled iteration abstractions (`Loop`, `LoopControl`).
- **[`base:data`](packages/README.md)**: Native JSON parser and serializer (`Json`).
- **[`base:cli`](packages/README.md)**, **[`base:compress`](packages/README.md)**, **[`base:regex`](packages/README.md)**, **[`base:unicode`](packages/README.md)**, **[`base:signal`](packages/README.md)**: CLI argument parsing, Gzip/DEFLATE/CRC32, pure-Spec regex (`Arex`), Unicode helpers, and reactive emitters (`SignalBag`).
- **[`base:net`](packages/README.md)**: TCP sockets (`Socket`), `Url`, async HTTP/1.1 client (`Http`), and pure-Spec TLS 1.3 (`TlsClient`, `TlsVerifier`).
- **[`base:suit`](packages/README.md)**, **[`base:fabric`](packages/README.md)**, **[`base:scrap`](packages/README.md)**, **[`base:wardrobe`](packages/README.md)**, **[`base:mold`](packages/README.md)**: Desktop GUI runtime, 2D vector/theme engine, composable widgets, high-level views (`CodeEditorView`, `FileDialog`), and 3D Vulkan helpers.
- **[`base:theo`](packages/README.md)** & **[`base:cleo`](packages/README.md)**: Terminal UI frameworks (reactive TUI `Theo` and thread-safe progress/sections `Cleo`).
- **[`base:audio`](packages/README.md)**: Raw PCM audio output (`Audio`).
- **[`base:sys`](packages/README.md#5-basesys)**: Control-flow providers (`Conditional`, `Loops`), console and file I/O (`Output`, `Input`, `Stderr`, `File`), OS CSPRNG (`Mem:randomBytes`), high-resolution timing and calendar dates (`Time`, `DateTime`), cross-platform paths (`Uri`), terminal escapes (`Ansi`), and structured concurrency (`ThreadScope`, `Task`, `Process`, `Parallel`, `Box`).

---

### 3. [Tooling & Compiler Guide](tooling/README.md)
Guide for building, running, linting, and editing Spec code:
- **[Compiler CLI (`spec`)](tooling/README.md#compiler-cli-spec)**: Self-hosted bootstrap (`./bootstrap.sh`), CLI flags (`-i`, `-o`, `--emit-llvm`, `--emit-runtime`), multi-file compilation, `SpecOptimizer` passes, and LLVM IR code generation.
- **[Project Scaffolder & Build Orchestrator (`specinit`, `specbuild`)](tooling/README.md)**: Project initialization and `specbuild.json` manifest-driven builds, tests, and linting.
- **[Code Standards & Linter (`speclint`)](tooling/README.md#code-standards--built-in-linter)**: Reflection-based lint rules — tab indentation, brace alignment, AST idioms, and instance-model audits.
- **[Kate Editor Syntax Highlighting](tooling/README.md#kate--kwrite-syntax-highlighting)**: Installation and XML definition rules for Kate and KWrite.

---

### 4. [Code Style & SpecDoc Guide](STYLE_GUIDE.md)
Official code style conventions, architectural idioms, and documentation standard:
- **[Formatting Rules](STYLE_GUIDE.md#2-code-formatting--layout)**: Hard tabs, OTBS braces, whitespace rules, and naming conventions.
- **[SpecDoc Standard](STYLE_GUIDE.md#5-specdoc-documentation-standard)**: Doc comments (`##`, `#!`), standard tags (`@param`, `@return`, `@fallback`, `@example`), and cross-referencing.

---

### 5. [Roadmap to Self-Hosting](language/README.md#roadmap-to-self-hosting)
Tracks the evolution of the Spec compiler to full self-hosting in Spec.

---

## Quick Navigation

| Target | Description | Path |
|---|---|---|
| 🏠 **Repository Root** | Project home & quickstart | [README.md](../README.md) |
| 📖 **Language Guide** | Syntax, types, control flow | [spec/language/README.md](language/README.md) |
| 📦 **Standard Packages** | Standard library API reference | [spec/packages/README.md](packages/README.md) |
| 📚 **Standard Library (`spec/lib`)** | Per-package READMEs, DOCS guides & `.spec` APIs | [spec/lib/README.md](lib/README.md) |
| 🛠️ **Tooling Guide** | Compiler, linter, editor plugins | [spec/tooling/README.md](tooling/README.md) |
| 📜 **Code Style & SpecDoc** | Style guide and SpecDoc documentation standard | [spec/STYLE_GUIDE.md](STYLE_GUIDE.md) |
| 📂 **Examples** | Demo programs | [examples/](../examples) |
| 🧪 **Library & Language Tests** | Unit and negative test suites | [test/](../test) |
| 🔬 **Compiler Tests** | Lexer, parser, checker, optimizer, and LLVM IR suites | [testcompiler/](../testcompiler) |
| 🗺️ **Alpha Roadmap** | 0.1 Alpha milestones and status | [ROADMAP-ALPHA.md](../ROADMAP-ALPHA.md) |
| ⚙️ **Compiler Dev Guide** | Bootstrap ratchet and contributor discipline | [KNOWLEDGE-SPECDEV.md](../KNOWLEDGE-SPECDEV.md) |
