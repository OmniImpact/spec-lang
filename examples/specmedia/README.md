# SpecMedia

Third-party media library inspector and image/audio/video player built in Spec with `base:media`, `base:audio`, `base:suit`, `base:scrap`, `base:stitch`, and `base:wardrobe`.

## Architecture

- **Model (`src/model/`)**: `MediaKind` (`IMAGE`, `VIDEO`, `AUDIO`).
- **Interfaces (`src/coordinator/interfaces/`)**: `ISpecMediaCoordinator`, `IMediaPlayer` (`NoOpMediaPlayer`), `MediaTabEntry`.
- **Coordinators (`src/coordinator/`)**: `SpecMediaCoordinator` (inspects `MediaRegistry` and manages opened decoder tabs) and `MediaPlayerController` (thread-safe `SpinLock`-synchronized stream playback and audio output).
- **Views (`src/view/`)**: `SpecMediaView` (`SuitView`), `MediaImageScrap`, `MediaVideoScrap`, and `MediaFitBlit` (`DrawContext:blitArgbScaled`).

## Build & Test

`specmedia.json` enables `"stb_image"`, `"miniaudio"`, and `{ "name": "ffmpeg", "external": true }`, which places FFmpeg shared libraries next to the executable in `<output_dir>/libs/` instead of embedding them inside the binary.

```bash
bin/specbuild examples/specmedia/specmedia.json
bin/specunit -t examples/specmedia/tests
bin/speclint examples/specmedia
```
