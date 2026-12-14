# SpecInit

CLI project scaffolder and toolchain installer for Spec applications, CIMV Suit GUI apps, and libraries. Delegates project generation to `base:tooling:init:ProjectScaffolder` and toolchain installation to `base:tooling:init:ToolchainInstaller`, presenting results via `base:cli:cleo`.

## Architecture

- **Composition Root (`src/SpecInit.spec`)**: Thin CLI wrapper parsing `<project_path>` (or `install`), `--app`/`--gui`/`--lib`, `--agentic`, `--yes`, `--force`, and `--prefix`, prompting on new or non-empty directories, and rendering Cleo status output.
- **Core Logic (`tooling/src/base/tooling/init/`)**: `ProjectScaffolder`, `ScaffoldCheck`, `ScaffoldResult`, `ToolchainInstaller`, and `InstallResult`.

## Features

- **Templates**:
  - `--app` (default): CLI application with `<name>.json`, `cli.json` (`-n/--name`, `-h/--help`), `.gitignore`, `src/Main.spec`, and `tests/MainTest.spec`.
  - `--gui`: Minimal CIMV `SuitApp` (`IAppCoordinator`, `AppCoordinator`, `AppView` wrapped in `Panel`, `src/Main.spec`, `tests/MainTest.spec`) with `cli.json` and a bundled SVG icon (`resources/icons/app-icon.svg`).
  - `--lib`: Library module (`src/<Name>.spec` + `tests/<Name>Test.spec`).
- **Safe Directory Checks**: Allows non-empty directories with non-conflicting files (preserving existing `.gitignore`), rejects existing Spec project files unless `--force` is passed, and prompts before creating new directories or initializing in non-empty ones (`--yes` skips prompts).
- **Opt-in Agentic Pack (`--agentic`)**: Copies `AGENTS.md` (with the resolved `stdlib/src` path), `KNOWLEDGE-SPEC.md`, `KNOWLEDGE-SPECDEV.md`, `ARCHITECTURE-SPEC.md`, `SPEC-DEBUGGING.md`, `docs/STYLE-GUIDE.md`, `.agents/skills/spec-arch-review/SKILL.md`, and `.agents/hooks.json` + `.agents/hooks/spec_review_nudge.sh`.
- **Toolchain Installer (`specinit install`)**: Builds remaining utilities via `specbuild`, installs binaries to `~/.local/bin` (`%LOCALAPPDATA%\spec\bin` on Windows), copies `stdlib/src`, `utilities/specunit/src`, `compiler/src`, `compiler/runtime`, `tooling/src`, and `agentic` docs to `~/.local/share/spec/`, and writes `~/.config/spec/toolchain.json`.

## Build & Run

```bash
bin/specbuild utilities/specinit/specinit.json
bin/specinit my_app
bin/specinit --gui my_gui --agentic
bin/specinit --lib my_lib
bin/specinit install
bin/specunit -t utilities/specinit/tests
bin/speclint utilities/specinit
```
