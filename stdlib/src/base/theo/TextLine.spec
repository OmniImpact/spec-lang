#! Package base:theo
#! Single-line text widget accepting either a static [String] or dynamic [TextEmitter].

Class of Widget is TextLine{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', [Widget, TheoBind, TheoColor, TheoBuffer, TheoRenderer]],
		['base', 'signal', [BoolEmitter, TextEmitter]]
	];

	String is textValue: '';
	TheoColor is color: TheoColor:none();
	Boolean is bold: false;
	Int is width: 0;

	## Initializes a new [TextLine] instance with static or reactive [value], [bold], and [visible].
	replace Function is init(
		String | TextEmitter is value: '',
		TheoColor is color: TheoColor:none(),
		Boolean | BoolEmitter is bold: false,
		Int is width: 0,
		Boolean | BoolEmitter is visible: true
	){
		:color: color;
		:width: width;
		textValue: TheoBind:text(owner: :, prop: value, slot: 'value', onUpdate: local Function(String is next){
			textValue: next;
			invalidate();
		});
		:bold: TheoBind:bool(owner: :, prop: bold, slot: 'bold', onUpdate: local Function(Boolean is next){
			:bold: next;
			invalidate();
		});
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		local Int is len: if({ width > 0 }, { width }, { textValue:length() });
		if { len > maxW } then { return maxW; }
		return len;
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ 1 }

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		local TheoColor is effColor: if({ color:isSet() }, { color }, { activeTheme:foreground });
		buf:drawText(x: boxX, y: boxY, text: textValue, fg: effColor, bold: bold);
	}
}
