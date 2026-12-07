# Spec Examples

Self-contained example applications demonstrating Spec across CLI tools, debuggers, terminal dashboards, full TUI apps, HTTP servers, real-time audio synthesis, SIMD/parallel compute, Vulkan 3D, and desktop GUIs. Most applications follow a clean MVVM architecture (`model` → `vm`/`viewmodel` → `view` → composition root) and all 14 include a `specunit` test suite.

| Example | Category | Highlights | Manifest |
| --- | --- | --- | --- |
| [`helloworld`](helloworld/) | CLI | Minimal entry point, `base:cli`, `base:sys:Output`, `specunit` | `helloworld/helloworld.json` |
| [`specdbg`](specdbg/) | CLI Debugger | Pure-Spec DAP CLI debugger driving `gdb -i dap` / `lldb-dap` via `base:tooling:debug` | `specdbg/specdbg.json` |
| [`cleopi`](cleopi/) | Terminal Dashboard | Multi-threaded Monte Carlo π benchmark, `Parallel`, `ThreadScope`, `base:cleo` | `cleopi/cleopi.json` |
| [`cleoweather`](cleoweather/) | Terminal / HTTP | Async `base:net:Http` NWS forecast viewer, `Json`, `Result`/`SpecError`, `base:cleo` | `cleoweather/cleoweather.json` |
| [`theoedit`](theoedit/) | TUI App | Multi-screen terminal text editor & file manager on `base:theo` | `theoedit/theoedit.json` |
| [`theojack`](theojack/) | TUI Game | Blackjack game with bundled JSON rules, saved options, custom `CardView` on `base:theo` | `theojack/theojack.json` |
| [`theofractal`](theofractal/) | TUI Compute | 7 real-time fractals with `Simd`, `Parallel`, 2×2 SSAA, and deep zoom on `base:theo` | `theofractal/theofractal.json` |
| [`theosynth`](theosynth/) | TUI Audio | 3-octave polyphonic synthesizer with Karplus-Strong piano/pluck voices on `base:audio` + `base:theo` | `theosynth/theosynth.json` |
| [`specserv`](specserv/) | HTTP Server + TUI | Multi-site HTTP/1.1 server (`specserv`) with dynamic `.spec` pages + Theo TUI manager (`specservui`) | `specserv/specserv.json`, `specserv/specservui.json` |
| [`suithelloworld`](suithelloworld/) | Desktop GUI | Minimal Suit MVVM "Hello World" click counter with bundled SVG icon | `suithelloworld/suithelloworld.json` |
| [`suitshape3d`](suitshape3d/) | Desktop 3D | Minimal Vulkan 3D spinning cube with `SuitApp`, `VulkanViewport`, framerate & speed controls | `suitshape3d/suitshape3d.json` |
| [`suitshowcase`](suitshowcase/) | Desktop GUI | Comprehensive 18-route Suit widget, Fabric material/theme, FocusNav, and Vulkan 3D showcase | `suitshowcase/suitshowcase.json` |
| [`specedit`](specedit/) | Desktop IDE/Editor | Full multi-tab code editor with syntax highlighting, file tree, undo history, and settings | `specedit/specedit.json` |
| [`specterm`](specterm/) | Desktop Terminal | Tabbed VT100/ANSI terminal emulator built with `base:suit`, `base:scrap`, and POSIX `Pty` | `specterm/specterm.json` |

## Building & Testing

Build any example from the repository root with `specbuild`:

```bash
bin/specbuild examples/helloworld/helloworld.json
bin/specbuild examples/specedit/specedit.json --release
```

Run all 14 example test suites with `specunit`:

```bash
bin/specunit --spec=bin/spec --tests=examples
```
