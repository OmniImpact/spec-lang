#! Package base:theo
#! Focus handle for interactive Theo widgets.

Class is FocusTarget{
	replace [String] is namespace: ['base', 'theo'];

	Boolean is focused: false;
	Boolean is initial: false;
	Boolean is hovered: false;
	Array of Function is ownerHooks: Array();
	Array of Function is focusListeners: Array();
	Array of Function is hoverListeners: Array();

	## Initializes a new [FocusTarget] instance with [initial].
	replace Function is init(Boolean is initial: false){
		:initial: initial;
		:focused: initial;
		:hovered: false;
		:ownerHooks: Array();
		:focusListeners: Array();
		:hoverListeners: Array();
	}

	## Executes bind owner with [handler].
	Function is bindOwner(Function is handler){
		:ownerHooks: Array([handler]);
	}

	## Handles the focus callback with [handler].
	Function is onFocus(Function is handler){
		:focusListeners:add(item: handler);
	}

	## Handles the hover callback with [handler].
	Function is onHover(Function is handler){
		:hoverListeners:add(item: handler);
	}

	## Sets hovered using [next].
	Function is setHovered(Boolean is next){
		if({ :hovered == next }, { return; });
		:hovered: next;
		local Int is i: 0;
		while({ i < hoverListeners:length() }, {
			local Function is fn: hoverListeners:get(index: i);
			fn(:);
			i: i + 1;
		});
	}

	## Executes request focus.
	Function is requestFocus(){
		:focused: true;
		if({ ownerHooks:length() > 0 }, {
			local Function is fn: ownerHooks:get(index: 0);
			fn(:);
		});
		local Int is i: 0;
		while({ i < focusListeners:length() }, {
			local Function is lfn: focusListeners:get(index: i);
			lfn(:);
			i: i + 1;
		});
	}
}
