# `base:cli:cleo` API Reference

Complete reference for all classes, enums, methods, and parameters in `base:cli:cleo`.

---

## Table of Contents

- [Cleo](#cleo)
- [CleoSection](#cleosection)
- [CleoSlot](#cleoslot)
- [CleoTheme](#cleotheme)
- [CleoColor & CleoColorSpec](#cleocolor--cleocolorspec)
- [CleoWidth & CleoWidthSpec](#cleowidth--cleowidthspec)
- [CleoImage](#cleoimage)
- [CleoText](#cleotext)
- [CleoRenderer](#cleorenderer)
- [CleoSurfaceState](#cleosurfacestate)
- [BorderGlyphs](#borderglyphs)
- [Enums](#enums) (`BorderStyle`, `TitlePlacement`, `CleoSlotKind`, `ThrobberShape`, `ThrobberEffect`)

---

## `Cleo`

Root terminal UI surface controller ([Cleo.spec](Cleo.spec)). Owns a [CleoSurfaceState](#cleosurfacestate) and an ordered list of [CleoSection](#cleosection)s.

### Constructor & Factories

- **`init(String is title: '', CleoTheme is theme: CleoTheme:rounded(), CleoWidth is width: CleoWidth:percent(pct: 100), Int is minWidthCols: 24, Int is maxWidthCols: 0, Int is tickIntervalMs: 140, Boolean is altScreen: false, Boolean is directOutput: false)`**
  Initializes a new `Cleo` surface with a default unnamed section.
  - `minWidthCols` / `maxWidthCols`: Clamp bounds applied when resolving `width` (`maxWidthCols: 0` means no upper cap beyond terminal width).
  - `tickIntervalMs`: Timer interval in milliseconds for throbber animation when running live in a TTY (`<= 0` disables automatic ticks).
  - `altScreen`: Enter/exit the terminal alternate screen buffer in live TTY mode.
  - `directOutput`: Stream `LINE` slots immediately line-by-line rather than maintaining an in-place diffed frame.
- **`held toolUi(String is title, Boolean is directOutput: false) -> Cleo`**
  Creates a standard grayscale rounded `Cleo` surface (`CleoTheme:tool()`, `CleoWidth:percent(pct: 100)`).
- **`held open(ThreadScope is scope, String is title: '', CleoTheme is theme: CleoTheme:rounded(), CleoWidth is width: CleoWidth:percent(pct: 100), Int is tickIntervalMs: 140, Boolean is altScreen: false, Function is body)`**
  Opens a scoped live `Cleo` session on `scope`, calls `start(scope: scope)`, registers `finish()` via `Defer:push`, and invokes `body(ui)`.

### Sections

- **`section() -> CleoSection`**
  Returns the surface's default section.
- **`addSection(String is title: '', CleoColor is titleColor: CleoColor:default(), CleoColor is titleBgColor: CleoColor:default(), TitlePlacement is titlePlacement: TitlePlacement:INLINE_BORDER, CleoColor is fgColor: CleoColor:default(), CleoColor is bgColor: CleoColor:default()) -> CleoSection`**
  Creates and appends a new section, inheriting any unset colors from `state:theme`. If the initial default section is still empty and untitled, it is replaced in-place by this section.
- **`addToolSection(String is title) -> CleoSection`**
  Adds a section pre-styled with `CleoTheme:tool()` colors and `TitlePlacement:INLINE_BORDER`.

### Lifecycle & Rendering

- **`start(ThreadScope is scope)`**
  Starts live rendering on `scope`. In TTY mode (when `directOutput` is `false`), enables VT processing, hides the cursor (and enters alt-screen if configured), flushes the initial frame, and starts the animation interval timer. In `directOutput` mode, emits the top frame and any existing `LINE` slots.
- **`startDirect()`**
  Starts direct line-by-line streaming mode without requiring a `ThreadScope`, emitting the top border and any existing `LINE` slots.
- **`setDirectOutput(Boolean is enabled)`**
  Toggles `directOutput` on the surface state.
- **`tick()`**
  Increments `tickCount`, marks dirty, and flushes if running.
- **`flush()`**
  Immediately flushes pending updates (either emitting direct slots or running `CleoRenderer:flushUnlocked`).
- **`buildFrameLines() -> Array of String`**
  Thread-safely builds and returns the current frame lines without writing to stdout.
- **`render()`**
  One-shot snapshot render: prints `buildFrameLines()` to stdout with no timers or cursor control.
- **`commitLine(String is text, CleoColor is color: CleoColor:default())`**
  Queues a permanent unframed line to be printed above the live frame on the next flush (flushes immediately if running).
- **`commitSlot(CleoSection is section, CleoSlot is slot)`**
  Renders `slot` inside `section`'s framing and commits it permanently above the live frame (or emits it immediately in `directOutput` mode).
- **`finish()`**
  Stops any active timer, exits alt-screen if entered, emits the final frame (`flushFinalUnlocked`), restores the cursor in TTY mode, and calls `unbind()` on all sections.

---

## `CleoSection`

Titled bordered section belonging to a `Cleo` surface ([CleoSection.spec](CleoSection.spec)).

### Imperative Slot Factories

All slot factories return a thread-safe [CleoSlot](#cleoslot) handle:

- **`addLine(String is text, CleoColor is color: CleoColor:default(), String is rightText: '', Boolean is bold: false, Boolean is wrap: false) -> CleoSlot`**
  Appends a text row. Set `wrap: true` to wrap long lines at word/character boundaries instead of truncating.
- **`addThrobber(String is text, CleoColor is color: CleoColor:default(), String is rightText: '') -> CleoSlot`**
  Appends a Braille spinner throbber row.
- **`addShapeThrobber(ThrobberShape is shape: ThrobberShape:DOT, ThrobberEffect is effect: ThrobberEffect:BLINK, String is text: '', CleoColor is color: CleoColor:default(), Array of CleoColor is palette: Array(), String is rightText: '', Boolean is queued: false) -> CleoSlot`**
  Appends a customizable shape throbber row with spin/blink/color-cycle effects.
- **`addProgress(String is text: '', CleoColor is stage1Color: CleoColor:ansi(code: 252), CleoColor is stage2Color: CleoColor:ansi(code: 243), CleoColor is trackColor: CleoColor:ansi(code: 236), Boolean is showTwoStagePercent: true) -> CleoSlot`**
  Appends a two-stage overlaid progress bar row.
- **`addImage(CleoImage is image) -> CleoSlot`**
  Appends a TrueColor half-block pixel canvas block.
- **`addAsciiImage(Array of String is lines) -> CleoSlot`**
  Appends pre-formatted multi-line ASCII/ANSI art rows.

### Reactive CIMV Bindings (`base:signal`)

- **`addBoundLine(TextEmitter is text, TextEmitter is rightText: (initial: ''), CleoColor is color: CleoColor:default(), Boolean is bold: false, Boolean is wrap: false) -> CleoSlot`**
  Creates a `LINE` slot initialized from `text:current()` / `rightText:current()` and updates it automatically when either emitter emits.
- **`addBoundProgress(TextEmitter is text, FloatEmitter is stage1, FloatEmitter is stage2: (initial: 0.0), CleoColor is stage1Color: CleoColor:ansi(code: 252), CleoColor is stage2Color: CleoColor:ansi(code: 243), CleoColor is trackColor: CleoColor:ansi(code: 236), Boolean is showTwoStagePercent: true) -> CleoSlot`**
  Creates a `PROGRESS` slot bound to `text`, `stage1`, and optional `stage2` emitters.
- **`bindLines(StringListEmitter is items, CleoColor is color: CleoColor:default(), Boolean is bold: false, Boolean is wrap: false)`**
  Synchronizes a dynamic list of `LINE` slots with `items`, reusing existing slots and marking excess slots removed when the list shrinks.
- **`unbind()`**
  Disposes all `Collector`s registered by `addBoundLine`, `addBoundProgress`, and `bindLines`. Called automatically by `Cleo:finish()`.

### Section Configuration & Ordering

- **`setTitle(String is title)`**: Updates the section title and marks dirty.
- **`setColors(CleoColor is fgColor: CleoColor:default(), CleoColor is bgColor: CleoColor:default())`**: Updates section foreground/background colors.
- **`promoteResolved(CleoSlot is target)`**: Moves a resolved throbber slot ahead of unresolved slots when `groupResolvedFirst` is `true`.
- **`activeSlots() -> [CleoSlot]`**: Returns non-removed slots in display order.
- **`hasActiveSlots() -> Boolean`**: Returns `true` if any slot is not removed.

---

## `CleoSlot`

Typed handle for a row or multi-line block inside a `CleoSection` ([CleoSlot.spec](CleoSlot.spec)). All mutating methods synchronize on the owning `CleoSurfaceState` and mark the surface dirty.

- **`update(String is text, String is rightText: '')`**: Updates primary text (and `rightText` if non-empty).
- **`setColor(CleoColor is color)`**: Updates the slot's foreground color.
- **`resolve(String is badge, String is text, CleoColor is color: CleoColor:default(), String is rightText: '')`**: Transitions a throbber slot to resolved state with a static `badge` (e.g., `'✔'` or `'✘'`).
- **`reopen(String is text, CleoColor is color: CleoColor:default(), String is rightText: '')`**: Reverts a resolved or queued throbber slot back to active animation.
- **`updateProgress(String is text, Float is stage1, Float is stage2: 0.0, String is rightText: '')`**: Updates progress label and stage fractions (`0.0`..`1.0`).
- **`updateImage(CleoImage is image)`**: Replaces the canvas of an `IMAGE` slot.
- **`remove()`**: Marks the slot as removed so it is omitted from future frames.
- **Internal render helpers**: `shapeOnGlyph`, `shapeOffGlyph`, `effectivePrefix`, `styleLine`, `formatRowWithRight`, `renderInnerLines`.

---

## `CleoTheme`

Visual theme value object ([CleoTheme.spec](CleoTheme.spec)).

### Fields & `init(...)` Parameters
`titleColor`, `titleBgColor`, `outerBorder` (`BorderStyle:ROUNDED`), `dividerBorder` (`BorderStyle:THIN`), `borderColor`, `dividerColor`, `fgColor`, `bgColor`, `sectionTitleColor`, `sectionTitleBgColor`, `sectionTitlePlacement` (`TitlePlacement:INLINE_BORDER`).

### Presets
- **`held rounded() -> CleoTheme`**: Default rounded outer border with thin dividers.
- **`held plain() -> CleoTheme`**: `BorderStyle:NONE` for both outer border and dividers.
- **`held tool() -> CleoTheme`**: Standard grayscale 256-color rounded theme used by Spec CLI tools.

---

## `CleoColor` & `CleoColorSpec`

Unified terminal color ([CleoColor.spec](CleoColor.spec)).

- **`CleoColorSpec`**: Sum enum `Default | Ansi(Int is code) | Rgb(Int is r, Int is g, Int is b)`.
- **Factories**: `default() -> CleoColor`, `ansi(Int is code) -> CleoColor`, `rgb(Int is r, Int is g, Int is b) -> CleoColor`.
- **Methods**: `isSet() -> Boolean`, `fgSeq() -> String`, `bgSeq() -> String`.

---

## `CleoWidth` & `CleoWidthSpec`

Surface width specification ([CleoWidth.spec](CleoWidth.spec)).

- **`CleoWidthSpec`**: Sum enum `Percent(Int is pct) | Px(Int is pixels, Int is cellPx) | Cols(Int is count)`.
- **Factories**: `percent(Int is pct) -> CleoWidth`, `px(Int is pixels, Int is cellPx: 8) -> CleoWidth`, `cols(Int is count) -> CleoWidth`.
- **`resolve(Int is termWidth, Int is minCols: 20, Int is maxCols: 0) -> Int`**: Resolves to a column count clamped to `[min(termWidth, minCols), termWidth]` (and `<= maxCols` when `maxCols > 0`).

---

## `CleoImage`

Half-block 24-bit TrueColor pixel canvas ([CleoImage.spec](CleoImage.spec)). Packs 2 vertical pixels per terminal row using `▀` with foreground/background RGB ANSI sequences.

- **`init(Int is pixelWidth, Int is pixelHeight)`**: Allocates a zero-initialized RGB pixel buffer.
- **`setPixel(Int is x, Int is y, Int is r, Int is g, Int is b)`**: Sets RGB pixel at `(x, y)` (out-of-bounds coordinates are ignored).
- **`renderLines() -> Array of String`**: Encodes pixel pairs into TrueColor terminal rows.

---

## `CleoText`

ANSI-aware UTF-8 string measurement and layout helpers ([CleoText.spec](CleoText.spec)).

- **`repeatStr(String is s, Int is count) -> String`**
- **`utf8SeqLen(Int is b0) -> Int`**
- **`charDisplayWidth(String is s, Int is idx, Int is len) -> Int`**: Returns `0` for combining marks, `2` for wide CJK/emoji codepoints, `1` otherwise.
- **`displayWidth(String is text) -> Int`**: Measures visible columns while skipping ANSI CSI/OSC escape sequences.
- **`truncate(String is text, Int is maxCols) -> String`**: Truncates at `maxCols` visible columns with `'…'` and appends `Ansi:reset()` if truncated.
- **`widthCutByte(String is text, Int is maxCols) -> Int`**: Byte offset of the first `maxCols` visible columns.
- **`atomsOf(String is text) -> Array of String`**: Splits text into ANSI-preserving word/whitespace tokens.
- **`wrap(String is text, Int is maxCols) -> Array of String`**: Word-wraps text to `maxCols` (falling back to character-level breaks for overlong tokens).
- **`padRight(String is text, Int is width) -> String`**: Pads `text` on the right with spaces to reach `width` visible columns.

---

## `CleoRenderer`

Stateless frame builder and terminal diff/rewind emitter ([CleoRenderer.spec](CleoRenderer.spec)).

- **`buildRuleLine(...) -> String`**: Builds top/bottom/divider border rules with optional `INLINE_BORDER` title.
- **`buildHeaderRow(...) -> String`**: Builds a full-width `HEADER_ROW` title bar.
- **`appendSlotRows(...)`**: Appends a slot's rendered inner lines wrapped in outer border chrome.
- **`buildFrameLines(CleoSurfaceState is st, [CleoSection] is sections) -> Array of String`**: Renders the entire surface into an array of lines.
- **`emitDirectTop(CleoSurfaceState is st)`** / **`emitDirectSlot(CleoSurfaceState is st, CleoSection is sec, CleoSlot is slot)`**: Direct streaming emitters.
- **`computeRewindLines(...) -> Int`**: Accounts for terminal line wrapping when rewinding the cursor.
- **`flushUnlocked(CleoSurfaceState is st, [CleoSection] is sections)`**: Diffs against `st:prevLines`, rewinds changed lines, prints `pendingCommits`, and emits updated rows.
- **`flushFinalUnlocked(CleoSurfaceState is st, [CleoSection] is sections)`**: Emits the final clean frame on `finish()`.

---

## `CleoSurfaceState`

Per-surface synchronized state ([CleoSurfaceState.spec](CleoSurfaceState.spec)). Owns a dedicated OS mutex (`Thread:mutexCreate()` / `mutexDestroy()`) and exposes:

- **`sync(Function is action)`**: Acquires the surface mutex, pushes `Thread:mutexUnlock` via `Defer:push`, and executes `action()`.
- **`allocSlotId() -> Int`**: Allocates a monotonic slot ID (caller holds lock).
- **`markDirty()`**: Flags the surface for re-render on the next flush.

---

## `BorderGlyphs`

Box-drawing glyph bundle ([BorderGlyphs.spec](BorderGlyphs.spec)) with `forStyle(BorderStyle is style) -> BorderGlyphs`.

---

## Enums

- **`BorderStyle`** ([BorderStyle.spec](BorderStyle.spec)): `NONE`, `ASCII`, `THIN`, `THICK`, `DOUBLE`, `ROUNDED`, `DASHED`.
- **`TitlePlacement`** ([TitlePlacement.spec](TitlePlacement.spec)): `INLINE_BORDER`, `HEADER_ROW`.
- **`CleoSlotKind`** ([CleoSlotKind.spec](CleoSlotKind.spec)): `LINE`, `THROBBER`, `SHAPE_THROBBER`, `PROGRESS`, `IMAGE`, `ASCII`.
- **`ThrobberShape`** ([ThrobberShape.spec](ThrobberShape.spec)): `DOT`, `CIRCLE`, `CIRCLE_DOT`, `DIAMOND`, `SQUARE`, `STAR`, `TRIANGLE`, `ASCII_DOT`.
- **`ThrobberEffect`** ([ThrobberEffect.spec](ThrobberEffect.spec)): `SPIN`, `BLINK`, `COLOR_CYCLE`, `BLINK_AND_COLOR`.
