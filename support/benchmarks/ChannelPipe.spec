#! Multi-producer single-consumer channel pipeline benchmark — Spec implementation.
#!
#! Exercises ThreadScope, Task, and >>Int<< queued channels across 4 producer
#! threads feeding 1 consumer.
#!
#! Usage: cp_spec [msgs]
#! Output: checksum=<sum> msgs=<N> ms=<ms> rate=<msgs/sec>

Class is ChannelPipe{

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'struct', Array],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace Function of Boolean is SpecErrorHandler(SpecError is error){
		return false;
	}

	replace Function is init(Map of String is args){
		local Array of String is argv: rawArgs();
		local Int is msgs: 1000000;
		if { argv:length() > 0 } then {
			msgs: argv:get(index: 0, default: '1000000'):parseInt(base: 10, default: 1000000);
		}
		local Int is perProd: msgs / 4;
		if { perProd < 1 } then { perProd: 1; }
		local Int is total: perProd * 4;

		local >>Int<< is q: ();
		q:setCapacity(limit: 4096);
		local Int is sum: 0;
		local Int is t0: clockMs();

		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Int is p: 0;
			while { p < 4 } {
				local Int is pIdx: p;
				local Int is count: perProd;
				scope:spawn(task: local Function(){
					local Int is base: pIdx * 1000000;
					local Int is k: 1;
					while { k <= count } {
						q:push(item: base + k);
						k++;
					}
				});
				p++;
			}

			local Int is got: 0;
			while { got < total } {
				sum: sum + q:take(default: 0);
				got++;
			}
			q:close();
		});

		local Int is ms: clockMs() - t0;
		if { ms < 1 } then { ms: 1; }
		local Float is rate: (total as Float) / ((ms as Float) / 1000.0);
		line("checksum={{sum}} msgs={{total}} ms={{ms}} rate={{rate}}");
	}
}
