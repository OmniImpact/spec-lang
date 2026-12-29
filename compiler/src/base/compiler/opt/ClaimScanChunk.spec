#! Package base:compiler:opt
#! Per-worker pool-claim scan summary for parallel PoolElisionPass analysis.

Class is ClaimScanChunk{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'struct', Map]
	];

	[String] is directClaim: [];
	Map of [String] is condDeps: Map();

	replace Function is init(){
		return;
	}
}
