#! Package base:sys:thread
#! Lifecycle handle for a long-running [ServiceWorker] spawned on a [ThreadScope].

Class is ServiceHandle{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [ThreadControl, Task]]
	];

	local ThreadControl is ctrl;
	local Task of Int is task;

	replace Function is init(ThreadControl is ctrl, Task of Int is task){
		:ctrl: ctrl;
		:task: task;
	}

	## Signals cooperative cancellation to the background service.
	Function is cancel(){
		ctrl:cancel();
	}

	## True once [cancel] has been called or the enclosing scope cancelled.
	Function of Boolean is isCancelled(){
		return ctrl:isCancelled();
	}

	## True while the service is still running.
	Function of Boolean is isRunning(){
		return !task:isDone();
	}

	## Requests cancellation and waits for the service thread to finish.
	Function is stopAndJoin(){
		ctrl:cancel();
		task:core:joinOnly();
	}
}
