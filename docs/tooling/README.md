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

The Spec compiler (`bin/spec`) is **100% self-hosted in pure Spec** (`compiler/src/base/compiler/`). It compiles Spec source files directly to native machine code using `clang` to link the final binary, with no C runtime source files.

### Bootstrapping & Building the Compiler
Building Spec requires `clang` with standard POSIX threads:

```bash
./bootstrap.sh
```

This compiles the canonical compressed LLVM IR seeds (`bootstrap/spec.ll.gz`, `bootstrap/sysabi-<os>.ll.gz`, and `bootstrap/runtime-<os>.ll.gz`) into the `bin/spec` executable with zero C source files.

The bootstrap verifies the self-hosting fixed point on every run: the freshly
built compiler recompiles its own sources (splitting non-host `sysabi` shards
into lightweight OS-only builds) and the emitted LLVM IR must match the
canonical seeds byte-for-byte. When `llvm-split` and `ld.lld` are available,
seed compilation automatically runs in parallel across up to `BS_JOBS` shards
(default cap 16, overridable via `BS_JOBS=<N> ./bootstrap.sh`). After modifying
compiler files under `compiler/src/base/compiler/`, `./bootstrap.sh`
automatically converges and verifies the seeds across up to 3 cycles, printing
step timings as it goes; run `./bootstrap.sh package` to re-compress updated
seeds into `bootstrap/*.ll.gz`:

```bash
./bootstrap.sh
```

To also build and install the full toolchain (`specbuild`, `specinit`, `specunit`, `speclint`, `specdbg`, `spechook`) along with `stdlib/src` and `toolchain.json` for standalone projects outside this repository, run `./bootstrap.sh install` (see [GETTING_STARTED.md](../../GETTING_STARTED.md)).

### Continuous Integration & Sanitized Builds
Every push to `main` and every pull request runs the regression suite on GitHub Actions (`.github/workflows/ci.yml`) across Linux, macOS, Windows, and an ASan/UBSan-instrumented run. The suite runner is `specunit` — point it at any compiler binary with `-s` to test that binary against the full suite.

To validate compiler crash-freedom (use-after-free, out-of-bounds, undefined behavior) locally, build an instrumented compiler and run the suite under it:
```bash
clang -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined \
    -fno-omit-frame-pointer -Wno-override-module -x ir -c bootstrap/runtime-linux.ll -o /tmp/spec_rt_asan.o
clang -O1 -g -Wno-override-module -fsanitize=address,undefined -fno-sanitize-recover=undefined \
    -fno-omit-frame-pointer bootstrap/spec.ll bootstrap/sysabi-linux.ll /tmp/spec_rt_asan.o -o bin/spec-asan -pthread -lm -ldl -no-pie
ASAN_OPTIONS=detect_leaks=0 bin/spec-asan --quiet \
    -i utilities/specunit/src/SpecUnit.spec -o bin/specunit-asan
ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 \
    bin/specunit-asan -s bin/spec-asan -t compiler/tests -t stdlib/tests -t utilities -j 2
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

Select a code generation backend with `--backend` (default `specllvm`; `specnative` emits Linux x86-64 dynamic ELF64 executables directly without LLVM or `clang`) and optimization level with `-O` (`0`, `1`, `2`, `s`, `g`):

```bash
./spec -i <input.spec> -o <output_binary> --backend specnative -O 1
./spec -i <input.spec> -o <output_binary> --backend specllvm -O 2 --lto
```

To emit the generated LLVM IR or standalone pure-LLVM OS runtime IR (either standalone or alongside `-o`):

```bash
./spec -i <input.spec> --emit-llvm <output.ll>
./spec -i <input.spec> -o <output_binary> --emit-llvm <output.ll>
./spec -i <input.spec> --emit-runtime <spec_runtime.ll>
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

The module loader (`compiler/src/base/compiler/loader/Loader.spec`) scans the explicit source directories (`-s` / `--source-dirs` / manifest `sourceDirs`), cached library directories (`--lib-dir` / manifest `libDirs`), the directory of the `.spec` file being compiled, and the working directory. When `stdlib/src` or `compiler/src` are not explicitly passed (such as in standalone projects created by `specinit`), `Driver.spec` automatically appends them via `base:data:ToolchainConfig` (`SPEC_HOME` → `~/.config/spec/toolchain.json`). An import's segments name the package; the namespace declared inside a file is what makes it that package. A class-form import loads the candidate and verifies its declared namespace; a wildcard form (no trailing class) loads everything in the package.

All resolved classes are merged into an AST with per-file source provenance before type checking and code generation, allowing seamless multi-file compilation without manual linker flags.

