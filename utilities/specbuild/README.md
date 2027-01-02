# SpecBuild

Manifest-driven build, test, lint, asset-bundling, and cross-platform packaging/installation orchestrator for Spec projects.

## Architecture

- **Composition Root (`src/SpecBuild.spec`):** CLI parsing and subcommand dispatch (`build`, `run`, `bundle`, `install`, `clean`, `help`) with Cleo status output.
- **Utilities (`src/util/BuildPaths.spec`):** Relative path resolution, manifest discovery (skipping `cli.json` and non-build JSON files), and toolchain binary lookup (`spec`, `specunit`, `speclint`) via `Dir:exeDir()`, `bin/`, `ToolchainConfig`, and `PATH`.
- **Coordinators (`src/coordinator/`):**
  - `AssetBundler` — embeds app assets inside the binary and injects manifest metadata (including the selected compiler backend, e.g. `[specnative]` / `[specllvm]`) into bundled `cli.json` so `--help` and SUIT About dialogs display the build backend automatically.
  - `ThirdPartyLibsBuilder` — builds and stages optional third-party libraries declared under `"libs"` (`stb_image`, `miniaudio`, `ffmpeg`), including `{ "name": "ffmpeg", "external": true }` sidecar staging into `<output_dir>/libs/`.
  - `AppInstaller` — generates Windows `.ico` icons, macOS `.app`/`.icns`/`.dmg`/`.zip` bundles, and Linux desktop entries, icons, and MIME associations.

## Manifest Directories & Backends

- **`sourceDirs`**: project-owned source roots compiled on every build (for example `["src"]`).
- **`libDirs`**: external/shared library source roots (for example `stdlib/src` or shared workspace packages) cached incrementally across builds (`.a` archives for `specllvm`, `.specnc` + `.specir` chunks for `specnative`).
- **`--backend <name>`** (or manifest `"backend"`): selects the codegen backend in priority order (`specnative` for fast Linux x86-64 `-O 0`/`-O 1` dev loops, `specllvm` for cross-platform and `-O 2 --lto` releases).

## Build & Run

```bash
bin/specbuild utilities/specbuild/specbuild.json
bin/specbuild --backend specnative -O 1 examples/specdraw
bin/specbuild examples/specterm/specterm.json --release
bin/specunit -t utilities/specbuild/tests
bin/speclint utilities/specbuild
```
