#!/usr/bin/env bash
# Spec Programming Language - Bootstrap Script
#
# Builds the compiler from the canonical pure-LLVM IR seed (bootstrap/spec.ll.gz,
# bootstrap/sysabi-<os>.ll.gz, and bootstrap/runtime-<os>.ll.gz, decompressed on
# demand with zero C code), and verifies the self-hosting fixed point: the
# freshly built compiler must recompile its own sources to byte-identical LLVM
# IR. Converges over up to three cycles.
#
# Usage:
#   ./bootstrap.sh            Bootstrap compiler (auto-decompressing *.ll.gz)
#   ./bootstrap.sh install    Bootstrap compiler, build specbuild/specinit, and run specinit install
#   ./bootstrap.sh package    Compress bootstrap/{spec,sysabi-*,runtime-*}.ll -> *.ll.gz
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

now_ms() {
	local ts
	ts="$(date +%s%3N 2>/dev/null || true)"
	case "$ts" in
		''|*[!0-9]*) echo "$(( $(date +%s) * 1000 ))" ;;
		*) echo "$ts" ;;
	esac
}

format_elapsed() {
	local ms="$(( $2 - $1 ))"
	if [ "$ms" -lt 0 ]; then ms=0; fi
	local sec="$(( ms / 1000 ))"
	local tenths="$(( (ms % 1000) / 100 ))"
	if [ "$sec" -ge 60 ]; then
		printf '%dm %d.%ds' "$(( sec / 60 ))" "$(( sec % 60 ))" "$tenths"
	else
		printf '%d.%ds' "$sec" "$tenths"
	fi
}

STEP_T0=0
STEP_NUM=0
step_start() {
	STEP_T0="$(now_ms)"
	STEP_NUM=$((STEP_NUM + 1))
	echo "--> ${STEP_NUM}. $1"
	if [ -n "${2:-}" ]; then
		echo "  > $2..."
	fi
}

step_start_titled() {
	STEP_T0="$(now_ms)"
	echo "--> $1"
	if [ -n "${2:-}" ]; then
		echo "  > $2..."
	fi
}

step_cmd() {
	echo "  \$ $*"
}

step_done() {
	echo "  > Completed in $(format_elapsed "$STEP_T0" "$(now_ms)"): $1"
}

BOOTSTRAP_T0="$(now_ms)"

INSTALL_AFTER=0
if [ "${1:-}" = "install" ] || [ "${1:-}" = "--install" ]; then
	INSTALL_AFTER=1
fi

if [ "${1:-}" = "package" ] || [ "${1:-}" = "--package" ]; then
	if [ ! -f "bootstrap/spec.ll" ]; then
		echo "Error: 'bootstrap/spec.ll' not found. Run './bootstrap.sh' first." >&2
		exit 1
	fi
	if ! command -v gzip >/dev/null 2>&1; then
		echo "Error: 'gzip' is required to package bootstrap/spec.ll." >&2
		exit 1
	fi
	step_start "Packaging bootstrap IR seeds" "Compressing spec.ll, sysabi-*.ll, and runtime-*.ll -> *.ll.gz"
	gzip -n -c bootstrap/spec.ll > bootstrap/spec.ll.gz.tmp
	mv bootstrap/spec.ll.gz.tmp bootstrap/spec.ll.gz
	for os_nm in linux macos windows; do
		if [ -f "bootstrap/sysabi-${os_nm}.ll" ]; then
			gzip -n -c "bootstrap/sysabi-${os_nm}.ll" > "bootstrap/sysabi-${os_nm}.ll.gz.tmp"
			mv "bootstrap/sysabi-${os_nm}.ll.gz.tmp" "bootstrap/sysabi-${os_nm}.ll.gz"
		fi
		if [ -f "bootstrap/runtime-${os_nm}.ll" ]; then
			gzip -n -c "bootstrap/runtime-${os_nm}.ll" > "bootstrap/runtime-${os_nm}.ll.gz.tmp"
			mv "bootstrap/runtime-${os_nm}.ll.gz.tmp" "bootstrap/runtime-${os_nm}.ll.gz"
		fi
	done
	step_done "Compressed bootstrap seeds"
	ls -lh bootstrap/spec.ll.gz bootstrap/sysabi-*.ll.gz bootstrap/runtime-*.ll.gz 2>/dev/null || ls -lh bootstrap/spec.ll.gz bootstrap/sysabi-*.ll.gz
	exit 0
