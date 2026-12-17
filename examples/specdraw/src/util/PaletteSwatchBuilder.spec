#! Package specdraw:util
#! Builds draggable [ColorSwatch] nodes for [PaletteView].

## Stateless builder creating [Draggable] [ColorSwatch] nodes from palette data.
Class is PaletteSwatchBuilder{
	replace [String] is namespace: ['specdraw', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'scrap', ColorSwatch],
		['base', 'stitch', Draggable]
	];

	## Builds [Draggable] [ColorSwatch] nodes from parallel [colors], [payloads], and [tooltips] arrays.
	held Function of Array of Node is buildSwatches(
		Array of Int is colors,
		Array of String is payloads,
		Array of String is tooltips,
		Function(String) is onDragStart,
		Function(String) is onDragEnd,
		Function(String) is onClick
	){
		local Array of Node is nodes: Array();
		times colors:length() { (Int is i)
			local Int is col: colors:get(index: i);
			local String is payload: payloads:get(index: i, default: '');
			local String is tip: tooltips:get(index: i, default: '');
			nodes:add(item: Draggable(
				payload: payload,
				dragLabel: tip,
				showGrip: false,
				tooltip: tip,
				onDragStart: onDragStart,
				onDragEnd: onDragEnd,
				onClick: onClick,
				child: ColorSwatch(color: col, widthPx: 16, heightPx: 16)
			) as Node);
		}
		return nodes;
	}
}
