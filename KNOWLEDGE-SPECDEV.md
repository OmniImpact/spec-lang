# KNOWLEDGE-SPECDEV.md — Development Discipline for the Spec Compiler

Practices learned the hard way, kept where the next contributor (human
or agent) will find them. The language's design lives in the docs tree
and `KNOWLEDGE-SPEC.md`, and the official application architecture
standard (CIMV) lives in `ARCHITECTURE-SPEC.md`; this file holds how to
change the compiler safely.

---

## 1. The bootstrap ratchet

The compiler compiles itself: each generation's binary must parse,
check, and emit the NEXT generation's sources. Consequences:

- **The fix lives in the working tree, but the old binary does the
  emitting.** Any source change the currently-bootstrapped binary
  cannot parse, check, or emit breaks convergence — even if the change
  is correct.
- A change lands through **prep commits** (bridges): inert
  prerequisites first, each converging alone; the semantic change last,
  once the seed can carry it.
- Every step: converge (`./bootstrap.sh` — auto-detects `llvm-split` for parallel sharded IR compilation up to `BS_JOBS` (default cap 16, env-overridable) + `ld.lld`, lowers non-host `sysabi` shards in OS-only mode, uses `-O1` on intermediate convergence cycles and `-O2 -flto=thin` on the final verified `bin/spec`, with condensed numbered timed output), gate
  (`bin/specunit -t .` — see §4a for building the runner, `TestScope`
  waves, and the sanitized wave), rebuild `bin/speclint` whenever
  parser/AST changes land (`bin/specbuild utilities/speclint/speclint.json`), lint (`bin/speclint .`), commit.

### The escape patterns (when the old binary blocks the change)

1. **The bridge commit** — teach the old binary both spellings. Dual
   recognition keys in the checker/gen, converged; the flip commit then
   deletes the old key. (Pattern: the if→`Conditional:if` flip, the
   `While`→`Loops` fold.)
2. **The two-part landing** — the runtime prelude is a string the
   binary emits verbatim (it rides BAKED INTO the compiled binary;
   the floor-binding side reads the floor ClassInfo live from source).
   A new runtime function and its first consumer cannot ride one
   convergence: the old binary's baked runtime lacks the symbol while
   its live source parse admits the call — the drifted seed references
   a symbol its own prelude never declares. Land the runtime text
   alone (inert — no consumer), converge, then land the consumers.
   (Pattern: `spec_intern`, the thread-local claim pool, the held
   metadata floor — `spec_held_count` landed a commit ahead of its
   Introspection wrappers.)
3. **The interim-spelling sweep** — land the change at a spelling the
   old binary handles, converge, then sweep to the final spelling.
   (Pattern: the `Loops:loop(` qualified hop between the worker
   plumbing and the bare `while(` flip.)
4. **The stash-split** — when a fix and its first consumer share one
   file: stash, apply the fix alone, converge, commit, pop, converge.
   Verify the split actually split (a same-file fix + consumer stashed
   together pop as one — check `git log` before assuming).

### Seed hygiene

- After ANY failed bootstrap, restore clean uncompressed seeds from the tracked archives with `gzip -dkf bootstrap/spec.ll.gz bootstrap/sysabi-*.ll.gz bootstrap/runtime-*.ll.gz`
  before diagnosing: a failed run's drift-cp can save a partial or
  broken emission, and a stale `bin/spec` makes tests lie.
- **But never destroy a drifted seed you are debugging** — the drifted
  emission is frequently the artifact itself (rebuild the failing
  binary from it with `-g -no-pie` for symbolized traces). Checkpoint
  it: `cp bootstrap/spec.ll /tmp/seed_checkpoint.ll` before any checkout.
- Never hand-edit `bootstrap/spec.ll`, `bootstrap/sysabi-*.ll`, or `bootstrap/runtime-*.ll`; they
  are generated (the only exception is a mechanical 1-to-1 symbol rename ratchet
  immediately verified by `./bootstrap.sh`). Hand patches otherwise evaporate or poison the next
  convergence.
- A clang failure ON `bootstrap/spec.ll` or `bootstrap/runtime-*.ll` = a
  poisoned seed. A panic during the VERIFY step = the just-built binary
  misbehaving on its own sources (a real bug in the new code).

---

## 2. Convergence and determinism

- The fixed point is BYTE-exact: the freshly built compiler must
  re-emit its own seeds (`bootstrap/spec.ll`, `bootstrap/sysabi-<os>.ll`,
  and `bootstrap/runtime-<os>.ll`) identically. Every emission-affecting change
  must be **deterministic and machine-independent**: no thread-count
  dependence, no map-iteration order, no timing in the output. Verify
  with N runs + one output hash.
- Runtime *body* changes go live one bootstrap cycle after `spec.ll` (see
  the two-part landing). Expect the first cycle's verify to still emit
  the old runtime before cycle 2 converges it.
- Convergence failure modes, in sighting order:
  - clang errors on `bootstrap/spec.ll` or `bootstrap/runtime-*.ll` → poisoned seed (restore).
  - clang linker errors on the DRIFTED seed at cycle 2 → the new sources
    reference a runtime symbol the old runtime seed lacks (two-part landing).
  - LoadErrors/type errors at cycle 1 → the change needs a bridge the
    old binary doesn't have.
  - Runtime panic during the verify → a real bug in the new code; gdb
    the just-built binary, not the seed.

---

## 3. Edit-tool discipline

- **Single-file or targeted edits: the built-in Edit tool, always.**
  Scripts duplicate context badly, no-op on near-miss patterns, and
  duplicate insertions when patterns collide.
- **Scripts are for genuinely multi-file mechanical transforms**:
  renames across many files, sweeping call-site rewrites. Even then:
  - count the matches before applying; print what changed;
  - scope the transform (per function/accumulator, not blanket);
  - review a sample diff after — silent no-ops (a trailing-paren
    mismatch in the search string) and duplicate insertions are the
    two observed failure modes;
  - beware indentation-scoped patterns missing deep-indented sites.
- After any mechanical pass: grep for stragglers
  (`grep -rn <old-spelling> spec/ utilities/ examples/`), then converge.

### Formatting

- Spec sources: tab indentation, one statement per line. Match the
  surrounding code exactly.
- Control flow calls (`if`, `unless`, `while`, `until`, `repeat`, `times`, `range`, `downto`)
  prefer `as Function` infix notation (`if { cond } then { ... }`, `while { cond } { step }`);
  regular domain method calls use named arguments (`get(index: i, default: '')`).
  Never mix positional and named arguments in the same parenthesized call (§I.3).
- The emitted LLVM IR lives inside string literals / heredocs:
  verify the generated IR/C compiles by emitting (`--emit-llvm` / `--emit-runtime`)
  and eyeballing the changed region before bootstrapping. Note that `'''...'''`
  is raw (preserves `\n` literally for C strings), whereas ```` ```...{{expr}}...``` ````
  is interpolated AND processes escapes (so C escapes inside ```` ```...``` ````
  must be doubled as `\\n`, `\\r`, `\\0`).