fi

echo "=================================================="
echo " Bootstrapping Spec Compiler"
echo "=================================================="

DECOMPRESSED_COUNT=0
if [ ! -f "bootstrap/spec.ll" ] || { [ -f "bootstrap/spec.ll.gz" ] && [ "bootstrap/spec.ll.gz" -nt "bootstrap/spec.ll" ]; }; then
	if [ -f "bootstrap/spec.ll.gz" ]; then
		if ! command -v gzip >/dev/null 2>&1; then
			echo "Error: 'gzip' is required to decompress bootstrap/spec.ll.gz." >&2
			exit 1
		fi
		if [ "$DECOMPRESSED_COUNT" -eq 0 ]; then
			step_start "Decompressing bootstrap IR seeds" "Expanding bootstrap/*.ll.gz -> bootstrap/*.ll"
		fi
		gzip -dc bootstrap/spec.ll.gz > bootstrap/spec.ll.tmp
		mv bootstrap/spec.ll.tmp bootstrap/spec.ll
		DECOMPRESSED_COUNT=$((DECOMPRESSED_COUNT + 1))
	fi
fi
for os_nm in linux macos windows; do
	if [ ! -f "bootstrap/sysabi-${os_nm}.ll" ] || { [ -f "bootstrap/sysabi-${os_nm}.ll.gz" ] && [ "bootstrap/sysabi-${os_nm}.ll.gz" -nt "bootstrap/sysabi-${os_nm}.ll" ]; }; then
		if [ -f "bootstrap/sysabi-${os_nm}.ll.gz" ]; then
			if ! command -v gzip >/dev/null 2>&1; then
				echo "Error: 'gzip' is required to decompress bootstrap/sysabi-${os_nm}.ll.gz." >&2
				exit 1
			fi
			if [ "$DECOMPRESSED_COUNT" -eq 0 ]; then
				step_start "Decompressing bootstrap IR seeds" "Expanding bootstrap/*.ll.gz -> bootstrap/*.ll"
			fi
			gzip -dc "bootstrap/sysabi-${os_nm}.ll.gz" > "bootstrap/sysabi-${os_nm}.ll.tmp"
			mv "bootstrap/sysabi-${os_nm}.ll.tmp" "bootstrap/sysabi-${os_nm}.ll"
			DECOMPRESSED_COUNT=$((DECOMPRESSED_COUNT + 1))
		fi
	fi
	if [ ! -f "bootstrap/runtime-${os_nm}.ll" ] || { [ -f "bootstrap/runtime-${os_nm}.ll.gz" ] && [ "bootstrap/runtime-${os_nm}.ll.gz" -nt "bootstrap/runtime-${os_nm}.ll" ]; }; then
		if [ -f "bootstrap/runtime-${os_nm}.ll.gz" ]; then
			if ! command -v gzip >/dev/null 2>&1; then
				echo "Error: 'gzip' is required to decompress bootstrap/runtime-${os_nm}.ll.gz." >&2
				exit 1
			fi
			if [ "$DECOMPRESSED_COUNT" -eq 0 ]; then
				step_start "Decompressing bootstrap IR seeds" "Expanding bootstrap/*.ll.gz -> bootstrap/*.ll"
			fi
			gzip -dc "bootstrap/runtime-${os_nm}.ll.gz" > "bootstrap/runtime-${os_nm}.ll.tmp"
			mv "bootstrap/runtime-${os_nm}.ll.tmp" "bootstrap/runtime-${os_nm}.ll"
			DECOMPRESSED_COUNT=$((DECOMPRESSED_COUNT + 1))
		fi
	fi
done
if [ "$DECOMPRESSED_COUNT" -gt 0 ]; then
	step_done "Decompressed ${DECOMPRESSED_COUNT} seed file(s)"
fi

