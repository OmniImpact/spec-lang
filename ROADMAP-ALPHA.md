# Spec 0.1 Alpha Release Roadmap

This roadmap defines the core milestones, architectural cleanup tasks, tooling additions, and platform reliability goals required to take the **Spec Programming Language** to its first official release: **v0.1 Alpha**.

---

## 1. Vision & Release Objectives

The 0.1 Alpha release represents Spec's transition from an experimental self-hosting language to an accessible, reliable, and developer-ready systems language. The objectives for 0.1 Alpha are:

1. **Rock-Solid Self-Hosting Core**: Byte-identical compiler fixed point (`bootstrap/spec.ll` and `bootstrap/spec_runtime.c`), deterministic LLVM IR code generation with structural `SpecOptimizer` passes, pure-Spec runtime floor (`Arc`, `Pool`, `Arena`, `Intern`), and 100% test-suite green status.
2. **First-Class Developer Tooling**: A complete toolchain consisting of `spec` (compiler), `specunit` (test runner), `speclint` (linter), `specinit` (project initializer), `specbuild` (build orchestrator), and `speclsp` (Language Server Protocol server for IDE integration).
3. **Turnkey Installation**: Zero-friction setup on Linux with automated dependency checks and environment configuration.
4. **Clean, Extensible Architecture**: Modular rule-based linting, unified error reporting, native JSON serialization, and a clear abstraction layer isolating POSIX/platform-specific runtime code.

---

## 2. Core Compiler & Language Cleanup

### 2.1 Finalize Phase 0.5 Instance-Model Migration
- **Status**: **Completed** (`v0.000.100`).
- **Accomplishments**:
  - Migrated all non-exempt call sites (including `Conditional:dispatchScan` and throughout `spec/base/compiler`) to instance calls or explicit `held` functions.
  - Verified `speclint -a` reports **0 call site(s) must migrate** across the entire codebase.
  - Locked in the instance-model contract with strict typechecker enforcement and dedicated linter rules (`EncourageAsConditionalRule`, `EncourageAsLoopsRule`).

### 2.2 On-Demand Precompiled C Runtime Accelerator
- **Status**: **Completed**.
- **Accomplishments**:
  - `RuntimePrelude.spec` concatenates the scalar C OS PAL files from `spec/runtime/` (`pal_headers.h` + `pal_*.c`) for both cached object builds and standalone emission (`--emit-runtime` and `bootstrap/spec_runtime.c`).
  - Implemented an on-demand accelerator cache in `Driver.spec` located at `~/.cache/spec/runtime/` (`spec_runtime.c` and compiled `spec_runtime.o`).
  - Cold compile compiles `spec_runtime.o` via `clang -O2 -w -c`. Warm compiles emit LLVM IR and link `spec_runtime.o` directly.
  - **Stale/Corrupt Cache Auto-Purge**: If `clang` exits with a failure status, cached artifacts are automatically removed so the subsequent compile regenerates cleanly.
  - Added CLI flag `--clean-cache`.
  - Achieved ~2.7x compilation speedup on single-file builds while preserving byte-for-byte fixed-point bootstrap verification.

### 2.3 Compiler Diagnostic & Error Centralization
- **Status**: **Completed**.
- **Accomplishments**:
  - Expanded `spec/base/compiler/ErrorText.spec` into the central template vocabulary for Lexer, Parser, Loader, and TypeChecker errors.
  - Enhanced `spec/lib/base/sys/SourceLocation.spec` with span `length: Int` for structured source ranges.
  - Updated `spec/base/compiler/Error.spec` and `spec/base/compiler/checker/TypeError.spec` to carry structured `SourceLocation` spans (`file`, `line`, `col`, `length`).
  - Migrated hardcoded syntax, loader, and type error strings across `Parser.spec`, `Loader.spec`, and `TypeChecker.spec` to `ErrorText.spec`.
  - Verified byte-for-byte fixed-point bootstrap verification in `bootstrap.sh` and 100% green test suite in `specunit`.

