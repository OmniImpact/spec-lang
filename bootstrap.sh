#!/usr/bin/env bash
# Spec Programming Language - Bootstrap Script
#
# Builds the compiler from the canonical LLVM IR seed (bootstrap/spec.ll.gz,
# decompressed to bootstrap/spec.ll on demand) and runtime shim
# (bootstrap/spec_runtime.c), and verifies the self-hosting fixed point: the
# freshly built compiler must recompile its own sources to byte-identical LLVM
# IR. Converges over up to three cycles.
#
# Usage:
#   ./bootstrap.sh            Bootstrap compiler (auto-decompressing spec.ll.gz)
#   ./bootstrap.sh install    Bootstrap compiler, build specbuild/specinit, and run specinit install
#   ./bootstrap.sh package    Compress bootstrap/spec.ll and sysabi-*.ll -> *.ll.gz
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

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
	echo "Packaging bootstrap/spec.ll -> bootstrap/spec.ll.gz..."
	gzip -n -c bootstrap/spec.ll > bootstrap/spec.ll.gz.tmp
	mv bootstrap/spec.ll.gz.tmp bootstrap/spec.ll.gz
	for os_nm in linux macos windows; do
		if [ -f "bootstrap/sysabi-${os_nm}.ll" ]; then
			echo "Packaging bootstrap/sysabi-${os_nm}.ll -> bootstrap/sysabi-${os_nm}.ll.gz..."
			gzip -n -c "bootstrap/sysabi-${os_nm}.ll" > "bootstrap/sysabi-${os_nm}.ll.gz.tmp"
			mv "bootstrap/sysabi-${os_nm}.ll.gz.tmp" "bootstrap/sysabi-${os_nm}.ll.gz"
		fi
	done
	if [ -f "bootstrap/runtime-macos.ll" ]; then
		echo "Packaging bootstrap/runtime-macos.ll -> bootstrap/runtime-macos.ll.gz..."
		gzip -n -c "bootstrap/runtime-macos.ll" > "bootstrap/runtime-macos.ll.gz.tmp"
		mv "bootstrap/runtime-macos.ll.gz.tmp" "bootstrap/runtime-macos.ll.gz"
	fi
	if [ -f "bootstrap/runtime-windows.ll" ]; then
		echo "Packaging bootstrap/runtime-windows.ll -> bootstrap/runtime-windows.ll.gz..."
		gzip -n -c "bootstrap/runtime-windows.ll" > "bootstrap/runtime-windows.ll.gz.tmp"
		mv "bootstrap/runtime-windows.ll.gz.tmp" "bootstrap/runtime-windows.ll.gz"
	fi
	ls -lh bootstrap/spec.ll.gz bootstrap/sysabi-*.ll.gz bootstrap/runtime-*.ll.gz 2>/dev/null || ls -lh bootstrap/spec.ll.gz bootstrap/sysabi-*.ll.gz
	exit 0
fi

echo "=================================================="
echo " Bootstrapping Spec Compiler"
echo "=================================================="

if [ ! -f "bootstrap/spec.ll" ] || { [ -f "bootstrap/spec.ll.gz" ] && [ "bootstrap/spec.ll.gz" -nt "bootstrap/spec.ll" ]; }; then
	if [ -f "bootstrap/spec.ll.gz" ]; then
		if ! command -v gzip >/dev/null 2>&1; then
			echo "Error: 'gzip' is required to decompress bootstrap/spec.ll.gz." >&2
			exit 1
		fi
		echo "Decompressing bootstrap/spec.ll.gz -> bootstrap/spec.ll..."
		gzip -dc bootstrap/spec.ll.gz > bootstrap/spec.ll.tmp
		mv bootstrap/spec.ll.tmp bootstrap/spec.ll
	fi
