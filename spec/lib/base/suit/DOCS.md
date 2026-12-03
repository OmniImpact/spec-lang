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
