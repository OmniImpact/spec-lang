#! Package theofractal:util
#! Parallel scanline runner using [base:sys:Parallel] and [base:sys:Process].

Class is ParallelRowRunner{
	replace [String] is namespace: ['theofractal', 'util'];

	merge [[String]] is using: [
		['base', 'sys', [Parallel, Process]]
	];

	## Runs [worker] across up to [Process:threadCount()] threads when [total] >= 1024, returning the thread count used.
	held Function of Int is run(Int is rows, Int is total, Function(Int, Int) is worker){
		local Int is nThreads: Process():threadCount();
		if { nThreads > rows } then { nThreads: rows; }
		if { nThreads < 1 } then { nThreads: 1; }
		if { nThreads == 1 || total < 1024 } then {
			worker(0, 1);
			return 1;
		}
		Parallel():runScoped(
			threads: nThreads,
			iterations: rows,
			worker: local Function of Int(Int is tid, Int is cnt){
				worker(tid, nThreads);
				return 0;
			}
		);
		return nThreads;
	}
}
