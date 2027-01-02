#! Package base:plugin:specnative
#! Single-pass Linux x86-64 runtime stub emitter for [SpecNativeLowerer].
#! Emits only the minimal OS/hardware primitives, SpecBuf string helpers,
#! and fallback core-only allocator stubs, with clean relocation patching.

Class is LinuxRuntimeStubs{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [AddrReloc, LinuxFloatStubs, LinuxSimdStubs, LinuxSpanStubs, SymReloc, X64Encoder, X64Features]],
		['base', 'struct', [Array, Map]]
	];

	held Int is MMAP_CHUNK_BYTES: 1048576;

	Map of Int is runtimeOffsets: Map();
	Int is startOffset: 0;
	Int is mainCallPatch: 0;
	Int is bumpAllocOff: 0;
	Int is bufDestroyOff: 0;
	Int is bufAllocOff: 0;
	Int is closureDestroyOff: 0;
	Int is boxDestroyOff: 0;
	Int is noopOff: 0;

	Array of AddrReloc is addrRelocs: Array();
	Array of SymReloc is extCalls: Array();
	Array of SymReloc is extAddrs: Array();

	local Int is argcOff: 0;
	local Int is argvOff: 0;
	local Int is tlsOff: 0;
	local Int is arcPruneOff: 0;
	local Int is activeThreadsOff: 0;
	local Int is threadSeqOff: 0;
	local Int is inFlightTasksOff: 0;
	local Int is tlsKeyOff: 0;
	local Int is osLastErrnoOff: 0;
	local Int is osLastErrorCstrOff: 0;
	local Boolean is isDynamicMode: false;
	local Map of Int is gotOffs: Map();
	local Int is classRegOff: 0;
	local Int is classRegCountOff: 0;
	local Int is heldRegOff: 0;
	local Int is visitRegOff: 0;
	local Int is visitRegCountOff: 0;
	local Int is atomicLevelsOff: 0;
	local Int is atomicLockOff: 0;
	local Int is arcVisitEdgeOff: 0;
	local Int is heapPtrOff: 0;
	local Int is heapEndOff: 0;
	local Int is nlOff: 0;
	local Int is osOff: 0;
	local Int is emptyStrOff: 0;
	local Int is typeStrOff: 0;
	local Int is trueStrOff: 0;
	local Int is falseStrOff: 0;
	local Int is nanStrOff: 0;
	local Int is infStrOff: 0;
	local Int is negInfStrOff: 0;
	local Int is cpuFeaturesOff: 0;
	local Int is detectCpuCallPatch: 0;
	local Int is cpuCeilingMask: 16383;
	local X64Features is activeFeatures: ();
	local Int is threadEnterOff: 0;
	local Int is threadLeaveOff: 0;
	local Int is threadNextSeqOff: 0;
	local Int is cloneSpawnOff: 0;
	local Int is cloneJoinOff: 0;

	local Function is emitRelocImm(X64Encoder is enc, Int is dst, Int is kind, Int is off){
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: dst), kind: kind, offset: off));
	}

	local Function is emitRodataImm(X64Encoder is enc, Int is dst, Int is rodataOffset){
		emitRelocImm(enc: enc, dst: dst, kind: AddrReloc:RODATA, off: rodataOffset);
	}

	local Function is emitDataImm(X64Encoder is enc, Int is dst, Int is dataOffset){
		emitRelocImm(enc: enc, dst: dst, kind: AddrReloc:DATA, off: dataOffset);
	}

	local Function is emitCodeImm(X64Encoder is enc, Int is dst, Int is codeOffset){
		emitRelocImm(enc: enc, dst: dst, kind: AddrReloc:CODE, off: codeOffset);
	}

	local Function is emitExtCall(X64Encoder is enc, String is name){
		extCalls:add(item: SymReloc(patchPos: enc:callRel32Placeholder(), name: name));
	}

	local Function is emitExtAddr(X64Encoder is enc, Int is dst, String is name){
		extAddrs:add(item: SymReloc(patchPos: enc:movRI64Placeholder(dst: dst), name: name));
	}

	## Emits `mmap(0, rsi, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)`.
	local Function is emitMmapAnon(X64Encoder is enc){
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDX, imm: 3);
		enc:movRI64(dst: X64Encoder:R10, imm: 0x22);
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 9);
		enc:syscall();
	}

	local Function is emitGotCall(X64Encoder is enc, String is symName){
		local Int is gOff: gotOffs:get(key: symName, default: 0);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: gOff);
		enc:loadMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 0);
		enc:callR(reg: X64Encoder:R11);
	}

	local Function of Boolean is hasAnyPrefix(Map of Boolean is used, String is prefix){
		if { used:length() == 0 } then { return true; }
		local Array of String is ks: used:keys();
		times ks:length() { (Int is i)
			if { ks:get(index: i, default: ''):startsWith(prefix: prefix) } then { return true; }
		}
		return false;
	}

	local Function of Boolean is needsFloatMath(Map of Boolean is used){
		if { used:length() == 0 } then { return true; }
		local [String] is syms: [
			'__spec_mem_load_f64', '__spec_mem_store_f64', '__spec_mem_float_to_bits', '__spec_mem_bits_to_float',
			'fabs', 'sqrt', 'fmin', 'fmax', 'floor', 'ceil', 'round', 'fmod'
		];
		times syms:length() { (Int is i)
			if { used:has(key: syms:get(index: i)) } then { return true; }
		}
		return false;
	}

	## Emits all Linux x86-64 runtime stubs in a single pass, gating optional groups on [usedSyms] when non-empty.
	Function is emitAll(
		X64Encoder is enc,
		Map of Int is dataOffs,
		Map of Int is rodataOffs,
		X64Features is features,
		Map of Int is gotOffsets: Map(),
		Boolean is isDynamic: false,
		Map of Boolean is usedSyms: Map()
	){
		runtimeOffsets: Map();
		addrRelocs: Array();
		extCalls: Array();
		extAddrs: Array();
		isDynamicMode: isDynamic;
		gotOffs: gotOffsets;
		argcOff: dataOffs:get(key: '__argc__', default: 0);
		argvOff: dataOffs:get(key: '__argv__', default: 0);
		tlsOff: dataOffs:get(key: '__main_tls__', default: 0);
		arcPruneOff: dataOffs:get(key: '__arc_prune_state__', default: 0);
		activeThreadsOff: dataOffs:get(key: '__active_threads__', default: 0);
		threadSeqOff: dataOffs:get(key: '__thread_seq__', default: 0);
		inFlightTasksOff: dataOffs:get(key: '__in_flight_tasks__', default: 0);
		tlsKeyOff: dataOffs:get(key: '__tls_key__', default: 0);
		osLastErrnoOff: dataOffs:get(key: '__os_last_errno__', default: 0);
		osLastErrorCstrOff: dataOffs:get(key: '__os_last_error_cstr__', default: 0);
		classRegOff: dataOffs:get(key: '__class_reg__', default: 0);
		classRegCountOff: dataOffs:get(key: '__class_reg_count__', default: 0);
		heldRegOff: dataOffs:get(key: '__held_reg__', default: 0);
		visitRegOff: dataOffs:get(key: '__visit_reg__', default: 0);
		visitRegCountOff: dataOffs:get(key: '__visit_reg_count__', default: 0);
		atomicLevelsOff: dataOffs:get(key: '__atomic_levels__', default: 0);
		atomicLockOff: dataOffs:get(key: '__atomic_lock__', default: 0);
		cpuFeaturesOff: dataOffs:get(key: '__cpu_features__', default: 0);
		cpuCeilingMask: features:runtimeCeilingMask;
		activeFeatures: features;
		heapPtrOff: dataOffs:get(key: '__heap_ptr__', default: 0);
		heapEndOff: dataOffs:get(key: '__heap_end__', default: 0);
		nlOff: rodataOffs:get(key: '__nl__', default: 0);
		osOff: rodataOffs:get(key: '__os__', default: 0);
		emptyStrOff: rodataOffs:get(key: '__empty_hdr__', default: 0);
		typeStrOff: rodataOffs:get(key: '__type_hdr__', default: 0);
		trueStrOff: rodataOffs:get(key: '__true_hdr__', default: 0);
		falseStrOff: rodataOffs:get(key: '__false_hdr__', default: 0);
		nanStrOff: rodataOffs:get(key: '__nan_hdr__', default: 0);
		infStrOff: rodataOffs:get(key: '__inf_hdr__', default: 0);
		negInfStrOff: rodataOffs:get(key: '__neginf_hdr__', default: 0);

		emitStart(enc: enc);
		emitEntryAndOs(enc: enc);
		emitRegistryAccessors(enc: enc);
		emitMemOps(enc: enc);
		emitMemTypedAccess(enc: enc);
		emitPtrOrHelpers(enc: enc);
		emitVmAndSlab(enc: enc);
		emitAtomicsAndTls(enc: enc);
		emitFutexAndThreadCounters(enc: enc);
		emitCloneSpawn(enc: enc);
		emitCloneJoinAndHooks(enc: enc);
		emitClosureArityAndRandom(enc: enc);
		emitAsyncAndVisitors(enc: enc);
		if { isDynamic || usedSyms:length() == 0 || hasAnyPrefix(used: usedSyms, prefix: 'spec_rt_dynlib_') || hasAnyPrefix(used: usedSyms, prefix: 'spec_rt_os_last_') } then {
			emitDynLibAndOsError(enc: enc);
		}
		if { usedSyms:length() == 0 || usedSyms:has(key: 'gmtime_r') || usedSyms:has(key: 'localtime_r') } then {
			emitCivilTime(enc: enc);
		}
		emitBumpAlloc(enc: enc);
		emitFallbackWrappers(enc: enc);
		emitSpecBufHelpers(enc: enc);
		emitStringOps(enc: enc);
		emitStringTypeAndBool(enc: enc);
		emitClosures(enc: enc);
		emitBoxes(enc: enc);
		emitVtableDispatch(enc: enc);
		emitSubclassCheck(enc: enc);
		emitFmtI64(enc: enc);

		local LinuxFloatStubs is flt: ();
		flt:emitCpuFeatureProbe(enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs, cpuFeaturesOff: cpuFeaturesOff);
		enc:patchRel32(patchPos: detectCpuCallPatch, targetPos: flt:detectCpuOff);
		if { needsFloatMath(used: usedSyms) } then {
			flt:emitFloatMemAndMath(enc: enc, runtimeOffsets: runtimeOffsets);
		}
		if { usedSyms:length() == 0 || usedSyms:has(key: 'spec_to_string_float') } then {
			flt:emitFloatToString(
				enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs,
				bufAllocOff: bufAllocOff, nanStrOff: nanStrOff, infStrOff: infStrOff, negInfStrOff: negInfStrOff
			);
		}

		if { hasAnyPrefix(used: usedSyms, prefix: 'spec_simd_') } then {
			local LinuxSimdStubs is simd: ();
			simd:emitAll(
				enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs,
				features: features, cpuFeaturesOff: cpuFeaturesOff
			);
			local LinuxSpanStubs is spans: ();
			spans:emitAll(
				enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs,
				features: features, cpuFeaturesOff: cpuFeaturesOff
			);
		}
	}

	## Patches all absolute `.rodata`/`.data`/`.text` immediates recorded during [emitAll].
	Function is patchRelocations(X64Encoder is enc, Int is textVaddr, Int is rodataVaddr, Int is dataVaddr){
		times addrRelocs:length() { (Int is i)
			local AddrReloc is r: addrRelocs:get(index: i);
			local Int is base: if({ r:kind == AddrReloc:RODATA }, { rodataVaddr }, { if({ r:kind == AddrReloc:DATA }, { dataVaddr }, { textVaddr }) });
			enc:code:patchU64(offset: r:patchPos, v: base + r:offset);
		}
	}

	local Function is emitWriteLineStub(X64Encoder is enc, String is name, Int is fd){
		runtimeOffsets:set(key: name, value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is pZero: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is lLe: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDI, imm: fd);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:patchRel32(patchPos: pZero, targetPos: enc:pos());
		enc:patchRel32(patchPos: lLe, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RDI, imm: fd);
		emitRodataImm(enc: enc, dst: X64Encoder:RSI, rodataOffset: nlOff);
		enc:movRI64(dst: X64Encoder:RDX, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:ret();
	}

	local Function is emitStart(X64Encoder is enc){
		if { isDynamicMode } then {
			# Dynamic ELF64 entry: route through glibc __libc_start_main(spec_dyn_main, argc, argv, 0, 0, rtld_fini, stack_end)
			local Int is dynMainOff: enc:pos();
			enc:prologue(frameSize: 0);
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argcOff);
			enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RDI);
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argvOff);
			enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RSI);
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: tlsOff);
			enc:storeMem(base: X64Encoder:R10, disp: 96, src: X64Encoder:RDI);
			enc:storeMem(base: X64Encoder:R10, disp: 104, src: X64Encoder:RSI);
			enc:storeMem(base: X64Encoder:R10, disp: 264, src: X64Encoder:R10);
			emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: tlsKeyOff);
			enc:xorRR(dst: X64Encoder:RSI, src: X64Encoder:RSI);
			emitGotCall(enc: enc, symName: 'pthread_key_create');
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: tlsKeyOff);
			enc:loadU32(dst: X64Encoder:RDI, base: X64Encoder:R10);
			emitDataImm(enc: enc, dst: X64Encoder:RSI, dataOffset: tlsOff);
			emitGotCall(enc: enc, symName: 'pthread_setspecific');
			enc:movRI64(dst: X64Encoder:RDI, imm: cpuCeilingMask);
			detectCpuCallPatch: enc:callRel32Placeholder();
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argcOff);
			enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:R10, disp: 0);
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argvOff);
			enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:R10, disp: 0);
			mainCallPatch: enc:callRel32Placeholder();
			enc:epilogue();

			startOffset: enc:pos();
			enc:xorRR(dst: X64Encoder:RBP, src: X64Encoder:RBP);
			enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDX);
			enc:pop(reg: X64Encoder:RSI);
			enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RSP);
			enc:movRI64(dst: X64Encoder:RAX, imm: -16);
			enc:andRR(dst: X64Encoder:RSP, src: X64Encoder:RAX);
			enc:push(reg: X64Encoder:RAX);
			enc:push(reg: X64Encoder:RSP);
			enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
			enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
			emitCodeImm(enc: enc, dst: X64Encoder:RDI, codeOffset: dynMainOff);
			emitGotCall(enc: enc, symName: '__libc_start_main');
			enc:movRI64(dst: X64Encoder:RDI, imm: 1);
			enc:movRI64(dst: X64Encoder:RAX, imm: 231);
			enc:syscall();
		} else {
			startOffset: enc:pos();
			enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RSP, disp: 0);
			enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RSP);
			enc:movRI64(dst: X64Encoder:RAX, imm: 8);
			enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argcOff);
			enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RDI);
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argvOff);
			enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RSI);
			emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: tlsOff);
			enc:storeMem(base: X64Encoder:R10, disp: 96, src: X64Encoder:RDI);
			enc:storeMem(base: X64Encoder:R10, disp: 104, src: X64Encoder:RSI);
			enc:storeMem(base: X64Encoder:R10, disp: 264, src: X64Encoder:R10);
			# Static ELF64: specnative owns fs:0 via arch_prctl(ARCH_SET_FS = 0x1002, &__main_tls__)
			enc:movRI64(dst: X64Encoder:RDI, imm: 0x1002);
			enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:R10);
			enc:movRI64(dst: X64Encoder:RAX, imm: 158);
			enc:syscall();
			enc:movRI64(dst: X64Encoder:RDI, imm: cpuCeilingMask);
			detectCpuCallPatch: enc:callRel32Placeholder();
			enc:fsLoadMem(dst: X64Encoder:RDI, disp: 96);
			enc:fsLoadMem(dst: X64Encoder:RSI, disp: 104);
			mainCallPatch: enc:callRel32Placeholder();
			enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
			enc:movRI64(dst: X64Encoder:RAX, imm: 231);
			enc:syscall();
		}
	}

	local Function is emitEntryAndOs(X64Encoder is enc){
		emitWriteLineStub(enc: enc, name: 'spec_rt_line', fd: 1);
		emitWriteLineStub(enc: enc, name: 'spec_rt_error_line', fd: 2);

		runtimeOffsets:set(key: 'spec_rt_argc', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argcOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		runtimeOffsets:set(key: 'spec_rt_argv', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is negOk: enc:jgeRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: negOk, targetPos: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argcOff);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 0);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RCX);
		local Int is ltOk: enc:jbRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: ltOk, targetPos: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argvOff);
		enc:loadMem(dst: X64Encoder:R10, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 3);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RDI);
		enc:shiftCl(dst: X64Encoder:RDX, subOp: 4);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RDX);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		runtimeOffsets:set(key: 'spec_rt_os_name', value: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: osOff);
		enc:ret();

		runtimeOffsets:set(key: 'spec_rt_syscall5', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDX);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:R9);
		enc:syscall();
		enc:ret();

		runtimeOffsets:set(key: 'clock_gettime', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 228);
		enc:syscall();
		enc:ret();

		runtimeOffsets:set(key: 'nanosleep', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 35);
		enc:syscall();
		enc:ret();

		noopOff: enc:pos();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
		runtimeOffsets:set(key: 'spec_pool_frame', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_release_to', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_release_to_transfer', value: noopOff);
		runtimeOffsets:set(key: 'spec_claim_pool', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_claim_pool_addr', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_capture_backtrace', value: noopOff);
	}

	local Function is emitRegistryAccessors(X64Encoder is enc){
		runtimeOffsets:set(key: '__spec_mem_class_reg_addr', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:RAX, dataOffset: classRegOff);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_class_reg_count', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: classRegCountOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_held_reg_addr', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:RAX, dataOffset: heldRegOff);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_visit_reg_addr', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:RAX, dataOffset: visitRegOff);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_visit_reg_count', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: visitRegCountOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		# spec_rt_cpu_has_simd() -> 1 (SSE2 is mandatory on x86-64)
		runtimeOffsets:set(key: 'spec_rt_cpu_has_simd', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:ret();

		# spec_rt_cpu_has_avx2() -> 1 if AVX2 bit is set in __cpu_features__, else 0
		runtimeOffsets:set(key: 'spec_rt_cpu_has_avx2', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: cpuFeaturesOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:RCX, imm: X64Features:AVX2);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		enc:setccRax(cc: 0x95);
		enc:ret();

		# spec_buf_to_cstring(rdi=SpecBuf*) -> data ptr if non-null and len > 0, else ""
		runtimeOffsets:set(key: 'spec_buf_to_cstring', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is btcEmpty0: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:RDI, disp: 8);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is btcEmpty1: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:ret();
		enc:patchRel32(patchPos: btcEmpty0, targetPos: enc:pos());
		enc:patchRel32(patchPos: btcEmpty1, targetPos: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:R10, rodataOffset: emptyStrOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		# spec_panic(rdi=cstr) -> write C-string + '\n' to stderr, exit_group(1)
		runtimeOffsets:set(key: 'spec_panic', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is spNull: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		emitExtCall(enc: enc, name: '__spec_mem_cstr_len');
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);
		enc:movRI64(dst: X64Encoder:RDI, imm: 2);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:movRI64(dst: X64Encoder:RDI, imm: 2);
		emitRodataImm(enc: enc, dst: X64Encoder:RSI, rodataOffset: nlOff);
		enc:movRI64(dst: X64Encoder:RDX, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:patchRel32(patchPos: spNull, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RDI, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 231);
		enc:syscall();
		enc:epilogue();

		# __spec_dynlib_check_fn(rdi=fn) / __spec_dynlib_check_fn_i64(rdi=fnAddr): panic if null
		runtimeOffsets:set(key: '__spec_dynlib_check_fn', value: enc:pos());
		runtimeOffsets:set(key: '__spec_dynlib_check_fn_i64', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is dlChkOk: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RDI, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 231);
		enc:syscall();
		enc:patchRel32(patchPos: dlChkOk, targetPos: enc:pos());
		enc:ret();

		emitGuardedLogHelper(enc: enc, symName: 'spec_math_log', libmSym: 'log');
		emitGuardedLogHelper(enc: enc, symName: 'spec_math_log2', libmSym: 'log2');
		emitGuardedLogHelper(enc: enc, symName: 'spec_math_log10', libmSym: 'log10');
	}

	local Function is emitGuardedLogHelper(X64Encoder is enc, String is symName, String is libmSym){
		if { !gotOffs:has(key: libmSym) } then { return; }
		runtimeOffsets:set(key: symName, value: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:movqXmmR(xmm: X64Encoder:XMM1, gp: X64Encoder:RAX);
		enc:ucomisd(lhsXmm: X64Encoder:XMM0, rhsXmm: X64Encoder:XMM1);
		local Int is lgNan: enc:jpRel32Placeholder();
		local Int is lgLe: enc:jbeRel32Placeholder();
		local Int is gOff: gotOffs:get(key: libmSym, default: 0);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: gOff);
		enc:loadMem(dst: X64Encoder:R11, base: X64Encoder:R10, disp: 0);
		enc:jmpR(reg: X64Encoder:R11);
		enc:patchRel32(patchPos: lgNan, targetPos: enc:pos());
		enc:patchRel32(patchPos: lgLe, targetPos: enc:pos());
		enc:movqXmmR(xmm: X64Encoder:XMM0, gp: X64Encoder:RAX);
		enc:ret();
	}

	local Function is emitMemOps(X64Encoder is enc){
		runtimeOffsets:set(key: '__spec_mem_cstr_len', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is clNull: enc:jneRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: clNull, targetPos: enc:pos());
		local Int is clLoop: enc:pos();
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:loadU8(dst: X64Encoder:RCX, base: X64Encoder:R10);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is clDone: enc:jeRel32Placeholder();
		enc:incR(reg: X64Encoder:RAX);
		local Int is clBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: clBack, targetPos: clLoop);
		enc:patchRel32(patchPos: clDone, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_panic(rdi=SpecBuf*) -> write message + '\n' to stderr, exit_group(1)
		runtimeOffsets:set(key: '__spec_mem_panic', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is pnNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RDI, disp: 0);
		enc:loadMem(dst: X64Encoder:RDX, base: X64Encoder:RDI, disp: 8);
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is pnNoData: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is pnNoLen: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RDI, imm: 2);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:movRI64(dst: X64Encoder:RDI, imm: 2);
		emitRodataImm(enc: enc, dst: X64Encoder:RSI, rodataOffset: nlOff);
		enc:movRI64(dst: X64Encoder:RDX, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:patchRel32(patchPos: pnNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: pnNoData, targetPos: enc:pos());
		enc:patchRel32(patchPos: pnNoLen, targetPos: enc:pos());
		runtimeOffsets:set(key: 'spec_panic_cast', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RDI, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 231);
		enc:syscall();

		# __spec_check_byte(rdi=v) -> range-check unsigned 0..255, return v in rax
		runtimeOffsets:set(key: '__spec_check_byte', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 255);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RCX);
		local Int is cbOob: enc:jaRel32Placeholder();
		enc:patchRel32(patchPos: cbOob, targetPos: runtimeOffsets:get(key: 'spec_panic_cast', default: 0));
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_copy', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is cpD: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is cpS: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is cpZ: enc:jleRel32Placeholder();
		LinuxSimdStubs():emitAvx2MemCopyPrefix(enc: enc, addrRelocs: addrRelocs, features: activeFeatures, cpuFeaturesOff: cpuFeaturesOff);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repMovsb();
		enc:patchRel32(patchPos: cpD, targetPos: enc:pos());
		enc:patchRel32(patchPos: cpS, targetPos: enc:pos());
		enc:patchRel32(patchPos: cpZ, targetPos: enc:pos());
		enc:ret();

		runtimeOffsets:set(key: 'memcpy', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repMovsb();
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_set', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is msNull: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is msZero: enc:jleRel32Placeholder();
		LinuxSimdStubs():emitAvx2MemSetPrefix(enc: enc, addrRelocs: addrRelocs, features: activeFeatures, cpuFeaturesOff: cpuFeaturesOff);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repStosb();
		enc:patchRel32(patchPos: msNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: msZero, targetPos: enc:pos());
		enc:ret();
	}

	local Function is emitMemTypedAccess(X64Encoder is enc){
		# __spec_mem_move(rdi=dst, rsi=src, rdx=bytes) -> overlap-safe byte move
		runtimeOffsets:set(key: '__spec_mem_move', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is mvD0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is mvD1: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is mvD2: enc:jleRel32Placeholder();
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RSI);
		local Int is mvFwd: enc:jbeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		local Int is mvBk: enc:pos();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RAX);
		local Int is mvEnd: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RSI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:R9);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:R9, src: X64Encoder:RAX);
		local Int is mvBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: mvBack, targetPos: mvBk);
		enc:patchRel32(patchPos: mvEnd, targetPos: enc:pos());
		enc:ret();
		enc:patchRel32(patchPos: mvFwd, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repMovsb();
		enc:patchRel32(patchPos: mvD0, targetPos: enc:pos());
		enc:patchRel32(patchPos: mvD1, targetPos: enc:pos());
		enc:patchRel32(patchPos: mvD2, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_cmp(rdi=a, rsi=b, rdx=bytes) -> rax
		runtimeOffsets:set(key: '__spec_mem_cmp', value: enc:pos());
		runtimeOffsets:set(key: 'memcmp', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		local Int is cmpLoop: enc:pos();
		enc:cmpRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RDX);
		local Int is cmpEq: enc:jgeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RSI);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:loadU8(dst: X64Encoder:R9, base: X64Encoder:R8);
		enc:subRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		local Int is cmpDiff: enc:jneRel32Placeholder();
		enc:incR(reg: X64Encoder:RCX);
		local Int is cmpBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: cmpBack, targetPos: cmpLoop);
		enc:patchRel32(patchPos: cmpEq, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: cmpDiff, targetPos: enc:pos());
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_load_i64', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_load_ptr', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_store_i64', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_store_ptr', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RDX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_load_byte', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_store_byte', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:storeU8(base: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_load_u32', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_load_i32', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_load_s32', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:loadS32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_store_i32', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_obj_to_addr', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_addr_to_obj', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_check_ptr', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_check_ptr_nz', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();
	}

	local Function is emitPtrOrHelpers(X64Encoder is enc){
		runtimeOffsets:set(key: '__spec_mem_addr_to_obj_or', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is aoOk: enc:jneRel32Placeholder();
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:patchRel32(patchPos: aoOk, targetPos: enc:pos());
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_load_ptr_or', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is lpoDef0: enc:jeRel32Placeholder();
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is lpoDef1: enc:jeRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: lpoDef0, targetPos: enc:pos());
		enc:patchRel32(patchPos: lpoDef1, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX);
		enc:ret();
	}

	local Function is emitVmAndSlab(X64Encoder is enc){
		runtimeOffsets:set(key: '__spec_mem_vm_alloc', value: enc:pos());
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		emitMmapAnon(enc: enc);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_vm_free', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is vfNull: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is vfZero: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 11);
		enc:syscall();
		enc:patchRel32(patchPos: vfNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: vfZero, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_vm_realloc', value: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 25);
		enc:syscall();
		enc:ret();

		# __spec_mem_slab_alloc() -> 64 KiB aligned anonymous mapping, trimming unaligned head/tail pages.
		runtimeOffsets:set(key: '__spec_mem_slab_alloc', value: enc:pos());
		enc:prologue(frameSize: 32);
		enc:movRI64(dst: X64Encoder:RSI, imm: 131072);
		emitMmapAnon(enc: enc);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is slOk: enc:jgeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();
		enc:patchRel32(patchPos: slOk, targetPos: enc:pos());
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 65535);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -65536);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -16, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		enc:subRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is slNoHead: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 11);
		enc:syscall();
		enc:patchRel32(patchPos: slNoHead, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RDI, disp: -16);
		enc:movRI64(dst: X64Encoder:RCX, imm: 65536);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 131072);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:subRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is slNoTail: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 11);
		enc:syscall();
		enc:patchRel32(patchPos: slNoTail, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:epilogue();

		runtimeOffsets:set(key: '__spec_mem_slab_free', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is sfNull: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RSI, imm: 65536);
		enc:movRI64(dst: X64Encoder:RAX, imm: 11);
		enc:syscall();
		enc:patchRel32(patchPos: sfNull, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}

	local Function is emitTlsSlotOffset(X64Encoder is enc){
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RAX, imm: 31);
		enc:andRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
	}

	local Function is emitTlsAccessStubs(X64Encoder is enc){
		if { !isDynamicMode } then {
			# Static mode: per-thread TLS directly via fs:[((slot & 31) << 3)]
			runtimeOffsets:set(key: '__spec_mem_tls_set_i64', value: enc:pos());
			emitTlsSlotOffset(enc: enc);
			enc:fsStoreMemReg(idxReg: X64Encoder:RCX, src: X64Encoder:RSI);
			enc:ret();

			runtimeOffsets:set(key: '__spec_mem_tls_get_i64', value: enc:pos());
			emitTlsSlotOffset(enc: enc);
			enc:fsLoadMemReg(dst: X64Encoder:RAX, idxReg: X64Encoder:RCX);
			enc:ret();

			runtimeOffsets:set(key: '__errno_location', value: enc:pos());
			enc:fsLoadMem(dst: X64Encoder:RAX, disp: 264);
			enc:movRI64(dst: X64Encoder:RCX, imm: 256);
			enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
			enc:ret();
			return;
		}
		# Dynamic mode: per-thread TLS via glibc pthread_key_t (preserves glibc fs:0 TCB)
		local Int is getBlkOff: enc:pos();
		enc:prologue(frameSize: 16);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: tlsKeyOff);
		enc:loadU32(dst: X64Encoder:RDI, base: X64Encoder:R10);
		emitGotCall(enc: enc, symName: 'pthread_getspecific');
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is blkOk: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RSI, imm: 4096);
		emitMmapAnon(enc: enc);
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argcOff);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 0);
		enc:storeMem(base: X64Encoder:RAX, disp: 96, src: X64Encoder:RCX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argvOff);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 0);
		enc:storeMem(base: X64Encoder:RAX, disp: 104, src: X64Encoder:RCX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: tlsKeyOff);
		enc:loadU32(dst: X64Encoder:RDI, base: X64Encoder:R10);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		emitGotCall(enc: enc, symName: 'pthread_setspecific');
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:patchRel32(patchPos: blkOk, targetPos: enc:pos());
		enc:epilogue();

		runtimeOffsets:set(key: '__spec_mem_tls_set_i64', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		local Int is tsCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: tsCall, targetPos: getBlkOff);
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		emitTlsSlotOffset(enc: enc);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -16);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RSI);
		enc:epilogue();

		runtimeOffsets:set(key: '__spec_mem_tls_get_i64', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		local Int is tgCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: tgCall, targetPos: getBlkOff);
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		emitTlsSlotOffset(enc: enc);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:epilogue();

		runtimeOffsets:set(key: '__errno_location', value: enc:pos());
		enc:prologue(frameSize: 0);
		emitGotCall(enc: enc, symName: '__errno_location');
		enc:epilogue();
	}

	local Function is emitAtomicsAndTls(X64Encoder is enc){
		emitTlsAccessStubs(enc: enc);

		runtimeOffsets:set(key: '__spec_mem_arc_prune_state_addr', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:RAX, dataOffset: arcPruneOff);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_load_i64', value: enc:pos());
		runtimeOffsets:set(key: '__spec_atomic_cell_load', value: enc:pos());
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_store_i64', value: enc:pos());
		runtimeOffsets:set(key: '__spec_atomic_cell_store', value: enc:pos());
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RSI);
		enc:mfence();
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_cas_i64', value: enc:pos());
		runtimeOffsets:set(key: '__spec_atomic_cell_cas', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:lockCmpxchg64(base: X64Encoder:RDI, desiredReg: X64Encoder:RDX);
		enc:setccRax(cc: 0x94);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_add_i64', value: enc:pos());
		runtimeOffsets:set(key: '__spec_atomic_cell_add', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_atomic_cell_sub', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:negR(dst: X64Encoder:RAX);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_load_i32', value: enc:pos());
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_store_i32', value: enc:pos());
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:mfence();
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_add_i32', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:lockXadd32(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_atomic_sub_i32', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:negR(dst: X64Encoder:RAX);
		enc:lockXadd32(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		runtimeOffsets:set(key: '__spec_atomic_cell_new', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDI, imm: 8);
		emitExtCall(enc: enc, name: '__spec_mem_alloc');
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:epilogue();

		emitAtomicSlotOps(enc: enc);

		runtimeOffsets:set(key: 'spec_rt_mark_immortal', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is miNull: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: -12);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:lockOr32Imm8(base: X64Encoder:RDI, imm8: 1);
		enc:patchRel32(patchPos: miNull, targetPos: enc:pos());
		enc:ret();
	}

	local Function is emitFutexAndThreadCounters(X64Encoder is enc){
		# spec_rt_wait_word(rdi=addr, rsi=expected, rdx=timeout_ms) -> SYS_futex(FUTEX_WAIT_PRIVATE)
		runtimeOffsets:set(key: 'spec_rt_wait_word', value: enc:pos());
		enc:prologue(frameSize: 32);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:xorRR(dst: X64Encoder:R10, src: X64Encoder:R10);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RCX);
		local Int is wwInf: enc:jlRel32Placeholder();
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1000);
		enc:idivR(src: X64Encoder:RCX);
		enc:storeRbp(disp: -32, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1000000);
		enc:imulRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		enc:leaRbp(dst: X64Encoder:R10, disp: -32);
		enc:patchRel32(patchPos: wwInf, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:movRI64(dst: X64Encoder:RSI, imm: 128);
		enc:loadRbp(dst: X64Encoder:RDX, disp: -16);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 202);
		enc:syscall();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();

		# spec_rt_wake_word(rdi=addr) -> SYS_futex(FUTEX_WAKE_PRIVATE, INT_MAX)
		runtimeOffsets:set(key: 'spec_rt_wake_word', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RSI, imm: 129);
		enc:movRI64(dst: X64Encoder:RDX, imm: 2147483647);
		enc:xorRR(dst: X64Encoder:R10, src: X64Encoder:R10);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 202);
		enc:syscall();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# __spec_mem_is_multithreaded() -> load(__active_threads__) > 0
		runtimeOffsets:set(key: '__spec_mem_is_multithreaded', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: activeThreadsOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		enc:setccRax(cc: 0x9F);
		enc:ret();

		# Thread lifecycle hooks: enter (+1), leave (-1), next_seq (+1, returns 1..N)
		threadEnterOff: enc:pos();
		emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: activeThreadsOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		threadLeaveOff: enc:pos();
		emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: activeThreadsOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: -1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		threadNextSeqOff: enc:pos();
		emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: threadSeqOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:incR(reg: X64Encoder:RAX);
		enc:ret();
	}

	local Function is emitCloneSpawn(X64Encoder is enc){
		# spec_rt_clone_spawn(rdi=entryFn, rsi=arg, rdx=stackBytes) -> rax=handle (mmap base) or 0
		# Layout of mmap(mapSize):
		#   [0..319]   child TLS block ([96]=argc, [104]=argv, [256]=errno, [264]=selfPtr)
		#   [320..323] ctid (u32 futex word cleared & woken by kernel via CLONE_CHILD_CLEARTID)
		#   [328..335] mapSize (for munmap in clone_join)
		#   [4096..mapSize] child stack
		cloneSpawnOff: enc:pos();
		enc:prologue(frameSize: 48);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 65536);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RCX);
		local Int is csMinOk: enc:jgeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: csMinOk, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 4095);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -4096);
		enc:andRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 4096);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:storeRbp(disp: -24, src: X64Encoder:RSI);
		emitMmapAnon(enc: enc);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is csMmapOk: enc:jgeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();
		enc:patchRel32(patchPos: csMmapOk, targetPos: enc:pos());
		enc:storeRbp(disp: -32, src: X64Encoder:RAX);
		# Initialize child TLS block (argc, argv, selfPtr, mapSize)
		enc:storeMem(base: X64Encoder:RAX, disp: 264, src: X64Encoder:RAX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argcOff);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 0);
		enc:storeMem(base: X64Encoder:RAX, disp: 96, src: X64Encoder:RCX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: argvOff);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 0);
		enc:storeMem(base: X64Encoder:RAX, disp: 104, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -24);
		enc:storeMem(base: X64Encoder:RAX, disp: 328, src: X64Encoder:RCX);
		# Stage entryFn and arg at childSp = (handle + mapSize) - 16 (16-byte aligned)
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -16);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:storeMem(base: X64Encoder:R11, disp: 0, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -16);
		enc:storeMem(base: X64Encoder:R11, disp: 8, src: X64Encoder:RCX);
		# SYS_clone(flags=0x003D0F00, childSp, ptid=handle+320, ctid=handle+320, newtls=handle)
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 320);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:RDX);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:R11);
		enc:movRI64(dst: X64Encoder:RDI, imm: 0x003D0F00);
		enc:movRI64(dst: X64Encoder:RAX, imm: 56);
		enc:syscall();
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is csParent: enc:jneRel32Placeholder();
		# Child thread execution path (RAX == 0, RSP == childSp)
		enc:xorRR(dst: X64Encoder:RBP, src: X64Encoder:RBP);
		enc:loadMem(dst: X64Encoder:R11, base: X64Encoder:RSP, disp: 0);
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RSP, disp: 8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RSP, src: X64Encoder:RCX);
		enc:callR(reg: X64Encoder:R11);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RAX, imm: 60);
		enc:syscall();
		# Parent path (RAX > 0 = child TID, RAX < 0 = -errno)
		enc:patchRel32(patchPos: csParent, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is csOk: enc:jgRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RDI, disp: -32);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -24);
		enc:movRI64(dst: X64Encoder:RAX, imm: 11);
		enc:syscall();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();
		enc:patchRel32(patchPos: csOk, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RAX, disp: -32);
		enc:epilogue();
	}

	local Function is emitCloneJoinAndHooks(X64Encoder is enc){
		# spec_rt_clone_join(rdi=handle) -> wait for kernel CLONE_CHILD_CLEARTID (FUTEX_WAIT=0), then munmap
		cloneJoinOff: enc:pos();
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is cjNull: enc:jeRel32Placeholder();
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		local Int is cjLoop: enc:pos();
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 320);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:loadU32(dst: X64Encoder:RDX, base: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
		local Int is cjDone: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RSI, src: X64Encoder:RSI);
		enc:xorRR(dst: X64Encoder:R10, src: X64Encoder:R10);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 202);
		enc:syscall();
		local Int is cjBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: cjBack, targetPos: cjLoop);
		enc:patchRel32(patchPos: cjDone, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RDI, disp: 328);
		enc:movRI64(dst: X64Encoder:RAX, imm: 11);
		enc:syscall();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();
		enc:patchRel32(patchPos: cjNull, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# spec_thread_rt_hooks(rdi=out_addr) -> fills 9 hook pointers (72 bytes)
		runtimeOffsets:set(key: 'spec_thread_rt_hooks', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is thNull: enc:jeRel32Placeholder();
		emitCodeImm(enc: enc, dst: X64Encoder:RAX, codeOffset: noopOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RAX);
		emitExtAddr(enc: enc, dst: X64Encoder:RAX, name: 'Arc_retain');
		enc:storeMem(base: X64Encoder:RDI, disp: 8, src: X64Encoder:RAX);
		emitExtAddr(enc: enc, dst: X64Encoder:RAX, name: 'Arc_release');
		enc:storeMem(base: X64Encoder:RDI, disp: 16, src: X64Encoder:RAX);
		emitExtAddr(enc: enc, dst: X64Encoder:RAX, name: 'spec_pool_thread_cleanup');
		enc:storeMem(base: X64Encoder:RDI, disp: 24, src: X64Encoder:RAX);
		emitCodeImm(enc: enc, dst: X64Encoder:RAX, codeOffset: threadEnterOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 32, src: X64Encoder:RAX);
		emitCodeImm(enc: enc, dst: X64Encoder:RAX, codeOffset: threadLeaveOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 40, src: X64Encoder:RAX);
		emitCodeImm(enc: enc, dst: X64Encoder:RAX, codeOffset: threadNextSeqOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 48, src: X64Encoder:RAX);
		if { isDynamicMode } then {
			# Dynamic mode: leave slots 7-8 as 0 so LinuxThreadAbi uses pthread_create (glibc fs:0)
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
			enc:storeMem(base: X64Encoder:RDI, disp: 56, src: X64Encoder:RAX);
			enc:storeMem(base: X64Encoder:RDI, disp: 64, src: X64Encoder:RAX);
		} else {
			emitCodeImm(enc: enc, dst: X64Encoder:RAX, codeOffset: cloneSpawnOff);
			enc:storeMem(base: X64Encoder:RDI, disp: 56, src: X64Encoder:RAX);
			emitCodeImm(enc: enc, dst: X64Encoder:RAX, codeOffset: cloneJoinOff);
			enc:storeMem(base: X64Encoder:RDI, disp: 64, src: X64Encoder:RAX);
		}
		enc:patchRel32(patchPos: thNull, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}

	local Function is emitClosureArityAndRandom(X64Encoder is enc){
		# spec_rt_check_closure_arity(rdi=SpecClosure*, rsi=passed)
		runtimeOffsets:set(key: 'spec_rt_check_closure_arity', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is caNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 24);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is caFail: enc:jlRel32Placeholder();
		enc:patchRel32(patchPos: caFail, targetPos: runtimeOffsets:get(key: 'spec_panic_cast', default: 0));
		enc:patchRel32(patchPos: caNull, targetPos: enc:pos());
		enc:ret();

		# spec_rt_random_bytes(rdi=dst_addr, rsi=len) -> 0 on success, -1 on error (SYS_getrandom = 318)
		runtimeOffsets:set(key: 'spec_rt_random_bytes', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is rbBad0: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is rbBad1: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RSI);
		local Int is rbLoop: enc:pos();
		enc:testRR(lhs: X64Encoder:R9, rhs: X64Encoder:R9);
		local Int is rbOk: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:R9);
		enc:xorRR(dst: X64Encoder:RDX, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RAX, imm: 318);
		enc:syscall();
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is rbAdv: enc:jgRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: -4);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is rbRetry: enc:jeRel32Placeholder();
		enc:patchRel32(patchPos: rbRetry, targetPos: rbLoop);
		enc:patchRel32(patchPos: rbBad0, targetPos: enc:pos());
		enc:patchRel32(patchPos: rbBad1, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: -1);
		enc:ret();
		enc:patchRel32(patchPos: rbAdv, targetPos: enc:pos());
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		enc:subRR(dst: X64Encoder:R9, src: X64Encoder:RAX);
		local Int is rbBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: rbBack, targetPos: rbLoop);
		enc:patchRel32(patchPos: rbOk, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}

	local Function is emitAsyncAndVisitors(X64Encoder is enc){
		# Futex-backed async task tracking (spec_async_task_started / finished / spec_drain_async_tasks)
		runtimeOffsets:set(key: 'spec_async_task_started', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: activeThreadsOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: inFlightTasksOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		runtimeOffsets:set(key: 'spec_async_task_finished', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: inFlightTasksOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: -1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is afDone: enc:jgRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RSI, imm: 129);
		enc:movRI64(dst: X64Encoder:RDX, imm: 2147483647);
		enc:xorRR(dst: X64Encoder:R10, src: X64Encoder:R10);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 202);
		enc:syscall();
		enc:patchRel32(patchPos: afDone, targetPos: enc:pos());
		enc:ret();

		runtimeOffsets:set(key: 'spec_drain_async_tasks', value: enc:pos());
		local Int is daLoop: enc:pos();
		emitDataImm(enc: enc, dst: X64Encoder:RDI, dataOffset: inFlightTasksOff);
		enc:loadU32(dst: X64Encoder:RDX, base: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
		local Int is daDone: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RSI, imm: 128);
		enc:xorRR(dst: X64Encoder:R10, src: X64Encoder:R10);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 202);
		enc:syscall();
		local Int is daBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: daBack, targetPos: daLoop);
		enc:patchRel32(patchPos: daDone, targetPos: enc:pos());
		enc:ret();

		# __spec_box_visit(rdi=self, rsi=cb) and __spec_closure_visit(rdi=self, rsi=cb)
		runtimeOffsets:set(key: '__spec_box_visit', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bvN0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is bvN1: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 8);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bvN2: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bvN3: enc:jeRel32Placeholder();
		enc:prologue(frameSize: 0);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:callR(reg: X64Encoder:R11);
		enc:epilogue();
		enc:patchRel32(patchPos: bvN0, targetPos: enc:pos());
		enc:patchRel32(patchPos: bvN1, targetPos: enc:pos());
		enc:patchRel32(patchPos: bvN2, targetPos: enc:pos());
		enc:patchRel32(patchPos: bvN3, targetPos: enc:pos());
		enc:ret();

		runtimeOffsets:set(key: '__spec_closure_visit', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is cvN0: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RDX, base: X64Encoder:RDI, disp: 8);
		enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
		local Int is cvN1: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R8, base: X64Encoder:RDI, disp: 16);
		enc:testRR(lhs: X64Encoder:R8, rhs: X64Encoder:R8);
		local Int is cvN2: enc:jeRel32Placeholder();
		enc:prologue(frameSize: 0);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		emitExtAddr(enc: enc, dst: X64Encoder:R11, name: 'Arc_visitByDestroy');
		enc:callR(reg: X64Encoder:R11);
		enc:epilogue();
		enc:patchRel32(patchPos: cvN0, targetPos: enc:pos());
		enc:patchRel32(patchPos: cvN1, targetPos: enc:pos());
		enc:patchRel32(patchPos: cvN2, targetPos: enc:pos());
		enc:ret();
	}

	local Function is emitDynLibAndOsError(X64Encoder is enc){
		runtimeOffsets:set(key: 'spec_rt_os_last_errno', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: osLastErrnoOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		runtimeOffsets:set(key: 'spec_rt_os_last_error_cstr', value: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: osLastErrorCstrOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		if { !isDynamicMode } then {
			runtimeOffsets:set(key: 'spec_rt_dynlib_open', value: noopOff);
			runtimeOffsets:set(key: 'spec_rt_dynlib_sym', value: noopOff);
			runtimeOffsets:set(key: 'spec_rt_dynlib_close', value: noopOff);
			return;
		}
		# spec_rt_dynlib_open(rdi=pathCstr) -> rax=handle (or 0, capturing dlerror)
		runtimeOffsets:set(key: 'spec_rt_dynlib_open', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is doNull: enc:jeRel32Placeholder();
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is doEmpty: enc:jeRel32Placeholder();
		enc:prologue(frameSize: 0);
		enc:movRI64(dst: X64Encoder:RSI, imm: 1); # RTLD_LAZY
		emitGotCall(enc: enc, symName: 'dlopen');
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is doOk: enc:jneRel32Placeholder();
		emitGotCall(enc: enc, symName: 'dlerror');
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: osLastErrorCstrOff);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RAX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: osLastErrnoOff);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RCX);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: doOk, targetPos: enc:pos());
		enc:epilogue();
		enc:patchRel32(patchPos: doNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: doEmpty, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# spec_rt_dynlib_sym(rdi=handle, rsi=nameCstr) -> rax=fnPtr (or 0, capturing dlerror)
		runtimeOffsets:set(key: 'spec_rt_dynlib_sym', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is dsN0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is dsN1: enc:jeRel32Placeholder();
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:RSI);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is dsEmpty: enc:jeRel32Placeholder();
		enc:prologue(frameSize: 0);
		emitGotCall(enc: enc, symName: 'dlsym');
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is dsOk: enc:jneRel32Placeholder();
		emitGotCall(enc: enc, symName: 'dlerror');
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: osLastErrorCstrOff);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RAX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: osLastErrnoOff);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RCX);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: dsOk, targetPos: enc:pos());
		enc:epilogue();
		enc:patchRel32(patchPos: dsN0, targetPos: enc:pos());
		enc:patchRel32(patchPos: dsN1, targetPos: enc:pos());
		enc:patchRel32(patchPos: dsEmpty, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# spec_rt_dynlib_close(rdi=handle)
		runtimeOffsets:set(key: 'spec_rt_dynlib_close', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is dcNull: enc:jeRel32Placeholder();
		enc:prologue(frameSize: 0);
		emitGotCall(enc: enc, symName: 'dlclose');
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();
		enc:patchRel32(patchPos: dcNull, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}

	## Emits pure x86-64 Gregorian calendar `gmtime_r`/`localtime_r(rdi=time_t*, rsi=struct tm*) -> rax=tm*`.
	local Function is emitCivilTime(X64Encoder is enc){
		runtimeOffsets:set(key: 'gmtime_r', value: enc:pos());
		runtimeOffsets:set(key: 'localtime_r', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is ctN0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is ctN1: enc:jeRel32Placeholder();
		enc:prologue(frameSize: 64);
		enc:storeRbp(disp: -8, src: X64Encoder:RSI);
		# days = floor(t / 86400), rem = t - days * 86400
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 86400);
		enc:idivR(src: X64Encoder:RCX);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
		local Int is ctRemOk: enc:jgeRel32Placeholder();
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R8);
		enc:patchRel32(patchPos: ctRemOk, targetPos: enc:pos());
		enc:storeRbp(disp: -16, src: X64Encoder:RAX); # days
		# hh/mm/ss from rem (RDX)
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 3600);
		enc:idivR(src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:movRI64(dst: X64Encoder:R8, imm: 8);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:R8);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RAX); # tm_hour
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 60);
		enc:idivR(src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RDX); # tm_sec
		enc:movRI64(dst: X64Encoder:R8, imm: 4);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:R8);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RAX); # tm_min
		# tm_wday = ((days + 4) % 7 + 7) % 7
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:movRI64(dst: X64Encoder:RCX, imm: 4);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 7);
		enc:idivR(src: X64Encoder:RCX);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:R8);
		local Int is ctWdOk: enc:jgeRel32Placeholder();
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: ctWdOk, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:movRI64(dst: X64Encoder:R8, imm: 24);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:R8);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RDX); # tm_wday
		emitCivilYmd(enc: enc);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:epilogue();
		enc:patchRel32(patchPos: ctN0, targetPos: enc:pos());
		enc:patchRel32(patchPos: ctN1, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}

	local Function is emitCivilYmd(X64Encoder is enc){
		# Civil-from-days (Hinnant): z = days + 719468
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:movRI64(dst: X64Encoder:RCX, imm: 719468);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -24, src: X64Encoder:RAX); # z
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R8);
		local Int is ctZPos: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: -146096);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: ctZPos, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 146097);
		enc:idivR(src: X64Encoder:RCX);
		enc:storeRbp(disp: -32, src: X64Encoder:RAX); # era
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:R9, disp: -24);
		enc:subRR(dst: X64Encoder:R9, src: X64Encoder:RAX); # doe = z - era * 146097
		enc:storeRbp(disp: -40, src: X64Encoder:R9);
		# yoe = (doe - doe/1460 + doe/36524 - doe/146096) / 365
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:R9);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1460);
		enc:idivR(src: X64Encoder:RCX);
		enc:subRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RCX, imm: 36524);
		enc:idivR(src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RCX, imm: 146096);
		enc:idivR(src: X64Encoder:RCX);
		enc:subRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R11);
		enc:movRI64(dst: X64Encoder:RCX, imm: 365);
		enc:idivR(src: X64Encoder:RCX);
		enc:storeRbp(disp: -48, src: X64Encoder:RAX); # yoe
		# doy = doe - (365*yoe + yoe/4 - yoe/100)
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:imulRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 2);
		enc:shiftCl(dst: X64Encoder:R8, subOp: 5);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 100);
		enc:idivR(src: X64Encoder:RCX);
		enc:subRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:R9, disp: -40);
		enc:subRR(dst: X64Encoder:R9, src: X64Encoder:R11); # doy
		enc:storeRbp(disp: -56, src: X64Encoder:R9);
		# mp = (5*doy + 2) / 153
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RCX, imm: 5);
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 2);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 153);
		enc:idivR(src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RAX); # mp
		# d = doy - (153*mp + 2)/5 + 1
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 2);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 5);
		enc:idivR(src: X64Encoder:RCX);
		enc:subRR(dst: X64Encoder:R9, src: X64Encoder:RAX);
		enc:incR(reg: X64Encoder:R9); # mday
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 12);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:R9); # tm_mday
		# y = yoe + era*400; m = mp + (mp < 10 ? 3 : -9); if (m <= 2) y += 1
		enc:loadRbp(dst: X64Encoder:RAX, disp: -32);
		enc:movRI64(dst: X64Encoder:RCX, imm: 400);
		enc:imulRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -48);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 10);
		enc:cmpRR(lhs: X64Encoder:R8, rhs: X64Encoder:RCX);
		local Int is ctMpGe: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 3);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		local Int is ctMDone: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: ctMpGe, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: -9);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:incR(reg: X64Encoder:RAX);
		enc:patchRel32(patchPos: ctMDone, targetPos: enc:pos());
		# Store tm_mon = m - 1 ([16]), tm_year = y - 1900 ([20]), tm_isdst = 0 ([32])
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1900);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 20);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 32);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeU32(base: X64Encoder:R10, src: X64Encoder:RAX);
	}

	## Minimal mmap-backed bump allocator used ONLY for core-only binaries without Heap/Arc.
	local Function is emitBumpAlloc(X64Encoder is enc){
		bumpAllocOff: enc:pos();
		enc:prologue(frameSize: 32);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 7);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -8);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is baNz: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 8);
		enc:patchRel32(patchPos: baNz, targetPos: enc:pos());
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: heapPtrOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		emitDataImm(enc: enc, dst: X64Encoder:R8, dataOffset: heapEndOff);
		enc:loadMem(dst: X64Encoder:R8, base: X64Encoder:R8, disp: 0);
		enc:cmpRR(lhs: X64Encoder:R11, rhs: X64Encoder:R8);
		local Int is baSlow: enc:jaRel32Placeholder();
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:epilogue();
		enc:patchRel32(patchPos: baSlow, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);
		enc:movRI64(dst: X64Encoder:RAX, imm: LinuxRuntimeStubs:MMAP_CHUNK_BYTES);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is baBig: enc:jgeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: baBig, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 4095);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -4096);
		enc:andRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		emitMmapAnon(enc: enc);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is baOk: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RDI, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 231);
		enc:syscall();
		enc:patchRel32(patchPos: baOk, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RSI, disp: -16);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RSI);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: heapEndOff);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: heapPtrOff);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:epilogue();
	}

	local Function is emitFallbackWrappers(X64Encoder is enc){
		local Int is fbMallocOff: enc:pos();
		runtimeOffsets:set(key: 'malloc', value: fbMallocOff);
		runtimeOffsets:set(key: '__spec_mem_alloc', value: fbMallocOff);
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI); # requested payload size
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		local Int is malCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: malCall, targetPos: bumpAllocOff);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:epilogue();

		runtimeOffsets:set(key: 'free', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_free', value: noopOff);

		runtimeOffsets:set(key: '__spec_mem_realloc', value: enc:pos());
		enc:prologue(frameSize: 32);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);  # oldPtr
		enc:storeRbp(disp: -16, src: X64Encoder:RSI); # newBytes
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		local Int is raCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: raCall, targetPos: fbMallocOff);
		enc:storeRbp(disp: -24, src: X64Encoder:RAX); # newPtr
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is raDone: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:RSI, disp: -16); # oldBytes
		enc:loadRbp(dst: X64Encoder:RDX, disp: -16);                       # newBytes
		enc:cmpRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RDX);
		local Int is raUseOld: enc:jbeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:patchRel32(patchPos: raUseOld, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:repMovsb();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:patchRel32(patchPos: raDone, targetPos: enc:pos());
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_alloc_obj', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_alloc', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_alloc_acyclic', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		local Int is aoCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: aoCall, targetPos: bumpAllocOff);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x100000001);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:epilogue();

		local Int is idOff: runtimeOffsets:get(key: '__spec_mem_obj_to_addr', default: 0);
		runtimeOffsets:set(key: 'spec_rt_retain', value: idOff);
		runtimeOffsets:set(key: 'spec_arc_retain', value: idOff);
		runtimeOffsets:set(key: '__spec_mem_retain_addr', value: idOff);
		runtimeOffsets:set(key: 'spec_rt_release', value: noopOff);
		runtimeOffsets:set(key: 'spec_arc_release', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_release_addr', value: noopOff);
	}

	local Function is emitAtomicSlotOps(X64Encoder is enc){
		# __spec_atomic_slot_ptr(rdi=slot) -> ptr to i64 slot, or 0 if out of range
		local Int is slotPtrOff: enc:pos();
		runtimeOffsets:set(key: '__spec_atomic_slot_ptr', value: slotPtrOff);
		enc:prologue(frameSize: 32);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is asNeg: enc:jlRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 1024);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RCX);
		local Int is asHi: enc:jgeRel32Placeholder();
		# Level 0: level=0, offset=slot, seg_sz=1024
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:R11, imm: 1024);
		local Int is asLookup0: enc:jmpRel32Placeholder();
		# Level >= 1: u = slot + 1024, msb = bsr(u), level = msb - 10, base = 1 << msb
		enc:patchRel32(patchPos: asHi, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX); # RDX = u = slot + 1024
		enc:bsrRR(dst: X64Encoder:RCX, src: X64Encoder:RDX); # RCX = msb
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RAX, imm: 10);
		enc:subRR(dst: X64Encoder:R8, src: X64Encoder:RAX);  # R8 = level = msb - 10
		enc:movRI64(dst: X64Encoder:RAX, imm: 54);
		enc:cmpRR(lhs: X64Encoder:R8, rhs: X64Encoder:RAX);
		local Int is asOob: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R11, imm: 1);
		enc:shiftCl(dst: X64Encoder:R11, subOp: 4);         # R11 = base = 1 << msb = seg_sz
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDX);
		enc:subRR(dst: X64Encoder:R9, src: X64Encoder:R11); # R9 = offset = u - base
		enc:patchRel32(patchPos: asLookup0, targetPos: enc:pos());
		# R8=level, R9=offset, R11=seg_sz
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: atomicLevelsOff);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 3);
		enc:shiftCl(dst: X64Encoder:RAX, subOp: 4);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RAX); # R10 = &atomicLevels[level]
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is asGotSeg: enc:jneRel32Placeholder();
		# Slow path: save levelPtr(R10), offset(R9), seg_sz(R11), acquire spinlock
		enc:storeRbp(disp: -8, src: X64Encoder:R10);
		enc:storeRbp(disp: -16, src: X64Encoder:R9);
		enc:storeRbp(disp: -24, src: X64Encoder:R11);
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: atomicLockOff);
		local Int is asSpin: enc:pos();
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:xchgMem64(base: X64Encoder:R10, reg: X64Encoder:RAX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is asSpinBack: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: asSpinBack, targetPos: asSpin);
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is asUnlock: enc:jneRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RDI, disp: -24);
		enc:movRI64(dst: X64Encoder:RCX, imm: 3);
		enc:shiftCl(dst: X64Encoder:RDI, subOp: 4); # seg_sz * 8
		emitExtCall(enc: enc, name: '__spec_mem_alloc');
		enc:loadRbp(dst: X64Encoder:R10, disp: -8);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RAX);
		enc:mfence();
		enc:patchRel32(patchPos: asUnlock, targetPos: enc:pos());
		emitDataImm(enc: enc, dst: X64Encoder:R10, dataOffset: atomicLockOff);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RCX);
		enc:mfence();
		enc:loadRbp(dst: X64Encoder:R9, disp: -16);
		enc:patchRel32(patchPos: asGotSeg, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 3);
		enc:shiftCl(dst: X64Encoder:R9, subOp: 4);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		enc:epilogue();
		enc:patchRel32(patchPos: asNeg, targetPos: enc:pos());
		enc:patchRel32(patchPos: asOob, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();

		# spec_atomic_add(rdi=slot, rsi=v) -> old + v
		runtimeOffsets:set(key: 'spec_atomic_add', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RSI);
		local Int is aaCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: aaCall, targetPos: slotPtrOff);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is aaNull: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: aaNull, targetPos: enc:pos());
		enc:epilogue();

		# spec_atomic_put(rdi=slot, rsi=v) -> old
		runtimeOffsets:set(key: 'spec_atomic_put', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RSI);
		local Int is apCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: apCall, targetPos: slotPtrOff);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is apNull: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:xchgMem64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:patchRel32(patchPos: apNull, targetPos: enc:pos());
		enc:epilogue();

		# spec_atomic_get(rdi=slot) -> val
		runtimeOffsets:set(key: 'spec_atomic_get', value: enc:pos());
		enc:prologue(frameSize: 0);
		local Int is agCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: agCall, targetPos: slotPtrOff);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is agNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RAX, disp: 0);
		enc:patchRel32(patchPos: agNull, targetPos: enc:pos());
		enc:epilogue();
	}

	local Function is emitSpecBufHelpers(X64Encoder is enc){
		# spec_buf_destroy(rdi=self) -> free heap data (if != self+36) and cache_key ([self+40] > 0)
		bufDestroyOff: enc:pos();
		runtimeOffsets:set(key: 'spec_buf_destroy', value: bufDestroyOff);
		enc:prologue(frameSize: 16);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bdNull: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bdNoData: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDX, imm: 36);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is bdSbo: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		emitExtCall(enc: enc, name: '__spec_mem_free');
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RAX);
		# Only heap-backed SpecBufs store a cache_key at [self+40]; SBO buffers store inline chars at [self+36..59].
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 40);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is bdNoCk: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		emitExtCall(enc: enc, name: '__spec_mem_free');
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeMem(base: X64Encoder:RDI, disp: 40, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: bdNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: bdNoData, targetPos: enc:pos());
		enc:patchRel32(patchPos: bdSbo, targetPos: enc:pos());
		enc:patchRel32(patchPos: bdNoCk, targetPos: enc:pos());
		enc:epilogue();

		# Shared internal helper: __spec_buf_alloc(rdi=len) -> rax=SpecBuf*, rdx=dataPtr (SBO <= 23, heap > 23)
		bufAllocOff: enc:pos();
		enc:prologue(frameSize: 32);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI); # len
		enc:movRI64(dst: X64Encoder:RDI, imm: 64);
		emitCodeImm(enc: enc, dst: X64Encoder:RSI, codeOffset: bufDestroyOff);
		emitExtCall(enc: enc, name: 'spec_rt_alloc_acyclic');
		enc:storeRbp(disp: -16, src: X64Encoder:RAX); # buf
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);   # len
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:storeMem(base: X64Encoder:RAX, disp: 24, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 23);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RCX);
		local Int is baHeap: enc:jaRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 36);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 24);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RCX);
		enc:epilogue();
		enc:patchRel32(patchPos: baHeap, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:incR(reg: X64Encoder:RDI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDI); # cap = len + 1
		emitExtCall(enc: enc, name: '__spec_mem_alloc');
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RAX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -24);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RCX);
		enc:epilogue();
	}

	local Function is emitStringOps(X64Encoder is enc){
		runtimeOffsets:set(key: '__spec_mem_str_from_bytes', value: enc:pos());
		enc:prologue(frameSize: 32);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is sfbEmp0: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is sfbEmp1: enc:jleRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		local Int is sfbAlloc: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: sfbAlloc, targetPos: bufAllocOff);
		enc:storeRbp(disp: -24, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -16);
		enc:repMovsb();
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -24);
		enc:epilogue();
		enc:patchRel32(patchPos: sfbEmp0, targetPos: enc:pos());
		enc:patchRel32(patchPos: sfbEmp1, targetPos: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: emptyStrOff);
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_string_copy', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is scNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RDI, disp: 8);
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDI, disp: 0);
		local Int is scTail: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: scTail, targetPos: runtimeOffsets:get(key: '__spec_mem_str_from_bytes', default: 0));
		enc:patchRel32(patchPos: scNull, targetPos: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: emptyStrOff);
		enc:ret();

		runtimeOffsets:set(key: '__spec_mem_intern_str', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		emitExtCall(enc: enc, name: 'spec_rt_mark_immortal');
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:epilogue();

		runtimeOffsets:set(key: '__spec_mem_cstr_to_str', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		local Int is csLenCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: csLenCall, targetPos: runtimeOffsets:get(key: '__spec_mem_cstr_len', default: 0));
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		local Int is csMkCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: csMkCall, targetPos: runtimeOffsets:get(key: '__spec_mem_str_from_bytes', default: 0));
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_string_concat', value: enc:pos());
		enc:prologue(frameSize: 48);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is caZ: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R8, base: X64Encoder:RDI, disp: 8);
		enc:patchRel32(patchPos: caZ, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is cbZ: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R9, base: X64Encoder:RSI, disp: 8);
		enc:patchRel32(patchPos: cbZ, targetPos: enc:pos());
		enc:storeRbp(disp: -24, src: X64Encoder:R8);
		enc:storeRbp(disp: -32, src: X64Encoder:R9);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is ccEmp: enc:jleRel32Placeholder();
		local Int is ccAlloc: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: ccAlloc, targetPos: bufAllocOff);
		enc:storeRbp(disp: -40, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -24);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is ccNoA: enc:jeRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RAX, disp: 0);
		enc:repMovsb();
		enc:patchRel32(patchPos: ccNoA, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RCX, disp: -32);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is ccNoB: enc:jeRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -16);
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RAX, disp: 0);
		enc:repMovsb();
		enc:patchRel32(patchPos: ccNoB, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -40);
		emitExtCall(enc: enc, name: 'spec_claim_pool');
		enc:loadRbp(dst: X64Encoder:RAX, disp: -40);
		enc:epilogue();
		enc:patchRel32(patchPos: ccEmp, targetPos: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: emptyStrOff);
		enc:epilogue();
	}

	local Function is emitStringTypeAndBool(X64Encoder is enc){
		runtimeOffsets:set(key: 'spec_to_string_bool', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is tbFalse: enc:jeRel32Placeholder();
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: trueStrOff);
		enc:ret();
		enc:patchRel32(patchPos: tbFalse, targetPos: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: falseStrOff);
		enc:ret();

		runtimeOffsets:set(key: 'spec_type_name', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 4096);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RCX);
		local Int is tnEmp0: enc:jbeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x53545242);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is tnStr0: enc:jeRel32Placeholder();
		emitCodeImm(enc: enc, dst: X64Encoder:RCX, codeOffset: bufDestroyOff);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is tnStr1: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is tnEmp1: enc:jeRel32Placeholder();
		local Int is tnCstr: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: tnCstr, targetPos: runtimeOffsets:get(key: '__spec_mem_cstr_to_str', default: 0));
		enc:patchRel32(patchPos: tnStr0, targetPos: enc:pos());
		enc:patchRel32(patchPos: tnStr1, targetPos: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: typeStrOff);
		enc:ret();
		enc:patchRel32(patchPos: tnEmp0, targetPos: enc:pos());
		enc:patchRel32(patchPos: tnEmp1, targetPos: enc:pos());
		emitRodataImm(enc: enc, dst: X64Encoder:RAX, rodataOffset: emptyStrOff);
		enc:ret();
	}

	local Function is emitClosures(X64Encoder is enc){
		closureDestroyOff: enc:pos();
		runtimeOffsets:set(key: '__spec_closure_destroy', value: closureDestroyOff);
		enc:prologue(frameSize: 16);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is cdNull: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 8);
		enc:loadMem(dst: X64Encoder:R11, base: X64Encoder:RDI, disp: 16);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is cdNoEnv: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:R11, rhs: X64Encoder:R11);
		local Int is cdNoFn: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:callR(reg: X64Encoder:R11);
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeMem(base: X64Encoder:RDI, disp: 8, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: cdNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: cdNoEnv, targetPos: enc:pos());
		enc:patchRel32(patchPos: cdNoFn, targetPos: enc:pos());
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_rt_closure_new_arity', value: enc:pos());
		enc:prologue(frameSize: 32);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		enc:storeRbp(disp: -32, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RDI, imm: 32);
		emitCodeImm(enc: enc, dst: X64Encoder:RSI, codeOffset: closureDestroyOff);
		emitExtCall(enc: enc, name: 'spec_rt_alloc');
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -16);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -24);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -32);
		enc:storeMem(base: X64Encoder:RAX, disp: 24, src: X64Encoder:RCX);
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_rt_closure_new', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		local Int is cnTail: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: cnTail, targetPos: runtimeOffsets:get(key: 'spec_rt_closure_new_arity', default: 0));
	}

	local Function is emitBoxes(X64Encoder is enc){
		boxDestroyOff: enc:pos();
		runtimeOffsets:set(key: '__spec_box_destroy', value: boxDestroyOff);
		enc:prologue(frameSize: 16);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bxdNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 8);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bxdNoArc: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bxdNoVal: enc:jeRel32Placeholder();
		emitExtCall(enc: enc, name: 'spec_rt_release');
		enc:patchRel32(patchPos: bxdNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: bxdNoArc, targetPos: enc:pos());
		enc:patchRel32(patchPos: bxdNoVal, targetPos: enc:pos());
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_rt_box_new', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RDI, imm: 16);
		emitCodeImm(enc: enc, dst: X64Encoder:RSI, codeOffset: boxDestroyOff);
		emitExtCall(enc: enc, name: 'spec_rt_alloc');
		enc:loadRbp(dst: X64Encoder:RCX, disp: -8);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -16);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RCX);
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_rt_box_set', value: enc:pos());
		enc:prologue(frameSize: 32);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bsNull: enc:jeRel32Placeholder();
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 8);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bsPlain: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		emitExtCall(enc: enc, name: 'spec_rt_retain');
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RAX, disp: 0);
		emitExtCall(enc: enc, name: 'spec_claim_pool');
		enc:patchRel32(patchPos: bsPlain, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -16);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RSI);
		enc:patchRel32(patchPos: bsNull, targetPos: enc:pos());
		enc:epilogue();

		runtimeOffsets:set(key: 'spec_rt_box_get', value: enc:pos());
		enc:prologue(frameSize: 16);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bgNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:storeRbp(disp: -8, src: X64Encoder:RAX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is bgZero: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:RDI, disp: 8);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is bgPlain: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		emitExtCall(enc: enc, name: 'spec_rt_retain');
		enc:loadRbp(dst: X64Encoder:RDI, disp: -8);
		emitExtCall(enc: enc, name: 'spec_claim_pool');
		enc:patchRel32(patchPos: bgZero, targetPos: enc:pos());
		enc:patchRel32(patchPos: bgPlain, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RAX, disp: -8);
		enc:patchRel32(patchPos: bgNull, targetPos: enc:pos());
		enc:epilogue();
	}

	local Function is emitVtableDispatch(X64Encoder is enc){
		# __spec_arc_visit_edge(rdi=child) -> Arc_onVisitEdge(self=null, childAddr=rdi)
		arcVisitEdgeOff: enc:pos();
		runtimeOffsets:set(key: '__spec_arc_visit_edge', value: arcVisitEdgeOff);
		enc:prologue(frameSize: 0);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		emitExtAddr(enc: enc, dst: X64Encoder:R11, name: 'Arc_onVisitEdge');
		enc:callR(reg: X64Encoder:R11);
		enc:epilogue();

		# __spec_mem_call_visit_arc(rdi=fnAddr, rsi=objAddr) -> fnAddr(objAddr, &__spec_arc_visit_edge)
		runtimeOffsets:set(key: '__spec_mem_call_visit_arc', value: enc:pos());
		enc:prologue(frameSize: 0);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is vaNull: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		emitCodeImm(enc: enc, dst: X64Encoder:RSI, codeOffset: arcVisitEdgeOff);
		enc:callR(reg: X64Encoder:R11);
		enc:patchRel32(patchPos: vaNull, targetPos: enc:pos());
		enc:epilogue();

		runtimeOffsets:set(key: '__spec_mem_call_destroy', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_call_visit', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_call_visit_cb', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_call_construct', value: enc:pos());
		enc:prologue(frameSize: 0);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is callNull: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDX);
		enc:callR(reg: X64Encoder:R11);
		enc:patchRel32(patchPos: callNull, targetPos: enc:pos());
		enc:epilogue();

		runtimeOffsets:set(key: '__spec_vtable_for', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is vtNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:RDI, disp: 16);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is vtNoIt: enc:jeRel32Placeholder();
		local Int is vtLoop: enc:pos();
		enc:loadMem(dst: X64Encoder:RDX, base: X64Encoder:RCX, disp: 0);
		enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
		local Int is vtEnd: enc:jeRel32Placeholder();
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RSI);
		local Int is vtHit: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R8, imm: 16);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		local Int is vtBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: vtBack, targetPos: vtLoop);
		enc:patchRel32(patchPos: vtHit, targetPos: enc:pos());
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RCX, disp: 8);
		enc:ret();
		enc:patchRel32(patchPos: vtNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: vtNoIt, targetPos: enc:pos());
		enc:patchRel32(patchPos: vtEnd, targetPos: enc:pos());
		enc:ret();
	}

	local Function is emitSubclassCheck(X64Encoder is enc){
		# Internal helper: __spec_cstr_eq(rdi=a, rsi=b) -> rax (1 if equal C-strings, 0 otherwise)
		local Int is cstrEqOff: enc:pos();
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is ceF0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is ceF1: enc:jeRel32Placeholder();
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RSI);
		local Int is ceT0: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		local Int is ceLoop: enc:pos();
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:R8);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:R9);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RSI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:R8);
		enc:loadU8(dst: X64Encoder:R10, base: X64Encoder:R9);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R10);
		local Int is ceF2: enc:jneRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is ceT1: enc:jeRel32Placeholder();
		enc:incR(reg: X64Encoder:R8);
		local Int is ceBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: ceBack, targetPos: ceLoop);
		enc:patchRel32(patchPos: ceT0, targetPos: enc:pos());
		enc:patchRel32(patchPos: ceT1, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:ret();
		enc:patchRel32(patchPos: ceF0, targetPos: enc:pos());
		enc:patchRel32(patchPos: ceF1, targetPos: enc:pos());
		enc:patchRel32(patchPos: ceF2, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# spec_rt_is_subclass_of(rdi=actual, rsi=target, rdx=pairs, rcx=pair_count) -> rax (1/0)
		runtimeOffsets:set(key: 'spec_rt_is_subclass_of', value: enc:pos());
		enc:prologue(frameSize: 48);
		enc:storeRbp(disp: -8, src: X64Encoder:RDI);
		enc:storeRbp(disp: -16, src: X64Encoder:RSI);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		enc:storeRbp(disp: -32, src: X64Encoder:RCX);
		local Int is scSelfCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: scSelfCall, targetPos: cstrEqOff);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is scHit0: enc:jneRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RDX, disp: -24);
		enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
		local Int is scMiss0: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:storeRbp(disp: -40, src: X64Encoder:RAX); # idx = 0
		local Int is scLoop: enc:pos();
		enc:loadRbp(dst: X64Encoder:RAX, disp: -40);
		enc:loadRbp(dst: X64Encoder:RCX, disp: -32);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is scMiss1: enc:jgeRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RDX, disp: -24);
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDX, disp: 0);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -8);
		local Int is scEqA: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: scEqA, targetPos: cstrEqOff);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is scNext: enc:jeRel32Placeholder();
		enc:loadRbp(dst: X64Encoder:RDX, disp: -24);
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDX, disp: 8);
		enc:loadRbp(dst: X64Encoder:RSI, disp: -16);
		local Int is scEqT: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: scEqT, targetPos: cstrEqOff);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is scHit1: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: scNext, targetPos: enc:pos());
		enc:loadRbp(dst: X64Encoder:RDX, disp: -24);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:storeRbp(disp: -24, src: X64Encoder:RDX);
		enc:loadRbp(dst: X64Encoder:RAX, disp: -40);
		enc:incR(reg: X64Encoder:RAX);
		enc:storeRbp(disp: -40, src: X64Encoder:RAX);
		local Int is scBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: scBack, targetPos: scLoop);
		enc:patchRel32(patchPos: scHit0, targetPos: enc:pos());
		enc:patchRel32(patchPos: scHit1, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:epilogue();
		enc:patchRel32(patchPos: scMiss0, targetPos: enc:pos());
		enc:patchRel32(patchPos: scMiss1, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:epilogue();
	}

	local Function is emitFmtI64(X64Encoder is enc){
		runtimeOffsets:set(key: '__spec_fmt_i64_into', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is fmtZ0: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is fmtPos: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 45);
		enc:storeU8(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:incR(reg: X64Encoder:R8);
		enc:negR(dst: X64Encoder:RAX);
		enc:patchRel32(patchPos: fmtPos, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:R11, imm: 10);
		local Int is fmtDivLoop: enc:pos();
		enc:udivR(src: X64Encoder:R11);
		enc:movRI64(dst: X64Encoder:RCX, imm: 48);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:push(reg: X64Encoder:RDX);
		enc:incR(reg: X64Encoder:R9);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is fmtDivMore: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: fmtDivMore, targetPos: fmtDivLoop);
		local Int is fmtPopLoop: enc:pos();
		enc:pop(reg: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:incR(reg: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:RCX, imm: -1);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:R9, rhs: X64Encoder:R9);
		local Int is fmtPopMore: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: fmtPopMore, targetPos: fmtPopLoop);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R8);
		enc:subRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();
		enc:patchRel32(patchPos: fmtZ0, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}
}
