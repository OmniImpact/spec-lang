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
	held Int is RSP: 4;
	held Int is RBP: 5;
	held Int is RSI: 6;
	held Int is RDI: 7;
	held Int is R8: 8;
	held Int is R9: 9;
	held Int is R10: 10;
	held Int is R11: 11;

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

	## Emits `mov dst, src` (64-bit).
	Function is movRR(Int is dst, Int is src){
		rex(w: true, reg: src, rm: dst);
		code:writeU8(v: 0x89);
		code:writeU8(v: 0xC0 | ((src & 7) << 3) | (dst & 7));
	}

	## Emits `mov dst, imm64`.
	Function is movRI64(Int is dst, Int is imm){
		rex(w: true, reg: 0, rm: dst);
		code:writeU8(v: 0xB8 + (dst & 7));
		code:writeU64(v: imm);
	}

	## Emits `mov [rbp + disp], src` (64-bit).
	Function is storeRbp(Int is disp, Int is src){
		rex(w: true, reg: src, rm: X64Encoder:RBP);
		code:writeU8(v: 0x89);
		code:writeU8(v: 0x85 | ((src & 7) << 3));
		code:writeI32(v: disp);
	}

	## Emits `mov dst, [rbp + disp]` (64-bit).
	Function is loadRbp(Int is dst, Int is disp){
		rex(w: true, reg: dst, rm: X64Encoder:RBP);
		code:writeU8(v: 0x8B);
		code:writeU8(v: 0x85 | ((dst & 7) << 3));
		code:writeI32(v: disp);
	}

	## Emits `lea dst, [rbp + disp]`.
	Function is leaRbp(Int is dst, Int is disp){
		rex(w: true, reg: dst, rm: X64Encoder:RBP);
		code:writeU8(v: 0x8D);
		code:writeU8(v: 0x85 | ((dst & 7) << 3));
		code:writeI32(v: disp);
	}

	## Emits `mov dst, [base + disp]` (64-bit).
	Function is loadMem(Int is dst, Int is base, Int is disp){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x8B);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((dst & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits `mov [base + disp], src` (64-bit).
	Function is storeMem(Int is base, Int is disp, Int is src){
		rex(w: true, reg: src, rm: base);
		code:writeU8(v: 0x89);
		local Int is b7: base & 7;
		code:writeU8(v: 0x80 | ((src & 7) << 3) | b7);
		if { b7 == 4 } then { code:writeU8(v: 0x24); }
		code:writeI32(v: disp);
	}

	## Emits `movzx dst, byte [base]` (zero-extends byte at `[base]` into 64-bit `dst`).
	Function is loadU8(Int is dst, Int is base){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0xB6);
		local Int is b7: base & 7;
		if { b7 == 5 } then {
			code:writeU8(v: 0x40 | ((dst & 7) << 3) | b7);
			code:writeU8(v: 0);
		} else {
			code:writeU8(v: ((dst & 7) << 3) | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
		}
	}

	## Emits `mov [base], src` (8-bit low byte of `src`).
	Function is storeU8(Int is base, Int is src){
		local Int is rBit: if({ src >= 8 }, { 4 }, { 0 });
		local Int is bBit: if({ base >= 8 }, { 1 }, { 0 });
		code:writeU8(v: 0x40 | rBit | bBit);
		code:writeU8(v: 0x88);
		local Int is b7: base & 7;
		if { b7 == 5 } then {
			code:writeU8(v: 0x40 | ((src & 7) << 3) | b7);
			code:writeU8(v: 0);
		} else {
			code:writeU8(v: ((src & 7) << 3) | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
		}
	}

	## Emits `mov dst_32, [base]` (zero-extends 32-bit value at `[base]` into 64-bit `dst`).
	Function is loadU32(Int is dst, Int is base){
		local Int is rBit: if({ dst >= 8 }, { 4 }, { 0 });
		local Int is bBit: if({ base >= 8 }, { 1 }, { 0 });
		local Int is rexB: 0x40 | rBit | bBit;
		if { rexB != 0x40 } then { code:writeU8(v: rexB); }
		code:writeU8(v: 0x8B);
		local Int is b7: base & 7;
		if { b7 == 5 } then {
			code:writeU8(v: 0x40 | ((dst & 7) << 3) | b7);
			code:writeU8(v: 0);
		} else {
			code:writeU8(v: ((dst & 7) << 3) | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
		}
	}

	## Emits `movsxd dst_64, [base]` (sign-extends 32-bit value at `[base]` into 64-bit `dst`).
	Function is loadS32(Int is dst, Int is base){
		rex(w: true, reg: dst, rm: base);
		code:writeU8(v: 0x63);
		local Int is b7: base & 7;
		if { b7 == 5 } then {
			code:writeU8(v: 0x40 | ((dst & 7) << 3) | b7);
			code:writeU8(v: 0);
		} else {
			code:writeU8(v: ((dst & 7) << 3) | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
		}
	}

	## Emits `mov [base], src_32` (32-bit store).
	Function is storeU32(Int is base, Int is src){
		local Int is rBit: if({ src >= 8 }, { 4 }, { 0 });
		local Int is bBit: if({ base >= 8 }, { 1 }, { 0 });
		local Int is rexB: 0x40 | rBit | bBit;
		if { rexB != 0x40 } then { code:writeU8(v: rexB); }
		code:writeU8(v: 0x89);
		local Int is b7: base & 7;
		if { b7 == 5 } then {
			code:writeU8(v: 0x40 | ((src & 7) << 3) | b7);
			code:writeU8(v: 0);
		} else {
			code:writeU8(v: ((src & 7) << 3) | b7);
			if { b7 == 4 } then { code:writeU8(v: 0x24); }
		}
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

	## Emits `je rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jeRel32Placeholder(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x84);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `jge rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jgeRel32Placeholder(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x8D);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `jle rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jleRel32Placeholder(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x8E);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `jne rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jneRel32Placeholder(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x85);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `jg rel32` and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jgRel32Placeholder(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x8F);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
	}

	## Emits `ja rel32` (unsigned above) and returns the byte offset of the 4-byte displacement for patching.
	Function of Int is jaRel32Placeholder(){
		code:writeU8(v: 0x0F);
		code:writeU8(v: 0x87);
		local Int is p: code:length();
		code:writeI32(v: 0);
		return p;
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
