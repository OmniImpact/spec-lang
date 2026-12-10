#! Package base:suit:layout
#! Navigation stack switching between named [NavRoute] children with history (`push`, `replaceRoute`, `pop`)
#! and reactive [TextEmitter] binding.

Class of Node is NavStack{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [SignalBag, TextEmitter]],
		['base', 'sys', as Mem()],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, NavRoute]]
	];

	TextEmitter is route: (initial: '');
	Array of NavRoute is routes: Array();
	Array of String is history: Array();
	local SignalBag is signalBag: ();

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [NavStack] instance with [route].
	replace Function is init(
		TextEmitter is route: (initial: ''),
		Array of NavRoute is routes: Array()
	){
		:route: route;
		:routes: Array();
		history: Array();
		signalBag: SignalBag();

		local Int is i: 0;
		while { i < routes:length() } {
			local NavRoute is r: routes:get(index: i);
			if { r:isLazy } then {
				addLazyRoute(name: r:name, builder: r:builder, keepAlive: r:keepAlive);
			} else {
				addRoute(name: r:name, child: r:child);
			}
			i: i + 1;
		}

		local String is initialName: :route:current();
		if { initialName != '' } then {
			history:add(item: initialName);
		} else {
			if { :routes:length() > 0 } then {
				local String is firstName: :routes:get(index: 0):name;
				history:add(item: firstName);
				:route:emit(value: firstName);
			}
		}

		syncVisibility();
		signalBag:track(
			slot: 'route',
			emitter: :route,
			collector: :route:collect(onEmit: local Function(String is next){
				if { next != '' && (history:length() == 0 || history:get(index: history:length() - 1) != next) } then {
					history:add(item: next);
				}
				syncVisibility();
				markLayoutDirty();
			})
		);
	}

	local Function is syncVisibility(){
		if { syncVisibilityCore() } then {
			Mem:prune();
		}
	}

	local Function of Boolean is syncVisibilityCore(){
		local String is cur: route:current();
		local Boolean is didUnmount: false;
		local Int is i: 0;
		while { i < routes:length() } {
			local NavRoute is r: routes:get(index: i);
			if { r:name == cur } then {
				if { r:isLazy && !r:mounted } then {
					r:child: r:builder();
					r:mounted: true;
					r:child:visible: true;
					addChild(child: r:child);
				} else {
					r:child:visible: true;
				}
			} else {
				if { r:isLazy && !r:keepAlive && r:mounted } then {
					removeChild(child: r:child);
					r:child:dispose();
					r:child: Node();
					r:mounted: false;
					didUnmount: true;
				} else {
					if { r:mounted } then {
						r:child:visible: false;
					}
				}
			}
			i: i + 1;
		}
		return didUnmount;
	}

	## Registers an eager named route [name] -> [child].
	Function is addRoute(String is name, Node is child){
		routes:add(item: NavRoute(name: name, child: child));
		child:visible: name == route:current();
		addChild(child: child);
	}

	## Registers a lazy named route [name] built on demand by [builder].
	## When [keepAlive] is `false` (default), leaving this route unmounts and disposes
	## the widget subtree and invokes [Mem:prune] to reclaim cyclic closures.
	Function is addLazyRoute(String is name, Function of Node is builder, Boolean is keepAlive: false){
		local NavRoute is nr: (name: name, builder: builder, keepAlive: keepAlive);
		routes:add(item: nr);
		if { name == route:current() } then {
			nr:child: nr:builder();
			nr:mounted: true;
			nr:child:visible: true;
			addChild(child: nr:child);
		}
	}

	## Cleans up resources when this node is disposed.
	replace Function is onDispose(){
		signalBag:clear();
	}

	local Function is activateRoute(String is name){
		if { route:current() != name } then {
			route:emit(value: name);
		} else {
			syncVisibility();
			markLayoutDirty();
		}
	}

	## Pushes [name] onto the navigation history and activates it.
	Function is push(String is name){
		history:add(item: name);
		activateRoute(name: name);
	}

	## Replaces the top route with [name] without growing history.
	Function is replaceRoute(String is name){
		if { history:length() > 0 } then {
			history:set(index: history:length() - 1, item: name);
		} else {
			history:add(item: name);
		}
		activateRoute(name: name);
	}

	## Pops the top route and activates the previous one; returns `false` when at root.
	Function of Boolean is pop(){
		if { history:length() <= 1 } then { return false; }
		history:removeAt(index: history:length() - 1);
		local String is prev: history:get(index: history:length() - 1, default: '');
		activateRoute(name: prev);
		return true;
	}

	## True when [pop] can navigate back.
	Function of Boolean is canPop(){
		return history:length() > 1;
	}

	## Currently active route name.
	Function of String is currentRoute(){
		return route:current();
	}

	local Function of Node is activeChild(){
		local String is cur: route:current();
		local Int is i: 0;
		while { i < routes:length() } {
			local NavRoute is r: routes:get(index: i);
			if { r:name == cur } then { return r:child; }
			i: i + 1;
		}
		if { routes:length() > 0 } then { return routes:get(index: 0):child; }
		return Node();
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		syncVisibility();
		if { routes:length() == 0 } then {
			return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
		}
		return activeChild():measure(c: c);
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		syncVisibility();
		if { routes:length() == 0 } then { return; }
		activeChild():arrange(bounds: bounds);
	}
}
