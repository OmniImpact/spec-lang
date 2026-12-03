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
