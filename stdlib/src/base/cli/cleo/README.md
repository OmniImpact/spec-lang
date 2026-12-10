# `base:cli:cleo`

**Command Line Enhanced Output** — a flicker-free, thread-safe terminal UI toolkit for Spec CLI tools and CIMV applications.

`base:cli:cleo` provides themed bordered frames, titled sections, typed `CleoSlot` row/block handles, reactive `base:signal` `Emitter` bindings, animated throbbers, two-stage progress bars, TrueColor half-block pixel canvases (`CleoImage`), and direct line-by-line streaming mode.

See [DOCS.md](DOCS.md) for the complete symbol-by-symbol API reference.

---

## Architecture & Core Concepts

- **`Cleo` (Surface):** Owns the frame configuration (`title`, `theme`, `width`, `tickIntervalMs`, `altScreen`, `directOutput`), manages sections, drives the optional animation timer (`start(scope:)` / `Cleo:open(...)`), and emits frames via `CleoRenderer`.
- **`CleoSurfaceState` (Synchronization):** Each `Cleo` surface owns an isolated OS mutex (`CleoSurfaceState`). All slot mutations, section additions, and frame flushes acquire that surface's mutex via `state:sync(action:)` with a `Defer` unlock guard, making multi-threaded updates safe without global locks.
- **`CleoSection` (Layout Group):** Groups related `CleoSlot`s under an optional section header and divider. Supports both imperative slot factories (`addLine`, `addThrobber`, `addProgress`, `addImage`, ...) and reactive `base:signal` bindings (`addBoundLine`, `addBoundProgress`, `bindLines`).
- **`CleoSlot` (Typed Handle):** Returned by every `add*` method on `CleoSection`. Callers mutate rows directly via `update`, `setColor`, `resolve`, `reopen`, `updateProgress`, `updateImage`, or `remove` without tracking integer row indices.
- **Rendering Modes:**
  - **Live TTY Mode (`Cleo:open` / `start(scope:)` + `finish()`):** Hides the cursor, diffs and rewinds only changed lines on each tick or `flush()`, and emits the final clean frame on `finish()`.
  - **One-Shot Snapshot (`render()`):** Builds and prints the current framed layout once with no timers or cursor-control sequences.
  - **Direct Streaming Mode (`startDirect()` or `directOutput: true`):** Immediately streams `LINE` slots and `commitSlot()` calls line-by-line as they are added, ideal for piped logs or non-interactive CI output.

---

## Examples

### 1. Scoped Live Session (`Cleo:open`) with Throbbers & Progress
`Cleo:open` starts the live render loop on a `ThreadScope` and guarantees `ui:finish()` runs on scope exit via `Defer`.

```spec
merge [[String]] is using: [
	['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, as CleoColor()]],
	['base', 'sys', 'thread', ThreadScope],
	['base', 'sys', as Time()]
];

ThreadScope:open(body: { (ThreadScope is scope)
	Cleo:open(scope: scope, title: ' Build Pipeline ', body: { (Cleo is ui)
		local CleoSection is stages: ui:addToolSection(title: ' Stages ');
		local CleoSlot is compileRow: stages:addThrobber(text: 'Compiling modules...');
		local CleoSlot is bar: stages:addProgress(text: 'Linking');

		Time:sleep(ms: 250);
		compileRow:resolve(
			badge: '✔',
			text: 'Compiled 12 modules',
			color: CleoColor:ansi(code: 255),
			rightText: '250ms'
		);
		bar:updateProgress(text: 'Linking', stage1: 1.0, stage2: 0.65, rightText: '65%');
		ui:flush();
	});
});
```

### 2. One-Shot Framed Snapshot (`Cleo:toolUi` + `render()`)
For static reports or single-frame summaries without a `ThreadScope`:

```spec
merge [[String]] is using: [
	['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, as CleoColor()]]
];

local Cleo is ui: Cleo:toolUi(title: ' SpecLint ');
local CleoSection is summary: ui:addToolSection(title: ' Summary ');
summary:addLine(text: '16 file(s) linted · 0 warnings', rightText: '✔ CLEAN', bold: true);
ui:render();
```

### 3. Direct Line-by-Line Streaming (`startDirect` & `commitSlot`)
When streaming long-running tool output (or when `directOutput: true` is passed to `Cleo:toolUi`), call `startDirect()` without needing a `ThreadScope`:

```spec
merge [[String]] is using: [
	['base', 'cli', 'cleo', [Cleo, CleoSection, CleoSlot, as CleoColor()]]
];

local Cleo is ui: Cleo:toolUi(title: ' SpecUnit ', directOutput: true);
local CleoSection is suites: ui:addToolSection(title: ' Test Suites ');
ui:startDirect();

local CleoSlot is row: suites:addLine(text: 'TestCleo.spec', rightText: 'running');
row:update(text: 'TestCleo.spec', rightText: 'passed (6/6)');
ui:commitSlot(section: suites, slot: row);
ui:commitLine(text: 'All suites finished.', color: CleoColor:ansi(code: 252));
ui:finish();
```

### 4. Reactive CIMV Bindings (`base:signal`)
Bind View slots directly to Coordinator `Emitter`s (`TextEmitter`, `FloatEmitter`, `StringListEmitter`). `ui:finish()` automatically calls `unbind()` on every section to dispose collectors:

```spec
# Inside a CIMV View method receiving Coordinator emitters:
statusSec:addBoundLine(text: coord:statusText(), rightText: coord:statusPct(), bold: true);
progSec:addBoundProgress(text: coord:progressLabel(), stage1: coord:primaryProgress(), stage2: coord:secondaryProgress());
listSec:bindLines(items: coord:resultRows(), wrap: true);
```

### 5. Custom Themes, Sizing, Shape Throbbers & Pixel Images
```spec
merge [[String]] is using: [
	['base', 'cli', 'cleo', [
		BorderStyle, Cleo, CleoImage, CleoSection, CleoSlot,
		CleoTheme, CleoWidth, ThrobberEffect, ThrobberShape,
		as CleoColor(), as CleoWidth()
	]]
];

local CleoTheme is customTheme: CleoTheme(
	titleColor: CleoColor:rgb(r: 255, g: 220, b: 120),
	outerBorder: BorderStyle:DOUBLE,
	dividerBorder: BorderStyle:THIN,
	borderColor: CleoColor:ansi(code: 244)
);

local Cleo is ui: Cleo(
	title: ' Dashboard ',
	theme: customTheme,
	width: CleoWidth:cols(count: 80)
);

local CleoSection is sec: ui:section();
sec:addShapeThrobber(
	shape: ThrobberShape:DIAMOND,
	effect: ThrobberEffect:COLOR_CYCLE,
	text: 'Streaming telemetry...',
	palette: [CleoColor:ansi(code: 39), CleoColor:ansi(code: 45), CleoColor:ansi(code: 51)]
);

local CleoImage is canvas: CleoImage(pixelWidth: 16, pixelHeight: 4);
canvas:setPixel(x: 0, y: 0, r: 80, g: 200, b: 255);
sec:addImage(image: canvas);
ui:render();
```
