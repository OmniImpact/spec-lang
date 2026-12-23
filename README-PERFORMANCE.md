# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Node.js, Python, and Ruby** across **8 distinct workloads**: numeric compute, object allocation & recursion, string/hash-map processing, polymorphic virtual dispatch, cross-thread MPSC channels, in-place array sorting, N-body simulation, and functional closure pipelines.

All benchmark sources and the measurement harness live in [`support/benchmarks/`](support/benchmarks/) and can be re-run with [`support/run_benchmarks.sh`](support/run_benchmarks.sh). All benchmarks are **compiled upfront in a single build phase**, then executed in **3 globally striped rounds** (Round 1 across all 8 suites and all 10 languages, then Round 2, then Round 3) so thermal or turbo-boost variation affects every suite and language equally, and every compiled workload is sized to run for at least ~200 ms to minimize timing jitter.

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | Highlights |
|---|---|---|---|---|---|
| **`sort_array`** | Quicksort + comparator (4M ints) | **17.70M items/s** (`0.245s`) | **34.1 MB** | **1.35× C** | **#3 overall** (behind C++ `18.62M`, Rust `18.30M`); ahead of Java, Kotlin, C, Go, Node |
| **`channel_pipe`** | MPSC `>>Int<<` channels (3M msgs) | **3.22M msgs/s** (`0.931s`) | **3.0 MB** | **0.74× C** | Bounded 4,096-slot ring buffer (`3.0 MB` RSS, ~32× less RAM than JVM); **2.69× Node** |
| **`mc_pi`** (1T) | Tight numeric loop (1B pts) | **418.1M pts/s** (`2.393s`) | **2.6 MB** | **1.00× C** | Parity with C (`418.2M`), C++, Rust, Go, Java, Kotlin; **1.76× Node** |
| **`mc_pi`** (8T) | Parallel compute (1B pts) | **3.15B pts/s** (`0.317s`) | **3.0 MB** | **0.97× C** | Parity with Go (`3.21B`), Rust (`3.21B`), C++ (`3.22B`), C (`3.24B`); **1.86× Node**; ~15× less RAM than JVM |
| **`nbody`** | Mutable fields + FP math (10M steps) | **26.25M steps/s** (`0.381s`) | **2.5 MB** | **0.97× C** | Parity with C (`26.95M`), C++ (`27.14M`), Java (`26.33M`), Kotlin (`26.30M`); ahead of Node, Go |
| **`word_freq`** | Strings & hash maps (4M lines) | **8.53M lines/s** (`0.469s`) | **3.0 MB** | **0.96× C** | **Ahead of Go (`7.97M`) and Rust (`7.91M`)**; **2.08× Node**; ~118× less RAM than JVM |
| **`poly_dispatch`** | Virtual/vtable dispatch (163.8M calls) | **712.4M calls/s** (`0.231s`) | **2.9 MB** | **0.86× C** | **Parity with Go (`714.1M`)**; **1.30× faster than Java (`547.9M`) and Kotlin (`538.7M`)**; ~16× less RAM than JVM |
| **`closure_pipe`** | Capturing closures + HOFs (20M ints) | **121.2M items/s** (`0.291s`) | **391.8 MB** | **0.83× C** | Parity with Kotlin (`123.7M`); **2.38× faster than Node (`51.0M`)** |
| **`binary_trees`** (8T) | Parallel allocation (depth 18) | **201.0M nodes/s** (`0.352s`) | **177.9 MB** | **0.79× C** | Right behind Rust (`207.8M`); ahead of Node (`159.3M`); ~4.7× less RAM than JVM |
| **`binary_trees`** (1T) | Allocation & recursion (depth 18) | **68.3M nodes/s** (`1.015s`) | **66.6 MB** | **0.74× C** | **1.09× faster than Rust (`62.7M`)**; ~12× less RAM than JVM |

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 1,000,000,000 random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 418,590,000 | 1.00× | 4.230 | 101% | 45.9 MB |
| Java (C2 JIT) | 418,410,000 | 1.00× | 4.225 | 100% | 46.1 MB |
| C (anchor) | 418,230,000 | 1.00× | 2.392 | 100% | 2.6 MB |
| C++ | 418,140,000 | 1.00× | 2.393 | 100% | 4.3 MB |
| Go | 418,080,000 | 1.00× | 2.396 | 100% | 2.7 MB |
| **Spec** | **418,060,000** | **1.00×** | **2.393** | **100%** | **2.6 MB** |
| Rust | 417,920,000 | 1.00× | 2.394 | 100% | 2.4 MB |
| Node.js (v24) | 237,530,000 | 0.57× | 4.326 | 100% | 58.8 MB |
| Ruby 3.3 (no YJIT) | 5,645,500 | 0.014× | 3.576 | 100% | 18.9 MB |
| Python 3.14 | 3,660,200 | 0.009× | 5.474 | 100% | 10.0 MB |
| Python 3.14 (JIT) | 3,638,900 | 0.009× | 5.508 | 100% | 10.0 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C (anchor) | 3,238,600,000 | 1.00× | 0.309 | 783% | 2.3 MB |
| Java (C2 JIT) | 3,225,800,000 | 1.00× | 0.613 | 749% | 46.4 MB |
| C++ | 3,222,400,000 | 0.99× | 0.311 | 779% | 4.3 MB |
| Kotlin (JVM) | 3,215,400,000 | 0.99× | 0.619 | 745% | 46.8 MB |
| Rust | 3,214,300,000 | 0.99× | 0.312 | 779% | 2.6 MB |
| Go | 3,212,100,000 | 0.99× | 0.313 | 776% | 2.6 MB |
| **Spec** | **3,154,600,000** | **0.97×** | **0.317** | **770%** | **3.0 MB** |
| Node.js (v24) | 1,698,500,000 | 0.52× | 0.616 | 760% | 151.6 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby).

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 271,160,000 | 2.92× | 0.330 | 152% | 755.1 MB |
| Java (C2 JIT) | 256,890,000 | 2.77× | 0.346 | 143% | 804.3 MB |
| Node.js (v24) | 145,410,000 | 1.57× | 0.526 | 119% | 224.5 MB |
| Go | 95,720,000 | 1.03× | 0.717 | 276% | 35.9 MB |
| C (anchor) | 92,772,000 | 1.00× | 0.740 | 100% | 33.5 MB |
| C++ | 78,137,000 | 0.84× | 0.882 | 100% | 36.0 MB |
| **Spec** | **68,332,000** | **0.74×** | **1.015** | **100%** | **66.6 MB** |
| Rust | 62,721,000 | 0.68× | 1.096 | 100% | 34.1 MB |
| Python 3.14 | 11,378,000 | 0.12× | 0.293 | 100% | 12.9 MB |
| Ruby 3.3 (no YJIT) | 9,174,100 | 0.10× | 0.386 | 99% | 22.5 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 794,560,000 | 3.14× | 0.175 | 481% | 846.2 MB |
| Java (C2 JIT) | 704,460,000 | 2.78× | 0.179 | 513% | 837.0 MB |
| Go | 267,750,000 | 1.06× | 0.266 | 955% | 148.4 MB |
| C (anchor) | 253,180,000 | 1.00× | 0.273 | 686% | 160.7 MB |
| C++ | 235,500,000 | 0.93× | 0.309 | 669% | 162.6 MB |
| Rust | 207,810,000 | 0.82× | 0.349 | 646% | 144.9 MB |
| **Spec** | **200,980,000** | **0.79×** | **0.352** | **673%** | **177.9 MB** |
| Node.js (v24) | 159,270,000 | 0.63× | 0.507 | 660% | 658.3 MB |

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 4,000,000 structured `service:level:code` log lines across 3,072 unique hash-map keys (200,000 lines for Python/Ruby).

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 9,106,200 | 1.03× | 0.441 | 100% | 4.3 MB |
| C (anchor) | 8,877,100 | 1.00× | 0.452 | 100% | 2.6 MB |
| Java (C2 JIT) | 8,849,600 | 1.00× | 0.532 | 139% | 353.5 MB |
| Kotlin (JVM) | 8,771,900 | 0.99× | 0.548 | 139% | 454.8 MB |
| **Spec** | **8,528,800** | **0.96×** | **0.469** | **100%** | **3.0 MB** |
| Go | 7,969,100 | 0.90× | 0.518 | 102% | 7.7 MB |
| Rust | 7,907,900 | 0.89× | 0.507 | 100% | 2.7 MB |
| Node.js (v24) | 4,101,100 | 0.46× | 1.020 | 100% | 64.1 MB |
| Ruby 3.3 (no YJIT) | 1,259,100 | 0.14× | 0.194 | 98% | 19.6 MB |
| Python 3.14 | 1,168,700 | 0.13× | 0.183 | 99% | 10.5 MB |

