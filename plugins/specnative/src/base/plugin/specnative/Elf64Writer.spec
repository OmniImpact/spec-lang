#! Package base:plugin:specnative
#! Minimal runnable static ELF64 executable writer (`ET_EXEC`, `EM_X86_64`)
#! with a single `PT_LOAD` (`PF_R|PF_W|PF_X`) segment and built-in Linux x86-64
#! syscall runtime stubs (`write`, `exit_group`, `argc`/`argv`, bump heap).

Class is Elf64Writer{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', [ByteBuf, X64Encoder]],
		['base', 'struct', Map]
	];

	held Int is BASE_VADDR: 0x400000;
	held Int is CODE_OFFSET: 0x80;
	held Int is MMAP_CHUNK_BYTES: 0x100000;

	ByteBuf is rodata: ();
	ByteBuf is data: ();
	Map of Int is runtimeOffsets: Map();
	Int is startOffset: 0;
	Int is nlVaddr: 0;
	Int is linuxStrVaddr: 0;
	Int is emptyRegVaddr: 0;
	Int is emptyStrVaddr: 0;
	Int is typeStrVaddr: 0;
	Int is argcVaddr: 0;
	Int is argvVaddr: 0;
	Int is tlsTableVaddr: 0;
	Int is arcPruneVaddr: 0;
	Int is errnoVaddr: 0;
	Int is heapPtrVaddr: 0;
	Int is heapEndVaddr: 0;
	Int is bumpAllocOff: 0;

	## Adds a NUL-terminated byte string to `.rodata` and returns its offset within `.rodata`.
	Function of Int is addRodataCstr(String is text){
		local Int is off: rodata:length();
		rodata:writeString(text: text, nulTerminate: true);
		return off;
	}

	## Reserves 8-byte aligned space in `.rodata` for a Spec `SpecBuf` string header (`{ ptr, len, cap, static, flags }`).
	Function of Int is reserveStringHeader(){
		rodata:alignTo(alignment: 8);
		local Int is off: rodata:length();
		rodata:writeZeros(count: 40);
		return off;
	}

	## Reserves an 8-byte slot in `.data` and returns its offset within `.data`.
	Function of Int is reserveDataWord(){
		data:alignTo(alignment: 8);
		local Int is off: data:length();
		data:writeU64(v: 0);
		return off;
	}

	## Emits the `_start` entry stub and minimal Linux x86-64 syscall runtime helpers into [enc].
	## Returns the patch offset of `call main` inside `_start`.
	Function of Int is emitRuntimeStubs(
		X64Encoder is enc,
		Int is argcSlotVaddr,
		Int is argvSlotVaddr,
		Int is tlsBaseVaddr,
		Int is arcPruneStateVaddr,
		Int is errnoSlotVaddr,
		Int is heapPtrSlotVaddr,
		Int is heapEndSlotVaddr,
		Int is nlByteVaddr,
		Int is osNameVaddr,
		Int is emptyRegTableVaddr,
		Int is emptyStrHdrVaddr,
		Int is typeStrHdrVaddr
	){
		argcVaddr: argcSlotVaddr;
		argvVaddr: argvSlotVaddr;
		tlsTableVaddr: tlsBaseVaddr;
		arcPruneVaddr: arcPruneStateVaddr;
		errnoVaddr: errnoSlotVaddr;
		heapPtrVaddr: heapPtrSlotVaddr;
		heapEndVaddr: heapEndSlotVaddr;
		nlVaddr: nlByteVaddr;
		linuxStrVaddr: osNameVaddr;
		emptyRegVaddr: emptyRegTableVaddr;
		emptyStrVaddr: emptyStrHdrVaddr;
		typeStrVaddr: typeStrHdrVaddr;

		# _start: read argc=[rsp], argv=rsp+8, save to globals, call main(rdi=argc, rsi=argv), exit_group(eax).
		startOffset: enc:pos();
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RSP, disp: 0);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RSP);
		enc:movRI64(dst: X64Encoder:RAX, imm: 8);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:R10, imm: argcVaddr);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:R10, imm: argvVaddr);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:R10, imm: tlsTableVaddr);
		enc:storeMem(base: X64Encoder:R10, disp: 96, src: X64Encoder:RDI);  # slot 12 = argc
		enc:storeMem(base: X64Encoder:R10, disp: 104, src: X64Encoder:RSI); # slot 13 = argv
		local Int is mainCallPatch: enc:callRel32Placeholder();
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RAX, imm: 231);
		enc:syscall();

		# spec_rt_line(rdi=data_addr, rsi=len) -> write(1, data, len); write(1, "\n", 1)
		emitWriteLineStub(enc: enc, name: 'spec_rt_line', fd: 1);
		# spec_rt_error_line(rdi=data_addr, rsi=len) -> write(2, data, len); write(2, "\n", 1)
		emitWriteLineStub(enc: enc, name: 'spec_rt_error_line', fd: 2);

		# spec_rt_argc() -> rax = [argcVaddr]
		runtimeOffsets:set(key: 'spec_rt_argc', value: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: argcVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		# spec_rt_argv(rdi=index) -> bounds-checked argv[index] or 0
		runtimeOffsets:set(key: 'spec_rt_argv', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is negPatch: enc:jgeRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: negPatch, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: argcVaddr);
		enc:loadMem(dst: X64Encoder:RCX, base: X64Encoder:R10, disp: 0);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RCX);
		local Int is gePatch: enc:jleRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: gePatch, targetPos: enc:pos());
		local Int is eqPatch: enc:jneRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: eqPatch, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: argvVaddr);
		enc:loadMem(dst: X64Encoder:R10, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 3);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RDI);
		enc:shiftCl(dst: X64Encoder:RDX, subOp: 4);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RDX);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		# __spec_mem_cstr_len(rdi=cstr) -> rax = strlen
		runtimeOffsets:set(key: '__spec_mem_cstr_len', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is cstrNullPatch: enc:jneRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: cstrNullPatch, targetPos: enc:pos());
		local Int is loopTop: enc:pos();
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RAX);
		enc:loadU8(dst: X64Encoder:RCX, base: X64Encoder:R10);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is donePatch: enc:jeRel32Placeholder();
		enc:incR(reg: X64Encoder:RAX);
		local Int is backPatch: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: backPatch, targetPos: loopTop);
		enc:patchRel32(patchPos: donePatch, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_copy(rdi=dst, rsi=src, rdx=bytes)
		runtimeOffsets:set(key: '__spec_mem_copy', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is cpD: enc:jneRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: cpD, targetPos: enc:pos());
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is cpS: enc:jneRel32Placeholder();
		enc:ret();
		enc:patchRel32(patchPos: cpS, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is cpZ: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repMovsb();
		enc:patchRel32(patchPos: cpZ, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_load_i64(rdi=ptr, rsi=byteOffset) -> rax
		runtimeOffsets:set(key: '__spec_mem_load_i64', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:ret();

		# __spec_mem_store_i64(rdi=ptr, rsi=byteOffset, rdx=val)
		runtimeOffsets:set(key: '__spec_mem_store_i64', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RDX);
		enc:ret();

		# __spec_mem_obj_to_addr(rdi=obj) / __spec_mem_addr_to_obj(rdi=addr) / spec_string_copy(rdi=s) / check_ptr -> rax
		runtimeOffsets:set(key: '__spec_mem_obj_to_addr', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_addr_to_obj', value: enc:pos());
		runtimeOffsets:set(key: 'spec_string_copy', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_check_ptr', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_check_ptr_nz', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:ret();

		# __spec_mem_load_byte(rdi=ptr, rsi=byteOffset) -> rax
		runtimeOffsets:set(key: '__spec_mem_load_byte', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:ret();

		# __spec_mem_store_byte(rdi=ptr, rsi=byteOffset, rdx=val)
		runtimeOffsets:set(key: '__spec_mem_store_byte', value: enc:pos());
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:storeU8(base: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:ret();

		# __spec_mem_atomic_load_i64(rdi=addr) -> rax (single-threaded v0.1)
		runtimeOffsets:set(key: '__spec_mem_atomic_load_i64', value: enc:pos());
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:ret();

		# __spec_mem_atomic_store_i64(rdi=addr, rsi=val) (single-threaded v0.1)
		runtimeOffsets:set(key: '__spec_mem_atomic_store_i64', value: enc:pos());
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RSI);
		enc:ret();

		# __spec_mem_atomic_cas_i64(rdi=addr, rsi=expected, rdx=desired) -> rax (1/0)
		runtimeOffsets:set(key: '__spec_mem_atomic_cas_i64', value: enc:pos());
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RSI);
		local Int is casMiss: enc:jneRel32Placeholder();
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:ret();
		enc:patchRel32(patchPos: casMiss, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# __spec_mem_cmp(rdi=a, rsi=b, rdx=bytes) -> rax (0 equal, <0 or >0 diff)
		runtimeOffsets:set(key: '__spec_mem_cmp', value: enc:pos());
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
		enc:movRI64(dst: X64Encoder:R8, imm: 1);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		local Int is cmpBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: cmpBack, targetPos: cmpLoop);
		enc:patchRel32(patchPos: cmpEq, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: cmpDiff, targetPos: enc:pos());
		enc:ret();

		# memcpy(rdi=dst, rsi=src, rdx=bytes) -> rax=dst
		runtimeOffsets:set(key: 'memcpy', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repMovsb();
		enc:ret();

		# Shared mmap-backed bump allocator: __spec_bump_alloc(rdi=bytes) -> rax=zeroed 8-byte aligned ptr.
		# Preserves rdi, rsi, rdx, rcx, r8, r9. Allocates anonymous pages in >=1 MiB chunks on demand.
		bumpAllocOff: enc:pos();
		enc:push(reg: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 7);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -8);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is baNonZero: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 8);
		enc:patchRel32(patchPos: baNonZero, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);      # rcx = alignedBytes
		enc:movRI64(dst: X64Encoder:R10, imm: heapPtrVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);      # r11 = next
		enc:push(reg: X64Encoder:R10);
		enc:movRI64(dst: X64Encoder:R10, imm: heapEndVaddr);
		enc:loadMem(dst: X64Encoder:R10, base: X64Encoder:R10, disp: 0);
		enc:cmpRR(lhs: X64Encoder:R11, rhs: X64Encoder:R10);
		local Int is baSlow: enc:jaRel32Placeholder();
		enc:pop(reg: X64Encoder:R10);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:pop(reg: X64Encoder:RCX);
		enc:ret();
		enc:patchRel32(patchPos: baSlow, targetPos: enc:pos());
		enc:pop(reg: X64Encoder:R10);
		enc:push(reg: X64Encoder:RDI);
		enc:push(reg: X64Encoder:RSI);
		enc:push(reg: X64Encoder:RDX);
		enc:push(reg: X64Encoder:R8);
		enc:push(reg: X64Encoder:R9);
		enc:push(reg: X64Encoder:RCX);                            # save alignedBytes
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RAX, imm: Elf64Writer:MMAP_CHUNK_BYTES);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is baBig: enc:jgeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		enc:patchRel32(patchPos: baBig, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 4095);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -4096);
		enc:andRR(dst: X64Encoder:RSI, src: X64Encoder:RCX);      # rsi = page-aligned chunk
		enc:push(reg: X64Encoder:RSI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDX, imm: 3);                 # PROT_READ | PROT_WRITE
		enc:movRI64(dst: X64Encoder:R10, imm: 0x22);              # MAP_PRIVATE | MAP_ANONYMOUS
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 9);                 # SYS_mmap
		enc:syscall();
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is baOk: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RDI, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 231);
		enc:syscall();
		enc:patchRel32(patchPos: baOk, targetPos: enc:pos());
		enc:pop(reg: X64Encoder:RSI);                             # chunk
		enc:pop(reg: X64Encoder:RCX);                             # alignedBytes
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:R10, imm: heapEndVaddr);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:R10, imm: heapPtrVaddr);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:pop(reg: X64Encoder:R9);
		enc:pop(reg: X64Encoder:R8);
		enc:pop(reg: X64Encoder:RDX);
		enc:pop(reg: X64Encoder:RSI);
		enc:pop(reg: X64Encoder:RDI);
		enc:pop(reg: X64Encoder:RCX);
		enc:ret();

		# __spec_mem_realloc(rdi=ptr, rsi=bytes) -> mmap-backed alloc new block and copy `bytes` bytes
		runtimeOffsets:set(key: '__spec_mem_realloc', value: enc:pos());
		enc:push(reg: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		local Int is raCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: raCall, targetPos: bumpAllocOff);
		enc:pop(reg: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is raDone: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
		enc:repMovsb();
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		enc:patchRel32(patchPos: raDone, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_str_from_bytes(rdi=srcAddr, rsi=len) -> rax (SpecBuf, tagged [rax-8]=0x53545242, [rax-16]=rc:1|flags:1)
		runtimeOffsets:set(key: '__spec_mem_str_from_bytes', value: enc:pos());
		enc:push(reg: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 81);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		local Int is sfbCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: sfbCall, targetPos: bumpAllocOff);
		enc:pop(reg: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x100000001);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x53545242);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 64);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RAX);
		enc:storeMem(base: X64Encoder:R8, disp: 0, src: X64Encoder:R9);
		enc:storeMem(base: X64Encoder:R8, disp: 8, src: X64Encoder:RSI);
		enc:storeMem(base: X64Encoder:R8, disp: 16, src: X64Encoder:RSI);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is sfbNoCopy: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:R9);
		enc:repMovsb();
		enc:patchRel32(patchPos: sfbNoCopy, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:R8);
		enc:ret();

		# spec_rt_os_name() -> pointer to "linux\0"
		runtimeOffsets:set(key: 'spec_rt_os_name', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: linuxStrVaddr);
		enc:ret();

		# __spec_mem_panic() -> exit(1)
		runtimeOffsets:set(key: '__spec_mem_panic', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RDI, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 60);
		enc:syscall();

		# spec_rt_syscall5(rdi=nr, rsi=a1, rdx=a2, rcx=a3, r8=a4, r9=a5) -> rax
		runtimeOffsets:set(key: 'spec_rt_syscall5', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDX);
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R10, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:R9);
		enc:syscall();
		enc:ret();

		# __spec_mem_tls_set_i64(rdi=slot, rsi=val) -> tlsTable[slot & 31] = val
		runtimeOffsets:set(key: '__spec_mem_tls_set_i64', value: enc:pos());
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RAX, imm: 31);
		enc:andRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:R10, imm: tlsTableVaddr);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RSI);
		enc:ret();

		# __spec_mem_tls_get_i64(rdi=slot) -> rax = tlsTable[slot & 31]
		runtimeOffsets:set(key: '__spec_mem_tls_get_i64', value: enc:pos());
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RAX, imm: 31);
		enc:andRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:R10, imm: tlsTableVaddr);
		enc:addRR(dst: X64Encoder:R10, src: X64Encoder:RCX);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();

		# malloc(rdi=bytes) -> 16-byte guard prefix (immortal SpecHeader + HeapHeader kind=1) + mmap-backed bump allocation.
		runtimeOffsets:set(key: 'malloc', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_alloc', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		local Int is malCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: malCall, targetPos: bumpAllocOff);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x100000001);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:ret();

		# No-op stubs for minimal bring-up (free, ARC, pool).
		local Int is noopOff: enc:pos();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
		runtimeOffsets:set(key: 'free', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_free', value: noopOff);
		# spec_rt_retain(rdi=obj) -> rax=obj (single-threaded; skips null and flags&1 immortal)
		runtimeOffsets:set(key: 'spec_arc_retain', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_retain', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is retNull: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RCX, imm: -12);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:RDX, imm: 1);
		enc:andRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		local Int is retImm: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: -4);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R8);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:storeU32(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: retNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: retImm, targetPos: enc:pos());
		enc:ret();

		# spec_rt_release(rdi=obj) -> single-threaded decr; skips null and flags&1 immortal
		runtimeOffsets:set(key: 'spec_arc_release', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_release', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is relNull: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RCX, imm: -12);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:RDX, imm: 1);
		enc:andRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		local Int is relImm: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: -4);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:loadU32(dst: X64Encoder:RCX, base: X64Encoder:R8);
		enc:cmpRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RDX);
		local Int is relOne: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RDX, imm: -1);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:storeU32(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:patchRel32(patchPos: relNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: relImm, targetPos: enc:pos());
		enc:patchRel32(patchPos: relOne, targetPos: enc:pos());
		enc:ret();
		runtimeOffsets:set(key: 'spec_rt_check_closure_arity', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_frame', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_release_to', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_release_to_transfer', value: noopOff);
		runtimeOffsets:set(key: 'spec_claim_pool', value: noopOff);
		runtimeOffsets:set(key: 'spec_drain_async_tasks', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_mark_immortal', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_wake_word', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_wait_word', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_retain_addr', value: runtimeOffsets:get(key: 'spec_rt_retain', default: noopOff));
		runtimeOffsets:set(key: '__spec_mem_release_addr', value: runtimeOffsets:get(key: 'spec_rt_release', default: noopOff));
		runtimeOffsets:set(key: '__spec_mem_claim_pool_addr', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_is_multithreaded', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_slab_free', value: noopOff);
		runtimeOffsets:set(key: '__spec_check_byte', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_visit_reg_count', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_class_reg_count', value: noopOff);
		runtimeOffsets:set(key: 'localtime_r', value: noopOff);
		runtimeOffsets:set(key: 'gmtime_r', value: noopOff);

		# Empty NUL-terminated registry tables (32 zeroed bytes in .data).
		runtimeOffsets:set(key: '__spec_mem_held_reg_addr', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_visit_reg_addr', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_class_reg_addr', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: emptyRegVaddr);
		enc:ret();
		runtimeOffsets:set(key: 'spec_thread_rt_hooks', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_dynlib_close', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_dynlib_open', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_dynlib_sym', value: noopOff);

		emitVmAndMemExtStubs(enc: enc);
		emitAtomicExtStubs(enc: enc);
		emitStringExtStubs(enc: enc);
		emitMiscExtStubs(enc: enc, noopOff: noopOff);
		runtimeOffsets:set(key: 'spec_alloc_obj', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_alloc', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_alloc_acyclic', value: enc:pos());
		# spec_alloc_obj(rdi=size, rsi=destroyFn) -> reserve 16-byte SpecHeader + aligned(size), return hdr+16.
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		local Int is aoCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: aoCall, targetPos: bumpAllocOff);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x100000001);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:ret();

		# spec_rt_closure_new_arity(rdi=fn, rsi=env, rdx=destroy_env, rcx=arity) -> 16-byte SpecHeader + 32-byte closure
		runtimeOffsets:set(key: 'spec_rt_closure_new_arity', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_closure_new', value: enc:pos());
		enc:push(reg: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDI, imm: 48);
		local Int is clCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: clCall, targetPos: bumpAllocOff);
		enc:pop(reg: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:R8, imm: 0x100000001);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:R8);
		enc:movRI64(dst: X64Encoder:R8, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R8);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDI);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RSI);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RDX);
		enc:storeMem(base: X64Encoder:RAX, disp: 24, src: X64Encoder:RCX);
		enc:ret();

		return mainCallPatch;
	}

	local Function is emitVmAndMemExtStubs(X64Encoder is enc){
		# __spec_mem_vm_alloc(rdi=bytes) -> mmap(0, bytes, PROT_READ|PROT_WRITE=3, MAP_PRIVATE|MAP_ANONYMOUS=0x22, -1, 0)
		runtimeOffsets:set(key: '__spec_mem_vm_alloc', value: enc:pos());
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDX, imm: 3);
		enc:movRI64(dst: X64Encoder:R10, imm: 0x22);
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 9);
		enc:syscall();
		enc:ret();

		# __spec_mem_vm_free(rdi=addr, rsi=bytes) -> munmap(addr, bytes) when addr != 0 && bytes > 0
		runtimeOffsets:set(key: '__spec_mem_vm_free', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is vfNull: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RAX);
		local Int is vfZero: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: 11); # SYS_munmap
		enc:syscall();
		enc:patchRel32(patchPos: vfNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: vfZero, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# __spec_mem_vm_realloc(rdi=addr, rsi=oldBytes, rdx=newBytes) -> mremap(addr, oldBytes, newBytes, MREMAP_MAYMOVE=1)
		runtimeOffsets:set(key: '__spec_mem_vm_realloc', value: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 25); # SYS_mremap
		enc:syscall();
		enc:ret();

		# __spec_mem_slab_alloc() -> mmap(0, 131072, PROT_READ|PROT_WRITE=3, MAP_PRIVATE|MAP_ANONYMOUS=0x22, -1, 0), 64KB aligned
		runtimeOffsets:set(key: '__spec_mem_slab_alloc', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RDI, src: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RSI, imm: 131072);
		enc:movRI64(dst: X64Encoder:RDX, imm: 3);
		enc:movRI64(dst: X64Encoder:R10, imm: 0x22);
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:RAX, imm: 9);
		enc:syscall();
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is slOk: enc:jgeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
		enc:patchRel32(patchPos: slOk, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 65535);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -65536);
		enc:andRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:ret();

		# __spec_mem_set(rdi=dst, rsi=byteVal, rdx=bytes)
		runtimeOffsets:set(key: '__spec_mem_set', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is msNull: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is msZero: enc:jleRel32Placeholder();
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repStosb();
		enc:patchRel32(patchPos: msNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: msZero, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_move(rdi=dst, rsi=src, rdx=bytes) -> overlap-safe byte move
		runtimeOffsets:set(key: '__spec_mem_move', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is mvDone0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is mvDone1: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RAX);
		local Int is mvDone2: enc:jleRel32Placeholder();
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RSI);
		local Int is mvFwd: enc:jleRel32Placeholder();
		# backward copy: idx = bytes - 1 .. 0
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		local Int is mvBkLoop: enc:pos();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:cmpRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RAX);
		local Int is mvBkEnd: enc:jleRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R8, imm: -1);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RSI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:R9);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:R9, src: X64Encoder:RAX);
		local Int is mvBkJmp: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: mvBkJmp, targetPos: mvBkLoop);
		enc:patchRel32(patchPos: mvBkEnd, targetPos: enc:pos());
		enc:ret();
		enc:patchRel32(patchPos: mvFwd, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RDX);
		enc:repMovsb();
		enc:patchRel32(patchPos: mvDone0, targetPos: enc:pos());
		enc:patchRel32(patchPos: mvDone1, targetPos: enc:pos());
		enc:patchRel32(patchPos: mvDone2, targetPos: enc:pos());
		enc:ret();

		# 32-bit memory loads/stores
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

		runtimeOffsets:set(key: '__spec_mem_store_ptr', value: runtimeOffsets:get(key: '__spec_mem_store_i64', default: 0));

		# clock_gettime (syscall 228) & nanosleep (syscall 35)
		runtimeOffsets:set(key: 'clock_gettime', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 228);
		enc:syscall();
		enc:ret();

		runtimeOffsets:set(key: 'nanosleep', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 35);
		enc:syscall();
		enc:ret();
	}

	local Function is emitAtomicExtStubs(X64Encoder is enc){
		# __spec_mem_atomic_add_i64(rdi=addr, rsi=delta) -> rax=old
		runtimeOffsets:set(key: '__spec_mem_atomic_add_i64', value: enc:pos());
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RSI);
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RCX);
		enc:ret();

		# __spec_mem_atomic_load_i32(rdi=addr) -> rax
		runtimeOffsets:set(key: '__spec_mem_atomic_load_i32', value: enc:pos());
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:ret();

		# __spec_mem_atomic_sub_i32(rdi=addr, rsi=delta) -> rax=old
		runtimeOffsets:set(key: '__spec_mem_atomic_sub_i32', value: enc:pos());
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);
		enc:subRR(dst: X64Encoder:RCX, src: X64Encoder:RSI);
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:ret();

		# __spec_mem_atomic_add_i32(rdi=addr, rsi=delta) -> rax=old
		runtimeOffsets:set(key: '__spec_mem_atomic_add_i32', value: enc:pos());
		enc:loadU32(dst: X64Encoder:RAX, base: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:RCX, src: X64Encoder:RSI);
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:ret();

		# __spec_mem_atomic_store_i32(rdi=addr, rsi=val)
		runtimeOffsets:set(key: '__spec_mem_atomic_store_i32', value: enc:pos());
		enc:storeU32(base: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:ret();

		# __spec_atomic_cell_new(rdi=init) -> rax=ptr (8-byte aligned mmap-backed cell)
		runtimeOffsets:set(key: '__spec_atomic_cell_new', value: enc:pos());
		enc:push(reg: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDI, imm: 8);
		local Int is acCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: acCall, targetPos: bumpAllocOff);
		enc:pop(reg: X64Encoder:RDI);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDI);
		enc:ret();

		# __spec_atomic_cell_load / store / cas
		runtimeOffsets:set(key: '__spec_atomic_cell_load', value: runtimeOffsets:get(key: '__spec_mem_atomic_load_i64', default: 0));
		runtimeOffsets:set(key: '__spec_atomic_cell_store', value: runtimeOffsets:get(key: '__spec_mem_atomic_store_i64', default: 0));
		runtimeOffsets:set(key: '__spec_atomic_cell_cas', value: runtimeOffsets:get(key: '__spec_mem_atomic_cas_i64', default: 0));

		# __spec_mem_arc_prune_state_addr() -> dedicated 64-byte zeroed [8 x i64] slot in .data
		runtimeOffsets:set(key: '__spec_mem_arc_prune_state_addr', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: arcPruneVaddr);
		enc:ret();

		# __errno_location() -> dedicated 8-byte slot in .data
		runtimeOffsets:set(key: '__errno_location', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: errnoVaddr);
		enc:ret();
	}

	local Function is emitStringExtStubs(X64Encoder is enc){
		# __spec_mem_intern_str(rdi=s) -> identity
		runtimeOffsets:set(key: '__spec_mem_intern_str', value: runtimeOffsets:get(key: '__spec_mem_obj_to_addr', default: 0));

		# __spec_mem_addr_to_obj_or(rdi=addr, rsi=fallback) -> rdi != 0 ? rdi : rsi
		runtimeOffsets:set(key: '__spec_mem_addr_to_obj_or', value: enc:pos());
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RDI);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is aoOk: enc:jneRel32Placeholder();
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI);
		enc:patchRel32(patchPos: aoOk, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_cstr_to_str(rdi=cstr) -> call __spec_mem_str_from_bytes(rdi, len)
		runtimeOffsets:set(key: '__spec_mem_cstr_to_str', value: enc:pos());
		enc:push(reg: X64Encoder:RDI);
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is csNull: enc:jeRel32Placeholder();
		local Int is csLoop: enc:pos();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		enc:loadU8(dst: X64Encoder:RCX, base: X64Encoder:R8);
		enc:testRR(lhs: X64Encoder:RCX, rhs: X64Encoder:RCX);
		local Int is csDone: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R9, imm: 1);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R9);
		local Int is csBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: csBack, targetPos: csLoop);
		enc:patchRel32(patchPos: csNull, targetPos: enc:pos());
		enc:patchRel32(patchPos: csDone, targetPos: enc:pos());
		enc:pop(reg: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RAX);
		local Int is csCall: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: csCall, targetPos: runtimeOffsets:get(key: '__spec_mem_str_from_bytes', default: 0));

		# spec_string_concat(rdi=a, rsi=b) -> allocate SpecBuf + combined bytes
		runtimeOffsets:set(key: 'spec_string_concat', value: enc:pos());
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);   # aLen
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);   # bLen
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is caZ: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R8, base: X64Encoder:RDI, disp: 8);
		enc:patchRel32(patchPos: caZ, targetPos: enc:pos());
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is cbZ: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R9, base: X64Encoder:RSI, disp: 8);
		enc:patchRel32(patchPos: cbZ, targetPos: enc:pos());
		enc:movRR(dst: X64Encoder:RDX, src: X64Encoder:R8);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:R9);  # totalLen
		# alloc 16 (SpecHeader) + 64 (hdr) + totalLen + 1
		enc:push(reg: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 81);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		local Int is scCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: scCall, targetPos: bumpAllocOff);
		enc:pop(reg: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x100000001);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x53545242);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 64);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX); # dataPtr
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:R11);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RDX);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RDX);
		enc:push(reg: X64Encoder:RAX);
		enc:push(reg: X64Encoder:RSI);
		enc:push(reg: X64Encoder:R9);
		enc:push(reg: X64Encoder:R11);
		enc:push(reg: X64Encoder:R8);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is caC: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RDI, disp: 0);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:R11);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R8);
		enc:repMovsb();
		enc:patchRel32(patchPos: caC, targetPos: enc:pos());
		enc:pop(reg: X64Encoder:R8);
		enc:pop(reg: X64Encoder:R11);
		enc:pop(reg: X64Encoder:R9);
		enc:pop(reg: X64Encoder:RSI);
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is cbC: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RSI, base: X64Encoder:RSI, disp: 0);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:R11);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:R8);
		enc:movRR(dst: X64Encoder:RCX, src: X64Encoder:R9);
		enc:repMovsb();
		enc:patchRel32(patchPos: cbC, targetPos: enc:pos());
		enc:pop(reg: X64Encoder:RAX);
		enc:ret();

		# spec_to_string_bool(rdi=b) -> returns empty/stub for now (filled with rodata in next step)
		runtimeOffsets:set(key: 'spec_to_string_bool', value: runtimeOffsets:get(key: '__spec_mem_obj_to_addr', default: 0));

		# spec_type_name(rdi=obj) -> "String" for STRB-tagged SpecBufs, else cstrToStr([obj])
		runtimeOffsets:set(key: 'spec_type_name', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RCX, imm: 4096);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RCX);
		local Int is tnEmpty0: enc:jleRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: -8);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x53545242);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is tnStr: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RDI, base: X64Encoder:RDI, disp: 0);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is tnEmpty1: enc:jeRel32Placeholder();
		local Int is tnCstr: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: tnCstr, targetPos: runtimeOffsets:get(key: '__spec_mem_cstr_to_str', default: 0));
		enc:patchRel32(patchPos: tnStr, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: typeStrVaddr);
		enc:ret();
		enc:patchRel32(patchPos: tnEmpty0, targetPos: enc:pos());
		enc:patchRel32(patchPos: tnEmpty1, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: emptyStrVaddr);
		enc:ret();
	}

	local Function is emitMiscExtStubs(X64Encoder is enc, Int is noopOff){
		# spec_rt_box_new(rdi=val, rsi=is_arc) -> 16-byte SpecHeader + 16-byte box
		runtimeOffsets:set(key: 'spec_rt_box_new', value: enc:pos());
		enc:push(reg: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RDI, imm: 32);
		local Int is bxCall: enc:callRel32Placeholder();
		enc:patchRel32(patchPos: bxCall, targetPos: bumpAllocOff);
		enc:pop(reg: X64Encoder:RDI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 0x100000001);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 16);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDI);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RSI);
		enc:ret();

		# spec_rt_box_set(rdi=box, rsi=val) / spec_rt_box_get(rdi=box) -> rax (null-guarded)
		runtimeOffsets:set(key: 'spec_rt_box_set', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bsNull: enc:jeRel32Placeholder();
		enc:storeMem(base: X64Encoder:RDI, disp: 0, src: X64Encoder:RSI);
		enc:patchRel32(patchPos: bsNull, targetPos: enc:pos());
		enc:ret();

		runtimeOffsets:set(key: 'spec_rt_box_get', value: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is bgNull: enc:jeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:RDI, disp: 0);
		enc:patchRel32(patchPos: bgNull, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_call_destroy(rdi=fn, rsi=obj) / visit_arc / visit_cb / construct -> call rdi if nonzero
		runtimeOffsets:set(key: '__spec_mem_call_destroy', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_call_visit_arc', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_call_visit_cb', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_call_construct', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is cdNull: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RDI);
		enc:movRR(dst: X64Encoder:RDI, src: X64Encoder:RSI);
		enc:movRR(dst: X64Encoder:RSI, src: X64Encoder:RDX);
		enc:callR(reg: X64Encoder:R11);
		enc:patchRel32(patchPos: cdNull, targetPos: enc:pos());
		enc:ret();

		# __spec_vtable_for(rdi=vt, rsi=tag) -> walk vt[2] iface table for (tag, itbl) pair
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

		# __spec_fmt_i64_into(rdi=dst_addr, rsi=val) -> rax=bytes written
		runtimeOffsets:set(key: '__spec_fmt_i64_into', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is fmtZ0: enc:jeRel32Placeholder();
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RDI);  # out ptr
		enc:movRR(dst: X64Encoder:RAX, src: X64Encoder:RSI); # val
		enc:xorRR(dst: X64Encoder:R9, src: X64Encoder:R9);   # count = 0
		enc:xorRR(dst: X64Encoder:RCX, src: X64Encoder:RCX);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is fmtPos: enc:jgeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RCX, imm: 45); # '-'
		enc:storeU8(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:negR(dst: X64Encoder:RAX);
		enc:patchRel32(patchPos: fmtPos, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:R11, imm: 10);
		local Int is fmtDivLoop: enc:pos();
		enc:udivR(src: X64Encoder:R11);
		enc:movRI64(dst: X64Encoder:RCX, imm: 48);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:RCX);
		enc:push(reg: X64Encoder:RDX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:RCX);
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is fmtDivMore: enc:jneRel32Placeholder();
		enc:patchRel32(patchPos: fmtDivMore, targetPos: fmtDivLoop);
		local Int is fmtPopLoop: enc:pos();
		enc:pop(reg: X64Encoder:RCX);
		enc:storeU8(base: X64Encoder:R8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 1);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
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

		# spec_panic_cast() -> exit(1)
		runtimeOffsets:set(key: 'spec_panic_cast', value: runtimeOffsets:get(key: '__spec_mem_panic', default: 0));

		# spec_rt_is_subclass_of(rdi=actual, rsi=target, rdx=pairs, rcx=pair_count) -> rax (1/0)
		runtimeOffsets:set(key: 'spec_rt_is_subclass_of', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RDI);
		local Int is scF0: enc:jeRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is scF1: enc:jeRel32Placeholder();
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RSI);
		local Int is scT0: enc:jeRel32Placeholder();
		# strcmp(rdi, rsi) == 0 -> true
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		local Int is scCmpLoop: enc:pos();
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RDI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:R8);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:R9);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RSI);
		enc:addRR(dst: X64Encoder:R9, src: X64Encoder:R8);
		enc:loadU8(dst: X64Encoder:R10, base: X64Encoder:R9);
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:R10);
		local Int is scNe: enc:jneRel32Placeholder();
		enc:testRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RAX);
		local Int is scT1: enc:jeRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R9, imm: 1);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:R9);
		local Int is scCmpBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: scCmpBack, targetPos: scCmpLoop);
		enc:patchRel32(patchPos: scNe, targetPos: enc:pos());
		# Walk (actual, target) pairs[0..pair_count-1] (16 bytes per pair)
		enc:testRR(lhs: X64Encoder:RDX, rhs: X64Encoder:RDX);
		local Int is scF2: enc:jeRel32Placeholder();
		enc:xorRR(dst: X64Encoder:R8, src: X64Encoder:R8);
		local Int is scPLoop: enc:pos();
		enc:cmpRR(lhs: X64Encoder:R8, rhs: X64Encoder:RCX);
		local Int is scF3: enc:jgeRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R9, base: X64Encoder:RDX, disp: 0);
		enc:cmpRR(lhs: X64Encoder:R9, rhs: X64Encoder:RDI);
		local Int is scNext: enc:jneRel32Placeholder();
		enc:loadMem(dst: X64Encoder:R9, base: X64Encoder:RDX, disp: 8);
		enc:cmpRR(lhs: X64Encoder:R9, rhs: X64Encoder:RSI);
		local Int is scT2: enc:jeRel32Placeholder();
		enc:patchRel32(patchPos: scNext, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:R9, imm: 16);
		enc:addRR(dst: X64Encoder:RDX, src: X64Encoder:R9);
		enc:movRI64(dst: X64Encoder:R9, imm: 1);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:R9);
		local Int is scPBack: enc:jmpRel32Placeholder();
		enc:patchRel32(patchPos: scPBack, targetPos: scPLoop);
		enc:patchRel32(patchPos: scT0, targetPos: enc:pos());
		enc:patchRel32(patchPos: scT1, targetPos: enc:pos());
		enc:patchRel32(patchPos: scT2, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:ret();
		enc:patchRel32(patchPos: scF0, targetPos: enc:pos());
		enc:patchRel32(patchPos: scF1, targetPos: enc:pos());
		enc:patchRel32(patchPos: scF2, targetPos: enc:pos());
		enc:patchRel32(patchPos: scF3, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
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
		enc:movRI64(dst: X64Encoder:RSI, imm: nlVaddr);
		enc:movRI64(dst: X64Encoder:RDX, imm: 1);
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:ret();
	}

	## Packages [textBuf], `.rodata`, and `.data` into a runnable static ELF64 executable buffer.
	Function of ByteBuf is buildExecutable(ByteBuf is textBuf, Int is entryCodeOffset){
		local ByteBuf is out: ();
		local Int is entryVaddr: Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET + entryCodeOffset;
		local Int is rodataOff: Elf64Writer:CODE_OFFSET + textBuf:length();
		local Int is padRodata: (8 - (rodataOff % 8)) % 8;
		rodataOff: rodataOff + padRodata;
		local Int is dataOff: rodataOff + rodata:length();
		local Int is padData: (8 - (dataOff % 8)) % 8;
		dataOff: dataOff + padData;
		local Int is fileSize: dataOff + data:length();
		local Int is memSize: fileSize;

		# 64-byte ELF64 header
		out:writeU8(v: 0x7F);
		out:writeString(text: 'ELF');
		out:writeU8(v: 2); # EI_CLASS = ELFCLASS64
		out:writeU8(v: 1); # EI_DATA = ELFDATA2LSB
		out:writeU8(v: 1); # EI_VERSION = EV_CURRENT
		out:writeZeros(count: 9);
		out:writeU16(v: 2); # e_type = ET_EXEC
		out:writeU16(v: 62); # e_machine = EM_X86_64
		out:writeI32(v: 1); # e_version = EV_CURRENT
		out:writeU64(v: entryVaddr); # e_entry
		out:writeU64(v: 64); # e_phoff
		out:writeU64(v: 0); # e_shoff
		out:writeI32(v: 0); # e_flags
		out:writeU16(v: 64); # e_ehsize
		out:writeU16(v: 56); # e_phentsize
		out:writeU16(v: 1); # e_phnum
		out:writeU16(v: 0); # e_shentsize
		out:writeU16(v: 0); # e_shnum
		out:writeU16(v: 0); # e_shstrndx

		# 56-byte PT_LOAD program header (R|W|X)
		out:writeI32(v: 1); # p_type = PT_LOAD
		out:writeI32(v: 7); # p_flags = PF_R | PF_W | PF_X
		out:writeU64(v: 0); # p_offset
		out:writeU64(v: Elf64Writer:BASE_VADDR); # p_vaddr
		out:writeU64(v: Elf64Writer:BASE_VADDR); # p_paddr
		out:writeU64(v: fileSize); # p_filesz
		out:writeU64(v: memSize); # p_memsz
		out:writeU64(v: 0x1000); # p_align

		# Pad to CODE_OFFSET (0x80)
		out:writeZeros(count: Elf64Writer:CODE_OFFSET - out:length());
		out:writeBuf(other: textBuf);
		out:writeZeros(count: padRodata);
		out:writeBuf(other: rodata);
		out:writeZeros(count: padData);
		out:writeBuf(other: data);
		return out;
	}
}
