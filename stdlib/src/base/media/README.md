# `base:media`

Opt-in third-party image, audio, and video decoding APIs backed by native libraries declared in a project's `specbuild` manifest (`"libs"`).

## Key Types

- [`MediaRegistry`](MediaRegistry.spec) — Discovers opt-in third-party media libraries linked at build time (`stb_image`, `miniaudio`, `ffmpeg`) and loads bundled or sidecar (`"external": true`) native shared libraries from `libs/`.
- [`MediaImage`](MediaImage.spec) — Decoded raster image backed by `PixelCanvas` (via `stb_image` or `ffmpeg`).
- [`MediaImageCache`](MediaImageCache.spec) — Thread-safe `PixelCanvas` cache supporting local file paths and `data:` URIs.
- [`MediaStream`](MediaStream.spec) — Audio/video decoding stream backed by `miniaudio` or `ffmpeg`.

## Enabling in a Manifest

```json
{
  "libs": ["stb_image", "miniaudio", { "name": "ffmpeg", "external": true }]
}
```

Use `{ "name": "ffmpeg", "external": true }` to place FFmpeg shared libraries next to the executable in `libs/` instead of embedding them inside the binary. See [examples/specmedia/specmedia.json](../../../../examples/specmedia/specmedia.json) and [GETTING_STARTED.md](../../../../GETTING_STARTED.md).
