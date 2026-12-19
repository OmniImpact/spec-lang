#! Package base:sys
#! The control-flow providers: the conditional and the loop constructs,
#! same-name wrappers over their sysinternal floors.

## The loop-control provider: one as-import serves the loop constructs
## bare — `Loops:loop(evaluate:, iteration:)` mirrors [Conditional]'s
## `if(...)`. THE IMPLEMENTATION LIVES HERE, composed from the
## iteration floor's single primitive (base:sysinternal:Loops:while —
## the loop-shape counterpart of the conditional floor's branch). The
## compiler additionally inlines the literal-closure forms as native
## loops (zero allocation) — the same two-tier shape as Conditional:if:
## the inline is the fast path for inline literals, and THIS body is
## the runtime path a call follows when its closures are not inline
## literals (Function variables, callbacks held as values).
##
## UNIFIED CAPTURE SEMANTICS: Both literal closures and runtime closures
## share frame locals. Mutable variables captured by runtime closures are
## shared by reference via heap-allocated cells (SpecBox), so mutations
## made by any closure or the enclosing method are immediately visible across
## all closures and the caller in real time.

Class is Loops{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'iterator', Loop],
		['base', 'iterator', LoopControl],
		['base', 'struct', List],
		['base', 'sysinternal', Loops],
		['base', 'sys', as Conditional()]
	];

	## Repeatedly evaluates and steps [loop] until termination or halt.
	##
	## The Loop protocol, composed from the floor's while: run while
	## [loop] evaluates true, the iteration's `false` return breaks,
	## a halt on [control] breaks, and the completion callback fires
	## after the loop ends either way.
	##
	## @param loop: The [Loop] instance executing iterations.
	## @param control: Optional [LoopControl] coordinator.
	Function is run(Loop is loop, LoopControl is control: ()){
		local Boolean is running: true;
		base:sysinternal:Loops:while(
			evaluate: { return running && loop:evaluate(); },
			iterate: {
				running: loop:iteration(control: control);
			}
		);
		control:complete();
	}

	## Repeatedly executes [iteration] while [evaluate] returns `true`.
	##
	## The floor primitive directly: the construct IS the primitive's
	## shape.
	##
	## @param evaluate: Predicate closure returning `true` to continue.
	## @param iteration: Body closure executed on each step.
	as Function is while(Function of Boolean is evaluate, Function is iteration){
		base:sysinternal:Loops:while(evaluate: evaluate, iterate: iteration);
	}

	## Exits the innermost enclosing loop immediately (lowered directly to a branch
	## in compiler-inlined loops; compile-time error outside a loop).
	Function is breakLoop(){
	}

	## Skips the remainder of the current iteration and advances the innermost
	## enclosing loop to its next step/condition (compile-time error outside a loop).
	Function is continueLoop(){
	}

	## Executes [worker] exactly [count] times.
	##
	## Composed from the floor's while over a local counter shared
	## between the predicate and step closures.
	##
	## @param count: The iteration count.
	## @param worker: Body closure executed on each step.
	as Function is repeat(Int is count, Function is worker){
		local Int is done: 0;
		base:sysinternal:Loops:while(
			evaluate: { return done < count; },
			iterate: {
				worker();
				done: done + 1;
			}
		);
	}

	## Executes [iteration] once, then repeats while [evaluate] returns
	## `true` — the body always runs at least once.
	##
	## Composed from the floor's while: one unconditional run, then the
	## predicate negated.
	##
	## @param evaluate: Predicate closure returning `true` to continue.
	## @param iteration: Body closure executed on each step.
	as Function is until(Function of Boolean is evaluate, Function is iteration){
		local Boolean is first: true;
		base:sysinternal:Loops:while(
			evaluate: { return first || !evaluate(); },
			iterate: {
				first: false;
				iteration();
			}
		);
	}

	## Executes [worker](index) for each zero-based index from `0` to `count - 1`.
	##
	## @param count: Number of iterations.
	## @param worker: Closure receiving the current `Int` index.
	as Function is times(Int is count, Function(Int) is worker){
		local Int is idx: 0;
		base:sysinternal:Loops:while(
			evaluate: { return idx < count; },
			iterate: {
				worker(idx);
				idx: idx + 1;
			}
		);
	}

	## Executes [worker](index) for each integer in `[start, end)`.
	##
	## @param start: Inclusive start integer.
	## @param end: Exclusive end bound.
	## @param worker: Closure receiving the current `Int` index.
	as Function is range(Int is start, Int is end, Function(Int) is worker){
		local Int is idx: start;
		base:sysinternal:Loops:while(
			evaluate: { return idx < end; },
			iterate: {
				worker(idx);
				idx: idx + 1;
			}
		);
	}

	## Executes [worker](index) for each integer from [start] down to [end] inclusive.
	##
	## @param start: Inclusive start integer.
	## @param end: Inclusive end integer.
	## @param worker: Closure receiving the current `Int` index.
	as Function is downto(Int is start, Int is end, Function(Int) is worker){
		local Int is idx: start;
		base:sysinternal:Loops:while(
			evaluate: { return idx >= end; },
			iterate: {
				worker(idx);
				idx: idx - 1;
			}
		);
	}

	## Executes [worker](index) stepping by [step] from [start] toward [end] (exclusive).
	##
	## Supports positive steps (`idx < end`) and negative steps (`idx > end`).
	## A zero [step] is a no-op.
	##
	## @param start: Inclusive start integer.
	## @param end: Exclusive end bound.
	## @param step: Non-zero step delta.
	## @param worker: Closure receiving the current `Int` index.
	as Function is rangeStep(Int is start, Int is end, Int is step, Function(Int) is worker){
		local Int is idx: start;
		if(check: { return step != 0; }, then: {
			base:sysinternal:Loops:while(
				evaluate: {
					return (step > 0 && idx < end) || (step < 0 && idx > end);
				},
				iterate: {
					worker(idx);
					idx: idx + step;
				}
			);
		});
	}

	## Invokes [action](element) for each element of [list], in list order.
	##
	## Works generically over any `[T]` (primitives and reference types alike)
	## and lowers to a zero-allocation indexed loop when [action] is a literal closure.
	##
	## @param list: The list whose elements are visited.
	## @param action: Closure receiving each element of type `T`.
	as Function is each([T] is list, Function(T) is action){
		local Int is idx: 0;
		base:sysinternal:Loops:while(
			evaluate: { return idx < list:length(); },
			iterate: {
				action(list:get(index: idx));
				idx: idx + 1;
			}
		);
	}

	## Repeatedly invokes [worker]() until it returns `false`.
	##
	## @param worker: Closure returning `true` to continue or `false` to stop.
	as Function is forever(Function of Boolean is worker){
		local Boolean is keepGoing: true;
		base:sysinternal:Loops:while(
			evaluate: { return keepGoing; },
			iterate: {
				keepGoing: worker();
			}
		);
	}
}
