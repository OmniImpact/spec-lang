#! Package base:suit
#! Thread-safe FIFO queue forwarding [InputEvent] instances from the main OS thread to the UI thread.

Class is InputQueue{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', SpinLock],
		['base', 'sys', as Defer()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent]
	];

	local SpinLock is lock: ();
	local Array of InputEvent is items: Array();

	## Initializes a new [InputQueue] instance.
	replace Function is init(){
		lock: SpinLock();
		items: Array();
	}

	local Function of Boolean is isPointerMotion(InputEvent is ev){
		return match(on: ev, when: [
			InputEvent:PointerMotion: local Function of Boolean(Int is _x, Int is _y){ true },
			else: { false }
		]);
	}

	local Function of Boolean is isPointerAxis(InputEvent is ev){
		return match(on: ev, when: [
			InputEvent:PointerAxis: local Function of Boolean(Int is _a, Int is _d, Boolean is _p){ true },
			else: { false }
		]);
	}

	local Function of Boolean is tryCoalesceAxis(Int is axis, Int is delta, Boolean is precise){
		local Int is idx: items:length() - 1;
		while { idx >= 0 } {
			local InputEvent is prev: items:get(index: idx, default: InputEvent:None);
			if { !isPointerAxis(ev: prev) } then { return false; }
			local Boolean is merged: false;
			match prev when [
				InputEvent:PointerAxis: local Function(Int is pAxis, Int is pDelta, Boolean is pPrecise){
					if { pAxis == axis && pPrecise == precise } then {
						items:set(index: idx, item: InputEvent:PointerAxis(axis: axis, delta: pDelta + delta, precise: precise));
						merged: true;
					}
				},
				else: {}
			]
			if { merged } then { return true; }
			idx: idx - 1;
		}
		return false;
	}

	## Enqueues [ev] from the main event-polling thread, coalescing consecutive
	## [InputEvent:PointerMotion] and [InputEvent:PointerAxis] events.
	Function is push(InputEvent is ev){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		local Int is n: items:length();
		if { n > 0 } then {
			local Boolean is coalesced: false;
			match ev when [
				InputEvent:PointerMotion: local Function(Int is _x, Int is _y){
					local InputEvent is last: items:get(index: n - 1, default: InputEvent:None);
					if { isPointerMotion(ev: last) } then {
						items:set(index: n - 1, item: ev);
						coalesced: true;
					}
				},
				InputEvent:PointerAxis: local Function(Int is axis, Int is delta, Boolean is precise){
					coalesced: tryCoalesceAxis(axis: axis, delta: delta, precise: precise);
				},
				else: {}
			]
			if { coalesced } then { return; }
		}
		items:add(item: ev);
	}

	## Atomically drains all queued events into [out] in FIFO order.
	Function is drain(Array of InputEvent is out){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		local Int is i: 0;
		local Int is count: items:length();
		while { i < count } {
			out:add(item: items:get(index: i, default: InputEvent:None));
			i: i + 1;
		}
		items:clear();
	}

	## Current number of queued events.
	Function of Int is length(){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		return items:length();
	}

	## Discards all queued events.
	Function is clear(){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		items:clear();
	}
}
