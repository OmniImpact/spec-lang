# `base:cleo` Symbol Guides

<!-- @before base:cleo:Cleo -->
`Cleo` coordinates thread-safe terminal progress bars, bordered sections, and styled status output.
<!-- @after base:cleo:Cleo -->
```spec
merge [[String]] is using: [
	['base', 'cleo', [Cleo, CleoSection, BorderStyle]]
];

local Cleo is ui: Cleo();
local CleoSection is sec: ui:section(title: 'Build', style: BorderStyle:ROUNDED);
sec:log(text: 'Compiling modules...');
```
<!-- @end -->

<!-- @before base:cleo:Cleo:toolUi -->
Creates a bordered terminal UI controller (`Cleo`) with sections, live-updating status lines, and animated throbbers.
<!-- @after base:cleo:Cleo:toolUi -->
```spec
local Cleo is ui: Cleo:toolUi(title: 'Build Tool');
local CleoSection is sec: ui:addToolSection(title: 'Stages');
local Int is lineId: sec:addThrobber(text: 'Compiling...', color: CleoColor:cyan());
sec:updateLine(lineId: lineId, text: 'Compiled', color: CleoColor:green(), rightText: 'OK');
```
<!-- @end -->

<!-- @before base:cleo:Cleo -->
`Cleo` is Spec's rich terminal UI engine (`Cleo:toolUi`) supporting bordered sections, live-updating status lines, progress bars, and animated throbbers without flickering.
<!-- @after base:cleo:Cleo -->
```spec
local Cleo is ui: Cleo:toolUi(title: 'MyTool');
local CleoSection is sec: ui:addToolSection(title: 'Tasks');
```

<!-- @before base:cleo:CleoSection -->
`CleoSection` represents a titled bordered panel inside a [Cleo] terminal UI (`addLine`, `addThrobber`, `updateLine`).
<!-- @after base:cleo:CleoSection -->
```spec
local CleoSection is sec: ui:addSection(title: 'Metrics');
```

<!-- @before base:cleo:CleoText -->
`CleoText` formats styled terminal text spans with [CleoColor], bold/dim attributes, and word wrapping.
<!-- @after base:cleo:CleoText -->
```spec
local CleoText is txt: CleoText(text: 'Done', color: CleoColor:green(), bold: true);
```

<!-- @before base:cleo:CleoSlot -->
`CleoSlot` represents a single updatable row slot inside a [CleoSection].
<!-- @after base:cleo:CleoSlot -->
```spec
local CleoSlot is slot: CleoSlot();
```

<!-- @before base:cleo:CleoColor -->
`CleoColor` provides semantic ANSI terminal colors (`default`, `green`, `cyan`, `yellow`, `red`, `muted`) for [Cleo] widgets.
<!-- @after base:cleo:CleoColor -->
```spec
local CleoColor is ok: CleoColor:green();
```

<!-- @before base:cleo:CleoWidth -->
`CleoWidth` computes visible terminal column widths (ignoring ANSI escape codes) for accurate border alignment in [Cleo].
<!-- @after base:cleo:CleoWidth -->
```spec
local Int is w: CleoWidth:displayWidth(text: 'Status');
```

<!-- @before base:cleo:CleoImage -->
`CleoImage` renders pixel buffers into half-block (`'▀'`) ANSI terminal graphics inside [Cleo] sections.
<!-- @after base:cleo:CleoImage -->
```spec
local CleoImage is img: CleoImage();
```

<!-- @before base:cleo:BorderGlyphs -->
`BorderGlyphs` provides Unicode box-drawing character sets (rounded, square, heavy) used by [CleoSection] frames.
<!-- @after base:cleo:BorderGlyphs -->
```spec
local BorderGlyphs is glyphs: BorderGlyphs();
```
<!-- @end -->
