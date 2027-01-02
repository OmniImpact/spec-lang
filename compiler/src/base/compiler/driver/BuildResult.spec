#! Package base:compiler:driver
#! Value object carrying Stage 1–3 build outputs from load/check/IR into emit/link.
##
## Replaces mutable per-run fields on [Driver] so each compilation (including
## batch runs) owns an isolated result that is reclaimed when the pipeline
## frame exits.

Class is BuildResult{
	replace [String] is namespace: ['base', 'compiler', 'driver'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrModule, LibCacheSlice, LibMetaSummary, NamespaceMerkleHasher]],
		['base', 'compiler', 'plugin', ThinAstView],
		['base', 'struct', Map]
	];

	IrModule is irMod: ();
	Int is classCount: 0;
	Int is methodCount: 0;
	Int is loadMs: 0;
	Int is checkMs: 0;
	Int is irGenT0: 0;
	[String] is cachedLibObjPaths: [];
	Int is cachedIrSliceCount: 0;
	[LibCacheSlice] is pendingLibSlices: [];
	Map of Boolean is pendingLibFnNames: Map();
	Map of String is pendingSpeciPaths: Map();
	Map of String is pendingSpeciBlobs: Map();
	Map of String is precomputedLibKeys: Map();
	Map of LibMetaSummary is preloadedMeta: Map();
	Map of LibMetaSummary is preloadedDepMeta: Map();
	NamespaceMerkleHasher is merkleHasher: ();
	String is libColSuffix: '';
	Map of IrModule is osShardMods: Map();
	Boolean is usesAudio: false;
	Boolean is usesWindow: false;
	Boolean is failed: false;
	ThinAstView is astView: ();

	replace Function is init(){
	}
}