---

## 4. Polymorphic Virtual Dispatch — `poly_dispatch`

Iterates 20,000 rounds (500 for Python/Ruby) over 4,096 heterogeneous `Shape` subclasses (`Circle`, `Rect`, `Triangle`, `Ellipse`), invoking virtual `area()` and `perimeter()` methods (`163.84M` total calls).

| Language | Rate (calls/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Node.js (v24) | 1,218,000,000 | 1.47× | 0.168 | 101% | 62.0 MB |
| C++ | 834,590,000 | 1.00× | 0.198 | 100% | 4.3 MB |
| C (anchor) | 830,480,000 | 1.00× | 0.198 | 100% | 2.4 MB |
| Rust | 770,920,000 | 0.93× | 0.214 | 100% | 2.7 MB |
| Go | 714,080,000 | 0.86× | 0.233 | 100% | 2.5 MB |
| **Spec** | **712,350,000** | **0.86×** | **0.231** | **100%** | **2.9 MB** |
| Java (C2 JIT) | 547,910,000 | 0.66× | 0.360 | 106% | 45.6 MB |
| Kotlin (JVM) | 538,660,000 | 0.65× | 0.366 | 108% | 46.3 MB |
| Ruby 3.3 (no YJIT) | 20,684,000 | 0.02× | 0.235 | 98% | 19.3 MB |
| Python 3.14 | 20,525,000 | 0.02× | 0.211 | 100% | 10.5 MB |

---

## 5. Cross-Thread MPSC Channels — `channel_pipe`

4 producer threads push 3,000,000 integer messages (100,000 for Node/Python/Ruby) into a thread-safe queue/channel (`>>Int<<` in Spec, `chan` in Go, `mpsc` in Rust, `ArrayBlockingQueue` on JVM, mutex/cond ring queue in C/C++) consumed by 1 reader thread.

| Language | Rate (msgs/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 20,514,000 | 4.71× | 0.148 | 212% | 2.5 MB |
| Java (C2 JIT) | 12,243,000 | 2.81× | 0.296 | 178% | 96.5 MB |
| Kotlin (JVM) | 12,121,000 | 2.79× | 0.299 | 181% | 96.9 MB |
| Rust | 11,942,000 | 2.74× | 0.252 | 478% | 2.6 MB |
| Ruby 3.3 (GVL) | 10,141,000 | 2.33× | 0.043 | 95% | 20.2 MB |
| C (anchor) | 4,351,400 | 1.00× | 0.691 | 328% | 2.5 MB |
| C++ | 4,151,200 | 0.95× | 0.724 | 325% | 4.3 MB |
| **Spec (`>>Int<<`)** | **3,222,300** | **0.74×** | **0.931** | **314%** | **3.0 MB** |
| Python 3.14 | 1,830,700 | 0.42× | 0.065 | 98% | 11.5 MB |
| Node.js (v24) | 1,197,600 | 0.28× | 0.112 | 181% | 125.4 MB |

---

## 6. In-Place Array Quicksort — `sort_array`

Sorts 4,000,000 deterministic xorshift32 integers (200,000 for Python/Ruby) in place using median-of-three Quicksort + insertion sort with a comparator closure/function.

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 18,622,000 | 1.42× | 0.231 | 100% | 33.9 MB |
| Rust | 18,301,000 | 1.39× | 0.232 | 100% | 32.4 MB |
| **Spec** | **17,699,000** | **1.35×** | **0.245** | **100%** | **34.1 MB** |
| Java (C2 JIT) | 16,619,000 | 1.27× | 0.291 | 118% | 77.8 MB |
| Kotlin (JVM) | 14,125,000 | 1.08× | 0.362 | 119% | 149.9 MB |
| C (anchor) | 13,133,000 | 1.00× | 0.318 | 100% | 32.4 MB |
| Go | 12,850,000 | 0.98× | 0.325 | 101% | 32.3 MB |
| Node.js (v24) | 12,575,000 | 0.96× | 0.359 | 103% | 91.8 MB |
| Python 3.14 | 1,278,400 | 0.10× | 0.215 | 100% | 17.5 MB |
| Ruby 3.3 (no YJIT) | 921,020 | 0.07× | 0.268 | 99% | 20.7 MB |

---

## 7. N-Body Simulation — `nbody`

Classic 5-body solar-system gravitational integration for 10,000,000 steps (200,000 for Python/Ruby), exercising mutable object field loads/stores and `sqrt`.

| Language | Rate (steps/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 38,786,000 | 1.44× | 0.259 | 100% | 2.4 MB |
| C++ | 27,143,000 | 1.01× | 0.370 | 100% | 3.9 MB |
| C (anchor) | 26,945,000 | 1.00× | 0.372 | 100% | 2.6 MB |
| Java (C2 JIT) | 26,325,000 | 0.98× | 0.419 | 107% | 45.6 MB |
| Kotlin (JVM) | 26,299,000 | 0.98× | 0.424 | 107% | 46.4 MB |
| **Spec** | **26,247,000** | **0.97×** | **0.381** | **100%** | **2.5 MB** |
| Node.js (v24) | 24,030,000 | 0.89× | 0.443 | 101% | 60.9 MB |
| Go | 19,134,000 | 0.71× | 0.524 | 101% | 2.6 MB |
| Python 3.14 | 474,900 | 0.02× | 0.432 | 99% | 10.2 MB |
| Ruby 3.3 (no YJIT) | 265,770 | 0.01× | 0.787 | 99% | 19.1 MB |

---

## 8. Functional Closure Pipeline — `closure_pipe`

Runs a 3-stage `filter` -> `map` -> `reduce` pipeline with capturing closures over 20,000,000 integers (200,000 for Python/Ruby).

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 226,130,000 | 1.55× | 0.160 | 100% | 374.4 MB |
| Rust | 221,370,000 | 1.52× | 0.154 | 100% | 372.9 MB |
| Go | 205,400,000 | 1.41× | 0.171 | 99% | 416.5 MB |
| C (anchor) | 146,010,000 | 1.00× | 0.202 | 100% | 372.1 MB |
| Java (C2 JIT) | 133,150,000 | 0.91× | 0.269 | 120% | 584.6 MB |
| Kotlin (JVM) | 123,650,000 | 0.85× | 0.291 | 123% | 621.5 MB |
| **Spec** | **121,210,000** | **0.83×** | **0.291** | **100%** | **391.8 MB** |
| Node.js (v24) | 50,998,000 | 0.35× | 0.514 | 104% | 760.0 MB |
| Ruby 3.3 (no YJIT) | 12,630,000 | 0.09× | 0.065 | 95% | 22.9 MB |
| Python 3.14 | 8,887,500 | 0.06× | 0.083 | 99% | 24.9 MB |

---

## 9. Compile Times

Wall time and peak RSS for building each standalone benchmark binary in release mode (`bin/spec -O 2 --lto` vs reference compilers), measured in Phase 1 before benchmark execution begins.

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` | `poly_dispatch` | `channel_pipe` | `sort_array` | `nbody` | `closure_pipe` |
|---|---|---|---|---|---|---|---|---|---|
| Go | `go build` | 0.15s / 20 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.03s / 19 MB | 0.04s / 20 MB | 0.03s / 20 MB | 0.04s / 19 MB | 0.03s / 20 MB |
| C | `gcc -O2` | 0.11s / 30 MB | 0.12s / 37 MB | 0.06s / 32 MB | 0.05s / 31 MB | 0.05s / 31 MB | 0.05s / 30 MB | 0.07s / 36 MB | 0.05s / 30 MB |
| C++ | `g++ -O2` | 0.24s / 70 MB | 0.40s / 102 MB | 0.27s / 90 MB | 0.20s / 84 MB | 0.19s / 75 MB | 0.13s / 61 MB | 0.15s / 65 MB | 0.15s / 63 MB |
| Java | `javac` | 0.28s / 105 MB | 0.26s / 104 MB | 0.26s / 110 MB | 0.25s / 104 MB | 0.26s / 109 MB | 0.25s / 104 MB | 0.25s / 102 MB | 0.26s / 109 MB |
| Rust | `rustc -O` | 0.63s / 174 MB | 0.36s / 174 MB | 0.32s / 176 MB | 0.19s / 169 MB | 0.34s / 187 MB | 0.19s / 168 MB | 0.21s / 170 MB | 0.21s / 169 MB |
| Kotlin | `kotlinc` | 1.33s / 448 MB | 1.23s / 442 MB | 1.20s / 417 MB | 1.19s / 411 MB | 1.14s / 434 MB | 1.23s / 405 MB | 1.32s / 435 MB | 1.21s / 444 MB |
| **Spec** | `bin/spec -O 2 --lto` | **3.49s / 162 MB** | **3.43s / 163 MB** | **3.03s / 155 MB** | **3.06s / 149 MB** | **3.46s / 162 MB** | **3.07s / 151 MB** | **3.10s / 150 MB** | **3.10s / 148 MB** |

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI Max+ 392, Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK 25, `kotlinc`, Node.js v24.19.0, CPython 3.14.8, CRuby 3.3.8 (without YJIT), Spec (`-O 2 --lto`).
- **Build-all then globally striped execution:** Phase 1 compiles every requested suite upfront in one pass; Phase 2 then runs 3 global interleaved rounds (`Round 1`: all 8 suites × all 10 languages, `Round 2`: all 8 suites × all 10 languages, `Round 3`: all 8 suites × all 10 languages), spreading thermal/turbo-boost drift evenly across both suites and languages.
- **Measurement:** Every run is measured in an isolated child process by [`support/benchmarks/Measure.spec`](support/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**.
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; reported throughput reflects the measured round only.
- **Reproduce locally:** Run `./support/run_benchmarks.sh` (or `SUITE=<name> ./support/run_benchmarks.sh` for a single suite) to regenerate all results under `/tmp/spec-bench/`.
