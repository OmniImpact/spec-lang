# Running Spec Examples

Most examples ship with a `specbuild.json` manifest and can be built directly with `bin/specbuild` (or compiled directly with `bin/spec`).

## CLI & Networking Examples

- **`helloworld/`** — Minimal CLI greeting using `Map` args and `base:sys:Output`.
  ```bash
  bin/spec -i examples/helloworld/src/HelloWorld.spec -s examples/helloworld/src -o bin/helloworld
  ./bin/helloworld --name Daniel
  ```
- **`cleoweather/`** — HTTPS + pure-Spec TLS 1.3 weather client with `base:cleo` TUI output and MVVM structure.
  ```bash
  bin/specbuild examples/cleoweather/cleoweather.json
  ./bin/cleoweather
  ```
- **`cleopi/`** — Multi-threaded Monte Carlo π estimation with `Parallel:run` and `base:cleo` live progress bars.
- **`specserv/`** — Pure-Spec HTTP server example using `base:net:Socket`.

## Desktop GUI Examples (`base:suit` / `base:scrap` / `base:wardrobe` / `base:mold`)

- **`specedit/`** — Multi-tab code editor with syntax highlighting, file tree, settings dialog, file picker, and unsaved-changes confirmation.
  ```bash
  bin/specbuild examples/specedit/specedit.json
  ./bin/specedit
  ```
- **`suitshowcase/`** — Interactive showcase of `base:scrap` widgets, themes, dialogs, and `VulkanViewport`.
  ```bash
  bin/specbuild examples/suitshowcase/suitshowcase.json
  ./bin/suitshowcase
  ```
- **`suitshape3d/`** — 3D Vulkan rendering example using `base:mold` (`CubeMesh`, `SphereMesh`, `Mat4`, `SpirvBuilder`).

## Terminal UI Examples (`base:theo` / `base:audio`)

- **`theoedit/`** — Terminal text editor built with `base:theo` (`CodeTextArea`, `Frame`, `Overlay`).
- **`theojack/`** — Terminal Blackjack game demonstrating `Enum`s, `match`, `Loops`, and `TheoApp`.
- **`theofractal/`** — Terminal fractal explorer using `base:theo` and `Parallel:run`.
- **`theosynth/`** — Interactive terminal synthesizer combining `base:theo` UI with `base:audio` PCM output.
