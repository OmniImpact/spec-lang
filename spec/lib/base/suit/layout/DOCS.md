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
