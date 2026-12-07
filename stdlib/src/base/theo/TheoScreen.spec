#! Package base:theo
#! Navigation stack of [Frame]s managed by a [TheoApp].

Class is TheoScreen{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'theo', Frame]
	];

	Array of Frame is stack: Array();
	Array of Function is dirtyHooks: Array();

	## Initializes a new [TheoScreen] instance with [root].
	replace Function is init(Frame is root){
		stack: Array();
		dirtyHooks: Array();
		push(frame: root);
	}

	## Executes bind dirty with [cb].
	Function is bindDirty(Function is cb){
		dirtyHooks: Array([cb]);
		stack:each(action: local Function(Frame is f){
			f:bindDirty(cb: cb);
		});
	}

	## Executes mark dirty.
	Function is markDirty(){
		if { dirtyHooks:length() > 0 } then {
			local Function is fn: dirtyHooks:get(index: 0);
			fn();
		}
	}

	## Computes/returns current (`Frame`).
	Function of Frame is current(){ stack:get(index: stack:length() - 1) }

	## Executes push with [frame].
	Function is push(Frame is frame){
		if { stack:length() > 0 } then {
			current():onPause();
		}
		if { dirtyHooks:length() > 0 } then {
			frame:bindDirty(cb: dirtyHooks:get(index: 0));
		}
		stack:add(item: frame);
		frame:onEnter();
		markDirty();
	}

	## Executes pop.
	Function is pop(){
		if { stack:length() <= 1 } then { return; }
		local Int is topIdx: stack:length() - 1;
		local Frame is top: stack:get(index: topIdx);
		top:onExit();
		stack:removeAt(index: topIdx);
		current():onResume();
		markDirty();
	}

	## Executes replace with [frame].
	Function is replace(Frame is frame){
		if { stack:length() > 0 } then {
			local Int is topIdx: stack:length() - 1;
			local Frame is top: stack:get(index: topIdx);
			top:onExit();
			stack:removeAt(index: topIdx);
		}
		if { dirtyHooks:length() > 0 } then {
			frame:bindDirty(cb: dirtyHooks:get(index: 0));
		}
		stack:add(item: frame);
		frame:onEnter();
		markDirty();
	}
}
