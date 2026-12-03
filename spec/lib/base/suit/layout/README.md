# `base:suit:layout`

Constraint-based layout primitives, flex/flow/grid containers, resizable split panes, and route navigation stacks for Suit2 UI trees.

## How Layout Works in Suit2

Every Suit widget inherits from [Node](Node.spec), which participates in a two-pass layout protocol:

1. **Measure pass (`onMeasure`)**: Parents pass [Constraints](Constraints.spec) (`minW`, `maxW`, `minH`, `maxH`) down to children, and each child returns its desired [Size](Size.spec).
2. **Arrange pass (`onArrange`)**: Parents assign each child a final pixel [Rect](Rect.spec) (`bounds`) and propagate display DPI [Scale](Scale.spec) factors.

All spacing and sizing properties use device-independent points (`Pt` suffix) so UIs scale cleanly across HiDPI displays.

## Choosing the Right Container

- **Linear stacks**: Use [Column](Column.spec) for vertical stacks and [Row](Row.spec) for horizontal rows (both extend [Flex](Flex.spec) with `gapPt`, `crossAlign`, and `flexFlags` to expand selected children).
- **Wrapping & grids**: Use [FlowH](FlowH.spec) / [FlowV](FlowV.spec) for wrapping tag/chip lists and [Grid](Grid.spec) for uniform multi-column grids.
- **Alignment & overlays**: Use [Padding](Padding.spec) for insets, [Center](Center.spec) for centering, and [ZStack](ZStack.spec) for layered badges, icon buttons, or view switchers.
- **Resizable split panes**: Use [GridFlexH](GridFlexH.spec) or [GridFlexV](GridFlexV.spec) with [GridFlexPanel](GridFlexPanel.spec) panes (`movable: true`) for IDE sidebars and split editors.
- **Screen navigation**: Use [NavStack](NavStack.spec) with [NavRoute](NavRoute.spec) entries (or lazy route builders) for push/pop multi-screen flows.

## Examples

### Composing a Responsive Split Layout

```spec
merge [[String]] is using: [
	['base', 'suit', 'layout', [Node, Align, Column, Row, Padding, GridFlexH, GridFlexPanel]],
	['base', 'scrap', [Label, Button]]
];

local Row is toolbar: Row(
	gapPt: 8.0,
	crossAlign: Align:CENTER,
	flexFlags: Array([true, false]),
	children: Array([
		Label(text: 'Document Title', bold: true) as Node,
		Button(label: 'Save', onClick: {}) as Node
	])
);

local GridFlexH is workspace: GridFlexH(
	panels: Array([
		GridFlexPanel(child: Padding(all: 8.0, child: Label(text: 'Sidebar')), sizePt: 220.0, minSizePt: 160.0, flex: false),
		GridFlexPanel(child: Padding(all: 16.0, child: Label(text: 'Main Content')), minSizePt: 240.0, flex: true)
	]),
	spacingPt: 4.0,
	movable: true
);
```

### Route Navigation with `NavStack`

```spec
local NavStack is nav: NavStack();
nav:addRoute(name: 'home', child: homeScreen);
nav:addLazyRoute(name: 'settings', builder: local Function of Node(){
	return buildSettingsScreen();
});
nav:push(name: 'settings');
if({ nav:canPop() }, { nav:pop(); });
```
