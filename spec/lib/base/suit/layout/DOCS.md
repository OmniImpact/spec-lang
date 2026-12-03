# `base:suit:layout` Symbol Guides

<!-- @before base:suit:layout:Column -->
Arranges children vertically using `Flex` with `Axis:VERTICAL`, supporting `addChildFlex(child:, expand:)` for proportional sizing.
<!-- @after base:suit:layout:Column -->
```spec
merge [[String]] is using: [
	['base', 'suit', 'layout', Column],
	['base', 'scrap', Label]
];

local Column is root: Column(gapPt: 6.0);
root:addChildFlex(child: Label(text: 'Header', bold: true), expand: false);
root:addChildFlex(child: Label(text: 'Body', wrap: true), expand: true);
```

<!-- @before base:suit:layout:GridFlexH -->
Resizable horizontal split container hosting `GridFlexPanel` children with draggable dividers (`movable: true`).
<!-- @end -->

<!-- @before base:suit:layout:NavStack:push -->
Pushes and pops named routes on a `NavStack`, or registers lazy routes via `addLazyRoute`.
<!-- @after base:suit:layout:NavStack:push -->
```spec
local NavStack is stack: NavStack();
stack:addRoute(name: 'home', child: homeNode);
stack:addRoute(name: 'details', child: detailsNode);
stack:push(name: 'details');
if({ stack:canPop() }, { stack:pop(); });
```

<!-- @before base:suit:layout:Row -->
Arranges children horizontally with `gapPt` spacing, per-child `flexFlags`, and `crossAlign` alignment.
<!-- @after base:suit:layout:Row -->
```spec
local Row is bar: Row(
	gapPt: 8.0,
	crossAlign: Align:CENTER,
	flexFlags: Array([true, false]),
	children: Array([searchInput as Node, goButton as Node])
);
```

<!-- @before base:suit:layout:Flex:setChildren -->
Replaces all children and `flexFlags` on a `Column` or `Row` declaratively and marks layout dirty.
<!-- @after base:suit:layout:Flex:setChildren -->
```spec
cardsColumn:setChildren(children: Array([card1 as Node, card2 as Node]));
```
<!-- @end -->

<!-- @before base:suit:layout:Node -->
`Node` is the base class for every Suit UI element, providing parent/child hierarchy, measurement (`onMeasure`), arrangement (`onArrange`), painting (`onPaint`), event handling (`onEvent`), theming (`applyTheme`), and frame animations (`stepAnimations`).
<!-- @after base:suit:layout:Node -->
```spec
local Node is n: Node();
local Size is sz: n:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 300));
n:arrange(bounds: Rect(x: 0, y: 0, width: sz:width, height: sz:height));
```

<!-- @before base:suit:layout:Size -->
`Size` represents measured pixel dimensions (`width`, `height`) returned by `Node:onMeasure`.
<!-- @after base:suit:layout:Size -->
```spec
local Size is sz: Size(width: 320, height: 240);
```

<!-- @before base:suit:layout:Rect -->
`Rect` represents an integer pixel rectangle (`x`, `y`, `width`, `height`) used for widget `bounds` and hit-testing (`contains(px:, py:)`).
<!-- @after base:suit:layout:Rect -->
```spec
local Rect is r: Rect(x: 10, y: 20, width: 100, height: 40);
```

<!-- @before base:suit:layout:Constraints -->
`Constraints` passes `(minW, maxW, minH, maxH)` bounds down the layout tree during `measure`, with helpers `clampW`, `clampH`, `deflate`, and `isBoundedW`.
<!-- @after base:suit:layout:Constraints -->
```spec
local Constraints is c: Constraints(minW: 0, maxW: 800, minH: 0, maxH: 600);
local Constraints is inner: c:deflate(dw: 16, dh: 16);
```

<!-- @before base:suit:layout:Scale -->
`Scale` carries the active display DPI scale factor (`factor`) propagated down the `Node` tree via `setScale`.
<!-- @after base:suit:layout:Scale -->
```spec
local Scale is sc: Scale(factor: 1.5);
```

