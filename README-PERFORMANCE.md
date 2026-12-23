# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Node.js, Python, and Ruby** across **8 distinct workloads**: numeric compute, object allocation & recursion, string/hash-map processing, polymorphic virtual dispatch, cross-thread MPSC channels, in-place array sorting, N-body simulation, and functional closure pipelines.

All benchmark sources and the measurement harness live in [`support/benchmarks/`](support/benchmarks/) and can be re-run with [`support/run_benchmarks.sh`](support/run_benchmarks.sh). All benchmarks are **compiled upfront in a single build phase**, then executed in **3 globally striped rounds** (Round 1 across all 8 suites and all 10 languages, then Round 2, then Round 3) so thermal or turbo-boost variation affects every suite and language equally, and every compiled workload is sized to run for at least ~200 ms to minimize timing jitter.

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | Highlights |
|---|---|---|---|---|---|
| **`sort_array`** | Quicksort + comparator (4M ints) | **17.24M items/s** (`0.250s`) | **34.0 MB** | **1.25× C** | **#3 overall** (behind Rust `18.40M`, C++ `18.36M`); ahead of Java, Kotlin, C, Go, Node |
| **`channel_pipe`** | MPSC `>>Int<<` channels (3M msgs) | **4.95M msgs/s** (`0.609s`) | **70.0 MB** | **1.08× C** | **Faster than C (`4.59M`) and C++ (`4.25M`)**; **4.0× Node** |
| **`mc_pi`** (1T) | Tight numeric loop (1B pts) | **417.9M pts/s** (`2.394s`) | **2.6 MB** | **1.00× C** | Parity with C (`417.9M`), C++, Rust, Go, Java, Kotlin; **1.76× Node** |
| **`nbody`** | Mutable fields + FP math (10M steps) | **26.18M steps/s** (`0.383s`) | **2.6 MB** | **0.98× C** | Parity with C (`26.81M`), C++ (`26.90M`), Java (`26.36M`), Kotlin (`26.20M`); ahead of Node, Go |
| **`mc_pi`** (8T) | Parallel compute (1B pts) | **2.89B pts/s** (`0.346s`) | **3.0 MB** | **0.96× C** | Parity with C++ (`2.92B`), Rust (`2.96B`), Go (`2.99B`), C (`3.01B`); **1.83× Node**; ~16× less RAM than JVM |
| **`word_freq`** | Strings & hash maps (4M lines) | **8.23M lines/s** (`0.487s`) | **3.0 MB** | **0.93× C** | **Ahead of Go (`7.98M`) and Rust (`7.91M`)**; **2.04× Node**; ~118× less RAM than JVM |
| **`binary_trees`** (8T) | Parallel allocation (depth 18) | **189.3M nodes/s** (`0.375s`) | **177.4 MB** | **0.83× C** | Right behind Rust (`194.7M`); ahead of Node (`148.3M`); ~4.7× less RAM than JVM |
| **`closure_pipe`** | Capturing closures + HOFs (20M ints) | **115.6M items/s** (`0.312s`) | **391.9 MB** | **0.82× C** | Parity with Kotlin (`117.7M`); **2.34× faster than Node (`49.4M`)** |
| **`binary_trees`** (1T) | Allocation & recursion (depth 18) | **69.2M nodes/s** (`1.004s`) | **66.6 MB** | **0.75× C** | **1.12× faster than Rust (`61.8M`)**; ~11× less RAM than JVM |
| **`poly_dispatch`** | Virtual/vtable dispatch (163.8M calls) | **415.8M calls/s** (`0.395s`) | **2.8 MB** | **0.50× C** | 2.8 MB footprint (~17× less RAM than JVM) |

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 1,000,000,000 random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 418,240,000 | 1.00× | 4.242 | 101% | 46.5 MB |
| C++ | 418,110,000 | 1.00× | 2.393 | 100% | 4.5 MB |
| Java (C2 JIT) | 418,060,000 | 1.00× | 4.233 | 100% | 45.6 MB |
| Go | 417,960,000 | 1.00× | 2.395 | 100% | 2.5 MB |
| C (anchor) | 417,930,000 | 1.00× | 2.394 | 100% | 2.6 MB |
| Rust | 417,900,000 | 1.00× | 2.394 | 100% | 2.6 MB |
| **Spec** | **417,890,000** | **1.00×** | **2.394** | **100%** | **2.6 MB** |
| Node.js (v24) | 237,590,000 | 0.57× | 4.322 | 100% | 58.6 MB |
| Ruby 3.3 (no YJIT) | 5,647,700 | 0.014× | 3.602 | 99% | 19.2 MB |
| Python 3.14 (JIT) | 3,744,300 | 0.009× | 5.353 | 100% | 10.5 MB |
| Python 3.14 | 3,662,500 | 0.009× | 5.471 | 100% | 10.2 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C (anchor) | 3,014,100,000 | 1.00× | 0.332 | 750% | 2.6 MB |
| Kotlin (JVM) | 3,003,000,000 | 1.00× | 0.660 | 716% | 46.7 MB |
| Go | 2,991,900,000 | 0.99× | 0.336 | 741% | 2.5 MB |
| Java (C2 JIT) | 2,985,100,000 | 0.99× | 0.664 | 720% | 46.4 MB |
| Rust | 2,964,500,000 | 0.98× | 0.338 | 739% | 2.6 MB |
| C++ | 2,919,900,000 | 0.97× | 0.344 | 727% | 4.5 MB |
| **Spec** | **2,890,200,000** | **0.96×** | **0.346** | **725%** | **3.0 MB** |
| Node.js (v24) | 1,578,600,000 | 0.52× | 0.663 | 738% | 151.7 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby).

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 262,820,000 | 2.85× | 0.350 | 144% | 752.7 MB |
| Java (C2 JIT) | 254,020,000 | 2.75× | 0.363 | 135% | 759.7 MB |
| Node.js (v24) | 145,670,000 | 1.58× | 0.526 | 118% | 223.8 MB |
| C (anchor) | 92,273,000 | 1.00× | 0.744 | 100% | 33.5 MB |
| Go | 90,037,000 | 0.98× | 0.772 | 276% | 36.3 MB |
| C++ | 78,371,000 | 0.85× | 0.881 | 100% | 36.1 MB |
| **Spec** | **69,162,000** | **0.75×** | **1.004** | **100%** | **66.6 MB** |
| Rust | 61,778,000 | 0.67× | 1.113 | 100% | 34.1 MB |
| Python 3.14 | 11,472,000 | 0.12× | 0.290 | 100% | 12.8 MB |
| Ruby 3.3 (no YJIT) | 8,989,000 | 0.10× | 0.395 | 99% | 22.6 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 719,290,000 | 3.16× | 0.198 | 458% | 834.9 MB |
| Java (C2 JIT) | 594,190,000 | 2.61× | 0.212 | 492% | 834.7 MB |
| Go | 251,820,000 | 1.11× | 0.284 | 945% | 100.8 MB |
| C++ | 228,290,000 | 1.00× | 0.311 | 675% | 162.5 MB |
| C (anchor) | 227,600,000 | 1.00× | 0.303 | 656% | 160.5 MB |
| Rust | 194,690,000 | 0.86× | 0.361 | 646% | 145.1 MB |
| **Spec** | **189,290,000** | **0.83×** | **0.375** | **651%** | **177.4 MB** |
| Node.js (v24) | 148,290,000 | 0.65× | 0.549 | 655% | 612.7 MB |

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 4,000,000 structured `service:level:code` log lines across 3,072 unique hash-map keys (200,000 lines for Python/Ruby).

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 9,796,200 | 1.10× | 0.410 | 100% | 4.3 MB |
| C (anchor) | 8,880,700 | 1.00× | 0.451 | 100% | 2.4 MB |
| Java (C2 JIT) | 8,583,700 | 0.97× | 0.556 | 140% | 353.4 MB |
| Kotlin (JVM) | 8,403,400 | 0.95× | 0.579 | 139% | 454.9 MB |
| **Spec** | **8,230,500** | **0.93×** | **0.487** | **100%** | **3.0 MB** |
| Go | 7,978,600 | 0.90× | 0.512 | 109% | 7.3 MB |
| Rust | 7,907,000 | 0.89× | 0.507 | 100% | 2.6 MB |
| Node.js (v24) | 4,036,800 | 0.45× | 1.032 | 101% | 64.1 MB |
| Ruby 3.3 (no YJIT) | 1,258,300 | 0.14× | 0.198 | 97% | 19.4 MB |
| Python 3.14 | 1,215,600 | 0.14× | 0.175 | 98% | 10.7 MB |

