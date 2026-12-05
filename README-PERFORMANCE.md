# Spec Performance

A reproducible cross-language benchmark comparing **Spec** against **C, C++, Rust, Go, Java, Kotlin, Python, and Ruby** across three distinct workloads: numeric compute, object allocation & recursion, and string/hash-map processing.

All benchmark sources and the measurement harness live in [`utilities/benchmarks/`](utilities/benchmarks/) and can be re-run with [`utilities/run_benchmarks.sh`](utilities/run_benchmarks.sh).

---

## At a Glance

| Workload | What It Tests | Spec Result | Peak Memory | vs. C | vs. Other Languages |
|---|---|---|---|---|---|
| **`mc_pi`** (1 thread) | Tight numeric loop | **155.8M pts/s** (`1.29s`) | **3.7 MB** | **1.00× C** | Parity with C, C++, Rust, Go, JVM |
| **`mc_pi`** (8 threads) | Parallel compute | **885.0M pts/s** (`0.23s`) | **3.7 MB** | **0.94× C** | Faster than C++ & Rust; ~600× Python |
| **`binary_trees`** (1 thread) | Allocation & recursion | **35.7M nodes/s** (`1.93s`) | **68.1 MB** | **0.97× C** | **1.18× C++**, **1.39× Rust** |
| **`binary_trees`** (8 threads) | Parallel allocation | **93.1M nodes/s** (`0.75s`) | **182.8 MB** | **1.04× C** | **Faster than C, C++, and Rust** |
| **`word_freq`** (1 thread) | Strings & hash maps | **2.02M lines/s** (`0.50s`) | **2.8 MB** | **0.59× C** | **4.2× Python/Ruby**; ~67× less RAM than JVM |

### Key Takeaways

- **Native-tier compute:** In tight numeric loops (`mc_pi`), Spec runs at parity with C, C++, Rust, Go, and the JVM on both 1 and 8 threads while using under 4 MB of RAM.
- **Fast, predictable memory management:** Spec uses deterministic reference counting (ARC) backed by a thread-local slab allocator—no stop-the-world GC pauses. On `binary_trees`, it outperforms C++ and Rust on both 1 and 8 threads and edges past C at 8 threads, while using 3×–6× less memory than the JVM.
- **Lean string & map workloads:** On `word_freq`, Spec processes over 2 million lines/sec in 2.8 MB of RAM—matching C and Rust's memory footprint and finishing in roughly the same wall time as Java (`0.49s`) and faster than Kotlin (`0.55s`) without JVM warm-up or memory overhead.
- **Compile times:** Small standalone programs (`binary_trees`, `word_freq`) build in **~3.6–3.9s** using ~106 MB RSS. Larger programs importing full UI frameworks (`CleoPi`) build in **~11.0s**.

---

## 1. Numeric Compute — `mc_pi`

Estimates π by sampling 200M random points in the unit square (20M for Python/Ruby) using an identical xorshift64 loop across all compiled languages.

### Single-Threaded (1 thread)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Go | 164,350,000 | 1.05× | 1.220 | 100% | 1.5 MB |
| Java (C2 JIT) | 164,340,000 | 1.05× | 2.219 | 102% | 46.6 MB |
| Rust | 164,190,000 | 1.05× | 1.220 | 100% | 2.5 MB |
| Kotlin (JVM) | 164,070,000 | 1.05× | 2.231 | 103% | 46.8 MB |
| C++ | 162,900,000 | 1.04× | 1.230 | 100% | 4.3 MB |
| C (anchor) | 156,240,000 | 1.00× | 1.282 | 100% | 2.0 MB |
| **Spec** | **155,760,000** | **1.00×** | **1.288** | **100%** | **3.7 MB** |
| Ruby 3.3 (no YJIT) | 2,230,900 | 0.014× | 9.054 | 100% | 19.4 MB |
| Python 3.14 (JIT) | 1,515,400 | 0.010× | 13.225 | 100% | 10.8 MB |
| Python 3.14 | 1,439,900 | 0.009× | 13.910 | 100% | 10.5 MB |

### Multi-Threaded (8 threads)

