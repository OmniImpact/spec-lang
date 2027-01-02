#! Package base:plugin:specnative
#! Emits Linux x86-64 futex wait/wake, thread lifecycle counters, static
#! `SYS_clone` thread spawn/join, and `spec_thread_rt_hooks` runtime stubs.

Class is LinuxThreadStubs{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [AddrReloc, SymReloc, X64Encoder]],
		['base', 'struct', [Array, Map]]
	];

	local Int is threadEnterOff: 0;
	local Int is threadLeaveOff: 0;
	local Int is threadNextSeqOff: 0;
	local Int is cloneSpawnOff: 0;
	local Int is cloneJoinOff: 0;

	local Function is emitRelocImm(X64Encoder is enc, Array of AddrReloc is addrRelocs, Int is dst, Int is kind, Int is off){
		addrRelocs:add(item: AddrReloc(patchPos: enc:movRI64Placeholder(dst: dst), kind: kind, offset: off));
	}

	local Function is emitExtAddr(X64Encoder is enc, Array of SymReloc is extAddrs, Int is dst, String is name){
		extAddrs:add(item: SymReloc(patchPos: enc:movRI64Placeholder(dst: dst), name: name));
	}

	local Function is emitMmapAnon(X64Encoder is enc){
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDX, imm: 3);
		enc:movRI64(dst: X64Encoder:R10, imm: 0x22);
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 9);
		enc:syscall();
	}

	local Function is emitFutexAndCounters(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Int is activeThreadsOff,
		Int is threadSeqOff
	){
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
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:R10, kind: AddrReloc:DATA, off: activeThreadsOff);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		enc:setccRax(cc: 0x9F);
		enc:ret();

		# Thread lifecycle hooks: enter (+1), leave (-1), next_seq (+1, returns 1..N)
		threadEnterOff: enc:pos();
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RDI, kind: AddrReloc:DATA, off: activeThreadsOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		threadLeaveOff: enc:pos();
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RDI, kind: AddrReloc:DATA, off: activeThreadsOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: -1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:ret();

		threadNextSeqOff: enc:pos();
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RDI, kind: AddrReloc:DATA, off: threadSeqOff);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:lockXadd64(base: X64Encoder:RDI, reg: X64Encoder:RAX);
		enc:incR(reg: X64Encoder:RAX);
		enc:ret();
	}

	local Function is emitCloneSpawn(
		X64Encoder is enc,
		Array of AddrReloc is addrRelocs,
		Int is argcOff,
		Int is argvOff
	){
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
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:R10, kind: AddrReloc:DATA, off: argcOff);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 0);
		enc:storeMem(base: X64Encoder:RAX, disp: 96, src: X64Encoder:RCX);
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:R10, kind: AddrReloc:DATA, off: argvOff);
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

	local Function is emitCloneJoinAndHooks(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Array of SymReloc is extAddrs,
		Int is noopOff,
		Boolean is isDynamicMode
	){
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
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:CODE, off: noopOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RAX);
		emitExtAddr(enc: enc, extAddrs: extAddrs, dst: X64Encoder:RAX, name: 'Arc_retain');
		enc:storeMem(base: X64Encoder:RDI, disp: 8, src: X64Encoder:RAX);
		emitExtAddr(enc: enc, extAddrs: extAddrs, dst: X64Encoder:RAX, name: 'Arc_release');
		enc:storeMem(base: X64Encoder:RDI, disp: 16, src: X64Encoder:RAX);
		emitExtAddr(enc: enc, extAddrs: extAddrs, dst: X64Encoder:RAX, name: 'spec_pool_thread_cleanup');
		enc:storeMem(base: X64Encoder:RDI, disp: 24, src: X64Encoder:RAX);
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:CODE, off: threadEnterOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 32, src: X64Encoder:RAX);
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:CODE, off: threadLeaveOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 40, src: X64Encoder:RAX);
		emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:CODE, off: threadNextSeqOff);
		enc:storeMem(base: X64Encoder:RDI, disp: 48, src: X64Encoder:RAX);
		if { isDynamicMode } then {
			# Dynamic mode: leave slots 7-8 as 0 so LinuxThreadAbi uses pthread_create (glibc fs:0)
			enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
			enc:storeMem(base: X64Encoder:RDI, disp: 56, src: X64Encoder:RAX);
			enc:storeMem(base: X64Encoder:RDI, disp: 64, src: X64Encoder:RAX);
		} else {
			emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:CODE, off: cloneSpawnOff);
			enc:storeMem(base: X64Encoder:RDI, disp: 56, src: X64Encoder:RAX);
			emitRelocImm(enc: enc, addrRelocs: addrRelocs, dst: X64Encoder:RAX, kind: AddrReloc:CODE, off: cloneJoinOff);
			enc:storeMem(base: X64Encoder:RDI, disp: 64, src: X64Encoder:RAX);
		}
		enc:patchRel32(patchPos: thNull, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
	}

	## Emits futex, thread counter, clone spawn/join, and thread hook stubs into [enc].
	Function is emitAll(
		X64Encoder is enc,
		Map of Int is runtimeOffsets,
		Array of AddrReloc is addrRelocs,
		Array of SymReloc is extAddrs,
		Int is argcOff,
		Int is argvOff,
		Int is activeThreadsOff,
		Int is threadSeqOff,
		Int is noopOff,
		Boolean is isDynamicMode
	){
		emitFutexAndCounters(
			enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs,
			activeThreadsOff: activeThreadsOff, threadSeqOff: threadSeqOff
		);
		emitCloneSpawn(enc: enc, addrRelocs: addrRelocs, argcOff: argcOff, argvOff: argvOff);
		emitCloneJoinAndHooks(
			enc: enc, runtimeOffsets: runtimeOffsets, addrRelocs: addrRelocs,
			extAddrs: extAddrs, noopOff: noopOff, isDynamicMode: isDynamicMode
		);
	}
}