if [ ! -f "bootstrap/spec.ll" ]; then
	echo "Error: Canonical bootstrap seed 'bootstrap/spec.ll(.gz)' not found." >&2
	exit 1
fi

CLANG_BIN="${CLANG:-clang}"
DRIVER="compiler/src/base/compiler/driver/Driver.spec"

EXTRA_LIBS=""
HOST_OS="linux"
OS_NAME="$(uname -s)"
case "$OS_NAME" in
	MINGW*|MSYS*|CYGWIN*)
		HOST_OS="windows"
		CUR_DRIVE="$(pwd | cut -d/ -f2)"
		mkdir -p "/${CUR_DRIVE}/tmp" /tmp /c/tmp /d/tmp 2>/dev/null || true
		if command -v mount >/dev/null 2>&1; then
			mount -f "/${CUR_DRIVE}/tmp" /tmp 2>/dev/null || true
		fi
		EXTRA_LIBS="-lws2_32 -lwinmm -lpsapi -luser32 -lgdi32 -lshell32 -Wl,-Bstatic,-lpthread,-Bdynamic"
		;;
	Darwin*)
		HOST_OS="macos"
		EXTRA_LIBS=""
		;;
	Linux*)
		HOST_OS="linux"
		EXTRA_LIBS="-ldl -no-pie"
		;;
esac

suggest_install() {
	echo "" >&2
	echo "Suggested installation:" >&2
	case "$OS_NAME" in
		Linux*)
			if command -v apt-get >/dev/null 2>&1; then
				echo "  sudo apt-get update && sudo apt-get install -y clang libc6-dev diffutils" >&2
			elif command -v dnf >/dev/null 2>&1; then
				echo "  sudo dnf install -y clang glibc-devel diffutils" >&2
			elif command -v yum >/dev/null 2>&1; then
				echo "  sudo yum install -y clang glibc-devel diffutils" >&2
			elif command -v pacman >/dev/null 2>&1; then
				echo "  sudo pacman -S --needed clang base-devel diffutils" >&2
			elif command -v zypper >/dev/null 2>&1; then
				echo "  sudo zypper install -y clang glibc-devel diffutils" >&2
			elif command -v apk >/dev/null 2>&1; then
				echo "  sudo apk add clang musl-dev diffutils" >&2
			else
				echo "  Install 'clang', C development headers/libraries (libc/pthread), and 'diffutils' using your distribution's package manager." >&2
			fi
			;;
		Darwin*)
			echo "  xcode-select --install" >&2
			echo "  # Or with Homebrew: brew install llvm diffutils" >&2
			;;
		MINGW*|MSYS*|CYGWIN*)
			if command -v pacman >/dev/null 2>&1; then
				echo "  pacman -S --needed mingw-w64-ucrt-x86_64-clang mingw-w64-ucrt-x86_64-gcc-libs diffutils" >&2
				echo "  # Recommended for specdbg/cleodbg DAP debugging and building third_party/ffmpeg from source:" >&2
				echo "  pacman -S --needed mingw-w64-ucrt-x86_64-lldb mingw-w64-ucrt-x86_64-gdb make" >&2
				echo "  # (Or mingw-w64-x86_64-clang / -lldb / -gdb if using the MINGW64 environment)" >&2
			else
				echo "  Install MSYS2 (https://www.msys2.org/) and run inside an MSYS2/MINGW64/UCRT64 shell:" >&2
				echo "    pacman -S --needed mingw-w64-ucrt-x86_64-clang diffutils make mingw-w64-ucrt-x86_64-lldb mingw-w64-ucrt-x86_64-gdb" >&2
			fi
			;;
		*)
			echo "  Install '${CLANG_BIN}', C/pthread development headers, and 'cmp' or 'diff' for your OS (${OS_NAME})." >&2
			;;
	esac
}

