#! Package base:theo
#! Focus handle for interactive Theo widgets with optional reactive [BoolEmitter] binding.

Class is FocusTarget{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, SignalBag]]
	];

	Boolean is focused: false;
	Boolean is initial: false;
	Boolean is hovered: false;
	Array of Function is ownerHooks: Array();
	Array of Function is focusListeners: Array();
	Array of Function is hoverListeners: Array();
	SignalBag is signalBag: ();

	## Initializes a new [FocusTarget] instance with [initial] and optional reactive [active] binding.
	replace Function is init(
		Boolean is initial: false,
		Boolean | BoolEmitter is active: false
	){
		:initial: initial;
		focused: initial;
		hovered: false;
		ownerHooks: Array();
		focusListeners: Array();
		hoverListeners: Array();
		local FocusTarget is selfRef: :;
		match active when [
			Boolean: local Function(Boolean is b){
				if { b } then {
					:initial: true;
					focused: true;
				}
			},
			BoolEmitter: local Function(BoolEmitter is em){
				if { em:current() } then {
					:initial: true;
					focused: true;
				}
				signalBag:track(slot: 'active', emitter: em, collector: em:collect(onEmit: local Function(Boolean is next){
					if { next } then {
						if { !selfRef:focused } then {
							selfRef:requestFocus();
						}
					} else {
						selfRef:focused: false;
					}
				}));
			}
		]
	}

	## Executes bind owner with [handler].
	Function is bindOwner(Function is handler){
		ownerHooks: Array([handler]);
	}

	## Handles the focus callback with [handler].
	Function is onFocus(Function is handler){
		focusListeners:add(item: handler);
	}

	## Handles the hover callback with [handler].
	Function is onHover(Function is handler){
		hoverListeners:add(item: handler);
	}

	## Sets hovered using [next].
	Function is setHovered(Boolean is next){
		if { hovered == next } then { return; }
		hovered: next;
		local Int is i: 0;
		while { i < hoverListeners:length() } {
			local Function is fn: hoverListeners:get(index: i);
			fn(:);
			i: i + 1;
		}
	}

	## Executes request focus.
	Function is requestFocus(){
		focused: true;
		if { ownerHooks:length() > 0 } then {
			local Function is fn: ownerHooks:get(index: 0);
			fn(:);
		}
		local Int is i: 0;
		while { i < focusListeners:length() } {
			local Function is lfn: focusListeners:get(index: i);
			lfn(:);
			i: i + 1;
		}
	}

	## Releases reactive focus bindings.
	Function is dispose(){
		signalBag:clear();
		ownerHooks: Array();
		focusListeners: Array();
		hoverListeners: Array();
	}
}