### 2.4 Standard Library Expansion
- **Native JSON Serialization (`base:data:Json`)** [Completed]: Full-featured, pure Spec JSON library (`spec/lib/base/data/Json.spec`, `JsonNull.spec`, `JsonBool.spec`, `JsonNumber.spec`) providing bidirectional recursive descent parsing (`Json:parse`), typed getters (`getInt`, `getString`, `getBool`, `getFloat`, `getObject`, `getArray`), compact encoding (`Json:stringify`), and pretty printing (`Json:format`). Serves as the shared data interchange foundation for `<project>.json` manifests and `speclsp` JSON-RPC 2.0 communication. Verified with unit test suite `spec/tests/lib/TestJson.spec`.
- **Basic Networking / Sockets (`base:net:Socket`)** [Completed]: TCP client and server stream socket abstraction (`spec/lib/base/net/Socket.spec`) over the `base:sysinternal:Socket` floor.
- **Cross-Platform Paths & System Primitives** [Completed]: Implemented `base:sys:Uri` (`spec/lib/base/sys/Uri.spec`) for cross-platform path normalization and centralized temp/home/cache directory resolution; exposed `base:sys:Box` for shared heap cells; added `Parallel:sync` and `Parallel:syncWith` for safe multi-threaded synchronization.
- **Time & Clocks (`base:sys:Time`, `base:sys:DateTime`)** [Completed]: High-resolution monotonic and wall-clock timing (`monotonicNs`/`Us`/`Ms`, `nowMs`/`Ns`/`Sec`), sub-millisecond sleep (`sleepNs`/`Us`/`Ms`, `sleepUntilNs`), synchronous deadline-scheduled and asynchronous cancellable callback timers (`after`, `interval`, `every`, `setTimeout`, `setInterval`, `cancelTimer`), and calendar `DateTime` with UTC/local timezone support, duration arithmetic, and ISO-8601 formatting. Verified with `spec/tests/lib/TestTime.spec`.
- **Collections** [Completed]: Consistent APIs across `List`, `Array`, `Map`, `Deque`, `Stack`, `HashSet`, `PriorityQueue`, `Tree`, `TreeMap`, `TreeSet`, and `Sort` in `spec/lib/base/struct/`.

### 2.5 Modern Unit Testing Framework & Negative Test Suite Port
- **Status**: **Completed**.
- **Accomplishments**:
  - Extended `Assert` with structured assertion primitives: `Assert:compilerRejects(source:, expect:)`, `Assert:compilerRejectsFile(filePath:, expect:)`, and `Assert:runFails(source:, expect:)`.
  - Replaced ad-hoc loose negative test files with 9 structured, predictable `SpecUnitTest` classes: `TestNegativeReceivers`, `TestNegativeOverloads`, `TestNegativeHeld`, `TestNegativeImportsAndCasts`, `TestNegativeControlFlow`, `TestNegativeTypeSafety`, `TestNegativeClassModel`, `TestNegativeRuntime`, and `TestNegativeMultiFile`.
  - Organized multi-file fixture assets under `spec/tests/lang/negative/fixtures/` classified as `helper` files.
  - Achieved 100% green status across all test suites in `specunit`.

### 2.6 Language & AST Modernization
- **Status**: **Completed**.
- **Accomplishments**:
  - **Unified Closure Capture Semantics**: Implemented shared mutable closure captures backed by `base:sys:Box` heap cells.
  - **Enhanced Enum Sum Types & AST Migration**: Migrated `Statement` and `Expression` AST nodes from fat classes to Enhanced Enums, retiring `StatementKind` and `ExpressionKind`.
  - **Pattern Matching Ergonomics**: Added support for `match` `default:` closures and nested early returns in value-form arms.

---

## 3. Modular, Reflection-Based Linter (`speclint`)

- **Status**: **Completed** (`v0.000.100`).
- **Accomplishments**:
  - Replaced monolithic `Linter.spec` with a pluggable, reflection-driven engine in `spec/lib/base/tooling/lint/` (`Linter.spec`, `LintRule.spec`, `LintRunner.spec`, `FixApplier.spec`) mirroring the design of `SpecUnitRunner`.
  - Defined standard contract `Class of Loadable is LintRule`.
  - Implemented dynamic rule discovery via reflection without hardcoded class lists.
  - Modularized rules across formatting, naming, AST idioms, and instance-model enforcement (`EncourageAsConditionalRule`, `EncourageAsLoopsRule`).
  - Added CLI rule filtering and auto-fix flags (`--rule`, `--fix`, `--yes`, `--patch`).