check_dependencies() {
	local missing=()

	if ! command -v "${CLANG_BIN}" >/dev/null 2>&1; then
		missing+=("${CLANG_BIN} (LLVM C/IR compiler)")
	else
		local probe_c="/tmp/spec_dep_probe_$$.c"
		local probe_bin="/tmp/spec_dep_probe_$$"
		cat > "$probe_c" <<'EOF'
#include <stdio.h>
#include <math.h>
#include <pthread.h>
int main(void) { return 0; }
EOF
		if ! "${CLANG_BIN}" -O0 "$probe_c" -o "$probe_bin" -pthread -lm ${EXTRA_LIBS} >/dev/null 2>&1; then
			missing+=("C/pthread/system development headers or libraries required by ${CLANG_BIN}")
		fi
		rm -f "$probe_c" "$probe_bin"

		if ! command -v lldb-dap >/dev/null 2>&1 && ! command -v gdb >/dev/null 2>&1; then
			echo "Note: neither 'lldb-dap' nor 'gdb' was found; 'specdbg'/'cleodbg' DAP debugging and tests require a DAP adapter." >&2
			case "$OS_NAME" in
				Linux*)
					if command -v apt-get >/dev/null 2>&1; then
						echo "  Recommended: sudo apt-get install -y gdb" >&2
					elif command -v dnf >/dev/null 2>&1; then
						echo "  Recommended: sudo dnf install -y gdb" >&2
					elif command -v pacman >/dev/null 2>&1; then
						echo "  Recommended: sudo pacman -S --needed gdb" >&2
					else
						echo "  Recommended: install 'gdb' (or 'lldb-dap') via your package manager." >&2
					fi
					;;
				Darwin*)
					echo "  Recommended: brew install llvm  # provides lldb-dap" >&2
					;;
				MINGW*|MSYS*|CYGWIN*)
					echo "  Recommended: pacman -S --needed mingw-w64-ucrt-x86_64-lldb mingw-w64-ucrt-x86_64-gdb" >&2
					;;
				*)
					echo "  Recommended: install 'lldb-dap' or 'gdb'." >&2
					;;
			esac
		fi
		case "$OS_NAME" in
			MINGW*|MSYS*|CYGWIN*)
				if ! command -v make >/dev/null 2>&1; then
					echo "Note: 'make' was not found; recommended on Windows for building third_party/ffmpeg from source." >&2
					echo "  Recommended: pacman -S --needed make" >&2
				fi
				;;
		esac
	fi

	if ! command -v cmp >/dev/null 2>&1 && ! command -v diff >/dev/null 2>&1; then
		if ! command -v wc >/dev/null 2>&1 || ! command -v sha256sum >/dev/null 2>&1; then
			missing+=("cmp or diff (diffutils) for fixed-point seed verification")
		fi
	fi

	if [ "${#missing[@]}" -gt 0 ]; then
		echo "Error: Missing required bootstrap dependencies for ${OS_NAME}:" >&2
		for dep in "${missing[@]}"; do
			echo "  - ${dep}" >&2
		done
		suggest_install
		echo "" >&2
		echo "Exiting without modifying the workspace." >&2
		exit 1
	fi
}

step_start "Checking host toolchain and bootstrap dependencies" "Probing ${CLANG_BIN}, linker, and diff utilities (${HOST_OS})"
check_dependencies
mkdir -p bin
step_done "Toolchain ready (${CLANG_BIN})"

file_cmp() {
	if command -v cmp >/dev/null 2>&1; then
		cmp -s "$1" "$2"
	elif command -v diff >/dev/null 2>&1; then
		diff -q "$1" "$2" >/dev/null 2>&1
	else
		[ "$(wc -c < "$1")" -eq "$(wc -c < "$2")" ] && [ "$(sha256sum "$1" | cut -d' ' -f1)" = "$(sha256sum "$2" | cut -d' ' -f1)" ]
	fi
}

LLVM_SPLIT_BIN=""
if command -v llvm-split >/dev/null 2>&1; then
	LLVM_SPLIT_BIN="$(command -v llvm-split)"
fi

