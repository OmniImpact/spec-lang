# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Node.js, Python, and Ruby** across **8 distinct workloads**: numeric compute, object allocation & recursion, string/hash-map processing, polymorphic virtual dispatch, cross-thread MPSC channels, in-place array sorting, N-body simulation, and functional closure pipelines.

All benchmark sources and the measurement harness live in [`support/benchmarks/`](support/benchmarks/) and can be re-run with [`support/run_benchmarks.sh`](support/run_benchmarks.sh). All benchmarks are **compiled upfront in a single build phase**, then executed in **3 globally striped rounds** (Round 1 across all 8 suites and all 10 languages, then Round 2, then Round 3) so thermal or turbo-boost variation affects every suite and language equally, and every compiled workload is sized to run for at least ~200 ms to minimize timing jitter.

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | Highlights |
|---|---|---|---|---|---|
| **`word_freq`** | Strings & hash maps (4M lines) | **9.80M lines/s** (`0.408s`) | **3.3 MB** | **1.13× C** | **#1 overall** (ahead of C++ `9.42M`, Java `8.99M`, C `8.69M`, Kotlin `8.55M`, Go `7.99M`, Rust `7.90M`); **2.41× Node**; ~112× less RAM than JVM |
| **`sort_array`** | Quicksort + comparator (4M ints) | **17.62M items/s** (`0.245s`) | **34.1 MB** | **1.31× C** | **#3 overall** (behind C++ `18.49M`, Rust `18.39M`); ahead of Java, Kotlin, C, Go, Node |
| **`mc_pi`** (1T) | Tight numeric loop (1B pts) | **416.7M pts/s** (`2.400s`) | **2.9 MB** | **1.00× C** | Parity with C (`417.5M`), C++, Rust, Go, Java, Kotlin; **1.76× Node** |
| **`mc_pi`** (8T) | Parallel compute (1B pts) | **2.84B pts/s** (`0.353s`) | **3.1 MB** | **0.97× C** | Parity with Java (`2.87B`), Rust (`2.89B`), C (`2.94B`); **1.78× Node**; ~15× less RAM than JVM |
| **`nbody`** | Mutable fields + FP math (10M steps) | **26.11M steps/s** (`0.384s`) | **2.7 MB** | **0.97× C** | Parity with C (`26.88M`), C++ (`27.00M`), Java (`26.32M`), Kotlin (`26.28M`); ahead of Node, Go |
| **`binary_trees`** (1T) | Allocation & recursion (depth 18) | **81.16M nodes/s** (`0.853s`) | **66.8 MB** | **0.89× C** | **1.33× faster than Rust (`60.91M`)** and **1.96× faster than C++ (`41.48M`)**; ~11× less RAM than JVM |
| **`poly_dispatch`** | Virtual/vtable dispatch (163.8M calls) | **706.2M calls/s** (`0.233s`) | **2.9 MB** | **0.86× C** | **Ahead of Go (`705.7M`)**; **1.30× faster than Java (`541.4M`) and Kotlin (`532.1M`)**; ~16× less RAM than JVM |
| **`closure_pipe`** | Capturing closures + HOFs (20M ints) | **111.1M items/s** (`0.316s`) | **391.4 MB** | **0.79× C** | **2.21× faster than Node (`50.2M`)**; ~1.5× less RAM than JVM |
| **`binary_trees`** (8T) | Parallel allocation (depth 18) | **182.2M nodes/s** (`0.385s`) | **177.7 MB** | **0.78× C** | Ahead of C++ (`177.8M`) and Node (`157.1M`); ~4.7× less RAM than JVM |
| **`channel_pipe`** | MPSC `>>Int<<` channels (3M msgs) | **3.48M msgs/s** (`0.863s`) | **3.1 MB** | **0.77× C** | Bounded 4,096-slot ring buffer (`3.1 MB` RSS, ~32× less RAM than JVM); **3.12× Node** |

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 1,000,000,000 random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 417,610,000 | 1.00× | 2.396 | 101% | 2.7 MB |
| C (anchor) | 417,520,000 | 1.00× | 2.396 | 100% | 2.7 MB |
| C++ | 417,460,000 | 1.00× | 2.397 | 100% | 4.5 MB |
| Kotlin (JVM) | 417,190,000 | 1.00× | 4.245 | 101% | 46.7 MB |
| Rust | 416,900,000 | 1.00× | 2.399 | 100% | 2.7 MB |
| Java (C2 JIT) | 416,670,000 | 1.00× | 4.243 | 101% | 46.1 MB |
| **Spec** | **416,670,000** | **1.00×** | **2.400** | **100%** | **2.9 MB** |
| Node.js (v24) | 237,360,000 | 0.57× | 4.328 | 100% | 59.4 MB |
| Ruby 3.3 (no YJIT) | 5,623,000 | 0.013× | 3.590 | 100% | 19.6 MB |
| Python 3.14 (JIT) | 3,726,400 | 0.009× | 5.380 | 100% | 10.9 MB |
| Python 3.14 | 3,550,900 | 0.009× | 5.642 | 100% | 10.6 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 3,029,500,000 | 1.03× | 0.332 | 764% | 2.7 MB |
| C++ | 2,960,500,000 | 1.01× | 0.339 | 738% | 4.6 MB |
| C (anchor) | 2,937,200,000 | 1.00× | 0.341 | 735% | 2.7 MB |
| Kotlin (JVM) | 2,932,600,000 | 1.00× | 0.665 | 707% | 46.8 MB |
| Rust | 2,887,900,000 | 0.98× | 0.347 | 731% | 2.7 MB |
| Java (C2 JIT) | 2,873,600,000 | 0.98× | 0.690 | 690% | 46.5 MB |
| **Spec** | **2,840,900,000** | **0.97×** | **0.353** | **719%** | **3.1 MB** |
| Node.js (v24) | 1,592,500,000 | 0.54× | 0.656 | 720% | 152.5 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby).

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 272,240,000 | 2.97× | 0.335 | 142% | 753.1 MB |
| Java (C2 JIT) | 267,970,000 | 2.92× | 0.335 | 144% | 723.7 MB |
| Node.js (v24) | 140,860,000 | 1.54× | 0.540 | 119% | 224.8 MB |
| C (anchor) | 91,689,000 | 1.00× | 0.748 | 100% | 33.5 MB |
| Go | 90,259,000 | 0.98× | 0.762 | 254% | 38.2 MB |
| **Spec** | **81,155,000** | **0.89×** | **0.853** | **100%** | **66.8 MB** |
| Rust | 60,913,000 | 0.66× | 1.129 | 100% | 34.3 MB |
| C++ | 41,477,000 | 0.45× | 1.663 | 100% | 36.1 MB |
| Python 3.14 | 11,147,000 | 0.12× | 0.300 | 100% | 13.5 MB |
| Ruby 3.3 (no YJIT) | 9,030,900 | 0.10× | 0.392 | 99% | 22.9 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 742,740,000 | 3.18× | 0.178 | 476% | 848.5 MB |
| Java (C2 JIT) | 683,320,000 | 2.93× | 0.187 | 483% | 838.0 MB |
| Go | 271,000,000 | 1.16× | 0.265 | 912% | 143.4 MB |
| C (anchor) | 233,360,000 | 1.00× | 0.296 | 657% | 159.9 MB |
| Rust | 191,500,000 | 0.82× | 0.367 | 632% | 145.2 MB |
| **Spec** | **182,220,000** | **0.78×** | **0.385** | **637%** | **177.7 MB** |
| C++ | 177,790,000 | 0.76× | 0.399 | 645% | 162.1 MB |
| Node.js (v24) | 157,070,000 | 0.67× | 0.519 | 651% | 624.9 MB |

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 4,000,000 structured `service:level:code` log lines across 3,072 unique hash-map keys (200,000 lines for Python/Ruby).

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| **Spec** | **9,803,900** | **1.13×** | **0.408** | **100%** | **3.3 MB** |
| C++ | 9,419,800 | 1.08× | 0.426 | 100% | 4.6 MB |
| Java (C2 JIT) | 8,988,800 | 1.03× | 0.529 | 143% | 354.3 MB |
| C (anchor) | 8,685,800 | 1.00× | 0.461 | 100% | 2.7 MB |
| Kotlin (JVM) | 8,547,000 | 0.98× | 0.562 | 137% | 385.1 MB |
| Go | 7,989,700 | 0.92× | 0.503 | 110% | 7.3 MB |
| Rust | 7,902,100 | 0.91× | 0.507 | 100% | 2.7 MB |
| Node.js (v24) | 4,070,900 | 0.47× | 1.023 | 101% | 64.8 MB |
| Ruby 3.3 (no YJIT) | 1,230,400 | 0.14× | 0.196 | 98% | 19.8 MB |
| Python 3.14 | 1,217,200 | 0.14× | 0.175 | 99% | 10.8 MB |

