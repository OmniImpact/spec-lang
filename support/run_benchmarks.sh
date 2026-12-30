#!/usr/bin/env bash
# =============================================================================
# Spec Cross-Language Performance Benchmark Runner (Striped Execution)
#
# Runs 8 workloads across every available language (C, C++, Rust, Go, Java,
# Kotlin, Node.js, Python, Ruby, Spec), measuring both COMPILE and EXECUTION:
#
#   1. mc_pi         — tight numeric compute (1T & PAR threads)
#   2. binary_trees  — object allocation / recursion / ARC vs GC (1T & PAR)
#   3. word_freq     — string formatting, splitting, and hash-map churn
#   4. poly_dispatch — polymorphic virtual/vtable dispatch
#   5. channel_pipe  — multi-producer single-consumer cross-thread channels
#   6. sort_array    — in-place quicksort with comparator closures
#   7. nbody         — mutable object fields & gravitational FP simulation
#   8. closure_pipe  — capturing closures + filter/map/reduce pipeline
#
# Execution is STRIPED across languages (Round 1: all langs, Round 2: all
# langs, Round 3: all langs) so thermal/turbo changes affect every language
# equally. Missing toolchains are skipped with a notice, not fatal.
#
# Usage:  support/run_benchmarks.sh
# Env:    RUNS=3 PAR=8 SUITE=all SPEC_BENCH_OUT=/tmp/spec-bench
#         GO=<path> KOTLINC=<path> JAVAC=<path>
# =============================================================================
set -u

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BENCH="$SCRIPT_DIR/benchmarks"
OUT="${SPEC_BENCH_OUT:-/tmp/spec-bench}"
RUNS="${RUNS:-3}"
PAR="${PAR:-8}"
SUITE="${SUITE:-all}"

# Problem sizes (compiled vs interpreted lane)
P_COMP=1000000000
P_INT=20000000
BT_DEPTH_COMP=18
BT_DEPTH_INT=14
WF_COMP=4000000
WF_INT=200000
PD_COMP=20000
PD_INT=500
CP_COMP=3000000
CP_INT=100000
SA_COMP=4000000
SA_INT=200000
NB_COMP=10000000
NB_INT=200000
CL_COMP=20000000
CL_INT=200000

mkdir -p "$OUT" "$OUT/classes"
BUILDS="$OUT/builds.csv"
: > "$BUILDS"

want_suite() { [ "$SUITE" = "all" ] || [ "$SUITE" = "$1" ]; }
have() { command -v "$1" >/dev/null 2>&1; }

# Suppress benign JDK 24+ native-access / Unsafe deprecation noise from kotlinc.
if [ -z "${JAVA_OPTS:-}" ]; then
	export JAVA_OPTS="-Xmx256M -Xms32M --enable-native-access=ALL-UNNAMED --sun-misc-unsafe-memory-access=allow"
fi

# Toolchain discovery: PATH first, env overrides for out-of-tree installs.
GO_BIN="${GO:-go}"
KOTLINC_BIN="${KOTLINC:-kotlinc}"
JAVAC="${JAVAC:-}"
if [ -z "$JAVAC" ] && have java; then
	JH="$(java -XshowSettings:properties -version 2>&1 | awk '/java.home/ {print $3}')"
	[ -n "$JH" ] && [ -x "$JH/bin/javac" ] && JAVAC="$JH/bin/javac"
fi

# Build the pure-Spec measurement wrapper (Measure.spec -> $OUT/measure).
MEASURE="$OUT/measure"
if [ -x "$ROOT/bin/spec" ]; then
	if ! "$ROOT/bin/spec" --plugin specobj --plugin specstruct --quiet -i "$BENCH/Measure.spec" -o "$MEASURE"; then
		echo "FATAL: failed to build $BENCH/Measure.spec" >&2
		exit 1
	fi
else
	echo "FATAL: $ROOT/bin/spec not found (run ./bootstrap.sh first)" >&2
	exit 1
fi

