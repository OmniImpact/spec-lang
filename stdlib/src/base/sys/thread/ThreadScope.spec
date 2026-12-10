#! Package base:sys:thread
#! Structured concurrency scope: manages task lifetimes, services, cancellation, and error supervision.
##
## Every concurrent task or background service in Spec runs inside a
## `ThreadScope:open` block. On scope exit, all active services are signalled to
## cancel, all spawned tasks and services are joined, and any unhandled
## [SpecError]s are delivered to `onError:` (or re-raised if unhandled).

Class is ThreadScope{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', [Task, TaskWorker, ServiceWorker, ServiceHandle, ThreadControl, ThreadPriority, ThreadScopeRegistry]],
		['base', 'core', SpecError],
		['base', 'sys', as Thread()],
		['base', 'sys', as Mem()],
		['base', 'struct', Array]
	];

	local Array of Task is tasks: Array();
	local Array of ThreadControl is serviceControls: Array();
	local Int is mutex: 0;
	local |Boolean| is cancelled: false;
	local Int is errorHandlerAddr: 0;
	local Boolean is hasErrorHandler: false;

	held local ThreadScopeRegistry is activeRegistry: ();
	held local Conditional is heldCond: ();

	held local Function is pushActiveScope(Int is tid, Int is scopeAddr){
		ThreadScope:activeRegistry:push(tid: tid, scopeAddr: scopeAddr);
	}

	held local Function is popActiveScope(Int is tid){
		ThreadScope:activeRegistry:pop(tid: tid);
	}

	## True when the calling thread is executing inside a [ThreadScope:open] block.
	held Function of Boolean is inScope(){
		return ThreadScope:activeRegistry:current() != 0;
	}

	## Spawns [task] on the enclosing [ThreadScope] when called inside [ThreadScope:open],
	## or opens a temporary [ThreadScope:open] and waits for [task] to finish otherwise.
	held Function is dispatch(Function is task){
		local Int is addr: ThreadScope:activeRegistry:current();
		ThreadScope:heldCond:if({ addr != 0 }, {
			local ThreadScope is activeScope: Mem:addrToObj(addr: addr, default: ThreadScope:init()) as ThreadScope;
			activeScope:spawn(task: task);
		}, {
			ThreadScope:open(
				onError: local Function of Boolean(SpecError is err){ return false; },
				body: local Function(ThreadScope is scope){
					scope:spawn(task: task);
				}
			);
		});
	}

	local Function of Boolean is invokeErrorHandler(Function is cb, Any is err){
		return cb(err);
	}

	local Function of Int is mergeUnhandledError(Int is primaryAddr, Int is nextAddr){
		if { nextAddr == 0 } then { return primaryAddr; }
		if { primaryAddr == 0 } then { return nextAddr; }
		if { primaryAddr != nextAddr } then {
			local SpecError is primaryErr: Mem:addrToObj(addr: primaryAddr, default: Mem:scalarToAny(val: 0)) as SpecError;
			local SpecError is nextErr: Mem:addrToObj(addr: nextAddr, default: Mem:scalarToAny(val: 0)) as SpecError;
			primaryErr:addSecondary(error: nextErr);
		}
		Mem:releaseAddr(objAddr: nextAddr);
		return primaryAddr;
	}

	local Function of Int is handleSingleErrorAddr(Int is errAddr){
		if { errAddr == 0 } then { return 0; }
		if { !hasErrorHandler || errorHandlerAddr == 0 } then {
			Mem:retainAddr(objAddr: errAddr);
			return errAddr;
		}
		local Boolean is handled: false;
		local Int is raisedAddr: Mem:callCatching(action: local Function(){
			local Function is errCb: Mem:addrToObj(addr: errorHandlerAddr, default: local Function of Boolean(Any is e){ false });
			local Any is errVal: Mem:addrToObj(addr: errAddr, default: Mem:scalarToAny(val: 0));
			handled: invokeErrorHandler(cb: errCb, err: errVal);
		});
		if { raisedAddr != 0 } then { return raisedAddr; }
		if { handled } then { return 0; }
		Mem:retainAddr(objAddr: errAddr);
		return errAddr;
	}

	local Function of Int is handleErrorAddr(Int is errAddr){
		if { errAddr == 0 } then { return 0; }
		local SpecError is errObj: Mem:addrToObj(addr: errAddr, default: Mem:scalarToAny(val: 0)) as SpecError;
		local Array of SpecError is secs: errObj:getSecondaryErrors();
		if { secs:length() == 0 } then {
			return handleSingleErrorAddr(errAddr: errAddr);
		}
		local Array of SpecError is savedSecs: Array();
		times secs:length() { (Int is i)
			savedSecs:add(item: secs:get(index: i));
		}
		secs:clear();
		local Int is mergedAddr: handleSingleErrorAddr(errAddr: errAddr);
		times savedSecs:length() { (Int is i)
			local SpecError is sErr: savedSecs:get(index: i);
			local Int is uSecAddr: handleSingleErrorAddr(errAddr: Mem:objToAddr(obj: sErr));
			mergedAddr: mergeUnhandledError(primaryAddr: mergedAddr, nextAddr: uSecAddr);
		}
		return mergedAddr;
	}

	## Initializes a new [ThreadScope] instance with [onError].
	replace Function is init(Function is onError: local Function of Boolean(SpecError is err){ return false; }){
		tasks: Array();
		serviceControls: Array();
		mutex: Thread:mutexCreate();
		local Int is ehAddr: Mem:objToAddr(obj: onError);
		if { ehAddr != 0 } then {
			Mem:retainAddr(objAddr: ehAddr);
		}
		errorHandlerAddr: ehAddr;
		hasErrorHandler: Mem:hasClosure(cb: onError);
	}

	## Opens a structured concurrency scope, executes [body] with the scope,
	## cancels any remaining services, and joins all spawned tasks before returning.
	held Function is open(Function is body, Function is onError: local Function of Boolean(SpecError is err){ return false; }){
		local ThreadScope is scope: (onError: onError);
		scope:runOpen(body: body);
	}

	local Function is runOpen(Function is body){
		local Int is tid: Thread:currentId();
		ThreadScope:pushActiveScope(tid: tid, scopeAddr: Mem:objToAddr(obj: :));
		local Int is bodyErrAddr: Mem:callCatching(action: local Function(){
			if { Mem:hasClosure(cb: body) } then {
				body(:);
			}
		});
		ThreadScope:popActiveScope(tid: tid);
		if { bodyErrAddr != 0 } then {
			cancel();
		} else {
			cancelServices();
		}
		local Int is joinErrAddr: Mem:callCatching(action: local Function(){
			joinAll();
		});
		local Int is finalUnhandledAddr: 0;
		if { bodyErrAddr != 0 } then {
			local Int is uBodyAddr: handleErrorAddr(errAddr: bodyErrAddr);
			Mem:releaseAddr(objAddr: bodyErrAddr);
			finalUnhandledAddr: mergeUnhandledError(primaryAddr: finalUnhandledAddr, nextAddr: uBodyAddr);
		}
		if { joinErrAddr != 0 } then {
			local Int is uJoinAddr: handleErrorAddr(errAddr: joinErrAddr);
			Mem:releaseAddr(objAddr: joinErrAddr);
			finalUnhandledAddr: mergeUnhandledError(primaryAddr: finalUnhandledAddr, nextAddr: uJoinAddr);
		}
		if { finalUnhandledAddr != 0 } then {
			Mem:raisePendingErrorAddr(addr: finalUnhandledAddr);
			Mem:releaseAddr(objAddr: finalUnhandledAddr);
		}
	}

	## Registers [t] with this scope so it is guaranteed to be joined on scope exit.
	Function is registerTask(Task is t){
		Thread:mutexLock(handle: mutex);
		tasks:add(item: t);
		Thread:mutexUnlock(handle: mutex);
	}

	## Spawns an isolated [TaskWorker] returning [R] with optional scheduling [priority].
	Function of Task of R is spawn(TaskWorker of R is worker, ThreadPriority is priority: ThreadPriority:NORMAL){
		local Task of R is t: ();
		registerTask(t: t);
		local Int is prioLevel: priority:value();
		t:start(worker: local Function(){
			if { prioLevel != 0 } then {
				Thread:setPriority(level: prioLevel);
			}
			t:markRunning();
			local Int is workerTid: Thread:currentId();
			ThreadScope:pushActiveScope(tid: workerTid, scopeAddr: Mem:objToAddr(obj: :));
			local Int is errAddr: Mem:callCatching(action: local Function(){
				local R is resVal: worker:run();
				if { !Mem:hasPendingError() } then {
					t:complete(value: resVal);
				}
			});
			ThreadScope:popActiveScope(tid: workerTid);
			if { errAddr != 0 } then {
				cancel();
				t:failAddr(errAddr: errAddr);
				Mem:releaseAddr(objAddr: errAddr);
			}
		});
		return t;
	}

	## Convenience overload: spawns a typed `Function of R` returning [R] with optional [priority].
	Function of Task of R is spawnTyped(Function of R is task, ThreadPriority is priority: ThreadPriority:NORMAL){
		local Task of R is t: ();
		registerTask(t: t);
		local Int is prioLevel: priority:value();
		t:start(worker: local Function(){
			if { prioLevel != 0 } then {
				Thread:setPriority(level: prioLevel);
			}
			t:markRunning();
			local Int is workerTid: Thread:currentId();
			ThreadScope:pushActiveScope(tid: workerTid, scopeAddr: Mem:objToAddr(obj: :));
			local Int is errAddr: Mem:callCatching(action: local Function(){
				local R is resVal: task();
				if { !Mem:hasPendingError() } then {
					t:complete(value: resVal);
				}
			});
			ThreadScope:popActiveScope(tid: workerTid);
			if { errAddr != 0 } then {
				cancel();
				t:failAddr(errAddr: errAddr);
				Mem:releaseAddr(objAddr: errAddr);
			}
		});
		return t;
	}

	## Convenience overload: spawns a void `Function` with optional [priority].
	Function of Task is spawn(Function is task, ThreadPriority is priority: ThreadPriority:NORMAL){
		local Task is t: ();
		registerTask(t: t);
		local Int is prioLevel: priority:value();
		t:start(worker: local Function(){
			if { prioLevel != 0 } then {
				Thread:setPriority(level: prioLevel);
			}
			t:markRunning();
			local Int is workerTid: Thread:currentId();
			ThreadScope:pushActiveScope(tid: workerTid, scopeAddr: Mem:objToAddr(obj: :));
			local Int is errAddr: Mem:callCatching(action: local Function(){
				task();
				if { !Mem:hasPendingError() } then {
					t:completeVoid();
				}
			});
			ThreadScope:popActiveScope(tid: workerTid);
			if { errAddr != 0 } then {
				cancel();
				t:failAddr(errAddr: errAddr);
				Mem:releaseAddr(objAddr: errAddr);
			}
		});
		return t;
	}

	## Spawns a long-running background [ServiceWorker] that is automatically
	## cancelled and joined when the scope exits.
	Function of ServiceHandle is spawnService(ServiceWorker is worker, ThreadPriority is priority: ThreadPriority:NORMAL){
		local ThreadControl is ctrl: ();
		Thread:mutexLock(handle: mutex);
		serviceControls:add(item: ctrl);
		if { cancelled:get() } then {
			ctrl:cancel();
		}
		Thread:mutexUnlock(handle: mutex);
		local Task of Int is t: ();
		registerTask(t: t);
		local Int is prioLevel: priority:value();
		t:start(worker: local Function(){
			if { prioLevel != 0 } then {
				Thread:setPriority(level: prioLevel);
			}
			t:markRunning();
			local Int is errAddr: Mem:callCatching(action: local Function(){
				worker:run(ctrl: ctrl);
			});
			if { errAddr != 0 } then {
				t:failAddr(errAddr: errAddr);
				Mem:releaseAddr(objAddr: errAddr);
			} else {
				t:complete(value: 0);
			}
		});
		return ServiceHandle(ctrl: ctrl, task: t);
	}

	local Function is cancelServices(){
		Thread:mutexLock(handle: mutex);
		local Int is n: serviceControls:length();
		times n { (Int is i)
			serviceControls:get(index: i):cancel();
		}
		Thread:mutexUnlock(handle: mutex);
	}

	## Requests cooperative cancellation of this scope and all its services.
	Function is cancel(){
		cancelled:set(value: true);
		cancelServices();
	}

	## True after [cancel] has been called or a scope failure occurred.
	Function of Boolean is isCancelled(){
		return cancelled:get();
	}

	## Joins all currently registered tasks and re-raises any unconsumed task errors.
	Function is joinAll(){
		local Int is primaryErrAddr: 0;
		local Int is i: 0;
		while { true } {
			Thread:mutexLock(handle: mutex);
			local Int is count: tasks:length();
			if { i >= count } then {
				Thread:mutexUnlock(handle: mutex);
				if { primaryErrAddr != 0 } then {
					Mem:raisePendingErrorAddr(addr: primaryErrAddr);
					Mem:releaseAddr(objAddr: primaryErrAddr);
				}
				return;
			}
			local Task is t: tasks:get(index: i);
			Thread:mutexUnlock(handle: mutex);
			t:joinOnly();
			if { t:isFailed() && !t:isErrorConsumed() } then {
				t:markErrorConsumed();
				local Int is tErrAddr: t:getErrorAddr();
				if { tErrAddr != 0 } then {
					Mem:retainAddr(objAddr: tErrAddr);
					primaryErrAddr: mergeUnhandledError(primaryAddr: primaryErrAddr, nextAddr: tErrAddr);
				}
			}
			i++;
		}
	}

	## Waits for all tasks currently registered in this scope to complete.
	Function is awaitAll(){
		joinAll();
	}

	## Waits for all tasks in [group] to complete, then invokes [then] if provided.
	## If any tasks in [group] fail, merges their errors and raises immediately without executing [then].
	Function is awaitAll(Array of Task is group, Function is then: local Function(){}){
		local Int is primaryErrAddr: 0;
		local Int is i: 0;
		while { i < group:length() } {
			local Task is t: group:get(index: i);
			if { Mem:objToAddr(obj: t) != 0 } then {
				t:joinOnly();
				if { t:isFailed() && !t:isErrorConsumed() } then {
					t:markErrorConsumed();
					cancel();
					local Int is tErrAddr: t:getErrorAddr();
					if { tErrAddr != 0 } then {
						Mem:retainAddr(objAddr: tErrAddr);
						primaryErrAddr: mergeUnhandledError(primaryAddr: primaryErrAddr, nextAddr: tErrAddr);
					}
				}
			}
			i++;
		}
		if { primaryErrAddr != 0 } then {
			Mem:raisePendingErrorAddr(addr: primaryErrAddr);
			Mem:releaseAddr(objAddr: primaryErrAddr);
			return;
		}
		if { Mem:hasClosure(cb: then) } then {
			then();
		}
	}

	replace Function is destroy(){
		if { errorHandlerAddr != 0 } then {
			Mem:releaseAddr(objAddr: errorHandlerAddr);
			errorHandlerAddr: 0;
		}
		if { mutex != 0 } then {
			Thread:mutexDestroy(handle: mutex);
			mutex: 0;
		}
	}
}
