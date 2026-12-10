# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Node.js, Python, and Ruby** across **8 distinct workloads**: numeric compute, object allocation & recursion, string/hash-map processing, polymorphic virtual dispatch, cross-thread MPSC channels, in-place array sorting, N-body simulation, and functional closure pipelines.

All benchmark sources and the measurement harness live in [`support/benchmarks/`](support/benchmarks/) and can be re-run with [`support/run_benchmarks.sh`](support/run_benchmarks.sh). All benchmarks are **compiled upfront in a single build phase**, then executed in **3 globally striped rounds** (Round 1 across all 8 suites and all 10 languages, then Round 2, then Round 3) so thermal or turbo-boost variation affects every suite and language equally, and every compiled workload is sized to run for at least ~200 ms to minimize timing jitter.

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | Highlights |
|---|---|---|---|---|---|
| **`channel_pipe`** | MPSC `>>Int<<` channels (3M msgs) | **6.79M msgs/s** (`0.445s`) | **53.4 MB** | **1.38× C** | **Faster than C (`4.91M`) and C++ (`5.09M`)**; **6.1× Node** |
| **`sort_array`** | Quicksort + comparator (4M ints) | **16.88M items/s** (`0.251s`) | **32.3 MB** | **1.28× C** | **#3 overall** (behind Rust `18.39M`, C++ `18.34M`); ahead of Java, Kotlin, C, Go, Node |
| **`closure_pipe`** | Capturing closures + HOFs (20M ints) | **172.4M items/s** (`0.188s`) | **372.9 MB** | **1.23× C** | **Faster than C (`140.2M`), Java (`130.7M`), Kotlin (`112.7M`), Node (`50.1M`)** |
| **`word_freq`** | Strings & hash maps (4M lines) | **9.46M lines/s** (`0.424s`) | **2.9 MB** | **1.06× C** | **#1 overall** (parity with C++ `9.44M`); ahead of C, Java, Kotlin, Rust, Go; ~124× less RAM than JVM |
| **`mc_pi`** (1T) | Tight numeric loop (1B pts) | **417.5M pts/s** (`2.396s`) | **2.3 MB** | **1.02× C** | **#1 overall** (parity with Java/Kotlin `417.4M`); ahead of Rust, C, Go, C++; **1.76× Node** |
| **`binary_trees`** (8T) | Parallel allocation (depth 18) | **236.4M nodes/s** (`0.296s`) | **177.3 MB** | **0.99× C** | Parity with C (`238.8M`); ahead of C++ (`227.5M`), Rust (`192.9M`), Node (`159.7M`) |
| **`mc_pi`** (8T) | Parallel compute (1B pts) | **2.90B pts/s** (`0.346s`) | **2.7 MB** | **0.98× C** | Parity with Rust (`2.92B`) & C (`2.95B`); **1.79× Node**; ~18× less RAM than JVM |
| **`nbody`** | Mutable fields + FP math (10M steps) | **26.32M steps/s** (`0.381s`) | **2.3 MB** | **0.98× C** | Parity with C (`26.76M`), C++ (`26.89M`), Java (`26.26M`); ahead of Kotlin, Node, Go |
| **`binary_trees`** (1T) | Allocation & recursion (depth 18) | **76.2M nodes/s** (`0.908s`) | **66.2 MB** | **0.82× C** | **1.23× faster than Rust (`62.0M`)**; right behind C++ (`79.3M`); ~11× less RAM than JVM |
| **`poly_dispatch`** | Virtual/vtable dispatch (163.8M calls) | **525.1M calls/s** (`0.314s`) | **2.5 MB** | **0.63× C** | **Faster than Java (`485.9M`)**, parity with Kotlin (`539.5M`); 2.5 MB footprint |

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 1,000,000,000 random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| **Spec** | **417,540,000** | **1.02×** | **2.396** | **100%** | **2.3 MB** |
| Java (C2 JIT) | 417,360,000 | 1.02× | 4.231 | 101% | 46.9 MB |
| Kotlin (JVM) | 417,360,000 | 1.02× | 4.230 | 101% | 47.2 MB |
| Rust | 411,150,000 | 1.00× | 2.433 | 100% | 2.4 MB |
| C (anchor) | 409,370,000 | 1.00× | 2.444 | 100% | 2.0 MB |
| Go | 402,610,000 | 0.98× | 2.486 | 100% | 2.0 MB |
| C++ | 401,530,000 | 0.98× | 2.492 | 100% | 4.6 MB |
| Node.js (v24) | 237,220,000 | 0.58× | 4.327 | 100% | 60.8 MB |
| Ruby 3.3 (no YJIT) | 5,611,900 | 0.014× | 3.599 | 100% | 19.6 MB |
| Python 3.14 (JIT) | 3,731,700 | 0.009× | 5.371 | 100% | 10.8 MB |
| Python 3.14 | 3,593,500 | 0.009× | 5.575 | 100% | 10.4 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 3,194,800,000 | 1.08× | 0.314 | 793% | 2.1 MB |
| Java (C2 JIT) | 3,039,500,000 | 1.03× | 0.652 | 722% | 46.8 MB |
| C++ | 3,022,400,000 | 1.02× | 0.332 | 747% | 4.6 MB |
| Kotlin (JVM) | 3,021,100,000 | 1.02× | 0.634 | 727% | 47.6 MB |
| C (anchor) | 2,954,300,000 | 1.00× | 0.339 | 733% | 2.0 MB |
| Rust | 2,917,900,000 | 0.99× | 0.344 | 729% | 2.4 MB |
| **Spec** | **2,898,600,000** | **0.98×** | **0.346** | **727%** | **2.7 MB** |
| Node.js (v24) | 1,616,100,000 | 0.55× | 0.646 | 722% | 154.6 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby).

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Java (C2 JIT) | 269,020,000 | 2.90× | 0.335 | 145% | 741.1 MB |
| Kotlin (JVM) | 269,020,000 | 2.90× | 0.338 | 147% | 733.2 MB |
| Node.js (v24) | 145,530,000 | 1.57× | 0.524 | 120% | 227.2 MB |
| C (anchor) | 92,614,000 | 1.00× | 0.741 | 100% | 33.7 MB |
| Go | 92,492,000 | 1.00× | 0.742 | 254% | 36.7 MB |
| C++ | 79,306,000 | 0.86× | 0.870 | 100% | 36.0 MB |
| **Spec** | **76,179,000** | **0.82×** | **0.908** | **100%** | **66.2 MB** |
| Rust | 62,012,000 | 0.67× | 1.109 | 100% | 33.9 MB |
| Python 3.14 | 11,586,000 | 0.13× | 0.287 | 100% | 13.2 MB |
| Ruby 3.3 (no YJIT) | 9,004,000 | 0.10× | 0.394 | 99% | 23.1 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 776,500,000 | 3.25× | 0.175 | 478% | 849.9 MB |
| Java (C2 JIT) | 650,780,000 | 2.72× | 0.194 | 481% | 837.9 MB |
| Go | 275,710,000 | 1.15× | 0.257 | 925% | 139.7 MB |
| C (anchor) | 238,820,000 | 1.00× | 0.289 | 673% | 160.4 MB |
| **Spec** | **236,440,000** | **0.99×** | **0.296** | **618%** | **177.3 MB** |
| C++ | 227,480,000 | 0.95× | 0.313 | 654% | 162.7 MB |
| Rust | 192,910,000 | 0.81× | 0.372 | 622% | 144.5 MB |
| Node.js (v24) | 159,660,000 | 0.67× | 0.515 | 643% | 629.5 MB |

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 4,000,000 structured `service:level:code` log lines across 3,072 unique hash-map keys (200,000 lines for Python/Ruby).

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| **Spec** | **9,456,300** | **1.06×** | **0.424** | **99%** | **2.9 MB** |
| C++ | 9,435,800 | 1.06× | 0.425 | 100% | 4.6 MB |
| C (anchor) | 8,919,200 | 1.00× | 0.449 | 100% | 2.0 MB |
| Java (C2 JIT) | 8,438,800 | 0.95× | 0.557 | 138% | 353.8 MB |
| Kotlin (JVM) | 8,264,500 | 0.93× | 0.577 | 136% | 385.4 MB |
| Rust | 7,935,000 | 0.89× | 0.505 | 100% | 2.6 MB |
| Go | 7,458,800 | 0.84× | 0.538 | 111% | 8.1 MB |
| Node.js (v24) | 4,115,900 | 0.46× | 1.011 | 101% | 66.2 MB |
| Ruby 3.3 (no YJIT) | 1,247,200 | 0.14× | 0.196 | 98% | 19.9 MB |
| Python 3.14 | 1,179,100 | 0.13× | 0.179 | 100% | 11.0 MB |

