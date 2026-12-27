# `base` Standard Library

The `base` namespace provides Spec's standard library. Most packages include a `README.md` overview, a `DOCS.md` guide with anchored examples, and `.spec` API docblocks.

## Core, Collections & Data

| Package | Summary | Docs |
|---|---|---|
| `base:core` | `Any`, `Object`, `Class`, `Partial`, `Interface`, `Enum`, `Stringable`, `Equatable`, `Comparable`, `Str`, `String`, `Result`, `SpecError` (`Form` via `plugins/specobj/`) | [README](core/README.md) |
| `base:struct` | `Array`, `Map`, `List`, `Deque`, `Stack`, `HashSet`, `PriorityQueue`, `Tree`, `TreeMap`, `TreeSet`, `Sort` | [README](struct/README.md) |
| `base:iterator` | Decoupled `Loop`, `LoopControl`, `LoopCallback` | [README](iterator/README.md) |
| `base:data` | `Json`, `JsonMapper`, `JsonModel`, `Csv`, `Xml`, `BinaryWriter`, `BinaryReader`, `AppConfig`, `ToolchainConfig` | [README](data/README.md) |
| `base:compress` | Streaming `Gzip`, `Deflate`, `Crc32`, `CompressError` | [README](compress/README.md) |
| `base:regex` | Pure-Spec regex engine (`Arex`, `ArexPattern`, `RegexError`) | [README](regex/README.md) |
| `base:unicode` | Unicode codepoint & UTF-8 helpers (`Unicode`) | [README](unicode/README.md) |
| `base:text` | Text edits and unified diffs (`TextEdit`, `PatchHunk`, `Patch`) | [README](text/README.md) |
| `base:cli` | Manifest-driven CLI parser (`Cli`, `CliOption`) | [README](cli/README.md) |
| `base:lint` | In-source lint overrides (`SpecLintOverrides`, `LintRuleId`) | [README](lint/README.md) |

## System, Concurrency, Math & Networking

| Package | Summary | Docs |
|---|---|---|
| `base:sys` | `Conditional`, `Loops`, `File`, `Dir`, `Path`, `IpcChannel`, `FileWatcher`, `Time`, `DateTime`, `Process`, `SyncQueue`, `Locked` | [README](sys/README.md) |
| `base:sys:thread` | `ThreadScope`, `Task`, `TaskWorker`, `ServiceWorker`, `ThreadPool`, `Mutex`, `ItemMapper`, `ItemVisitor` | [README](sys/thread/README.md) |
| `base:signal` | Reactive emitters & collectors (`SignalBag`, `TextEmitter`, `IntEmitter`, `BoolEmitter`, `ListEmitter`) | [README](signal/README.md) |
| `base:math` | Trigonometry, rounding, RNG, `Vector`, `Matrix`, `Stats` | [README](math/README.md) |
| `base:math:crypto` | `Sha1`, `Sha256`, `Sha512`, `Pbkdf2`, `Ed25519`, `X25519`, `P256`, `ChaCha20Poly1305`, `Aes128Gcm`, `Aes256Gcm`, `Jwt`, `Pem`, `X509` | [README](math/crypto/README.md) |
| `base:net` | `Socket`, `UdpSocket`, `Url`, `Http`, `HttpServer`, `HttpRouter`, `WebSocket`, `WsHub`, `FtpClient`, `FtpServer` | [README](net/README.md) |
| `base:net:tls` | Pure-Spec TLS 1.3 (`TlsClient`, `TlsServer`, `TlsServerSession`, `TlsVerifier`) | [README](net/tls/README.md) |
| `base:audio` | Raw PCM audio output & DSP effects (`Audio`, `AudioEffectStack`, `PitchShiftEffect`, `PlaybackSpeedEffect`) | [README](audio/README.md) |
| `base:media` | Opt-in third-party codecs (`MediaRegistry`, `MediaImage`, `MediaStream`) via `stb_image`, `miniaudio`, `ffmpeg` | [README](media/README.md) |

## Desktop GUI, Charts, 2D/3D Graphics & Terminal UI

| Package | Summary | Docs |
|---|---|---|
| `base:fiber` | Pure-Spec SIMD ARGB8888 pixel blending, blitting, and filtering | [README](fiber/README.md) |
| `base:loom` | Pure-Spec 2D geometry rasterizers (AET polygons, curves, SDF shadows) | [README](loom/README.md) |
| `base:fabric` | 2D vector engine, `Color`, `DrawContext`, `AnimTrack`, fills | [README](fabric/README.md) |
| `base:fabric:svg` | Pure-Spec SVG parser & rasterizer (`SvgAsset`, `SvgDoc`, `SvgImage`, `SvgRenderer`) | [README](fabric/svg/README.md) |
| `base:suit` | Multi-threaded Suit windowing, `SuitApp`, `Theme`, `SuitCanvas`, `SuitFont` | [README](suit/README.md) |
| `base:suit:layout` | Constraint layout (`Node`, `Column`, `Row`, `GridFlexH`, `NavStack`, `Size`/`Rect`/`Constraints` `Form`s) | [README](suit/layout/README.md) |
| `base:scrap` | Composable widgets (`Button`, `Clickable`, `Label`, `ScrollView`, `Spinner`, `Dialog`, `VulkanViewport`) | [README](scrap/README.md) |
| `base:stitch` | Declarative reactive widget wrappers binding `base:signal` emitters to `scrap`/`suit`/`chart` | [README](stitch/README.md) |
| `base:wardrobe` | Composite views (`AboutDialog`, `RecentDocumentsView`, `MarkdownView`, `CodeEditorView`, `TreeView`, `TableView`, `Popover`) | [README](wardrobe/README.md) |
| `base:wardrobe:canvas` | Interactive 2D vector canvas (`CanvasView`, `CanvasLayer`, `CanvasOverlay`) | [README](wardrobe/canvas/README.md) |
| `base:wardrobe:file` | Native-style `FileDialog`, `FileBrowserView`, and pinned locations | [README](wardrobe/file/README.md) |
| `base:wardrobe:highlighter` | Pluggable syntax highlighters (`HighlighterSpec`, `SyntaxTheme`) | [README](wardrobe/highlighter/README.md) |
| `base:wardrobe:terminal` | Terminal emulator view (`TerminalView`, `TerminalBuffer`, `AnsiParser`) | `wardrobe/terminal/` |
| `base:chart` | Layered reactive vector charts (`Chart`, `LineLayer`, `BarLayer`, `ArcGaugeLayer`, `StackedLineLayer`) | [README](chart/README.md) |
| `base:mold` | 3D math & Vulkan mesh/SPIR-V helpers (`Mat4`, `CubeMesh`, `SphereMesh`, `SpirvBuilder`) | [README](mold/README.md) |
| `base:theo` | Reactive terminal UI framework (`Frame`, `Col`, `Button`, `CodeTextArea`) | [README](theo/README.md) |
| `base:cli:cleo` | Thread-safe terminal progress, bordered sections, and reactive CLI UI (`Cleo`) | [README](cli/cleo/README.md) |

## Developer Tooling

| Package | Summary | Docs |
|---|---|---|
| `base:tooling` | Pure-Spec APIs for `analysis`, `build`, `init`, `install`, `lint` (+ 51 rules), `unit`, `lsp`, `debug` | [README](../../../tooling/README.md) |
