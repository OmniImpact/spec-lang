# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Node.js, Python, and Ruby** across **8 distinct workloads**: numeric compute, object allocation & recursion, string/hash-map processing, polymorphic virtual dispatch, cross-thread MPSC channels, in-place array sorting, N-body simulation, and functional closure pipelines.

All benchmark sources and the measurement harness live in [`support/benchmarks/`](support/benchmarks/) and can be re-run with [`support/run_benchmarks.sh`](support/run_benchmarks.sh). Every suite runs **striped across languages** (Round 1 across all languages, then Round 2, then Round 3) so thermal or turbo-boost variation affects all languages equally, and every compiled workload is sized to run for at least ~200 ms to minimize timing jitter.

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | Highlights |
|---|---|---|---|---|---|
| **`channel_pipe`** | MPSC `>>Int<<` channels (3M msgs) | **6.68M msgs/s** (`0.451s`) | **51.7 MB** | **1.40× C** | **Faster than C (`4.76M`) and C++ (`4.25M`)**; **5.8× Node** |
| **`sort_array`** | Quicksort + comparator (4M ints) | **16.74M items/s** (`0.252s`) | **32.7 MB** | **1.25× C** | **Faster than C, Go, Java, Kotlin, Node**; right behind C++/Rust |
| **`closure_pipe`** | Capturing closures + HOFs (20M ints) | **172.4M items/s** (`0.196s`) | **372.6 MB** | **1.23× C** | **Faster than C, Java, Kotlin, Node**; **3.5× Node** |
| **`word_freq`** | Strings & hash maps (4M lines) | **9.55M lines/s** (`0.420s`) | **2.9 MB** | **1.09× C** | **#2 overall** (behind C++ `9.92M`); **faster than C, Rust, Go, JVM, Node**; ~123× less RAM than JVM |
| **`mc_pi`** (1T) | Tight numeric loop (1B pts) | **417.0M pts/s** (`2.399s`) | **2.3 MB** | **1.02× C** | Parity with C++, Java, Kotlin; ahead of Rust & Go; **1.76× Node** |
| **`mc_pi`** (8T) | Parallel compute (1B pts) | **2.91B pts/s** (`0.345s`) | **2.7 MB** | **1.00× C** | Parity with C, C++, Rust, JVM; **1.82× Node**; ~18× less RAM than JVM |
| **`binary_trees`** (8T) | Parallel allocation (depth 18) | **240.6M nodes/s** (`0.293s`) | **177.5 MB** | **1.00× C** | **Faster than C (`239.5M`), C++ (`220.7M`), Rust (`195.0M`), Node (`157.5M`)** |
| **`nbody`** | Mutable fields + FP math (10M steps) | **25.77M steps/s** (`0.388s`) | **2.3 MB** | **0.96× C** | **Faster than Go, Java, Kotlin, Node**; near-parity with C (`26.86M`) & C++ (`27.05M`) |
| **`binary_trees`** (1T) | Allocation & recursion (depth 18) | **76.0M nodes/s** (`0.908s`) | **66.0 MB** | **0.82× C** | **1.23× faster than Rust (`62.0M`)**; right behind C++ (`78.9M`); ~11× less RAM than JVM |
| **`poly_dispatch`** | Virtual/vtable dispatch (163.8M calls) | **530.2M calls/s** (`0.310s`) | **2.5 MB** | **0.65× C** | **Faster than Java (`491.3M`)**, parity with Kotlin (`545.0M`); 2.5 MB footprint |

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 1,000,000,000 random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 417,710,000 | 1.02× | 4.305 | 101% | 47.0 MB |
| Java (C2 JIT) | 417,190,000 | 1.02× | 4.252 | 100% | 46.7 MB |
| C++ | 417,070,000 | 1.02× | 2.399 | 100% | 4.6 MB |
| **Spec** | **417,010,000** | **1.02×** | **2.399** | **100%** | **2.3 MB** |
| C (anchor) | 409,200,000 | 1.00× | 2.445 | 100% | 2.0 MB |
| Rust | 404,720,000 | 0.99× | 2.472 | 100% | 2.4 MB |
| Go | 398,770,000 | 0.97× | 2.509 | 100% | 2.1 MB |
| Node.js (v24) | 237,030,000 | 0.58× | 4.331 | 100% | 59.9 MB |
| Ruby 3.3 (no YJIT) | 5,577,400 | 0.014× | 3.622 | 100% | 19.6 MB |
| Python 3.14 (JIT) | 3,721,500 | 0.009× | 5.386 | 100% | 10.6 MB |
| Python 3.14 | 3,563,500 | 0.009× | 5.621 | 100% | 10.6 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 3,201,700,000 | 1.11× | 0.314 | 781% | 2.1 MB |
| Kotlin (JVM) | 3,012,000,000 | 1.04× | 0.660 | 716% | 47.4 MB |
| Rust | 2,994,800,000 | 1.03× | 0.335 | 747% | 2.4 MB |
| Java (C2 JIT) | 2,985,100,000 | 1.03× | 0.663 | 715% | 47.6 MB |
| C++ | 2,980,100,000 | 1.03× | 0.337 | 746% | 4.4 MB |
| **Spec** | **2,907,000,000** | **1.00×** | **0.345** | **734%** | **2.7 MB** |
| C (anchor) | 2,896,900,000 | 1.00× | 0.346 | 735% | 2.0 MB |
| Node.js (v24) | 1,601,100,000 | 0.55× | 0.652 | 718% | 154.8 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby).

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 269,020,000 | 2.91× | 0.338 | 142% | 785.8 MB |
| Java (C2 JIT) | 267,970,000 | 2.90× | 0.334 | 144% | 728.6 MB |
| Node.js (v24) | 136,480,000 | 1.48× | 0.560 | 122% | 226.6 MB |
| C (anchor) | 92,470,000 | 1.00× | 0.741 | 100% | 33.5 MB |
| Go | 88,986,000 | 0.96× | 0.772 | 247% | 36.5 MB |
| C++ | 78,867,000 | 0.85× | 0.876 | 100% | 35.9 MB |
| **Spec** | **76,009,000** | **0.82×** | **0.908** | **100%** | **66.0 MB** |
| Rust | 62,035,000 | 0.67× | 1.109 | 100% | 33.9 MB |
| Python 3.14 | 11,392,000 | 0.12× | 0.293 | 100% | 12.9 MB |
| Ruby 3.3 (no YJIT) | 9,010,100 | 0.10× | 0.396 | 99% | 23.1 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 734,750,000 | 3.07× | 0.185 | 474% | 856.8 MB |
| Java (C2 JIT) | 650,780,000 | 2.72× | 0.189 | 492% | 804.5 MB |
| Go | 274,950,000 | 1.15× | 0.259 | 895% | 111.7 MB |
| **Spec** | **240,610,000** | **1.00×** | **0.293** | **622%** | **177.5 MB** |
| C (anchor) | 239,540,000 | 1.00× | 0.288 | 662% | 160.0 MB |
| C++ | 220,680,000 | 0.92× | 0.321 | 635% | 162.0 MB |
| Rust | 195,040,000 | 0.81× | 0.359 | 635% | 144.5 MB |
| Node.js (v24) | 157,490,000 | 0.66× | 0.523 | 638% | 625.6 MB |

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 4,000,000 structured `service:level:code` log lines across 3,072 unique hash-map keys (200,000 lines for Python/Ruby).

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 9,920,600 | 1.14× | 0.405 | 100% | 4.6 MB |
| **Spec** | **9,546,500** | **1.09×** | **0.420** | **100%** | **2.9 MB** |
| C (anchor) | 8,731,500 | 1.00× | 0.459 | 100% | 2.0 MB |
| Java (C2 JIT) | 8,565,300 | 0.98× | 0.558 | 139% | 354.6 MB |
| Kotlin (JVM) | 7,920,800 | 0.91× | 0.595 | 134% | 385.2 MB |
| Rust | 7,878,400 | 0.90× | 0.509 | 100% | 2.6 MB |
| Go | 7,520,400 | 0.86× | 0.535 | 110% | 8.1 MB |
| Node.js (v24) | 4,113,000 | 0.47× | 1.015 | 101% | 65.7 MB |
| Ruby 3.3 (no YJIT) | 1,246,700 | 0.14× | 0.195 | 98% | 19.8 MB |
| Python 3.14 | 1,138,400 | 0.13× | 0.184 | 99% | 10.9 MB |

