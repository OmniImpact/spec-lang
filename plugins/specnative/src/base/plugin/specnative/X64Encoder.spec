#! Package base:plugin:specnative
#! Minimal x86-64 machine-code encoder for [SpecNativeLowerer] and [Elf64Writer].
#! Registers use standard hardware encoding:
#!   RAX=0, RCX=1, RDX=2, RBX=3, RSP=4, RBP=5, RSI=6, RDI=7, R8=8..R15=15.

Class is X64Encoder{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', ByteBuf]
	];

	held Int is RAX: 0;
	held Int is RCX: 1;
	held Int is RDX: 2;
	held Int is RBX: 3;
	held Int is RSP: 4;
	held Int is RBP: 5;
	held Int is RSI: 6;
	held Int is RDI: 7;
	held Int is R8: 8;
	held Int is R9: 9;
	held Int is R10: 10;
	held Int is R11: 11;
	held Int is R12: 12;
	held Int is R13: 13;
	held Int is R14: 14;
	held Int is R15: 15;

	held Int is XMM0: 0;
	held Int is XMM1: 1;
	held Int is XMM2: 2;
	held Int is XMM3: 3;
	held Int is XMM4: 4;
	held Int is XMM5: 5;
	held Int is XMM6: 6;
	held Int is XMM7: 7;
	held Int is XMM8: 8;
	held Int is XMM9: 9;
	held Int is XMM10: 10;
	held Int is XMM11: 11;
	held Int is XMM12: 12;
	held Int is XMM13: 13;
	held Int is XMM14: 14;
	held Int is XMM15: 15;

	ByteBuf is code: ();

	## Current byte offset within the emitted code buffer.
	Function of Int is pos(){
		return code:length();
	}

	## Emits a REX prefix (`0x40 | W<<3 | R<<2 | X<<1 | B`).
	Function is rex(Boolean is w, Int is reg, Int is rm){
		local Int is rBit: if({ reg >= 8 }, { 4 }, { 0 });
		local Int is bBit: if({ rm >= 8 }, { 1 }, { 0 });
		local Int is wBit: if({ w }, { 8 }, { 0 });
		local Int is b: 0x40 | wBit | rBit | bBit;
		if { b != 0x40 } then { code:writeU8(v: b); }
	}

	local Function is rex3(Boolean is w, Int is reg, Int is index, Int is rm){
		local Int is rBit: if({ reg >= 8 }, { 4 }, { 0 });
		local Int is xBit: if({ index >= 8 }, { 2 }, { 0 });
		local Int is bBit: if({ rm >= 8 }, { 1 }, { 0 });
		local Int is wBit: if({ w }, { 8 }, { 0 });
		local Int is b: 0x40 | wBit | rBit | xBit | bBit;
		if { b != 0x40 } then { code:writeU8(v: b); }
	}

	## Emits `push reg`.
	Function is push(Int is reg){
		if { reg >= 8 } then { code:writeU8(v: 0x41); }
		code:writeU8(v: 0x50 + (reg & 7));
	}

	## Emits `pop reg`.
	Function is pop(Int is reg){
		if { reg >= 8 } then { code:writeU8(v: 0x41); }
		code:writeU8(v: 0x58 + (reg & 7));
	}

	## Emits `ret`.
	Function is ret(){
		code:writeU8(v: 0xC3);
	}

	## Emits `syscall`.
	Function is syscall(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x05);
	}

	## Emits `mov dst, src` (64-bit; elided when `dst == src`).
	Function is movRR(Int is dst, Int is src){
		if { dst == src } then { return; }
		rex(w: true, reg: src, rm: dst);
		code:writeU8(v: 0x89);
		code:writeU8(v: 0xC0 | ((src & 7) << 3) | (dst & 7));
	}

	## Emits `mov dst, imm64` with a zero placeholder and returns the 8-byte patch offset.
	Function of Int is movRI64Placeholder(Int is dst){
		rex(w: true, reg: 0, rm: dst);
		code:writeU8(v: 0xB8 + (dst & 7));
		local Int is p: code:length();
		code:writeU64(v: 0);
		return p;
	}

	## Emits `sub rsp, imm32` with a zero placeholder and returns the 4-byte patch offset.
	Function of Int is subRspPlaceholder(){
		code:writeU8(v: 0x48);
		code:writeU8(v: 0x81);
		code:writeU8(v: 0xEC);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `lea dst, [rip + rel32]` (7 bytes) with a zero placeholder, returning the 4-byte disp patch offset.
	Function of Int is leaRipRel32Placeholder(Int is dst){
		rex(w: true, reg: dst, rm: 0);
		code:writeU8(v: 0x8D);
		code:writeU8(v: ((dst & 7) << 3) | 5);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `mov dst, imm` using the shortest x86-64 encoding (`xor r32`, `mov r32`, sign-extended `imm32`, or `movabs`).
	Function is movRI64(Int is dst, Int is imm){
		if { imm == 0 } then {
			rex(w: false, reg: dst, rm: dst);
			code:writeU8(v: 0x31);
			code:writeU8(v: 0xC0 | ((dst & 7) << 3) | (dst & 7));
			return;
		}
		if { imm > 0 && imm <= 2147483647 } then {
			rex(w: false, reg: 0, rm: dst);
			code:writeU8(v: 0xB8 + (dst & 7));
			code:writeI32(v: imm);
			return;
		}
		if { imm >= -2147483648 && imm < 0 } then {
			rex(w: true, reg: 0, rm: dst);
			code:writeU8(v: 0xC7);
			code:writeU8(v: 0xC0 | (dst & 7));
			code:writeI32(v: imm);
			return;
		}
		rex(w: true, reg: 0, rm: dst);
		code:writeU8(v: 0xB8 + (dst & 7));
		code:writeU64(v: imm);
	}

	local Function is emitDispModRm(Int is reg, Int is base, Int is disp){
		local Int is b7: base & 7;
		local Int is r3: (reg & 7) << 3;
		if { disp == 0 && b7 != 5 } then {
			code:writeU8(v: r3 | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
		} else if { disp >= -128 && disp <= 127 } then {
			code:writeU8(v: 0x40 | r3 | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
			code:writeU8(v: disp);
		} else {
			code:writeU8(v: 0x80 | r3 | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
			code:writeI32(v: disp);
		}
	}

	## Emits `mov [rbp + disp], src` (64-bit).
	Function is storeRbp(Int is disp, Int is src){
		rex(w: true, reg: src, rm: X64Encoder:RBP);
		code:writeU8(v: 0x89);
		emitDispModRm(reg: src, base: X64Encoder:RBP, disp: disp);
	}

	## Emits `mov dst, [rbp + disp]` (64-bit).
	Function is loadRbp(Int is dst, Int is disp){
		rex(w: true, reg: dst, rm: X64Encoder:RBP);
		code:writeU8(v: 0x8B);
		emitDispModRm(reg: dst, base: X64Encoder:RBP, disp: disp);
	}

	## Emits `lea dst, [rbp + disp]`.
	Function is leaRbp(Int is dst, Int is disp){
		rex(w: true, reg: dst, rm: X64Encoder:RBP);
		code:writeU8(v: 0x8D);
		emitDispModRm(reg: dst, base: X64Encoder:RBP, disp: disp);
	}

	## Emits `lea dst, [base + disp]`.
	Function is leaMem(Int is dst, Int is base, Int is disp){
		if { disp == 0 } then { movRR(dst: dst, src: base); return; }
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x8D);
		emitDispModRm(reg: dst, base: base, disp: disp);
	}

	## Emits `mov dst, [base + disp]` (64-bit).
	Function is loadMem(Int is dst, Int is base, Int is disp){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x8B);
		emitDispModRm(reg: dst, base: base, disp: disp);
	}

	## Emits `mov [base + disp], src` (64-bit).
	Function is storeMem(Int is base, Int is disp, Int is src){
		rex(w: true, reg: src, rm: base);
		code:writeU8(v: 0x89);
		emitDispModRm(reg: src, base: base, disp: disp);
	}

	local Function is emitSibDispModRm(Int is reg, Int is base, Int is index, Int is scaleBits, Int is disp){
		local Int is b7: base & 7;
		local Int is i7: index & 7;
		local Int is r3: (reg & 7) << 3;
		local Int is sib: ((scaleBits & 3) << 6) | (i7 << 3) | b7;
		if { disp == 0 && b7 != 5 } then {
			code:writeU8(v: r3 | 4);
			code:writeU8(v: sib);
		} else if { disp >= -128 && disp <= 127 } then {
			code:writeU8(v: 0x40 | r3 | 4);
			code:writeU8(v: sib);
			code:writeU8(v: disp);
		} else {
			code:writeU8(v: 0x80 | r3 | 4);
			code:writeU8(v: sib);
			code:writeI32(v: disp);
		}
	}

	## Emits `mov dst, [base + index*(1<<scaleBits) + disp]` (64-bit; caller must ensure `index != RSP`).
	Function is loadMemSib(Int is dst, Int is base, Int is index, Int is scaleBits, Int is disp){
		rex3(w: true, reg: dst, index: index, rm: base);
		code:writeU8(v: 0x8B);
		emitSibDispModRm(reg: dst, base: base, index: index, scaleBits: scaleBits, disp: disp);
	}

	## Emits `mov [base + index*(1<<scaleBits) + disp], src` (64-bit; caller must ensure `index != RSP`).
	Function is storeMemSib(Int is base, Int is index, Int is scaleBits, Int is disp, Int is src){
		rex3(w: true, reg: src, index: index, rm: base);
		code:writeU8(v: 0x89);
		emitSibDispModRm(reg: src, base: base, index: index, scaleBits: scaleBits, disp: disp);
	}

	## Emits `movzx dst, byte [base + disp]` (zero-extended 8-bit load into 64-bit register).
	Function is loadU8Disp(Int is dst, Int is base, Int is disp){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xB6);
		emitDispModRm(reg: dst, base: base, disp: disp);
	}

	## Emits `movzx dst, byte [base + index + disp]` (caller must ensure `index != RSP`).
	Function is loadU8Sib(Int is dst, Int is base, Int is index, Int is disp){
		rex3(w: true, reg: dst, index: index, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xB6);
		emitSibDispModRm(reg: dst, base: base, index: index, scaleBits: 0, disp: disp);
	}

	## Emits 64-bit reg-mem ALU/cmp (`opcode`: 0x03=add, 0x0B=or, 0x23=and, 0x2B=sub, 0x33=xor, 0x3B=cmp).
	Function is aluRegMem(Int is opcode, Int is dst, Int is base, Int is disp){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: opcode);
		emitDispModRm(reg: dst, base: base, disp: disp);
	}

	## Emits `mov dst, [base + index*8]` (64-bit; caller must ensure `index != RSP`).
	Function is loadMemSib8(Int is dst, Int is base, Int is index){
		loadMemSib(dst: dst, base: base, index: index, scaleBits: 3, disp: 0);
	}

	## Emits `mov [base + index*8], src` (64-bit; caller must ensure `index != RSP`).
	Function is storeMemSib8(Int is base, Int is index, Int is src){
		storeMemSib(base: base, index: index, scaleBits: 3, disp: 0, src: src);
	}

	## Emits 64-bit ALU/cmp with signed 8-bit or 32-bit immediate (`subOp`: 0=add, 1=or, 4=and, 5=sub, 6=xor, 7=cmp).
	Function is aluRI32(Int is dst, Int is subOp, Int is imm){
		rex(w: true, reg: 0, rm: dst);
		if { imm >= -128 && imm <= 127 } then {
			code:writeU8(v: 0x83);
			code:writeU8(v: 0xC0 | ((subOp & 7) << 3) | (dst & 7));
			code:writeU8(v: imm);
		} else {
			code:writeU8(v: 0x81);
			code:writeU8(v: 0xC0 | ((subOp & 7) << 3) | (dst & 7));
			code:writeI32(v: imm);
		}
	}

	## Emits 64-bit shift by 8-bit immediate (`subOp`: 4=shl, 5=shr, 7=sar).
	Function is shiftImm8(Int is dst, Int is subOp, Int is count){
		rex(w: true, reg: 0, rm: dst);
		code:writeU8(v: 0xC1);
		code:writeU8(v: 0xC0 | ((subOp & 7) << 3) | (dst & 7));
		code:writeU8(v: count & 63);
	}

	## Emits 64-bit `imul dst, src, imm32` (uses 8-bit immediate when `-128..127`).
	Function is imulRRI32(Int is dst, Int is src, Int is imm){
		rex(w: true, reg: dst, rm: src);
		if { imm >= -128 && imm <= 127 } then {
			code:writeU8(v: 0x6B);
			code:writeU8(v: 0xC0 | ((dst & 7) << 3) | (src & 7));
			code:writeU8(v: imm);
		} else {
			code:writeU8(v: 0x69);
			code:writeU8(v: 0xC0 | ((dst & 7) << 3) | (src & 7));
			code:writeI32(v: imm);
		}
	}

	## Emits `jcc rel32` placeholder from a `setcc` condition code (`0x90..0x9F` -> `0x0F 0x80..0x8F`).
	Function of Int is jccRel32Placeholder(Int is cc){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x80 | (cc & 15));
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	local Function is emitIndirectModRm(Int is reg, Int is base){
		local Int is b7: base & 7;
		if { b7 == 5 } then {
			code:writeU8(v: 0x40 | ((reg & 7) << 3) | b7);
			code:writeU8(v: 0);
		} else {
			code:writeU8(v: ((reg & 7) << 3) | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
		}
	}

	## Emits `movzx dst, byte [base]` (zero-extends byte at `[base]` into 64-bit `dst`).
	Function is loadU8(Int is dst, Int is base){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xB6);
		emitIndirectModRm(reg: dst, base: base);
	}

	## Emits `mov [base], src` (8-bit low byte of `src`).
	Function is storeU8(Int is base, Int is src){
		local Int is rBit: if({ src >= 8 }, { 4 }, { 0 });
		local Int is bBit: if({ base >= 8 }, { 1 }, { 0 });
		code:writeU8(v: 0x40 | rBit | bBit);
		code:writeU8(v: 0x88);
		emitIndirectModRm(reg: src, base: base);
	}

	## Emits `mov dst_32, [base]` (zero-extends 32-bit value at `[base]` into 64-bit `dst`).
	Function is loadU32(Int is dst, Int is base){
		rex(w: false, reg: dst, rm: base);
		code:writeU8(v: 0x8B);
		emitIndirectModRm(reg: dst, base: base);
	}

	## Emits `movsxd dst_64, [base]` (sign-extends 32-bit value at `[base]` into 64-bit `dst`).
	Function is loadS32(Int is dst, Int is base){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x63);
		emitIndirectModRm(reg: dst, base: base);
	}

	## Emits `mov [base], src_32` (32-bit store).
	Function is storeU32(Int is base, Int is src){
		rex(w: false, reg: src, rm: base);
		code:writeU8(v: 0x89);
		emitIndirectModRm(reg: src, base: base);
	}

	## Emits `rep stosb`.
	Function is repStosb(){
		code:writeU8(v: 0xF3);
		code:writeU8(v: 0xAA);
	}

	## Emits `sub rsp, imm32`.
	Function is subRsp(Int is imm){
		code:writeU8(v: 0x48);
		code:writeU8(v: 0x81);
		code:writeU8(v: 0xEC);
		code:writeI32(v: imm);
	}

	## Emits `add dst, src` (64-bit).
	Function is addRR(Int is dst, Int is src){
		rex(w: true, reg: src, rm: dst);
		code:writeU8(v: 0x01);
		code:writeU8(v: 0xC0 | ((src & 7) << 3) | (dst & 7));
	}

	## Emits `sub dst, src` (64-bit).
	Function is subRR(Int is dst, Int is src){
		rex(w: true, reg: src, rm: dst);
		code:writeU8(v: 0x29);
		code:writeU8(v: 0xC0 | ((src & 7) << 3) | (dst & 7));
	}

	## Emits `imul dst, src` (64-bit).
	Function is imulRR(Int is dst, Int is src){
		rex(w: true, reg: dst, rm: src);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xAF);
		code:writeU8(v: 0xC0 | ((dst & 7) << 3) | (src & 7));
	}

	## Emits `cqo; idiv src` (quotient in `RAX`, remainder in `RDX`).
	Function is idivR(Int is src){
		code:writeU8(v: 0x48);
		code:writeU8(v: 0x99);
		rex(w: true, reg: 0, rm: src);
		code:writeU8(v: 0xF7);
		code:writeU8(v: 0xF8 | (src & 7));
	}

	## Emits `xor rdx, rdx; div src` (unsigned quotient in `RAX`, remainder in `RDX`).
	Function is udivR(Int is src){
		xorRR(dst: X64Encoder:RDX, src: X64Encoder:RDX);
		rex(w: true, reg: 0, rm: src);
		code:writeU8(v: 0xF7);
		code:writeU8(v: 0xF0 | (src & 7));
	}

	## Emits `and dst, src` (64-bit).
	Function is andRR(Int is dst, Int is src){
		rex(w: true, reg: src, rm: dst);
		code:writeU8(v: 0x21);
		code:writeU8(v: 0xC0 | ((src & 7) << 3) | (dst & 7));
	}

	## Emits `or dst, src` (64-bit).
	Function is orRR(Int is dst, Int is src){
		rex(w: true, reg: src, rm: dst);
		code:writeU8(v: 0x09);
		code:writeU8(v: 0xC0 | ((src & 7) << 3) | (dst & 7));
	}

	## Emits `xor dst, src` (64-bit).
	Function is xorRR(Int is dst, Int is src){
		rex(w: true, reg: src, rm: dst);
		code:writeU8(v: 0x31);
		code:writeU8(v: 0xC0 | ((src & 7) << 3) | (dst & 7));
	}

	## Emits `shl dst, cl` / `shr dst, cl` / `sar dst, cl` (`subOp`: 4=shl, 5=shr, 7=sar).
	Function is shiftCl(Int is dst, Int is subOp){
		rex(w: true, reg: 0, rm: dst);
		code:writeU8(v: 0xD3);
		code:writeU8(v: 0xC0 | ((subOp & 7) << 3) | (dst & 7));
	}

	## Emits `neg dst` (64-bit).
	Function is negR(Int is dst){
		rex(w: true, reg: 0, rm: dst);
		code:writeU8(v: 0xF7);
		code:writeU8(v: 0xD8 | (dst & 7));
	}

	## Emits `cmp lhs, rhs` (64-bit).
	Function is cmpRR(Int is lhs, Int is rhs){
		rex(w: true, reg: rhs, rm: lhs);
		code:writeU8(v: 0x39);
		code:writeU8(v: 0xC0 | ((rhs & 7) << 3) | (lhs & 7));
	}

	## Emits `test lhs, rhs` (64-bit).
	Function is testRR(Int is lhs, Int is rhs){
		rex(w: true, reg: rhs, rm: lhs);
		code:writeU8(v: 0x85);
		code:writeU8(v: 0xC0 | ((rhs & 7) << 3) | (lhs & 7));
	}

	## Emits `setcc al; movzx rax, al` using x86-64 condition code [cc]
	## (`0x94`=e, `0x95`=ne, `0x9C`=l, `0x9E`=le, `0x9F`=g, `0x9D`=ge, `0x92`=b, `0x96`=be, `0x97`=a, `0x93`=ae).
	Function is setccRax(Int is cc){
		code:writeU8(v: 0x0F);
		code:writeU8(v: cc);
		code:writeU8(v: 0xC0);
		code:writeU8(v: 0x48);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xB6);
		code:writeU8(v: 0xC0);
	}

	## Emits `jmp rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jmpRel32Placeholder(){
		code:writeU8(v: 0xE9);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	local Function of Int is emitJccRel32Placeholder(Int is opcode2){
		code:writeU8(v: 0x0F);
		code:writeU8(v: opcode2);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `je rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jeRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x84);
	}

	## Emits `jge rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jgeRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x8D);
	}

	## Emits `jle rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jleRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x8E);
	}

	## Emits `jne rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jneRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x85);
	}

	## Emits `jg rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jgRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x8F);
	}

	## Emits `jl rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jlRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x8C);
	}

	## Emits `ja rel32` (unsigned above) and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jaRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x87);
	}

	## Emits `jbe rel32` (unsigned below or equal) and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jbeRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x86);
	}

	## Emits `jb rel32` (unsigned below) and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jbRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x82);
	}

	## Emits `jae rel32` (unsigned above or equal) and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jaeRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x83);
	}

	## Emits `jp rel32` (parity / unordered NaN) and returns the 4-byte patch offset.
	Function of Int is jpRel32Placeholder(){
		return emitJccRel32Placeholder(opcode2: 0x8A);
	}

	## Emits `call rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is callRel32Placeholder(){
		code:writeU8(v: 0xE8);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `call reg`.
	Function is callR(Int is reg){
		if { reg >= 8 } then { code:writeU8(v: 0x41); }
		code:writeU8(v: 0xFF);
		code:writeU8(v: 0xD0 | (reg & 7));
	}

	## Emits `jmp reg` (indirect tail-jump through 64-bit register).
	Function is jmpR(Int is reg){
		if { reg >= 8 } then { code:writeU8(v: 0x41); }
		code:writeU8(v: 0xFF);
		code:writeU8(v: 0xE0 | (reg & 7));
	}

	## Patches a `rel32` displacement at [patchPos] to jump/call to [targetPos].
	Function is patchRel32(Int is patchPos, Int is targetPos){
		code:patchI32(offset: patchPos, v: targetPos - (patchPos + 4));
	}

	## Emits `inc reg` (64-bit).
	Function is incR(Int is reg){
		rex(w: true, reg: 0, rm: reg);
		code:writeU8(v: 0xFF);
		code:writeU8(v: 0xC0 | (reg & 7));
	}

	## Emits `rep movsb`.
	Function is repMovsb(){
		code:writeU8(v: 0xF3);
		code:writeU8(v: 0xA4);
	}

	## Emits `mfence`.
	Function is mfence(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xAE);
		code:writeU8(v: 0xF0);
	}

	## Emits `cpuid` (reads `EAX`/`ECX`; clobbers `EAX`, `EBX`, `ECX`, `EDX`).
	Function is cpuid(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xA2);
	}

	## Emits `xgetbv` (reads `ECX`; returns `XCR0` in `EDX:EAX`).
	Function is xgetbv(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x01);
		code:writeU8(v: 0xD0);
	}

	## Emits `vzeroupper` (clears upper YMM bits before legacy SSE transitions).
	Function is vzeroupper(){
		code:writeU8(v: 0xC5);
		code:writeU8(v: 0xF8);
		code:writeU8(v: 0x77);
	}

	## Emits `movq xmm, gp` (copies 64-bit integer register bits into XMM).
	Function is movqXmmR(Int is xmm, Int is gp){
		code:writeU8(v: 0x66);
		rex(w: true, reg: xmm, rm: gp);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x6E);
		code:writeU8(v: 0xC0 | ((xmm & 7) << 3) | (gp & 7));
	}

	## Emits `movq gp, xmm` (copies low 64-bit XMM bits into GP register).
	Function is movqRXmm(Int is gp, Int is xmm){
		code:writeU8(v: 0x66);
		rex(w: true, reg: xmm, rm: gp);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x7E);
		code:writeU8(v: 0xC0 | ((xmm & 7) << 3) | (gp & 7));
	}

	## Emits `movd xmm, gp32` (copies low 32-bit GP bits into XMM, zeroing upper lanes).
	Function is movdXmmR(Int is xmm, Int is gp){
		code:writeU8(v: 0x66);
		rex(w: false, reg: xmm, rm: gp);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x6E);
		code:writeU8(v: 0xC0 | ((xmm & 7) << 3) | (gp & 7));
	}

	## Emits `movd gp32, xmm` (copies low 32-bit XMM bits into GP register, zero-extended).
	Function is movdRXmm(Int is gp, Int is xmm){
		code:writeU8(v: 0x66);
		rex(w: false, reg: xmm, rm: gp);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x7E);
		code:writeU8(v: 0xC0 | ((xmm & 7) << 3) | (gp & 7));
	}

	## Emits `movsd dstXmm, srcXmm` (no-op when registers match).
	Function is movsdRR(Int is dstXmm, Int is srcXmm){
		if { dstXmm == srcXmm } then { return; }
		sseScalarOp(prefix: 0xF2, op: 0x10, dstXmm: dstXmm, srcXmm: srcXmm);
	}

	## Emits `xorpd dstXmm, srcXmm` (zeroes `dstXmm` when `dstXmm == srcXmm`).
	Function is xorpdRR(Int is dstXmm, Int is srcXmm){
		code:writeU8(v: 0x66);
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x57);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `movsd xmm, [rbp + disp]`.
	Function is movsdLoadRbp(Int is xmm, Int is disp){
		code:writeU8(v: 0xF2);
		rex(w: false, reg: xmm, rm: X64Encoder:RBP);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x10);
		emitDispModRm(reg: xmm, base: X64Encoder:RBP, disp: disp);
	}

	## Emits `movsd xmm, [rip + disp32]` with a zero placeholder, returning the 4-byte disp patch offset.
	Function of Int is movsdRipRel32Placeholder(Int is xmm){
		code:writeU8(v: 0xF2);
		rex(w: false, reg: xmm, rm: 0);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x10);
		code:writeU8(v: ((xmm & 7) << 3) | 5);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `andpd xmm, [rip + disp32]` (16-byte aligned memory operand) with a zero placeholder, returning the patch offset.
	Function of Int is andpdRipRel32Placeholder(Int is xmm){
		code:writeU8(v: 0x66);
		rex(w: false, reg: xmm, rm: 0);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x54);
		code:writeU8(v: ((xmm & 7) << 3) | 5);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `movsd [rbp + disp], xmm`.
	Function is movsdStoreRbp(Int is disp, Int is xmm){
		code:writeU8(v: 0xF2);
		rex(w: false, reg: xmm, rm: X64Encoder:RBP);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x11);
		emitDispModRm(reg: xmm, base: X64Encoder:RBP, disp: disp);
	}

	## Emits `movsd xmm, [base + disp]`.
	Function is movsdLoadMem(Int is xmm, Int is base, Int is disp){
		code:writeU8(v: 0xF2);
		rex(w: false, reg: xmm, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x10);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((xmm & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits `movsd [base + disp], xmm`.
	Function is movsdStoreMem(Int is base, Int is disp, Int is xmm){
		code:writeU8(v: 0xF2);
		rex(w: false, reg: xmm, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x11);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((xmm & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits SSE2 scalar FP op (`prefix`: `0xF2`=double, `0xF3`=float; `op`: `0x58`=add, `0x5C`=sub, `0x59`=mul, `0x5E`=div, `0x51`=sqrt, `0x5D`=min, `0x5F`=max).
	Function is sseScalarOp(Int is prefix, Int is op, Int is dstXmm, Int is srcXmm){
		code:writeU8(v: prefix);
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: op);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits SSE2 scalar FP op with a memory source operand: `<op> dstXmm, [base + disp]`.
	## Use `prefix`: `0xF2` (double), `0xF3` (float), `0x66` (`ucomisd`), or `0` (`ucomiss`).
	Function is sseScalarOpMem(Int is prefix, Int is op, Int is dstXmm, Int is base, Int is disp){
		if { prefix != 0 } then { code:writeU8(v: prefix); }
		rex(w: false, reg: dstXmm, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: op);
		emitDispModRm(reg: dstXmm, base: base, disp: disp);
	}

	## Emits `unpcklpd dstXmm, srcXmm` (packs `[dstXmm[0], srcXmm[0]]` into `dstXmm`; baseline SSE2).
	Function is unpcklpdRR(Int is dstXmm, Int is srcXmm){
		code:writeU8(v: 0x66);
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x14);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `movhlps dstXmm, srcXmm` (moves high 64 bits of `srcXmm` into low 64 bits of `dstXmm`; baseline SSE).
	Function is movhlpsRR(Int is dstXmm, Int is srcXmm){
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x12);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `ucomisd lhsXmm, rhsXmm` (64-bit float compare setting EFLAGS).
	Function is ucomisd(Int is lhsXmm, Int is rhsXmm){
		code:writeU8(v: 0x66);
		rex(w: false, reg: lhsXmm, rm: rhsXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x2E);
		code:writeU8(v: 0xC0 | ((lhsXmm & 7) << 3) | (rhsXmm & 7));
	}

	## Emits `ucomiss lhsXmm, rhsXmm` (32-bit float compare setting EFLAGS).
	Function is ucomiss(Int is lhsXmm, Int is rhsXmm){
		rex(w: false, reg: lhsXmm, rm: rhsXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x2E);
		code:writeU8(v: 0xC0 | ((lhsXmm & 7) << 3) | (rhsXmm & 7));
	}

	## Emits `cvtsi2sd dstXmm, srcGp` (signed 64-bit int -> f64).
	Function is cvtsi2sd(Int is dstXmm, Int is srcGp){
		code:writeU8(v: 0xF2);
		rex(w: true, reg: dstXmm, rm: srcGp);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x2A);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcGp & 7));
	}

	## Emits `cvttsd2si dstGp, srcXmm` (f64 -> signed 64-bit int, truncating).
	Function is cvttsd2si(Int is dstGp, Int is srcXmm){
		code:writeU8(v: 0xF2);
		rex(w: true, reg: dstGp, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x2C);
		code:writeU8(v: 0xC0 | ((dstGp & 7) << 3) | (srcXmm & 7));
	}

	## Emits `cvtsi2ss dstXmm, srcGp` (signed 64-bit int -> f32).
	Function is cvtsi2ss(Int is dstXmm, Int is srcGp){
		code:writeU8(v: 0xF3);
		rex(w: true, reg: dstXmm, rm: srcGp);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x2A);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcGp & 7));
	}

	## Emits `cvttss2si dstGp, srcXmm` (f32 -> signed 64-bit int, truncating).
	Function is cvttss2si(Int is dstGp, Int is srcXmm){
		code:writeU8(v: 0xF3);
		rex(w: true, reg: dstGp, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x2C);
		code:writeU8(v: 0xC0 | ((dstGp & 7) << 3) | (srcXmm & 7));
	}

	## Emits `cvtss2sd dstXmm, srcXmm` (f32 -> f64).
	Function is cvtss2sd(Int is dstXmm, Int is srcXmm){
		code:writeU8(v: 0xF3);
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x5A);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `cvtsd2ss dstXmm, srcXmm` (f64 -> f32).
	Function is cvtsd2ss(Int is dstXmm, Int is srcXmm){
		code:writeU8(v: 0xF2);
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x5A);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `movupd xmm, [base + disp]` (128-bit unaligned 2x f64 load, SSE2).
	Function is movupdLoadMem(Int is xmm, Int is base, Int is disp){
		code:writeU8(v: 0x66);
		rex(w: false, reg: xmm, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x10);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((xmm & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits `movupd [base + disp], xmm` (128-bit unaligned 2x f64 store, SSE2).
	Function is movupdStoreMem(Int is base, Int is disp, Int is xmm){
		code:writeU8(v: 0x66);
		rex(w: false, reg: xmm, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x11);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((xmm & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits SSE2 128-bit packed double op (`op`: `0x58`=addpd, `0x5C`=subpd, `0x59`=mulpd, `0x51`=sqrtpd,
	## `0x5D`=minpd, `0x5F`=maxpd, `0x54`=andpd, `0x14`=unpcklpd, `0x15`=unpckhpd).
	Function is ssePackedPdOp(Int is op, Int is dstXmm, Int is srcXmm){
		code:writeU8(v: 0x66);
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: op);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits 3-byte VEX prefix (`0xC4`) for AVX/AVX2/FMA3/BMI1/BMI2.
	## `pp`: 0=none, 1=66, 2=F3, 3=F2; `mapSel`: 1=0F, 2=0F38, 3=0F3A; `l`: 0=128-bit, 1=256-bit.
	Function is vex3(Int is pp, Int is mapSel, Int is w, Int is l, Int is reg, Int is vvvv, Int is rm){
		local Int is rInv: if({ reg >= 8 }, { 0 }, { 128 });
		local Int is bInv: if({ rm >= 8 }, { 0 }, { 32 });
		code:writeU8(v: 0xC4);
		code:writeU8(v: rInv | 64 | bInv | (mapSel & 31));
		local Int is wBit: if({ w != 0 }, { 128 }, { 0 });
		local Int is vInv: (15 - (vvvv & 15)) << 3;
		local Int is lBit: if({ l != 0 }, { 4 }, { 0 });
		code:writeU8(v: wBit | vInv | lBit | (pp & 3));
	}

	## Emits `vmovupd ymm, [base + disp]` (256-bit unaligned 4x f64 load, AVX).
	Function is vmovupdLoadMem(Int is ymm, Int is base, Int is disp){
		vex3(pp: 1, mapSel: 1, w: 0, l: 1, reg: ymm, vvvv: 0, rm: base);
		code:writeU8(v: 0x10);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((ymm & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits `vmovupd [base + disp], ymm` (256-bit unaligned 4x f64 store, AVX).
	Function is vmovupdStoreMem(Int is base, Int is disp, Int is ymm){
		vex3(pp: 1, mapSel: 1, w: 0, l: 1, reg: ymm, vvvv: 0, rm: base);
		code:writeU8(v: 0x11);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((ymm & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits `vbroadcastsd ymm, xmm` (broadcasts low f64 of [srcXmm] into all 4 lanes of [dstYmm], AVX2).
	Function is vbroadcastsdRR(Int is dstYmm, Int is srcXmm){
		vex3(pp: 1, mapSel: 2, w: 0, l: 1, reg: dstYmm, vvvv: 0, rm: srcXmm);
		code:writeU8(v: 0x19);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits VEX 256-bit 3-operand packed double op (`op`: `0x58`=vaddpd, `0x5C`=vsubpd, `0x59`=vmulpd,
	## `0x51`=vsqrtpd (src1=0), `0x5D`=vminpd, `0x5F`=vmaxpd, `0x54`=vandpd).
	Function is vexPdOp256(Int is op, Int is dstYmm, Int is src1Ymm, Int is src2Ymm){
		vex3(pp: 1, mapSel: 1, w: 0, l: 1, reg: dstYmm, vvvv: src1Ymm, rm: src2Ymm);
		code:writeU8(v: op);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (src2Ymm & 7));
	}

	## Emits `vfmadd213pd dstYmm, mulYmm, addYmm` (`dst = dst * mul + add`, FMA3 256-bit).
	Function is vfmadd213pd256(Int is dstYmm, Int is mulYmm, Int is addYmm){
		vex3(pp: 1, mapSel: 2, w: 1, l: 1, reg: dstYmm, vvvv: mulYmm, rm: addYmm);
		code:writeU8(v: 0xA8);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (addYmm & 7));
	}

	## Emits `vfmadd231pd dstYmm, src1Ymm, src2Ymm` (`dst = src1 * src2 + dst`, FMA3 256-bit).
	Function is vfmadd231pd256(Int is dstYmm, Int is src1Ymm, Int is src2Ymm){
		vex3(pp: 1, mapSel: 2, w: 1, l: 1, reg: dstYmm, vvvv: src1Ymm, rm: src2Ymm);
		code:writeU8(v: 0xB8);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (src2Ymm & 7));
	}

	## Emits `vextractf128 dstXmm, srcYmm, imm8` (AVX).
	Function is vextractf128(Int is dstXmm, Int is srcYmm, Int is imm8){
		vex3(pp: 1, mapSel: 3, w: 0, l: 1, reg: srcYmm, vvvv: 0, rm: dstXmm);
		code:writeU8(v: 0x19);
		code:writeU8(v: 0xC0 | ((srcYmm & 7) << 3) | (dstXmm & 7));
		code:writeU8(v: imm8 & 1);
	}

	## Emits `vmovdqu ymm, [base]` (256-bit unaligned integer load, AVX).
	Function is vmovdquLoadMem(Int is ymm, Int is base){
		vex3(pp: 2, mapSel: 1, w: 0, l: 1, reg: ymm, vvvv: 0, rm: base);
		code:writeU8(v: 0x6F);
		emitIndirectModRm(reg: ymm, base: base);
	}

	## Emits `vmovdqu [base], ymm` (256-bit unaligned integer store, AVX).
	Function is vmovdquStoreMem(Int is base, Int is ymm){
		vex3(pp: 2, mapSel: 1, w: 0, l: 1, reg: ymm, vvvv: 0, rm: base);
		code:writeU8(v: 0x7F);
		emitIndirectModRm(reg: ymm, base: base);
	}

	## Emits `vpbroadcastb ymm, xmm` (AVX2).
	Function is vpbroadcastb256(Int is dstYmm, Int is srcXmm){
		vex3(pp: 1, mapSel: 2, w: 0, l: 1, reg: dstYmm, vvvv: 0, rm: srcXmm);
		code:writeU8(v: 0x78);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `vpcmpeqb dstYmm, src1Ymm, src2Ymm` (AVX2).
	Function is vpcmpeqb256(Int is dstYmm, Int is src1Ymm, Int is src2Ymm){
		vex3(pp: 1, mapSel: 1, w: 0, l: 1, reg: dstYmm, vvvv: src1Ymm, rm: src2Ymm);
		code:writeU8(v: 0x74);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (src2Ymm & 7));
	}

	## Emits `vpmovmskb dstGp, srcYmm` (extracts 32-bit sign-bit mask of 32 bytes into [dstGp], AVX2).
	Function is vpmovmskb256(Int is dstGp, Int is srcYmm){
		vex3(pp: 1, mapSel: 1, w: 0, l: 1, reg: dstGp, vvvv: 0, rm: srcYmm);
		code:writeU8(v: 0xD7);
		code:writeU8(v: 0xC0 | ((dstGp & 7) << 3) | (srcYmm & 7));
	}

	## Emits `vpxor dstYmm, src1Ymm, src2Ymm` (AVX2).
	Function is vpxor256(Int is dstYmm, Int is src1Ymm, Int is src2Ymm){
		vex3(pp: 1, mapSel: 1, w: 0, l: 1, reg: dstYmm, vvvv: src1Ymm, rm: src2Ymm);
		code:writeU8(v: 0xEF);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (src2Ymm & 7));
	}

	## Emits `tzcnt dst, src` (64-bit, BMI1).
	Function is tzcnt64(Int is dst, Int is src){
		code:writeU8(v: 0xF3);
		rex(w: true, reg: dst, rm: src);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xBC);
		code:writeU8(v: 0xC0 | ((dst & 7) << 3) | (src & 7));
	}

	## Emits `popcnt dst, src` (64-bit, SSE4.2/POPCNT).
	Function is popcnt64(Int is dst, Int is src){
		code:writeU8(v: 0xF3);
		rex(w: true, reg: dst, rm: src);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xB8);
		code:writeU8(v: 0xC0 | ((dst & 7) << 3) | (src & 7));
	}

	## Emits `pshufd dstXmm, srcXmm, imm8` (SSE2 128-bit 4x i32 shuffle/broadcast).
	Function is pshufd(Int is dstXmm, Int is srcXmm, Int is imm8){
		code:writeU8(v: 0x66);
		rex(w: false, reg: dstXmm, rm: srcXmm);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x70);
		code:writeU8(v: 0xC0 | ((dstXmm & 7) << 3) | (srcXmm & 7));
		code:writeU8(v: imm8 & 0xFF);
	}

	## Emits `movdqu [base], xmm` (SSE2 128-bit unaligned integer store).
	Function is movdquStoreMem(Int is base, Int is xmm){
		code:writeU8(v: 0xF3);
		rex(w: false, reg: xmm, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x7F);
		emitIndirectModRm(reg: xmm, base: base);
	}

	## Emits `vpbroadcastd ymm, xmm` (AVX2 256-bit 8x i32 broadcast).
	Function is vpbroadcastd256(Int is dstYmm, Int is srcXmm){
		vex3(pp: 1, mapSel: 2, w: 0, l: 1, reg: dstYmm, vvvv: 0, rm: srcXmm);
		code:writeU8(v: 0x58);
		code:writeU8(v: 0xC0 | ((dstYmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits 4-byte EVEX prefix (`0x62`) for AVX-512F/DQ/BW/VL.
	## `pp`: 0=none, 1=66, 2=F3, 3=F2; `mapSel`: 1=0F, 2=0F38, 3=0F3A; `ll`: 0=128-bit, 1=256-bit, 2=512-bit.
	Function is evex(
		Int is pp,
		Int is mapSel,
		Int is w,
		Int is ll,
		Int is reg,
		Int is vvvv,
		Int is rm,
		Int is aaa: 0,
		Int is z: 0
	){
		local Int is rInv: if({ (reg & 8) != 0 }, { 0 }, { 128 });
		local Int is bInv: if({ (rm & 8) != 0 }, { 0 }, { 32 });
		local Int is rpInv: if({ (reg & 16) != 0 }, { 0 }, { 16 });
		code:writeU8(v: 0x62);
		code:writeU8(v: rInv | 64 | bInv | rpInv | (mapSel & 3));
		local Int is wBit: if({ w != 0 }, { 128 }, { 0 });
		local Int is vInv: (15 - (vvvv & 15)) << 3;
		code:writeU8(v: wBit | vInv | 4 | (pp & 3));
		local Int is zBit: if({ z != 0 }, { 128 }, { 0 });
		local Int is vpInv: if({ (vvvv & 16) != 0 }, { 0 }, { 8 });
		code:writeU8(v: zBit | ((ll & 3) << 5) | vpInv | (aaa & 7));
	}

	## Emits `vmovdqu32 zmm, [base]` (AVX-512F 512-bit unaligned load).
	Function is vmovdqu32LoadMem512(Int is zmm, Int is base){
		evex(pp: 2, mapSel: 1, w: 0, ll: 2, reg: zmm, vvvv: 0, rm: base);
		code:writeU8(v: 0x6F);
		emitIndirectModRm(reg: zmm, base: base);
	}

	## Emits `vmovdqu32 [base], zmm` (AVX-512F 512-bit unaligned store).
	Function is vmovdqu32StoreMem512(Int is base, Int is zmm){
		evex(pp: 2, mapSel: 1, w: 0, ll: 2, reg: zmm, vvvv: 0, rm: base);
		code:writeU8(v: 0x7F);
		emitIndirectModRm(reg: zmm, base: base);
	}

	## Emits `vpbroadcastb zmm, xmm` (AVX-512BW 512-bit 64x byte broadcast).
	Function is vpbroadcastb512(Int is dstZmm, Int is srcXmm){
		evex(pp: 1, mapSel: 2, w: 0, ll: 2, reg: dstZmm, vvvv: 0, rm: srcXmm);
		code:writeU8(v: 0x78);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `vpbroadcastd zmm, xmm` (AVX-512F 512-bit 16x i32 broadcast).
	Function is vpbroadcastd512(Int is dstZmm, Int is srcXmm){
		evex(pp: 1, mapSel: 2, w: 0, ll: 2, reg: dstZmm, vvvv: 0, rm: srcXmm);
		code:writeU8(v: 0x58);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits `vmovupd zmm, [base]` (AVX-512F 512-bit unaligned 8x f64 load).
	Function is vmovupdLoadMem512(Int is zmm, Int is base){
		evex(pp: 1, mapSel: 1, w: 1, ll: 2, reg: zmm, vvvv: 0, rm: base);
		code:writeU8(v: 0x10);
		emitIndirectModRm(reg: zmm, base: base);
	}

	## Emits `vmovupd [base], zmm` (AVX-512F 512-bit unaligned 8x f64 store).
	Function is vmovupdStoreMem512(Int is base, Int is zmm){
		evex(pp: 1, mapSel: 1, w: 1, ll: 2, reg: zmm, vvvv: 0, rm: base);
		code:writeU8(v: 0x11);
		emitIndirectModRm(reg: zmm, base: base);
	}

	## Emits `vbroadcastsd zmm, xmm` (AVX-512F 512-bit 8x f64 broadcast).
	Function is vbroadcastsd512(Int is dstZmm, Int is srcXmm){
		evex(pp: 1, mapSel: 2, w: 1, ll: 2, reg: dstZmm, vvvv: 0, rm: srcXmm);
		code:writeU8(v: 0x19);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (srcXmm & 7));
	}

	## Emits AVX-512F 512-bit packed-double op (`op`: `0x58`=add, `0x5C`=sub, `0x59`=mul, `0x5D`=min, `0x5F`=max).
	Function is evexPdOp512(Int is op, Int is dstZmm, Int is src1Zmm, Int is src2Zmm){
		evex(pp: 1, mapSel: 1, w: 1, ll: 2, reg: dstZmm, vvvv: src1Zmm, rm: src2Zmm);
		code:writeU8(v: op);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (src2Zmm & 7));
	}

	## Emits `vfmadd213pd dstZmm, mulZmm, addZmm` (`dst = dst * mul + add`, AVX-512F 512-bit).
	Function is vfmadd213pd512(Int is dstZmm, Int is mulZmm, Int is addZmm){
		evex(pp: 1, mapSel: 2, w: 1, ll: 2, reg: dstZmm, vvvv: mulZmm, rm: addZmm);
		code:writeU8(v: 0xA8);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (addZmm & 7));
	}

	## Emits `vfmadd231pd dstZmm, src1Zmm, src2Zmm` (`dst = src1 * src2 + dst`, AVX-512F 512-bit).
	Function is vfmadd231pd512(Int is dstZmm, Int is src1Zmm, Int is src2Zmm){
		evex(pp: 1, mapSel: 2, w: 1, ll: 2, reg: dstZmm, vvvv: src1Zmm, rm: src2Zmm);
		code:writeU8(v: 0xB8);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (src2Zmm & 7));
	}

	## Emits `vpxorq dstZmm, src1Zmm, src2Zmm` (AVX-512F 512-bit bitwise XOR; zeroes dst when src1 == src2).
	Function is vpxorq512(Int is dstZmm, Int is src1Zmm, Int is src2Zmm){
		evex(pp: 1, mapSel: 1, w: 1, ll: 2, reg: dstZmm, vvvv: src1Zmm, rm: src2Zmm);
		code:writeU8(v: 0xEF);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (src2Zmm & 7));
	}

	## Emits `vshuff64x2 dstZmm, src1Zmm, src2Zmm, imm8` (pure AVX-512F 128-bit lane shuffle).
	Function is vshuff64x2(Int is dstZmm, Int is src1Zmm, Int is src2Zmm, Int is imm8){
		evex(pp: 1, mapSel: 3, w: 1, ll: 2, reg: dstZmm, vvvv: src1Zmm, rm: src2Zmm);
		code:writeU8(v: 0x23);
		code:writeU8(v: 0xC0 | ((dstZmm & 7) << 3) | (src2Zmm & 7));
		code:writeU8(v: imm8 & 0xFF);
	}

	## Emits `mov dst, qword fs:[disp32]`.
	Function is fsLoadMem(Int is dst, Int is disp){
		code:writeU8(v: 0x64);
		rex(w: true, reg: dst, rm: 0);
		code:writeU8(v: 0x8B);
		code:writeU8(v: 0x04 | ((dst & 7) << 3));
		code:writeU8(v: 0x25);
		code:writeI32(v: disp);
	}

	## Emits `mov qword fs:[disp32], src`.
	Function is fsStoreMem(Int is disp, Int is src){
		code:writeU8(v: 0x64);
		rex(w: true, reg: src, rm: 0);
		code:writeU8(v: 0x89);
		code:writeU8(v: 0x04 | ((src & 7) << 3));
		code:writeU8(v: 0x25);
		code:writeI32(v: disp);
	}

	## Emits `mov dst, qword fs:[idxReg]`.
	Function is fsLoadMemReg(Int is dst, Int is idxReg){
		code:writeU8(v: 0x64);
		rex(w: true, reg: dst, rm: idxReg);
		code:writeU8(v: 0x8B);
		emitIndirectModRm(reg: dst, base: idxReg);
	}

	## Emits `mov qword fs:[idxReg], src`.
	Function is fsStoreMemReg(Int is idxReg, Int is src){
		code:writeU8(v: 0x64);
		rex(w: true, reg: src, rm: idxReg);
		code:writeU8(v: 0x89);
		emitIndirectModRm(reg: src, base: idxReg);
	}

	## Emits `lock xadd qword [base], reg` (atomically adds [reg] to `[base]`; old value returned in [reg]).
	Function is lockXadd64(Int is base, Int is reg){
		code:writeU8(v: 0xF0);
		rex(w: true, reg: reg, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xC1);
		emitIndirectModRm(reg: reg, base: base);
	}

	## Emits `lock xadd dword [base], reg32` (atomically adds low 32 bits of [reg] to `[base]`; old u32 returned in [reg]).
	Function is lockXadd32(Int is base, Int is reg){
		code:writeU8(v: 0xF0);
		rex(w: false, reg: reg, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xC1);
		emitIndirectModRm(reg: reg, base: base);
	}

	## Emits `lock cmpxchg qword [base], desiredReg` (compares `[base]` with `RAX`, sets `ZF=1` on swap).
	Function is lockCmpxchg64(Int is base, Int is desiredReg){
		code:writeU8(v: 0xF0);
		rex(w: true, reg: desiredReg, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xB1);
		emitIndirectModRm(reg: desiredReg, base: base);
	}

	## Emits `xchg qword [base], reg` (implicitly locked atomic 64-bit exchange; old value returned in [reg]).
	Function is xchgMem64(Int is base, Int is reg){
		rex(w: true, reg: reg, rm: base);
		code:writeU8(v: 0x87);
		emitIndirectModRm(reg: reg, base: base);
	}

	## Emits `bsr dst, src` (64-bit bit scan reverse: index of most-significant 1-bit in [src]).
	Function is bsrRR(Int is dst, Int is src){
		rex(w: true, reg: dst, rm: src);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xBD);
		code:writeU8(v: 0xC0 | ((dst & 7) << 3) | (src & 7));
	}

	## Emits `lock or dword [base], imm8`.
	Function is lockOr32Imm8(Int is base, Int is imm8){
		code:writeU8(v: 0xF0);
		rex(w: false, reg: 0, rm: base);
		code:writeU8(v: 0x83);
		emitIndirectModRm(reg: 1, base: base);
		code:writeU8(v: imm8 & 0xFF);
	}

	## Emits standard function prologue `push rbp; mov rbp, rsp; sub rsp, frameSize`.
	Function is prologue(Int is frameSize){
		push(reg: X64Encoder:RBP);
		movRR(dst: X64Encoder:RBP, src: X64Encoder:RSP);
		local Int is aligned: (frameSize + 15) & -16;
		if { aligned > 0 } then {
			subRsp(imm: aligned);
		}
	}

	## Emits standard function epilogue `mov rsp, rbp; pop rbp; ret`.
	Function is epilogue(){
		movRR(dst: X64Encoder:RSP, src: X64Encoder:RBP);
		pop(reg: X64Encoder:RBP);
		ret();
	}
}