measure_step() {
	local label="$1"; shift
	local out errf w c r rc
	errf="$OUT/step.err"
	out="$("$MEASURE" "$@" 2>"$errf")"
	w="$(awk '/__MEASURE__/ {split($2,a,"="); print a[2]}' <<< "$out")"
	c="$(awk '/__MEASURE__/ {split($3,a,"="); print a[2]}' <<< "$out")"
	r="$(awk '/__MEASURE__/ {split($4,a,"="); print a[2]}' <<< "$out")"
	rc="$(awk '/__MEASURE__/ {split($5,a,"="); print a[2]}' <<< "$out")"
	if [ "$rc" != "0" ]; then
		echo "  [FAIL] $label: build command exited $rc — no datapoint recorded"
		[ -s "$errf" ] && tail -5 "$errf" | sed 's/^/      /'
		[ -n "$out" ] && printf '%s\n' "$out" | grep -v '__MEASURE__' | tail -5 | sed 's/^/      /'
		return 1
	fi
	printf '%s,%s,%s,%s\n' "$label" "$w" "$c" "$r"
}

# run_one CSV ROUND LANG THREADS SIZE -- cmd...
run_one() {
	local csv="$1" r="$2" lang="$3" threads="$4" size="$5"; shift 5
	local out rate wall cpu rss rc
	out="$("$MEASURE" "$@")"
	rate="$(grep -o 'rate=[0-9.e+-]*' <<< "$out" | head -1 | cut -d= -f2)"
	if [ -z "$rate" ]; then
		rate="$(grep -oE 'Throughput: [0-9]+' <<< "$out" | head -1 | awk '{print $2}')"
	fi
	if [ -z "$rate" ]; then
		rate="$(grep -oE '[0-9]+ pts/sec' <<< "$out" | head -1 | awk '{print $1}')"
	fi
	wall="$(awk '/__MEASURE__/ {split($2,a,"="); print a[2]}' <<< "$out")"
	cpu="$(awk '/__MEASURE__/ {split($3,a,"="); print a[2]}' <<< "$out")"
	rss="$(awk '/__MEASURE__/ {split($4,a,"="); print a[2]}' <<< "$out")"
	rc="$(awk '/__MEASURE__/ {split($5,a,"="); print a[2]}' <<< "$out")"
	if [ "$rc" != "0" ] || [ -z "$rate" ]; then
		echo "  [$lang t=$threads r=$r] FAIL (exit=$rc rate=${rate:-none})"
		echo "$lang,$threads,$size,$r,FAIL,,," >> "$csv"
		return
	fi
	echo "$lang,$threads,$size,$r,$wall,$cpu,$rss,$rate" >> "$csv"
	printf '  %-11s (t=%s r=%s) rate=%-12s wall=%ss  cpu=%ss  rss=%sKB\n' "$lang" "$threads" "$r" "$rate" "$wall" "$cpu" "$rss"
}

print_medians() {
	local csv="$1" title="$2" unit="$3" multi="$4"
	echo ""
	echo "== $title Medians ($unit | wall s | cpu% | peak RSS KB) =="
	python3 - "$csv" "$PAR" "$unit" "$multi" <<'PYEOF'
import statistics, sys

csv_path, par, unit, multi = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4] == "1"
groups = {}
for line in open(csv_path):
    parts = line.strip().split(',')
    if len(parts) < 8:
        continue
    lang, threads, _size, _run, wall, cpu, rss, rate = parts[:8]
    try:
        groups.setdefault((lang, int(threads)), []).append(
            (float(wall), float(cpu), float(rss), float(rate)))
    except ValueError:
        continue

def med(lang, threads):
    rows = groups.get((lang, threads))
    if not rows:
        return None
    return tuple(statistics.median(r[i] for r in rows) for i in range(4))

order = ['c', 'c32', 'cpp', 'rust', 'go', 'java', 'kotlin', 'node',
         'python', 'python-jit', 'ruby', 'spec']
if multi:
    print(f"{'language':<12} {'thr':>3} {'rate ' + unit:>16} {'x C':>6} {'x Spec':>7} {'wall_s':>8} {'cpu%':>6} {'rss_kb':>8}")
