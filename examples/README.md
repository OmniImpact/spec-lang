# Spec Examples

Self-contained example applications demonstrating Spec across CLI tools, debuggers, terminal dashboards, full terminal apps, HTTP servers, real-time audio synthesis, parallel compute, Vulkan 3D, and desktop GUIs. Every application follows Spec's **CIMV** app architecture (`ARCHITECTURE-SPEC.md`), passes `bin/speclint` with zero warnings, and includes a `specunit` test suite.

| Example | Category | Highlights | Manifest |
| --- | --- | --- | --- |
| [`helloworld`](helloworld/) | CLI | Minimal entry point, `base:cli`, `base:sys:Output`, `specunit` | `helloworld/helloworld.json` |
| [`helloworld-core`](helloworld-core/) | Core Spec CLI | Zero `specobj`/`specstruct` — uses only `Any`, multiple inheritance, bare abstract methods, `init()`, and long-hand `List(...)`, interoperating with `stdlib` via `"libraries"` | `helloworld-core/helloworld-core.json` |
| [`cleodbg`](cleodbg/) | CLI Debugger | Pure-Spec terminal debugger built on `base:tooling:debug` + `base:cli:cleo` | `cleodbg/cleodbg.json` |
| [`cleopi`](cleopi/) | Terminal Dashboard | Multi-threaded Monte Carlo π benchmark, `Parallel`, `ThreadScope`, `base:cli:cleo` | `cleopi/cleopi.json` |
| [`cleoweather`](cleoweather/) | Terminal / HTTP | Async `base:net:Http` NWS forecast viewer, `Json`, `Result`/`SpecError`, `base:cli:cleo` | `cleoweather/cleoweather.json` |
| [`theoedit`](theoedit/) | TUI App | Multi-screen terminal text editor & file manager on `base:theo` | `theoedit/theoedit.json` |
| [`theojack`](theojack/) | TUI Game | Blackjack game with bundled JSON rules, saved options, custom `CardView` on `base:theo` | `theojack/theojack.json` |
| [`theofractal`](theofractal/) | TUI Compute | 7 real-time fractals with parallel rendering, anti-aliasing, and deep zoom on `base:theo` | `theofractal/theofractal.json` |
| [`theosynth`](theosynth/) | TUI Audio | 3-octave polyphonic synthesizer with Karplus-Strong piano/pluck voices on `base:audio` + `base:theo` | `theosynth/theosynth.json` |
| [`specserv`](specserv/) | HTTP Server + TUI | Multi-site HTTP/1.1 server (`specserv`) with dynamic `.spec` pages + Theo TUI manager (`specservui`) | `specserv/specserv.json`, `specserv/specservui.json` |
| [`suithelloworld`](suithelloworld/) | Desktop GUI | Minimal Suit CIMV "Hello World" click counter with hoisted interface, method refs, and bundled SVG icon | `suithelloworld/suithelloworld.json` |
| [`suitshape3d`](suitshape3d/) | Desktop 3D | Minimal Vulkan 3D spinning cube with `SuitApp`, `VulkanViewport`, framerate & speed controls | `suitshape3d/suitshape3d.json` |
| [`suitshowcase`](suitshowcase/) | Desktop GUI | Comprehensive 18-route Suit/Stitch/Wardrobe gallery, live Material/Theme editor, FocusNav, and Vulkan 3D | `suitshowcase/suitshowcase.json` |
| [`specedit`](specedit/) | Desktop IDE/Editor | Full multi-tab code editor with syntax highlighting, file tree, undo history, conflict resolution, and settings | `specedit/specedit.json` |
| [`specdraw`](specdraw/) | Desktop Vector Editor | Multi-layer SVG vector editor with `CanvasView`, advanced multi-stop gradients, embedded images, palette editor, and custom cursors | `specdraw/specdraw.json` |
| [`specmedia`](specmedia/) | Desktop Media Player | Third-party codec inspector & image/audio/video player using `base:media` (`stb_image`, `miniaudio`, `ffmpeg`) | `specmedia/specmedia.json` |
| [`specterm`](specterm/) | Desktop Terminal | Tabbed desktop terminal emulator built with `base:suit`, `base:scrap`, `ThreadScope`, and `base:sys:Pty` | `specterm/specterm.json` |
| [`specwidgets`](specwidgets/) | Desktop Widget Designer | Visual desktop widget editor & live runner with canvas, property inspector, variables, and borderless transparent preview window | `specwidgets/specwidgets.json` |
| [`svgrender`](svgrender/) | CLI / Graphics | Pure-Spec SVG to BMP rasterizer built on `base:fabric:svg` | `svgrender/svgrender.json` |

## Building, Linting & Testing

Build any example from the repository root with `specbuild`:

```bash
bin/specbuild examples/helloworld/helloworld.json
bin/specbuild examples/specedit/specedit.json --release
```

Run all example test suites with `specunit`:

```bash
bin/specunit -t examples
```
