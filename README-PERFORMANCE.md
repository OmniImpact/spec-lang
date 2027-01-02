# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Node.js, Python, and Ruby** across **8 distinct workloads**: numeric compute, object allocation & recursion, string/hash-map processing, polymorphic virtual dispatch, cross-thread MPSC channels, in-place array sorting, N-body simulation, and functional closure pipelines.

All benchmark sources and the measurement harness live in [`support/benchmarks/`](support/benchmarks/) and can be re-run with [`support/run_benchmarks.sh`](support/run_benchmarks.sh). All benchmarks are **compiled upfront in a single build phase**, then executed in **3 globally striped rounds** (Round 1 across all 8 suites and all 10 languages, then Round 2, then Round 3) so thermal or turbo-boost variation affects every suite and language equally, and every compiled workload is sized to run for at least ~200 ms to minimize timing jitter.

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | Highlights |
|---|---|---|---|---|---|
| **`channel_pipe`** | MPSC `>>Int<<` channels (3M msgs) | **10.45M msgs/s** (`0.287s`) | **3.1 MB** | **2.19× C** | Lock-free bounded ring buffer (**2.19× C**, **2.34× C++**, ahead of Ruby `10.15M`, **8.88× Node**; ~32× less RAM than JVM) |
| **`sort_array`** | Quicksort + comparator (4M ints) | **17.47M items/s** (`0.249s`) | **34.9 MB** | **1.29× C** | **#3 overall** (behind C++ `18.37M`, Rust `18.18M`); ahead of Java, Kotlin, C, Go, Node |
| **`word_freq`** | Strings & hash maps (4M lines) | **9.48M lines/s** (`0.424s`) | **3.2 MB** | **1.08× C** | **#2 overall** (behind C++ `9.75M`; ahead of C `8.78M`, Kotlin `8.70M`, Java `8.66M`, Go `7.99M`, Rust `7.92M`); **2.34× Node**; ~114× less RAM than JVM |
| **`mc_pi`** (1T) | Tight numeric loop (1B pts) | **417.0M pts/s** (`2.399s`) | **2.9 MB** | **1.00× C** | Parity with C (`417.4M`), C++, Rust, Go, Java, Kotlin; **1.76× Node** |
| **`mc_pi`** (8T) | Parallel compute (1B pts) | **2.95B pts/s** (`0.339s`) | **3.1 MB** | **1.00× C** | Parity with C (`2.96B`), C++ (`2.95B`), Kotlin (`2.98B`), Rust (`2.82B`); **1.83× Node**; ~15× less RAM than JVM |
| **`nbody`** | Mutable fields + FP math (10M steps) | **26.11M steps/s** (`0.384s`) | **2.8 MB** | **0.97× C** | Parity with C (`26.78M`), C++ (`27.00M`), Java (`26.25M`), Kotlin (`26.31M`); ahead of Node, Go |
| **`closure_pipe`** | Capturing closures + HOFs (20M ints) | **119.1M items/s** (`0.306s`) | **401.1 MB** | **0.86× C** | Ahead of Kotlin (`116.0M`); **2.39× faster than Node (`49.8M`)**; ~1.5× less RAM than JVM |
| **`poly_dispatch`** | Virtual/vtable dispatch (163.8M calls) | **712.4M calls/s** (`0.231s`) | **3.1 MB** | **0.86× C** | Ahead of Go (`707.3M`); **1.32× faster than Java (`540.8M`) and Kotlin (`534.3M`)**; ~15× less RAM than JVM |
| **`binary_trees`** (1T) | Allocation & recursion (depth 18) | **90.15M nodes/s** (`0.769s`) | **51.9 MB** | **0.97× C** | **Ahead of Go (`88.23M`), 1.47× faster than Rust (`61.25M`), 2.16× faster than C++ (`41.69M`)**; ~14× less RAM than JVM |
| **`binary_trees`** (8T) | Parallel allocation (depth 18) | **213.5M nodes/s** (`0.330s`) | **137.0 MB** | **0.92× C** | **1.10× faster than Rust (`194.0M`)**, **1.19× faster than C++ (`179.0M`)**, **1.35× faster than Node (`157.9M`)**; **less RAM than C (`163.9 MB`) and Rust (`148.7 MB`)** |

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 1,000,000,000 random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 418,060,000 | 1.00× | 4.237 | 101% | 47.5 MB |
| C++ | 417,920,000 | 1.00× | 2.394 | 100% | 4.6 MB |
| Java (C2 JIT) | 417,890,000 | 1.00× | 4.232 | 101% | 47.7 MB |
| C (anchor) | 417,350,000 | 1.00× | 2.397 | 100% | 2.8 MB |
| **Spec** | **417,010,000** | **1.00×** | **2.399** | **100%** | **2.9 MB** |
| Rust | 416,920,000 | 1.00× | 2.400 | 100% | 3.0 MB |
| Go | 416,380,000 | 1.00× | 2.403 | 101% | 3.0 MB |
| Node.js (v24) | 237,420,000 | 0.57× | 4.324 | 100% | 60.7 MB |
| Ruby 3.3 (no YJIT) | 5,714,800 | 0.014× | 3.534 | 100% | 19.8 MB |
| Python 3.14 (JIT) | 3,736,200 | 0.009× | 5.364 | 100% | 11.2 MB |
| Python 3.14 | 3,576,900 | 0.009× | 5.601 | 100% | 10.4 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 3,086,900,000 | 1.04× | 0.325 | 771% | 2.8 MB |
| Java (C2 JIT) | 3,003,000,000 | 1.01× | 0.672 | 710% | 48.3 MB |
| Kotlin (JVM) | 2,976,200,000 | 1.00× | 0.668 | 709% | 48.1 MB |
| C (anchor) | 2,961,800,000 | 1.00× | 0.338 | 741% | 3.0 MB |
| C++ | 2,953,800,000 | 1.00× | 0.340 | 732% | 4.5 MB |
| **Spec** | **2,949,900,000** | **1.00×** | **0.339** | **741%** | **3.1 MB** |
| Rust | 2,824,300,000 | 0.95× | 0.355 | 715% | 2.8 MB |
| Node.js (v24) | 1,609,000,000 | 0.54× | 0.650 | 723% | 155.8 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby).

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Java (C2 JIT) | 260,810,000 | 2.81× | 0.351 | 143% | 745.7 MB |
| Kotlin (JVM) | 257,860,000 | 2.78× | 0.360 | 137% | 807.9 MB |
| Node.js (v24) | 144,940,000 | 1.56× | 0.526 | 120% | 229.9 MB |
| C (anchor) | 92,769,000 | 1.00× | 0.741 | 100% | 34.3 MB |
| **Spec** | **90,148,000** | **0.97×** | **0.769** | **100%** | **51.9 MB** |
| Go | 88,229,000 | 0.95× | 0.779 | 248% | 36.4 MB |
| Rust | 61,251,000 | 0.66× | 1.123 | 100% | 34.9 MB |
| C++ | 41,690,000 | 0.45× | 1.655 | 100% | 36.9 MB |
| Python 3.14 | 11,482,000 | 0.12× | 0.291 | 100% | 13.5 MB |
| Ruby 3.3 (no YJIT) | 9,060,800 | 0.10× | 0.393 | 99% | 23.4 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 750,900,000 | 3.22× | 0.187 | 443% | 859.9 MB |
| Java (C2 JIT) | 690,220,000 | 2.96× | 0.193 | 467% | 864.6 MB |
| Go | 273,280,000 | 1.17× | 0.263 | 895% | 136.3 MB |
| C (anchor) | 233,020,000 | 1.00× | 0.295 | 647% | 163.9 MB |
| **Spec** | **213,540,000** | **0.92×** | **0.330** | **659%** | **137.0 MB** |
| Rust | 193,950,000 | 0.83× | 0.363 | 634% | 148.7 MB |
| C++ | 178,970,000 | 0.77× | 0.398 | 637% | 166.9 MB |
| Node.js (v24) | 157,910,000 | 0.68× | 0.526 | 636% | 665.8 MB |

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 4,000,000 structured `service:level:code` log lines across 3,072 unique hash-map keys (200,000 lines for Python/Ruby).

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 9,750,400 | 1.11× | 0.412 | 100% | 4.6 MB |
| **Spec** | **9,478,700** | **1.08×** | **0.424** | **100%** | **3.2 MB** |
| C (anchor) | 8,778,200 | 1.00× | 0.456 | 100% | 2.8 MB |
| Kotlin (JVM) | 8,695,700 | 0.99× | 0.555 | 137% | 390.6 MB |
| Java (C2 JIT) | 8,658,000 | 0.99× | 0.548 | 135% | 360.1 MB |
| Go | 7,994,300 | 0.91× | 0.503 | 109% | 7.9 MB |
| Rust | 7,923,300 | 0.90× | 0.505 | 100% | 2.8 MB |
| Node.js (v24) | 4,056,200 | 0.46× | 1.028 | 101% | 65.6 MB |
| Ruby 3.3 (no YJIT) | 1,249,800 | 0.14× | 0.193 | 98% | 20.4 MB |
| Python 3.14 | 1,204,300 | 0.14× | 0.175 | 100% | 11.3 MB |

