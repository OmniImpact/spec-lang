#! Package base:compiler:plugin
#! Configuration, callbacks, and metric output carrier passed from [Driver] to an [IBackendPlugin].

Class is BackendBuildConfig{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'plugin', [IBackendAstView, ThinAstView]],
		['base', 'struct', Array]
	];

	String is inputPath: '';
	String is outputPath: '';
	String is emitIrPath: '';
	String is emitOsShardsDir: '';
	String is targetOs: '';
	String is optFlag: '-Og';
	Int is optLevel: 1;
	Boolean is useThinLto: false;
	Boolean is debugMode: false;
	Boolean is nativeCpu: false;
	String is cpuMode: '';
	Boolean is noCache: false;
	Boolean is cleanCache: false;
	Boolean is usesWindow: false;
	Boolean is quiet: false;
	Boolean is jsonMode: false;
	Boolean is useShards: false;
	String is singleIrPath: '';
	Array of String is shardIrPaths: Array();
	String is extraLinkArg: '';
	Array of String is extraLinkObjs: Array();
	Array of String is cachedNativeChunkPaths: Array();
	Array of String is pendingNativeChunkPaths: Array();
	[Array of String] is pendingNativeChunkFnNames: [];
	Array of String is linkFlags: Array();
	String is irCacheDir: '';
	Int is maxWorkers: 1;
	IBackendAstView is astView: ThinAstView();

	## Progress, cancellation, diagnostic, and post-link cache hooks supplied by [Driver].
	Function is onSubstep: local Function(String is _label, String is _detail){};
	Function is onShardProgress: local Function(String is _phase, Int is _index, Int is _total, String is _path, String is _status, Int is _ms){};
	Function is onError: local Function(String is _msg){};
	Function of Boolean is isCancelled: local Function of Boolean(){ return false; };
	Function is onLinkSuccess: local Function(){};

	## Output metrics populated by the backend after emission/compilation.
	Int is emittedLines: 0;
	Int is shardCount: 0;
	Int is emitMs: 0;
	Int is compileMs: 0;
	String is errorMessage: '';
}
