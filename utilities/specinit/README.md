# SpecInit

CLI project scaffolder for Spec applications and libraries. Delegates project generation to `base:tooling:init:ProjectScaffolder` and presents results via `base:cli:cleo`.

## Architecture

- **Composition Root (`src/SpecInit.spec`):** Thin CLI wrapper parsing positional `<project_path>` and `--lib` / `--force` flags, invoking `ProjectScaffolder`, and rendering the summary box.
- **Core Logic (`tooling/src/base/tooling/init/`):** `ProjectScaffolder` and `ScaffoldResult` (shared with IDE tooling).

## Build & Run

```bash
bin/specbuild utilities/specinit/specinit.json
bin/specinit my_app
bin/specinit --lib my_lib
bin/specunit -t utilities/specinit/tests
bin/speclint utilities/specinit
```
