#! Package base:stitch
#! Reactive [SelectDropdown] extending `base:scrap:SelectDropdown` with [IntEmitter] binding.

Class of SelectDropdown is SelectDropdown{
	replace [String] is namespace: ['base', 'stitch'];

	merge [[String]] is using: [
		['base', 'scrap', SelectDropdown],
		['base', 'signal', IntEmitter]
	];

	## Initializes a static [SelectDropdown].
	merge Function is init(
		Array of String is options: Array(),
		Int is selectedIndex: 0,
		Boolean is compact: false,
		Function is onSelect: local Function(Int is idx){}
	){
		(options, selectedIndex, compact, onSelect);
	}

	## Initializes a [SelectDropdown] whose `selectedIndex` stays bound to [selectedIndex].
	replace Function is init(
		IntEmitter is selectedIndex,
		Array of String is options: Array(),
		Boolean is compact: false,
		Function is onSelect: local Function(Int is idx){}
	){
		:options: options;
		:selectedIndex: selectedIndex:current();
		:compact: compact;
		:onSelect: onSelect;
		:popupWidthPt: 100.0;
		updatePopupHeight();
		selectedIndex:collect(onEmit: local Function(Int is next){
			:selectedIndex: next;
			invalidate();
		});
	}
}