| Language | Rate (pts/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 995,020,000 | 1.06× | 0.504 | 639% | 47.6 MB |
| Java (C2 JIT) | 943,400,000 | 1.01× | 0.514 | 627% | 46.9 MB |
| C (anchor) | 937,310,000 | 1.00× | 0.215 | 680% | 2.1 MB |
| Go | 930,870,000 | 0.99× | 0.217 | 696% | 1.6 MB |
| **Spec** | **884,960,000** | **0.94×** | **0.229** | **680%** | **3.7 MB** |
| C++ | 881,830,000 | 0.94× | 0.229 | 668% | 4.4 MB |
| Rust | 867,700,000 | 0.93× | 0.232 | 662% | 2.5 MB |

---

## 2. Allocation & Recursion — `binary_trees`

Allocates, traverses, and frees binary trees up to depth 18 (depth 14 for Python/Ruby), measuring small-object allocation and reclamation throughput.

### Single-Threaded (1 thread)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 153,210,000 | 4.16× | 0.564 | 140% | 430.2 MB |
| Java (C2 JIT) | 151,510,000 | 4.11× | 0.559 | 130% | 413.8 MB |
| Go | 44,524,000 | 1.21× | 1.539 | 266% | 34.6 MB |
| C (anchor) | 36,857,000 | 1.00× | 1.859 | 100% | 33.8 MB |
| **Spec** | **35,720,000** | **0.97×** | **1.929** | **100%** | **68.1 MB** |
| C++ | 30,210,000 | 0.82× | 2.278 | 100% | 36.1 MB |
| Rust | 25,658,000 | 0.70× | 2.677 | 100% | 34.3 MB |
| Python 3.14 | 4,515,100 | 0.12× | 0.734 | 100% | 13.5 MB |
| Ruby 3.3 (no YJIT) | 3,560,100 | 0.10× | 0.985 | 99% | 22.9 MB |

### Multi-Threaded (8 threads)

| Language | Rate (nodes/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| Kotlin (JVM) | 379,620,000 | 4.22× | 0.303 | 524% | 563.8 MB |
| Java (C2 JIT) | 339,960,000 | 3.78× | 0.314 | 525% | 551.5 MB |
| Go | 139,850,000 | 1.56× | 0.500 | 931% | 112.3 MB |
| **Spec** | **93,096,000** | **1.04×** | **0.748** | **624%** | **182.8 MB** |
| C (anchor) | 89,928,000 | 1.00× | 0.764 | 637% | 161.0 MB |
| C++ | 86,266,000 | 0.96× | 0.815 | 638% | 163.6 MB |
| Rust | 82,853,000 | 0.92× | 0.846 | 643% | 145.7 MB |

*Note: Tracing GCs (JVM, Go) excel at bulk short-lived tree churn because bump-pointer allocation avoids per-node frees at the cost of higher memory usage (414–564 MB on JVM). Among non-GC languages with deterministic deallocation (C, C++, Rust, Spec), Spec leads at 8 threads and is right behind C at 1 thread.*

---

## 3. Strings & Hash Maps — `word_freq`

Generates, splits, parses, and counts 1,000,000 structured log lines in a hash map (200,000 lines for Python/Ruby), single-threaded.

| Language | Rate (lines/s) | vs. C | Wall (s) | CPU Util | Peak RSS |
|---|---|---|---|---|---|
| C++ | 3,682,700 | 1.07× | 0.274 | 100% | 4.4 MB |
| C (anchor) | 3,438,700 | 1.00× | 0.292 | 100% | 2.2 MB |
| Rust | 3,386,100 | 0.98× | 0.297 | 100% | 2.7 MB |
| Go | 3,196,900 | 0.93× | 0.316 | 107% | 7.1 MB |
| Java (C2 JIT) | 3,003,000 | 0.87× | 0.488 | 208% | 188.3 MB |
| Kotlin (JVM) | 2,666,700 | 0.78× | 0.550 | 197% | 189.3 MB |
| **Spec** | **2,024,300** | **0.59×** | **0.496** | **100%** | **2.8 MB** |
| Ruby 3.3 (no YJIT) | 481,420 | 0.14× | 0.497 | 99% | 19.7 MB |
| Python 3.14 | 477,770 | 0.14× | 0.438 | 100% | 10.9 MB |

---

## 4. Compile Times

Wall time and peak RSS for building each benchmark binary in release mode.

| Language | Compiler | `mc_pi` | `binary_trees` | `word_freq` |
|---|---|---|---|---|
| Go | `go build` | 0.18s / 20.8 MB | 0.06s / 20.8 MB | 0.06s / 20.8 MB |
| C | `gcc -O2` | 0.15s / 31.1 MB | 0.28s / 38.6 MB | 0.13s / 33.2 MB |
| C++ | `g++ -O2` | 0.51s / 71.9 MB | 1.01s / 103.3 MB | 0.69s / 91.3 MB |
| Java | `javac` | 0.76s / 108.4 MB | 0.67s / 109.8 MB | 0.65s / 110.0 MB |
| Rust | `rustc -O` | 1.05s / 181.6 MB | 0.85s / 179.8 MB | 0.74s / 183.9 MB |
| Kotlin | `kotlinc` | 3.30s / 411.8 MB | 2.90s / 411.1 MB | 2.84s / 418.6 MB |
| **Spec** | `bin/spec --release` | **11.04s / 217.8 MB**\* | **3.86s / 105.8 MB** | **3.61s / 106.5 MB** |

*\*`CleoPi.spec` (`mc_pi`) compiles the full `base:cleo` terminal UI library alongside the benchmark loop, whereas `BinaryTrees.spec` and `WordFreq.spec` are standalone programs.*

---

## Methodology & Notes

- **Hardware & OS:** AMD Ryzen AI 7 350 (8 cores / 16 threads), Linux.
- **Toolchains:** `gcc`/`g++` (`-O2`), `rustc` (`-O`), `go`, OpenJDK, `kotlinc`, CPython 3.14, CRuby 3.3 (without YJIT), Spec (`--release`).
- **Measurement:** Every run is measured in an isolated child process by [`utilities/benchmarks/Measure.spec`](utilities/benchmarks/Measure.spec), recording wall time, total CPU time, and peak RSS. All numbers are the **median of 3 measured runs**.
- **JVM wall time:** Java and Kotlin wall times include JVM startup and in-process warm-up; the reported throughput rate reflects the measured round only.
- **Interpreted-lane scaling:** Python and Ruby run smaller problem sizes (20M points for `mc_pi`, depth 14 for `binary_trees`, 200K lines for `word_freq`) and xorshift32 in `mc_pi`; rates are directly comparable.
- **Reproduce locally:** Run `./utilities/run_benchmarks.sh` to regenerate all results under `/tmp/spec-bench/`.
