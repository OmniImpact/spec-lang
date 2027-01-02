#! Package base:plugin:specnative
#! Module-level reachability, dynamic/runtime symbol discovery, `.rodata`/`.data`
#! section layout, static string slots, RTTI pairs, and vtable/itable patching.

Class is NativeDataLayout{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [AcyclicStructAnalysis, IrBlock, IrFunction, IrInst, IrModule, IrStruct, IrType]],
		['base', 'plugin', 'specnative', [Elf64Writer, LinuxRegistryEmitter, LoweredChunk, StaticStringSlot, SymDataReloc]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Mem(), as Process()]]
	];

	Map of Int is stringHdrOffsets: Map();
	Map of Int is stringCstrOffsets: Map();
	Map of Int is globalDataOffsets: Map();
	Map of Int is rodataSymOffsets: Map();
	Map of Int is f64ConstOffsets: Map();
	Map of Int is staticStrTextIdx: Map();
	Int is f64AbsMaskOff: -1;
	Array of StaticStringSlot is staticStrings: Array();
	Map of Boolean is knownFnNames: Map();
	Map of Boolean is acyclicStructs: Map();
	Map of Int is structSizes: Map();
	LinuxRegistryEmitter is regs: ();

	## Resets all module-level data layout tables for a fresh build.
	Function is reset(){
		stringHdrOffsets: Map();
		stringCstrOffsets: Map();
		globalDataOffsets: Map();
		rodataSymOffsets: Map();
		f64ConstOffsets: Map();
		staticStrTextIdx: Map();
		f64AbsMaskOff: -1;
		staticStrings: Array();
		knownFnNames: Map();
		acyclicStructs: Map();
		structSizes: Map();
		regs: LinuxRegistryEmitter();
	}

	local Function of String is stripAt(String is sym){
		if { sym:startsWith(prefix: '@') } then {
			return sym:substring(start: 1, end: sym:length());
		}
		return sym;
	}

	local Function of Boolean is isFloatType(IrType is ty){
		return match(on: ty, when: [IrType:F64: { true }, IrType:F32: { true }, else: { false }]);
	}

	local Function of Int is parseIntOrZero(String is s){
		local String is t: s:trim();
		if { t == '' } then { return 0; }
		local Boolean is neg: false;
		local Int is idx: 0;
		if { t:startsWith(prefix: '-') } then {
			neg: true;
			idx: 1;
		}
		local Int is acc: 0;
		local Int is n: t:length();
		while { idx < n } {
			local Int is b: t:byteAt(index: idx);
			if { b < 48 || b > 57 } then { return 0; }
			acc: acc * 10 + (b - 48);
			idx++;
		}
		return if({ neg }, { 0 - acc }, { acc });
	}

	## Returns the byte size of [structName] (at least 16 bytes) from precomputed [structSizes] or [mod:structMap].
	Function of Int is structSize(IrModule is mod, String is structName){
		local Int is bytes: 16;
		if { structSizes:has(key: structName) } then {
			bytes: structSizes:get(key: structName, default: 16);
		}
		if { mod:structMap:has(key: structName) } then {
			local IrStruct is st: mod:structMap:get(key: structName, default: IrStruct(name: ''));
			local Int is nf: st:fieldTypes:length();
			if { st:fieldNames:length() > nf } then { nf: st:fieldNames:length(); }
			local Int is mapBytes: nf * 8;
			if { mapBytes > bytes } then { bytes: mapBytes; }
		}
		if { bytes < 16 } then { bytes: 16; }
		return bytes;
	}

	## Records minimum struct byte sizes from `FieldPtr` indices so built-in IR structs
	## absent from `mod:structMap` (e.g. `SpecUnion`, `SpecClosure`, `SpecBuf`) are never under-allocated.
	Function is collectFieldPtrStructSizes(Array of IrFunction is fns){
		times fns:length() { (Int is fi)
			local IrFunction is fn: fns:get(index: fi);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:FieldPtr: local Function(String is _dst, String is _objPtr, String is structName, Int is fieldIndex){
							local Int is need: (fieldIndex + 1) * 8;
							if { need < 16 } then { need: 16; }
							if { need > structSizes:get(key: structName, default: 0) } then {
								structSizes:set(key: structName, value: need);
							}
						},
						else: {}
					]
				}
			}
		}
	}

	## Computes acyclic struct set, precomputes struct sizes, and registers known reachable function names.
	Function is prepareMetadata(
		IrModule is mod,
		Array of IrFunction is reachable,
		[LoweredChunk] is cachedChunks: [],
		Array of Boolean is chunkReachable: Array()
	){
		times reachable:length() { (Int is ri)
			knownFnNames:set(key: reachable:get(index: ri):name, value: true);
		}
		times cachedChunks:length() { (Int is ci)
			if { chunkReachable:get(index: ci, default: false) } then {
				local LoweredChunk is ch: cachedChunks:get(index: ci);
				times ch:fnNames:length() { (Int is fi)
					knownFnNames:set(key: ch:fnNames:get(index: fi, default: ''), value: true);
				}
			}
		}
		collectFieldPtrStructSizes(fns: reachable);
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			structSizes:set(key: st:name, value: structSize(mod: mod, structName: st:name));
		}
		local AcyclicStructAnalysis is acyc: ();
		acyclicStructs: acyc:compute(structs: mod:structs);
	}

	## Freezes all read-only lookup maps so parallel lowering workers can share them safely.
	Function is freezeForParallel(IrModule is mod, Map of Int is runtimeOffsets){
		Process:mapFreeze(m: stringHdrOffsets);
		Process:mapFreeze(m: stringCstrOffsets);
		Process:mapFreeze(m: globalDataOffsets);
		Process:mapFreeze(m: rodataSymOffsets);
		Process:mapFreeze(m: knownFnNames);
		Process:mapFreeze(m: acyclicStructs);
		Process:mapFreeze(m: structSizes);
		Process:mapFreeze(m: runtimeOffsets);
		Process:mapFreeze(m: mod:structMap);
	}

	local Function is enqueueReachable(
		Map of IrFunction is fnByName,
		Map of Int is cachedFnToChunk,
		Map of Boolean is visited,
		Array of String is queue,
		String is fnName
	){
		local String is bare: stripAt(sym: fnName);
		local Boolean is known: fnByName:has(key: bare) || cachedFnToChunk:has(key: bare);
		if { bare != '' && bare != 'null' && known && !visited:has(key: bare) } then {
			visited:set(key: bare, value: true);
			queue:add(item: bare);
		}
	}

	local Function is enqueueStructMethods(
		IrModule is mod,
		String is structName,
		Map of IrFunction is fnByName,
		Map of Int is cachedFnToChunk,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs
	){
		if { structName == '' || visitedStructs:has(key: structName) || !mod:structMap:has(key: structName) } then {
			return;
		}
		visitedStructs:set(key: structName, value: true);
		local IrStruct is st: mod:structMap:get(key: structName, default: IrStruct(name: ''));
		times st:vtableFns:length() { (Int is vi)
			enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: st:vtableFns:get(index: vi));
		}
		times st:itableKeys:length() { (Int is ii)
			local [String] is fns: st:itableFns:get(index: ii);
			times fns:length() { (Int is fi)
				enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: fns:get(index: fi));
			}
		}
	}

	local Function is scanInstReachable(
		IrModule is mod,
		IrInst is inst,
		Map of IrFunction is fnByName,
		Map of Int is cachedFnToChunk,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs
	){
		match inst when [
			IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
				enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: callee);
			},
			IrInst:GlobalAddr: local Function(String is _d, String is globalName){
				enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: globalName);
				local String is bare: stripAt(sym: globalName);
				if { bare:startsWith(prefix: '.vtable.') } then {
					local String is sn: bare:substring(start: 8, end: bare:length());
					enqueueStructMethods(
						mod: mod, structName: sn, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk,
						visited: visited, queue: queue, visitedStructs: visitedStructs
					);
				}
			},
			IrInst:AllocObj: local Function(String is _d, String is structName, String is destroyFn){
				enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: destroyFn);
				enqueueStructMethods(
					mod: mod, structName: structName, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk,
					visited: visited, queue: queue, visitedStructs: visitedStructs
				);
			},
			IrInst:InitStackObj: local Function(String is _d, String is structName){
				enqueueStructMethods(
					mod: mod, structName: structName, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk,
					visited: visited, queue: queue, visitedStructs: visitedStructs
				);
			},
			IrInst:AllocaStruct: local Function(String is _s, String is structName){
				enqueueStructMethods(
					mod: mod, structName: structName, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk,
					visited: visited, queue: queue, visitedStructs: visitedStructs
				);
			},
			else: {}
		]
	}

	local Function is enqueueReflectionRoots(
		IrModule is mod,
		Map of IrFunction is fnByName,
		Map of Int is cachedFnToChunk,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs,
		Boolean is classReg,
		Boolean is heldReg,
		Boolean is visitReg
	){
		if { classReg } then {
			times mod:structs:length() { (Int is si)
				local IrStruct is st: mod:structs:get(index: si);
				if { !st:isAnonymous } then {
					enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: st:constructFn);
					enqueueStructMethods(
						mod: mod, structName: st:name, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk,
						visited: visited, queue: queue, visitedStructs: visitedStructs
					);
					if { mod:emitMethodMeta } then {
						times st:metaMethodFns:length() { (Int is mi)
							enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: st:metaMethodFns:get(index: mi));
						}
					}
				}
			}
		}
		if { heldReg } then {
			times mod:structs:length() { (Int is si)
				local IrStruct is st: mod:structs:get(index: si);
				if { !st:isAnonymous } then {
					times st:heldGetters:length() { (Int is hi)
						enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: st:heldGetters:get(index: hi));
					}
				}
			}
		}
		if { visitReg } then {
			enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: 'Arc_visitByDestroy');
			enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: 'Arc_onVisitEdge');
			enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: 'Arc_addPossibleRoot');
			times mod:visitFns:length() { (Int is vi)
				enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: mod:visitDestroyFns:get(index: vi));
				enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: mod:visitFns:get(index: vi));
			}
		}
	}

	local Function is maybeTriggerReflection(
		String is bare,
		IrModule is mod,
		Map of IrFunction is fnByName,
		Map of Int is cachedFnToChunk,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs,
		Array of Boolean is regFlags
	){
		if { !regFlags:get(index: 0, default: false) && (bare == '__spec_mem_class_reg_addr' || bare == '__spec_mem_class_reg_count') } then {
			regFlags:set(index: 0, item: true);
			enqueueReflectionRoots(
				mod: mod, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue,
				visitedStructs: visitedStructs, classReg: true, heldReg: false, visitReg: false
			);
		} else if { !regFlags:get(index: 1, default: false) && bare == '__spec_mem_held_reg_addr' } then {
			regFlags:set(index: 1, item: true);
			enqueueReflectionRoots(
				mod: mod, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue,
				visitedStructs: visitedStructs, classReg: false, heldReg: true, visitReg: false
			);
		} else if { !regFlags:get(index: 2, default: false) && (bare == '__spec_mem_visit_reg_addr' || bare == '__spec_mem_visit_reg_count') } then {
			regFlags:set(index: 2, item: true);
			enqueueReflectionRoots(
				mod: mod, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue,
				visitedStructs: visitedStructs, classReg: false, heldReg: false, visitReg: true
			);
		}
	}

	local Function is scanChunkReachable(
		IrModule is mod,
		LoweredChunk is chunk,
		Map of IrFunction is fnByName,
		Map of Int is cachedFnToChunk,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is visitedStructs,
		Array of Boolean is regFlags
	){
		times chunk:callRelocs:length() { (Int is i)
			local String is bare: stripAt(sym: chunk:callRelocs:get(index: i):name);
			enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: bare);
			maybeTriggerReflection(
				bare: bare, mod: mod, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk,
				visited: visited, queue: queue, visitedStructs: visitedStructs, regFlags: regFlags
			);
		}
		times chunk:fnAddrRelocs:length() { (Int is i)
			local String is bare: stripAt(sym: chunk:fnAddrRelocs:get(index: i):name);
			enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: bare);
		}
		times chunk:symDataRelocs:length() { (Int is i)
			local SymDataReloc is r: chunk:symDataRelocs:get(index: i);
			if { r:kind == SymDataReloc:SYM } then {
				local String is bare: stripAt(sym: r:name);
				if { bare:startsWith(prefix: '.vtable.') } then {
					enqueueStructMethods(
						mod: mod, structName: bare:substring(start: 8, end: bare:length()),
						fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, visitedStructs: visitedStructs
					);
				} else if { bare:startsWith(prefix: '.typename.') } then {
					enqueueStructMethods(
						mod: mod, structName: bare:substring(start: 10, end: bare:length()),
						fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, visitedStructs: visitedStructs
					);
				}
			}
		}
	}

	## Collects all IR functions reachable from [entryName] and runtime floor hooks,
	## also marking any reachable cached [LoweredChunk] entries in [chunkReachableOut].
	Function of Array of IrFunction is collectReachable(
		IrModule is mod,
		String is entryName,
		[LoweredChunk] is cachedChunks: [],
		Array of Boolean is chunkReachableOut: Array()
	){
		local Map of IrFunction is fnByName: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				fnByName:set(key: fn:name, value: fn);
			}
		}
		local Map of Int is cachedFnToChunk: Map();
		times cachedChunks:length() { (Int is ci)
			chunkReachableOut:add(item: false);
			local LoweredChunk is ch: cachedChunks:get(index: ci);
			times ch:fnNames:length() { (Int is fi)
				local String is nm: ch:fnNames:get(index: fi, default: '');
				if { nm != '' && !fnByName:has(key: nm) && !cachedFnToChunk:has(key: nm) } then {
					cachedFnToChunk:set(key: nm, value: ci);
				}
			}
		}
		local Array of IrFunction is result: Array();
		local Map of Boolean is visited: Map();
		local Map of Boolean is visitedStructs: Map();
		local Array of String is queue: Array();
		local Array of Boolean is regFlags: Array([false, false, false]);
		local [String] is seeds: [
			entryName, 'Heap_allocMem', 'Heap_freeMem', 'Heap_reallocMem',
			'Arc_allocObj', 'Arc_allocObjAcyclic', 'Arc_retain', 'Arc_release',
			'Pool_poolFrame', 'Pool_poolReleaseTo', 'Pool_releaseToTransferring', 'Pool_claimPool',
			'Pool_threadCleanup', 'Intern_internCstr'
		];
		times seeds:length() { (Int is si)
			enqueueReachable(fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, fnName: seeds:get(index: si));
		}
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is name: queue:get(index: qi, default: '');
			qi++;
			if { fnByName:has(key: name) } then {
				local IrFunction is fn: fnByName:get(key: name, default: IrFunction(name: '', retType: IrType:Void));
				result:add(item: fn);
				times fn:blocks:length() { (Int is bi)
					local IrBlock is blk: fn:blocks:get(index: bi);
					times blk:insts:length() { (Int is ii)
						local IrInst is inst: blk:insts:get(index: ii);
						scanInstReachable(
							mod: mod, inst: inst,
							fnByName: fnByName, cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue, visitedStructs: visitedStructs
						);
						match inst when [
							IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
								maybeTriggerReflection(
									bare: stripAt(sym: callee), mod: mod, fnByName: fnByName, cachedFnToChunk: cachedFnToChunk,
									visited: visited, queue: queue, visitedStructs: visitedStructs, regFlags: regFlags
								);
							},
							else: {}
						]
					}
				}
			} else if { cachedFnToChunk:has(key: name) } then {
				local Int is ci: cachedFnToChunk:get(key: name, default: -1);
				if { ci >= 0 && !chunkReachableOut:get(index: ci, default: false) } then {
					chunkReachableOut:set(index: ci, item: true);
					scanChunkReachable(
						mod: mod, chunk: cachedChunks:get(index: ci), fnByName: fnByName,
						cachedFnToChunk: cachedFnToChunk, visited: visited, queue: queue,
						visitedStructs: visitedStructs, regFlags: regFlags
					);
				}
			}
		}
		return result;
	}

	local Function of Boolean is isLibmSymbol(String is name){
		return match(on: name, when: [
			['sin', 'cos', 'tan', 'asin', 'acos', 'atan', 'atan2']: { true },
			['exp', 'exp2', 'expm1', 'log', 'log2', 'log10', 'log1p']: { true },
			['pow', 'cbrt', 'fma', 'hypot', 'trunc', 'ldexp', 'frexp', 'modf']: { true },
			['sinh', 'cosh', 'tanh', 'asinh', 'acosh', 'atanh']: { true },
			else: { false }
		]);
	}

	local Function of Boolean is isNativeBuiltinSymbol(String is name){
		if { name:startsWith(prefix: 'spec_') || name:startsWith(prefix: '__spec_') || name:startsWith(prefix: '_spec_') } then {
			return true;
		}
		return match(on: name, when: [
			['malloc', 'free', 'realloc', 'memcpy', 'memmove', 'memset']: { true },
			['strlen', 'strcmp', 'strncmp', 'strstr', 'exit', 'abort']: { true },
			['clock_gettime', 'nanosleep', 'gmtime_r', 'localtime_r']: { true },
			['fabs', 'sqrt', 'fmin', 'fmax', 'floor', 'ceil', 'round', 'fmod']: { true },
			else: { false }
		]);
	}

	local Function is recordExtImport(
		String is sym,
		Boolean is libm,
		Map of Boolean is seenExt,
		Array of String is extSyms,
		Array of Boolean is dynFlags
	){
		dynFlags:set(index: 0, item: true);
		if { libm } then { dynFlags:set(index: 1, item: true); }
		if { !seenExt:has(key: sym) } then {
			seenExt:set(key: sym, value: true);
			extSyms:add(item: sym);
		}
	}

	## Scans [reachable] for `DynLib`, `libm`, and external C symbol calls to decide static vs dynamic ELF64 output.
	local Function is classifyDynamicCallee(
		String is b,
		Boolean is checkDynLib,
		Map of Boolean is extDecls,
		Map of Boolean is definedFns,
		Map of Boolean is seenExt,
		Array of String is extSyms,
		Array of Boolean is dynFlags
	){
		local Boolean is isDlCall: b == 'spec_rt_dynlib_open' || b == 'spec_rt_dynlib_sym' || b == 'spec_rt_dynlib_close'
			|| b == 'DynLib_open' || b == 'DynLib_sym' || b == 'DynLib_close';
		if { checkDynLib && isDlCall } then {
			dynFlags:set(index: 0, item: true);
		} else if { b == 'spec_math_log' } then {
			recordExtImport(sym: 'log', libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
		} else if { b == 'spec_math_log2' } then {
			recordExtImport(sym: 'log2', libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
		} else if { b == 'spec_math_log10' } then {
			recordExtImport(sym: 'log10', libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
		} else if { isLibmSymbol(name: b) } then {
			recordExtImport(sym: b, libm: true, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
		} else if { extDecls:has(key: b) && !definedFns:has(key: b) && !isNativeBuiltinSymbol(name: b) } then {
			recordExtImport(sym: b, libm: false, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags);
		}
	}

	## Scans [reachable] and reachable [cachedChunks] to detect dynamic-linking needs and external imports.
	Function is collectDynamicNeeds(
		IrModule is mod,
		Array of IrFunction is reachable,
		Array of String is extSyms,
		Array of Boolean is dynFlags,
		[LoweredChunk] is cachedChunks: [],
		Array of Boolean is chunkReachable: Array()
	){
		local Map of Boolean is extDecls: Map();
		local Map of Boolean is definedFns: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { fn:isExternal } then {
				extDecls:set(key: fn:name, value: true);
			} else {
				definedFns:set(key: fn:name, value: true);
			}
		}
		times cachedChunks:length() { (Int is ci)
			if { chunkReachable:get(index: ci, default: false) } then {
				local LoweredChunk is ch: cachedChunks:get(index: ci);
				times ch:fnNames:length() { (Int is fi)
					definedFns:set(key: ch:fnNames:get(index: fi, default: ''), value: true);
				}
			}
		}
		local Map of Boolean is seenExt: Map();
		times reachable:length() { (Int is fi)
			local IrFunction is fn: reachable:get(index: fi);
			local Boolean is checkDynLib: !fn:name:startsWith(prefix: 'LinuxThreadAbi_') && !fn:name:startsWith(prefix: 'DynLib_');
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					local String is rawCallee: match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function of String(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
							return callee;
						},
						IrInst:IrCallVariadic: local Function of String(
							String is _d, Boolean is _h, IrType is _r, String is callee,
							[IrType] is _ft, [IrType] is _at, [String] is _args
						){
							return callee;
						},
						else: { '' }
					];
					if { rawCallee != '' } then {
						classifyDynamicCallee(
							b: stripAt(sym: rawCallee), checkDynLib: checkDynLib, extDecls: extDecls,
							definedFns: definedFns, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags
						);
					}
				}
			}
		}
		times cachedChunks:length() { (Int is ci)
			if { chunkReachable:get(index: ci, default: false) } then {
				local LoweredChunk is ch: cachedChunks:get(index: ci);
				local Boolean is isDynLibChunk: ch:fnNames:length() > 0
					&& (ch:fnNames:get(index: 0, default: ''):startsWith(prefix: 'LinuxThreadAbi_')
						|| ch:fnNames:get(index: 0, default: ''):startsWith(prefix: 'DynLib_'));
				times ch:callRelocs:length() { (Int is ri)
					classifyDynamicCallee(
						b: stripAt(sym: ch:callRelocs:get(index: ri):name), checkDynLib: !isDynLibChunk,
						extDecls: extDecls, definedFns: definedFns, seenExt: seenExt, extSyms: extSyms, dynFlags: dynFlags
					);
				}
			}
		}
	}

	## Collects all runtime helper symbols referenced by [reachable] and reachable [cachedChunks].
	Function of Map of Boolean is collectUsedRuntimeSyms(
		Array of IrFunction is reachable,
		[LoweredChunk] is cachedChunks: [],
		Array of Boolean is chunkReachable: Array()
	){
		local Map of Boolean is used: Map();
		times reachable:length() { (Int is fi)
			local IrFunction is fn: reachable:get(index: fi);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
							used:set(key: stripAt(sym: callee), value: true);
						},
						IrInst:IrCallVariadic: local Function(
							String is _d, Boolean is _h, IrType is _r, String is callee,
							[IrType] is _ft, [IrType] is _at, [String] is _args
						){
							used:set(key: stripAt(sym: callee), value: true);
						},
						IrInst:GlobalAddr: local Function(String is _d, String is globalName){
							used:set(key: stripAt(sym: globalName), value: true);
						},
						IrInst:BinOp: local Function(String is _d, String is op, String is _l, String is _r, IrType is ty){
							if { op == '%' && isFloatType(ty: ty) } then {
								used:set(key: 'fmod', value: true);
							}
						},
						else: {}
					]
				}
			}
		}
		times cachedChunks:length() { (Int is ci)
			if { chunkReachable:get(index: ci, default: false) } then {
				local LoweredChunk is ch: cachedChunks:get(index: ci);
				times ch:callRelocs:length() { (Int is ri)
					used:set(key: stripAt(sym: ch:callRelocs:get(index: ri):name), value: true);
				}
				times ch:fnAddrRelocs:length() { (Int is ri)
					used:set(key: stripAt(sym: ch:fnAddrRelocs:get(index: ri):name), value: true);
				}
			}
		}
		return used;
	}

	local Function of StaticStringSlot is addStaticString(Elf64Writer is elf, String is text){
		local Int is cOff: elf:addRodataCstr(text: text);
		elf:rodata:alignTo(alignment: 8);
		elf:rodata:writeU64(v: 0x100000001); # rc=1, flags=1 (IMMORTAL)
		elf:rodata:writeU64(v: 0x53545242);  # "STRB" tag
		local Int is hOff: elf:reserveRodataBytes(bytes: 64);
		local StaticStringSlot is slot: (hdrOff: hOff, cstrOff: cOff, byteLen: text:byteLength());
		staticStrings:add(item: slot);
		return slot;
	}

	local Function is registerBuiltinString(Elf64Writer is elf, String is keyPrefix, String is text){
		local StaticStringSlot is slot: addStaticString(elf: elf, text: text);
		stringCstrOffsets:set(key: "{{keyPrefix}}_c__", value: slot:cstrOff);
		stringCstrOffsets:set(key: "{{keyPrefix}}_hdr__", value: slot:hdrOff);
	}

	## Reserves `.rodata` and `.data` slots for builtin strings, runtime globals, literals, RTTI, and struct tables.
	Function is prepareDataSections(
		IrModule is mod,
		Elf64Writer is elf,
		Boolean is needsDynamic,
		Boolean is needsLibm,
		Array of String is extSyms
	){
		stringCstrOffsets:set(key: '__nl__', value: elf:addRodataCstr(text: "\n"));
		stringCstrOffsets:set(key: '__os__', value: elf:addRodataCstr(text: 'linux'));
		registerBuiltinString(elf: elf, keyPrefix: '__empty', text: '');
		registerBuiltinString(elf: elf, keyPrefix: '__type', text: 'String');
		registerBuiltinString(elf: elf, keyPrefix: '__true', text: 'true');
		registerBuiltinString(elf: elf, keyPrefix: '__false', text: 'false');
		registerBuiltinString(elf: elf, keyPrefix: '__nan', text: 'NaN');
		registerBuiltinString(elf: elf, keyPrefix: '__inf', text: 'Infinity');
		registerBuiltinString(elf: elf, keyPrefix: '__neginf', text: '-Infinity');

		globalDataOffsets:set(key: '__argc__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__argv__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__main_tls__', value: elf:reserveDataBytes(bytes: 320));
		globalDataOffsets:set(key: '__arc_prune_state__', value: elf:reserveDataBytes(bytes: 64));
		globalDataOffsets:set(key: '__intern_state__', value: elf:reserveDataBytes(bytes: 16));
		globalDataOffsets:set(key: '__active_threads__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__thread_seq__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__in_flight_tasks__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__os_last_errno__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__os_last_error_cstr__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__cpu_features__', value: elf:reserveDataWord());
		if { needsDynamic } then {
			local [String] is neededLibs: ['libc.so.6'];
			if { needsLibm } then { neededLibs:push(item: 'libm.so.6'); }
			local [String] is dynSyms: [
				'__libc_start_main',
				'dlopen', 'dlsym', 'dlclose', 'dlerror',
				'__errno_location'
			];
			local Map of Boolean is seenDyn: Map();
			times dynSyms:length() { (Int is di)
				seenDyn:set(key: dynSyms:get(index: di), value: true);
			}
			times extSyms:length() { (Int is ei)
				local String is es: extSyms:get(index: ei, default: '');
				if { es != '' && !seenDyn:has(key: es) } then {
					seenDyn:set(key: es, value: true);
					dynSyms:push(item: es);
				}
			}
			elf:prepareDynamicImports(neededLibs: neededLibs, symNames: dynSyms);
		}
		globalDataOffsets:set(key: '__heap_ptr__', value: elf:reserveDataWord());
		globalDataOffsets:set(key: '__heap_end__', value: elf:reserveDataWord());
		regs:prepare(mod: mod, elf: elf);
		globalDataOffsets:set(key: '__class_reg__', value: regs:classRegOff);
		globalDataOffsets:set(key: '__class_reg_count__', value: regs:classRegCountOff);
		globalDataOffsets:set(key: '__held_reg__', value: regs:heldRegOff);
		globalDataOffsets:set(key: '__visit_reg__', value: regs:visitRegOff);
		globalDataOffsets:set(key: '__visit_reg_count__', value: regs:visitRegCountOff);
		globalDataOffsets:set(key: '__atomic_levels__', value: elf:reserveDataBytes(bytes: 54 * 8));
		globalDataOffsets:set(key: '__atomic_lock__', value: elf:reserveDataWord());

		times mod:stringLiterals:length() { (Int is si)
			local String is lit: mod:stringLiterals:get(index: si, default: '');
			local StaticStringSlot is slot: ensureStaticString(elf: elf, text: lit);
			stringCstrOffsets:set(key: "{{si}}", value: slot:cstrOff);
			stringHdrOffsets:set(key: "{{si}}", value: slot:hdrOff);
			rodataSymOffsets:set(key: "@.str.{{si}}", value: slot:cstrOff);
		}

		local Int is rttiCount: mod:rttiPairStrIds:length();
		local Int is rttiBytes: if({ rttiCount > 0 }, { rttiCount * 8 }, { 16 });
		globalDataOffsets:set(key: '__spec_rtti_pairs', value: elf:reserveDataBytes(bytes: rttiBytes));

		times mod:globalNames:length() { (Int is gi)
			local String is gName: mod:globalNames:get(index: gi, default: '');
			if { gName != '' } then {
				local Int is gArr: mod:globalArrayLen:get(index: gi, default: 0);
				local Int is gBytes: if({ gArr > 0 }, { gArr * 8 }, { 8 });
				local Int is gOff: elf:reserveDataBytes(bytes: gBytes);
				local String is gInit: mod:globalInits:get(index: gi, default: '');
				if { gArr == 0 && gInit != '' && gInit != '0' && gInit != 'null' && gInit != 'zeroinitializer' && gInit != 'false' } then {
					local Int is iv: if({ gInit == 'true' }, { 1 }, { parseIntOrZero(s: gInit) });
					elf:data:patchU64(offset: gOff, v: iv);
				}
				globalDataOffsets:set(key: gName, value: gOff);
			}
		}

		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local String is qn: if({ st:qualifiedName != '' }, { st:qualifiedName }, { st:name });
			local String is fnStr: if({ st:fullName != '' }, { st:fullName }, { qn });
			rodataSymOffsets:set(key: "@.typename.{{st:name}}", value: elf:addRodataCstr(text: qn));
			rodataSymOffsets:set(key: "@.fullname.{{st:name}}", value: elf:addRodataCstr(text: fnStr));

			local Int is vtLen: if({ st:vtableFns:length() > 0 }, { st:vtableFns:length() }, { 1 });
			globalDataOffsets:set(key: "@.vtable.{{st:name}}", value: elf:reserveDataBytes(bytes: vtLen * 8));

			local Int is nIt: st:itableKeys:length();
			if { nIt > 0 } then {
				times nIt { (Int is ii)
					local String is ifName: st:itableKeys:get(index: ii);
					local [String] is fns: st:itableFns:get(index: ii);
					globalDataOffsets:set(key: "@.itbl.{{st:name}}.{{ifName}}", value: elf:reserveDataBytes(bytes: fns:length() * 8));
				}
				globalDataOffsets:set(key: "@.itable.{{st:name}}", value: elf:reserveDataBytes(bytes: (nIt + 1) * 16));
			}
		}
	}

	## Returns the deduplicated [StaticStringSlot] for [text], emitting it into `.rodata` on first use.
	Function of StaticStringSlot is ensureStaticString(Elf64Writer is elf, String is text){
		if { staticStrTextIdx:has(key: text) } then {
			return staticStrings:get(index: staticStrTextIdx:get(key: text, default: 0));
		}
		local Int is idx: staticStrings:length();
		local StaticStringSlot is slot: addStaticString(elf: elf, text: text);
		staticStrTextIdx:set(key: text, value: idx);
		return slot;
	}

	## Returns the `.rodata` offset for IEEE-754 f64 constant [bits], emitting it on first use.
	Function of Int is ensureF64Const(Elf64Writer is elf, Int is bits){
		local String is k: "{{bits}}";
		if { f64ConstOffsets:has(key: k) } then {
			return f64ConstOffsets:get(key: k, default: 0);
		}
		elf:rodata:alignTo(alignment: 8);
		local Int is off: elf:rodata:length();
		f64ConstOffsets:set(key: k, value: off);
		elf:rodata:writeU64(v: bits);
		return off;
	}

	## Returns the 16-byte aligned `.rodata` offset for the `fabs` sign-clear mask, emitting it on first use.
	Function of Int is ensureF64AbsMask(Elf64Writer is elf){
		if { f64AbsMaskOff >= 0 } then { return f64AbsMaskOff; }
		elf:rodata:alignTo(alignment: 16);
		f64AbsMaskOff: elf:rodata:length();
		elf:rodata:writeU64(v: 0x7FFFFFFFFFFFFFFF);
		elf:rodata:writeU64(v: 0x7FFFFFFFFFFFFFFF);
		return f64AbsMaskOff;
	}

	## Parses decimal float literal [text] with exact integer mantissa scaling for simple decimals.
	held Function of Float is parseFloatExact(String is text){
		local String is t: text:trim();
		if { t == '' } then { return 0.0; }
		local Int is n: t:length();
		local Int is i: 0;
		local Boolean is neg: false;
		if { t:byteAt(index: 0) == 45 } then { neg: true; i: 1; }
		else if { t:byteAt(index: 0) == 43 } then { i: 1; }
		local Int is mant: 0;
		local Int is digits: 0;
		local Int is fracDigits: 0;
		local Boolean is seenDot: false;
		local Boolean is simple: true;
		while { i < n && simple } {
			local Int is ch: t:byteAt(index: i);
			if { ch >= 48 && ch <= 57 } then {
				if { digits < 18 } then {
					mant: mant * 10 + (ch - 48);
					digits++;
					if { seenDot } then { fracDigits++; }
				} else {
					simple: false;
				}
			} else if { ch == 46 && !seenDot } then {
				seenDot: true;
			} else if { ch == 95 } then {
				# skip underscore separator
			} else {
				simple: false;
			}
			i++;
		}
		if { !simple || digits == 0 || fracDigits > 18 } then {
			return t:toFloat(default: 0.0);
		}
		local Float is v: mant as Float;
		if { fracDigits > 0 } then {
			local Int is p10: 1;
			times fracDigits { p10: p10 * 10; }
			v: v / (p10 as Float);
		}
		return if({ neg }, { -v }, { v });
	}

	## Pre-scans [reachable] functions and writes deduplicated 8-byte aligned `f64` constants
	## and a 16-byte aligned `fabs` sign-bit mask into `.rodata`.
	Function is prepareFloatConstPool(Elf64Writer is elf, Array of IrFunction is reachable){
		local Boolean is needsAbsMask: false;
		times reachable:length() { (Int is fi)
			local IrFunction is fn: reachable:get(index: fi);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:ConstFloat: local Function(String is _dst, String is text){
							local Int is bits: Mem:floatToBits(val: NativeDataLayout:parseFloatExact(text: text));
							if { bits != 0 } then {
								local String is k: "{{bits}}";
								if { !f64ConstOffsets:has(key: k) } then {
									elf:rodata:alignTo(alignment: 8);
									f64ConstOffsets:set(key: k, value: elf:rodata:length());
									elf:rodata:writeU64(v: bits);
								}
							}
						},
						IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is args){
							if { args:length() == 1 && stripAt(sym: callee) == 'fabs' } then {
								needsAbsMask: true;
							}
						},
						else: {}
					]
				}
			}
		}
		if { needsAbsMask } then {
			elf:rodata:alignTo(alignment: 16);
			f64AbsMaskOff: elf:rodata:length();
			elf:rodata:writeU64(v: 0x7FFFFFFFFFFFFFFF);
			elf:rodata:writeU64(v: 0x7FFFFFFFFFFFFFFF);
		}
	}

	## Patches static string headers in `.rodata` once [rodataVaddr] is known.
	Function is patchStaticStrings(Elf64Writer is elf, Int is rodataVaddr){
		times staticStrings:length() { (Int is si)
			local StaticStringSlot is slot: staticStrings:get(index: si);
			elf:rodata:patchU64(offset: slot:hdrOff, v: rodataVaddr + slot:cstrOff);
			elf:rodata:patchU64(offset: slot:hdrOff + 8, v: slot:byteLen);
			elf:rodata:patchU64(offset: slot:hdrOff + 16, v: slot:byteLen);
			elf:rodata:patchU64(offset: slot:hdrOff + 24, v: 1);
		}
	}

	## Patches `__spec_rtti_pairs` pointers in `.data` once [rodataVaddr] is known.
	Function is patchRttiPairs(IrModule is mod, Elf64Writer is elf, Int is rodataVaddr){
		local Int is rttiOff: globalDataOffsets:get(key: '__spec_rtti_pairs', default: 0);
		times mod:rttiPairStrIds:length() { (Int is ri)
			local Int is strId: mod:rttiPairStrIds:get(index: ri, default: -1);
			if { strId >= 0 && stringCstrOffsets:has(key: "{{strId}}") } then {
				local Int is cOff: stringCstrOffsets:get(key: "{{strId}}", default: 0);
				elf:data:patchU64(offset: rttiOff + ri * 8, v: rodataVaddr + cOff);
			}
		}
	}

	local Function is patchItablesForStruct(
		IrStruct is st,
		Elf64Writer is elf,
		Int is rodataVaddr,
		Int is dataVaddr,
		Function of Int(String) is resolveSym
	){
		local Int is itOff: globalDataOffsets:get(key: "@.itable.{{st:name}}", default: 0);
		times st:itableKeys:length() { (Int is ii)
			local String is ifName: st:itableKeys:get(index: ii);
			local [String] is fns: st:itableFns:get(index: ii);
			local Int is itblOff: globalDataOffsets:get(key: "@.itbl.{{st:name}}.{{ifName}}", default: 0);
			times fns:length() { (Int is fi)
				local String is fsym: fns:get(index: fi);
				local Int is fval: 0;
				if { fsym:startsWith(prefix: '__field__:') } then {
					local Array of String is parts: fsym:split(delimiter: ':');
					fval: parseIntOrZero(s: parts:get(index: 2, default: '0')) * 8;
				} else {
					fval: resolveSym(fsym);
				}
				elf:data:patchU64(offset: itblOff + fi * 8, v: fval);
			}
			local Int is tagAddr: resolveSym("@.typename.{{ifName}}");
			elf:data:patchU64(offset: itOff + ii * 16, v: tagAddr);
			elf:data:patchU64(offset: itOff + ii * 16 + 8, v: dataVaddr + itblOff);
		}
	}

	## Patches struct vtables and itables in `.data` using [resolveSym].
	Function is patchStructTables(
		IrModule is mod,
		Elf64Writer is elf,
		Int is rodataVaddr,
		Int is dataVaddr,
		Function of Int(String) is resolveSym
	){
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			local Int is vtLen: st:vtableFns:length();
			if { vtLen > 0 } then {
				local Boolean is hasItable: st:itableKeys:length() > 0;
				if { hasItable } then {
					patchItablesForStruct(st: st, elf: elf, rodataVaddr: rodataVaddr, dataVaddr: dataVaddr, resolveSym: resolveSym);
				}
				local Int is vtOff: globalDataOffsets:get(key: "@.vtable.{{st:name}}", default: 0);
				times vtLen { (Int is vi)
					local Int is slotVal: 0;
					if { vi == 2 && hasItable } then {
						slotVal: dataVaddr + globalDataOffsets:get(key: "@.itable.{{st:name}}", default: 0);
					} else {
						slotVal: resolveSym(st:vtableFns:get(index: vi));
					}
					elf:data:patchU64(offset: vtOff + vi * 8, v: slotVal);
				}
			}
		}
	}
}
