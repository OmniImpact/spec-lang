# Spec Executables (`bin/`)

This directory holds the native binaries built from the canonical pure-LLVM IR seeds (`bootstrap/spec.ll.gz`, `bootstrap/sysabi-<os>.ll.gz`, `bootstrap/runtime-<os>.ll.gz`) and Spec utility sources. Binaries are not tracked in git.

Building the full toolchain starts from zero (no pre-existing binaries):

## 1. Initial Step: Bootstrap the Spec Compiler

Spec is a self-hosting programming language with zero C runtime/PAL source. The canonical compressed LLVM IR seeds are tracked at `bootstrap/spec.ll.gz`, `bootstrap/sysabi-<os>.ll.gz`, and `bootstrap/runtime-<os>.ll.gz` (decompressed on demand by `./bootstrap.sh`).

To build the native `spec` compiler binary from source and verify the self-hosting fixed point:

```bash
./bootstrap.sh
```

Or using an explicit Clang binary:

```bash
CLANG=clang ./bootstrap.sh
```

This compiles `bootstrap/runtime-<os>.ll`, `bootstrap/sysabi-<os>.ll`, and `bootstrap/spec.ll` into `bin/spec` via Clang and verifies byte-for-byte convergence.

## 2. Build the SpecBuild Project Orchestrator

Once `bin/spec` is built, use it to compile `specbuild`:

```bash
bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s tooling/src -o bin/specbuild
```

## 3. Build Tooling Binaries via SpecBuild

Now that `bin/specbuild` is available, use it with each tool's manifest to build the standard utilities (`specbind`, `specunit`, `speclint`, `specinit`, `speclsp`, `specdbg`, `spechook`, `specinstaller`, `specinstall-helper`, `spectoolkit`, and `specifide`):

### Build the SpecUnit Test Runner (`specunit`)
```bash
bin/specbuild utilities/specunit/specunit.json
```

### Build the SpecLint Linter (`speclint`)
```bash
bin/specbuild utilities/speclint/speclint.json
```

### Complete Tooling Build Sequence
From zero to complete toolchain:
```bash
./bootstrap.sh && \
bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s tooling/src -o bin/specbuild && \
bin/specbuild utilities/specbind/specbind.json && \
bin/specbuild utilities/specunit/specunit.json && \
bin/specbuild utilities/speclint/speclint.json && \
bin/specbuild utilities/specinit/specinit.json && \
bin/specbuild utilities/speclsp/speclsp.json && \
bin/specbuild utilities/specdbg/specdbg.json && \
bin/specbuild utilities/spechook/spechook.json && \
bin/specbuild utilities/specinstaller/specinstaller.json && \
bin/specbuild utilities/specinstall-helper/specinstall-helper.json && \
bin/specbuild utilities/spectoolkit/spectoolkit.json && \
bin/specbuild utilities/specifide/specifide.json
```

*(Note: SpecBuild manifests are also provided for `spec` at [`compiler/compiler.json`](../compiler/compiler.json) and `specbuild` at [`utilities/specbuild/specbuild.json`](../utilities/specbuild/specbuild.json) for convenient subsequent rebuilds.)*

## 4. Verify

Run the full regression test suite:
```bash
bin/specunit -s bin/spec -t compiler/tests -t stdlib/tests -t utilities
```