else:
    print(f"{'language':<12} {'rate ' + unit:>16} {'x C':>6} {'x Spec':>7} {'wall_s':>8} {'cpu%':>6} {'rss_kb':>8}")

for lang in order:
    thr_list = [1, par] if (multi and lang not in ('c32', 'python', 'python-jit', 'ruby')) else [1]
    for threads in thr_list:
        m = med(lang, threads)
        if not m:
            continue
        w, c, rss, rate = m
        anchor = med('c', threads)
        specref = med('spec', threads)
        xc = rate / anchor[3] if anchor else 0.0
        xs = rate / specref[3] if specref else 0.0
        cpupct = 100.0 * c / w if w else 0.0
        if multi:
            print(f"{lang:<12} {threads:>3} {rate:>16.4e} {xc:>6.2f} {xs:>7.2f} {w:>8.3f} {cpupct:>5.0f}% {rss:>8.0f}")
        else:
            print(f"{lang:<12} {rate:>16.4e} {xc:>6.2f} {xs:>7.2f} {w:>8.3f} {cpupct:>5.0f}% {rss:>8.0f}")
PYEOF
}

# Build helper for single-threaded suites.
# build_st_suite KEY PREFIX SPEC_FILE C_EXTRA_FLAGS
build_st_suite() {
	local key="$1" pfx="$2" specfile="$3" cflags="$4"
	: > "$OUT/results_${pfx}.csv"
	echo ""
	echo "== Building $key =="
	have gcc && measure_step "${pfx}_c" gcc -O2 "$BENCH/${pfx}.c" -o "$OUT/${pfx}_c" $cflags | tee -a "$BUILDS"
	have g++ && measure_step "${pfx}_cpp" g++ -O2 -std=c++17 "$BENCH/${pfx}.cpp" -o "$OUT/${pfx}_cpp" $cflags | tee -a "$BUILDS"
	have rustc && measure_step "${pfx}_rust" rustc -O "$BENCH/${pfx}.rs" -o "$OUT/${pfx}_rs" | tee -a "$BUILDS"
	if [ -x "$GO_BIN" ] || have go; then
		(cd "$BENCH" && GOTOOLCHAIN=local measure_step "${pfx}_go" "$GO_BIN" build -o "$OUT/${pfx}_go" "${pfx}.go") | tee -a "$BUILDS"
	fi
	if have java && [ -n "$JAVAC" ]; then
		measure_step "${pfx}_java" "$JAVAC" -d "$OUT/classes" "$BENCH/${pfx}.java" | tee -a "$BUILDS"
	fi
	if [ -e "$KOTLINC_BIN" ] || have kotlinc; then
		measure_step "${pfx}_kotlin" "$KOTLINC_BIN" "$BENCH/${pfx}.kt" -include-runtime -d "$OUT/${pfx}_kt.jar" | tee -a "$BUILDS"
	fi
	if [ -x "$ROOT/bin/spec" ]; then
		measure_step "${pfx}_spec" "$ROOT/bin/spec" --plugin specobj --plugin specstruct -O 2 --lto --quiet -i "$BENCH/${specfile}" -o "$OUT/${pfx}_spec" | tee -a "$BUILDS"
	fi
}

