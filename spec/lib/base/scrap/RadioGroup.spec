#! Package base:scrap
#! Mutually exclusive group of [RadioButton] items arranged along [axis].

Class of Node is RadioGroup{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis, Flex, Align]],
		['base', 'scrap', RadioButton]
	];

	Array of String is options: Array();
	Int is selectedIndex: 0;
	Axis is axis: Axis:VERTICAL;
	Float is gapPt: 0.0;
	Function is onSelect: local Function(Int is idx){};
	Array of RadioButton is buttons: Array();
	local Flex is container: Flex();

	## Initializes a new [RadioGroup] instance with [options].
	replace Function is init(
		Array of String is options: Array(),
		Int is selectedIndex: 0,
		Axis is axis: Axis:VERTICAL,
		Float is gapPt: 0.0,
		Function is onSelect: local Function(Int is idx){}
	){
		:options: options;
		:selectedIndex: selectedIndex;
		:axis: axis;
		:gapPt: gapPt;
		:onSelect: onSelect;
		:buttons: Array();
		local Float is initGap: if({ gapPt > 0.0 }, { gapPt }, { if({ axis == Axis:HORIZONTAL }, { 6.0 }, { 3.0 }) });
		:container: Flex(axis: axis, gapPt: initGap, crossAlign: Align:START);

		local Int is i: 0;
		while({ i < options:length() }, {
			local Int is idx: i;
			local RadioButton is rb: RadioButton(
				label: options:get(index: i, default: ''),
				selected: i == selectedIndex,
				onSelect: local Function(){
					:selectIndex(idx: idx);
				}
			);
			:buttons:add(item: rb);
			:container:addChild(child: rb);
			i: i + 1;
		});
		:addChild(child: :container);
	}

	## Executes select index with [idx].
	Function is selectIndex(Int is idx){
		if({ idx < 0 || idx >= :buttons:length() }, { return; });
		:selectedIndex: idx;
		local Int is i: 0;
		while({ i < :buttons:length() }, {
			:buttons:get(index: i):setSelected(next: i == idx);
			i: i + 1;
		});
		:onSelect(idx);
	}

	## Sets selected index using [index].
	Function is setSelectedIndex(Int is index){
		:selectIndex(idx: index);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		if({ :gapPt <= 0.0 }, {
			:container:gapPt: if({ :axis == Axis:HORIZONTAL }, {
				:activeTheme:sizes:containerSpacingPt * :activeTheme:sizes:uiScaleFactor
			}, {
				:activeTheme:sizes:compactControlPaddingPt * :activeTheme:sizes:uiScaleFactor
			});
		});
		return :container:measure(c: c);
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		:container:arrange(bounds: bounds);
	}
}