fi
for os_nm in linux macos windows; do
	if [ ! -f "bootstrap/sysabi-${os_nm}.ll" ] || { [ -f "bootstrap/sysabi-${os_nm}.ll.gz" ] && [ "bootstrap/sysabi-${os_nm}.ll.gz" -nt "bootstrap/sysabi-${os_nm}.ll" ]; }; then
		if [ -f "bootstrap/sysabi-${os_nm}.ll.gz" ]; then
			if ! command -v gzip >/dev/null 2>&1; then
				echo "Error: 'gzip' is required to decompress bootstrap/sysabi-${os_nm}.ll.gz." >&2
				exit 1
			fi
			echo "Decompressing bootstrap/sysabi-${os_nm}.ll.gz -> bootstrap/sysabi-${os_nm}.ll..."
			gzip -dc "bootstrap/sysabi-${os_nm}.ll.gz" > "bootstrap/sysabi-${os_nm}.ll.tmp"
			mv "bootstrap/sysabi-${os_nm}.ll.tmp" "bootstrap/sysabi-${os_nm}.ll"
		fi
	fi
done
if [ ! -f "bootstrap/runtime-macos.ll" ] || { [ -f "bootstrap/runtime-macos.ll.gz" ] && [ "bootstrap/runtime-macos.ll.gz" -nt "bootstrap/runtime-macos.ll" ]; }; then
	if [ -f "bootstrap/runtime-macos.ll.gz" ]; then
		if ! command -v gzip >/dev/null 2>&1; then
			echo "Error: 'gzip' is required to decompress bootstrap/runtime-macos.ll.gz." >&2
			exit 1
		fi
		echo "Decompressing bootstrap/runtime-macos.ll.gz -> bootstrap/runtime-macos.ll..."
		gzip -dc "bootstrap/runtime-macos.ll.gz" > "bootstrap/runtime-macos.ll.tmp"
		mv "bootstrap/runtime-macos.ll.tmp" "bootstrap/runtime-macos.ll"
	fi
fi
if [ ! -f "bootstrap/runtime-windows.ll" ] || { [ -f "bootstrap/runtime-windows.ll.gz" ] && [ "bootstrap/runtime-windows.ll.gz" -nt "bootstrap/runtime-windows.ll" ]; }; then
	if [ -f "bootstrap/runtime-windows.ll.gz" ]; then
		if ! command -v gzip >/dev/null 2>&1; then
			echo "Error: 'gzip' is required to decompress bootstrap/runtime-windows.ll.gz." >&2
			exit 1
		fi
		echo "Decompressing bootstrap/runtime-windows.ll.gz -> bootstrap/runtime-windows.ll..."
		gzip -dc "bootstrap/runtime-windows.ll.gz" > "bootstrap/runtime-windows.ll.tmp"
		mv "bootstrap/runtime-windows.ll.tmp" "bootstrap/runtime-windows.ll"
	fi
fi

if [ ! -f "bootstrap/spec.ll" ] || [ ! -f "bootstrap/spec_runtime.c" ]; then
	echo "Error: Canonical bootstrap seed 'bootstrap/spec.ll(.gz)' or 'bootstrap/spec_runtime.c' not found." >&2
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

check_dependencies
mkdir -p bin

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
if [ "$OS_NAME" = "Linux" ] && command -v ld.lld >/dev/null 2>&1; then
	_lld_probe_c="/tmp/spec_lld_probe_$$.c"
	_lld_probe_bin="/tmp/spec_lld_probe_$$"
	printf 'int main(void) { return 0; }\n' > "$_lld_probe_c"
	if "${CLANG_BIN}" -O0 -fuse-ld=lld "$_lld_probe_c" -o "$_lld_probe_bin" ${EXTRA_LIBS} >/dev/null 2>&1; then
		LD_FLAGS="-fuse-ld=lld"
	fi
	rm -f "$_lld_probe_c" "$_lld_probe_bin"
fi

BS_JOBS="$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)"
if [ "$BS_JOBS" -gt 8 ]; then
	BS_JOBS=8
fi

