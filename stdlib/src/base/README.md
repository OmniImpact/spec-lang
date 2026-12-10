# `base` Standard Library

The `base` namespace provides Spec's complete standard library. Every package below includes a `README.md` overview, a `DOCS.md` guide with anchored examples, and `.spec` API docblocks.

## Core, Collections & Data

| Package | Summary | Docs |
|---|---|---|
| `base:core` | Root `Any`, `Class`, `Enum`, `String`, `Result`, `SpecError` | [README](core/README.md) |
| `base:struct` | `Array`, `Map`, `List`, `Deque`, `HashSet`, `Stack`, `Sort` | [README](struct/README.md) |
| `base:iterator` | Decoupled `Loop`, `LoopControl`, `LoopCallback` | [README](iterator/README.md) |
| `base:data` | `Json`, `Csv`, `Xml`, `BinaryWriter`, `BinaryReader`, `AppConfig` | [README](data/README.md) |
| `base:compress` | `Gzip`, `Deflate`, `Crc32` | [README](compress/README.md) |
| `base:regex` | Pure-Spec regex engine (`Arex`, `ArexPattern`) | [README](regex/README.md) |
| `base:unicode` | Unicode codepoint & UTF-8 helpers (`Unicode`) | [README](unicode/README.md) |
| `base:text` | Text-editing helpers (`TextBuffer`, `TextPos`, `TextSelection`) | [README](text/README.md) |
| `base:cli` | Manifest-driven CLI parser (`Cli`, `CliOption`) | [README](cli/README.md) |

## System, Concurrency, Math & Networking

| Package | Summary | Docs |
|---|---|---|
| `base:sys` | `Conditional`, `Loops`, `File`, `Dir`, `Path`, `FileWatcher`, `Time` | [README](sys/README.md) |
| `base:sys:thread` | `ThreadScope`, `Task`, `Channel`, `Flow`, `Shared`, `ReadOnly` | [README](sys/thread/README.md) |
| `base:signal` | Reactive emitters & collectors (`SignalBag`, `TextEmitter`) | [README](signal/README.md) |
| `base:math` | Trigonometry, rounding, RNG, `Vector`, `Matrix`, `Stats` | [README](math/README.md) |
| `base:math:crypto` | `Sha256`, `X25519`, `ChaCha20Poly1305`, `Aes128Gcm`, `Ed25519`, `X509` | [README](math/crypto/README.md) |
| `base:net` | `Socket`, `Url`, `Http`, `HttpServer`, `FtpClient` | [README](net/README.md) |
| `base:net:tls` | Pure-Spec TLS 1.3 (`TlsClient`, `TlsServer`, `TlsVerifier`) | [README](net/tls/README.md) |
| `base:audio` | Raw PCM audio output (`Audio`) | [README](audio/README.md) |

## Desktop GUI, 2D/3D Graphics & Terminal UI

| Package | Summary | Docs |
|---|---|---|
| `base:fabric` | 2D vector engine, `Color`, `DrawContext`, `AnimTrack`, fills | [README](fabric/README.md) |
| `base:fabric:svg` | Pure-Spec SVG parser & rasterizer (`SvgRenderer`, `SvgDoc`) | [README](fabric/svg/README.md) |
| `base:suit` | Multi-threaded Suit windowing, `SuitApp`, `Theme`, `SuitCanvas` | [README](suit/README.md) |
| `base:suit:layout` | Constraint layout (`Node`, `Column`, `Row`, `GridFlexH`, `NavStack`) | [README](suit/layout/README.md) |
| `base:scrap` | Composable widgets (`Button`, `Label`, `ScrollView`, `Bar`, `Dialog`) | [README](scrap/README.md) |
| `base:wardrobe` | Composite views (`MarkdownView`, `CodeEditorView`, `TreeView`, `TableView`) | [README](wardrobe/README.md) |
| `base:wardrobe:file` | Native-style `FileDialog` & pinned locations | [README](wardrobe/file/README.md) |
| `base:wardrobe:highlighter` | Pluggable syntax highlighters (`HighlighterSpec`, `SyntaxTheme`) | [README](wardrobe/highlighter/README.md) |
| `base:mold` | 3D math & Vulkan mesh/SPIR-V helpers (`Mat4`, `CubeMesh`, `SpirvBuilder`) | [README](mold/README.md) |
| `base:theo` | Reactive terminal UI framework (`Frame`, `Col`, `Button`, `CodeTextArea`) | [README](theo/README.md) |
| `base:cli:cleo` | Thread-safe terminal progress, bordered sections, and reactive CLI UI (`Cleo`) | [README](cli/cleo/README.md) |

## Developer Tooling & Document Processing

| Package | Summary | Docs |
|---|---|---|
| `base:tooling` | Pure-Spec APIs for `build`, `init`, `lint` (+ `lint:rules`), `unit`, `lsp`, `debug` | [README](tooling/README.md) |
| `base:stitch` | Pure-Spec document, rich-text, and layout engine (`stdlib/src/base/stitch/`) | `stitch/` |
