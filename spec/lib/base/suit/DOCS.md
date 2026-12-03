# `base:suit` Symbol Guides

Detailed usage notes and runnable examples for `base:suit` application lifecycle and theming.

<!-- @before base:suit:SuitApp:run -->
`SuitApp:run` opens the native OS window, spawns the UI worker thread, and pumps OS events until the window closes or `stop()` is called.
<!-- @after base:suit:SuitApp:run -->
```spec
merge [[String]] is using: [
	['base', 'fabric', ThemePreset],
	['base', 'suit', [SuitApp, Theme]],
	['base', 'scrap', Label]
];

local SuitApp is app: SuitApp(title: 'Hello Suit', width: 640, height: 420);
local Theme is theme: Theme();
theme:applyPreset(preset: ThemePreset:LIGHT);
app:setRoot(root: Label(text: 'Hello, Suit2!'));
app:setTheme(theme: theme);
app:run(durationMs: 0);
```

<!-- @before base:suit:ThemeTextStyles:forStyle -->
Use `forStyle` to resolve a `TextStyle` enum (`DISPLAY`, `H1`–`H3`, `BODY`, `CODE`, etc.) to its `TextStyleSpec`.
<!-- @end -->

<!-- @before base:suit:Theme:forPreset -->
Constructs a `Theme` from a `ThemePreset` (`LIGHT` or `DARK`), or switches an existing `Theme` in place via `applyPreset(preset:)`.
<!-- @after base:suit:Theme:forPreset -->
```spec
local Theme is theme: Theme:forPreset(preset: ThemePreset:DARK);
theme:sizes:baseTextPt: 14.0;
app:setTheme(theme: theme);
```

<!-- @before base:suit:SuitApp:setClipboard -->
Queues OS clipboard writes (`setClipboard`) and reads the OS clipboard (`getClipboard`) safely from UI callbacks without locking.
<!-- @after base:suit:SuitApp:setClipboard -->
```spec
app:setClipboard(text: 'Copied from SuitApp');
local String is currentClip: app:getClipboard();
```

<!-- @before base:suit:Material:setAnchor -->
Anchors a `Material` surface to an underlying parent `Material` so translucent or blended fills sample consistently across nested containers.
<!-- @after base:suit:Material:setAnchor -->
```spec
local Material is cardMat: Material(name: 'card');
cardMat:setAnchor(anchor: theme:surface);
```
<!-- @end -->

<!-- @before base:suit:SuitWindow -->
`SuitWindow` wraps a native OS window (`open`, `pollTimeout`, `present`, `setTitle`, `setSize`, `setClipboard`, `getClipboard`, `close`), translating raw OS events into typed [InputEvent] variants.
<!-- @after base:suit:SuitWindow -->
```spec
local SuitWindow is win: SuitWindow(title: 'Demo', width: 800, height: 600);
```

<!-- @before base:suit:SuitCanvas -->
`SuitCanvas` is the ARGB8888 pixel surface (`width`, `height`, `pixelsAddr()`, `clear()`, `dispose()`) targeted by `DrawContext` and composited by [LayerCompositor].
<!-- @after base:suit:SuitCanvas -->
```spec
local SuitCanvas is c: SuitCanvas(width: 256, height: 256);
c:clear(color: 0);
c:dispose();
```

<!-- @before base:suit:SuitFont -->
`SuitFont` wraps font measurement and glyph rendering helpers for Suit widgets using `ThemeSizes` and window DPI scale.
<!-- @after base:suit:SuitFont -->
```spec
local SuitFont is sf: SuitFont();
```

<!-- @before base:suit:SuitClipboard -->
`SuitClipboard` is the toolkit-wide OS clipboard bridge automatically wired by [SuitApp] so text widgets (`TextInput`, `TextArea`, `CodeEditorView`, `MarkdownView`) get copy/cut/paste without per-app setup.
<!-- @after base:suit:SuitClipboard -->
```spec
local SuitClipboard is clip: SuitClipboard:shared;
```

<!-- @before base:suit:LayerBuffer -->
`LayerBuffer` manages a double-buffered [SuitCanvas] (`acquireBack`, `publish`, `dispose`) so the UI worker thread can render frames concurrently while the main thread composites.
<!-- @after base:suit:LayerBuffer -->
```spec
local LayerBuffer is lb: LayerBuffer();
```

<!-- @before base:suit:LayerCompositor -->
`LayerCompositor` composites the UI, Vulkan 3D, and overlay [LayerBuffer]s into the window's present canvas each frame.
<!-- @after base:suit:LayerCompositor -->
```spec
local LayerCompositor is comp: LayerCompositor();
comp:dispose();
```

<!-- @before base:suit:InputQueue -->
`InputQueue` buffers [InputEvent]s produced on the main OS window thread for consumption by [SuitApp]`::uiWorkerLoop`.
<!-- @after base:suit:InputQueue -->
```spec
local InputQueue is iq: InputQueue();
```