compile_seed() {
	local opt="$1"
	local os_shard="bootstrap/sysabi-${HOST_OS}.ll"
	if [ -n "$LLVM_SPLIT_BIN" ] && [ "$BS_JOBS" -gt 1 ]; then
		echo "Compiling bootstrap/spec.ll -> bin/spec via ${CLANG_BIN} ${opt} (${BS_JOBS} parallel shards${LD_FLAGS:+, lld})..."
		local shard_dir="/tmp/spec_bs_shards_$$"
		rm -rf "$shard_dir"
		mkdir -p "$shard_dir"
		"$LLVM_SPLIT_BIN" -j="$BS_JOBS" bootstrap/spec.ll -o "$shard_dir/s"
		local pids=()
		local objs=()
		for sf in "$shard_dir"/s*; do
			local obj="${sf}.o"
			objs+=("$obj")
			"${CLANG_BIN}" "$opt" -Wno-override-module -x ir -c "$sf" -o "$obj" &
			pids+=($!)
		done
		if [ -f "$os_shard" ]; then
			local os_obj="$shard_dir/sysabi_${HOST_OS}.o"
			objs+=("$os_obj")
			"${CLANG_BIN}" "$opt" -Wno-override-module -x ir -c "$os_shard" -o "$os_obj" &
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
		"${CLANG_BIN}" "$opt" "${objs[@]}" /tmp/spec_bootstrap_runtime.o -o bin/spec -pthread -lm ${EXTRA_LIBS} ${LD_FLAGS}
		local lrc=$?
		rm -rf "$shard_dir"
		return "$lrc"
	else
		echo "Compiling bootstrap/spec.ll -> bin/spec via ${CLANG_BIN} ${opt}${LD_FLAGS:+ (lld)}..."
		if [ -f "$os_shard" ]; then
			"${CLANG_BIN}" "$opt" -Wno-override-module bootstrap/spec.ll "$os_shard" /tmp/spec_bootstrap_runtime.o -o bin/spec -pthread -lm ${EXTRA_LIBS} ${LD_FLAGS}
		else
			"${CLANG_BIN}" "$opt" -Wno-override-module bootstrap/spec.ll /tmp/spec_bootstrap_runtime.o -o bin/spec -pthread -lm ${EXTRA_LIBS} ${LD_FLAGS}
		fi
	fi
}

check_core_utilities() {
	local missing=()
	for tool in specbuild speclint specunit spechook; do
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
			echo "  bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s tooling/src -o bin/specbuild"
		fi
		for tool in speclint specunit spechook; do
			if [ ! -x "bin/${tool}" ] && [ ! -x "bin/${tool}.exe" ]; then
				echo "  bin/specbuild utilities/${tool}/${tool}.json"
			fi
		done
		echo "=================================================="
	fi
}

compile_runtime_obj() {
	if [ "$HOST_OS" = "macos" ] && [ -f "bootstrap/runtime-macos.ll" ]; then
		echo "Compiling bootstrap/runtime-macos.ll -> /tmp/spec_bootstrap_runtime.o via ${CLANG_BIN} (0-C)..."
		"${CLANG_BIN}" -O2 -Wno-override-module -x ir -c bootstrap/runtime-macos.ll -o /tmp/spec_bootstrap_runtime.o
	elif [ "$HOST_OS" = "windows" ] && [ -f "bootstrap/runtime-windows.ll" ]; then
		echo "Compiling bootstrap/runtime-windows.ll -> /tmp/spec_bootstrap_runtime.o via ${CLANG_BIN} (0-C)..."
		"${CLANG_BIN}" -O2 -Wno-override-module -x ir -c bootstrap/runtime-windows.ll -o /tmp/spec_bootstrap_runtime.o
	else
		echo "Compiling bootstrap/spec_runtime.c -> /tmp/spec_bootstrap_runtime.o via ${CLANG_BIN}..."
		"${CLANG_BIN}" -O2 -c bootstrap/spec_runtime.c -o /tmp/spec_bootstrap_runtime.o -pthread
	fi
}

compile_runtime_obj