---

## 4. Polymorphic Virtual Dispatch — `poly_dispatch`

Iterates 20,000 rounds (500 for Python/Ruby) over 4,096 heterogeneous `Shape` subclasses (`Circle`, `Rect`, `Triangle`, `Ellipse`), invoking virtual `area()` and `perimeter()` methods (`163.84M` total calls).

| Language | Rate (calls/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Node.js (v24) | 1,187,700,000 | 1.43× | 0.164 | 102% | 63.7 MB |
| C (anchor) | 831,240,000 | 1.00× | 0.198 | 100% | 2.8 MB |
| C++ | 828,430,000 | 1.00× | 0.199 | 100% | 4.5 MB |
| Rust | 762,480,000 | 0.92× | 0.216 | 100% | 2.8 MB |
| **Spec** | **712,350,000** | **0.86×** | **0.231** | **100%** | **3.1 MB** |
| Go | 707,250,000 | 0.85× | 0.233 | 100% | 2.8 MB |
| Java (C2 JIT) | 540,810,000 | 0.65× | 0.366 | 106% | 47.0 MB |
| Kotlin (JVM) | 534,270,000 | 0.64× | 0.372 | 107% | 48.2 MB |
| Ruby 3.3 (no YJIT) | 20,437,000 | 0.02× | 0.235 | 99% | 19.9 MB |
| Python 3.14 | 20,417,000 | 0.02× | 0.211 | 100% | 11.1 MB |

---

## 5. Cross-Thread MPSC Channels — `channel_pipe`

4 producer threads push 3,000,000 integer messages (100,000 for Node/Python/Ruby) into a thread-safe queue/channel (`>>Int<<` in Spec, `chan` in Go, `mpsc` in Rust, `ArrayBlockingQueue` on JVM, mutex/cond ring queue in C/C++) consumed by 1 reader thread.

| Language | Rate (msgs/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 22,123,000 | 4.63× | 0.137 | 217% | 3.0 MB |
| Kotlin (JVM) | 12,689,000 | 2.65× | 0.288 | 181% | 100.0 MB |
| Java (C2 JIT) | 12,571,000 | 2.63× | 0.287 | 177% | 99.0 MB |
| Rust | 12,137,000 | 2.54× | 0.248 | 479% | 3.0 MB |
| **Spec (`>>Int<<`)** | **10,453,000** | **2.19×** | **0.287** | **402%** | **3.1 MB** |
| Ruby 3.3 (GVL) | 10,145,000 | 2.12× | 0.043 | 93% | 20.6 MB |
| C (anchor) | 4,781,200 | 1.00× | 0.628 | 335% | 2.8 MB |
| C++ | 4,462,900 | 0.93× | 0.674 | 328% | 4.5 MB |
| Python 3.14 | 1,822,600 | 0.38× | 0.067 | 100% | 12.1 MB |
| Node.js (v24) | 1,177,700 | 0.25× | 0.117 | 182% | 130.2 MB |

---

## 6. In-Place Array Quicksort — `sort_array`

Sorts 4,000,000 deterministic xorshift32 integers (200,000 for Python/Ruby) in place using median-of-three Quicksort + insertion sort with a comparator closure/function.

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 18,373,000 | 1.36× | 0.234 | 100% | 35.0 MB |
| Rust | 18,183,000 | 1.35× | 0.235 | 100% | 33.0 MB |
| **Spec** | **17,467,000** | **1.29×** | **0.249** | **100%** | **34.9 MB** |
| Java (C2 JIT) | 16,756,000 | 1.24× | 0.295 | 118% | 80.0 MB |
| Kotlin (JVM) | 14,579,000 | 1.08× | 0.352 | 123% | 132.1 MB |
| C (anchor) | 13,511,000 | 1.00× | 0.309 | 100% | 32.7 MB |
| Go | 12,565,000 | 0.93× | 0.333 | 100% | 33.1 MB |
| Node.js (v24) | 12,523,000 | 0.93× | 0.364 | 104% | 95.2 MB |
| Python 3.14 | 1,259,500 | 0.09× | 0.220 | 100% | 19.0 MB |
| Ruby 3.3 (no YJIT) | 916,390 | 0.07× | 0.267 | 99% | 21.8 MB |

---

## 7. N-Body Simulation — `nbody`

Classic 5-body solar-system gravitational integration for 10,000,000 steps (200,000 for Python/Ruby), exercising mutable object field loads/stores and `sqrt`.

| Language | Rate (steps/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 38,684,000 | 1.44× | 0.260 | 100% | 3.0 MB |
| C++ | 26,997,000 | 1.01× | 0.372 | 100% | 4.4 MB |
| C (anchor) | 26,782,000 | 1.00× | 0.374 | 100% | 2.8 MB |
| Kotlin (JVM) | 26,313,000 | 0.98× | 0.429 | 109% | 48.1 MB |
| Java (C2 JIT) | 26,246,000 | 0.98× | 0.425 | 107% | 47.3 MB |
| **Spec** | **26,110,000** | **0.97×** | **0.384** | **100%** | **2.8 MB** |
| Node.js (v24) | 24,037,000 | 0.90× | 0.443 | 101% | 63.1 MB |
| Go | 19,103,000 | 0.71× | 0.525 | 101% | 2.9 MB |
| Python 3.14 | 466,780 | 0.02× | 0.439 | 100% | 11.1 MB |
| Ruby 3.3 (no YJIT) | 264,200 | 0.01× | 0.793 | 99% | 20.1 MB |

---

## 8. Functional Closure Pipeline — `closure_pipe`

Runs a 3-stage `filter` -> `map` -> `reduce` pipeline with capturing closures over 20,000,000 integers (200,000 for Python/Ruby).

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 217,050,000 | 1.56× | 0.177 | 99% | 383.6 MB |
| Rust | 209,830,000 | 1.51× | 0.169 | 99% | 381.8 MB |
| Go | 194,250,000 | 1.40× | 0.179 | 101% | 426.7 MB |
| C (anchor) | 138,720,000 | 1.00× | 0.220 | 100% | 381.1 MB |
| Java (C2 JIT) | 124,570,000 | 0.90× | 0.297 | 118% | 598.9 MB |
| **Spec** | **119,050,000** | **0.86×** | **0.306** | **100%** | **401.1 MB** |
| Kotlin (JVM) | 115,960,000 | 0.84× | 0.312 | 121% | 634.4 MB |
| Node.js (v24) | 49,784,000 | 0.36× | 0.537 | 104% | 778.8 MB |
| Ruby 3.3 (no YJIT) | 12,376,000 | 0.09× | 0.067 | 96% | 23.5 MB |
| Python 3.14 | 8,919,400 | 0.06× | 0.084 | 99% | 26.0 MB |

---

## 9. Compile Times

Wall time and peak RSS for building each standalone benchmark binary in release mode (`bin/spec -O 2 --lto` vs reference compilers), measured in Phase 1 before benchmark execution begins.

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` | `poly_dispatch` | `channel_pipe` | `sort_array` | `nbody` | `closure_pipe` |
|---|---|---|---|---|---|---|---|---|---|
| Go | `go build` | 0.03s / 20 MB | 0.03s / 20 MB | 0.03s / 20 MB | 0.03s / 20 MB | 0.03s / 20 MB | 0.03s / 19 MB | 0.07s / 20 MB | 0.04s / 20 MB |
| C | `gcc -O2` | 0.05s / 32 MB | 0.11s / 38 MB | 0.05s / 33 MB | 0.04s / 32 MB | 0.04s / 31 MB | 0.05s / 31 MB | 0.05s / 37 MB | 0.04s / 32 MB |
| C++ | `g++ -O2` | 0.18s / 73 MB | 0.40s / 105 MB | 0.27s / 93 MB | 0.20s / 87 MB | 0.19s / 78 MB | 0.14s / 62 MB | 0.14s / 66 MB | 0.15s / 64 MB |
| Java | `javac` | 0.27s / 106 MB | 0.26s / 106 MB | 0.27s / 113 MB | 0.26s / 104 MB | 0.26s / 112 MB | 0.26s / 106 MB | 0.25s / 106 MB | 0.26s / 110 MB |
| Rust | `rustc -O` | 0.34s / 179 MB | 0.37s / 177 MB | 0.31s / 180 MB | 0.19s / 171 MB | 0.34s / 192 MB | 0.20s / 171 MB | 0.21s / 175 MB | 0.21s / 173 MB |
| Kotlin | `kotlinc` | 1.24s / 418 MB | 1.28s / 419 MB | 1.21s / 446 MB | 1.18s / 413 MB | 1.18s / 436 MB | 1.29s / 430 MB | 1.37s / 448 MB | 1.25s / 454 MB |
| **Spec** | `bin/spec -O 2 --lto` | **3.04s / 160 MB** | **2.99s / 161 MB** | **2.46s / 154 MB** | **2.43s / 152 MB** | **3.01s / 160 MB** | **2.38s / 150 MB** | **2.25s / 153 MB** | **2.31s / 150 MB** |

---

## 10. Native Dev Backend (`specnative`)

In addition to the release LLVM backend (`specllvm -O 2 --lto` benchmarked above), Spec includes a pure-Spec Linux x86-64 native backend (`--backend specnative`) that emits dynamic ELF64 executables directly without LLVM or `clang`.

- **Warm compile times (standalone benchmarks):** **`0.37s–0.50s`** at `-O 0`, **`~0.70s`** at `-O 1` (with per-class `.specnc` machine-code caching and `.specir` inline/noReturn sidecars).
- **Runtime performance (`specnative -O 1`, default cached build vs. `specllvm -O 0` and `-O 2`):**

| Workload | `specllvm -O 0` | `specnative -O 1` | `specllvm -O 2` | `sn1` vs. `O0` | `sn1` vs. `O2` |
|---|---:|---:|---:|---:|---:|
| `mc_pi` (1T, 1B) | 5.25s | **4.51s** | 2.40s | **1.16× faster** | 1.88× |
| `mc_pi` (8T, 1B) | 0.83s | **0.74s** | 0.39s | **1.12× faster** | 1.90× |
| `binary_trees` (1T, 18) | 2.22s | **1.60s–1.74s** | 0.87s | **1.28–1.39× faster** | 1.84–2.00× |
| `binary_trees` (8T, 18) | 0.63s | **0.51s–0.54s** | 0.40s | **1.17–1.24× faster** | 1.28–1.35× |
| `word_freq` | 0.63s | **0.23s** | 0.12s | **2.74× faster** | 1.92× |
| `poly_dispatch` | 1.75s | **0.51s** | 0.24s | **3.43× faster** | 2.13× |
| `channel_pipe` | 0.08s | **0.10s** | 0.08s | ~parity | 1.25× |
| `sort_array` (2M) | 0.81s | **0.35s** | 0.27s | **2.31× faster** | 1.30× |
| `nbody` (10M) | 4.04s | **1.01s** | 0.37s | **4.00× faster** | 2.73× |
| `closure_pipe` | 0.12s | **0.04s** | 0.03s | **3.00× faster** | 1.33× |

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI Max+ 392, Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK 25, `kotlinc`, Node.js v24.19.0, CPython 3.14.8, CRuby 3.3.8 (without YJIT), Spec (`-O 2 --lto`).
- **Build-all then globally striped execution:** Phase 1 compiles every requested suite upfront in one pass; Phase 2 then runs 3 global interleaved rounds (`Round 1`: all 8 suites × all 10 languages, `Round 2`: all 8 suites × all 10 languages, `Round 3`: all 8 suites × all 10 languages), spreading thermal/turbo-boost drift evenly across both suites and languages.
- **Measurement:** Every run is measured in an isolated child process by [`support/benchmarks/Measure.spec`](support/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**. Spec's `-O 2 --lto` compile times in Section 9 reflect the parallelized Spec IR optimizer (all 8 Spec runtime benchmarks were re-verified at parity).
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; reported throughput reflects the measured round only.
- **Reproduce locally:** Run `./support/run_benchmarks.sh` (or `SUITE=<name> ./support/run_benchmarks.sh` for a single suite) to regenerate all results under `/tmp/spec-bench/`.
