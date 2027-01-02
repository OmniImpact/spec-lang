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
		['base', 'sys', [as Dir(), as File(), as Mem(), as Process(), as Syscall()]],
		['base', 'sys', 'thread', ThreadScope]
	];

	held Int is SYS_RENAMEAT: 264;
	held Int is SYS_FCHMODAT: 268;
	held Int is AT_FDCWD: -100;
	held Int is MODE_0755: 493;

	local Function of Int is allocCstr(String is text){
		local Int is n: text:byteLength();
		local Int is srcPtr: Mem:loadI64(ptr: Mem:objToAddr(obj: text), byteOffset: 0);
		local Int is buf: Mem:alloc(bytes: n + 1);
		if { buf == 0 } then { return 0; }
		if { srcPtr != 0 && n > 0 } then {
			Mem:copy(dst: buf, src: srcPtr, bytes: n);
		}
		Mem:storeByte(ptr: buf, byteOffset: n, val: 0);
		return buf;
	}

	replace Function of String is name(){
		return 'specnative';
	}

	replace Function of String is description(){
		return 'Pure-Spec native ELF64 x86-64 code generation backend (Linux dev/debug)';
	}

	replace Function of Boolean is supports(String is targetOs, String is buildMode){
		return targetOs == 'linux' && (buildMode == 'dev' || buildMode == 'debug');
	}

	replace Function of Boolean is needsThinAst(){
		return true;
	}

	replace Function of Boolean is supportsObjLibCache(){
		return false;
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

	local Function is persistSavedNativeChunks(SpecNativeLowerer is lowerer, String is irCacheDir){
		if { lowerer:savedChunkPaths:length() == 0 || irCacheDir == '' } then { return; }
		Dir:makeDirAll(path: irCacheDir);
		local Int is pid: Process:getPid();
		times lowerer:savedChunkPaths:length() { (Int is ci)
			local String is dstPath: lowerer:savedChunkPaths:get(index: ci, default: '');
			local String is blob: lowerer:savedChunkBlobs:get(index: ci, default: '');
			if { dstPath != '' && blob != '' } then {
				local String is tmpPath: "{{dstPath}}.tmp.{{pid}}";
				if { fileWrite(path: tmpPath, content: blob) } then {
					local Int is srcBuf: allocCstr(text: tmpPath);
					local Int is dstBuf: allocCstr(text: dstPath);
					local Boolean is renamed: false;
					if { srcBuf != 0 && dstBuf != 0 } then {
						local Int is rc: Syscall:call5(
							nr: SpecNativePlugin:SYS_RENAMEAT,
							a1: SpecNativePlugin:AT_FDCWD,
							a2: srcBuf,
							a3: SpecNativePlugin:AT_FDCWD,
							a4: dstBuf,
							a5: 0
						);
						renamed: rc == 0;
					}
					if { srcBuf != 0 } then { Mem:free(ptr: srcBuf); }
					if { dstBuf != 0 } then { Mem:free(ptr: dstBuf); }
					if { !renamed } then { fileRemove(path: tmpPath); }
				}
			}
		}
	}

	replace Function of Int is compileAndLink(IrModule is mod, BackendBuildConfig is config, ThreadScope is scope){
		local Int is t0: Process:clockMs();
		if { config:outputPath == '' } then {
			config:errorMessage: 'specnative: missing outputPath';
			return 1;
		}
		local X64Features is features: X64Features:fromCpuMode(mode: config:cpuMode, nativeFlag: config:nativeCpu);
		local Int is workers: config:maxWorkers;
		if { workers <= 0 } then {
			workers: Process:threadCount() / 2;
			if { workers < 1 } then { workers: 1; }
		}
		local Int is nativeOpt: if({ config:debugMode || config:optLevel <= 0 || config:optFlag == '-O0' }, { 0 }, { 1 });
		local SpecNativeLowerer is lowerer: ();
		local ByteBuf is exeBuf: lowerer:buildExecutableScoped(
			mod: mod, features: features, scope: scope, threads: workers,
			debugMode: config:debugMode, inputPath: config:inputPath, optLevel: nativeOpt,
			cachedChunkPaths: config:cachedNativeChunkPaths,
			pendingChunkPaths: config:pendingNativeChunkPaths,
			pendingChunkFnNames: config:pendingNativeChunkFnNames
		);
		if { exeBuf:length() == 0 } then {
			config:errorMessage: lowerer:errorMessage;
			return 1;
		}
		local String is raw: exeBuf:toRawString();
		local String is tmpPath: "{{config:outputPath}}.specnative.tmp";
		if { !fileWrite(path: tmpPath, content: raw) } then {
			config:errorMessage: "specnative: failed to write '{{tmpPath}}'";
			return 1;
		}
		local Int is tmpBuf: allocCstr(text: tmpPath);
		local Int is outBuf: allocCstr(text: config:outputPath);
		local Int is rcChmod: -1;
		local Int is rcRename: -1;
		if { tmpBuf != 0 && outBuf != 0 } then {
			rcChmod: Syscall:call5(
				nr: SpecNativePlugin:SYS_FCHMODAT,
				a1: SpecNativePlugin:AT_FDCWD,
				a2: tmpBuf,
				a3: SpecNativePlugin:MODE_0755,
				a4: 0,
				a5: 0
			);
			if { rcChmod == 0 } then {
				rcRename: Syscall:call5(
					nr: SpecNativePlugin:SYS_RENAMEAT,
					a1: SpecNativePlugin:AT_FDCWD,
					a2: tmpBuf,
					a3: SpecNativePlugin:AT_FDCWD,
					a4: outBuf,
					a5: 0
				);
			}
		}
		if { tmpBuf != 0 } then { Mem:free(ptr: tmpBuf); }
		if { outBuf != 0 } then { Mem:free(ptr: outBuf); }
		if { rcChmod != 0 } then {
			config:errorMessage: "specnative: failed to chmod '{{tmpPath}}'";
			return 1;
		}
		if { rcRename != 0 } then {
			config:errorMessage: "specnative: failed to rename '{{tmpPath}}' -> '{{config:outputPath}}'";
			return 1;
		}
		config:compileMs: Process:clockMs() - t0;
		persistSavedNativeChunks(lowerer: lowerer, irCacheDir: config:irCacheDir);
		config:onLinkSuccess();
		local String is elfKind: if({ lowerer:isDynamicOutput }, { 'dynamic' }, { 'static' });
		config:onSubstep(label: "emitted {{elfKind}} ELF64 directly -> {{config:outputPath}}", detail: "{{exeBuf:length()}} bytes");
		return 0;
	}
}
