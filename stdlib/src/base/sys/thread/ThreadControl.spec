#! Package base:sys:thread
#! Cooperative cancellation and sleep handle passed to [ServiceWorker:run].

Class is ThreadControl{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', as Process()]
	];

	local |Boolean| is cancelled: false;

	## True once cancellation has been requested for this service or its enclosing scope.
	Function of Boolean is isCancelled(){
		return cancelled:get();
	}

	## Requests cooperative cancellation.
	Function is cancel(){
		cancelled:set(value: true);
	}

	## Sleeps for up to [ms] milliseconds, waking early if cancellation is requested.
	Function is sleepMs(Int is ms){
		local Int is remaining: ms;
		while { remaining > 0 && !cancelled:get() } {
			local Int is step: if({ remaining > 10 }, { 10 }, { remaining });
			Process:sleep(milliseconds: step);
			remaining: remaining - step;
		}
	}
}
