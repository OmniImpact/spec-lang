# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Node.js, Python, and Ruby** across **8 distinct workloads**: numeric compute, object allocation & recursion, string/hash-map processing, polymorphic virtual dispatch, cross-thread MPSC channels, in-place array sorting, N-body simulation, and functional closure pipelines.

All benchmark sources and the measurement harness live in [`support/benchmarks/`](support/benchmarks/) and can be re-run with [`support/run_benchmarks.sh`](support/run_benchmarks.sh). Every suite runs **striped across languages** (Round 1 across all languages, then Round 2, then Round 3) so thermal or turbo-boost variation affects all languages equally.

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | Highlights |
|---|---|---|---|---|---|
| **`mc_pi`** (1T) | Tight numeric loop | **416.8M pts/s** (`2.400s`) | **2.3 MB** | **1.02× C** | Parity with C, C++, Rust, Go, JVM; **1.76× Node** |
| **`mc_pi`** (8T) | Parallel compute | **2.92B pts/s** (`0.342s`) | **2.6 MB** | **0.92× C** | Parity with C++ (`2.95B`); **1.82× Node**; ~18× less RAM than JVM |
| **`binary_trees`** (1T) | Allocation & recursion | **62.0M nodes/s** (`1.113s`) | **66.2 MB** | **0.67× C** | Parity with Rust (`62.4M`); ~11× less RAM than JVM |
| **`binary_trees`** (8T) | Parallel allocation | **216.9M nodes/s** (`0.322s`) | **176.8 MB** | **0.91× C** | **1.13× Rust**, **1.37× Node**; ~4.7× less RAM than JVM |
| **`channel_pipe`** | MPSC `>>Int<<` channels | **6.25M msgs/s** (`0.160s`) | **18.5 MB** | **1.28× C** | **Faster than C (`4.89M`) and C++ (`4.39M`)**; **5.1× Node** |
| **`closure_pipe`** | Capturing closures + HOFs | **69.0M items/s** (`0.037s`) | **39.4 MB** | **0.50× C** | **Faster than Kotlin (`67.3M`)**, **1.8× Node**; faster wall than Java |
| **`word_freq`** | Strings & hash maps | **5.03M lines/s** (`0.200s`) | **2.9 MB** | **0.58× C** | Faster wall time than Java (`0.236s`), Kotlin (`0.252s`), Node (`0.300s`); ~103× less RAM than JVM |
| **`poly_dispatch`** | Virtual/vtable dispatch | **375.8M calls/s** (`0.436s`) | **2.5 MB** | **0.45× C** | **18–19× Python/Ruby**; 2.5 MB footprint |
| **`sort_array`** | Quicksort + comparator | **6.29M items/s** (`0.326s`) | **17.6 MB** | **0.44× C** | **5.0× Python**, **7.0× Ruby** |
| **`nbody`** | Mutable fields + FP math | **11.22M steps/s** (`0.892s`) | **2.3 MB** | **0.42× C** | **24× Python**, **43× Ruby**; 2.3 MB footprint |

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 1,000,000,000 random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 417,420,000 | 1.02× | 2.397 | 100% | 4.5 MB |
| Go | 417,070,000 | 1.02× | 2.399 | 100% | 2.1 MB |
| **Spec** | **416,840,000** | **1.02×** | **2.400** | **100%** | **2.3 MB** |
| Rust | 416,520,000 | 1.02× | 2.402 | 100% | 2.4 MB |
| Kotlin (JVM) | 412,370,000 | 1.01× | 4.321 | 101% | 46.6 MB |
| C (anchor) | 408,970,000 | 1.00× | 2.446 | 100% | 2.0 MB |
| Java (C2 JIT) | 405,020,000 | 0.99× | 4.359 | 100% | 47.0 MB |
| Node.js (v24) | 237,050,000 | 0.58× | 4.328 | 100% | 60.6 MB |
| Ruby 3.3 (no YJIT) | 5,416,400 | 0.013× | 3.731 | 100% | 19.8 MB |
| Python 3.14 (JIT) | 3,743,400 | 0.009× | 5.353 | 100% | 10.6 MB |
| Python 3.14 | 3,571,400 | 0.009× | 5.609 | 100% | 10.5 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C (anchor) | 3,194,100,000 | 1.00× | 0.314 | 784% | 2.0 MB |
| Java (C2 JIT) | 3,184,700,000 | 1.00× | 0.614 | 745% | 47.3 MB |
| Go | 3,088,400,000 | 0.97× | 0.325 | 767% | 2.1 MB |
| Kotlin (JVM) | 3,076,900,000 | 0.96× | 0.635 | 732% | 46.9 MB |
| Rust | 3,014,800,000 | 0.94× | 0.333 | 750% | 2.6 MB |
| C++ | 2,948,900,000 | 0.92× | 0.340 | 738% | 4.5 MB |
| **Spec** | **2,924,000,000** | **0.92×** | **0.342** | **736%** | **2.6 MB** |
| Node.js (v24) | 1,607,400,000 | 0.50× | 0.650 | 724% | 155.4 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby).

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 270,090,000 | 2.92× | 0.341 | 140% | 761.9 MB |
| Java (C2 JIT) | 264,850,000 | 2.86× | 0.338 | 142% | 736.7 MB |
| Node.js (v24) | 143,800,000 | 1.55× | 0.525 | 119% | 226.9 MB |
| C (anchor) | 92,599,000 | 1.00× | 0.740 | 100% | 33.5 MB |
| Go | 90,610,000 | 0.98× | 0.759 | 257% | 37.8 MB |
| C++ | 79,038,000 | 0.85× | 0.872 | 100% | 36.1 MB |
| Rust | 62,353,000 | 0.67× | 1.103 | 100% | 33.9 MB |
| **Spec** | **61,951,000** | **0.67×** | **1.113** | **100%** | **66.2 MB** |
| Python 3.14 | 11,494,000 | 0.12× | 0.289 | 100% | 13.1 MB |
| Ruby 3.3 (no YJIT) | 9,109,700 | 0.10× | 0.388 | 99% | 23.2 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 767,780,000 | 3.23× | 0.185 | 465% | 850.6 MB |
| Java (C2 JIT) | 683,320,000 | 2.88× | 0.189 | 480% | 835.6 MB |
| Go | 274,380,000 | 1.16× | 0.259 | 917% | 138.1 MB |
| C (anchor) | 237,420,000 | 1.00× | 0.291 | 650% | 160.1 MB |
| C++ | 224,340,000 | 0.94× | 0.317 | 645% | 162.5 MB |
| **Spec** | **216,930,000** | **0.91×** | **0.322** | **626%** | **176.8 MB** |
| Rust | 191,180,000 | 0.81× | 0.367 | 632% | 145.1 MB |
| Node.js (v24) | 157,890,000 | 0.67× | 0.509 | 651% | 605.0 MB |

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 1,000,000 structured `service:level:code` log lines across 3,072 unique hash-map keys (200,000 lines for Python/Ruby).

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 9,703,900 | 1.11× | 0.105 | 99% | 4.5 MB |
| C (anchor) | 8,725,000 | 1.00× | 0.115 | 100% | 2.0 MB |
| Go | 8,001,700 | 0.92× | 0.127 | 109% | 7.8 MB |
| Rust | 7,756,400 | 0.89× | 0.130 | 100% | 2.6 MB |
| Java (C2 JIT) | 6,410,300 | 0.73× | 0.236 | 189% | 293.8 MB |
| Kotlin (JVM) | 5,747,100 | 0.66× | 0.262 | 176% | 295.4 MB |
| **Spec** | **5,025,100** | **0.58×** | **0.200** | **100%** | **2.9 MB** |
| Node.js (v24) | 3,772,100 | 0.43× | 0.307 | 102% | 66.2 MB |
| Ruby 3.3 (no YJIT) | 1,245,600 | 0.14× | 0.194 | 98% | 19.9 MB |
| Python 3.14 | 1,206,500 | 0.14× | 0.175 | 99% | 10.9 MB |