# One striped round for a single-threaded suite.
# run_st_round ROUND KEY PREFIX JAVA_CLASS COMP_N INT_N
run_st_round() {
	local r="$1" key="$2" pfx="$3" jcls="$4" comp_n="$5" int_n="$6"
	local csv="$OUT/results_${pfx}.csv"
	echo "  -- $key (round $r/$RUNS) --"
	[ -x "$OUT/${pfx}_c" ] && run_one "$csv" "$r" c 1 "$comp_n" "$OUT/${pfx}_c" "$comp_n"
	[ -x "$OUT/${pfx}_cpp" ] && run_one "$csv" "$r" cpp 1 "$comp_n" "$OUT/${pfx}_cpp" "$comp_n"
	[ -x "$OUT/${pfx}_rs" ] && run_one "$csv" "$r" rust 1 "$comp_n" "$OUT/${pfx}_rs" "$comp_n"
	[ -x "$OUT/${pfx}_go" ] && run_one "$csv" "$r" go 1 "$comp_n" "$OUT/${pfx}_go" "$comp_n"
	if have java && [ -n "$JAVAC" ]; then
		run_one "$csv" "$r" java 1 "$comp_n" java -cp "$OUT/classes" "$jcls" "$comp_n"
	fi
	[ -f "$OUT/${pfx}_kt.jar" ] && run_one "$csv" "$r" kotlin 1 "$comp_n" java -jar "$OUT/${pfx}_kt.jar" "$comp_n"
	if have node; then
		local node_n="$comp_n"
		[ "$pfx" = "cp" ] && node_n="$int_n"
		run_one "$csv" "$r" node 1 "$node_n" node "$BENCH/${pfx}.js" "$node_n"
	fi
	have python3 && run_one "$csv" "$r" python 1 "$int_n" python3 "$BENCH/${pfx}.py" "$int_n"
	have ruby && run_one "$csv" "$r" ruby 1 "$int_n" ruby "$BENCH/${pfx}.rb" "$int_n"
	[ -x "$OUT/${pfx}_spec" ] && run_one "$csv" "$r" spec 1 "$comp_n" "$OUT/${pfx}_spec" "$comp_n"
}

build_mc_pi() {
	: > "$OUT/results.csv"
	echo ""
	echo "== Building mc_pi =="
	have gcc && measure_step c gcc -O2 "$BENCH/mc_pi.c" -o "$OUT/mc_pi_c" -pthread -lm | tee -a "$BUILDS"
	have gcc && measure_step c32 gcc -O2 "$BENCH/mc_pi32.c" -o "$OUT/mc_pi_c32" -pthread -lm | tee -a "$BUILDS"
	have g++ && measure_step cpp g++ -O2 -std=c++17 "$BENCH/mc_pi.cpp" -o "$OUT/mc_pi_cpp" -pthread | tee -a "$BUILDS"
	have rustc && measure_step rust rustc -O "$BENCH/mc_pi.rs" -o "$OUT/mc_pi_rs" | tee -a "$BUILDS"
	if [ -x "$GO_BIN" ] || have go; then
		(cd "$BENCH" && GOTOOLCHAIN=local measure_step go "$GO_BIN" build -o "$OUT/mc_pi_go" mc_pi.go) | tee -a "$BUILDS"
	fi
	if have java && [ -n "$JAVAC" ]; then
		measure_step java "$JAVAC" -d "$OUT/classes" "$BENCH/mc_pi.java" | tee -a "$BUILDS"
	fi
	if [ -e "$KOTLINC_BIN" ] || have kotlinc; then
		measure_step kotlin "$KOTLINC_BIN" "$BENCH/mc_pi.kt" -include-runtime -d "$OUT/mc_pi_kt.jar" | tee -a "$BUILDS"
	fi
	if [ -x "$ROOT/bin/spec" ]; then
		measure_step spec "$ROOT/bin/spec" --plugin specobj --plugin specstruct -O 2 --lto --quiet -i "$BENCH/McPi.spec" -o "$OUT/spec_pi" | tee -a "$BUILDS"
	fi
}

