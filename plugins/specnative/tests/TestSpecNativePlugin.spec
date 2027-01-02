#! specunit: suite
#! Unit tests for [SpecNativePlugin] capability checks, fallback to [SpecLlvmPlugin],
#! [ByteBuf], and [Elf64Writer] ELF64 executable header generation.

Class of SpecUnitTest is TestSpecNativePlugin{
	replace [String] is namespace: ['tests', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrModule, IrType]],
		['base', 'compiler', 'plugin', BackendRegistry],
		['base', 'plugin', 'specllvm', SpecLlvmPlugin],
		['base', 'plugin', 'specnative', [ByteBuf, Elf64DebugEmitter, Elf64Writer, LoweredChunk, NativeBlockLayoutPass, NativeChunkCodec, NativeFnPlan, NativeLeafFramePass, NativeLoopAndColdPass, NativePipeline, SpecNativeLowerer, SpecNativePlugin, SymDataReloc, SymReloc, X64Encoder, X64Features, X64RegAlloc]],
		['base', 'struct', Array],
		['base', 'sys', as File()],
		['base', 'sys', 'thread', ThreadScope]
	];

	replace [Str] is testGroup: ['plugins', 'specnative'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testSupportsLinuxDevAndDebug(){
		local SpecNativePlugin is native: ();
		Assert:areEqualString('specnative', native:name());
		Assert:isTrue(native:description():length() > 0);
		Assert:isTrue(native:supports(targetOs: 'linux', buildMode: 'dev'));
		Assert:isTrue(native:supports(targetOs: 'linux', buildMode: 'debug'));
		Assert:isFalse(native:supports(targetOs: 'linux', buildMode: 'release'));
		Assert:isFalse(native:supports(targetOs: 'macos', buildMode: 'dev'));
		Assert:isFalse(native:supports(targetOs: 'windows', buildMode: 'dev'));
	}

	Function is testFallbackToSpecLlvmForUnsupportedTargets(){
		local BackendRegistry is reg: BackendRegistry:empty();
		reg:register(plugin: SpecNativePlugin());
		reg:register(plugin: SpecLlvmPlugin());

		local Array of String is order: Array(['specnative', 'specllvm']);
		Assert:areEqualInt(0, reg:findFirstSupportedIndex(order: order, targetOs: 'linux', buildMode: 'dev'));
		Assert:areEqualInt(0, reg:findFirstSupportedIndex(order: order, targetOs: 'linux', buildMode: 'debug'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'macos', buildMode: 'dev'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'linux', buildMode: 'release'));
		Assert:areEqualInt(1, reg:findFirstSupportedIndex(order: order, targetOs: 'windows', buildMode: 'debug'));

		local Array of String is onlyNative: Array(['specnative']);
		Assert:areEqualInt(-1, reg:findFirstSupportedIndex(order: onlyNative, targetOs: 'linux', buildMode: 'release'));
	}

	Function is testElf64DebugSectionsAndSymtab(){
		local ByteBuf is text: ();
		text:writeU8(v: 0xC3); # ret
		local Elf64DebugEmitter is dbg: ();
		local Int is fid: dbg:internFile(path: 'Sample.spec');
		local Int is sub: dbg:beginSubprogram(name: 'Sample_run', fileId: fid, line: 5, startOff: 0);
		dbg:addLine(codeOff: 0, fileId: fid, line: 6, col: 3);
		dbg:addSubprogramVar(subIdx: sub, name: 'x', rbpDisp: -8, irType: IrType:I64, line: 6, isParam: false);
		dbg:endSubprogram(subIdx: sub, endOff: 1);
		dbg:addFuncSymbol(name: 'Sample_run', startOff: 0, size: 1);

		local ByteBuf is symtab: ();
		local ByteBuf is strtab: ();
		dbg:buildSymtab(textVaddr: 0x400080, textSectionIdx: 1, symtabOut: symtab, strtabOut: strtab);
		local ByteBuf is abbrev: ();
		local ByteBuf is info: ();
		local ByteBuf is dbgStr: ();
		dbg:buildDebugInfo(textVaddr: 0x400080, textLen: 1, compDir: '.', mainFile: 'Sample.spec', abbrevOut: abbrev, infoOut: info, strOut: dbgStr);
		local ByteBuf is lineBuf: dbg:buildDebugLine(textVaddr: 0x400080, textLen: 1);

		local Elf64Writer is writer: ();
		writer:addExtraSection(name: '.symtab', shType: 2, shLink: 5, shInfo: 1, shAlign: 8, shEntSize: 24, payload: symtab);
		writer:addExtraSection(name: '.strtab', shType: 3, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: strtab);
		writer:addExtraSection(name: '.debug_abbrev', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: abbrev);
		writer:addExtraSection(name: '.debug_info', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: info);
		writer:addExtraSection(name: '.debug_line', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: lineBuf);
		writer:addExtraSection(name: '.debug_str', shType: 1, shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0, payload: dbgStr);

		local ByteBuf is exe: writer:buildExecutable(textBuf: text, entryCodeOffset: 0);
		Assert:areEqualInt(64, exe:byteAt(index: 58)); # e_shentsize = 64
		Assert:areEqualInt(11, exe:byteAt(index: 60)); # e_shnum = 11
		Assert:areEqualInt(10, exe:byteAt(index: 62)); # e_shstrndx = 10
		Assert:areEqualInt(48, symtab:length());       # 2 entries * 24 bytes
		Assert:isTrue(lineBuf:length() > 20);
		Assert:isTrue(info:length() > 30);
	}

	Function is testElf64ExecutableMagicAndHeader(){
		local ByteBuf is text: ();
		text:writeU8(v: 0xC3); # ret
		local Elf64Writer is writer: ();
		local ByteBuf is exe: writer:buildExecutable(textBuf: text, entryCodeOffset: 0);
		Assert:isTrue(exe:length() >= 129);
		Assert:areEqualInt(0x7F, exe:byteAt(index: 0));
		Assert:areEqualInt(69, exe:byteAt(index: 1)); # 'E'
		Assert:areEqualInt(76, exe:byteAt(index: 2)); # 'L'
		Assert:areEqualInt(70, exe:byteAt(index: 3)); # 'F'
		Assert:areEqualInt(2, exe:byteAt(index: 4)); # ELFCLASS64
		Assert:areEqualInt(2, exe:byteAt(index: 16)); # ET_EXEC
		Assert:areEqualInt(62, exe:byteAt(index: 18)); # EM_X86_64
	}

	Function is testX64FeaturesTiers(){
		local X64Features is port: X64Features:fromCpuMode(mode: '');
		Assert:isTrue(port:useRuntimeDispatch);
		Assert:areEqualInt(X64Features:V1_MASK, port:staticMask);
		Assert:areEqualInt(X64Features:ALL_MASK, port:runtimeCeilingMask);

		local X64Features is v1: X64Features:fromCpuMode(mode: 'x86-64-v1');
		Assert:isFalse(v1:useRuntimeDispatch);
		Assert:isTrue(v1:hasStatic(bits: X64Features:SSE2));
		Assert:isFalse(v1:allowsV3());
		Assert:isFalse(v1:allowsV4());

		local X64Features is v3: X64Features:fromCpuMode(mode: 'x86-64-v3');
		Assert:isFalse(v3:useRuntimeDispatch);
		Assert:isTrue(v3:hasStaticV3());
		Assert:isFalse(v3:allowsV4());

		local X64Features is v4: X64Features:fromCpuMode(mode: 'x86-64-v4');
		Assert:isFalse(v4:useRuntimeDispatch);
		Assert:isTrue(v4:hasStaticV3());
		Assert:isTrue(v4:hasStaticV4());

		local X64Features is nat: X64Features:fromCpuMode(mode: 'native');
		Assert:isFalse(nat:useRuntimeDispatch);
		Assert:isTrue(nat:hasStatic(bits: X64Features:SSE2));
	}

	Function is testNativePipelineOrderAndLeafXmmRegAlloc(){
		local NativePipeline is pipe: ();
		pipe:register(pass: NativeLeafFramePass());
		pipe:register(pass: NativeBlockLayoutPass());
		pipe:register(pass: X64RegAlloc());
		pipe:register(pass: NativeLoopAndColdPass());

		Assert:areEqualString('native-loop-cold, x64-regalloc, native-block-layout, native-leaf-frame', pipe:passNames());

		# Build a pure leaf F64 loop function: sum = 0.0; while (i < n) { sum += x; i++; }
		local IrFunction is fn: (name: 'leafSum', retType: IrType:F64);
		fn:addParam(name: '%n', ty: IrType:I64);
		fn:addParam(name: '%x', ty: IrType:F64);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		entry:append(inst: IrInst:Alloca(slot: '%sum', ty: IrType:F64));
		entry:append(inst: IrInst:Alloca(slot: '%i', ty: IrType:I64));
		entry:append(inst: IrInst:ConstFloat(dst: '%z', text: '0.0'));
		entry:append(inst: IrInst:Store(slot: '%sum', val: '%z', ty: IrType:F64));
		entry:append(inst: IrInst:ConstInt(dst: '%zi', value: 0));
		entry:append(inst: IrInst:Store(slot: '%i', val: '%zi', ty: IrType:I64));
		entry:append(inst: IrInst:Br(target: 'loop'));

		local IrBlock is lp: fn:addBlock(label: 'loop');
		lp:append(inst: IrInst:Load(dst: '%iv', slot: '%i', ty: IrType:I64));
		lp:append(inst: IrInst:Cmp(dst: '%c', op: '<', lhs: '%iv', rhs: '%n', ty: IrType:I64));
		lp:append(inst: IrInst:CondBr(cond: '%c', thenLabel: 'body', elseLabel: 'done'));

		local IrBlock is body: fn:addBlock(label: 'body');
		body:append(inst: IrInst:Load(dst: '%sv', slot: '%sum', ty: IrType:F64));
		body:append(inst: IrInst:BinOp(dst: '%sv2', op: '+', lhs: '%sv', rhs: '%x', ty: IrType:F64));
		body:append(inst: IrInst:Store(slot: '%sum', val: '%sv2', ty: IrType:F64));
		body:append(inst: IrInst:ConstInt(dst: '%one', value: 1));
		body:append(inst: IrInst:BinOp(dst: '%iv2', op: '+', lhs: '%iv', rhs: '%one', ty: IrType:I64));
		body:append(inst: IrInst:Store(slot: '%i', val: '%iv2', ty: IrType:I64));
		body:append(inst: IrInst:Br(target: 'loop'));

		local IrBlock is done: fn:addBlock(label: 'done');
		done:append(inst: IrInst:Load(dst: '%res', slot: '%sum', ty: IrType:F64));
		done:append(inst: IrInst:Ret(hasVal: true, val: '%res', ty: IrType:F64));

		local NativeFnPlan is plan: pipe:planFunction(fn: fn, debugMode: false);
		Assert:isTrue(plan:isLeaf);
		Assert:areEqualInt(0, plan:blockLoopDepths:get(index: 0, default: -1));
		Assert:areEqualInt(1, plan:blockLoopDepths:get(index: 1, default: -1));
		Assert:areEqualInt(1, plan:blockLoopDepths:get(index: 2, default: -1));
		Assert:isTrue(plan:allocaRegs:has(key: '%i'));
		Assert:isTrue(plan:xmmRegs:has(key: '%sum'));
	}

	Function is testColdBlockLayoutAndFramelessLeaf(){
		local NativePipeline is pipe: ();
		pipe:register(pass: NativeLoopAndColdPass());
		pipe:register(pass: X64RegAlloc());
		pipe:register(pass: NativeBlockLayoutPass());
		pipe:register(pass: NativeLeafFramePass());

		# Function with cold panic block in the middle -> layout moves it to tail
		local IrFunction is fn: (name: 'checkedAdd', retType: IrType:I64);
		fn:addParam(name: '%a', ty: IrType:I64);
		local IrBlock is b0: fn:addBlock(label: 'entry');
		b0:append(inst: IrInst:ConstInt(dst: '%z', value: 0));
		b0:append(inst: IrInst:Cmp(dst: '%neg', op: '<', lhs: '%a', rhs: '%z', ty: IrType:I64));
		b0:append(inst: IrInst:CondBr(cond: '%neg', thenLabel: 'fail', elseLabel: 'ok'));

		local IrBlock is b1: fn:addBlock(label: 'fail');
		b1:append(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_panic', argTypes: [IrType:Ptr], args: ['null']));
		b1:append(inst: IrInst:Ret(hasVal: true, val: '%z', ty: IrType:I64));

		local IrBlock is b2: fn:addBlock(label: 'ok');
		b2:append(inst: IrInst:Ret(hasVal: true, val: '%a', ty: IrType:I64));

		local NativeFnPlan is p1: pipe:planFunction(fn: fn, debugMode: false);
		Assert:isTrue(p1:isLeaf);
		Assert:isTrue(p1:hasAnyCall);
		Assert:isFalse(p1:isFramelessLeaf);
		Assert:isTrue(p1:blockIsCold:get(index: 1, default: false));
		Assert:areEqualInt(0, p1:blockOrder:get(index: 0, default: -1));
		Assert:areEqualInt(2, p1:blockOrder:get(index: 1, default: -1));
		Assert:areEqualInt(1, p1:blockOrder:get(index: 2, default: -1));

		# Pure zero-slot leaf function returning a constant -> isFramelessLeaf = true
		local IrFunction is leafFn: (name: 'const42', retType: IrType:I64);
		local IrBlock is lb: leafFn:addBlock(label: 'entry');
		lb:append(inst: IrInst:ConstInt(dst: '%c', value: 42));
		lb:append(inst: IrInst:Ret(hasVal: true, val: '%c', ty: IrType:I64));

		local NativeFnPlan is p2: pipe:planFunction(fn: leafFn, debugMode: false);
		Assert:isTrue(p2:isLeaf);
		Assert:isTrue(p2:isFramelessLeaf);
	}

	Function is testOptLevelZeroVsOneLowering(){
		local IrModule is mod: ();
		local IrFunction is mainFn: (name: 'main', retType: IrType:I64);
		local IrBlock is entry: mainFn:addBlock(label: 'entry');
		entry:append(inst: IrInst:Alloca(slot: '%x', ty: IrType:I64));
		entry:append(inst: IrInst:ConstInt(dst: '%c1', value: 10));
		entry:append(inst: IrInst:Store(slot: '%x', val: '%c1', ty: IrType:I64));
		entry:append(inst: IrInst:Load(dst: '%v', slot: '%x', ty: IrType:I64));
		entry:append(inst: IrInst:ConstInt(dst: '%c2', value: 32));
		entry:append(inst: IrInst:BinOp(dst: '%sum', op: '+', lhs: '%v', rhs: '%c2', ty: IrType:I64));
		entry:append(inst: IrInst:Ret(hasVal: true, val: '%sum', ty: IrType:I64));
		mod:addFunction(fn: mainFn);

		local SpecNativeLowerer is low0: ();
		local ByteBuf is exe0: low0:buildExecutable(mod: mod, optLevel: 0);
		Assert:isTrue(exe0:length() > 128);
		Assert:areEqualInt(0x7F, exe0:byteAt(index: 0));

		local SpecNativeLowerer is low1: ();
		local ByteBuf is exe1: low1:buildExecutable(mod: mod, optLevel: 1);
		Assert:isTrue(exe1:length() > 128);
		Assert:areEqualInt(0x7F, exe1:byteAt(index: 0));
		Assert:isTrue(exe1:length() <= exe0:length());
	}

	Function is testIntervalRegReuseAndLeafZeroSaveRegs(){
		local NativePipeline is pipe: ();
		pipe:register(pass: NativeLoopAndColdPass());
		pipe:register(pass: X64RegAlloc());
		pipe:register(pass: NativeBlockLayoutPass());
		pipe:register(pass: NativeLeafFramePass());

		# Leaf function with 2 hot locals -> assigned zero-save R11/R9, usedRegs stays empty
		local IrFunction is leafFn: (name: 'leafTwoLocals', retType: IrType:I64);
		leafFn:addParam(name: '%a', ty: IrType:I64);
		local IrBlock is lb: leafFn:addBlock(label: 'entry');
		lb:append(inst: IrInst:Alloca(slot: '%s1', ty: IrType:I64));
		lb:append(inst: IrInst:Store(slot: '%s1', val: '%a', ty: IrType:I64));
		lb:append(inst: IrInst:Load(dst: '%v1', slot: '%s1', ty: IrType:I64));
		lb:append(inst: IrInst:BinOp(dst: '%v2', op: '+', lhs: '%v1', rhs: '%a', ty: IrType:I64));
		lb:append(inst: IrInst:Store(slot: '%s1', val: '%v2', ty: IrType:I64));
		lb:append(inst: IrInst:Load(dst: '%v3', slot: '%s1', ty: IrType:I64));
		lb:append(inst: IrInst:Ret(hasVal: true, val: '%v3', ty: IrType:I64));

		local NativeFnPlan is lp: pipe:planFunction(fn: leafFn, debugMode: false);
		Assert:isTrue(lp:isLeaf);
		Assert:areEqualInt(0, lp:usedRegs:length());
		Assert:isTrue(lp:allocaRegs:has(key: '%s1'));
		Assert:isTrue(lp:leafScratchReserved:length() >= 1);

		# Multi-phase non-leaf function with 6 non-overlapping SSA values -> all 6 fit in <= 5 saved regs
		local IrFunction is seqFn: (name: 'seqPhases', retType: IrType:I64);
		seqFn:addParam(name: '%p', ty: IrType:I64);
		local IrBlock is b0: seqFn:addBlock(label: 'b0');
		b0:append(inst: IrInst:BinOp(dst: '%x0', op: '+', lhs: '%p', rhs: '%p', ty: IrType:I64));
		b0:append(inst: IrInst:BinOp(dst: '%x1', op: '+', lhs: '%x0', rhs: '%x0', ty: IrType:I64));
		b0:append(inst: IrInst:IrCall(dst: '%c0', hasDst: true, retType: IrType:I64, callee: 'ext_f', argTypes: [IrType:I64], args: ['%x1']));
		b0:append(inst: IrInst:BinOp(dst: '%x2', op: '+', lhs: '%x1', rhs: '%c0', ty: IrType:I64));
		b0:append(inst: IrInst:Br(target: 'b1'));

		local IrBlock is b1: seqFn:addBlock(label: 'b1');
		b1:append(inst: IrInst:BinOp(dst: '%y0', op: '+', lhs: '%x2', rhs: '%x2', ty: IrType:I64));
		b1:append(inst: IrInst:BinOp(dst: '%y1', op: '+', lhs: '%y0', rhs: '%y0', ty: IrType:I64));
		b1:append(inst: IrInst:IrCall(dst: '%c1', hasDst: true, retType: IrType:I64, callee: 'ext_f', argTypes: [IrType:I64], args: ['%y1']));
		b1:append(inst: IrInst:BinOp(dst: '%y2', op: '+', lhs: '%y1', rhs: '%c1', ty: IrType:I64));
		b1:append(inst: IrInst:Br(target: 'b2'));

		local IrBlock is b2: seqFn:addBlock(label: 'b2');
		b2:append(inst: IrInst:BinOp(dst: '%z0', op: '+', lhs: '%y2', rhs: '%y2', ty: IrType:I64));
		b2:append(inst: IrInst:BinOp(dst: '%z1', op: '+', lhs: '%z0', rhs: '%z0', ty: IrType:I64));
		b2:append(inst: IrInst:Ret(hasVal: true, val: '%z1', ty: IrType:I64));

		local NativeFnPlan is sp: pipe:planFunction(fn: seqFn, debugMode: false);
		Assert:isFalse(sp:isLeaf);
		Assert:isTrue(sp:usedRegs:length() <= 5);
		Assert:isTrue(sp:ssaRegs:length() >= 6);
	}

	Function is testX64SibAndRegMemEncodings(){
		local X64Encoder is enc: ();
		# mov rax, [r13 + rcx*8 + 0] -> base=R13 (b7==5) requires disp8=0: 49 8B 44 CD 00
		enc:loadMemSib(dst: X64Encoder:RAX, base: X64Encoder:R13, index: X64Encoder:RCX, scaleBits: 3, disp: 0);
		Assert:areEqualInt(5, enc:pos());
		Assert:areEqualInt(0x49, enc:code:byteAt(index: 0));
		Assert:areEqualInt(0x8B, enc:code:byteAt(index: 1));
		Assert:areEqualInt(0x44, enc:code:byteAt(index: 2));
		Assert:areEqualInt(0xCD, enc:code:byteAt(index: 3));
		Assert:areEqualInt(0x00, enc:code:byteAt(index: 4));

		# movzx r8, byte [r10 + rcx] -> 4D 0F B6 04 0A
		local Int is p1: enc:pos();
		enc:loadU8Sib(dst: X64Encoder:R8, base: X64Encoder:R10, index: X64Encoder:RCX, disp: 0);
		Assert:areEqualInt(5, enc:pos() - p1);
		Assert:areEqualInt(0x4D, enc:code:byteAt(index: p1));
		Assert:areEqualInt(0x0F, enc:code:byteAt(index: p1 + 1));
		Assert:areEqualInt(0xB6, enc:code:byteAt(index: p1 + 2));
		Assert:areEqualInt(0x04, enc:code:byteAt(index: p1 + 3));
		Assert:areEqualInt(0x0A, enc:code:byteAt(index: p1 + 4));

		# cmp rax, qword [rbp - 8] -> 48 3B 45 F8
		local Int is p2: enc:pos();
		enc:aluRegMem(opcode: 0x3B, dst: X64Encoder:RAX, base: X64Encoder:RBP, disp: -8);
		Assert:areEqualInt(4, enc:pos() - p2);
		Assert:areEqualInt(0x48, enc:code:byteAt(index: p2));
		Assert:areEqualInt(0x3B, enc:code:byteAt(index: p2 + 1));
		Assert:areEqualInt(0x45, enc:code:byteAt(index: p2 + 2));
		Assert:areEqualInt(0xF8, enc:code:byteAt(index: p2 + 3));
	}

	Function is testNativeChunkCodecRoundTrip(){
		local ByteBuf is code: ();
		code:writeU8(v: 0x55);
		code:writeU8(v: 0xC3);
		local LoweredChunk is src: (code: code);
		src:fnNames:add(item: 'Foo_bar');
		src:fnRelOffsets:add(item: 0);
		src:stringPool:add(item: 'hello_nc');
		src:callRelocs:add(item: SymReloc(patchPos: 1, name: 'callee_fn'));
		src:symDataRelocs:add(item: SymDataReloc(patchPos: 0, kind: SymDataReloc:STR_HDR, bits: 0));
		src:symDataRelocs:add(item: SymDataReloc(patchPos: 1, kind: SymDataReloc:SYM, name: '@.vtable.Foo'));
		src:symDataRelocs:add(item: SymDataReloc(patchPos: 2, kind: SymDataReloc:TLS_SLOT, bits: 32));

		local String is blob: NativeChunkCodec:encodeChunk(chunk: src, optLevel: 1, cpuTier: 3);
		Assert:isTrue(blob:byteLength() > 16);

		local LoweredChunk is dec: NativeChunkCodec:decodeChunk(data: blob, expectedOptLevel: 1, expectedCpuTier: 3);
		Assert:areEqualInt(2, dec:code:length());
		Assert:areEqualInt(0x55, dec:code:byteAt(index: 0));
		Assert:areEqualInt(1, dec:fnNames:length());
		Assert:areEqualString('Foo_bar', dec:fnNames:get(index: 0, default: ''));
		Assert:areEqualInt(1, dec:stringPool:length());
		Assert:areEqualString('hello_nc', dec:stringPool:get(index: 0, default: ''));
		Assert:areEqualInt(1, dec:callRelocs:length());
		Assert:areEqualInt(3, dec:symDataRelocs:length());
		Assert:areEqualString('@.vtable.Foo', dec:symDataRelocs:get(index: 1):name);
		Assert:areEqualInt(32, dec:symDataRelocs:get(index: 2):bits);

		# Opt-level / CPU-tier mismatch must reject cleanly with an empty chunk
		local LoweredChunk is badOpt: NativeChunkCodec:decodeChunk(data: blob, expectedOptLevel: 0, expectedCpuTier: 3);
		Assert:areEqualInt(0, badOpt:fnNames:length());
		local LoweredChunk is badCpu: NativeChunkCodec:decodeChunk(data: blob, expectedOptLevel: 1, expectedCpuTier: 1);
		Assert:areEqualInt(0, badCpu:fnNames:length());
	}

	Function is testIncrementalNativeChunkCacheScoped(){
		local String is chunkPath: '/tmp/specnative_test_lib_chunk.specnc';
		local IrModule is coldMod: ();
		coldMod:stringLiterals:push(item: 'cached_hello');

		local IrFunction is libFn: (name: 'Lib_getMsg', retType: IrType:Ptr);
		local IrBlock is lb: libFn:addBlock(label: 'entry');
		lb:append(inst: IrInst:GlobalAddr(dst: '%s', globalName: '.str.0'));
		lb:append(inst: IrInst:Ret(hasVal: true, val: '%s', ty: IrType:Ptr));
		coldMod:addFunction(fn: libFn);

		local IrFunction is mainFn: (name: 'main', retType: IrType:I64);
		local IrBlock is mb: mainFn:addBlock(label: 'entry');
		mb:append(inst: IrInst:IrCall(dst: '%m', hasDst: true, retType: IrType:Ptr, callee: 'Lib_getMsg', argTypes: [], args: []));
		mb:append(inst: IrInst:Ret(hasVal: true, val: '0', ty: IrType:I64));
		coldMod:addFunction(fn: mainFn);

		local SpecNativeLowerer is coldLow: ();
		local SpecNativeLowerer is warmLow: ();
		local Array of ByteBuf is results: ();
		ThreadScope:open(body: local Function(ThreadScope is scope){
			local Array of String is pendPaths: ();
			pendPaths:add(item: chunkPath);
			local Array of String is libFns: ();
			libFns:add(item: 'Lib_getMsg');
			results:add(item: coldLow:buildExecutableScoped(
				mod: coldMod,
				features: X64Features(),
				scope: scope,
				threads: 1,
				optLevel: 1,
				pendingChunkPaths: pendPaths,
				pendingChunkFnNames: [libFns]
			));
			if { coldLow:savedChunkBlobs:length() == 1 } then {
				File:fileWrite(path: chunkPath, content: coldLow:savedChunkBlobs:get(index: 0, default: ''));
			}

			# Warm module: ONLY main() — no Lib_getMsg body and no string literal!
			local IrModule is warmMod: ();
			warmMod:addFunction(fn: mainFn);
			local Array of String is cachedPaths: ();
			cachedPaths:add(item: chunkPath);
			results:add(item: warmLow:buildExecutableScoped(
				mod: warmMod,
				features: X64Features(),
				scope: scope,
				threads: 1,
				optLevel: 1,
				cachedChunkPaths: cachedPaths
			));
		});
		File:fileRemove(path: chunkPath);

		Assert:areEqualString('', coldLow:errorMessage);
		Assert:areEqualInt(1, coldLow:savedChunkPaths:length());
		Assert:areEqualString('', warmLow:errorMessage);
		Assert:areEqualInt(2, results:length());
		local ByteBuf is coldElf: results:get(index: 0);
		local ByteBuf is warmElf: results:get(index: 1);
		Assert:isTrue(coldElf:length() > 64);
		Assert:isTrue(warmElf:length() > 64);
		Assert:areEqualInt(0x7F, warmElf:byteAt(index: 0));
		Assert:areEqualInt(0x45, warmElf:byteAt(index: 1));
		Assert:areEqualInt(0x4C, warmElf:byteAt(index: 2));
		Assert:areEqualInt(0x46, warmElf:byteAt(index: 3));
	}

	Function is testX64SseMemOpEncodings(){
		local X64Encoder is enc: ();
		# addsd xmm0, [rbp - 8] -> F2 0F 58 45 F8
		enc:sseScalarOpMem(prefix: 0xF2, op: 0x58, dstXmm: X64Encoder:XMM0, base: X64Encoder:RBP, disp: -8);
		Assert:areEqualInt(5, enc:pos());
		Assert:areEqualInt(0xF2, enc:code:byteAt(index: 0));
		Assert:areEqualInt(0x0F, enc:code:byteAt(index: 1));
		Assert:areEqualInt(0x58, enc:code:byteAt(index: 2));
		Assert:areEqualInt(0x45, enc:code:byteAt(index: 3));
		Assert:areEqualInt(0xF8, enc:code:byteAt(index: 4));

		# mulsd xmm8, [r13 + 0] -> F2 45 0F 59 45 00 (REX.R | REX.B = 0x45, disp8=0 for R13)
		local Int is p1: enc:pos();
		enc:sseScalarOpMem(prefix: 0xF2, op: 0x59, dstXmm: X64Encoder:XMM8, base: X64Encoder:R13, disp: 0);
		Assert:areEqualInt(6, enc:pos() - p1);
		Assert:areEqualInt(0xF2, enc:code:byteAt(index: p1));
		Assert:areEqualInt(0x45, enc:code:byteAt(index: p1 + 1));
		Assert:areEqualInt(0x0F, enc:code:byteAt(index: p1 + 2));
		Assert:areEqualInt(0x59, enc:code:byteAt(index: p1 + 3));
		Assert:areEqualInt(0x45, enc:code:byteAt(index: p1 + 4));
		Assert:areEqualInt(0x00, enc:code:byteAt(index: p1 + 5));

		# subsd xmm2, [r12 + 16] -> F2 41 0F 5C 54 24 10 (REX.B = 0x41, SIB = 0x24)
		local Int is p2: enc:pos();
		enc:sseScalarOpMem(prefix: 0xF2, op: 0x5C, dstXmm: X64Encoder:XMM2, base: X64Encoder:R12, disp: 16);
		Assert:areEqualInt(7, enc:pos() - p2);
		Assert:areEqualInt(0xF2, enc:code:byteAt(index: p2));
		Assert:areEqualInt(0x41, enc:code:byteAt(index: p2 + 1));
		Assert:areEqualInt(0x0F, enc:code:byteAt(index: p2 + 2));
		Assert:areEqualInt(0x5C, enc:code:byteAt(index: p2 + 3));
		Assert:areEqualInt(0x54, enc:code:byteAt(index: p2 + 4));
		Assert:areEqualInt(0x24, enc:code:byteAt(index: p2 + 5));
		Assert:areEqualInt(0x10, enc:code:byteAt(index: p2 + 6));
	}

	Function is testFloatLiveAcrossCallGpPacking(){
		local NativePipeline is pipe: ();
		pipe:register(pass: NativeLoopAndColdPass());
		pipe:register(pass: NativeBlockLayoutPass());
		pipe:register(pass: X64RegAlloc());
		pipe:register(pass: NativeLeafFramePass());

		local IrFunction is fn: (name: 'accAcrossCall', retType: IrType:F64);
		fn:addParam(name: '%dt', ty: IrType:F64);
		local IrBlock is b0: fn:addBlock(label: 'entry');
		b0:append(inst: IrInst:Alloca(slot: '%sum', ty: IrType:F64));
		b0:append(inst: IrInst:Store(slot: '%sum', val: '%dt', ty: IrType:F64));
		b0:append(inst: IrInst:IrCall(dst: '%c0', hasDst: true, retType: IrType:F64, callee: 'ext_fp', argTypes: [], args: []));
		b0:append(inst: IrInst:Load(dst: '%s0', slot: '%sum', ty: IrType:F64));
		b0:append(inst: IrInst:BinOp(dst: '%s1', op: '+', lhs: '%s0', rhs: '%c0', ty: IrType:F64));
		b0:append(inst: IrInst:Store(slot: '%sum', val: '%s1', ty: IrType:F64));
		b0:append(inst: IrInst:Load(dst: '%s2', slot: '%sum', ty: IrType:F64));
		b0:append(inst: IrInst:BinOp(dst: '%s3', op: '+', lhs: '%s2', rhs: '%dt', ty: IrType:F64));
		b0:append(inst: IrInst:Ret(hasVal: true, val: '%s3', ty: IrType:F64));

		local NativeFnPlan is plan: pipe:planFunction(fn: fn, debugMode: false);
		Assert:isFalse(plan:isLeaf);
		Assert:isTrue(plan:allocaRegs:has(key: '%sum'));
		Assert:isTrue(plan:paramRegs:has(key: '%dt'));
	}

	Function is testColdPanicKeepsLeafXmmAllocation(){
		local NativePipeline is pipe: ();
		pipe:register(pass: NativeLoopAndColdPass());
		pipe:register(pass: NativeBlockLayoutPass());
		pipe:register(pass: X64RegAlloc());
		pipe:register(pass: NativeLeafFramePass());

		local IrFunction is fn: (name: 'fpWithBoundsTrap', retType: IrType:F64);
		fn:addParam(name: '%x', ty: IrType:F64);
		fn:addParam(name: '%i', ty: IrType:I64);
		local IrBlock is b0: fn:addBlock(label: 'entry');
		b0:append(inst: IrInst:Alloca(slot: '%acc', ty: IrType:F64));
		b0:append(inst: IrInst:Store(slot: '%acc', val: '%x', ty: IrType:F64));
		b0:append(inst: IrInst:Cmp(dst: '%ok', op: '>=', lhs: '%i', rhs: '0', ty: IrType:I64));
		b0:append(inst: IrInst:CondBr(cond: '%ok', thenLabel: 'hot', elseLabel: 'trap'));

		local IrBlock is bHot: fn:addBlock(label: 'hot');
		bHot:append(inst: IrInst:Load(dst: '%a0', slot: '%acc', ty: IrType:F64));
		bHot:append(inst: IrInst:BinOp(dst: '%a1', op: '*', lhs: '%a0', rhs: '%x', ty: IrType:F64));
		bHot:append(inst: IrInst:Store(slot: '%acc', val: '%a1', ty: IrType:F64));
		bHot:append(inst: IrInst:Load(dst: '%a2', slot: '%acc', ty: IrType:F64));
		bHot:append(inst: IrInst:Ret(hasVal: true, val: '%a2', ty: IrType:F64));

		local IrBlock is bTrap: fn:addBlock(label: 'trap');
		bTrap:append(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_panic', argTypes: [IrType:Ptr], args: ['null']));
		bTrap:append(inst: IrInst:Ret(hasVal: true, val: '0.0', ty: IrType:F64));

		local NativeFnPlan is plan: pipe:planFunction(fn: fn, debugMode: false);
		Assert:isTrue(plan:isLeaf);
		Assert:isTrue(plan:hasAnyCall);
		Assert:isFalse(plan:isFramelessLeaf);
		Assert:isTrue(plan:xmmRegs:has(key: '%acc'));
	}

	Function is testBranchlessDiamondIncAndTailRelease(){
		# 1. Branchless diamond increment: if (x <= 1.0) h++;
		local IrModule is mod: ();
		local IrFunction is fn: (name: 'main', retType: IrType:I64);
		local IrBlock is b0: fn:addBlock(label: 'entry');
		b0:append(inst: IrInst:Alloca(slot: '%h', ty: IrType:I64));
		b0:append(inst: IrInst:Store(slot: '%h', val: '0', ty: IrType:I64));
		b0:append(inst: IrInst:ConstFloat(dst: '%x', text: '0.5'));
		b0:append(inst: IrInst:ConstFloat(dst: '%one', text: '1.0'));
		b0:append(inst: IrInst:Cmp(dst: '%le', op: '<=', lhs: '%x', rhs: '%one', ty: IrType:F64));
		b0:append(inst: IrInst:CondBr(cond: '%le', thenLabel: 'inc', elseLabel: 'done'));

		local IrBlock is bInc: fn:addBlock(label: 'inc');
		bInc:append(inst: IrInst:Load(dst: '%h0', slot: '%h', ty: IrType:I64));
		bInc:append(inst: IrInst:ConstInt(dst: '%c1', value: 1));
		bInc:append(inst: IrInst:BinOp(dst: '%h1', op: '+', lhs: '%h0', rhs: '%c1', ty: IrType:I64));
		bInc:append(inst: IrInst:Store(slot: '%h', val: '%h1', ty: IrType:I64));
		bInc:append(inst: IrInst:Br(target: 'done'));

		local IrBlock is bDone: fn:addBlock(label: 'done');
		bDone:append(inst: IrInst:Load(dst: '%res', slot: '%h', ty: IrType:I64));
		bDone:append(inst: IrInst:Ret(hasVal: true, val: '%res', ty: IrType:I64));
		mod:addFunction(fn: fn);

		# 2. Tail-call Release + Ret(Void)
		local IrFunction is dtor: (name: 'Node_destroy', retType: IrType:Void);
		dtor:addParam(name: '%p', ty: IrType:Ptr);
		local IrBlock is db: dtor:addBlock(label: 'entry');
		db:append(inst: IrInst:Release(val: '%p'));
		db:append(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		mod:addFunction(fn: dtor);

		local SpecNativeLowerer is low: ();
		local ByteBuf is elf: low:buildExecutable(mod: mod, features: X64Features(), optLevel: 1);
		Assert:areEqualString('', low:errorMessage);
		Assert:isTrue(elf:length() > 64);
	}
}