---

## 4. Polymorphic Virtual Dispatch — `poly_dispatch`

Iterates 20,000 rounds (500 for Python/Ruby) over 4,096 heterogeneous `Shape` subclasses (`Circle`, `Rect`, `Triangle`, `Ellipse`), invoking virtual `area()` and `perimeter()` methods (`163.84M` total calls).

| Language | Rate (calls/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Node.js (v24) | 1,173,300,000 | 1.42× | 0.163 | 104% | 63.6 MB |
| C++ | 832,180,000 | 1.01× | 0.198 | 100% | 4.4 MB |
| C (anchor) | 826,240,000 | 1.00× | 0.199 | 100% | 1.8 MB |
| Rust | 760,170,000 | 0.92× | 0.217 | 100% | 2.4 MB |
| Go | 671,980,000 | 0.81× | 0.245 | 100% | 2.3 MB |
| Kotlin (JVM) | 528,230,000 | 0.64× | 0.379 | 107% | 47.6 MB |
| Java (C2 JIT) | 523,740,000 | 0.63× | 0.376 | 105% | 46.4 MB |
| **Spec** | **375,780,000** | **0.45×** | **0.436** | **100%** | **2.5 MB** |
| Python 3.14 | 20,155,000 | 0.02× | 0.214 | 100% | 11.0 MB |
| Ruby 3.3 (no YJIT) | 18,919,000 | 0.02× | 0.255 | 98% | 19.5 MB |

---

## 5. Cross-Thread MPSC Channels — `channel_pipe`

4 producer threads push 1,000,000 integer messages (100,000 for Node/Python/Ruby) into a thread-safe queue/channel (`>>Int<<` in Spec, `chan` in Go, `mpsc` in Rust, `ArrayBlockingQueue` on JVM, mutex/cond ring queue in C/C++) consumed by 1 reader thread.

| Language | Rate (msgs/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 17,429,000 | 3.56× | 0.059 | 197% | 2.1 MB |
| Rust | 11,422,000 | 2.34× | 0.088 | 478% | 2.6 MB |
| Java (C2 JIT) | 11,422,000 | 2.34× | 0.131 | 218% | 76.3 MB |
| Kotlin (JVM) | 10,244,000 | 2.09× | 0.143 | 208% | 76.1 MB |
| Ruby 3.3 (GVL) | 9,593,700 | 1.96× | 0.043 | 91% | 20.3 MB |
| **Spec (`>>Int<<`)** | **6,250,000** | **1.28×** | **0.160** | **360%** | **18.5 MB** |
| C (anchor) | 4,890,300 | 1.00× | 0.205 | 326% | 1.9 MB |
| C++ | 4,387,900 | 0.90× | 0.229 | 329% | 4.4 MB |
| Python 3.14 | 1,904,600 | 0.39× | 0.062 | 100% | 11.4 MB |
| Node.js (v24) | 1,224,000 | 0.25× | 0.110 | 184% | 126.9 MB |

---

## 6. In-Place Array Quicksort — `sort_array`

Sorts 2,000,000 deterministic xorshift32 integers (200,000 for Python/Ruby) in place using median-of-three Quicksort + insertion sort with a comparator closure/function.

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 19,097,000 | 1.35× | 0.112 | 99% | 17.2 MB |
| C++ | 18,827,000 | 1.33× | 0.113 | 100% | 19.1 MB |
| Java (C2 JIT) | 17,284,000 | 1.22× | 0.159 | 128% | 63.1 MB |
| C (anchor) | 14,197,000 | 1.00× | 0.147 | 99% | 16.8 MB |
| Kotlin (JVM) | 13,774,000 | 0.97× | 0.211 | 139% | 144.4 MB |
| Go | 13,181,000 | 0.93× | 0.160 | 101% | 17.7 MB |
| Node.js (v24) | 12,679,000 | 0.89× | 0.194 | 105% | 77.8 MB |
| **Spec** | **6,289,300** | **0.44×** | **0.326** | **100%** | **17.6 MB** |
| Python 3.14 | 1,282,800 | 0.09× | 0.216 | 100% | 17.8 MB |
| Ruby 3.3 (no YJIT) | 837,700 | 0.06× | 0.295 | 99% | 21.1 MB |

---

## 7. N-Body Simulation — `nbody`

Classic 5-body solar-system gravitational integration for 10,000,000 steps (200,000 for Python/Ruby), exercising mutable object field loads/stores and `sqrt`.

| Language | Rate (steps/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Rust | 38,772,000 | 1.47× | 0.259 | 100% | 2.1 MB |
| C++ | 27,057,000 | 1.02× | 0.371 | 100% | 4.3 MB |
| C (anchor) | 26,416,000 | 1.00× | 0.379 | 100% | 1.6 MB |
| Kotlin (JVM) | 26,176,000 | 0.99× | 0.432 | 109% | 46.9 MB |
| Java (C2 JIT) | 23,672,000 | 0.90× | 0.463 | 106% | 47.0 MB |
| Node.js (v24) | 21,409,000 | 0.81× | 0.494 | 100% | 62.3 MB |
| Go | 19,076,000 | 0.72× | 0.526 | 100% | 2.1 MB |
| **Spec** | **11,223,000** | **0.42×** | **0.892** | **100%** | **2.3 MB** |
| Python 3.14 | 468,420 | 0.02× | 0.436 | 100% | 10.4 MB |
| Ruby 3.3 (no YJIT) | 259,920 | 0.01× | 0.808 | 99% | 19.7 MB |

---

## 8. Functional Closure Pipeline — `closure_pipe`

Runs a 3-stage `filter` -> `map` -> `reduce` pipeline with capturing closures over 2,000,000 integers (200,000 for Python/Ruby).

| Language | Rate (items/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 237,580,000 | 1.72× | 0.016 | 100% | 41.1 MB |
| Rust | 233,380,000 | 1.69× | 0.016 | 100% | 39.1 MB |
| Go | 197,040,000 | 1.43× | 0.016 | 112% | 43.6 MB |
| C (anchor) | 137,950,000 | 1.00× | 0.022 | 95% | 38.6 MB |
| Java (C2 JIT) | 100,870,000 | 0.73× | 0.063 | 149% | 101.6 MB |
| **Spec** | **68,966,000** | **0.50×** | **0.037** | **97%** | **39.4 MB** |
| Kotlin (JVM) | 67,274,000 | 0.49× | 0.080 | 154% | 146.6 MB |
| Node.js (v24) | 37,811,000 | 0.27× | 0.091 | 104% | 187.0 MB |
| Ruby 3.3 (no YJIT) | 12,469,000 | 0.09× | 0.067 | 94% | 23.3 MB |
| Python 3.14 | 9,137,300 | 0.07× | 0.082 | 99% | 25.2 MB |

---

## 9. Compile Times

Wall time and peak RSS for building each standalone benchmark binary in release mode (`bin/spec --release` vs reference compilers).

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` | `poly_dispatch` | `channel_pipe` | `sort_array` | `nbody` | `closure_pipe` |
|---|---|---|---|---|---|---|---|---|---|
| C | `gcc -O2` | 0.04s / 31 MB | 0.11s / 38 MB | 0.06s / 32 MB | 0.05s / 31 MB | 0.05s / 31 MB | 0.05s / 31 MB | 0.06s / 36 MB | 0.04s / 31 MB |
| Go | `go build` | 0.04s / 20 MB | 0.04s / 20 MB | 0.03s / 21 MB | 0.10s / 63 MB | 0.09s / 62 MB | 0.09s / 63 MB | 0.10s / 62 MB | 0.10s / 62 MB |
| C++ | `g++ -O2` | 0.18s / 71 MB | 0.41s / 103 MB | 0.26s / 92 MB | 0.20s / 86 MB | 0.19s / 77 MB | 0.13s / 62 MB | 0.14s / 66 MB | 0.15s / 64 MB |
| Java | `javac` | 0.26s / 106 MB | 0.28s / 109 MB | 0.27s / 110 MB | 0.26s / 103 MB | 0.27s / 111 MB | 0.26s / 113 MB | 0.25s / 102 MB | 0.27s / 109 MB |
| Rust | `rustc -O` | 0.35s / 181 MB | 0.36s / 178 MB | 0.31s / 182 MB | 0.20s / 174 MB | 0.33s / 194 MB | 0.18s / 174 MB | 0.20s / 177 MB | 0.20s / 175 MB |
| Kotlin | `kotlinc` | 1.25s / 422 MB | 1.24s / 408 MB | 1.16s / 404 MB | 1.17s / 414 MB | 1.11s / 417 MB | 1.22s / 419 MB | 1.28s / 417 MB | 1.18s / 430 MB |
| **Spec** | `bin/spec --release` | **2.23s / 98 MB** | **2.22s / 98 MB** | **2.16s / 97 MB** | **2.07s / 96 MB** | **2.01s / 96 MB** | **2.04s / 97 MB** | **2.12s / 98 MB** | **2.00s / 95 MB** |

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI Max+ 392, Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK 25, `kotlinc`, Node.js v24.19.0, CPython 3.14.8, CRuby 3.3.8 (without YJIT), Spec (`--release`).
- **Striped execution:** Each suite runs 3 interleaved rounds (`Round 1`: all languages, `Round 2`: all languages, `Round 3`: all languages) rather than grouping consecutive runs of the same language, mitigating thermal/turbo-boost drift.
- **Measurement:** Every run is measured in an isolated child process by [`support/benchmarks/Measure.spec`](support/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**.
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; reported throughput reflects the measured round only.
- **Reproduce locally:** Run `./support/run_benchmarks.sh` (or `SUITE=<name> ./support/run_benchmarks.sh` for a single suite) to regenerate all results under `/tmp/spec-bench/`.