### 3.1 Architecture & The `LintRule` Contract
Define a standardized contract class in `utilities/speclint/`:
```spec
Class of Loadable is LintRule {
    namespace: ['speclint', 'rules'];

    ## Unique rule identifier (e.g., 'E10-loop-construction', 'W01-brace-alignment')
    Function of String is id();

    ## Human-readable description of what this rule enforces
    Function of String is description();

    ## Default severity ('warning' or 'notice')
    Function of String is defaultSeverity();

    ## AST inspection hook (called per ProgramNode / ClassInfo / Statement / Expression)
    Function is checkNode(Any is node, LintContext is ctx);

    ## Raw source inspection hook (for whitespace, indentation, trailing spaces)
    Function is checkSource(String is source, LintContext is ctx);
}
```

### 3.2 Dynamic Rule Discovery via Reflection
- Leverage Spec's runtime registry and reflection (`base:sys:Reflection` / `base:sys:Introspection`) to discover all classes inheriting from `LintRule`.
- Automatically register and instantiate rule classes at startup without manual wiring.
- Allow users to filter rules or apply auto-fixes via CLI flags (e.g. `speclint --rule template-string -t spec/`, `speclint --fix -t spec/`).

### 3.3 Rule Categorization
1. **Formatting & Whitespace Rules**:
   - `TabIndentationRule`: Enforces tabs for indentation (no spaces after tabs).
   - `TrailingWhitespaceRule`: Detects and warns on trailing spaces or tabs.
   - `BraceAlignmentRule`: Enforces opening-brace indent matching for closing braces.
2. **Naming & Convention Rules**:
   - `PascalCaseClassRule`: Verifies classes, interfaces, and enums follow PascalCase.
   - `CamelCaseMemberRule`: Verifies method and field identifiers follow camelCase.
   - `ModifierOrderRule`: Enforces canonical order (`replace`, `local`/`contained`, `held`, `merge`).
3. **AST & Semantic Idioms**:
   - `LoopConstructionRule`: Warns on object construction inside loops (hoisting advisory).
   - `GetStringDefaultRule`: Recommends explicit default values for dictionary lookups.
   - `ExhaustiveWhenRule`: Ensures pattern matches cover all variants or provide an `else` arm.

---

## 4. Developer Experience & New Tooling

To provide a complete developer workflow out of the box, four new utilities will accompany `spec` and `specunit`:

```
   +-----------------------------------------------------------------------------------+
   |                                     SPEC CLI                                      |
   +-----------------+-------------------+-------------------+---------------+---------+
   |  specinit       |  specbuild        |  spec             |  speclint /   | speclsp |
   |  (Scaffolding)  |  (Orchestration)  |  (Compiler)       |  specunit (QA)| (LSP)   |
   +-----------------+-------------------+-------------------+---------------+---------+
```

### 4.1 Project Initializer (`specinit`)
- **Status**: **Completed**.
- **Accomplishments**:
  - Implemented `utilities/specinit/SpecInit.spec` and `utilities/specinit/specinit.json` compiled to `bin/specinit`.
  - Supports `--app` (default) and `--lib` project templates, `--force` overwrite guard, and `--help` usage.
  - Generates `specbuild.json` (via `base:data:Json`), `.gitignore`, `src/` entrypoint/library class, and `tests/` `SpecUnitTest` starter suite using `base:sys:Uri` for cross-platform paths.
  - Validated via unit test suite `tests/TestSpecInit.spec` (all passing).

A new tool written in Spec (`utilities/specinit/SpecInit.spec`) to bootstrap new projects:
- **Usage**:
  ```bash
  specinit my_project [--lib | --app]
  ```
- **Generated Project Structure**:
  ```
  my_project/
  ├── specbuild.json          # Build manifest
  ├── .gitignore              # Preconfigured for Spec binaries and build caches
  ├── src/
  │   └── Main.spec           # Entrypoint class with init(Map of String to String is args)
  └── tests/
      └── MainTest.spec       # Basic SpecUnit starter test suite
  ```