- Verify indentation after script edits — a mis-indented block parses
  but reads wrong, and the next contributor pays.

---

## 4a. Running the tests

- **The runner is specunit** — `utilities/specunit/src/SpecUnit.spec`, a
  standalone Spec program that is part of the language's ecosystem, not
  a compiler mode. The compiler stays lean: it has no test mode and no
  knowledge of the framework; iterating on specunit or the specunit
  package never rebuilds the compiler.
- **Building and invoking the runner.** While developing the test
  runner, build specunit into `bin/` so it stays handy for running the
  project's tests:

  ```
  bin/specbuild utilities/specunit/specunit.json
  bin/specunit -t .
  bin/specunit -t . --scope surface          # fast smoke wave
  bin/specunit -t compiler/tests -g lang:closures   # targeted group filter
  ```

  *(Note: all compiler-linked binaries — `spec`, `specbuild`, `speclint`, `speclsp`, `specunit` — include `-s plugins/specobj/src -s plugins/specstruct/src -s plugins/specllvm/src`, and raw `bin/spec` requires explicit `--plugin specobj --plugin specstruct` (or `--dir-plugin <dir=plugins>`). Prefer `bin/specbuild utilities/<tool>/<tool>.json` so plugins and `cli.json` assets are handled automatically.)*

  `-s` is the compiler executable the tests are compiled with (default
  `bin/spec`); `-t` is a test directory, repeatable or comma-separated,
  scanned recursively (dot directories skipped). `--scope` caps the
  `TestScope` wave progression (`surface` → `structure` → `behavior` →
  `stress` → `deep`); `-g`/`--group` filters by hierarchical `testGroup`
  prefix (e.g. `compiler:parser`, `lang:closures`). Exit 1 on any failure.
- **The framework lives in `utilities/specunit/`** (moved out of the
  compiler's `spec/lib` tree): `SpecUnitTest` (the base — and the suite
  ENTRY: its argv-Map init constructs the runner, its empty init keeps
  test classes instantiate-able, so a suite compiles with plain `spec`
  and its binary self-runs), `SpecUnitRunner` (discovery by inheritance
  over the reflection registry, per-test fresh instances, the report),
  `SpecUnitState` (the held assertion registry), `Assert`,
  `TestResult`, `CheckRecord`.
- **Classification is self-describing**: each candidate `.spec` file's
  `#!` banner declares `#! specunit: suite|negative|run-fail|helper`;
  `#! expect: <text>` lines carry the expected diagnostics (the
  former hardcoded negative-fixture table moved into the files).
  Unmarked files that mention the specunit package are suites;
  everything else is a helper or a standalone program and is skipped.
  `-t` accepts repeated flags or comma-separated dirs; the walk is
  recursive, dot directories skipped.
- **Parallel**: the wave runs on `Parallel:run` with threads =
  cores − 2 (floor 1) — per-suite work items are pulled stride-wise by
  worker index, and the results are recorded into the held registry
  (mutex-protected arrays), so the wave is safe per worker. (The floor
  behind `Process:threadCount()` must report the MACHINE's cores — an
  earlier version read `/proc/self/status`'s `Threads:` line, which is
  the process's current thread count, 1 at startup: every
  cores-derived worker count collapsed to a serial wave.)
- **Display**: per-item results print in queue order when the wave is
  done, failed items' evidence underneath, then the summary and the CI
  exit (1 on any failure).
- **What it runs**: the specunit suites across `compiler/tests/`,
  `stdlib/tests/`, `utilities/`, and `examples/` (including compiler-as-library
  suites in `compiler/tests/compiler/` and negative fixtures in
  `compiler/tests/lang/negative/`). The bootstrap fixed-point freshness is the
  bootstrap gate's job (`./bootstrap.sh` verifies the fixed point
  byte-for-byte; all compiler stages, optimizer passes, and LLVM IR
  emission are thread-count-independent, producing byte-for-byte
  identical IR between `--threads 1` and `--threads N`).
- **SpecUnit suites**: a suite file named exactly like its class
  (`TestByte.spec` defines `TestByte`), class starts with `Test`,
  methods start with `test`, void with zero parameters, constructed by
  name through the reflection registry. Assertions are typed
  (`Assert:areEqualInt/areEqualString/areClose/isTrue/isFalse/fail`)
  and soft — a failed assert records and the method continues; the
  result passes iff its failure list is empty. Lifecycle:
  `beforeEach`/`afterEach` by convention. The suite binary prints the
  report table and exits 1 on any failure (the CI contract); the
  runner gates on the exit code and the presence of the `== SpecUnit ==`
  report table.
- **The framework and the floor**: the framework lives in
  `utilities/specunit/` (file name = class name): `SpecUnitTest` (the
  base and the suite entry — argv-Map init runs the runner, empty init
  keeps test classes instantiate-able), `SpecUnitRunner` (discovery by
  inheritance over the reflection registry, fresh instance per test,
  the report), `SpecUnitState` (the held assertion registry),
  `Assert`, `TestResult`, `CheckRecord`. Beneath it the reflection
  floor (`spec_class_registry` + the `base:sys:Introspection`
  wrappers) is deliberately domain-neutral — class/method metadata
  only, never test concepts. The meta flag vocabulary: 1 = declared
  Void, 2 = zero parameters, 4 = paramless-Function (the empty
  function, a distinct non-void type); emission details live with the
  IR class-registry builder (`IrBuilder` / `LlvmEmitter`).
- **Entry semantics and the loudness gate**: the base's argv-Map init
  stamps `SpecUnitTest:entryStamped` (held array — held references are
  immutable, contents are not), fires the `onEntry(args)` hook
  (single-signature, so suites can `replace` it — the overloaded init
  itself cannot be), then calls `runTests()`. Suites pin
  entry-selection semantics by replacing `onEntry`
  (`compiler/tests/lang/TestEntryPreference.spec`); the two-hop inherited-entry chain
  is `compiler/tests/lang/TestEntryInheritedInit.spec`. The runner FAILS any
  suite whose binary exits 0 without a `SpecUnit` report table —
  entry-init machinery failing to start the runner is loud, never silent
  empty-green. Entry-emission properties for non-suite entries (a root
  class with no init anywhere, a zero-arg init called at true arity,
  the non-constructible-overload fallback) are verified via
  `Assert:runSucceeds` in `compiler/tests/lang/TestEntrySelection.spec`.
- **Report vocabulary**: a test GROUP is a class, a TEST is one method
  execution — the suite summary reports both (`N test groups, M tests
  passed, F failed`).