---

## 4. Polymorphic Virtual Dispatch — `poly_dispatch`

Iterates 20,000 rounds (500 for Python/Ruby) over 4,096 heterogeneous `Shape` subclasses (`Circle`, `Rect`, `Triangle`, `Ellipse`), invoking virtual `area()` and `perimeter()` methods (`163.84M` total calls).

| Language | Rate (calls/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Node.js (v24) | 1,164,300,000 | 1.40× | 0.168 | 102% | 63.4 MB |
| C (anchor) | 830,830,000 | 1.00× | 0.198 | 99% | 1.8 MB |
| C++ | 824,700,000 | 0.99× | 0.200 | 100% | 4.4 MB |
| Rust | 768,430,000 | 0.92× | 0.214 | 100% | 2.4 MB |
| Go | 632,540,000 | 0.76× | 0.261 | 100% | 2.3 MB |
| Kotlin (JVM) | 539,500,000 | 0.65× | 0.372 | 107% | 47.1 MB |
| **Spec** | **525,130,000** | **0.63×** | **0.314** | **100%** | **2.5 MB** |
| Java (C2 JIT) | 485,860,000 | 0.58× | 0.402 | 105% | 46.7 MB |
| Python 3.14 | 20,248,000 | 0.02× | 0.214 | 100% | 10.9 MB |
| Ruby 3.3 (no YJIT) | 20,144,000 | 0.02× | 0.240 | 98% | 19.5 MB |

---

## 5. Cross-Thread MPSC Channels — `channel_pipe`

4 producer threads push 3,000,000 integer messages (100,000 for Node/Python/Ruby) into a thread-safe queue/channel (`>>Int<<` in Spec, `chan` in Go, `mpsc` in Rust, `ArrayBlockingQueue` on JVM, mutex/cond ring queue in C/C++) consumed by 1 reader thread.

| Language | Rate (msgs/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 18,016,000 | 3.67× | 0.168 | 202% | 1.9 MB |
| Java (C2 JIT) | 13,266,000 | 2.70× | 0.273 | 182% | 98.1 MB |
| Kotlin (JVM) | 11,392,000 | 2.32× | 0.317 | 179% | 99.1 MB |
| Ruby 3.3 (GVL) | 9,436,100 | 1.92× | 0.045 | 89% | 20.5 MB |
| Rust | 9,430,500 | 1.92× | 0.319 | 491% | 2.4 MB |
| **Spec (`>>Int<<`)** | **6,787,300** | **1.38×** | **0.445** | **361%** | **53.4 MB** |
| C++ | 5,091,500 | 1.04× | 0.590 | 331% | 4.4 MB |
| C (anchor) | 4,910,700 | 1.00× | 0.611 | 333% | 1.9 MB |
| Python 3.14 | 1,794,200 | 0.37× | 0.067 | 99% | 11.4 MB |
| Node.js (v24) | 1,113,000 | 0.23× | 0.118 | 182% | 128.0 MB |

---

## 6. In-Place Array Quicksort — `sort_array`

Sorts 4,000,000 deterministic xorshift32 integers (200,000 for Python/Ruby) in place using median-of-three Quicksort + insertion sort with a comparator closure/function.

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 18,386,000 | 1.39× | 0.232 | 100% | 32.4 MB |
| C++ | 18,335,000 | 1.39× | 0.235 | 100% | 34.3 MB |
| **Spec** | **16,878,000** | **1.28×** | **0.251** | **100%** | **32.3 MB** |
| Java (C2 JIT) | 16,186,000 | 1.22× | 0.297 | 119% | 78.8 MB |
| Kotlin (JVM) | 13,871,000 | 1.05× | 0.367 | 121% | 171.4 MB |
| C (anchor) | 13,222,000 | 1.00× | 0.316 | 100% | 32.2 MB |
| Go | 12,752,000 | 0.96× | 0.327 | 101% | 32.9 MB |
| Node.js (v24) | 12,447,000 | 0.94× | 0.363 | 104% | 93.4 MB |
| Python 3.14 | 1,274,200 | 0.10× | 0.217 | 100% | 17.8 MB |
| Ruby 3.3 (no YJIT) | 895,310 | 0.07× | 0.276 | 99% | 21.1 MB |

---

## 7. N-Body Simulation — `nbody`

Classic 5-body solar-system gravitational integration for 10,000,000 steps (200,000 for Python/Ruby), exercising mutable object field loads/stores and `sqrt`.

| Language | Rate (steps/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 38,752,000 | 1.45× | 0.259 | 100% | 2.0 MB |
| C++ | 26,894,000 | 1.01× | 0.373 | 100% | 4.4 MB |
| C (anchor) | 26,760,000 | 1.00× | 0.374 | 100% | 1.6 MB |
| **Spec** | **26,316,000** | **0.98×** | **0.381** | **100%** | **2.3 MB** |
| Java (C2 JIT) | 26,257,000 | 0.98× | 0.426 | 107% | 46.3 MB |
| Kotlin (JVM) | 24,443,000 | 0.91× | 0.457 | 107% | 47.5 MB |
| Node.js (v24) | 23,842,000 | 0.89× | 0.444 | 101% | 63.0 MB |
| Go | 18,131,000 | 0.68× | 0.554 | 100% | 2.1 MB |
| Python 3.14 | 468,920 | 0.02× | 0.436 | 100% | 10.5 MB |
| Ruby 3.3 (no YJIT) | 259,890 | 0.01× | 0.807 | 99% | 19.7 MB |

---

## 8. Functional Closure Pipeline — `closure_pipe`

Runs a 3-stage `filter` -> `map` -> `reduce` pipeline with capturing closures over 20,000,000 integers (200,000 for Python/Ruby).

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 217,710,000 | 1.55× | 0.174 | 99% | 374.4 MB |
| Rust | 216,360,000 | 1.54× | 0.165 | 100% | 372.9 MB |
| Go | 203,120,000 | 1.45× | 0.173 | 101% | 373.9 MB |
| **Spec** | **172,410,000** | **1.23×** | **0.188** | **99%** | **372.9 MB** |
| C (anchor) | 140,200,000 | 1.00× | 0.217 | 100% | 371.9 MB |
| Java (C2 JIT) | 130,730,000 | 0.93× | 0.285 | 119% | 585.7 MB |
| Kotlin (JVM) | 112,680,000 | 0.80× | 0.324 | 119% | 623.4 MB |
| Node.js (v24) | 50,095,000 | 0.36× | 0.532 | 103% | 761.7 MB |
| Ruby 3.3 (no YJIT) | 11,125,000 | 0.08× | 0.077 | 94% | 23.1 MB |
| Python 3.14 | 8,987,100 | 0.06× | 0.085 | 99% | 24.6 MB |

---

## 9. Compile Times

Wall time and peak RSS for building each standalone benchmark binary in release mode (`bin/spec --release` vs reference compilers), measured in Phase 1 before benchmark execution begins.

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` | `poly_dispatch` | `channel_pipe` | `sort_array` | `nbody` | `closure_pipe` |
|---|---|---|---|---|---|---|---|---|---|
| Go | `go build` | 0.04s / 20 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.04s / 21 MB | 0.04s / 20 MB |
| C | `gcc -O2` | 0.05s / 31 MB | 0.11s / 38 MB | 0.06s / 32 MB | 0.05s / 31 MB | 0.04s / 31 MB | 0.05s / 31 MB | 0.06s / 36 MB | 0.05s / 31 MB |
| C++ | `g++ -O2` | 0.18s / 72 MB | 0.39s / 104 MB | 0.27s / 92 MB | 0.20s / 86 MB | 0.20s / 76 MB | 0.14s / 62 MB | 0.14s / 66 MB | 0.15s / 65 MB |
| Java | `javac` | 0.27s / 106 MB | 0.26s / 108 MB | 0.27s / 110 MB | 0.25s / 104 MB | 0.28s / 109 MB | 0.26s / 111 MB | 0.26s / 105 MB | 0.26s / 113 MB |
| Rust | `rustc -O` | 0.33s / 182 MB | 0.34s / 179 MB | 0.30s / 183 MB | 0.19s / 175 MB | 0.34s / 194 MB | 0.19s / 173 MB | 0.19s / 178 MB | 0.20s / 174 MB |
| Kotlin | `kotlinc` | 1.20s / 410 MB | 1.27s / 440 MB | 1.21s / 421 MB | 1.17s / 409 MB | 1.15s / 431 MB | 1.25s / 427 MB | 1.37s / 435 MB | 1.21s / 420 MB |
| **Spec** | `bin/spec --release` | **2.48s / 121 MB** | **2.47s / 122 MB** | **2.33s / 115 MB** | **2.23s / 110 MB** | **2.24s / 105 MB** | **2.20s / 110 MB** | **2.31s / 111 MB** | **2.23s / 110 MB** |

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI Max+ 392, Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK 25, `kotlinc`, Node.js v24.19.0, CPython 3.14.8, CRuby 3.3.8 (without YJIT), Spec (`--release`).
- **Build-all then globally striped execution:** Phase 1 compiles every requested suite upfront in one pass; Phase 2 then runs 3 global interleaved rounds (`Round 1`: all 8 suites × all 10 languages, `Round 2`: all 8 suites × all 10 languages, `Round 3`: all 8 suites × all 10 languages), spreading thermal/turbo-boost drift evenly across both suites and languages.
- **Measurement:** Every run is measured in an isolated child process by [`support/benchmarks/Measure.spec`](support/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**.
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; reported throughput reflects the measured round only.
- **Reproduce locally:** Run `./support/run_benchmarks.sh` (or `SUITE=<name> ./support/run_benchmarks.sh` for a single suite) to regenerate all results under `/tmp/spec-bench/`.