### 4.2 Build Orchestrator (`specbuild`)
- **Status**: **Completed**.
- **Accomplishments**:
  - Implemented `utilities/specbuild/SpecBuild.spec` compiled to `bin/specbuild`.
  - Added multi-directory source scanning support (`-s`, `--source-dir`, `--source-dirs`) to the compiler driver (`Driver.spec`) and loader (`Loader.spec`).
  - Added positional command-line argument support in generated `main` entry points (`IrClassHelperBuilder.spec`).
  - Integrated `base:sys:Uri` for cross-platform path, executable suffix (`.exe` on Windows), and temp directory resolution.
  - Created standalone manifest build configurations for core tooling (`spec.json`, `utilities/specunit/specunit.json`, `utilities/speclint/speclint.json`) and example programs (`examples/*/*.json`), and removed tracked binaries in favor of zero-start builds (`bin/README.md`).
  - Implemented full project lifecycle commands: `specbuild [manifest.json] [build|run|bundle|install|test|lint|clean|help]`.
  - Validated via unit test suite `spec/tests/lib/TestSpecBuild.spec` (all passing).

A lightweight, fast build coordinator (`utilities/specbuild/SpecBuild.spec`) to eliminate ad-hoc shell compile scripts:
- **Manifest (`specbuild.json`)**:
  ```json
  {
    "name": "my_project",
    "version": "0.1.0",
    "source": "src/Main.spec",
    "source_dirs": ["src", "lib"],
    "output": "bin/my_project",
    "flags": ["--threads", "4"],
    "c_flags": ["-O2"],
    "tests": {
      "dirs": ["tests"],
      "runner": "specunit"
    }
  }
  ```
- **Capabilities**:
  - `specbuild`: Reads `specbuild.json` via `base:data:Json`, invokes `spec -i <entry> -o <output>` with configured source trees and dependencies.
  - `specbuild test`: Automatically delegates to `specunit` with configured test roots.
  - `specbuild lint`: Automatically runs `speclint` across all defined `source_dirs` package paths.
  - `specbuild clean`: Removes build artifacts and intermediate files.

### 4.3 Shared Terminal UI (TUI) Framework
- **Status**: **Completed** (`base:cleo` & `base:theo`).

Shared terminal UI libraries (`spec/lib/base/cleo/` and `spec/lib/base/theo/`) provide consistent command-line and interactive TUI output across all Spec tools:
- **Features**:
  - **Color & Style Engine**: ANSI 256-color & truecolor formatting with graceful fallback on dumb terminals (`CleoColor`, `TheoTheme`).
  - **Status Indicators & Spinners**: Unicode throbbers, progress bars, and clear status tags (`Cleo`, `CleoSection`, `ThrobberShape`, `ThrobberEffect`).
  - **Retained TUI Widgets**: `TheoApp`, `TheoScreen`, `Frame`, `Widget`, `Grid`, `Panel`, `Button`, `TextInput`, `CodeTextArea`, `ListView`, `Dropdown`, `Overlay`.
- **Integration**:
  - `spec` compilation report (`CompilationReport.spec`) renders the 6-stage pipeline with `└─` sub-steps via `base:cleo`.
  - `specunit`, `speclint`, and `specbuild` render live progress and structured summary cards via `base:cleo`.

### 4.4 Language Server Protocol Server (`speclsp`)
- **Status**: **Completed** (`utilities/speclsp/SpecLsp.spec`, `utilities/speclsp/speclsp.json`, `spec/tests/lib/TestSpecLsp.spec`).

A standalone native LSP binary (`utilities/speclsp/SpecLsp.spec` compiled to `bin/speclsp`) implementing JSON-RPC 2.0 over standard input/output to deliver full IDE intelligence across JetBrains products, VS Code, Zed, and Neovim:
- **Architecture**:
  - Imports the compiler frontend (`base:compiler:lexer`, `parser`, `ast`, `loader`, `checker`) in-process via `base:tooling:lsp`.
  - Compiles to native LLVM IR binary with instant startup (<5ms) and in-memory parsing/typechecking (<10ms).
  - Uses `base:data:Json` for high-throughput JSON-RPC request and response serialization.
