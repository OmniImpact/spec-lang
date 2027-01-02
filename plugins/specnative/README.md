# SpecNative Backend Plugin (`specnative`)

Pure-Spec Linux x86-64 native code generation backend (`IBackendPlugin`) that lowers Spec IR directly to dynamic ELF64 executables without LLVM, `clang`, or an external linker.

## Usage

```bash
# Fast dev build (-O 0) or optimizing native build (-O 1)
bin/specbuild --backend specnative -O 1 examples/specdraw
bin/spec -i app.spec --plugin specobj --plugin specstruct --dir-plugin stdlib/src=specobj,specstruct --backend specnative -O 1 -o app
```

- **`-O 0`**: Fastest compile times (`~0.37–0.50s` warm on small programs); skips heavy IR optimization and register allocation passes.
- **`-O 1`**: Enables full Spec IR optimization (`DevirtPass`, `IrInlinePass`, `AllocaPromoPass`, `IrLicmPass`, `PanicAnalysis`) plus native register allocation, loop/cold block layout, leaf-frame elision, and ARC/Pool fast paths (`1.25×–2.73×` of `specllvm -O 2`, beating `specllvm -O 0` across benchmarks).

## Architecture

- **Plugin Entry (`SpecNativePlugin.spec`):** Implements `IBackendPlugin`, capability checks, and atomic ELF64 output writing.
- **Native Analysis Pipeline (`INativePass.spec`, `NativePipeline.spec`, `NativeFnPlan.spec`):**
  - `NativeLoopAndColdPass` — loop-depth weighting and cold/noreturn panic-block classification (seeded from `IrModule:noReturnFns`).
  - `NativeBlockLayoutPass` — hot-path block ordering with cold/trap blocks pushed out of line.
  - `X64RegAlloc` — liveness, loop-weighted GP/XMM register allocation, 14-reg intra-block XMM scratch, and callee-saved GP bit-packing for live-across-call `F64` values.
  - `NativeLeafFramePass` — frame-pointer and callee-save elision for leaf functions (excluding cold-panic calls).
- **Lowering & Encoding (`SpecNativeLowerer.spec`, `X64Encoder.spec`, `X64Features.spec`, `NativeDataLayout.spec`):**
  - Multi-threaded lowering of reachable functions into relocatable `LoweredChunk`s.
  - Inline fast paths for TLS intrinsics, `spec_pool_frame`, `spec_pool_release_to`, `Pool_pushErrorHandler`, branchless diamond `if` increments, and tail-call `Release` elimination.
- **Runtime Trampolines & ELF64 Emission (`LinuxTrampolineEmitter.spec`, `Linux*Stubs.spec`, `Elf64Writer.spec`, `Elf64DebugEmitter.spec`):**
  - Hand-emitted fast paths for single-threaded and multithreaded `Arc_retain` / `Arc_release` (direct `Arc_destroyObj` tail-jump on `rc == 1 -> 0`) and leaf TLS `spec_claim_pool`.
  - Direct dynamic ELF64 + DWARF debug emission.
- **Incremental Caching (`LoweredChunk.spec`, `NativeChunkCodec.spec`):**
  - Caches per-class lowered machine code in `.specnc` files alongside `.specm` metadata and lightweight `.specir` sidecars (inline-eligible + `isNoReturn` functions) so warm `-O 1` builds preserve full inlining and LICM.

## Tests & Linting

```bash
bin/specunit -t plugins/specnative/tests
bin/speclint plugins/specnative
```