---

## 4. Polymorphic Virtual Dispatch — `poly_dispatch`

Iterates 20,000 rounds (500 for Python/Ruby) over 4,096 heterogeneous `Shape` subclasses (`Circle`, `Rect`, `Triangle`, `Ellipse`), invoking virtual `area()` and `perimeter()` methods (`163.84M` total calls).

| Language | Rate (calls/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Node.js (v24) | 1,198,800,000 | 1.46× | 0.164 | 102% | 63.9 MB |
| C++ | 828,140,000 | 1.01× | 0.199 | 100% | 4.4 MB |
| C (anchor) | 820,840,000 | 1.00× | 0.200 | 100% | 1.8 MB |
| Rust | 761,810,000 | 0.93× | 0.216 | 100% | 2.4 MB |
| Go | 713,070,000 | 0.87× | 0.232 | 100% | 2.3 MB |
| Kotlin (JVM) | 545,030,000 | 0.66× | 0.365 | 108% | 47.2 MB |
| **Spec** | **530,230,000** | **0.65×** | **0.310** | **100%** | **2.5 MB** |
| Java (C2 JIT) | 491,300,000 | 0.60× | 0.400 | 105% | 46.4 MB |
| Ruby 3.3 (no YJIT) | 20,582,000 | 0.03× | 0.234 | 98% | 19.4 MB |
| Python 3.14 | 19,818,000 | 0.02× | 0.218 | 100% | 11.0 MB |

---

## 5. Cross-Thread MPSC Channels — `channel_pipe`

4 producer threads push 3,000,000 integer messages (100,000 for Node/Python/Ruby) into a thread-safe queue/channel (`>>Int<<` in Spec, `chan` in Go, `mpsc` in Rust, `ArrayBlockingQueue` on JVM, mutex/cond ring queue in C/C++) consumed by 1 reader thread.

| Language | Rate (msgs/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 21,983,000 | 4.62× | 0.138 | 219% | 2.1 MB |
| Kotlin (JVM) | 12,151,000 | 2.55× | 0.305 | 183% | 99.1 MB |
| Java (C2 JIT) | 11,485,000 | 2.41× | 0.311 | 179% | 98.8 MB |
| Rust | 10,922,000 | 2.29× | 0.275 | 485% | 2.6 MB |
| Ruby 3.3 (GVL) | 9,538,900 | 2.00× | 0.044 | 89% | 20.3 MB |
| **Spec (`>>Int<<`)** | **6,681,500** | **1.40×** | **0.451** | **358%** | **51.7 MB** |
| C (anchor) | 4,760,500 | 1.00× | 0.631 | 326% | 1.9 MB |
| C++ | 4,246,400 | 0.89× | 0.708 | 329% | 4.4 MB |
| Python 3.14 | 1,817,100 | 0.38× | 0.067 | 97% | 11.7 MB |
| Node.js (v24) | 1,146,600 | 0.24× | 0.114 | 179% | 132.4 MB |

---

## 6. In-Place Array Quicksort — `sort_array`

Sorts 4,000,000 deterministic xorshift32 integers (200,000 for Python/Ruby) in place using median-of-three Quicksort + insertion sort with a comparator closure/function.

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 18,629,000 | 1.40× | 0.229 | 100% | 34.4 MB |
| Rust | 18,198,000 | 1.36× | 0.234 | 100% | 32.4 MB |
| **Spec** | **16,736,000** | **1.25×** | **0.252** | **100%** | **32.7 MB** |
| Java (C2 JIT) | 16,075,000 | 1.20× | 0.305 | 115% | 78.8 MB |
| C (anchor) | 13,345,000 | 1.00× | 0.312 | 100% | 32.2 MB |
| Kotlin (JVM) | 12,881,000 | 0.97× | 0.395 | 124% | 186.3 MB |
| Node.js (v24) | 12,430,000 | 0.93× | 0.362 | 105% | 94.3 MB |
| Go | 11,819,000 | 0.89× | 0.354 | 101% | 33.1 MB |
| Python 3.14 | 1,265,800 | 0.09× | 0.218 | 100% | 18.0 MB |
| Ruby 3.3 (no YJIT) | 902,640 | 0.07× | 0.272 | 99% | 21.1 MB |

---

## 7. N-Body Simulation — `nbody`

Classic 5-body solar-system gravitational integration for 10,000,000 steps (200,000 for Python/Ruby), exercising mutable object field loads/stores and `sqrt`.

| Language | Rate (steps/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 38,607,000 | 1.44× | 0.260 | 100% | 2.2 MB |
| C++ | 27,048,000 | 1.01× | 0.371 | 100% | 4.4 MB |
| C (anchor) | 26,861,000 | 1.00× | 0.373 | 100% | 1.6 MB |
| **Spec** | **25,773,000** | **0.96×** | **0.388** | **100%** | **2.3 MB** |
| Kotlin (JVM) | 24,870,000 | 0.93× | 0.452 | 107% | 47.8 MB |
| Java (C2 JIT) | 24,647,000 | 0.92× | 0.447 | 106% | 46.8 MB |
| Node.js (v24) | 23,180,000 | 0.86× | 0.460 | 101% | 62.6 MB |
| Go | 17,257,000 | 0.64× | 0.581 | 100% | 2.1 MB |
| Python 3.14 | 466,770 | 0.02× | 0.439 | 100% | 10.7 MB |
| Ruby 3.3 (no YJIT) | 262,580 | 0.01× | 0.802 | 99% | 19.8 MB |

---

## 8. Functional Closure Pipeline — `closure_pipe`

Runs a 3-stage `filter` -> `map` -> `reduce` pipeline with capturing closures over 20,000,000 integers (200,000 for Python/Ruby).

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 224,430,000 | 1.60× | 0.168 | 100% | 374.7 MB |
| Rust | 218,420,000 | 1.56× | 0.166 | 100% | 372.5 MB |
| Go | 200,370,000 | 1.43× | 0.178 | 101% | 417.1 MB |
| **Spec** | **172,410,000** | **1.23×** | **0.196** | **100%** | **372.6 MB** |
| C (anchor) | 140,410,000 | 1.00× | 0.217 | 100% | 372.3 MB |
| Java (C2 JIT) | 123,100,000 | 0.88× | 0.296 | 117% | 585.4 MB |
| Kotlin (JVM) | 114,970,000 | 0.82× | 0.312 | 120% | 623.0 MB |
| Node.js (v24) | 49,139,000 | 0.35× | 0.534 | 104% | 761.7 MB |
| Ruby 3.3 (no YJIT) | 12,568,000 | 0.09× | 0.070 | 93% | 23.3 MB |
| Python 3.14 | 8,628,100 | 0.06× | 0.083 | 99% | 24.8 MB |

---

## 9. Compile Times

Wall time and peak RSS for building each standalone benchmark binary in release mode (`bin/spec --release` vs reference compilers).

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` | `poly_dispatch` | `channel_pipe` | `sort_array` | `nbody` | `closure_pipe` |
|---|---|---|---|---|---|---|---|---|---|
| C | `gcc -O2` | 0.06s / 30 MB | 0.12s / 38 MB | 0.06s / 33 MB | 0.05s / 31 MB | 0.05s / 31 MB | 0.06s / 31 MB | 0.06s / 37 MB | 0.05s / 31 MB |
| Go | `go build` | 0.04s / 21 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.04s / 20 MB | 0.04s / 21 MB | 0.04s / 20 MB | 0.04s / 21 MB | 0.04s / 20 MB |
| C++ | `g++ -O2` | 0.19s / 71 MB | 0.40s / 104 MB | 0.28s / 92 MB | 0.21s / 86 MB | 0.20s / 76 MB | 0.14s / 62 MB | 0.14s / 66 MB | 0.15s / 64 MB |
| Java | `javac` | 0.27s / 107 MB | 0.27s / 109 MB | 0.29s / 112 MB | 0.26s / 101 MB | 0.27s / 111 MB | 0.26s / 105 MB | 0.27s / 102 MB | 0.28s / 110 MB |
| Rust | `rustc -O` | 0.36s / 182 MB | 0.35s / 179 MB | 0.30s / 183 MB | 0.19s / 174 MB | 0.36s / 193 MB | 0.19s / 175 MB | 0.20s / 176 MB | 0.20s / 174 MB |
| Kotlin | `kotlinc` | 1.22s / 409 MB | 1.22s / 407 MB | 1.20s / 431 MB | 1.22s / 448 MB | 1.19s / 431 MB | 1.30s / 408 MB | 1.35s / 432 MB | 1.20s / 412 MB |
| **Spec** | `bin/spec --release` | **2.66s / 128 MB** | **2.56s / 125 MB** | **2.33s / 122 MB** | **2.37s / 113 MB** | **2.25s / 110 MB** | **2.37s / 114 MB** | **2.28s / 115 MB** | **2.31s / 114 MB** |

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI Max+ 392, Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK 25, `kotlinc`, Node.js v24.19.0, CPython 3.14.8, CRuby 3.3.8 (without YJIT), Spec (`--release`).
- **Striped execution:** Each suite runs 3 interleaved rounds (`Round 1`: all languages, `Round 2`: all languages, `Round 3`: all languages) rather than grouping consecutive runs of the same language, mitigating thermal/turbo-boost drift.
- **Measurement:** Every run is measured in an isolated child process by [`support/benchmarks/Measure.spec`](support/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**.
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; reported throughput reflects the measured round only.
- **Reproduce locally:** Run `./support/run_benchmarks.sh` (or `SUITE=<name> ./support/run_benchmarks.sh` for a single suite) to regenerate all results under `/tmp/spec-bench/`.
