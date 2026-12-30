#! Package base:compiler:plugin
#! Configuration and metric output carrier passed from [Driver] to an [IBackendPlugin].

Class is BackendBuildConfig{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]]
	];

	String is inputPath: '';
	String is outputPath: '';
	String is emitIrPath: '';
	String is emitOsShardsDir: '';
	String is targetOs: '';
	String is optFlag: '-Og';
	Boolean is useThinLto: false;
	Boolean is debugMode: false;
	Boolean is nativeCpu: false;
	Boolean is noCache: false;
	Boolean is cleanCache: false;
	Boolean is usesWindow: false;
	Boolean is quiet: false;
	Boolean is jsonMode: false;
	String is extraLinkArg: '';
	Array of String is extraLinkObjs: Array();
	Array of String is cachedLibObjs: Array();
	Map of String is libCacheTargets: Map();
	Int is maxWorkers: 1;

	## Output metrics populated by the backend after emission/compilation.
	Int is emittedLines: 0;
	Int is shardCount: 0;
	Int is emitMs: 0;
	Int is compileMs: 0;
	Boolean is runtimeCacheHit: false;
	String is runtimeLabel: '';
	String is errorMessage: '';
}
