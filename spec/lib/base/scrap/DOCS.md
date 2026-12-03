# `base:scrap` Symbol Guides

Detailed examples for `Button`, `TextInput`, `ScrollView`, `Bar`, `Dialog`, and `ProgressBar`.

<!-- @before base:scrap:Button -->
Interactive button widget themed by `Theme:button`, supporting compact sizing, close icons, tooltips, and `onClick` callbacks.
<!-- @after base:scrap:Button -->
```spec
merge [[String]] is using: [
	['base', 'scrap', Button]
];

local Button is btn: Button(
	label: 'Open Project...',
	compact: true,
	padXPt: 10.0,
	padYPt: 4.0,
	onClick: {
		# Handle button click
	}
);
```

<!-- @before base:scrap:TextInput -->
Single-line text input with selection, undo/redo, clear button, `onChange`, and `onSubmit` (Enter key).
<!-- @after base:scrap:TextInput -->
```spec
merge [[String]] is using: [
	['base', 'scrap', TextInput]
];

local TextInput is search: TextInput(
	placeholder: 'Search...',
	clearable: true,
	onSubmit: local Function(String is query){
		# Run search on Enter
	}
);
```

<!-- @before base:scrap:ScrollView:scrollTo -->
Scrolls smoothly (or immediately with `animate: false`) to `(x, y)` inside the scrollable viewport.
<!-- @after base:scrap:ScrollView:scrollTo -->
```spec
merge [[String]] is using: [
	['base', 'scrap', [ScrollView, Label]]
];

local ScrollView is sc: ScrollView(child: Label(text: 'Content', wrap: true));
sc:scrollTo(y: 120, animate: true);
```

<!-- @before base:scrap:ProgressBar -->
Horizontal progress bar supporting determinate `value` (`0.0..1.0`), `indeterminate` animation, and `maxWidthPt` clamping.
<!-- @after base:scrap:ProgressBar -->
```spec
merge [[String]] is using: [
	['base', 'scrap', ProgressBar]
];

local ProgressBar is pb: ProgressBar(
	indeterminate: true,
	minWidthPt: 60.0,
	maxWidthPt: 180.0,
	heightPt: 10.0
);
```
<!-- @end -->