- **0.1 Alpha Capabilities**:
  1. **Live Diagnostics (`textDocument/publishDiagnostics`)**: Surfaces syntax and type errors as in-editor squiggles on file open/save (`TextDocumentSyncKind.Full`).
  2. **Hover & Type Inspection (`textDocument/hover`)**: Displays inferred types, method signatures, and class hierarchy metadata.
  3. **Go to Definition (`textDocument/definition`)**: Jumps to declaring classes, methods, or fields across multi-file packages using the `Loader` and `TypeChecker` symbol index.
  4. **Code Completion (`textDocument/completion`)**: Context-aware member completions following `:` accessors, plus package symbols and keyword proposals.
- **IDE Integration**:
  - **JetBrains (PhpStorm, IntelliJ, CLion)**: Connects via IntelliJ Platform LSP API or the LSP4IJ plugin, pairing with the existing TextMate syntax highlighter bundle.
  - **VS Code**: Minimal extension wrapper launching `bin/speclsp`.
  - **Zed / Neovim / Helix**: Native zero-plugin configuration via standard editor LSP config.

---

## 5. Automated Installation & Linux Setup
- **Status**: **Planned**.

A turnkey installation script (`install.sh`) to install Spec on Linux distributions:

### 5.1 Installation Script Workflow
1. **Prerequisite Verification**:
   - Detect presence of C compiler toolchain: `gcc` or `clang` (version checking for C11 support).
   - Verify `make`, `pthread`, and standard C development headers (`libc-dev`).
   - If missing, prompt with package manager commands (`apt-get install build-essential`, `dnf groupinstall "Development Tools"`, or `pacman -S base-devel`).
2. **Download & Build / Install**:
   - Fetch release archive or clone repository to `~/.spec/` (or `/usr/local/share/spec`).
   - Execute bootstrap convergence via `bootstrap.sh` to generate native `bin/spec`.
   - Build companion utilities: `bin/specunit`, `bin/speclint`, `bin/specinit`, `bin/specbuild`, `bin/speclsp`.
3. **Environment & PATH Integration**:
   - Place symlinks in `/usr/local/bin` (system-wide) or add `~/.spec/bin` to `~/.bashrc`, `~/.zshrc`, or `~/.profile`.
   - Register executables:
     - `spec`
     - `specunit`
     - `speclint`
     - `specinit`
     - `specbuild`
     - `speclsp`
4. **Verification**:
   - Run `spec --help` and compile a minimal test program to verify end-to-end functionality.

---

## 6. Cross-Platform Reliability & POSIX Abstraction
- **Status**: **Completed** (Linux Clang, macOS Clang, Windows MinGW-w64 Clang all verified in CI).

Spec compiles directly to LLVM IR and links with a scalar/byte-slice C OS PAL (`spec/runtime/pal_*.c`, concatenated by `spec/base/compiler/pal/RuntimePrelude.spec`):

### 6.1 Implemented Platform Abstraction
- **Cross-Platform CI Matrix (`.github/workflows/ci.yml`)**: Full bootstrap, tooling build (`specbuild`, `specunit`, `speclint`, `specinit`, `speclsp`), and `specunit` regression suite verified on Linux (`clang`), macOS (`clang`), Windows (`MinGW-w64 clang`), and Linux ASan+UBSan.
- **Cross-Platform Path & Environment Resolution (`base:sys:Uri` & `base:sys:OsDispatch`)**: Unified path normalization, executable suffix handling, temp/home/cache directory resolution, and `OsDispatch`-based linker flag emission across Linux, macOS, and Windows.
- **Win32 Runtime Support**: Implemented Win32 `CreateProcessA` execution, CRLF handling, and `spec_pal_file_temp` suffix templates for Windows builds.
- **Pure-Spec Floor & Scalar OS PAL**: Moved `Arc`, `Slab`, `Heap`, `Pool`, `Arena`, `Intern`, `Buf`, and `CliArgs` into pure Spec over `base:sysinternal:Mem`, leaving a pure scalar/byte-slice OS PAL.

---

## 7. Alpha 0.1 Milestones & Execution Plan

