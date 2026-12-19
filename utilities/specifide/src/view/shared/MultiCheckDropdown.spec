#! Package specifide:view:shared
#! Multi-select checkbox dropdown extending [SelectDropdown] with an All toggle.

## Reusable multi-select dropdown for filtering tool tables by rule or file.
Class of SelectDropdown is MultiCheckDropdown{
	replace [String] is namespace: ['specifide', 'view', 'shared'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node, Padding]],
		['base', 'scrap', [Checkbox, SelectDropdown]]
	];

	Array of Boolean is checked: Array();
	Array of Checkbox is itemBoxes: Array();
	Column is itemsCol: ();
	String is allLabel: 'All';
	Function is onChange: local Function(){};
	local Boolean is syncingChecks: false;

	## Initializes a [MultiCheckDropdown] with [allLabel] at index 0 followed by [items].
	replace Function is init(
		String is allLabel: 'All',
		Array of String is items: Array(),
		Boolean is compact: true,
		Function is onChange: local Function(){}
	){
		:allLabel: allLabel;
		:compact: compact;
		selectedIndex: 0;
		:onChange: onChange;
		popupExtraWidthPt: 22.0;
		itemsCol: Column(gapPt: 0.0, crossAlign: Align:STRETCH);
		setItems(items: items);
	}

	## Populates [itemsCol] with [Checkbox] rows (keeping [allLabel] at index 0).
	Function is setItems(Array of String is items){
		options: Array([allLabel]);
		checked: Array([true]);
		itemBoxes: Array();
		local Array of Node is childNodes: Array();

		local Function is makeBox: local Function of Checkbox(Int is boxIdx, String is labelText){
			return Checkbox(
				label: labelText,
				checked: true,
				onChange: local Function(Boolean is _next){
					onBoxToggled(idx: boxIdx);
				}
			);
		};

		local Checkbox is allBox: makeBox(0, allLabel);
		itemBoxes:add(item: allBox);
		childNodes:add(item: Padding(left: 4.0, right: 4.0, top: 1.0, bottom: 1.0, child: allBox) as Node);

		times items:length() { (Int is i)
			local String is lbl: items:get(index: i);
			options:add(item: lbl);
			checked:add(item: true);
			local Checkbox is cb: makeBox(i + 1, lbl);
			itemBoxes:add(item: cb);
			childNodes:add(item: Padding(left: 4.0, right: 4.0, top: 1.0, bottom: 1.0, child: cb) as Node);
		}

		itemsCol:setChildren(children: childNodes);
		selectedIndex: 0;
		setPopupContent(content: itemsCol as Node);
		updatePopupHeight();
	}

	local Function is onBoxToggled(Int is idx){
		if { syncingChecks || idx < 0 || idx >= checked:length() } then { return; }
		syncingChecks: true;
		if { idx == 0 } then {
			local Boolean is nextAll: !isAllChecked();
			times checked:length() { (Int is i)
				checked:set(index: i, item: nextAll);
				itemBoxes:get(index: i):setChecked(next: nextAll);
			}
		} else {
			local Boolean is nextVal: !checked:get(index: idx, default: true);
			checked:set(index: idx, item: nextVal);
			itemBoxes:get(index: idx):setChecked(next: nextVal);
			local Boolean is allOn: true;
			local Int is i: 1;
			while { i < checked:length() } {
				if { !checked:get(index: i, default: true) } then { allOn: false; }
				i++;
			}
			checked:set(index: 0, item: allOn);
			itemBoxes:get(index: 0):setChecked(next: allOn);
		}
		if { options:length() > 0 } then {
			options:set(index: 0, item: triggerLabel());
		}
		syncingChecks: false;
		local Function is cbFn: onChange;
		cbFn();
	}

	## Returns `true` when all items are checked.
	Function of Boolean is isAllChecked(){
		if { checked:length() == 0 } then { return true; }
		return checked:get(index: 0, default: true);
	}

	## Returns a 0..N-1 boolean mask of checked states for all selectable items.
	Function of Array of Boolean is checkedItemMask(){
		local Array of Boolean is mask: Array();
		local Int is i: 1;
		while { i < checked:length() } {
			mask:add(item: checked:get(index: i, default: true));
			i++;
		}
		return mask;
	}

	local Function of Int is checkedCount(){
		local Int is c: 0;
		local Int is i: 1;
		while { i < checked:length() } {
			if { checked:get(index: i, default: false) } then { c++; }
			i++;
		}
		return c;
	}

	local Function of String is triggerLabel(){
		local Int is total: options:length() - 1;
		if { total <= 0 || isAllChecked() } then { return allLabel; }
		local Int is count: checkedCount();
		if { count == 0 } then { return "0 / {{total}}"; }
		return "{{count}} / {{total}}";
	}
}