LD_FLAGS=""
LTO_FLAGS=""
if [ "$OS_NAME" = "Linux" ] && command -v ld.lld >/dev/null 2>&1; then
	_lld_probe_c="/tmp/spec_lld_probe_$$.c"
	_lld_probe_bin="/tmp/spec_lld_probe_$$"
	printf 'int main(void) { return 0; }\n' > "$_lld_probe_c"
	if "${CLANG_BIN}" -O0 -fuse-ld=lld "$_lld_probe_c" -o "$_lld_probe_bin" ${EXTRA_LIBS} >/dev/null 2>&1; then
		LD_FLAGS="-fuse-ld=lld"
		if "${CLANG_BIN}" -O2 -flto=thin -fuse-ld=lld "$_lld_probe_c" -o "$_lld_probe_bin" ${EXTRA_LIBS} >/dev/null 2>&1; then
			LTO_FLAGS="-flto=thin"
		fi
	fi
	rm -f "$_lld_probe_c" "$_lld_probe_bin"
elif [ "$OS_NAME" = "Darwin" ]; then
	_lto_probe_c="/tmp/spec_lto_probe_$$.c"
	_lto_probe_bin="/tmp/spec_lto_probe_$$"
	printf 'int main(void) { return 0; }\n' > "$_lto_probe_c"
	if "${CLANG_BIN}" -O2 -flto=thin "$_lto_probe_c" -o "$_lto_probe_bin" ${EXTRA_LIBS} >/dev/null 2>&1; then
		LTO_FLAGS="-flto=thin"
	fi
	rm -f "$_lto_probe_c" "$_lto_probe_bin"
fi

if [ -z "${BS_JOBS:-}" ]; then
	BS_JOBS="$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)"
	if [ "$BS_JOBS" -gt 16 ]; then
		BS_JOBS=16
	fi
fi

compile_seed() {
	local opt="$1"
	local title="${2:-Compiling seed compiler}"
	local lto=""
	if [ "$opt" = "-O2" ] && [ -n "$LTO_FLAGS" ]; then
		lto="$LTO_FLAGS"
	fi
	local os_shard="bootstrap/sysabi-${HOST_OS}.ll"
	if [ -n "$LLVM_SPLIT_BIN" ] && [ "$BS_JOBS" -gt 1 ]; then
		step_start_titled "${title}" "Splitting bootstrap/spec.ll into ${BS_JOBS} shards and compiling with ${CLANG_BIN} ${opt}${lto:+ ${lto}}${LD_FLAGS:+ (lld)}"
		step_cmd "${LLVM_SPLIT_BIN} -j=${BS_JOBS} bootstrap/spec.ll && ${CLANG_BIN} ${opt}${lto:+ ${lto}} -c <shards> + ${os_shard} -> bin/spec"
		local shard_dir="/tmp/spec_bs_shards_$$"
		rm -rf "$shard_dir"
		mkdir -p "$shard_dir"
		"$LLVM_SPLIT_BIN" -j="$BS_JOBS" bootstrap/spec.ll -o "$shard_dir/s"
		local pids=()
		local objs=()
		for sf in "$shard_dir"/s*; do
			local obj="${sf}.o"
			objs+=("$obj")
			"${CLANG_BIN}" "$opt" ${lto} -Wno-override-module -x ir -c "$sf" -o "$obj" &
			pids+=($!)
		done
		if [ -f "$os_shard" ]; then
			local os_obj="$shard_dir/sysabi_${HOST_OS}.o"
			objs+=("$os_obj")
			"${CLANG_BIN}" "$opt" ${lto} -Wno-override-module -x ir -c "$os_shard" -o "$os_obj" &
			pids+=($!)
		fi
		local rc=0
		for pid in "${pids[@]}"; do
			wait "$pid" || rc=1
		done
		if [ "$rc" -ne 0 ]; then
			rm -rf "$shard_dir"
			return 1
		fi
		"${CLANG_BIN}" "$opt" ${lto} "${objs[@]}" /tmp/spec_bootstrap_runtime.o -o bin/spec -pthread -lm ${EXTRA_LIBS} ${LD_FLAGS}
		local lrc=$?
		rm -rf "$shard_dir"
		if [ "$lrc" -eq 0 ]; then
			step_done "Built bin/spec (${opt}${lto:+ ${lto}})"
		fi
		return "$lrc"
	else
		step_start_titled "${title}" "Compiling bootstrap/spec.ll -> bin/spec with ${CLANG_BIN} ${opt}${lto:+ ${lto}}${LD_FLAGS:+ (lld)}"
		step_cmd "${CLANG_BIN} ${opt}${lto:+ ${lto}} bootstrap/spec.ll ${os_shard} /tmp/spec_bootstrap_runtime.o -o bin/spec"
		if [ -f "$os_shard" ]; then
			"${CLANG_BIN}" "$opt" ${lto} -Wno-override-module bootstrap/spec.ll "$os_shard" /tmp/spec_bootstrap_runtime.o -o bin/spec -pthread -lm ${EXTRA_LIBS} ${LD_FLAGS}
		else
			"${CLANG_BIN}" "$opt" ${lto} -Wno-override-module bootstrap/spec.ll /tmp/spec_bootstrap_runtime.o -o bin/spec -pthread -lm ${EXTRA_LIBS} ${LD_FLAGS}
		fi
		step_done "Built bin/spec (${opt}${lto:+ ${lto}})"
	fi
}

