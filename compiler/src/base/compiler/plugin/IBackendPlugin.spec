#! Package base:compiler:plugin
#! Pluggable code-generation backend interface converting Spec IR ([IrModule])
#! into target IR text, object files, or native executables.

Interface is IBackendPlugin{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'plugin', BackendBuildConfig],
		['base', 'sys', 'thread', ThreadScope]
	];

	## Unique backend identifier (e.g. `'specllvm'`).
	Function of String is name();

	## Human-readable one-line description of this backend.
	Function of String is description();

	## Emits textual target IR (e.g. LLVM IR) for [mod] targeting [targetOs].
	Function of String is emitText(IrModule is mod, String is targetOs: '');

	## Emits the standalone target runtime source/IR for [targetOs].
	Function of String is emitRuntimeText(String is targetOs: '');

	## Emits per-OS runtime and sysabi shard files into [outDir], returning true on success.
	Function of Boolean is emitOsShards(IrModule is mod, String is outDir);

	## Compiles [mod] according to [config] using [scope] and writes the target output.
	## Returns 0 on success or a non-zero exit code on failure.
	Function of Int is compileAndLink(IrModule is mod, BackendBuildConfig is config, ThreadScope is scope);
}
