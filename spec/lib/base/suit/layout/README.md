# `base:suit:layout`

Constraint-based layout primitives, containers, split panes, and navigation stacks for Suit2 UI trees.

## Key Types

- **Base & Geometry**: `Node`, `Constraints`, `Size`, `Rect`, `Scale`, `Axis`, `Align`.
- **Flex & Flow Containers**: `Flex`, `Column`, `Row`, `Flow`, `FlowH`, `FlowV`, `Grid`, `ZStack`, `Center`, `Padding`.
- **Split Panes & Navigation**: `GridFlex`, `GridFlexH`, `GridFlexV`, `GridFlexPanel`, `NavStack`, `NavRoute`.

## Example

```spec
merge [[String]] is using: [
	['base', 'suit', 'layout', [Node, Column, Padding]],
	['base', 'scrap', Label]
];

local Column is col: Column(
	gapPt: 8.0,
	children: Array([
		Padding(all: 8.0, child: Label(text: 'Suit2 Layout')) as Node
	])
);
```
