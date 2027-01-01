#! Package base:plugin:specnative
#! Pure-Spec native code-generation backend plugin (v0.1: Linux x86-64 `dev` mode).
#! Emits a runnable static ELF64 executable directly with zero external linker.

Class of IBackendPlugin is SpecNativePlugin{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrModule],
		['base', 'compiler', 'plugin', [BackendBuildConfig, IBackendPlugin]],
		['base', 'plugin', 'specnative', [ByteBuf, SpecNativeLowerer, X64Features]],
		['base', 'struct', Map],
		['base', 'sys', [as File(), as Mem(), as Process(), as Syscall()]],
		['base', 'sys', 'thread', ThreadScope]
	];

	held Int is SYS_FCHMODAT: 268;
	held Int is AT_FDCWD: -100;
	held Int is MODE_0755: 493;

	replace Function of String is name(){
		return 'specnative';
	}

	replace Function of String is description(){
		return 'Pure-Spec native ELF64 x86-64 code generation backend (Linux dev/debug)';
	}

	replace Function of Boolean is supports(String is targetOs, String is buildMode){
		return targetOs == 'linux' && (buildMode == 'dev' || buildMode == 'debug');
	}

	replace Function of String is emitText(IrModule is mod, String is targetOs: ''){
		return '';
	}

	replace Function of String is emitModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads, Boolean is debugMode: false){
		return '';
	}

	replace Function of String is emitOsShardText(IrModule is mod, Boolean is debugMode: false){
		return '';
	}

	replace Function of String is emitRuntimeText(String is targetOs: ''){
		return '';
	}

	replace Function of [String] is emitShardsScoped(
		IrModule is mod,
		Map of Boolean is skipFnNames,
		ThreadScope is scope,
		Int is shards,
		Boolean is allowSingleModule,
		Boolean is debugMode: false
	){
		return [];
	}

	replace Function is emitSlicesStreamScoped(
		IrModule is mod,
		[Map of Boolean] is sliceFnSets,
		ThreadScope is scope,
		Int is threads,
		Map of Boolean is ownedBySlices,
		Function of Void(Int, String) is onSlice,
		Boolean is debugMode: false
	){}

	replace Function of Int is compileAndLink(IrModule is mod, BackendBuildConfig is config, ThreadScope is scope){
		local Int is t0: Process:clockMs();
		if { config:outputPath == '' } then {
			config:errorMessage: 'specnative: missing outputPath';
			return 1;
		}
		local X64Features is features: X64Features:fromCpuMode(mode: config:cpuMode, nativeFlag: config:nativeCpu);
		local SpecNativeLowerer is lowerer: ();
		local ByteBuf is exeBuf: lowerer:buildExecutable(
			mod: mod, features: features, debugMode: config:debugMode, inputPath: config:inputPath
		);
		if { exeBuf:length() == 0 } then {
			config:errorMessage: lowerer:errorMessage;
			return 1;
		}
		local String is raw: exeBuf:toRawString();
		if { !fileWrite(path: config:outputPath, content: raw) } then {
			config:errorMessage: "specnative: failed to write '{{config:outputPath}}'";
			return 1;
		}
		local Int is pathLen: config:outputPath:byteLength();
		local Int is pathPtr: Mem:loadI64(ptr: Mem:objToAddr(obj: config:outputPath), byteOffset: 0);
		local Int is pathBuf: Mem:alloc(bytes: pathLen + 1);
		if { pathBuf != 0 } then {
			local Int is rc: 0;
			if { pathPtr != 0 } then {
				Mem:copy(dst: pathBuf, src: pathPtr, bytes: pathLen);
				Mem:storeByte(ptr: pathBuf, byteOffset: pathLen, val: 0);
				rc: Syscall:call5(
					nr: SpecNativePlugin:SYS_FCHMODAT,
					a1: SpecNativePlugin:AT_FDCWD,
					a2: pathBuf,
					a3: SpecNativePlugin:MODE_0755,
					a4: 0,
					a5: 0
				);
			}
			Mem:free(ptr: pathBuf);
			if { rc != 0 } then {
				config:errorMessage: "specnative: failed to chmod '{{config:outputPath}}'";
				return 1;
			}
		}
		config:compileMs: Process:clockMs() - t0;
		local String is elfKind: if({ lowerer:isDynamicOutput }, { 'dynamic' }, { 'static' });
		config:onSubstep(label: "emitted {{elfKind}} ELF64 directly -> {{config:outputPath}}", detail: "{{exeBuf:length()}} bytes");
		return 0;
	}
}
