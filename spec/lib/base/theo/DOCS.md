# `base:theo` Symbol Guides

<!-- @before base:theo:Frame -->
`Frame` represents a screen/route in a `Theo` terminal UI application, hosting a `Widget` tree, key handlers, and modal overlays.
<!-- @after base:theo:Frame -->
```spec
merge [[String]] is using: [
	['base', 'theo', [Frame, Label, Col, Widget]]
];

Class of Frame is HomeFrame{
	replace Function of Widget is ui(){
		return Col(children: Array([Label(text: 'Hello Theo') as Widget])) as Widget;
	}
}
```
<!-- @end -->