<!-- @before base:suit:layout:Padding -->
`Padding` wraps a single child `Node` with per-side (`left`, `top`, `right`, `bottom`) or uniform (`all`) point padding.
<!-- @after base:suit:layout:Padding -->
```spec
local Padding is pad: Padding(all: 12.0, child: Label(text: 'Indented'));
```

<!-- @before base:suit:layout:Center -->
`Center` centers its child `Node` horizontally and vertically inside the available bounds.
<!-- @after base:suit:layout:Center -->
```spec
local Center is c: Center(child: Label(text: 'Centered'));
```

<!-- @before base:suit:layout:ZStack -->
`ZStack` overlays multiple child `Node`s in the same bounds (back-to-front in `children` order), ideal for icon buttons, badges, and view switchers.
<!-- @after base:suit:layout:ZStack -->
```spec
local ZStack is stack: ZStack(children: Array([bgNode, fgNode]));
```

<!-- @before base:suit:layout:Flex -->
`Flex` is the shared base class for [Column] (`Axis:VERTICAL`) and [Row] (`Axis:HORIZONTAL`), supporting `gapPt`, `flexFlags`, `crossAlign`, and `setChildren`.
<!-- @after base:suit:layout:Flex -->
```spec
# Prefer Column or Row directly; both inherit Flex.
```

<!-- @before base:suit:layout:Flow -->
`Flow` is the wrapping flow layout base used by [FlowH] and [FlowV] to wrap children onto new rows/columns when space runs out.
<!-- @after base:suit:layout:Flow -->
```spec
# Prefer FlowH or FlowV for wrapping tag/chip layouts.
```

<!-- @before base:suit:layout:FlowH -->
`FlowH` arranges children left-to-right and wraps onto additional horizontal rows when the available width is exceeded.
<!-- @after base:suit:layout:FlowH -->
```spec
local FlowH is chips: FlowH(gapPt: 6.0, children: Array([badge1 as Node, badge2 as Node]));
```

<!-- @before base:suit:layout:FlowV -->
`FlowV` arranges children top-to-bottom and wraps into additional vertical columns when the available height is exceeded.
<!-- @after base:suit:layout:FlowV -->
```spec
local FlowV is cols: FlowV(gapPt: 6.0, children: Array([item1 as Node, item2 as Node]));
```

<!-- @before base:suit:layout:Grid -->
`Grid` lays out children in a fixed-column or auto-wrapping 2D grid with configurable column count and cell spacing.
<!-- @after base:suit:layout:Grid -->
```spec
local Grid is g: Grid(columns: 3, gapPt: 8.0, children: items);
```

<!-- @before base:suit:layout:GridFlex -->
`GridFlex` is the resizable split-pane layout base for [GridFlexH] and [GridFlexV], hosting [GridFlexPanel] panes with optional draggable dividers (`movable: true`).
<!-- @after base:suit:layout:GridFlex -->
```spec
# Prefer GridFlexH (horizontal split) or GridFlexV (vertical split).
```

<!-- @before base:suit:layout:GridFlexPanel -->
`GridFlexPanel` configures one pane inside a [GridFlexH] or [GridFlexV] (`child`, `sizePt`, `minSizePt`, `maxSizePt`, `flex`).
<!-- @after base:suit:layout:GridFlexPanel -->
```spec
local GridFlexPanel is pane: GridFlexPanel(child: sidebar, sizePt: 220.0, minSizePt: 160.0, flex: false);
```

<!-- @before base:suit:layout:GridFlexV -->
`GridFlexV` arranges resizable vertical [GridFlexPanel] panes top-to-bottom with optional draggable splitters.
<!-- @after base:suit:layout:GridFlexV -->
```spec
local GridFlexV is split: GridFlexV(panels: Array([topPane, bottomPane]), spacingPt: 4.0, movable: true);
```

<!-- @before base:suit:layout:NavRoute -->
`NavRoute` pairs a route name with a `Node` (or lazy builder) inside a [NavStack].
<!-- @after base:suit:layout:NavRoute -->
```spec
local NavRoute is r: NavRoute(name: 'home', child: homeNode);
```
<!-- @end -->
