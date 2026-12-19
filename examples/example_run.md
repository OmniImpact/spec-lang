# Running Spec Examples

All 18 examples ship with a `<name>.json` manifest and can be built directly with `bin/specbuild` (or compiled directly with `bin/spec`).

## CLI & Networking Examples

- **`helloworld/`** — Minimal CLI greeting using `base:cli:Cli` and `base:sys:Output`.
  ```bash
  bin/specbuild examples/helloworld/helloworld.json
  ./bin/helloworld --name Daniel
  ```
- **`cleodbg/`** — Pure-Spec DAP TUI debugger driving `gdb -i dap` / `lldb-dap` via `base:tooling:debug` + `base:cli:cleo`. (The CLI debugger `specdbg` lives under `utilities/specdbg/`.)
  ```bash
  bin/specbuild examples/cleodbg/cleodbg.json
  ./bin/cleodbg --help
  ```
- **`cleoweather/`** — HTTPS + pure-Spec TLS 1.3 weather client with `base:cleo` TUI output and MVVM structure.
  ```bash
  bin/specbuild examples/cleoweather/cleoweather.json
  ./bin/cleoweather
  ```
- **`cleopi/`** — Multi-threaded Monte Carlo π estimation with `Parallel` and `base:cleo` live progress bars.
- **`specserv/`** — Pure-Spec multi-site HTTP/1.1 server (`specserv.json`) and Theo TUI manager (`specservui.json`) using `base:net:Socket`.

## Desktop GUI Examples (`base:suit` / `base:scrap` / `base:wardrobe`)

- **`suithelloworld/`** — Minimal Suit MVVM click-counter app with bundled SVG icon (`suithelloworld.json`).
- **`specedit/`** — Multi-tab code editor with syntax highlighting, file tree, settings dialog, file picker, and unsaved-changes confirmation.
  ```bash
  bin/specbuild examples/specedit/specedit.json
  ./bin/specedit
  ```
- **`specterm/`** — Tabbed VT100/ANSI terminal emulator built with `base:suit`, `base:scrap`, and POSIX `Pty`.
  ```bash
  bin/specbuild examples/specterm/specterm.json
  ./bin/specterm
  ```
- **`suitshowcase/`** — Interactive 18-route showcase of `base:scrap` widgets, themes, dialogs, and `VulkanViewport`.
  ```bash
  bin/specbuild examples/suitshowcase/suitshowcase.json
  ./bin/suitshowcase
  ```
- **`suitshape3d/`** — Minimal Vulkan 3D spinning cube example using `SuitApp` and `VulkanViewport` (backed by `base:mold`).
- **`specdraw/`** — Multi-layer SVG vector editor with `CanvasView`, multi-stop gradients, embedded images, and custom cursors (`specdraw.json`).
- **`specmedia/`** — Codec inspector & image/audio/video player using `base:media` (`stb_image`, `miniaudio`, and sidecar `ffmpeg`) (`specmedia.json`).
- **`specwidgets/`** — Focused widget demo showcasing `base:scrap`, `base:stitch`, and `base:wardrobe` components (`specwidgets.json`).
- **`svgrender/`** — Pure-Spec SVG to BMP rasterizer built on `base:fabric:svg` (`svgrender.json`).

## Terminal UI Examples (`base:theo` / `base:audio`)

- **`theoedit/`** — Terminal text editor built with `base:theo` (`CodeTextArea`, `Frame`, `Overlay`).
- **`theojack/`** — Terminal Blackjack game demonstrating `Enum`s, `match`, `Loops`, and `TheoApp`.
- **`theofractal/`** — Terminal fractal explorer using `base:theo` and `Parallel:run`.
- **`theosynth/`** — Interactive terminal synthesizer combining `base:theo` UI with `base:audio` PCM output.
