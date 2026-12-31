#! SpecUnit sweep (from loops_test.spec): the Loops control-flow provider —
#! one as-import serves the loop constructs bare. The bare predicate
#! `while(evaluate:, iteration:)`, `repeat(count:, worker:)` with early
#! stop and full run, the do-while `until(evaluate:, iteration:)` with
#! its at-least-once guarantee, and nested loops whose closures capture.

Class of SpecUnitTest is TestLoops{

	merge [[String]] is using: [
		['base', 'iterator', LoopControl],
		['base', 'iterator', LoopCallback],
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'struct', Array],
		['base', 'sys', as Output()]
	];

	replace [Str] is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	# The bare predicate loop: the closures' returns drive it
	# (evaluate true continues; iteration false stops).
	Function is testBareWhile(){
		local Int is total: 0;
		while { total < 5 } { () of Boolean
			total: total + 1;
			return true;
		}
		Assert:areEqualInt(5, total);
	}

	# The counting loop: exactly N iterations, early stop on false.
	Function is testRepeatEarlyStop(){
		local Int is runs: 0;
		repeat 10 { () of Boolean
			runs: runs + 1;
			return runs < 4;
		}
		Assert:areEqualInt(4, runs);
	}

	Function is testRepeatFull(){
		local Int is ticks: 0;
		repeat 3 { () of Boolean
			ticks: ticks + 1;
			return true;
		}
		Assert:areEqualInt(3, ticks);
	}

	# The do-while: the body runs once even when the predicate starts
	# false, then repeats while it holds.
	Function is testUntil(){
		local Int is visits: 0;
		until { visits >= 2 } { () of Boolean
			visits: visits + 1;
			return true;
		}
		Assert:areEqualInt(2, visits);
	}

	Function is testUntilAtLeastOnce(){
		local Int is once: 0;
		until { true } { () of Boolean
			once: once + 1;
			return true;
		}
		Assert:areEqualInt(1, once);
	}

	# The loop constructs nest, and their closures capture.
	Function is testNestedLoops(){
		local Int is grid: 0;
		local Int is row: 0;
		while { row < 3 } { () of Boolean
			local Int is col: 0;
			repeat 2 { () of Boolean
				col: col + 1;
				grid: grid + 1;
				return true;
			}
			row: row + 1;
			return true;
		}
		Assert:areEqualInt(6, grid);
		Assert:areEqualInt(3, row);
	}

