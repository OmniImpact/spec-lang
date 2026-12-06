#! Package base:theo
#! Multi-line preformatted Unicode/ASCII graphic display widget.

Class of Widget is TextGraphic{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind, TheoColor]],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	Array of String is rows: Array();
	TheoColor is color: TheoColor:none();

	## Initializes a new [TextGraphic] instance with static or reactive [graphic], [color], and [visible].
	replace Function is init(
		String | TextEmitter is graphic: '',
		TheoColor is color: TheoColor:none(),
		Boolean | BoolEmitter is visible: true
	){
		local String is initial: TheoBind:text(owner: :, prop: graphic, slot: 'graphic', onUpdate: local Function(String is next){
			rows: next:lines();
			invalidate();
		});
		rows: initial:lines();
		:color: color;
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		local Int is best: 0;
		local Int is i: 0;
		while({ i < rows:length() }, {
			local Int is w: rows:get(index: i):runeCount();
			if({ w > best }, { best: w; });
			i: i + 1;
		});
		if({ best > maxW }, { return maxW; });
		return best;
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ rows:length() }

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		local TheoColor is effColor: if({ color:isSet() }, { color }, { activeTheme:foreground });
		local Int is i: 0;
		while({ i < rows:length() && i < boxH }, {
			buf:drawText(x: boxX, y: boxY + i, text: rows:get(index: i), fg: effColor);
			i: i + 1;
		});
	}
}