check_core_utilities() {
	local missing=()
	for tool in specbuild speclint specunit spechook specinstall-helper specinstaller; do
		if [ ! -x "bin/${tool}" ] && [ ! -x "bin/${tool}.exe" ]; then
			missing+=("$tool")
		fi
	done
	if [ "${#missing[@]}" -gt 0 ]; then
		echo ""
		echo "=================================================="
		echo " STRONGLY RECOMMENDED: Build Core Spec Utilities"
		echo "=================================================="
		echo "Missing utility binaries in bin/: ${missing[*]}"
		echo "It is strongly recommended to build these tools for building, linting, testing, and review hooks:"
		if [ ! -x "bin/specbuild" ] && [ ! -x "bin/specbuild.exe" ]; then
			echo "  bin/spec --quiet --plugin specobj --plugin specstruct -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s plugins/specobj/src -s plugins/specstruct/src -s plugins/specllvm/src -s plugins/specnative/src -s tooling/src -o bin/specbuild"
		fi
		for tool in speclint specunit spechook specinstall-helper specinstaller; do
			if [ ! -x "bin/${tool}" ] && [ ! -x "bin/${tool}.exe" ]; then
				echo "  bin/specbuild utilities/${tool}/${tool}.json"
			fi
		done
		echo "=================================================="
	fi
}

compile_runtime_obj() {
	local rt_ll="bootstrap/runtime-${HOST_OS}.ll"
	if [ ! -f "$rt_ll" ]; then
		echo "Error: Pure-LLVM bootstrap runtime '${rt_ll}(.gz)' not found." >&2
		exit 1
	fi
	step_start "Compiling pure-LLVM bootstrap runtime" "Building ${rt_ll} -> /tmp/spec_bootstrap_runtime.o"
	step_cmd "${CLANG_BIN} -O2 -Wno-override-module -x ir -c ${rt_ll} -o /tmp/spec_bootstrap_runtime.o"
	"${CLANG_BIN}" -O2 -Wno-override-module -x ir -c "$rt_ll" -o /tmp/spec_bootstrap_runtime.o
	step_done "Compiled bootstrap runtime"
}

compile_runtime_obj