| Milestone | Deliverables | Target Status |
|---|---|---|
| **M1: Core Solidification** | - Phase 0.5 instance-model worklist clean (`speclint -a` = 0) [Completed - `v0.000.100`]<br>- Modern unit testing framework extensions & negative test suite porting [Completed]<br>- On-demand precompiled C runtime accelerator (`~/.cache/spec/runtime/` with auto-purge on failure) [Completed]<br>- Compiler diagnostics & structured spans migration to `ErrorText.spec` [Completed]<br>- Unified shared mutable closure capture semantics (`Box`) & `Parallel:sync`/`syncWith` [Completed]<br>- Enhanced Enum sum types & AST migration (`Statement`, `Expression`) + `match` `default:` closures [Completed] | Completed |
| **M2: Modular Linter** | - Refactor `speclint` with reflection-based `LintRule` discovery (`spec/lib/base/tooling/lint/`) [Completed]<br>- Separate formatting, naming, and AST idiom rules into dedicated classes [Completed]<br>- Instance-model migration rules (`EncourageAsConditionalRule`, `EncourageAsLoopsRule`) [Completed]<br>- CLI rule filtering & auto-fix flags (`--rule`, `--fix`, `--yes`, `--patch`) [Completed] | Completed (`v0.000.100`) |
| **M3: Serialization & Tooling** | - Implement `base:data:Json` (JSON parser & stringifier) [Completed]<br>- Build `specbuild` manifest-driven orchestrator (`<project>.json` / `specbuild.json`) [Completed]<br>- Build `specinit` project scaffolder [Completed]<br>- Build `speclsp` Language Server Protocol binary (Diagnostics, Hover, Definition, Completion) [Completed]<br>- Shared TUI frameworks (`base:cleo` & `base:theo`) [Completed] | Completed |
| **M4: Platform & Packaging** | - Automated multi-platform release deployment (Linux, macOS, Windows bundles + source archive) [Completed]<br>- Cross-platform runtime & CI verification (Linux Clang, macOS Clang, Windows MinGW-w64, ASan+UBSan) [Completed]<br>- Cross-platform `base:sys:Uri` path/cache/temp abstraction [Completed]<br>- Networking sockets (`base:net:Socket`), TLS/HTTP, and `base:struct` collections [Completed]<br>- Standard library `base:sys:Time` & `base:sys:DateTime` [Completed]<br>- Complete `install.sh` for Linux [Planned] | In Progress |
| **M5: 0.1 Alpha Release** | - Fixed-point bootstrap verification across Clang platforms [Completed in CI]<br>- Full documentation sweep [Completed]<br>- Tag `v0.1.0-alpha` and publish release tarballs [Planned] | In Progress |

---

## 8. Pre-Alpha Language, Stdlib & Runtime Cleanup
- **Status**: **Completed**.

Targeted ergonomics, type-safety, reliability, and runtime improvements before Alpha 0.1:

1. **Deterministic Async Tests (Slot-Polling with Timeout)**
   - Replace fixed `sleep` waits in `spec/tests/lib/TestFileAsync.spec` and `spec/tests/lib/TestTime.spec` with `Time:monotonicMs()`-bounded polling loops (`Time:sleepMs(ms: 5)`) so tests are non-flaky under load and portable on Windows.
2. **Unified `as` Import Class Access**
   - Update `AccessAndVisibilityChecker.spec` (`fileGrants` and `accessInClass`) so importing a class with `as` (e.g. `['base', 'sys', as File()]`) automatically grants full class access (type annotations, static calls, and construction) without requiring a separate plain import line.
3. **Stronger Enum Sum-Type `match` Checks**
   - Enforce exhaustiveness (all variants or `else:`) on both value-yielding and statement-form (void) enum `match`es (including empty `when: []`).
   - Flag redundant `else:` when all enum variants are already covered.
   - Validate tagged-variant payload closure arity and explicit parameter type annotations.
4. **Structured `SpecError` `onError` Callbacks in Stdlib I/O & Device Classes**
   - Provide optional typed `onError: Function(SpecError of E is error)` callbacks across `File`, `Dir`, `Socket`, `Http`, `TlsClient`, and `Audio` (with absent handlers propagating `SpecError`).
5. **Flexible, Leaner `Map` Implementation**
   - Pure-Spec `Map of K to V` (`spec/lib/base/struct/Map.spec`) starts at 8 buckets with dynamic doubling on load, supporting `String`, `Int`, `Boolean`, `Float`, and `Enum`/object identity keys.

---

*This document serves as the master planning guide for all work leading directly to the Spec 0.1 Alpha release.*
