#! Functional closure pipeline benchmark — Spec implementation.
#!
#! Exercises capturing closures and higher-order filter / map / reduce stages
#! over a lean List of Int ([Int]).
#!
#! Usage: cl_spec [count]
#! Output: checksum=<acc> count=<N> ms=<ms> rate=<items/sec>

Class is ClosurePipe{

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
		if { count < 1 } then { count: 1; }

		local [Int] is data: [];
		local Int is st: 2463534242;
		local Int is i: 0;
		while { i < count } {
			st: (st ^ ((st << 13) & 4294967295)) & 4294967295;
			st: (st ^ (st >> 17)) & 4294967295;
			st: (st ^ ((st << 5) & 4294967295)) & 4294967295;
			data:push(item: st & 2147483647);
			i++;
		}

		local Int is mask: 3;
		local Int is threshold: 100000000;
		local Int is mult: 31;
		local Int is offset: 17;
		local Int is salt: 1234567;

		local Int is t0: clockMs();
		local [Int] is filtered: :filterList(arr: data, pred: local Function of Boolean(Int is x){
			return ((x & mask) != 0) && (x > threshold);
		});
		local [Int] is mapped: :mapList(arr: filtered, fn: local Function of Int(Int is x){
			return ((x * mult) + offset) & 2147483647;
		});
		local Int is acc: :reduceList(arr: mapped, initial: 0, fn: local Function of Int(Int is a, Int is x){
			return a + (x ^ salt);
		});
		local Int is ms: clockMs() - t0;
		if { ms < 1 } then { ms: 1; }
		local Float is rate: (count as Float) / ((ms as Float) / 1000.0);
		line("checksum={{acc}} count={{count}} ms={{ms}} rate={{rate}}");
	}

	Function of [Int] is filterList([Int] is arr, Function of Boolean is pred){
		local [Int] is out: [];
		local Int is n: arr:length();
		local Int is i: 0;
		while { i < n } {
			local Int is x: arr:get(index: i);
			if { pred(x) } then { out:push(item: x); }
			i++;
		}
		return out;
	}

	Function of [Int] is mapList([Int] is arr, Function of Int is fn){
		local [Int] is out: [];
		local Int is n: arr:length();
		local Int is i: 0;
		while { i < n } {
			out:push(item: fn(arr:get(index: i)));
			i++;
		}
		return out;
	}

	Function of Int is reduceList([Int] is arr, Int is initial, Function of Int is fn){
		local Int is acc: initial;
		local Int is n: arr:length();
		local Int is i: 0;
		while { i < n } {
			acc: fn(acc, arr:get(index: i));
			i++;
		}
		return acc;
	}
}
