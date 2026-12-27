# SpecBuild

Manifest-driven build, test, lint, asset-bundling, and cross-platform packaging/installation orchestrator for Spec projects.

## Architecture

- **Composition Root (`src/SpecBuild.spec`):** CLI parsing and subcommand dispatch (`build`, `run`, `bundle`, `install`, `clean`, `help`) with Cleo status output.
- **Utilities (`src/util/BuildPaths.spec`):** Relative path resolution, manifest discovery (skipping `cli.json` and non-build JSON files), and toolchain binary lookup (`spec`, `specunit`, `speclint`) via `Dir:exeDir()`, `bin/`, `ToolchainConfig`, and `PATH`.
- **Coordinators (`src/coordinator/`):**
  - `AssetBundler` — embeds app assets inside the binary and injects manifest metadata into bundled `cli.json`.
  - `ThirdPartyLibsBuilder` — builds and stages optional third-party libraries declared under `"libs"` (`stb_image`, `miniaudio`, `ffmpeg`), including `{ "name": "ffmpeg", "external": true }` sidecar staging into `<output_dir>/libs/`.
  - `AppInstaller` — generates Windows `.ico` icons, macOS `.app`/`.icns`/`.dmg`/`.zip` bundles, and Linux desktop entries, icons, and MIME associations.

## Build & Run

```bash
bin/specbuild utilities/specbuild/specbuild.json
bin/specbuild examples/specterm/specterm.json --release
bin/specunit -t utilities/specbuild/tests
bin/speclint utilities/specbuild
```
