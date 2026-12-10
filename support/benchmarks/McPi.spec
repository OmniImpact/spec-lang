#! Monte Carlo pi benchmark — standalone Spec implementation.
#!
#! Identical xorshift64 algorithm, seeding constants, and thread fan-out to
#! mc_pi.c / mc_pi.rs / mc_pi.go without Cleo UI overhead.
#!
#! Usage: mc_pi_spec [threads] [points]
#! Output: pi=<v> threads=<T> points=<N> ms=<ms> rate=<pts/sec>

Class is McPi{

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'struct', Array],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'sys', as Parallel()]
	];

	replace Function of Boolean is SpecErrorHandler(SpecError is error){
		return false;
	}

	replace Function is init(Map of String is args){
		local Array of String is argv: rawArgs();
		local Int is threads: 8;
		local Int is points: 1000000000;
		if { argv:length() > 0 } then {
			threads: argv:get(index: 0, default: '8'):parseInt(base: 10, default: 8);
		}
		if { argv:length() > 1 } then {
			points: argv:get(index: 1, default: '1000000000'):parseInt(base: 10, default: 1000000000);
		}
		if { threads < 1 } then { threads: 1; }
		if { points < 1 } then { points: 1; }

		local Int is t0: clockMs();
		local Int is hits: 0;
		if { threads <= 1 } then {
			hits: :sampleChunk(idx: 0, count: points);
		} else {
			atomicPut(slot: 0, value: 0);
			local Int is base: points / threads;
			local Int is rem: points % threads;
			ThreadScope:open(body: local Function(ThreadScope is scope){
				Parallel:run(scope: scope, threads: threads, iterations: threads, worker: local Function(Int is start, Int is count){
					local Int is localHits: 0;
					local Int is k: 0;
					while { k < count } {
						local Int is idx: start + k;
						local Int is chunk: base + if({ idx < rem }, { 1 }, { 0 });
						localHits: localHits + :sampleChunk(idx: idx, count: chunk);
						k++;
					}
					atomicAdd(slot: 0, value: localHits);
				});
			});
			hits: atomicGet(slot: 0);
		}

		local Int is ms: clockMs() - t0;
		if { ms < 1 } then { ms: 1; }
		local Float is piEst: (4.0 * (hits as Float)) / (points as Float);
		local Float is rate: (points as Float) / ((ms as Float) / 1000.0);
		line("pi={{piEst}} threads={{threads}} points={{points}} ms={{ms}} rate={{rate}}");
	}

	Function of Int is sampleChunk(Int is idx, Int is count){
		local UInt64 is st: (11400714819323198485 as UInt64)
			^ (((idx as UInt64) * (13787848793156543929 as UInt64)) + (10723151780598845931 as UInt64));
		if { st == (0 as UInt64) } then { st: 1 as UInt64; }
		st: st ^ (st << 13); st: st ^ (st >> 7); st: st ^ (st << 17);
		st: st ^ (st << 13); st: st ^ (st >> 7); st: st ^ (st << 17);
		st: st ^ (st << 13); st: st ^ (st >> 7); st: st ^ (st << 17);

		local Int is h: 0;
		local Float is scale: 1.0 / 9007199254740992.0;
		local Int is i: 0;
		while { i < count } {
			st: st ^ (st << 13); st: st ^ (st >> 7); st: st ^ (st << 17);
			local Float is x: ((st >> 11) as Float) * scale;
			st: st ^ (st << 13); st: st ^ (st >> 7); st: st ^ (st << 17);
			local Float is y: ((st >> 11) as Float) * scale;
			if { (x * x) + (y * y) <= 1.0 } then { h++; }
			i++;
		}
		return h;
	}
}
