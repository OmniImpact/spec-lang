#! Package base:sys:thread
#! Structured concurrency scope: manages task lifetimes, cancellation, and barriers.
##
## Every concurrent task in Spec must be spawned inside a `ThreadScope:open`
## block. `ThreadScope:open` guarantees that all tasks spawned within the scope
## are joined before `open` returns. Constructing `ThreadScope` directly outside
## `ThreadScope` is rejected at compile time.

Class is ThreadScope{
	replace [String] is namespace: ['base', 'sys', 'thread'];

	merge [[String]] is using: [
		['base', 'sys', 'thread', Task],
		['base', 'sys', 'thread', ThreadScopeRegistry],
		['base', 'sys', as Thread()],
		['base', 'sys', as Mem()],
		['base', 'struct', Array]
	];

	local Array of Task is tasks: Array();
	local Int is mutex: 0;
	local Int is cancelledAddr: 0;
	local Int is errorHandlerAddr: 0;
	local Boolean is hasErrorHandler: false;

	held local ThreadScopeRegistry is activeRegistry: ThreadScopeRegistry:init();
	held local Conditional is heldCond: Conditional:init();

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
				onError: local Function of Boolean(SpecError is _err){ return false; },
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
			local Function is errCb: Mem:addrToObj(addr: errorHandlerAddr, default: local Function of Boolean(Any is _e){ false });
			local Any is errVal: Mem:addrToObj(addr: errAddr, default: Mem:scalarToAny(val: 0));
			handled: invokeErrorHandler(cb: errCb, err: errVal);
		});
		if { raisedAddr != 0 } then {
			return raisedAddr;
		}
		if { handled } then {
			return 0;
		}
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
		local Int is i: 0;
		while { i < secs:length() } {
			savedSecs:add(item: secs:get(index: i));
			i: i + 1;
		}
		secs:clear();
		local Int is mergedAddr: handleSingleErrorAddr(errAddr: errAddr);
		i: 0;
		while { i < savedSecs:length() } {
			local SpecError is sErr: savedSecs:get(index: i);
			local Int is uSecAddr: handleSingleErrorAddr(errAddr: Mem:objToAddr(obj: sErr));
			mergedAddr: mergeUnhandledError(primaryAddr: mergedAddr, nextAddr: uSecAddr);
			i: i + 1;
		}
		return mergedAddr;
	}

	## Initializes a new [ThreadScope] instance with [onError].
	replace Function is init(Function is onError: local Function of Boolean(SpecError is _err){ return false; }){
		tasks: Array();
		mutex: Thread:mutexCreate();
		cancelledAddr: Mem:alloc(bytes: 8);
		Mem:storeI64(ptr: cancelledAddr, byteOffset: 0, val: 0);
		local Int is ehAddr: Mem:objToAddr(obj: onError);
		if { ehAddr != 0 } then {
			Mem:retainAddr(objAddr: ehAddr);
		}
		errorHandlerAddr: ehAddr;
		hasErrorHandler: Mem:hasClosure(cb: onError);
	}

	## Opens a structured concurrency scope, executes [body] with the scope,
	## and joins all spawned tasks before returning.
	held Function is open(Function is body, Function is onError: local Function of Boolean(SpecError is _err){ return false; }){
		local ThreadScope is scope: ThreadScope:init(onError: onError);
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
			finalUnhandledAddr: mergeUnhandledError(primaryAddr: finalUnhandledAddr, nextAddr: joinErrAddr);
		}
		if { finalUnhandledAddr != 0 } then {
			Mem:raisePendingErrorAddr(addr: finalUnhandledAddr);
			Mem:releaseAddr(objAddr: finalUnhandledAddr);
		}
	}

	local Function is registerTask(Task is task){
		Thread:mutexLock(handle: mutex);
		tasks:add(item: task);
		Thread:mutexUnlock(handle: mutex);
	}

	## Spawns a void [task] on a new thread bound to this scope and returns a [Task].
	Function of Task is spawn(Function is task, Boolean is hasResult: false){
		local Task is t: Task();
		registerTask(task: t);

		local Function is worker: local Function(){
			t:markRunning();
			local Int is workerTid: Thread:currentId();
			ThreadScope:pushActiveScope(tid: workerTid, scopeAddr: Mem:objToAddr(obj: :));
			local Int is errAddr: Mem:callCatching(action: local Function(){
				if { hasResult } then {
					local Any is res: task();
					if { !Mem:hasPendingError() } then {
						local Int is rAddr: Mem:objToAddr(obj: res);
						if { rAddr != 0 } then {
							Mem:retainAddr(objAddr: rAddr);
						}
						t:complete(value: res);
					}
				} else {
					task();
					if { !Mem:hasPendingError() } then {
						t:completeVoid();
					}
				}
			});
			ThreadScope:popActiveScope(tid: workerTid);
			if { errAddr != 0 } then {
				cancel();
				t:failAddr(errAddr: errAddr);
				Mem:releaseAddr(objAddr: errAddr);
			}
		};
		t:start(worker: worker);
		return t;
	}

	## Spawns a value-returning [task] of type [T] on a new thread bound to this scope and returns a [Task of T].
	Function of Task of T is spawnTyped(Function of T is task, Boolean is hasResult: true){
		local Task of T is t: Task();
		registerTask(task: t);

		local Function is worker: local Function(){
			t:markRunning();
			local Int is workerTid: Thread:currentId();
			ThreadScope:pushActiveScope(tid: workerTid, scopeAddr: Mem:objToAddr(obj: :));
			local Int is errAddr: Mem:callCatching(action: local Function(){
				local T is res: task();
				if { !Mem:hasPendingError() } then {
					t:complete(value: res);
				}
			});
			ThreadScope:popActiveScope(tid: workerTid);
			if { errAddr != 0 } then {
				cancel();
				t:failAddr(errAddr: errAddr);
				Mem:releaseAddr(objAddr: errAddr);
			}
		};
		t:start(worker: worker);
		return t;
	}

	## Marks this scope as cooperatively cancelled.
	Function is cancel(){
		if { cancelledAddr != 0 } then {
			Mem:atomicStoreI64(addr: cancelledAddr, val: 1);
		}
	}

	## True when this scope has been cancelled.
	Function of Boolean is isCancelled(){
		if { cancelledAddr == 0 } then { return false; }
		return Mem:atomicLoadI64(addr: cancelledAddr) != 0;
	}

	## Waits for all tasks in [group] to complete, then invokes [then] if provided.
	## If any tasks in [group] fail, merges their errors (attaching secondary errors)
	## and raises the failure immediately without executing [then].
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
			i: i + 1;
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

	## Joins all tasks currently in the scope and invokes [then] if no unhandled errors occurred.
	Function is onComplete(Function is then){
		joinAll();
		if { !Mem:hasPendingError() && Mem:hasClosure(cb: then) } then {
			then();
		}
	}

	## Joins all tasks spawned in this scope (including tasks spawned dynamically by children).
	Function is joinAll(){
		if { mutex == 0 } then { return; }
		local Int is idx: 0;
		local Boolean is more: true;
		local Int is primaryUnhandledAddr: 0;
		local Task is emptyTask: Task();
		while { more } {
			Thread:mutexLock(handle: mutex);
			local Int is total: tasks:length();
			local Boolean is hasNext: idx < total;
			local Task is nextTask: if({ hasNext }, { tasks:get(index: idx) }, { emptyTask });
			Thread:mutexUnlock(handle: mutex);
			if { hasNext } then {
				if { Mem:objToAddr(obj: nextTask) != 0 } then {
					nextTask:joinOnly();
					if { nextTask:isFailed() && !nextTask:isErrorConsumed() } then {
						nextTask:markErrorConsumed();
						cancel();
						local Int is uAddr: handleErrorAddr(errAddr: nextTask:getErrorAddr());
						primaryUnhandledAddr: mergeUnhandledError(primaryAddr: primaryUnhandledAddr, nextAddr: uAddr);
					}
				}
				idx: idx + 1;
			} else {
				more: false;
			}
		}
		if { primaryUnhandledAddr != 0 } then {
			Mem:raisePendingErrorAddr(addr: primaryUnhandledAddr);
			Mem:releaseAddr(objAddr: primaryUnhandledAddr);
		}
	}

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		joinAll();
		if { errorHandlerAddr != 0 } then {
			Mem:releaseAddr(objAddr: errorHandlerAddr);
			errorHandlerAddr: 0;
		}
		if { mutex != 0 } then {
			Thread:mutexDestroy(handle: mutex);
			mutex: 0;
		}
		if { cancelledAddr != 0 } then {
			Mem:free(ptr: cancelledAddr);
			cancelledAddr: 0;
		}
	}
}
