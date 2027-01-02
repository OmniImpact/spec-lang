#! Package base:plugin:specnative
#! Isolated machine-code and relocation output produced by one parallel worker
#! lowering a contiguous slice of reachable [IrFunction]s.

Class is LoweredChunk{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [AddrReloc, ByteBuf, SymDataReloc, SymReloc]],
		['base', 'struct', Array]
	];

	ByteBuf is code: ();
	Array of String is fnNames: Array();
	Array of Int is fnRelOffsets: Array();
	Array of SymReloc is callRelocs: Array();
	Array of AddrReloc is dataRelocs: Array();
	Array of SymDataReloc is symDataRelocs: Array();
	Array of String is stringPool: Array();
	Array of SymReloc is fnAddrRelocs: Array();
	String is unsupportedList: '';
	String is unresolvedGlobals: '';
}
