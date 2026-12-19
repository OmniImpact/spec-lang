#! Package specifide:view:shared
#! Reusable bordered status card widget shared by `BuildView` and `RunView`.

## Renders a titled [Panel] containing a vertical stack of status widgets.
Class is StatusCard{
	replace [String] is namespace: ['specifide', 'view', 'shared'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'struct', Array],
		['base', 'stitch', [Label, Panel]],
		['base', 'suit', 'layout', [Align, Column, Node]]
	];

	## Builds a titled card with [title], [content], optional [widthPt], and [visible] binding.
	held Function of Node is build(
		String is title,
		Array of Node is content,
		Float is widthPt: 250.0,
		Boolean | BoolEmitter is visible: true
	){
		local Array of Node is items: Array([
			Label(text: title, bold: true) as Node
		]);
		times content:length() { (Int is i)
			items:add(item: content:get(index: i));
		}
		return Panel(
			widthPt: widthPt,
			paddingPt: 8.0,
			visible: visible,
			child: Column(
				gapPt: 4.0,
				crossAlign: Align:STRETCH,
				children: items
			) as Node
		) as Node;
	}
}