<!-- @before base:suit:FocusNav -->
`FocusNav` coordinates keyboard focus traversal (`Tab` / `Shift+Tab`) and pointer click focus transfer (`syncClick`) across the `Node` tree.
<!-- @after base:suit:FocusNav -->
```spec
local FocusNav is nav: FocusNav:shared;
```

<!-- @before base:suit:KeyCode -->
`KeyCode` defines symbolic constants for non-ASCII keyboard keys (`ENTER`, `ESCAPE`, `TAB`, `BACKSPACE`, `DELETE`, `LEFT`, `RIGHT`, `UP`, `DOWN`, `HOME`, `END`, `PAGE_UP`, `PAGE_DOWN`).
<!-- @after base:suit:KeyCode -->
```spec
local Boolean is isEnter: key == KeyCode:ENTER;
```

<!-- @before base:suit:KeyMod -->
`KeyMod` provides bitmask constants and helpers (`hasCtrl`, `hasShift`, `hasAlt`, `hasSuper`) for modifier keys on [InputEvent]`::Key`.
<!-- @after base:suit:KeyMod -->
```spec
local Boolean is ctrlDown: KeyMod:hasCtrl(mods: mods);
```

<!-- @before base:suit:ColorFill -->
`ColorFill` adapts a solid `Color` into Suit's [Fill] material property interface.
<!-- @after base:suit:ColorFill -->
```spec
local ColorFill is cf: ColorFill(color: Color:rgba(r: 30, g: 30, b: 36, a: 1.0));
```

<!-- @before base:suit:PatternFill -->
`PatternFill` adapts procedural gradients and noise fills (`LINEAR`, `RADIAL`, `GRAIN`, `VORONOI`, `CLOUDS`, `NOISE`, `PERLIN`) into Suit's [Fill] interface.
<!-- @after base:suit:PatternFill -->
```spec
local PatternFill is pf: PatternFill();
```

<!-- @before base:suit:Fill -->
`Fill` is the base fill abstraction used by [MaterialBackground] to paint solid colors, gradients, and procedural textures.
<!-- @after base:suit:Fill -->
```spec
# Use ColorFill or PatternFill as a MaterialBackground fill.
```

<!-- @before base:suit:FillPropSpec -->
`FillPropSpec` describes a named editable fill property (type, min/max, default) for inspector UIs.
<!-- @after base:suit:FillPropSpec -->
```spec
local FillPropSpec is spec: FillPropSpec();
```

<!-- @before base:suit:MaterialBackground -->
`MaterialBackground` pairs a [Fill] with an optional [MaterialBlendMode] for rendering widget surfaces.
<!-- @after base:suit:MaterialBackground -->
```spec
local MaterialBackground is bg: MaterialBackground();
```

<!-- @before base:suit:MaterialEdge -->
`MaterialEdge` defines border color, thickness (`thicknessPt`), and stroke style for a [Material].
<!-- @after base:suit:MaterialEdge -->
```spec
local MaterialEdge is edge: MaterialEdge(style: StrokeStyle:SOLID, thicknessPt: 1.0);
```

<!-- @before base:suit:MaterialLayer -->
`MaterialLayer` configures elevation shadow, corner radius, and padding properties on a [Material].
<!-- @after base:suit:MaterialLayer -->
```spec
local MaterialLayer is layer: MaterialLayer();
```

<!-- @before base:suit:MaterialTexEntry -->
`MaterialTexEntry` caches a pre-rendered procedural fill texture for a [Material] at a given size so repeated paints are fast blits.
<!-- @after base:suit:MaterialTexEntry -->
```spec
local MaterialTexEntry is entry: MaterialTexEntry();
```

<!-- @before base:suit:EffectConfig -->
`EffectConfig` carries interactive visual state (hover amount, press amount, disabled dimming, tint) applied when rendering a [Material].
<!-- @after base:suit:EffectConfig -->
```spec
local EffectConfig is fx: EffectConfig();
```

<!-- @before base:suit:TextStyleSpec -->
`TextStyleSpec` specifies font size multiplier, weight, italic/mono flags, and color overrides for one [TextStyle] slot.
<!-- @after base:suit:TextStyleSpec -->
```spec
local TextStyleSpec is ts: TextStyleSpec();
```

<!-- @before base:suit:ThemeSizes -->
`ThemeSizes` holds point-based sizing tokens (`baseTextPt`, `uiScaleFactor`, `containerPaddingPt`, `cornerRadiusPt`) for a [Theme].
<!-- @after base:suit:ThemeSizes -->
```spec
local Float is basePt: theme:sizes:baseTextPt;
```

<!-- @before base:suit:ThemeTints -->
`ThemeTints` stores semantic accent, warning, success, and danger tint materials for a [Theme].
<!-- @after base:suit:ThemeTints -->
```spec
local ThemeTints is tints: theme:tints;
```

<!-- @before base:suit:ThemeEffects -->
`ThemeEffects` configures hover/press/focus animation durations and easing curves on a [Theme].
<!-- @after base:suit:ThemeEffects -->
```spec
local ThemeEffects is ef: theme:effects;
```
<!-- @end -->