### Compilation Pipeline
1. **Lexing (`lexer/`)**: Breaks source text into tokens quickly without allocating per character.
2. **Loading (`loader/`)**: Finds and parses imported modules declared in `using` blocks along with the core runtime and standard library foundations, reusing `.speci` binary AST caches on warm builds.
3. **Parsing (`parser/`, `ast/`)**: Builds the syntax tree, expands template strings and instance imports, and reports accurate `[file:line:col]` syntax errors with recovery.
4. **Type Checking (`checker/`)**: Validates types, generics, definite field initialization, interfaces, inheritance overrides (`replace`/`merge`), and thread-safety rules.
5. **Optimization (`ir/`, `opt/`)**: Lowers the program to Spec IR and runs deterministic multi-core optimization passes (constant folding, per-function closed-world devirtualization, structural `isNoReturn` panic analysis, wrapper unwrapping, loop-aware inlining, dominator mem2reg, cold-aware hierarchy-safe LICM, unused-allocation removal, stack allocation, and string-concatenation fusion).
6. **Code Generation & Caching (`plugins/specllvm/`, `plugins/specnative/`, `stdlib/src/base/sysabi/`)**:
   - **`specllvm`**: Emits LLVM IR, reuses cached `.a` library archives across builds, and links with the OS layer and runtime via `clang` (recommended for `-O 2 --lto` release builds).
   - **`specnative`**: Runs native analysis/planning passes (`INativePass` / `NativePipeline`), allocates registers (`X64RegAlloc`), reuses per-class `.specnc` lowered machine-code chunks plus `.specir` inline/noReturn sidecars, and writes a standalone dynamic ELF64 executable directly (recommended for fast `-O 0` / `-O 1` Linux x86-64 development builds).

---

## Code Standards & Built-in Linter

The linter is **speclint**, a standalone tool in `utilities/speclint/` — separate from the compiler. It reuses the compiler's front-end directly, so checks run fast in-process and updating lint rules never requires rebuilding the compiler.

### Running the Linter
Build the linter binary, then lint one file or whole trees:

```bash
bin/specbuild utilities/speclint/speclint.json

bin/speclint -i path/to/file.spec
bin/speclint -t examples -t compiler/tests -t stdlib/tests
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
./support/install-kate-syntax.sh
```

This copies `support/spec-kate.xml` to KDE syntax definition directories:
- `~/.local/share/org.kde.syntax-highlighting/syntax/spec.xml`
- `~/.local/share/katepart5/syntax/spec.xml`

### XML Definition Rules
The syntax definition provides:
- **File Matching**: Automatically activates for all `*.spec` files.
- **Keywords**: Highlights the 9 keywords (`local`, `contained`, `replace`, `merge`, `held`, `is`, `as`, `of`, `return`), declaration types (`Class`, `Partial`, `Interface`, `Enum`, `Form`), and `Conditional`/`Loops` methods (`if`, `unless`, `match`, `while`, `repeat`, `times`, `range`, etc.) as control builtins.
- **Types**: Highlights primitive and object types (`Int`, `Int8`–`Int128`, `UInt8`–`UInt128`, `Float`, `Float32`, `String`, `Str`, `Boolean`, `Rune`, `RawPtr`, `Void`, `Function`, `Any`, `Array`, `List`, `Table`, `Map`).
- **Packages**: Context-aware coloring for package paths (`base:math`, `base:struct`, `base:iterator`, `base:sys`).
- **Comments**: Highlights `#` line comments, `##` doc comments, and `#!` file/package headers.
- **String Literals**: Supports double-quoted `"..."` and triple-backtick ```` ```...``` ```` template strings with `{{expr}}` interpolation, plus `'...'` and `'''...'''` raw strings.

---

## Quick Navigation

| Target | Description | Path |
|---|---|---|
| 🏠 **Repository Root** | Project home & overview | [README.md](../../README.md) |
| 📚 **Documentation Portal** | Docs index | [docs/README.md](../README.md) |
| 📖 **Language Guide** | Syntax, types, and control flow | [docs/language/README.md](../language/README.md) |
| 📦 **Standard Packages** | Standard library API reference | [docs/packages/README.md](../packages/README.md) |
| 📂 **Examples** | Demo programs | [examples/](../../examples) |
| 🧪 **Tests** | Positive test suites (`compiler/tests/`, `stdlib/tests/`, `utilities/*/tests/`) and must-fail suites (`compiler/tests/lang/negative/`) | [compiler/tests/](../../compiler/tests), [stdlib/tests/](../../stdlib/tests) |