## LoopControl is a real ARC class: stop raises the flag, isStopped
	## reads it, and complete fires the assigned completion callback.
	Function is testLoopControlLifecycle(){
		local LoopControl is c: ();
		Assert:isFalse(c:isStopped());
		c:stop();
		Assert:isTrue(c:isStopped());

		local Int is fired: 0;
		c:onComplete: local Function(){
			fired: fired + 1;
		};
		c:complete();
		c:complete();
		Assert:areEqualInt(2, fired);

		## A fresh control with the default callback completes as a no-op.
		local LoopControl is fresh: ();
		fresh:complete();
		Assert:isFalse(fresh:isStopped());
	}

	## LoopCallback is a real Spec interface: implementable with virtual
	## dispatch through onComplete(control:).
	Function is testLoopCallbackLifecycle(){
		local LoopControl is ctrl: ();
		local TestCallbackSub is sub: ();
		local LoopCallback is asBase: sub;
		asBase:onComplete(control: ctrl);
		Assert:areEqualInt(1, sub:calls);
		Assert:isTrue(ctrl:isStopped());
	}

	## Structurally inlined Loops:times with index parameter and lexical
	## hygiene against callee's `idx`.
	Function is testTimesInlinedAndHygiene(){
		local Int is idx: 100;
		local Int is sum: 0;
		times 6 { (Int is i)
			if { i != 3 } then {
				sum: sum + i;
			}
		}
		# 0 + 1 + 2 + 4 + 5 = 12, and caller's `idx` is untouched.
		Assert:areEqualInt(12, sum);
		Assert:areEqualInt(100, idx);

		local Int is ticks: 0;
		times 4 { ticks++; }
		Assert:areEqualInt(4, ticks);
	}

	local Function of Int is findInTimes(Int is limit, Int is target){
		times limit { (Int is i)
			if { i == target } then { return i * 10; }
		}
		return -1;
	}

	local Function of Int is findInRange(Int is lo, Int is hi, Int is target){
		range lo hi { (Int is i)
			if { i == target } then { return i + 100; }
		}
		return -1;
	}

	local Function of Int is findInDownto(Int is hi, Int is lo, Int is target){
		downto hi lo { (Int is i)
			if { i == target } then { return i * 3; }
		}
		return -1;
	}

	local Function of Int is findInRangeStep(Int is lo, Int is hi, Int is stepVal, Int is target){
		rangeStep lo hi stepVal { (Int is i)
			if { i == target } then { return i + 1; }
		}
		return -1;
	}

	local Function of String is findInEach([String] is items, String is prefix){
		each items { (String is s)
			if { s:startsWith(prefix: prefix) } then { return s; }
		}
		return '';
	}

	local Function of Int is findInNestedLoops(Int is rows, Int is cols, Int is target){
		times rows { (Int is r)
			range 0 cols { (Int is c)
				if { r * 10 + c == target } then { return r * 100 + c; }
			}
		}
		return -1;
	}

	local Function is stopVoidInTimes(Array of Int is log, Int is stopAt){
		times 6 { (Int is i)
			if { i == stopAt } then { return; }
			log:add(item: i);
		}
		log:add(item: 999);
	}

	## `return` inside Void inline Loops bodies returns from the enclosing
	## function (matching `if` and `while`).
	Function is testEnclosingReturnInLoops(){
		Assert:areEqualInt(30, findInTimes(limit: 6, target: 3));
		Assert:areEqualInt(-1, findInTimes(limit: 6, target: 9));

		Assert:areEqualInt(104, findInRange(lo: 2, hi: 7, target: 4));
		Assert:areEqualInt(-1, findInRange(lo: 2, hi: 7, target: 9));

		Assert:areEqualInt(9, findInDownto(hi: 5, lo: 1, target: 3));
		Assert:areEqualInt(-1, findInDownto(hi: 5, lo: 1, target: 9));

		Assert:areEqualInt(7, findInRangeStep(lo: 0, hi: 10, stepVal: 3, target: 6));
		Assert:areEqualInt(-1, findInRangeStep(lo: 0, hi: 10, stepVal: 3, target: 5));

		local [String] is words: ['alpha', 'beta', 'gamma'];
		Assert:areEqualString('beta', findInEach(items: words, prefix: 'be'));
		Assert:areEqualString('', findInEach(items: words, prefix: 'zz'));

		Assert:areEqualInt(203, findInNestedLoops(rows: 4, cols: 5, target: 23));
		Assert:areEqualInt(-1, findInNestedLoops(rows: 4, cols: 5, target: 99));

		# Bare `return;` in a Void function exits the enclosing function,
		# skipping both remaining iterations and code after the loop.
		local Array of Int is log: Array();
		stopVoidInTimes(log: log, stopAt: 3);
		Assert:areEqualInt(3, log:length());
		Assert:areEqualInt(0, log:get(index: 0, default: -1));
		Assert:areEqualInt(2, log:get(index: 2, default: -1));

		local Array of Int is fullLog: Array();
		stopVoidInTimes(log: fullLog, stopAt: 99);
		Assert:areEqualInt(7, fullLog:length());
		Assert:areEqualInt(999, fullLog:get(index: 6, default: -1));

		# `times` nested inside an `Array:each` callback returns from the
		# callback (preserving outer inline-return target), not from the
		# enclosing function.
		local Array of Int is outerArr: Array([1, 2, 3]);
		local Array of Int is nestedLog: Array();
		outerArr:each(action: local Function(Int is v){
			times 5 { (Int is j)
				if { j == v } then { return; }
				nestedLog:add(item: v * 10 + j);
			}
		});
		# v=1 -> 10; v=2 -> 20,21; v=3 -> 30,31,32  (6 items total)
		Assert:areEqualInt(6, nestedLog:length());
		Assert:areEqualInt(10, nestedLog:get(index: 0, default: -1));
		Assert:areEqualInt(32, nestedLog:get(index: 5, default: -1));
	}

	## Structurally inlined Loops:range, including nested ranges and empty range.
	Function is testRangeNestedAndEmpty(){
		local Int is sum: 0;
		range 1 4 { (Int is r)
			range 0 r { (Int is c)
				sum: sum + r * 10 + c;
			}
		}
		# r=1: 10; r=2: 20+21=41; r=3: 30+31+32=93 -> 144
		Assert:areEqualInt(144, sum);

		local Int is emptyRuns: 0;
		range 5 5 { (Int is _i) emptyRuns++; }
		Assert:areEqualInt(0, emptyRuns);

		# Nested range mutating a local declared inside the outer range's worker.
		local String is rows: '';
		range 1 4 { (Int is r)
			local String is row: '';
			range 0 r { (Int is c)
				if { c > 0 } then { row: row . ','; }
				row: row . (c as String);
			}
			if { r > 1 } then { rows: rows . ';'; }
			rows: rows . row;
		}
		Assert:areEqualString('0;0,1;0,1,2', rows);
	}

	## Structurally inlined Loops:rangeStep with positive, negative, and zero step.
	Function is testRangeStep(){
		local Int is posSum: 0;
		rangeStep 0 10 3 { (Int is i)
			posSum: posSum + i;
		}
		# 0 + 3 + 6 + 9 = 18
		Assert:areEqualInt(18, posSum);

		local Int is negSum: 0;
		rangeStep 10 0 (-4) { (Int is i)
			negSum: negSum + i;
		}
		# 10 + 6 + 2 = 18
		Assert:areEqualInt(18, negSum);

		local Int is zeroRuns: 0;
		rangeStep 0 5 0 { (Int is _i) zeroRuns++; }
		Assert:areEqualInt(0, zeroRuns);
	}

	## Structurally inlined Loops:forever (value-yielding Boolean worker).
	Function is testForever(){
		local Int is n: 0;
		forever {
			n++;
			return n < 5;
		}
		Assert:areEqualInt(5, n);

		local Int is m: 0;
		forever {
			m++;
			m < 3
		}
		Assert:areEqualInt(3, m);
	}

	## Structurally inlined Loops:each over [String].
	Function is testEachStringList(){
		local [String] is words: ['alpha', 'beta', 'gamma'];
		local Array of String is joinedParts: Array();
		each words { (String is w)
			joinedParts:add(item: w);
		}
		Assert:areEqualString('alpha-beta-gamma', joinedParts:join(separator: '-'));
	}

	## Structurally inlined Loops:downto inclusive reverse loop.
	Function is testDownto(){
		local Int is sum: 0;
		local Int is last: -1;
		downto 4 1 { (Int is i)
			sum: sum + i;
			last: i;
		}
		# 4 + 3 + 2 + 1 = 10
		Assert:areEqualInt(10, sum);
		Assert:areEqualInt(1, last);

		# Empty when start < end.
		local Int is ran: 0;
		downto 0 3 { (Int is _i)
			ran: ran + 1;
		}
		Assert:areEqualInt(0, ran);
	}

	## Runtime fallback: passing a Function variable (non-literal) still works.
	Function is testRuntimeClosureFallback(){
		local Int is acc: 0;
		local Function is stepFn: local Function(Int is i){
			acc: acc + i;
		};
		times 5 stepFn;
		# 0 + 1 + 2 + 3 + 4 = 10
		Assert:areEqualInt(10, acc);
	}

	local Function of Boolean is alwaysFalse(){
		return false;
	}

	## Loop early-exit requires explicit `return false;`; trailing Boolean expressions do not break.
	Function is testLoopBreakRequiresExplicitReturn(){
		local [Int] is items: [1, 2, 3, 4];
		local Int is eachVisits: 0;
		each items { (Int is _v)
			eachVisits++;
			alwaysFalse();
		}
		Assert:areEqualInt(4, eachVisits);

		local Int is eachBreak: 0;
		each items { (Int is v)
			eachBreak++;
			if { v == 2 } then { return false; }
		}
		Assert:areEqualInt(2, eachBreak);

		local Int is timesVisits: 0;
		times 4 { (Int is _i)
			timesVisits++;
			alwaysFalse();
		}
		Assert:areEqualInt(4, timesVisits);

		local Int is whileVisits: 0;
		while { whileVisits < 4 } {
			whileVisits++;
			alwaysFalse();
		}
		Assert:areEqualInt(4, whileVisits);

		local Int is whileBreak: 0;
		while { whileBreak < 4 } {
			whileBreak++;
			if { whileBreak == 2 } then { return false; }
		}
		Assert:areEqualInt(2, whileBreak);
	}
}

Class of LoopCallback is TestCallbackSub{
	Int is calls: 0;

	replace Function is onComplete(LoopControl is control){
		calls: calls + 1;
		control:stop();
	}
}