---

## 4. Polymorphic Virtual Dispatch — `poly_dispatch`

Iterates 20,000 rounds (500 for Python/Ruby) over 4,096 heterogeneous `Shape` subclasses (`Circle`, `Rect`, `Triangle`, `Ellipse`), invoking virtual `area()` and `perimeter()` methods (`163.84M` total calls).

| Language | Rate (calls/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Node.js (v24) | 1,181,800,000 | 1.43× | 0.166 | 103% | 62.3 MB |
| C (anchor) | 828,130,000 | 1.00× | 0.199 | 99% | 2.4 MB |
| C++ | 826,160,000 | 1.00× | 0.200 | 100% | 4.4 MB |
| Rust | 763,340,000 | 0.92× | 0.215 | 100% | 2.6 MB |
| Go | 712,120,000 | 0.86× | 0.232 | 100% | 2.8 MB |
| Java (C2 JIT) | 541,650,000 | 0.65× | 0.365 | 106% | 45.7 MB |
| Kotlin (JVM) | 534,120,000 | 0.64× | 0.374 | 107% | 46.3 MB |
| **Spec** | **415,840,000** | **0.50×** | **0.395** | **100%** | **2.8 MB** |
| Ruby 3.3 (no YJIT) | 20,595,000 | 0.02× | 0.236 | 98% | 19.1 MB |
| Python 3.14 | 19,782,000 | 0.02× | 0.218 | 100% | 10.7 MB |

---

## 5. Cross-Thread MPSC Channels — `channel_pipe`

4 producer threads push 3,000,000 integer messages (100,000 for Node/Python/Ruby) into a thread-safe queue/channel (`>>Int<<` in Spec, `chan` in Go, `mpsc` in Rust, `ArrayBlockingQueue` on JVM, mutex/cond ring queue in C/C++) consumed by 1 reader thread.

| Language | Rate (msgs/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 20,496,000 | 4.47× | 0.153 | 207% | 2.6 MB |
| Java (C2 JIT) | 13,836,000 | 3.01× | 0.264 | 184% | 97.2 MB |
| Kotlin (JVM) | 13,489,000 | 2.94× | 0.273 | 184% | 98.5 MB |
| Rust | 12,226,000 | 2.66× | 0.246 | 481% | 2.6 MB |
| Ruby 3.3 (GVL) | 9,857,300 | 2.15× | 0.042 | 93% | 19.8 MB |
| **Spec (`>>Int<<`)** | **4,950,500** | **1.08×** | **0.609** | **367%** | **70.0 MB** |
| C (anchor) | 4,590,000 | 1.00× | 0.654 | 329% | 2.4 MB |
| C++ | 4,248,900 | 0.93× | 0.707 | 327% | 4.3 MB |
| Python 3.14 | 1,765,300 | 0.38× | 0.069 | 97% | 11.1 MB |
| Node.js (v24) | 1,223,900 | 0.27× | 0.112 | 189% | 128.1 MB |

---

## 6. In-Place Array Quicksort — `sort_array`

Sorts 4,000,000 deterministic xorshift32 integers (200,000 for Python/Ruby) in place using median-of-three Quicksort + insertion sort with a comparator closure/function.

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 18,404,000 | 1.34× | 0.230 | 100% | 32.4 MB |
| C++ | 18,356,000 | 1.33× | 0.235 | 100% | 34.2 MB |
| **Spec** | **17,241,000** | **1.25×** | **0.250** | **100%** | **34.0 MB** |
| Java (C2 JIT) | 16,849,000 | 1.22× | 0.290 | 118% | 78.1 MB |
| C (anchor) | 13,768,000 | 1.00× | 0.305 | 100% | 32.0 MB |
| Kotlin (JVM) | 13,686,000 | 0.99× | 0.371 | 123% | 170.1 MB |
| Node.js (v24) | 12,571,000 | 0.91× | 0.361 | 104% | 91.9 MB |
| Go | 12,428,000 | 0.90× | 0.338 | 101% | 32.5 MB |
| Python 3.14 | 1,282,500 | 0.09× | 0.216 | 100% | 18.0 MB |
| Ruby 3.3 (no YJIT) | 914,710 | 0.07× | 0.273 | 99% | 20.6 MB |

---

## 7. N-Body Simulation — `nbody`

Classic 5-body solar-system gravitational integration for 10,000,000 steps (200,000 for Python/Ruby), exercising mutable object field loads/stores and `sqrt`.

| Language | Rate (steps/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 38,826,000 | 1.45× | 0.258 | 100% | 2.5 MB |
| C++ | 26,901,000 | 1.00× | 0.373 | 100% | 4.3 MB |
| C (anchor) | 26,806,000 | 1.00× | 0.374 | 100% | 2.4 MB |
| Java (C2 JIT) | 26,357,000 | 0.98× | 0.421 | 106% | 45.9 MB |
| Kotlin (JVM) | 26,202,000 | 0.98× | 0.427 | 108% | 46.3 MB |
| **Spec** | **26,178,000** | **0.98×** | **0.383** | **100%** | **2.6 MB** |
| Node.js (v24) | 23,941,000 | 0.89× | 0.444 | 100% | 60.7 MB |
| Go | 19,068,000 | 0.71× | 0.527 | 100% | 2.4 MB |
| Python 3.14 | 460,940 | 0.02× | 0.447 | 99% | 10.3 MB |
| Ruby 3.3 (no YJIT) | 257,760 | 0.01× | 0.814 | 99% | 19.2 MB |

---

## 8. Functional Closure Pipeline — `closure_pipe`

Runs a 3-stage `filter` -> `map` -> `reduce` pipeline with capturing closures over 20,000,000 integers (200,000 for Python/Ruby).

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 220,770,000 | 1.57× | 0.173 | 100% | 374.6 MB |
| Rust | 212,260,000 | 1.51× | 0.170 | 99% | 372.7 MB |
| Go | 192,410,000 | 1.37× | 0.206 | 91% | 416.6 MB |
| C (anchor) | 140,600,000 | 1.00× | 0.219 | 100% | 371.9 MB |
| Java (C2 JIT) | 124,910,000 | 0.89× | 0.299 | 119% | 584.6 MB |
| Kotlin (JVM) | 117,710,000 | 0.84× | 0.311 | 120% | 619.1 MB |
| **Spec** | **115,610,000** | **0.82×** | **0.312** | **100%** | **391.9 MB** |
| Node.js (v24) | 49,424,000 | 0.35× | 0.543 | 103% | 759.8 MB |
| Ruby 3.3 (no YJIT) | 12,412,000 | 0.09× | 0.066 | 95% | 22.6 MB |
| Python 3.14 | 8,982,500 | 0.06× | 0.084 | 100% | 24.8 MB |

---

## 9. Compile Times

Wall time and peak RSS for building each standalone benchmark binary in release mode (`bin/spec -O 2 --lto` vs reference compilers), measured in Phase 1 before benchmark execution begins.

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` | `poly_dispatch` | `channel_pipe` | `sort_array` | `nbody` | `closure_pipe` |
|---|---|---|---|---|---|---|---|---|---|
| Go | `go build` | 0.14s / 19 MB | 0.04s / 19 MB | 0.04s / 20 MB | 0.03s / 19 MB | 0.04s / 19 MB | 0.04s / 19 MB | 0.04s / 20 MB | 0.04s / 20 MB |
| C | `gcc -O2` | 0.10s / 29 MB | 0.12s / 37 MB | 0.06s / 32 MB | 0.05s / 31 MB | 0.05s / 30 MB | 0.05s / 31 MB | 0.08s / 36 MB | 0.07s / 31 MB |
| C++ | `g++ -O2` | 0.26s / 70 MB | 0.42s / 102 MB | 0.27s / 90 MB | 0.20s / 85 MB | 0.19s / 75 MB | 0.14s / 61 MB | 0.15s / 64 MB | 0.15s / 63 MB |
| Java | `javac` | 0.28s / 104 MB | 0.27s / 106 MB | 0.27s / 109 MB | 0.27s / 100 MB | 0.26s / 108 MB | 0.26s / 110 MB | 0.26s / 103 MB | 0.26s / 108 MB |
| Rust | `rustc -O` | 0.70s / 165 MB | 0.37s / 167 MB | 0.35s / 173 MB | 0.21s / 166 MB | 0.35s / 186 MB | 0.20s / 168 MB | 0.20s / 170 MB | 0.21s / 167 MB |
| Kotlin | `kotlinc` | 1.36s / 421 MB | 1.32s / 415 MB | 1.24s / 423 MB | 1.20s / 407 MB | 1.15s / 421 MB | 1.26s / 412 MB | 1.39s / 434 MB | 1.22s / 429 MB |
| **Spec** | `bin/spec -O 2 --lto` | **3.64s / 160 MB** | **3.61s / 163 MB** | **3.20s / 155 MB** | **3.13s / 149 MB** | **3.54s / 166 MB** | **3.18s / 149 MB** | **3.21s / 148 MB** | **3.18s / 147 MB** |

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI Max+ 392, Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK 25, `kotlinc`, Node.js v24.19.0, CPython 3.14.8, CRuby 3.3.8 (without YJIT), Spec (`-O 2 --lto`).
- **Build-all then globally striped execution:** Phase 1 compiles every requested suite upfront in one pass; Phase 2 then runs 3 global interleaved rounds (`Round 1`: all 8 suites × all 10 languages, `Round 2`: all 8 suites × all 10 languages, `Round 3`: all 8 suites × all 10 languages), spreading thermal/turbo-boost drift evenly across both suites and languages.
- **Measurement:** Every run is measured in an isolated child process by [`support/benchmarks/Measure.spec`](support/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**.
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; reported throughput reflects the measured round only.
- **Reproduce locally:** Run `./support/run_benchmarks.sh` (or `SUITE=<name> ./support/run_benchmarks.sh` for a single suite) to regenerate all results under `/tmp/spec-bench/`.
