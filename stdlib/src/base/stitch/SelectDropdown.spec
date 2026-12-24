#! Package base:stitch
#! Reactive [SelectDropdown] extending `base:scrap:SelectDropdown` with [IntEmitter] binding.

Class of SelectDropdown is SelectDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'scrap', SelectDropdown],
		['base', 'signal', [BoolEmitter, IntEmitter, StringListEmitter, TextEmitter]],
		['base', 'stitch', StitchBind]
	];

	## Initializes a reactive [SelectDropdown] accepting static values or emitters for every property.
	merge Function is init(
		Array of String is options: Array(),
		StringListEmitter is optionsEmitter: (),
		Int | IntEmitter is selectedIndex: 0,
		Boolean | BoolEmitter is compact: false,
		Function is onSelect: local Function(Int is idx){},
		Boolean | BoolEmitter is visible: true,
		String | TextEmitter is tooltip: ''
	){
		(
			options,
			StitchBind:int(bag: signals(), prop: selectedIndex, onUpdate: local Function(Int is v){ :selectedIndex: v; markLayoutDirty(); invalidate(); }),
			StitchBind:bool(bag: signals(), prop: compact, onUpdate: local Function(Boolean is v){ :compact: v; invalidate(); }),
			onSelect
		);
		:visible: StitchBind:bool(bag: signals(), prop: visible, onUpdate: local Function(Boolean is v){ setVisible(next: v); markLayoutDirty(); invalidate(); });
		:tooltip: StitchBind:text(bag: signals(), prop: tooltip, onUpdate: local Function(String is v){ :tooltip: v; invalidate(); });
		if { options:length() == 0 } then {
			local Array of String is initOpts: StitchBind:stringList(
				bag: signals(),
				emitter: optionsEmitter,
				onUpdate: local Function(Array of String is v){
					:options: v;
					updatePopupHeight();
					markLayoutDirty();
					invalidate();
				}
			);
			if { initOpts:length() > 0 } then {
				:options: initOpts;
				updatePopupHeight();
			}
		}
	}
}