OS_SHARDS_VERIFY_DIR="/tmp/spec_os_shards_verify_$$"
for cycle in 1 2 3; do
	compile_seed -O1

	echo "Verifying the self-hosting fixed point (cycle ${cycle})..."
	rm -rf "$OS_SHARDS_VERIFY_DIR"
	mkdir -p "$OS_SHARDS_VERIFY_DIR"
	bin/spec -i "$DRIVER" -s compiler/src -s stdlib/src -s plugins/specobj/src --emit-llvm /tmp/spec_fixedpoint_verify.ll --emit-os-shards "$OS_SHARDS_VERIFY_DIR" --emit-runtime /tmp/spec_runtime_verify.c --quiet
	shards_match=1
	for os_nm in linux macos windows; do
		if [ ! -f "bootstrap/sysabi-${os_nm}.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/sysabi-${os_nm}.ll" "bootstrap/sysabi-${os_nm}.ll"; then
			shards_match=0
		fi
	done
	if [ -f "${OS_SHARDS_VERIFY_DIR}/runtime-macos.ll" ]; then
		if [ ! -f "bootstrap/runtime-macos.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/runtime-macos.ll" "bootstrap/runtime-macos.ll"; then
			shards_match=0
		fi
	fi
	if [ -f "${OS_SHARDS_VERIFY_DIR}/runtime-windows.ll" ]; then
		if [ ! -f "bootstrap/runtime-windows.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/runtime-windows.ll" "bootstrap/runtime-windows.ll"; then
			shards_match=0
		fi
	fi
	if [ "$shards_match" -eq 1 ] && file_cmp /tmp/spec_fixedpoint_verify.ll bootstrap/spec.ll && file_cmp /tmp/spec_runtime_verify.c bootstrap/spec_runtime.c; then
		echo "Fixed point verified: the compiler reproduces its own seed byte-for-byte."
		echo "Building final optimized bin/spec (-O2)..."
		compile_seed -O2
		rm -rf "$OS_SHARDS_VERIFY_DIR"
		rm -f /tmp/spec_fixedpoint_verify.ll /tmp/spec_runtime_verify.c /tmp/spec_bootstrap_runtime.o
		if [ "$cycle" -gt 1 ]; then
			echo "Note: bootstrap seed updated. Run './bootstrap.sh package' to refresh bootstrap/*.ll.gz."
		fi
		echo "Spec compiler bootstrapped successfully!"
		if [ "$INSTALL_AFTER" -eq 1 ]; then
			echo "Building specbuild and specinit..."
			bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec -s utilities/specbuild/src -s stdlib/src -s compiler/src -s tooling/src -o bin/specbuild
			bin/specbuild utilities/specinit/specinit.json
			bin/specinit install
			exit 0
		fi
		bin/spec --help || true
		check_core_utilities
		exit 0
	fi
	if [ "$cycle" -lt 3 ]; then
		echo "Seed drifted (compiler sources changed) — converging..."
		cp /tmp/spec_fixedpoint_verify.ll bootstrap/spec.ll
		for os_nm in linux macos windows; do
			cp "${OS_SHARDS_VERIFY_DIR}/sysabi-${os_nm}.ll" "bootstrap/sysabi-${os_nm}.ll"
		done
		rt_changed=0
		if [ -f "${OS_SHARDS_VERIFY_DIR}/runtime-macos.ll" ]; then
			if [ ! -f "bootstrap/runtime-macos.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/runtime-macos.ll" "bootstrap/runtime-macos.ll"; then
				cp "${OS_SHARDS_VERIFY_DIR}/runtime-macos.ll" "bootstrap/runtime-macos.ll"
				rt_changed=1
			fi
		fi
		if [ -f "${OS_SHARDS_VERIFY_DIR}/runtime-windows.ll" ]; then
			if [ ! -f "bootstrap/runtime-windows.ll" ] || ! file_cmp "${OS_SHARDS_VERIFY_DIR}/runtime-windows.ll" "bootstrap/runtime-windows.ll"; then
				cp "${OS_SHARDS_VERIFY_DIR}/runtime-windows.ll" "bootstrap/runtime-windows.ll"
				rt_changed=1
			fi
		fi
		if ! file_cmp /tmp/spec_runtime_verify.c bootstrap/spec_runtime.c; then
			cp /tmp/spec_runtime_verify.c bootstrap/spec_runtime.c
			rt_changed=1
		fi
		if [ "$rt_changed" -eq 1 ]; then
			compile_runtime_obj
		fi
	else
		rm -rf "$OS_SHARDS_VERIFY_DIR"
		rm -f /tmp/spec_fixedpoint_verify.ll /tmp/spec_runtime_verify.c /tmp/spec_bootstrap_runtime.o
		echo "Error: the fixed point did not converge in 3 cycles (nondeterministic emission?)" >&2
		exit 1
	fi
done