run_mc_pi_round() {
	local r="$1" csv="$OUT/results.csv"
	echo "  -- mc_pi (round $r/$RUNS) --"
	[ -x "$OUT/mc_pi_c" ] && { run_one "$csv" "$r" c 1 "$P_COMP" "$OUT/mc_pi_c" 1 "$P_COMP"; run_one "$csv" "$r" c "$PAR" "$P_COMP" "$OUT/mc_pi_c" "$PAR" "$P_COMP"; }
	[ -x "$OUT/mc_pi_c32" ] && run_one "$csv" "$r" c32 1 "$P_COMP" "$OUT/mc_pi_c32" 1 "$P_COMP"
	[ -x "$OUT/mc_pi_cpp" ] && { run_one "$csv" "$r" cpp 1 "$P_COMP" "$OUT/mc_pi_cpp" 1 "$P_COMP"; run_one "$csv" "$r" cpp "$PAR" "$P_COMP" "$OUT/mc_pi_cpp" "$PAR" "$P_COMP"; }
	[ -x "$OUT/mc_pi_rs" ] && { run_one "$csv" "$r" rust 1 "$P_COMP" "$OUT/mc_pi_rs" 1 "$P_COMP"; run_one "$csv" "$r" rust "$PAR" "$P_COMP" "$OUT/mc_pi_rs" "$PAR" "$P_COMP"; }
	[ -x "$OUT/mc_pi_go" ] && { run_one "$csv" "$r" go 1 "$P_COMP" "$OUT/mc_pi_go" 1 "$P_COMP"; run_one "$csv" "$r" go "$PAR" "$P_COMP" "$OUT/mc_pi_go" "$PAR" "$P_COMP"; }
	if have java && [ -n "$JAVAC" ]; then
		run_one "$csv" "$r" java 1 "$P_COMP" java -cp "$OUT/classes" McPi 1 "$P_COMP"
		run_one "$csv" "$r" java "$PAR" "$P_COMP" java -cp "$OUT/classes" McPi "$PAR" "$P_COMP"
	fi
	[ -f "$OUT/mc_pi_kt.jar" ] && { run_one "$csv" "$r" kotlin 1 "$P_COMP" java -jar "$OUT/mc_pi_kt.jar" 1 "$P_COMP"; run_one "$csv" "$r" kotlin "$PAR" "$P_COMP" java -jar "$OUT/mc_pi_kt.jar" "$PAR" "$P_COMP"; }
	have node && { run_one "$csv" "$r" node 1 "$P_COMP" node "$BENCH/mc_pi.js" 1 "$P_COMP"; run_one "$csv" "$r" node "$PAR" "$P_COMP" node "$BENCH/mc_pi.js" "$PAR" "$P_COMP"; }
	if have python3; then
		run_one "$csv" "$r" python 1 "$P_INT" python3 "$BENCH/mc_pi.py" 1 "$P_INT"
		run_one "$csv" "$r" python-jit 1 "$P_INT" env PYTHON_JIT=1 python3 "$BENCH/mc_pi.py" 1 "$P_INT"
	fi
	have ruby && run_one "$csv" "$r" ruby 1 "$P_INT" ruby "$BENCH/mc_pi.rb" 1 "$P_INT"
	[ -x "$OUT/spec_pi" ] && { run_one "$csv" "$r" spec 1 "$P_COMP" "$OUT/spec_pi" 1 "$P_COMP"; run_one "$csv" "$r" spec "$PAR" "$P_COMP" "$OUT/spec_pi" "$PAR" "$P_COMP"; }
}

build_binary_trees() {
	: > "$OUT/results_bt.csv"
	echo ""
	echo "== Building binary_trees =="
	have gcc && measure_step bt_c gcc -O2 "$BENCH/bt.c" -o "$OUT/bt_c" -pthread | tee -a "$BUILDS"
	have g++ && measure_step bt_cpp g++ -O2 -std=c++17 "$BENCH/bt.cpp" -o "$OUT/bt_cpp" -pthread | tee -a "$BUILDS"
	have rustc && measure_step bt_rust rustc -O "$BENCH/bt.rs" -o "$OUT/bt_rs" | tee -a "$BUILDS"
	if [ -x "$GO_BIN" ] || have go; then
		(cd "$BENCH" && GOTOOLCHAIN=local measure_step bt_go "$GO_BIN" build -o "$OUT/bt_go" bt.go) | tee -a "$BUILDS"
	fi
	if have java && [ -n "$JAVAC" ]; then
		measure_step bt_java "$JAVAC" -d "$OUT/classes" "$BENCH/bt.java" | tee -a "$BUILDS"
	fi
	if [ -e "$KOTLINC_BIN" ] || have kotlinc; then
		measure_step bt_kotlin "$KOTLINC_BIN" "$BENCH/bt.kt" -include-runtime -d "$OUT/bt_kt.jar" | tee -a "$BUILDS"
	fi
	if [ -x "$ROOT/bin/spec" ]; then
		measure_step bt_spec "$ROOT/bin/spec" --plugin specobj --plugin specstruct -O 2 --lto --quiet -i "$BENCH/BinaryTrees.spec" -o "$OUT/bt_spec" | tee -a "$BUILDS"
	fi
}