- **Compiler memory (measured, the driver's own RSS monitor)**: a
  typical suite compile peaks ~7 MB; the self-compile (the heaviest
  regular path) ~70 MB, ~71 MB under `--debug`. `/usr/bin/time -v`
  readings of a compile-to-binary are dominated by the GCC CHILD
  (~90 MB on suite-sized C, dominated by clang compiling the ~1.4M-line seed at -O2) — not
  the compiler's own usage; use the driver report's `memory X MB peak`
  line for the compiler process itself.
- **Sanitized gate**: build an ASan+UBSan compiler from the seeds, then
  build and run the runner with it — specunit, every suite compile,
  and every produced binary run under the sanitizer; run it after any
  compiler-internal change:

  ```
  clang -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=undefined \
      -fno-omit-frame-pointer -Wno-override-module -x ir -c bootstrap/runtime-linux.ll -o /tmp/spec_rt_asan.o
  clang -O1 -g -Wno-override-module -fsanitize=address,undefined -fno-sanitize-recover=undefined \
      -fno-omit-frame-pointer bootstrap/spec.ll bootstrap/sysabi-linux.ll /tmp/spec_rt_asan.o -o bin/spec-asan -pthread -lm -ldl -no-pie
  ASAN_OPTIONS=detect_leaks=0 bin/spec-asan --quiet \
      -i utilities/specunit/src/SpecUnit.spec \
      -s utilities/specunit/src -s tooling/src -s compiler/src -s plugins/specobj/src -s plugins/specstruct/src -s plugins/specllvm/src -s stdlib/src \
      -o bin/specunit-asan
  ASAN_OPTIONS=detect_leaks=0 \
  UBSAN_OPTIONS=print_stacktrace=1:halt_on_error=1 \
      bin/specunit-asan -s bin/spec-asan -t compiler/tests -t stdlib/tests -t utilities -j 2
  ```

  Leak detection is OFF by default: strings are refcounted and
  interned, and the direct-leak residue after a self-compile is ~1.18
  MB / ~86k allocs, dominated by fresh-owned values consumed by
  retaining sites. The gate covers the dangerous classes:
  use-after-free, out-of-bounds, double-free, fatal UB.
- **Cross-language benchmarks**: `support/run_benchmarks.sh` runs 8 striped suites (`mc_pi`, `binary_trees`, `word_freq`, `poly_dispatch`, `channel_pipe`, `sort_array`, `nbody`, `closure_pipe`; filter with `SUITE=<name>`) across C, C++, Rust, Go, Java, Kotlin, Node.js, Python, Ruby, and Spec (see `README-PERFORMANCE.md`).

### speclint — the standalone linter

- **The linter is speclint** — `utilities/speclint/`, the specunit
  treatment applied to the compiler's former `--lint`/`--audit` modes
  (both removed from the Driver). The binary imports the compiler's
  front-end by namespace (`lexer`, `parser`, `ast`) plus the speclint
  package and lints IN-PROCESS — no compiler subprocess, no diagnostic
  scraping. Iterating on lint rules rebuilds only `bin/speclint`; the
  bootstrap seed never reconverges for a lint change.
- **Building and invoking:**

  ```
  bin/specbuild utilities/speclint/speclint.json
  bin/speclint path/to/file.spec           # one file
  bin/speclint .                           # entire repository (recursive)
  ```

  - **Always rebuild `bin/speclint` after parser/AST changes** so it parses
    newly added syntax with the updated front-end.
  - **Zero-warning, zero-notice discipline for touched files**: new and
    modified `.spec` files must pass `bin/speclint <file>` with **0 warnings
    and 0 notices** — including tabs-only indentation, line length <= 160
    chars, method length <= 120 lines, no unnecessary leading `:`, template
    strings over `+`/`.` literal concat, constructor shorthand (`Map()` over
    `Map:init()`), and avoiding trivial `init` overrides when inherited
    `Class:init` suffices.
  - Tree mode skips `#! specunit: negative` fixtures (compile-must-fail
    sources — linting them is permanent noise). Exit contract: 0 clean,
    1 warnings or syntax errors (notices are informational and never
    gate), 2 usage.

### Writing, grouping, and scoping tests (`SpecUnit`)

- **Suite structure & entry ordering**:
  - Name the file identically to the suite class (`TestFeature.spec` ->
    `Class of SpecUnitTest is TestFeature`).
  - **Always place the `SpecUnitTest` subclass FIRST in the file.** Put any
    helper classes, interfaces, or fixtures *below* the suite class so entry
    selection picks the suite class (placing a helper class first causes the
    binary to run the helper and exit 0 with no SpecUnit report table).
  - Put `test`-prefixed zero-argument void methods on the suite class; keep
    assertions focused and deterministic.
- **Hierarchical grouping (`testGroup`)**:
  - Every suite declares `replace [Str] is testGroup: [...];` using a
    consistent domain prefix:
    - Compiler internals: `['compiler', 'lexer']`, `['compiler', 'parser']`,
      `['compiler', 'semantic']`, `['compiler', 'codegen']`, `['compiler', 'driver']`.
    - Language features: `['lang', 'closures']`, `['lang', 'types']`,
      `['lang', 'oop']`, `['lang', 'control']`, `['lang', 'concurrency']`,
      `['lang', 'negative']`.
    - Standard library, tooling, examples: `['stdlib', 'suit']`,
      `['stdlib', 'net']`, `['utilities', 'specunit']`,
      `['examples', 'specedit']`.
  - Filter during iteration with `bin/specunit -t . -g <prefix>` (e.g.
    `-g lang:closures` or `-g compiler:parser`).
- **Wave scoping (`testScope`)**:
  - Every suite declares `replace TestScope is testScope: TestScope:<LEVEL>;`.
    `specunit` runs waves in order from `SURFACE` up to `--scope`:
    - `SURFACE`: fast smoke tests of core syntax, types, and public API surface.
    - `STRUCTURE`: structural compiler/runtime invariants (AST, parser, loader,
      overrides, control flow, generics, IR shape).
    - `BEHAVIOR`: thorough feature behavior, edge cases, and compile-time
      negative diagnostics (`Assert:compilerRejects`).
    - `STRESS`: concurrency, atomics, ARC leak/memory plateau, heavy loops.
    - `DEEP`: regression suites, runtime panic verification (`Assert:runFails`),
      deep optimization/codegen/vtable/destruction checks.
- **Coverage discipline**:
  - Pair positive runtime tests with negative compile-time tests
    (`Assert:compilerRejects(source: ..., expect: ...)`) and, when applicable,
    runtime failure tests (`Assert:runFails(source: ..., expect: ...)`).
  - Iterate quickly with `-g <group>` and `--scope surface|behavior`, then
    gate every phase/commit with the full `bin/specunit -t .` run.
- **Linter & cross-file analysis layout**: `utilities/speclint/` holds the CLI entry program
  (`SpecLint.spec`, `cli.json`, `speclint.json`, and `tests/`),
  while the reusable lint engine and rules live in `tooling/src/base/tooling/lint/`
  (`Linter.spec`, `LintIssue.spec`, `LintRule.spec`, `LintRunner.spec`,
  `SourceMasker.spec`, `FixApplier.spec`, and `rules/*.spec`).
  Cross-file inheritance, unwind-kind propagation, and member queries live in `tooling/src/base/tooling/analysis/`
  (`ProjectSourceResolver.spec`, `WorkspaceIndex.spec`, `UnwindAnalyzer.spec`), shared by `LintRunner`
  (two-pass parallel indexing powering `checkProgramWithIndex`/`collectFixesWithIndex`
  rules such as `abstract-class-header`, `interface-parent`, `unimplemented-abstract`,
  `pure-layer-capability`, `cimv-boundary`, and `unwind-guard-mismatch`)
  and `SpecLanguageService` (`speclsp`/IDE hover).
  `utilities/speclint/tests/` (`TestSpeclint.spec`, `TestSpecLintFix.spec`,
  `TestWorkspaceIndexLintRules.spec`, `TestCimvAndUnwindLintRules.spec`) is the rules' regression net.
- **Namespace-scoped class loading**: `Loader` deduplicates classes by
  qualified name (`seenClasses` = `namespace:ClassName`), so same-named
  classes in distinct namespaces (for example, during a package migration)
  can coexist cleanly as long as each caller imports the desired namespace.

## 4b. When stuck

- **If the same class of failure repeats twice, stop theorizing.**
  Instrument and measure; the theories in this project's history were
  wrong more often than right (four optimization levers falsified by
  measurement).
- The tools that worked, in the order to reach for them:
  1. Reproduce minimally (a small .spec file isolating the shape).
  2. Read the generated LLVM IR at the failing site (`--emit-llvm` + grep).
  3. `gdb -batch -ex "break spec_panic_bounds" -ex run -ex bt` — the
     panics exit(), so post-mortem bt needs the breakpoint.
  4. ASan the seed (`-fsanitize=address`) for the corruption class;
     gprof (`-pg`) for the timing class.
  5. Temporary instrumentation in the compiler (per-stage prints,
     allocation histograms) — **revert it before committing**; the
     histogram/prelude patches of the memory investigation were
     explicitly temporary.
- A fix that survives the tests but contradicts your mental model is
  still unexplained. Explain it or keep digging — the model pays for
  itself on the next bug.

---

## 5. sysinternal, wrappers, and `as`

### The sysinternal floor

- `base:sysinternal:X` is the FLOOR:
  1. **Unmanaged pure-Spec runtime primitives (`Arc`, `Pool`, `Arena`, `Intern`)**:
     written in pure Spec over `base:sysinternal:Mem` and compiled inside
     `IrModule` without automatic ARC retain/release/pool-frame instrumentation
     so they never recurse into themselves.
  2. **Compiler-lowered memory and metadata intrinsics (`Mem`, `Introspection`, `Conditional`, `Loops`)**:
     lowered directly by the LLVM IR builder and `CallLowerer` plugins.
  3. **Minimal pure-LLVM runtime floor declarations (`Console:rt_error_line`, `Process:rt_*`)**:
     body-less declarations bound structurally by `SysinternalCallLowerer` to
     `spec_rt_*` / `spec_atomic_*` in the pure-LLVM runtime (`LlvmRuntimePrelude`,
     `LlvmRuntimeShared`, and `Llvm{Linux,MacOs,Windows}Runtime`). `Console:rt_error_line`
     is kept intentionally as a lock-free, allocation-free stderr sink for `Arc` diagnostics.
- OS/platform APIs (files, dirs, processes, sockets, console, time, audio, fonts, windowing,
  file watching) live in pure Spec under `stdlib/src/base/sysabi/{linux,macos,windows}/`
  and call upstream OS libraries directly via `DynLib` and `Mem`/`CStructBuf` (zero C shims).
  The runtime floor accepts and returns only scalar handles and raw byte pointers — all
  `String`/`Array` construction and closure invocation happen in pure-Spec `base:sys` and
  `base:net` wrappers.
- The gate is structural: only `base:sys` (and stdlib packages) may call
  `base:sysinternal`. User code calls the wrapper; the wrapper's methods
  delegate to the floor.

### Compiler design posture: data structures, not known names

The language's design philosophy — keep the compiler minimal and build
the language in the standard library — has a compiler-internal
counterpart:

- The compiler should dispatch on STRUCTURAL properties — declared
  namespaces, contracts, modifiers, metadata — rather than hardcoded
  class names or keyword lists. Every name-keyed special case
  (the transparency list, the builtin table's class gates, the
  bare-construct parse's name checks) is a debt marker: the structural
  version is a declared annotation the machinery reads. When touching
  one of these sites, prefer moving the decision onto a declaration.
- Existing examples of the structural form: the sysinternal wall
  (namespace segments), the class-model-enum classification (Enum
  root + held members, not a name list), the held-member registries
  (built from declarations, not hardcoded surfaces), the purified
  `Primitive` enum (strictly unboxed machine scalars — `String`/`Str`,
  `Any`, and `Function` are normal heap/reference types; equality,
  ordering, and casts dispatch structurally via `Equatable`, `Comparable`,
  `Stringable`, `castable`, and `TypeChecker:isImmutableClass` with zero
  `isStringLike()` checks), and plugin-declared value-type traits
  (`ICompilerPlugin:valueTypeHeaders()` stamped onto `ClassInfo:isValueType`,
  removing all stringly-typed `'Form'` checks from `compiler/src/`).
- The control-flow constructs are the model for the whole standard
  library: a minimal floor primitive in base:sysinternal, a real
  same-name wrapper implementation in base:sys composed from it, and
  the compiler's inline lowering as the fast path for the literal
  shapes. Nothing in the language is a compiler special case that
  isn't also inspectable Spec code.

### How `as` works — and what it grants

- `['ns', 'pkg', as X()]` **instance-imports** X. It grants:
  - bare function calls resolved through the provider walk,
  - instance dispatch (elided, or field-ful through the synthesized
    `_import_X` field when X has fields),
  - type annotations, construction, and qualified nested-type references
    (`X:Inner`) — `AccessAndVisibilityChecker` treats `as X()` as granting
    both instance calls and type/construction access.
- `['ns', X]` (the plain form) is a pure type import (no bare calls, no
  synthesized `_import_X` field). The two coexist in one using list.
- Declaration-side defaults (`X is x : X:init()`) are construction the
  DECLARING class bakes in; they gate against the declaring class's
  imports like a body expression.
- Edge cases on record: a duplicate as-import of one class is an error
  (E3); the as-form's `_import_X` field rides the as-grant
  (exempt from the plain-form construction gate); any same-file class's
  using grants the file (the compilation-unit convenience — a sibling's
  plain import admits what yours alone would not).

### Modern control flow & legibility discipline

The codebase uses modern, optimized Spec control structures across the
board to keep compiler, standard library, and application code clean,
legible, and fast:

- **Scope merging via `as`**: Always import control-flow providers with `as` (subclasses of `Class` inherit both via `merge [[String]] is using:`):
  ```spec
  replace [[String]] is using: [
      ['base', 'sys', as Conditional()],
      ['base', 'sys', as Loops()]
  ];
  ```
  This brings `if`, `unless`, `try`, `noneOf`, `match`, `while`, `repeat`, `until`, `times`, `range`, `downto`, `rangeStep`, `each`, and `forever` directly into bare scope. Avoid redundant qualifier prefixes (`Conditional:if`, `Loops:repeat`, `Loops:while`).
- **Replace if-else cascades with `else if`, `match`, & `unless`/`noneOf`**:
  - For discrete values, variant enums, or strings: `match val when [ ... ]` (with optional `default { ... }`).
  - For multi-condition ladders: `match [ { c1 }: { a1 }, { c2 }: { a2 }, else: { fallback } ]` (zero-allocation C11 else-if chain) or `if { c1 } then { a1 } else if { c2 } then { a2 } else { fallback }`.
  - Use `unless { cond } then { ... }` for negated guards, `try { ... } guard { (SpecError is err) ... }` for unwind guards, and `noneOf(checks: [...])` for multi-flag false checks.
- **Use dedicated loop structures**:
  - `while { cond } { ... }` for stateful iteration (declare loop state as `local` variables before the loop).
  - `times n { (Int is i) ... }`, `range start end { (Int is i) ... }`, `downto start end { (Int is i) ... }`, `rangeStep start end step { (Int is i) ... }` for indexed ranges.
  - `repeat n { ... }` for index-free count loops; `until { cond } { ... }` for post-test; `each list { (String is s) ... }` for `[String]`; `forever { () of Boolean ... }` for `Boolean`-terminated loops.
- **Target-typed shorthand initializers**:
  - Prefer `Type is x: ()` / `Type is x: (k: v)` / `Type is x: (a, b)` over repeating `Type is x: Type(...)` (enforced by `PreferShorthandInitializerRule`).
- **Enums, `held` constants, and UI composition**:
  - Use `Enum` (simple/value or payload sum types) and `held` constants over raw strings or magic numbers so `match` exhaustiveness and type checking catch drift at compile time.
  - Keep UI views composable: small `Node`/`Widget` subviews and private `local Function of Node` section builders, with CIMV separating `model/`, `util/`, `coordinator/` (with `coordinator/interfaces/`), and `view/`.
- **Infix notation for conditionals**:
  - Single branch: `if { cond } then { ... }`.
  - Two branches: `if { cond } then { ... } else { ... }`.
  - Value-yielding expressions: `local T is res: if { cond } then { val1 } else { val2 };`.
  - Direct returns: return `match` or `if` expressions directly rather
    than mutating temporary variables and returning after.
- **Argument discipline**: Never mix positional and named forms in one
  parenthesized call (e.g. `if({ cond }, { then }, else: { ... })` is rejected by §I.3).

### Traps on record

- `Array:add` with an array item CONCATENATES (`spec_array_add_array`)
  — pushing an array into an array-of-arrays silently adds zero
  elements. Use indexed `set` on pre-sized slots.
- The claim pool is thread-local and its eviction is a heuristic window
  the structured per-statement frame design removes the
  tail.
- String literals in generated C leak identifier-shaped text into any
  substring scan of the body — the capture scans strip literals first.
- A new compiler KEYWORD instantly outlaws that spelling as an
  identifier everywhere (locals, members) — the converged binary
  rejects what the seed binary accepted. Grep self-source for the
  spelling BEFORE adding the enum entry (the `held` local in
  generateProgram died to this).
- The held once-guard : CAS 0->2 under acq_rel,
  release-store 1, losers spin on acquire. A held INITIALIZER may not
  reference same-class held members (mutual guards deadlock);
  cross-class chains and held-function bodies are unrestricted —
  checker-enforced, tests n30/n31.
- Keyword retirement (the when removal): the DELETE rides
  one convergence (the old binary parses the keyword-less source
  fine — unused grammar is harmless), but the RENAME that reuses the
  freed identifier rides the NEXT one: the old binary's compiled
  surfaces (lexer maps, arg-name picks) still bind the spelling.
  Patch the seed's compiled picks for the rename convergence; the
  source supersedes on landing.
- The match's last-expression rule covers TERMINATED trailing
  expressions too (the explicit-terminator form): a statement-form
  match arm must not END with a value-yielding call — bind it to a
  local or the arm silently types as the yield.

---

## 6. The limits, concurrency contracts, and the falsification ledger

### The falsification ledger (measure, don't assume)

| Lever | Result |
|---|---|
| The AST slab (bump-allocated nodes) | FALSIFIED: +112 MB — nodes die incrementally; the slab hoarded them |
| String interning (tokens) | FALSIFIED: +318 MB, 40% slower — it immortalizes the open vocabulary |
| String interning (type stamps) | NEUTRAL — kept: the stamps are canonical now |
| The Expression pointer fusion | ~1% — kept (fewer fields), stages 2–3 cancelled |
| The Buf accumulators | NEUTRAL — kept: better shaped |
| The parallel GENERATION | LANDED: gen 1493→811 ms |
| The parallel LOAD | FALSIFIED: the discovery is inherently serial (the namespace acceptance needs each parse first); the batches lose to spawn overhead |
| Per-object `SHARED`/`THREAD_LOCAL` ARC bit (without store write barriers) | FALSIFIED: unsound under multi-wave `Parallel:run` (Wave 1 worker-allocated objects stored into pre-existing main-thread containers are read concurrently in Wave 2); adding store write barriers would penalize single-threaded code everywhere. Replaced by inline `IMMORTAL` short-circuit + inline MT atomic fast paths in `LlvmRuntimePrelude.spec` (`binary_trees` 8T +8.7%) |
| Non-escaping closure by-value capture (`IrStaticAnalysis`) | LANDED: `closure_pipe` +7.2% (`111.1M` -> `119.1M items/s`, ahead of Kotlin) |
| Lock-free Vyukov bounded `SyncQueue` (`>>T<<`, power-of-2 capacity) | LANDED: `channel_pipe` +200% / 3.00× (`3.48M` -> `10.45M msgs/s`, `2.19× C`) |
| `!invariant.load` on constant `@.vtable.*` slot loads (`LlvmInstEmitter`) | LANDED: globally immutable read-only vtable slot metadata (object header `FieldPtr` loads intentionally excluded for `StackAllocPass` loop safety) |
| Zero-field `Enum` via `:` compile-time specialization (`ScopeSpecializer` + `Enum.spec`) | LANDED: value-enum contract methods (`values`, `of`, `name`, `value`, `toString`) live in `Enum.spec` via `:` / `[:]` / `each :variants()` / `:firstVariant()` with zero synthesized `_backing` fields; tagged `Enum` `name()`/`ordinal()` overrides remain zero-field (−16 B/instance, `binary_trees` 1T +16.9%, 8T +7.8%) |
| Dev cache `.speci` flush + decoupled AST keys + reachable Stage 3 + parallel `.speci` wave decode + consolidated `.a` archive | LANDED: warm dev build `3,253 ms` -> `2,725 ms` (−16%), peak RAM `119 MB` -> `93 MB` (−22%), AST cache hits `0/121` -> `92/121`, Stage 3 IR build `1,537 ms` -> `1,102 ms` (−28%) |
| Full-body `.speci` for generic stdlib files (serial decode) | FALSIFIED: +293 ms slower in Stage 1 (`736 ms` -> `1,029 ms`) — serial binary AST decode of large generic bodies loses to 12-thread `Pass2BodyParser` |
| 124-shard ThinLTO bitcode library cache in release (`-O 2 --lto`) | FALSIFIED: slower link (`534 ms` -> `1,148 ms`) AND 52–57% runtime regressions (`PolyDispatch`, `ClosurePipe`) because `!mod:isLibCacheBuild` disables closed-world Spec IR passes (`DevirtPass`, `ClosureSpecPass`, `ArcBorrowPass`, `IrInlinePass`) across library boundaries |
| `surfaceDeps` lazy loading on top of per-class `ClassAbiHash` | FALSIFIED (architectural precondition): `ClassAbiHash` hashes full transitive `using` graphs for invalidation soundness, so skipping implementation-only `using` files changes hashes between cold and warm builds; superseded by per-namespace Merkle package cache below |
| Per-namespace Merkle package cache (`NamespaceMerkleHasher`, `nsm:`/`nsm-spec:`, demand-driven `surfaceDeps`, parallel `.meta` decode via `DecodedLibMeta`, cached `cls_spec_*` `GenericSpecializer` body skip, lazy cwd fallback scan, minimal shard declares) | LANDED: warm dev build (`BinaryTrees.spec`, `-O g`, 12T) `~6.8s` -> `2,228 ms` (**3.05× faster**, `build IR: 957 ms -> 546 ms` −43%, peak RAM `78 MB`); `specunit` STRUCTURE batch `38.90s` -> `8.97s` (**4.3× faster**); release `-O 2 --lto` `3.79s` with zero runtime regression; **259/259 suites (1,439/1,439 tests) passed** |
| Adaptive LLVM sharding + `devFast` warm-build IR opt pipeline + interface-only `.speci` v15 for generic stdlib templates with batch lazy rehydration + bare-template `.a` caching + Merkle `(mtime, size)` stat index (`merkle_index_v1.tsv`) + ThinLTO final `-O2` `bootstrap.sh` | LANDED (alongside all 4 compile-time safety passes: must-use `Result` + `as Void`, `||T||:with` `<<T>>`-escape fix + `Form` returns, `AliasingChecker` local aliasing/re-entrancy + `.speci` bitmasks, and sound `<<T>>` move/borrow): warm dev build `HelloWorld.spec` `2,581 ms` -> `2,206 ms` (`46%` fewer LLVM lines `86K -> 46K`, Stage 4 `157 ms -> 10 ms`, `99/117` AST hits), `BinaryTrees.spec` `2,351 ms` -> `2,045 ms` (`49%` fewer LLVM lines `81K -> 42K`, Stage 4 `165 ms -> 11 ms`), `bootstrap.sh` ThinLTO `bin/spec` **1.73× faster** (`3,891 ms -> 2,248 ms`), release `-O 2 --lto` parity verified (`BinaryTrees` `1153ms`, `ClosurePipe` `23ms`, `ChannelPipe` `145ms`), **100% repo tests passed** |
| Tier-0 caching for `base:sysinternal` (`LibCachePolicy:isStdlibPath`/`pathTierIndex` + unified `LibCachePolicy:isFloorStub` skipping body-less floor stubs) | LANDED: concrete unmanaged runtime classes (`Arc`, `Slab`, `Pool`, `Intern`, `Cleanup`, `Heap`) cache into Tier-0 `.a` slices and `.speci` with existing Merkle invalidation while body-less floor stubs skip `.a` probing/reparse; warm dev build `HelloWorld.spec` `2,206 ms` -> `1,803 ms` (`−18%`, `−30%` vs `2,581 ms` baseline; `113/117` AST hits, Stage 2 `596 ms -> 196 ms`, `46K -> 27.4K` LLVM lines), `BinaryTrees.spec` `2,045 ms` -> `1,582 ms` (`−23%`, `−33%` vs `2,351 ms` baseline; `91/94` AST hits, Stage 2 `608 ms -> 190 ms`, `42K -> 23.8K` LLVM lines, `60 MB` peak); release `-O 2 --lto` unaffected (`useLibCache = false`) |
| Unified `LibCachePolicy:specMerkleLayoutHash` (`Byte`/`Object` primitive key-divergence fix + `isNoEmitBuiltin` probe skip) + method-level generic-method caching (`AstBinaryCodec` v16 generic-method body retention, `emitClassSlices` skipping `m:isSpecializedGeneric`, `emitSpecializedMethodsForClass`) | LANDED: eliminated spurious `List.spec` rehydration (`List__Byte` prober vs. writer key mismatch) and cached non-generic methods of `ThreadScope`/`Loops`/`Conditional`/`Control` in `.a` slices while emitting specialized generic methods `weak_odr` on demand; warm dev build `HelloWorld.spec` `1,803 ms` -> **`1,442 ms`** (`−20%`, `−44%` vs `2,581 ms` baseline; `90/92` AST hits, Stage 2 `137 ms`, Stage 3 `432 ms`, **`18,737` LLVM lines in `1` shard**, `60 MB` peak), `BinaryTrees.spec` `1,582 ms` -> **`1,200 ms`** (`−24%`, `−49%` vs `2,351 ms` baseline; `82/83` AST hits, Stage 2 `122 ms`, Stage 3 `328 ms`, `20,965` LLVM lines, `clang 170 ms`, `53 MB` peak) |
| Stage 1 loader fallback-scan fix (`Loader:candidatesFor` pure lookup; no eager `.` tree walk on wildcard imports) + surface-filtered parallel `.speci` prefetch + per-executable stat-key memo for `PackageCacheKey:compilerFingerprint` | LANDED: eliminated full-repo `.` tree walk (15,611 files) triggered by `candidatesFor('')` on every wildcard import (`['base', 'iterator']`) and memoized `compilerFingerprint` per executable `(cleanPath, mtime, size)` (`36 ms -> 1 ms`); warm dev build `HelloWorld.spec` `1,442 ms` -> **`1,132 ms`** (`load: 477 ms -> 178 ms`, **−63%**, `−56%` vs `2,581 ms` baseline), `BinaryTrees.spec` `1,200 ms` -> **`913 ms`** (`load: 447 ms -> 162 ms`, **−64%**, **sub-second**, `−61%` / **2.57× faster** vs `2,351 ms` baseline) |
| Demand-driven LLVM IR reduction (`IrModule:emitMethodMeta` eliding unused `@.mname.*`/`@.methods.*`, `LlvmRuntimePrelude` on-demand SIMD/DynLib blocks, Shard-0 `collectPrimaryHeaderFns` + external-function `skipF0` declare trimming) + `IrReachabilityAnalyzer` omitted-virtual isolation & transitive `specDeps` traversal (with `IrStaticAnalysis` unwind parity) + `Loader:astCacheHitFiles` unload-counter fix | LANDED: fixed `seedOmittedStructVirtuals` feeding cached `Introspection` public methods back into itself (which had falsely triggered `expandInstantiateReachable`, `expandIntrospectionReachable`, and `emitMethodMeta` on every warm build), closed transitive `.meta` `specDeps` traversal in both reachability and unwind analysis, fixed `astCacheHits <= loadedFileCount()` on unloaded files, and cut warm LLVM IR nearly in half: `HelloWorld.spec` `18,737` -> **`9,633` lines (−48.6%)** (`emit 46 -> 29 ms`, `cc 273 -> 252 ms`, `1,038–1,123 ms`, `1,299 KB` binary, `54 MB` peak), `BinaryTrees.spec` `20,965` -> **`11,384` lines (−45.7%)** (`emit 33 -> 24 ms`, `clang 171 -> 143 ms`, `cc 260 -> 217–229 ms`, `854–933 ms`, `912 KB` binary, `50 MB` peak) |
| Shared `depMetaById` transitive `.meta` cache (`LibCacheVerifier:verifyOneSpecDep` -> `BuildResult:preloadedDepMeta` -> `IrBuilder:loadSpecDepMeta`) + parallel `preDecodePreloadedMeta` for transitive `specDeps` | LANDED: eliminated quadruple `.meta` disk read (Stage 2 `LibCacheVerifier` + 3 serial Stage 3 reads in `IrStaticAnalysis`, `IrReachabilityAnalyzer`, and `IrLibCacheEmitter:tryLoadSpecDep`) and parallelized transitive `specDep` binary decoding across worker threads; warm dev build `HelloWorld.spec` Stage 3 `460–477 ms` -> **`350–399 ms`** (total **`1,008–1,027 ms`**, `−61%` / **2.56× faster** vs `2,581 ms` baseline), `BinaryTrees.spec` Stage 3 `360–370 ms` -> **`293–298 ms`** (total **`849–879 ms`**, `−64%` / **2.77× faster** vs `2,351 ms` baseline), `Driver.spec` dev warm `25.76 s` -> `24.87 s`; trade-off: +19–21 MB peak RAM (`54 -> 75 MB` / `50 -> 69 MB`) while `metaRaw` buffers live on `BuildResult` |
| OS-only non-host `sysabi` shard lowering (`IrModule:isOsShardOnly`, `IrBuilder:buildOsShardModule`, symmetric wrong-OS stubbing, OS-shard closure/vtable ownership) + `bootstrap.sh` `BS_JOBS` cap 16 (env-overridable) & condensed timed step output | LANDED: stopped lowering & optimizing the full ~16K-function compiler module twice extra for non-host `macos`/`windows` shards during `--emit-os-shards`; non-host shard optimization `34.28 s` -> **`0.17 s`**, `bootstrap/sysabi-linux.ll.gz` `288 KB` -> `121 KB`, verify peak RAM `3.29 GB` -> `~1.71 GB` (−48%) |
| Full `SpecOptimizer` parallelization (`WrapperUnwrapPass` ordered at 21 before `IrInlinePass` at 22; `IrInlinePass` immutable callee snapshots, per-caller `__inl_{{seq}}_` prefixes, 1-level loop-depth-first caller-proportional budgeting; shared parallel `PanicAnalysis`, `ClaimScanChunk`, `VtableFamily:precomputeFnCallsScoped`, `IrStruct:freezeLookupMaps`; parallel `ArcBorrowPass`, `PoolElisionPass`, `StackAllocPass`, `ConstFieldPass`, `DevirtPass`, `WrapperUnwrapPass`, `InlineHintPass`, `ConcatFusionPass`) | LANDED: host Stage 4 `18.21 s` -> **`3.14 s`**, `Driver.spec` full fixed-point verify emit (`-O2 -flto=thin`, 12 cores) `84.64 s / 3.29 GB` -> **`15.89 s / 1.71 GB`** (**5.3× faster**, −48% RAM), `--threads 1` == `--threads 12` byte-for-byte identical; release `-O 2 --lto` benchmark builds 23–38% faster (`3.52s–3.94s` -> **`2.25s–3.04s`**) with full runtime parity across all 8 benchmarks (`poly_dispatch` `709–712M calls/s` restored after replacing flat `inlinedCount < 24` with wrapper-first + loop-depth-first proportional budgeting) |
| Library-cache soundness fixes (`IrClassHelperBuilder:emitCachedStructRttiPairs` + `GenericSpecializer` rehydrating `bodiesOmitted \|\| skipBodyCheck` generic-method owners & `Driver:rehydrateOmittedGenericTemplates` clearing `skipBodyCheck`) | LANDED: fixed cached-build RTTI downcast panics (`P003`) for `.meta`-decoded structs skipped by `Loader` surface filtering and fixed cold-compiler / warm-stdlib generic-method body rehydration (`ThreadScope:spawnTyped`, `Loops:each`) |
| `specnative` Linux x86-64 direct ELF64 backend (`plugins/specnative/`, `INativePass`/`NativePipeline`, `X64RegAlloc`, `X64Encoder`, `Elf64Writer`, `LinuxTrampolineEmitter`, `-O 0`/`-O 1`) + per-class `.specnc` lowered-chunk cache + `.specir` inline/noReturn sidecars + `sourceDirs`/`libDirs` manifest split | LANDED: zero-LLVM/zero-`clang` direct dynamic ELF64 emission with warm `-O 0` builds in `0.37–0.50 s`, warm `-O 1` builds in `0.70 s` (and `examples/specdraw` warm build `9.54 s -> 5.62 s`); ST `emitArcRelease` direct `Arc_destroyObj` tail-jump, leaf TLS `emitClaimPool`, inline `Pool_pushErrorHandler`, 14-reg intra-block XMM scratch, callee-saved GP bit-packing for live-across-call `F64`, tail-call `Release` elimination, and cold-panic leaf exclusion |
| Shared IR opt upgrades: structural `PanicAnalysis:markNoReturn`, lean zero-Phi Dominator Mem2Reg (`AllocaPromoPass`), cold-aware hierarchy-safe `IrLicmPass` (`IrStruct:baseNames` declaring-base aliasing + non-null `%self`/`%p_*` seeding), and per-function closed-world `DevirtPass` (`!cachedExportFns`) | LANDED: `specnative -O 1` default cached builds run within **1.25×–2.73× of `specllvm -O 2`** across all 10 benchmark workloads and beat `specllvm -O 0` on 9 of 10 (`NBody` `2.64 s -> 1.01 s`, `PolyDispatch` `1.01 s -> 0.51 s`, `BinaryTrees_1T` `2.33 s -> 1.60–1.74 s`, `BinaryTrees_8T` `0.64 s -> 0.51–0.54 s`, `SortArray` `0.52 s -> 0.35 s`, `WordFreq` `0.25 s -> 0.23 s`) |

### The limits table

| Limit | Class | Contract |
|---|---|---|
| the lattice walks | — (no limit) | visited SETS, not counts: marked on entry, terminated on revisit |
| the claim pool | — (no limit) | thread-local STACK, starts at 8, doubles; the SELF-FRAMING claim wrapper releases at the call boundary |
| `Intern` bucket table | — (dynamic) | starts at 256 buckets (`Intern.spec`), doubles and rehashes when `count >= cap` |
| Loader scanTree `depth > 32` | GUARD (documented exception) | the symlink-cycle guard: a dir-symlink loop yields a fresh path per visit — no visited set applies. The eventual BUILD SYSTEM deletes this walk |
| Loader walk-up | BOUNDARY (no count) | climbs while nothing is indexed; terminates at the filesystem root by construction. Also build-system work |
| `Parallel:run` thread count | — (no upper clamp) | caller-controlled worker count (`Parallel.spec` imposes no fixed thread cap) |
| argv keys | — (fixed) | `spec_string_from_bytes` (sized) — no fixed buffer |

### The concurrency contracts (every parallel stage holds these)

- The claim pool is THREAD-LOCAL: a borrow's validity counts claims on
  its own thread only.
- The intern table reads lock-free (append-only atomic chains);
  insertion takes the mutex with a re-check. Entries are immortal.
- The AST is READ-ONLY during code generation. No memo writes onto
  shared AST nodes from workers (`namespaceJoined`'s cache was removed
  for exactly this).
- Workers share NOTHING mutable: registries are copied per worker, the
  per-class results land in pre-sized slots by index, and the merge
  walks a fixed order. The emission is thread-count-independent — the
  bootstrap fixed point holds on any machine.

### Deferred and documentation debt

- **Pure-Spec / 0-C floor completed:** `Arc`, `Slab`, `Heap`, `Pool`, `Arena`,
  `Intern`, `Mem`, `Buf`, `CliArgs`, `OsDispatch`, `Math`, and the
  containers (`String`, `Array`, `Map`, `List`) are all implemented in pure
  Spec over `base:sysinternal:Mem`. The OS layer lives in pure Spec under
  `stdlib/src/base/sysabi/{linux,macos,windows}/` (sharded into
  `bootstrap/sysabi-{linux,macos,windows}.ll.gz`), and the minimal runtime floor
  is emitted directly as LLVM IR by `LlvmRuntimePrelude`, `LlvmRuntimeShared`,
  and `Llvm{Linux,MacOs,Windows}Runtime` (`bootstrap/runtime-{linux,macos,windows}.ll.gz`).
- **docs/ refresh:** the language guide's runtime-dispatch sections
  should stay in step with the wrapper bodies. Content work, do from
  the code and tests.
- **Deferred by design:** generic as-imports (`as Box of Int()`);
  import aliasing (`as X() is alias`); type-differentiated overloads
  inside generic classes.

**The section-tag legend**: the user-facing diagnostics carry §- and
E-codes (§2.3, E9, E10 — stable shorthand; the semantics live in the
code and its tests). The retired planning docs' progress tags (the
Part/Stage/section numbers) are stripped from the source comments; do
not reintroduce them.

## 7. Values and reuse

- **Correctness, safety, reliability — in that order.** Speed is
  measured, not assumed: the optimization ledger holds four falsified
  levers (the AST slab, string interning, pointer fusion, the Buf
  accumulator conversion) — each implemented, measured, honestly
  recorded. A lever that measures neutral is recorded, not defended.
- **Unify or reuse code paths.** One canonical resolver per concern
  (`memberLookupRoot` for the receiver walks, `containsIdent` for the
  body scans, `copyRegistryMap` for the worker registries). Two copies
  of a rule WILL diverge.
- Call out redundant functionality when found (the old arena's
  immortality vs ARC; the serial loop left beside its parallel
  replacement) — delete it or document why it stays.
- Every debugging session ends with the instrumentation reverted and
  the gates green. The commit message records what was learned, not
  just what changed.

## 8. Error discipline

The error model is one currency (`SpecError of E` — kind enum,
description, captured stack trace) over three transports with fixed
jurisdictions, chosen by **failure expectation**, never by API accident:

| Transport | Jurisdiction |
|-----------|--------------|
| Result-return | Sync, *expected* failure with no sensible default (parse, compile, TLS handshake) |
| Callback | Async/scope operations; the caller must observe failure at the call site |
| Unwind | Fallback: exceptional paths, deep propagation, cross-thread transport, and the default when a caller supplies no handler |

**The rules every surface conforms to** (each has locks in the wave):

- **Never flatten.** A failure payload is the full currency, never a
  `String`. Callbacks take `Function(SpecError of <KindError>)`; the
  kind enums are plain variant enums per package (FileError, NetError,
  TlsError, AudioError, RegexError, HttpError, ThreadError, JsonError),
  their variant sets mirroring the surface's actual failure modes with
  the OS/protocol text riding the description.
- **No silent swallow.** Absent an async handler the default is
  **re-raise**, never a no-op. Sync Boolean/empty-returning APIs observe
  failure through their return; optional currency callbacks make the
  failure *observable* without changing the Never Null default.
- **No side channel.** No `hasError()`/`errorMessage()` getters, no
  instance-held error fields on the public surface. Private plumbing is
  allowed when it never outlives the call: the boundary delivers the
  currency and the state dies with it (TlsClient's `setFail` + exit
  delivery is the pattern; the `local`-marked field keeps it private).
- **Never Null defaults are sugar.** A `default:`-parameter getter
  unwraps the raising core and returns the default on failure — the
  raising core stays reachable for callers that need the currency.
- **Mixed-value collections are per-entry.** A table literal (`['k': v]`) whose values
  are not uniformly ARC-marked tracks ownership per entry (val_kind=0,
  per-entry is_arc); val_kind=1 (retain everything) only when every
  literal value is ARC-marked. Raw primitive bits must never be
  "retained".

**The gates**: the repo-wide greps (`no hasError(`, `no
onError: local Function(String`, no non-local `*Error`/`*Err`/`*Failed`
fields) plus the `held-error-state` lint rule (private `local` plumbing
exempt) plus each surface's currency tests. Package-private compile
carriers (ArexPattern's internal compile state) are plumbing, not side
channels — their user-facing observation is a currency callback.
