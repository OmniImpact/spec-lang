#! Package base:compiler:plugin
#! Pluggable code-generation backend interface converting Spec IR ([IrModule])
#! into target IR text, sharded emission units, runtime modules, or executables.

Interface is IBackendPlugin{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'plugin', BackendBuildConfig],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
	];

	## Unique backend identifier (e.g. `'specllvm'`).
	Function of String is name();

	## Human-readable one-line description of this backend.
	Function of String is description();

	## True when this backend supports compiling for [targetOs] ('linux', 'macos', 'windows')
	## and [buildMode] ('debug', 'dev', 'release').
	Function of Boolean is supports(String is targetOs, String is buildMode);

	## True when this backend requests a declaration-only thin AST snapshot ([IBackendAstView])
	## attached to [BackendBuildConfig:astView] after IR construction.
	Function of Boolean is needsThinAst();

	## True when this backend caches compiled library slices as external `.o` object shards
	## (linked later by the backend). When false, the driver caches optimized Spec IR slices
	## (`.specir`) instead so the backend still receives a complete [IrModule].
	Function of Boolean is supportsObjLibCache();

	## Emits full textual target IR (e.g. LLVM IR) for [mod] targeting [targetOs].
	Function of String is emitText(IrModule is mod, String is targetOs: '');

	## Emits full textual target IR in parallel using [scope] and up to [threads] workers.
	Function of String is emitModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads, Boolean is debugMode: false);

	## Emits a single OS-specific sysabi shard for [mod].
	Function of String is emitOsShardText(IrModule is mod, Boolean is debugMode: false);

	## Emits the standalone target runtime source/IR for [targetOs].
	Function of String is emitRuntimeText(String is targetOs: '');

	## Emits [mod] partitioned into up to [shards] parallel textual units,
	## skipping any function names present in [skipFnNames].
	Function of [String] is emitShardsScoped(
		IrModule is mod,
		Map of Boolean is skipFnNames,
		ThreadScope is scope,
		Int is shards,
		Boolean is allowSingleModule,
		Boolean is debugMode: false
	);

	## Emits per-library-slice textual IR in parallel, invoking [onSlice] for each slice.
	Function is emitSlicesStreamScoped(
		IrModule is mod,
		[Map of Boolean] is sliceFnSets,
		ThreadScope is scope,
		Int is threads,
		Map of Boolean is ownedBySlices,
		Function of Void(Int, String) is onSlice,
		Boolean is debugMode: false
	);

	## Compiles [mod] according to [config] using [scope] and writes the target output.
	## Returns 0 on success or a non-zero exit code on failure.
	Function of Int is compileAndLink(IrModule is mod, BackendBuildConfig is config, ThreadScope is scope);
}
