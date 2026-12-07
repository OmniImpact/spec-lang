[Documentation](../README.md) > **Tooling Guide**

# Spec Tooling & Compiler Guide

This guide covers building, running, linting, and configuring editor support for the Spec programming language.

---

## Table of Contents
1. [Compiler CLI (`spec`)](#compiler-cli-spec)
   - [Building the Compiler](#building-the-compiler)
   - [Compiling a Spec Program](#compiling-a-spec-program)
   - [Multi-File Module Resolution](#multi-file-module-resolution)
   - [Compilation Pipeline](#compilation-pipeline)
2. [Code Standards & Built-in Linter](#code-standards--built-in-linter)
   - [Running the Linter](#running-the-linter)
   - [Enforced Rules](#enforced-rules)
3. [Kate & KWrite Syntax Highlighting](#kate--kwrite-syntax-highlighting)
   - [Installation Script](#installation-script)
   - [XML Definition Rules](#xml-definition-rules)
4. [Quick Navigation](#quick-navigation)

---

## Compiler CLI (`spec`)

The Spec compiler (`bin/spec`) is **100% self-hosted in pure Spec** (`spec/base/compiler/`). It compiles Spec source files directly to LLVM IR and links them with the scalar OS PAL into native executable binaries using `clang`.

### Bootstrapping & Building the Compiler
Building Spec requires `clang` with standard POSIX threads:

```bash
./bootstrap.sh
```

This compiles the canonical converged LLVM IR seed at `bootstrap/spec.ll` and scalar C OS PAL at `bootstrap/spec_runtime.c` into the `bin/spec` executable.

The bootstrap verifies the self-hosting fixed point on every run: the freshly
built compiler recompiles its own sources and the emitted LLVM IR and C PAL must match the
canonical seeds byte-for-byte. After modifying compiler files under
`spec/base/compiler/`, `./bootstrap.sh` automatically converges and verifies the seeds across up to 3 cycles:

```bash
./bootstrap.sh
```

### Continuous Integration & Sanitized Builds
Every push to `main` and every pull request runs the regression suite on GitHub Actions (`.github/workflows/ci.yml`) across Linux, macOS, Windows, and an ASan/UBSan-instrumented run. The suite runner is `specunit` — point it at any compiler binary with `-s` to test that binary against the full suite.

To validate compiler crash-freedom (use-after-free, out-of-bounds, undefined behavior) locally, build an instrumented compiler and run the suite under it:
```bash
clang -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined \
    -fno-omit-frame-pointer -c bootstrap/spec_runtime.c -o /tmp/spec_rt_asan.o -pthread
clang -O1 -g -Wno-override-module -fsanitize=address,undefined -fno-sanitize-recover=undefined \
    -fno-omit-frame-pointer bootstrap/spec.ll /tmp/spec_rt_asan.o -o bin/spec-asan -pthread -lm -ldl -no-pie
ASAN_OPTIONS=detect_leaks=0 bin/spec-asan --quiet \
    -i utilities/specunit/SpecUnit.spec -o bin/specunit-asan
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 \
    bin/specunit-asan -s bin/spec-asan -t test -t testcompiler -j 2
```
Leak detection is off by default: the ARC engine reclaims the compiler's object graph, while interned strings are immortal by design; opt in with `ASAN_OPTIONS=detect_leaks=1` on the runner invocation.

### Compiler Exit Codes & Diagnostics
- **`0`** — success.
- **`1`** — compile failure: syntax errors, load errors (`[LoadError]`: missing module files, unresolvable imports, invalid class grouping), type errors, or backend `clang` failure.
- **`2`** — usage error (missing input or output path).

All compiler diagnostics are written to **stderr** (via `Stderr:line`); programs write normal output to stdout via `Output:line` — both console wrappers in `base:sys`, instance-imported as `['base', 'sys', as Output()]` / `as Stderr()`. A program can terminate itself with an explicit status via `Process:exit(status: N)`. This makes the compiler safe to drive from scripts and CI:
```bash
./spec -i app.spec -o app 2>compile.log || exit 1
```

### Compiling a Spec Program
To compile a Spec program into a native executable:

```bash
./spec -i <input.spec> -o <output_binary>
```

To emit the generated LLVM IR or standalone C OS PAL source code (either standalone or alongside `-o`):

```bash
./spec -i <input.spec> --emit-llvm <output.ll>
./spec -i <input.spec> -o <output_binary> --emit-llvm <output.ll>
./spec -i <input.spec> --emit-runtime <spec_runtime.c>
```

#### Example
```bash
bin/spec -i examples/helloworld/src/HelloWorld.spec -s examples/helloworld/src -o hello
./hello --name Daniel
# Output: Hello Daniel
```

### Multi-File Module Resolution
Spec automatically resolves imports specified in the class's `using` header:

```spec
replace [[String]] is using: [
	['base', 'struct', Array],
	['base', 'sys', as File()]
];
```

The module loader (`spec/base/compiler/loader/Loader.spec`) scans two trees —
the directory of the `.spec` file being compiled and the compiler executable's
directory (plus the working directory) — and indexes every class it finds. An
import's segments name the package; the namespace declared inside a file is
what makes it that package. A class-form import loads the candidate and
verifies its declared namespace; a wildcard form (no trailing class) loads
everything in the package.

All resolved classes are merged into an AST with per-file source provenance before type checking and code generation, allowing seamless multi-file compilation without manual linker flags.

### Compilation Pipeline & Memory Model
1. **Lexical Analysis (`spec/base/compiler/lexer/Lexer.spec`)**: Tokenizes input source files (`Token.spec`) using $O(1)$ cached string length lookups and a static 256-entry character table with zero per-character heap allocations.
2. **Multi-File Loader (`spec/base/compiler/loader/Loader.spec`)**: Recursively discovers and parses dependent modules specified in `using` blocks, preloading the root lattice and pure-Spec runtime floor (`Arc`, `Pool`, `Arena`, `Intern`, `CliArgs`).
3. **Syntactic Parsing (`spec/base/compiler/parser/`)**: Constructs the abstract syntax tree (`spec/base/compiler/ast/`) across `Parser.spec`, `ExprParser.spec`, `TemplateStringExpander.spec`, and `InstanceImportSynthesizer.spec`, with statement-boundary error recovery and `[file:line:col]` diagnostics.
4. **Static Type Checking (`spec/base/compiler/checker/`)**: `TypeChecker.spec` coordinates specialized checkers (`AccessAndVisibilityChecker`, `CallTypeInferrer`, `ExprTypeInferrer`, `InheritanceChecker`, `MatchChecker`, `OverloadResolver`, `SemTypes`, `StmtAndFlowChecker`, `ThreadingChecker`, `TypeAssignability`) to validate types, generic substitutions, definite field assignment, interface contracts, and `replace` override rules.
5. **Typed SSA IR & Structural Optimization (`spec/base/compiler/ir/`, `spec/base/compiler/opt/`)**: Lowers the AST into typed SSA IR (`IrModule`, `IrFunction`, `IrBlock`, `IrInst`, `IrStruct`) and runs 7 structural `OptimizerPipeline` passes (`ConstantFoldPass`, `DevirtPass`, `ArcPeepholePass`, `PoolElisionPass`, `WrapperUnwrapPass`, `ConcatFusionPass`, `InlineHintPass`).
6. **LLVM IR Emission & Native Clang Compilation (`spec/base/compiler/llvm/`, `spec/base/compiler/pal/`, `spec/runtime/`)**: Lowers and emits LLVM IR (`IrBuilder` + `LlvmEmitter` + call-lowerer plugins) and links it with the cached scalar C OS PAL object (`spec_runtime.o`, concatenated from `spec/runtime/pal_*.c` by `RuntimePrelude.spec`) via `clang -O2`, producing a standalone native executable. Intermediate `.ll` files are automatically removed upon success unless `--emit-llvm` is specified.

---

## Code Standards & Built-in Linter

The code linter is **speclint**, a standalone Spec program in
`utilities/speclint/` — part of the ecosystem alongside the specunit
test runner, not a compiler mode. Its binary imports the compiler's
front-end (lexer, parser, AST) directly, so linting runs in-process,
and iterating on lint rules never rebuilds or reconverges the compiler.

### Running the Linter
Build the linter binary, then lint one file or whole trees:

```bash
bin/spec --quiet -i utilities/speclint/SpecLint.spec -o bin/speclint

bin/speclint -i path/to/file.spec
bin/speclint -t examples -t spec/tests
```

`-t` is a directory, repeatable or comma-separated, scanned recursively
(dot entries skipped; `#! specunit: negative` compile-must-fail
fixtures are skipped too). The instance-model audit over the
fully loaded program is informational and always exits 0:

```bash
bin/speclint -a -i path/to/file.spec
```

Exit codes: **0** clean, **1** warnings or syntax errors (notices are
informational — optional-parameter advisories — and never gate), **2** usage.

### Enforced Rules

#### 1. Tab-Based Indentation Standard
- **Rule**: All Spec source code must be indented using tab characters (`\t`).
- **Violation**: Any leading spaces used for indentation trigger a warning.
- **Violation**: Trailing whitespace at the end of any line.
- **Violation**: A column-0 closing brace whose indentation does not match the current nesting depth (one tab per open brace). String literals and comments are masked before brace counting, so brace characters inside them are ignored.

#### 2. Optional Parameter Consistency
- **Rule**: Optional method parameters must provide explicit default values in declarations.
- **Violation**: Missing defaults in fallible reads trigger linter notices or warnings.

#### 3. Allocation Idioms (E10)
- **Rule**: Construction inside a While/Loop callback body allocates per iteration.
- **Violation**: An `UpperCamel:init(...)` call inside a loop body triggers a hoist-the-instance warning.

---

## Kate & KWrite Syntax Highlighting

Spec includes official syntax highlighting definition files for KDE Kate and KWrite editors.

### Installation Script
Run the automated installer from the repository root:

```bash
./utilities/install-kate-syntax.sh
```

This copies `utilities/spec-kate.xml` to KDE syntax definition directories:
- `~/.local/share/org.kde.syntax-highlighting/syntax/spec.xml`
- `~/.local/share/katepart5/syntax/spec.xml`

### XML Definition Rules
The syntax definition provides:
- **File Matching**: Automatically activates for all `*.spec` files.
- **Keywords**: Highlights the 10 keywords (`local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `to`, `return`), with `Conditional`/`Loops` methods (`if`, `unless`, `match`, `while`, `repeat`, `times`, `range`, etc.) highlighted as control builtins.
- **Types**: Highlights primitive and object types (`Int`, `Int8`–`Int128`, `UInt8`–`UInt128`, `Float`, `Float32`, `String`, `Str`, `Boolean`, `Rune`, `RawPtr`, `Void`, `Function`, `Any`, `Array`, `List`, `Map`).
- **Packages**: Context-aware coloring for package paths (`base:math`, `base:struct`, `base:iterator`, `base:sys`).
- **Comments**: Highlights `#` line comments, `##` doc comments, and `#!` file/package headers.
- **String Literals**: Supports double-quoted `"..."` and triple-backtick ```` ```...``` ```` template strings with `{{expr}}` interpolation, plus `'...'` and `'''...'''` raw strings.

---

## Quick Navigation

| Target | Description | Path |
|---|---|---|
| 🏠 **Repository Root** | Project home & overview | [README.md](../../README.md) |
| 📚 **Documentation Portal** | Docs index | [spec/README.md](../README.md) |
| 📖 **Language Guide** | Syntax, types, and control flow | [spec/language/README.md](../language/README.md) |
| 📦 **Standard Packages** | Standard library API reference | [spec/packages/README.md](../packages/README.md) |
| 📂 **Examples** | Demo programs | [examples/](../../examples) |
| 🧪 **Tests** | Positive test suites (`spec/tests/`, `testcompiler/`) and must-fail suites (`spec/tests/lang/negative/`, `testcompiler/negative/`) | [spec/tests/](../tests) |
| 🗺️ **Alpha Roadmap** | 0.1 Alpha milestones and status | [ROADMAP-ALPHA.md](../../ROADMAP-ALPHA.md) |
