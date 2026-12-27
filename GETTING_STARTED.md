# Getting Started with Spec

Everything you need to install dependencies, bootstrap and install the Spec toolchain, start a new project, and enable optional media libraries.

---

## 1. Prerequisites

Spec bootstraps from the pure-LLVM IR seeds (`bootstrap/spec.ll.gz`, `bootstrap/sysabi-<os>.ll.gz`, and `bootstrap/runtime-<os>.ll.gz`) using `clang` with zero C source files. No external LLVM toolchain, CMake, or Python is needed.

### Linux (`x86_64`, `arm64`)
- **Required**: `clang`, `bash`, `diffutils` (`cmp`), `coreutils`
- **GUI & Audio (optional for CLI)**: ALSA (`libasound2-dev` / `libasound.so.2`), Wayland/X11 runtime
- **Linker flags**: `-pthread -lm -ldl -no-pie`

```bash
# Debian / Ubuntu
sudo apt-get update && sudo apt-get install -y clang diffutils libasound2-dev
```

### macOS (`arm64`, `x86_64`)
- **Required**: Apple `clang` (`xcode-select --install`), `bash`, `diffutils` (built-in)
- **Linker flags**: `-pthread -lm -framework AudioToolbox`

### Windows (`x86_64` via MSYS2 UCRT64)
- **Environment**: [MSYS2](https://www.msys2.org/) **UCRT64** shell
- **Linker flags**: `-lws2_32 -lwinmm -lpsapi -luser32 -lgdi32 -lshell32 -Wl,-Bstatic,-lpthread,-Bdynamic`

```bash
pacman -S --needed mingw-w64-ucrt-x86_64-clang diffutils git
# Recommended (DAP debugging and building third_party/ffmpeg from source):
pacman -S --needed mingw-w64-ucrt-x86_64-lldb mingw-w64-ucrt-x86_64-gdb make
```

---

## 2. Install the Toolchain

### Quick Setup
```bash
git clone https://github.com/OmniImpact/spec-lang.git && cd spec-lang
./bootstrap.sh install
```
This bootstraps `bin/spec`, builds `bin/specbuild` and `bin/specinit`, and runs `bin/specinit install`.

### Step-by-Step Setup
Prefer to run each piece yourself?

```bash
# 1. Bootstrap the self-hosting compiler -> bin/spec
./bootstrap.sh

# 2. Build specbuild
bin/spec --quiet -i utilities/specbuild/src/SpecBuild.spec \
  -s utilities/specbuild/src -s stdlib/src -s compiler/src -s tooling/src \
  -o bin/specbuild

# 3. Build specinit
bin/specbuild utilities/specinit/specinit.json

# 4. Build remaining tools (specbind, specunit, speclint, specdbg, spechook, speclsp, spectoolkit, specifide),
#    install binaries along with stdlib, specunit, compiler, and tooling sources, and write toolchain.json
bin/specinit install
```

*(On Windows, use `bin/spec.exe`, `bin/specbuild.exe`, and `bin/specinit.exe`.)*

`specinit install` places binaries in `~/.local/bin` (`%LOCALAPPDATA%\spec\bin` on Windows), shared sources in `~/.local/share/spec` (`%LOCALAPPDATA%\spec`), and config in `~/.config/spec/toolchain.json` (`%LOCALAPPDATA%\spec\toolchain.json`). If `~/.local/bin` isn't on your `PATH`, `specinit install` prints the line to add.

### How `stdlib` & `specunit` Are Resolved
Tools look up standard-library and test-runner sources in this order:
1. **CLI flags or project manifest** (`-s` or `sourceDirs`). Repo examples keep `"../../stdlib/src"` explicit so local edits are always tested.
2. **`SPEC_HOME`** (`$SPEC_HOME/stdlib/src`, etc.).
3. **`toolchain.json`** written by `specinit install`.

---

## 3. Start a New Project

With `specinit` and `specbuild` on your `PATH`, you can create projects anywhere:

```bash
# CLI app (default)
specinit my_cli && cd my_cli && specbuild run

# Desktop GUI app (CIMV SuitApp)
specinit --gui my_gui && cd my_gui && specbuild run

# Reusable library
specinit --lib my_lib && cd my_lib && specunit -t tests
```

Pass `--force` to overwrite an existing manifest.

---

## 4. Build, Test, Lint, and Debug

Run these inside any project directory:

```bash
# Build & Run
specbuild                  # Dev build (-Og)
specbuild run              # Build and run
specbuild --release        # Production build (-Os + ThinLTO when ld.lld is available)
specbuild bundle --zip     # Self-contained bundle (.zip / .dmg)
specbuild --installer      # Distributable GUI installer (via specinstaller)
specbuild install          # Install binary + desktop icon/entry locally
specbuild clean            # Clean build artifacts

# Or invoke the compiler directly
spec -i src/Main.spec -s src -o bin/my_app

# Test
specunit -t tests          # Run tests via specunit

# Lint
speclint .                 # Lint via speclint
speclint --fix .           # Auto-fix supported lint rules

# Debug
spec --debug -i src/Main.spec -s src -o bin/my_app_dbg
specdbg --break src/Main.spec:10 bin/my_app_dbg
```

See [SPEC-DEBUGGING.md](SPEC-DEBUGGING.md) for `specdbg` batch, JSON, and tracepoint modes.

---

## 5. Optional Runtime & Media Libraries

### Dynamic OS Runtime Libraries
These are loaded dynamically at runtime (`dlopen` / OS frameworks). They are not required to bootstrap or compile:

| Subsystem | Platform | Runtime Requirement |
| :--- | :--- | :--- |
| **Audio** (`base:audio`) | Linux | `libasound.so.2` (`libasound2`) |
| | macOS | `AudioToolbox.framework` (built-in) |
| | Windows | `winmm.dll` (built-in) |
| **Windowing** (`base:suit`) | Linux | `libwayland-client.so.0`, `libdecor-0.so.0`, active Wayland compositor (`WAYLAND_DISPLAY`) |
| **Vulkan 3D** (`base:scrap:VulkanViewport`, `base:sys:Vulkan`) | Linux | `libvulkan.so.1` + Vulkan ICD (GPU driver or Mesa Lavapipe) |
| **Networking** (`base:net`) | All | Standard OS sockets (`libc` / `ws2_32`) |

### Third-Party Media Libraries (`ffmpeg`, `stb_image`, `miniaudio`)
To enable audio, video, and image decoding in `base:media` (`MediaRegistry`, `MediaImage`, `MediaStream`), or embedded raster images in `base:fabric:svg`, add `"libs"` to your project manifest (see [examples/specmedia/specmedia.json](examples/specmedia/specmedia.json)):

```json
{
  "name": "my_media_app",
  "version": "0.1.0",
  "source": "src/Main.spec",
  "sourceDirs": ["src"],
  "output": "bin/my_media_app",
  "libs": ["stb_image", "miniaudio", { "name": "ffmpeg", "external": true }]
}
```

Use `{ "name": "ffmpeg", "external": true }` to stage shared libraries into `<output_dir>/libs/` as sidecar files instead of embedding them inside the executable's `SPECBNDL` blob (as used by [examples/specmedia/specmedia.json](examples/specmedia/specmedia.json)).

If you include `"ffmpeg"`, install FFmpeg's development headers:
- **Debian / Ubuntu**: `sudo apt-get install -y libavcodec-dev libavformat-dev libavutil-dev libswscale-dev libswresample-dev`
- **macOS (Homebrew)**: `brew install ffmpeg`
- **Windows (MSYS2 UCRT64)**: `pacman -S --needed mingw-w64-ucrt-x86_64-ffmpeg` (and `pacman -S --needed make` if building `third_party/ffmpeg` from source)