---

## 4. Polymorphic Virtual Dispatch — `poly_dispatch`

Iterates 20,000 rounds (500 for Python/Ruby) over 4,096 heterogeneous `Shape` subclasses (`Circle`, `Rect`, `Triangle`, `Ellipse`), invoking virtual `area()` and `perimeter()` methods (`163.84M` total calls).

| Language | Rate (calls/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Node.js (v24) | 1,194,200,000 | 1.45× | 0.163 | 104% | 62.6 MB |
| C (anchor) | 823,750,000 | 1.00× | 0.200 | 100% | 2.7 MB |
| C++ | 822,480,000 | 1.00× | 0.201 | 100% | 4.6 MB |
| Rust | 762,350,000 | 0.93× | 0.216 | 100% | 2.7 MB |
| **Spec** | **706,210,000** | **0.86×** | **0.233** | **100%** | **2.9 MB** |
| Go | 705,670,000 | 0.86× | 0.234 | 100% | 2.7 MB |
| Java (C2 JIT) | 541,440,000 | 0.66× | 0.366 | 106% | 46.1 MB |
| Kotlin (JVM) | 532,140,000 | 0.65× | 0.374 | 107% | 46.6 MB |
| Ruby 3.3 (no YJIT) | 20,391,000 | 0.02× | 0.236 | 99% | 19.8 MB |
| Python 3.14 | 20,237,000 | 0.02× | 0.214 | 100% | 11.2 MB |

---

## 5. Cross-Thread MPSC Channels — `channel_pipe`

4 producer threads push 3,000,000 integer messages (100,000 for Node/Python/Ruby) into a thread-safe queue/channel (`>>Int<<` in Spec, `chan` in Go, `mpsc` in Rust, `ArrayBlockingQueue` on JVM, mutex/cond ring queue in C/C++) consumed by 1 reader thread.

| Language | Rate (msgs/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 20,868,000 | 4.59× | 0.145 | 211% | 2.7 MB |
| Kotlin (JVM) | 13,199,000 | 2.90× | 0.281 | 181% | 98.9 MB |
| Java (C2 JIT) | 12,887,000 | 2.83× | 0.280 | 178% | 97.3 MB |
| Rust | 12,022,000 | 2.64× | 0.250 | 481% | 2.8 MB |
| Ruby 3.3 (GVL) | 10,022,000 | 2.20× | 0.041 | 93% | 20.3 MB |
| C (anchor) | 4,546,900 | 1.00× | 0.661 | 331% | 2.7 MB |
| C++ | 4,306,100 | 0.95× | 0.698 | 333% | 4.4 MB |
| **Spec (`>>Int<<`)** | **3,480,300** | **0.77×** | **0.863** | **318%** | **3.1 MB** |
| Python 3.14 | 1,782,200 | 0.39× | 0.067 | 99% | 11.7 MB |
| Node.js (v24) | 1,114,000 | 0.25× | 0.122 | 185% | 126.9 MB |

---

## 6. In-Place Array Quicksort — `sort_array`

Sorts 4,000,000 deterministic xorshift32 integers (200,000 for Python/Ruby) in place using median-of-three Quicksort + insertion sort with a comparator closure/function.

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 18,491,000 | 1.37× | 0.233 | 100% | 34.5 MB |
| Rust | 18,385,000 | 1.36× | 0.230 | 100% | 32.4 MB |
| **Spec** | **17,621,000** | **1.31×** | **0.245** | **100%** | **34.1 MB** |
| Java (C2 JIT) | 16,974,000 | 1.26× | 0.293 | 115% | 78.0 MB |
| Kotlin (JVM) | 13,722,000 | 1.02× | 0.371 | 123% | 164.2 MB |
| C (anchor) | 13,479,000 | 1.00× | 0.309 | 100% | 31.8 MB |
| Go | 12,574,000 | 0.93× | 0.332 | 101% | 32.3 MB |
| Node.js (v24) | 12,448,000 | 0.92× | 0.363 | 105% | 93.0 MB |
| Python 3.14 | 1,236,500 | 0.09× | 0.224 | 100% | 18.3 MB |
| Ruby 3.3 (no YJIT) | 909,400 | 0.07× | 0.272 | 99% | 21.1 MB |

---

## 7. N-Body Simulation — `nbody`

Classic 5-body solar-system gravitational integration for 10,000,000 steps (200,000 for Python/Ruby), exercising mutable object field loads/stores and `sqrt`.

| Language | Rate (steps/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 38,245,000 | 1.42× | 0.262 | 100% | 2.7 MB |
| C++ | 26,995,000 | 1.00× | 0.372 | 100% | 4.3 MB |
| C (anchor) | 26,881,000 | 1.00× | 0.373 | 100% | 2.7 MB |
| Java (C2 JIT) | 26,321,000 | 0.98× | 0.426 | 107% | 46.0 MB |
| Kotlin (JVM) | 26,275,000 | 0.98× | 0.432 | 108% | 47.0 MB |
| **Spec** | **26,110,000** | **0.97×** | **0.384** | **100%** | **2.7 MB** |
| Node.js (v24) | 23,813,000 | 0.89× | 0.446 | 101% | 61.1 MB |
| Go | 18,894,000 | 0.70× | 0.531 | 101% | 2.7 MB |
| Python 3.14 | 463,090 | 0.02× | 0.441 | 100% | 10.9 MB |
| Ruby 3.3 (no YJIT) | 263,180 | 0.01× | 0.795 | 100% | 19.8 MB |

---

## 8. Functional Closure Pipeline — `closure_pipe`

Runs a 3-stage `filter` -> `map` -> `reduce` pipeline with capturing closures over 20,000,000 integers (200,000 for Python/Ruby).

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 227,150,000 | 1.61× | 0.167 | 99% | 374.6 MB |
| Rust | 225,580,000 | 1.60× | 0.158 | 100% | 372.7 MB |
| Go | 218,830,000 | 1.55× | 0.163 | 102% | 373.2 MB |
| C (anchor) | 140,750,000 | 1.00× | 0.214 | 100% | 372.1 MB |
| Java (C2 JIT) | 131,260,000 | 0.93× | 0.284 | 119% | 585.0 MB |
| Kotlin (JVM) | 120,830,000 | 0.86× | 0.299 | 121% | 621.0 MB |
| **Spec** | **111,110,000** | **0.79×** | **0.316** | **100%** | **391.4 MB** |
| Node.js (v24) | 50,185,000 | 0.36× | 0.529 | 104% | 760.4 MB |
| Ruby 3.3 (no YJIT) | 11,593,000 | 0.08× | 0.069 | 97% | 22.9 MB |
| Python 3.14 | 8,899,200 | 0.06× | 0.085 | 100% | 25.3 MB |

---

## 9. Compile Times

Wall time and peak RSS for building each standalone benchmark binary in release mode (`bin/spec -O 2 --lto` vs reference compilers), measured in Phase 1 before benchmark execution begins.

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` | `poly_dispatch` | `channel_pipe` | `sort_array` | `nbody` | `closure_pipe` |
|---|---|---|---|---|---|---|---|---|---|
| Go | `go build` | 0.03s / 20 MB | 0.03s / 20 MB | 0.03s / 20 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.03s / 20 MB | 0.03s / 19 MB | 0.04s / 20 MB |
| C | `gcc -O2` | 0.05s / 31 MB | 0.11s / 38 MB | 0.06s / 33 MB | 0.05s / 31 MB | 0.05s / 31 MB | 0.05s / 31 MB | 0.06s / 36 MB | 0.05s / 31 MB |
| C++ | `g++ -O2` | 0.17s / 71 MB | 0.40s / 103 MB | 0.27s / 91 MB | 0.20s / 84 MB | 0.20s / 76 MB | 0.14s / 61 MB | 0.15s / 64 MB | 0.15s / 63 MB |
| Java | `javac` | 0.27s / 105 MB | 0.28s / 102 MB | 0.28s / 110 MB | 0.26s / 100 MB | 0.27s / 108 MB | 0.28s / 107 MB | 0.27s / 104 MB | 0.27s / 109 MB |
| Rust | `rustc -O` | 0.35s / 174 MB | 0.36s / 172 MB | 0.31s / 176 MB | 0.20s / 168 MB | 0.34s / 187 MB | 0.20s / 167 MB | 0.21s / 169 MB | 0.21s / 167 MB |
| Kotlin | `kotlinc` | 1.28s / 402 MB | 1.31s / 417 MB | 1.23s / 426 MB | 1.22s / 401 MB | 1.18s / 411 MB | 1.31s / 411 MB | 1.43s / 434 MB | 1.26s / 423 MB |
| **Spec** | `bin/spec -O 2 --lto` | **4.09s / 161 MB** | **4.18s / 163 MB** | **3.71s / 151 MB** | **3.68s / 147 MB** | **4.11s / 161 MB** | **3.67s / 150 MB** | **3.86s / 153 MB** | **3.81s / 148 MB** |

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI Max+ 392, Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK 25, `kotlinc`, Node.js v24.19.0, CPython 3.14.8, CRuby 3.3.8 (without YJIT), Spec (`-O 2 --lto`).
- **Build-all then globally striped execution:** Phase 1 compiles every requested suite upfront in one pass; Phase 2 then runs 3 global interleaved rounds (`Round 1`: all 8 suites × all 10 languages, `Round 2`: all 8 suites × all 10 languages, `Round 3`: all 8 suites × all 10 languages), spreading thermal/turbo-boost drift evenly across both suites and languages.
- **Measurement:** Every run is measured in an isolated child process by [`support/benchmarks/Measure.spec`](support/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**.
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; reported throughput reflects the measured round only.
- **Reproduce locally:** Run `./support/run_benchmarks.sh` (or `SUITE=<name> ./support/run_benchmarks.sh` for a single suite) to regenerate all results under `/tmp/spec-bench/`.
