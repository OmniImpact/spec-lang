#! Package base:suit
#! Thread-safe FIFO queue forwarding [InputEvent] instances from the main OS thread to the UI thread.

Class is InputQueue{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', SpinLock],
		['base', 'struct', Array],
		['base', 'suit', InputEvent]
	];

	local SpinLock is lock: SpinLock:init();
	local Array of InputEvent is items: Array();

	## Initializes a new [InputQueue] instance.
	replace Function is init(){
		:lock: SpinLock:init();
		:items: Array();
	}

	## Enqueues [ev] from the main event-polling thread, coalescing consecutive
	## [InputEvent:PointerMotion] and [InputEvent:PointerAxis] events.
	Function is push(InputEvent is ev){
		:lock:lock();
		local Int is n: :items:length();
		if({ n > 0 }, {
			local Int is ord: ev:ordinal();
			if({ ord == 1 }, {
				local InputEvent is last: :items:get(index: n - 1, default: InputEvent:None);
				if({ last:ordinal() == 1 }, {
					:items:set(index: n - 1, item: ev);
					:lock:unlock();
					return;
				});
			});
			if({ ord == 3 }, {
				local Int is newAxis: 0;
				local Int is newDelta: 0;
				local Boolean is newPrecise: false;
				Conditional:match(on: ev, when: [
					InputEvent:PointerAxis: local Function(Int is axis, Int is delta, Boolean is precise){
						newAxis: axis;
						newDelta: delta;
						newPrecise: precise;
					},
					else: {}
				]);
				local Int is idx: n - 1;
				local Boolean is merged: false;
				while({ idx >= 0 && !merged }, {
					local InputEvent is prev: :items:get(index: idx, default: InputEvent:None);
					if({ prev:ordinal() != 3 }, {
						idx: -1;
					}, {
						local Int is pAxis: -1;
						local Int is pDelta: 0;
						local Boolean is pPrecise: false;
						Conditional:match(on: prev, when: [
							InputEvent:PointerAxis: local Function(Int is axis, Int is delta, Boolean is precise){
								pAxis: axis;
								pDelta: delta;
								pPrecise: precise;
							},
							else: {}
						]);
						if({ pAxis == newAxis && pPrecise == newPrecise }, {
							:items:set(index: idx, item: InputEvent:PointerAxis(axis: newAxis, delta: pDelta + newDelta, precise: newPrecise));
							merged: true;
						}, {
							idx: idx - 1;
						});
					});
				});
				if({ merged }, {
					:lock:unlock();
					return;
				});
			});
		});
		:items:add(item: ev);
		:lock:unlock();
	}

	## Atomically drains all queued events into [out] in FIFO order.
	Function is drain(Array of InputEvent is out){
		:lock:lock();
		local Int is i: 0;
		local Int is count: :items:length();
		while({ i < count }, {
			out:add(item: :items:get(index: i, default: InputEvent:None));
			i: i + 1;
		});
		:items:clear();
		:lock:unlock();
	}

	## Current number of queued events.
	Function of Int is length(){
		:lock:lock();
		local Int is n: :items:length();
		:lock:unlock();
		return n;
	}

	## Discards all queued events.
	Function is clear(){
		:lock:lock();
		:items:clear();
		:lock:unlock();
	}
}
