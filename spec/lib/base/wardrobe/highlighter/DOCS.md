# `base:wardrobe:highlighter` Symbol Guides

<!-- @before base:wardrobe:highlighter:SyntaxTheme:fromSuit2Theme -->
Derives light- or dark-adapted syntax colors from any `base:suit:Theme` preset or custom theme.
<!-- @after base:wardrobe:highlighter:SyntaxTheme:fromSuit2Theme -->
```spec
merge [[String]] is using: [
	['base', 'fabric', ThemePreset],
	['base', 'suit', Theme],
	['base', 'wardrobe', 'highlighter', SyntaxTheme]
];

local Theme is t: Theme();
t:applyPreset(preset: ThemePreset:DARK);
local SyntaxTheme is syn: SyntaxTheme:fromSuit2Theme(t: t);
```
<!-- @end -->
