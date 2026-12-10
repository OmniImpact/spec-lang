#! In-place Quicksort benchmark — Spec implementation.
#!
#! Exercises generic Array of Int indexing/mutation, recursion, and comparator
#! closure calls on a deterministic xorshift32 dataset.
#!
#! Usage: sa_spec [count]
#! Output: checksum=<c> count=<N> ms=<ms> rate=<items/sec>

Class is SortArray{

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()]
	];

	replace Function is init(Map of String is args){
		local Array of String is argv: rawArgs();
		local Int is count: 2000000;
		if { argv:length() > 0 } then {
			count: argv:get(index: 0, default: '2000000'):parseInt(base: 10, default: 2000000);
		}
		if { count < 2 } then { count: 2; }

		local [Int] is arr: [];
		local Int is st: 2463534242;
		local Int is i: 0;
		while { i < count } {
			st: (st ^ ((st << 13) & 4294967295)) & 4294967295;
			st: (st ^ (st >> 17)) & 4294967295;
			st: (st ^ ((st << 5) & 4294967295)) & 4294967295;
			arr:push(item: st & 2147483647);
			i++;
		}

		local Function of Int is cmp: local Function of Int(Int is a, Int is b){
			return a - b;
		};

		local Int is t0: clockMs();
		:qsort(arr: arr, lo: 0, hi: count - 1, cmp: cmp);
		local Int is ms: clockMs() - t0;
		if { ms < 1 } then { ms: 1; }

		local Int is chk: arr:get(index: 0) ^ arr:get(index: count / 2) ^ arr:get(index: count - 1);
		local Float is rate: (count as Float) / ((ms as Float) / 1000.0);
		line("checksum={{chk}} count={{count}} ms={{ms}} rate={{rate}}");
	}

	Function is qsort([Int] is arr, Int is lo, Int is hi, Function of Int is cmp){
		while { hi - lo > 16 } {
			local Int is mid: lo + ((hi - lo) >> 1);
			local Int is a: arr:get(index: lo);
			local Int is b: arr:get(index: mid);
			local Int is c: arr:get(index: hi);
			if { cmp(b, a) < 0 } then { arr:set(index: lo, item: b); arr:set(index: mid, item: a); local Int is tmp: a; a: b; b: tmp; }
			if { cmp(c, b) < 0 } then {
				arr:set(index: mid, item: c); arr:set(index: hi, item: b); local Int is tmp2: b; b: c; c: tmp2;
				if { cmp(b, a) < 0 } then { arr:set(index: lo, item: b); arr:set(index: mid, item: a); local Int is tmp3: a; a: b; b: tmp3; }
			}
			local Int is pivot: b;
			local Int is i: lo;
			local Int is j: hi;
			while { i <= j } {
				while { cmp(arr:get(index: i), pivot) < 0 } { i++; }
				while { cmp(pivot, arr:get(index: j)) < 0 } { j--; }
				if { i <= j } then {
					local Int is vi: arr:get(index: i);
					arr:set(index: i, item: arr:get(index: j));
					arr:set(index: j, item: vi);
					i++;
					j--;
				}
			}
			if { j - lo < hi - i } then {
				if { lo < j } then { :qsort(arr: arr, lo: lo, hi: j, cmp: cmp); }
				lo: i;
			} else {
				if { i < hi } then { :qsort(arr: arr, lo: i, hi: hi, cmp: cmp); }
				hi: j;
			}
		}
		local Int is k: lo + 1;
		while { k <= hi } {
			local Int is key: arr:get(index: k);
			local Int is m: k - 1;
			while { m >= lo && cmp(key, arr:get(index: m)) < 0 } {
				arr:set(index: m + 1, item: arr:get(index: m));
				m--;
			}
			arr:set(index: m + 1, item: key);
			k++;
		}
	}
}
