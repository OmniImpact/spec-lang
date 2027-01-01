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
	held Int is HEAP_BYTES: 0x100000;

	ByteBuf is rodata: ();
	ByteBuf is data: ();
	Map of Int is runtimeOffsets: Map();
	Int is startOffset: 0;
	Int is nlVaddr: 0;
	Int is linuxStrVaddr: 0;
	Int is argcVaddr: 0;
	Int is argvVaddr: 0;
	Int is heapPtrVaddr: 0;
	Int is heapBaseOffset: 0;

	## Adds a NUL-terminated byte string to `.rodata` and returns its offset within `.rodata`.
	Function of Int is addRodataCstr(String is text){
		local Int is off: rodata:length();
		rodata:writeString(text: text, nulTerminate: true);
		return off;
	}

	## Reserves 8-byte aligned space in `.rodata` for a 16-byte Spec `String` header (`{ ptr, len }`).
	Function of Int is reserveStringHeader(){
		rodata:alignTo(alignment: 8);
		local Int is off: rodata:length();
		rodata:writeZeros(count: 16);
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
		Int is heapPtrSlotVaddr,
		Int is nlByteVaddr,
		Int is osNameVaddr
	){
		argcVaddr: argcSlotVaddr;
		argvVaddr: argvSlotVaddr;
		heapPtrVaddr: heapPtrSlotVaddr;
		nlVaddr: nlByteVaddr;
		linuxStrVaddr: osNameVaddr;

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

		# __spec_mem_realloc(rdi=ptr, rsi=bytes) -> bump alloc new block and copy `bytes` bytes
		runtimeOffsets:set(key: '__spec_mem_realloc', value: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: heapPtrVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 7);
		enc:addRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -8);
		enc:andRR(dst: X64Encoder:R8, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:R8);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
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

		# __spec_mem_str_from_bytes(rdi=srcAddr, rsi=len) -> rax (SpecBuf { data, len, cap, ... })
		runtimeOffsets:set(key: '__spec_mem_str_from_bytes', value: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: heapPtrVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRR(dst: X64Encoder:R8, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:RCX, imm: 64);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R9, src: X64Encoder:RAX);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 8);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -8);
		enc:andRR(dst: X64Encoder:R11, src: X64Encoder:RCX);
		enc:addRR(dst: X64Encoder:RAX, src: X64Encoder:R11);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RAX);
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

		# _specnative_sys_write(rdi=fd, rsi=buf, rdx=len) -> rax (Linux syscall 1)
		local Int is sysWriteOff: enc:pos();
		local Int is sysWriteVaddr: Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET + sysWriteOff;
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:syscall();
		enc:ret();

		# spec_rt_dynlib_open(rdi=name) -> fake handle 1 (static syscall bridge)
		runtimeOffsets:set(key: 'spec_rt_dynlib_open', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 1);
		enc:ret();

		# spec_rt_dynlib_sym(rdi=handle, rsi=nameCstr) -> resolves "write" to _specnative_sys_write
		runtimeOffsets:set(key: 'spec_rt_dynlib_sym', value: enc:pos());
		enc:testRR(lhs: X64Encoder:RSI, rhs: X64Encoder:RSI);
		local Int is dsMiss0: enc:jeRel32Placeholder();
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 119); # 'w'
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is dsMiss1: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R8, imm: 1);
		enc:addRR(dst: X64Encoder:RSI, src: X64Encoder:R8);
		enc:loadU8(dst: X64Encoder:RAX, base: X64Encoder:RSI);
		enc:movRI64(dst: X64Encoder:RCX, imm: 114); # 'r'
		enc:cmpRR(lhs: X64Encoder:RAX, rhs: X64Encoder:RCX);
		local Int is dsMiss2: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:RAX, imm: sysWriteVaddr);
		enc:ret();
		enc:patchRel32(patchPos: dsMiss0, targetPos: enc:pos());
		enc:patchRel32(patchPos: dsMiss1, targetPos: enc:pos());
		enc:patchRel32(patchPos: dsMiss2, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# __spec_mem_tls_set_i64(rdi=slot, rsi=val) (slots 12=argc, 13=argv)
		runtimeOffsets:set(key: '__spec_mem_tls_set_i64', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 12);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is s12: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R10, imm: argcVaddr);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RSI);
		enc:ret();
		enc:patchRel32(patchPos: s12, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 13);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is s13: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R10, imm: argvVaddr);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:RSI);
		enc:patchRel32(patchPos: s13, targetPos: enc:pos());
		enc:ret();

		# __spec_mem_tls_get_i64(rdi=slot) -> rax (slots 12=argc, 13=argv)
		runtimeOffsets:set(key: '__spec_mem_tls_get_i64', value: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 12);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is g12: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R10, imm: argcVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();
		enc:patchRel32(patchPos: g12, targetPos: enc:pos());
		enc:movRI64(dst: X64Encoder:RAX, imm: 13);
		enc:cmpRR(lhs: X64Encoder:RDI, rhs: X64Encoder:RAX);
		local Int is g13: enc:jneRel32Placeholder();
		enc:movRI64(dst: X64Encoder:R10, imm: argvVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:ret();
		enc:patchRel32(patchPos: g13, targetPos: enc:pos());
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();

		# malloc(rdi=bytes) -> 8-byte aligned bump allocation from zero-filled BSS tail.
		runtimeOffsets:set(key: 'malloc', value: enc:pos());
		runtimeOffsets:set(key: '__spec_mem_alloc', value: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: heapPtrVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 7);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -8);
		enc:andRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RDI);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:ret();

		# No-op stubs for minimal bring-up (free, ARC, pool).
		local Int is noopOff: enc:pos();
		enc:xorRR(dst: X64Encoder:RAX, src: X64Encoder:RAX);
		enc:ret();
		runtimeOffsets:set(key: 'free', value: noopOff);
		runtimeOffsets:set(key: '__spec_mem_free', value: noopOff);
		runtimeOffsets:set(key: 'spec_arc_retain', value: noopOff);
		runtimeOffsets:set(key: 'spec_arc_release', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_retain', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_release', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_check_closure_arity', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_frame', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_release_to', value: noopOff);
		runtimeOffsets:set(key: 'spec_pool_release_to_transfer', value: noopOff);
		runtimeOffsets:set(key: 'spec_claim_pool', value: noopOff);
		runtimeOffsets:set(key: 'spec_drain_async_tasks', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_mark_immortal', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_wake_word', value: noopOff);
		runtimeOffsets:set(key: 'spec_rt_wait_word', value: noopOff);
		runtimeOffsets:set(key: '__spec_fmt_i64_into', value: noopOff);
		runtimeOffsets:set(key: 'spec_alloc_obj', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_alloc', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_alloc_acyclic', value: enc:pos());
		# spec_alloc_obj(rdi=size, rsi=destroyFn) -> bump alloc size bytes.
		enc:movRI64(dst: X64Encoder:R10, imm: heapPtrVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRI64(dst: X64Encoder:RCX, imm: 7);
		enc:addRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:movRI64(dst: X64Encoder:RCX, imm: -8);
		enc:andRR(dst: X64Encoder:RDI, src: X64Encoder:RCX);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:RDI);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:ret();

		# spec_rt_closure_new_arity(rdi=fn, rsi=env, rdx=destroy_env, rcx=arity) -> rax
		runtimeOffsets:set(key: 'spec_rt_closure_new_arity', value: enc:pos());
		runtimeOffsets:set(key: 'spec_rt_closure_new', value: enc:pos());
		enc:movRI64(dst: X64Encoder:R10, imm: heapPtrVaddr);
		enc:loadMem(dst: X64Encoder:RAX, base: X64Encoder:R10, disp: 0);
		enc:movRR(dst: X64Encoder:R11, src: X64Encoder:RAX);
		enc:movRI64(dst: X64Encoder:R8, imm: 32);
		enc:addRR(dst: X64Encoder:R11, src: X64Encoder:R8);
		enc:storeMem(base: X64Encoder:R10, disp: 0, src: X64Encoder:R11);
		enc:storeMem(base: X64Encoder:RAX, disp: 0, src: X64Encoder:RDI);
		enc:storeMem(base: X64Encoder:RAX, disp: 8, src: X64Encoder:RSI);
		enc:storeMem(base: X64Encoder:RAX, disp: 16, src: X64Encoder:RDX);
		enc:storeMem(base: X64Encoder:RAX, disp: 24, src: X64Encoder:RCX);
		enc:ret();

		return mainCallPatch;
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
		local Int is memSize: fileSize + Elf64Writer:HEAP_BYTES;
		heapBaseOffset: dataOff;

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