run_binary_trees_round() {
	local r="$1" csv="$OUT/results_bt.csv"
	echo "  -- binary_trees (round $r/$RUNS) --"
	[ -x "$OUT/bt_c" ] && { run_one "$csv" "$r" c 1 "$BT_DEPTH_COMP" "$OUT/bt_c" 1 "$BT_DEPTH_COMP"; run_one "$csv" "$r" c "$PAR" "$BT_DEPTH_COMP" "$OUT/bt_c" "$PAR" "$BT_DEPTH_COMP"; }
	[ -x "$OUT/bt_cpp" ] && { run_one "$csv" "$r" cpp 1 "$BT_DEPTH_COMP" "$OUT/bt_cpp" 1 "$BT_DEPTH_COMP"; run_one "$csv" "$r" cpp "$PAR" "$BT_DEPTH_COMP" "$OUT/bt_cpp" "$PAR" "$BT_DEPTH_COMP"; }
	[ -x "$OUT/bt_rs" ] && { run_one "$csv" "$r" rust 1 "$BT_DEPTH_COMP" "$OUT/bt_rs" 1 "$BT_DEPTH_COMP"; run_one "$csv" "$r" rust "$PAR" "$BT_DEPTH_COMP" "$OUT/bt_rs" "$PAR" "$BT_DEPTH_COMP"; }
	[ -x "$OUT/bt_go" ] && { run_one "$csv" "$r" go 1 "$BT_DEPTH_COMP" "$OUT/bt_go" 1 "$BT_DEPTH_COMP"; run_one "$csv" "$r" go "$PAR" "$BT_DEPTH_COMP" "$OUT/bt_go" "$PAR" "$BT_DEPTH_COMP"; }
	if have java && [ -n "$JAVAC" ]; then
		run_one "$csv" "$r" java 1 "$BT_DEPTH_COMP" java -cp "$OUT/classes" BinaryTrees 1 "$BT_DEPTH_COMP"
		run_one "$csv" "$r" java "$PAR" "$BT_DEPTH_COMP" java -cp "$OUT/classes" BinaryTrees "$PAR" "$BT_DEPTH_COMP"
	fi
	[ -f "$OUT/bt_kt.jar" ] && { run_one "$csv" "$r" kotlin 1 "$BT_DEPTH_COMP" java -jar "$OUT/bt_kt.jar" 1 "$BT_DEPTH_COMP"; run_one "$csv" "$r" kotlin "$PAR" "$BT_DEPTH_COMP" java -jar "$OUT/bt_kt.jar" "$PAR" "$BT_DEPTH_COMP"; }
	have node && { run_one "$csv" "$r" node 1 "$BT_DEPTH_COMP" node "$BENCH/bt.js" 1 "$BT_DEPTH_COMP"; run_one "$csv" "$r" node "$PAR" "$BT_DEPTH_COMP" node "$BENCH/bt.js" "$PAR" "$BT_DEPTH_COMP"; }
	have python3 && run_one "$csv" "$r" python 1 "$BT_DEPTH_INT" python3 "$BENCH/bt.py" 1 "$BT_DEPTH_INT"
	have ruby && run_one "$csv" "$r" ruby 1 "$BT_DEPTH_INT" ruby "$BENCH/bt.rb" 1 "$BT_DEPTH_INT"
	[ -x "$OUT/bt_spec" ] && { run_one "$csv" "$r" spec 1 "$BT_DEPTH_COMP" "$OUT/bt_spec" 1 "$BT_DEPTH_COMP"; run_one "$csv" "$r" spec "$PAR" "$BT_DEPTH_COMP" "$OUT/bt_spec" "$PAR" "$BT_DEPTH_COMP"; }
}

