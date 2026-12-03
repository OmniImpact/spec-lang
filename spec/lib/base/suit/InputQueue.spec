#! Package base:suit
#! Thread-safe FIFO queue forwarding [InputEvent] instances from the main OS thread to the UI thread.

Class is InputQueue{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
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

	## Enqueues [ev] from the main event-polling thread.
	Function is push(InputEvent is ev){
		:lock:lock();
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