OS_SHARDS_VERIFY_DIR="/tmp/spec_os_shards_verify_$$"
for cycle in 1 2 3; do
	STEP_NUM=$((STEP_NUM + 1))
	compile_seed -O1 "${STEP_NUM}. Cycle ${cycle}: Compiling seed compiler (-O1)"

	STEP_NUM=$((STEP_NUM + 1))
	step_start_titled "${STEP_NUM}. Cycle ${cycle}: Verifying self-hosting fixed point" "Recompiling compiler sources and comparing LLVM IR byte-for-byte"
	BS_PLUGINS=()
	if bin/spec --help 2>&1 | grep -q -- '--plugin'; then
		BS_PLUGINS=(--plugin specobj --plugin specstruct)
	fi
	step_cmd "bin/spec ${BS_PLUGINS[*]} -i ${DRIVER} -s compiler/src -s stdlib/src -s plugins/specobj/src -s plugins/specstruct/src -s plugins/specllvm/src -s plugins/specnative/src --emit-llvm /tmp/spec_fixedpoint_verify.ll --emit-os-shards ${OS_SHARDS_VERIFY_DIR} --quiet"
	rm -rf "$OS_SHARDS_VERIFY_DIR"
	mkdir -p "$OS_SHARDS_VERIFY_DIR"
	bin/spec "${BS_PLUGINS[@]}" -i "$DRIVER" -s compiler/src -s stdlib/src -s plugins/specobj/src -s plugins/specstruct/src -s plugins/specllvm/src -s plugins/specnative/src --emit-llvm /tmp/spec_fixedpoint_verify.ll --emit-os-shards "$OS_SHARDS_VERIFY_DIR" --quiet
	shards_match=1
	for os_nm in linux macos windows; do
		if [ ! -f "bootstrap/sysabi-${os_nm}.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/sysabi-${os_nm}.ll" "bootstrap/sysabi-${os_nm}.ll"; then
			shards_match=0
		fi
		if [ ! -f "bootstrap/runtime-${os_nm}.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/runtime-${os_nm}.ll" "bootstrap/runtime-${os_nm}.ll"; then
			shards_match=0
		fi
	done
	if [ "$shards_match" -eq 1 ] && file_cmp /tmp/spec_fixedpoint_verify.ll bootstrap/spec.ll; then
		step_done "Fixed point verified — compiler reproduced its seed byte-for-byte"
		STEP_NUM=$((STEP_NUM + 1))
		compile_seed -O2 "${STEP_NUM}. Building final optimized compiler (-O2)"
		rm -rf "$OS_SHARDS_VERIFY_DIR"
		rm -f /tmp/spec_fixedpoint_verify.ll /tmp/spec_bootstrap_runtime.o
		if [ "$cycle" -gt 1 ]; then
			echo "Note: bootstrap seed updated. Run './bootstrap.sh package' to refresh bootstrap/*.ll.gz."
		fi
		echo "Spec compiler bootstrapped successfully in $(format_elapsed "$BOOTSTRAP_T0" "$(now_ms)")!"
		if [ "$INSTALL_AFTER" -eq 1 ]; then
			step_start "Building and installing specbuild and specinit" "Compiling core build tools and running specinit install"
			step_cmd "bin/spec --quiet --plugin specobj --plugin specstruct -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s plugins/specobj/src -s plugins/specstruct/src -s plugins/specllvm/src -s plugins/specnative/src -s tooling/src -o bin/specbuild"
			bin/spec --quiet --plugin specobj --plugin specstruct -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s plugins/specobj/src -s plugins/specstruct/src -s plugins/specllvm/src -s plugins/specnative/src -s tooling/src -o bin/specbuild
			step_cmd "bin/specbuild utilities/specinit/specinit.json && bin/specinit install"
			bin/specbuild utilities/specinit/specinit.json
			bin/specinit install
			step_done "Installed specbuild and specinit"
			exit 0
		fi
		bin/spec --help || true
		check_core_utilities
		exit 0
	fi
	if [ "$cycle" -lt 3 ]; then
		step_done "Seed drifted (compiler sources changed) — updating seed for cycle $((cycle + 1))"
		cp /tmp/spec_fixedpoint_verify.ll bootstrap/spec.ll
		rt_changed=0
		for os_nm in linux macos windows; do
			cp "${OS_SHARDS_VERIFY_DIR}/sysabi-${os_nm}.ll" "bootstrap/sysabi-${os_nm}.ll"
			if [ ! -f "bootstrap/runtime-${os_nm}.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/runtime-${os_nm}.ll" "bootstrap/runtime-${os_nm}.ll"; then
				cp "${OS_SHARDS_VERIFY_DIR}/runtime-${os_nm}.ll" "bootstrap/runtime-${os_nm}.ll"
				rt_changed=1
			fi
		done
		if [ "$rt_changed" -eq 1 ]; then
			compile_runtime_obj
		fi
	else
		rm -rf "$OS_SHARDS_VERIFY_DIR"
		rm -f /tmp/spec_fixedpoint_verify.ll /tmp/spec_bootstrap_runtime.o
		echo "Error: the fixed point did not converge in 3 cycles (nondeterministic emission?)" >&2
		exit 1
	fi
done