echo "== Spec cross-language benchmark runner (build-all, then globally striped) =="
echo "   runs per config: $RUNS   parallel fan-out: $PAR threads   suite: $SUITE"
echo "   output: $OUT"

# =============================================================================
# Phase 1: Compile all requested suites upfront
# =============================================================================
echo ""
echo "=================================================="
echo " Phase 1: Building all benchmarks"
echo "=================================================="
want_suite mc_pi         && build_mc_pi
want_suite binary_trees  && build_binary_trees
want_suite word_freq     && build_st_suite word_freq     wf WordFreq.spec     ""
want_suite poly_dispatch && build_st_suite poly_dispatch pd PolyDispatch.spec ""
want_suite channel_pipe  && build_st_suite channel_pipe  cp ChannelPipe.spec  "-pthread"
want_suite sort_array    && build_st_suite sort_array    sa SortArray.spec    ""
want_suite nbody         && build_st_suite nbody         nb NBody.spec        "-lm"
want_suite closure_pipe  && build_st_suite closure_pipe  cl ClosurePipe.spec  ""

# =============================================================================
# Phase 2: Globally striped execution (Round 1..RUNS across all suites & langs)
# =============================================================================
echo ""
echo "=================================================="
echo " Phase 2: Running all benchmarks (striped across $RUNS rounds)"
echo "=================================================="
for ((r = 1; r <= RUNS; r++)); do
	echo ""
	echo "== Global Round $r/$RUNS =="
	want_suite mc_pi         && run_mc_pi_round "$r"
	want_suite binary_trees  && run_binary_trees_round "$r"
	want_suite word_freq     && run_st_round "$r" word_freq     wf WordFreq     "$WF_COMP" "$WF_INT"
	want_suite poly_dispatch && run_st_round "$r" poly_dispatch pd PolyDispatch "$PD_COMP" "$PD_INT"
	want_suite channel_pipe  && run_st_round "$r" channel_pipe  cp ChannelPipe  "$CP_COMP" "$CP_INT"
	want_suite sort_array    && run_st_round "$r" sort_array    sa SortArray    "$SA_COMP" "$SA_INT"
	want_suite nbody         && run_st_round "$r" nbody         nb NBody        "$NB_COMP" "$NB_INT"
	want_suite closure_pipe  && run_st_round "$r" closure_pipe  cl ClosurePipe  "$CL_COMP" "$CL_INT"
done

# =============================================================================
# Phase 3: Summary medians & build timings
# =============================================================================
want_suite mc_pi         && print_medians "$OUT/results.csv"    "mc_pi"         "pts/s"   1
want_suite binary_trees  && print_medians "$OUT/results_bt.csv" "binary_trees"  "nodes/s" 1
want_suite word_freq     && print_medians "$OUT/results_wf.csv" "word_freq"     "lines/s" 0
want_suite poly_dispatch && print_medians "$OUT/results_pd.csv" "poly_dispatch" "calls/s" 0
want_suite channel_pipe  && print_medians "$OUT/results_cp.csv" "channel_pipe"  "msgs/s"  0
want_suite sort_array    && print_medians "$OUT/results_sa.csv" "sort_array"    "items/s" 0
want_suite nbody         && print_medians "$OUT/results_nb.csv" "nbody"         "steps/s" 0
want_suite closure_pipe  && print_medians "$OUT/results_cl.csv" "closure_pipe"  "items/s" 0

echo ""
echo "== Build summary (wall s | cpu s | peak RSS KB) =="
if [ -s "$BUILDS" ]; then
	awk -F, 'NF >= 4 && $2 != "" { printf "  %-12s wall=%-8s cpu=%-8s rss=%s KB\n", $1, $2, $3, $4 }' "$BUILDS"
fi
