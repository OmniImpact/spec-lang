#! Package base:tooling:debug
#! Pure-Spec ELF64 + DWARF v4/v5 `.debug_line` reader for resolving source column numbers
#! directly from frame instruction pointers without external symbolizer tools.

Class is DwarfLineReader{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'struct', [Array, List]],
		['base', 'sys', FileStream],
		['base', 'sys', as Mem()],
		['base', 'tooling', 'debug', DapFrame]
	];

	local List of Byte is data;
	local Int is cur: 0;
	local Int is dataLen: 0;

	local Function of Int is u8At(List of Byte is buf, Int is off){
		if { off < 0 || off >= buf:length() } then { return 0; }
		return Mem:loadByte(ptr: buf:rawDataAddr(), byteOffset: off) & 255;
	}

	local Function of Int is u16At(List of Byte is buf, Int is off){
		return u8At(buf: buf, off: off) | (u8At(buf: buf, off: off + 1) << 8);
	}

	local Function of Int is u32At(List of Byte is buf, Int is off){
		return u8At(buf: buf, off: off)
			| (u8At(buf: buf, off: off + 1) << 8)
			| (u8At(buf: buf, off: off + 2) << 16)
			| (u8At(buf: buf, off: off + 3) << 24);
	}

	local Function of Int is u64At(List of Byte is buf, Int is off){
		local Int is lo: u32At(buf: buf, off: off);
		local Int is hi: u32At(buf: buf, off: off + 4);
		return lo | (hi << 32);
	}

	local Function of Int is nextU8(){
		if { cur >= dataLen } then { return 0; }
		local Int is v: u8At(buf: data, off: cur);
		cur: cur + 1;
		return v;
	}

	local Function of Int is nextU16(){
		if { cur + 2 > dataLen } then { cur: dataLen; return 0; }
		local Int is v: u16At(buf: data, off: cur);
		cur: cur + 2;
		return v;
	}

	local Function of Int is nextU32(){
		if { cur + 4 > dataLen } then { cur: dataLen; return 0; }
		local Int is v: u32At(buf: data, off: cur);
		cur: cur + 4;
		return v;
	}

	local Function of Int is nextU64(){
		if { cur + 8 > dataLen } then { cur: dataLen; return 0; }
		local Int is v: u64At(buf: data, off: cur);
		cur: cur + 8;
		return v;
	}

	local Function of Int is nextUleb128(){
		local Int is res: 0;
		local Int is shift: 0;
		local Boolean is done: false;
		while { !done && cur < dataLen } {
			local Int is b: nextU8();
			res: res | ((b & 127) << shift);
			if { (b & 128) == 0 } then {
				done: true;
			} else {
				shift: shift + 7;
			}
		}
		return res;
	}

	local Function of Int is nextSleb128(){
		local Int is res: 0;
		local Int is shift: 0;
		local Int is lastB: 0;
		local Boolean is done: false;
		while { !done && cur < dataLen } {
			local Int is b: nextU8();
			lastB: b;
			res: res | ((b & 127) << shift);
			shift: shift + 7;
			if { (b & 128) == 0 } then { done: true; }
		}
		if { shift < 64 && (lastB & 64) != 0 } then {
			res: res | (-1 << shift);
		}
		return res;
	}

	local Function of Boolean is nameMatchesDebugLine(List of Byte is shstr, Int is off){
		# ".debug_line\0" = [46, 100, 101, 98, 117, 103, 95, 108, 105, 110, 101, 0]
		local Array of Int is target: Array([46, 100, 101, 98, 117, 103, 95, 108, 105, 110, 101, 0]);
		if { off < 0 || off + target:length() > shstr:length() } then { return false; }
		local Int is i: 0;
		while { i < target:length() } {
			if { u8At(buf: shstr, off: off + i) != target:get(index: i, default: -1) } then {
				return false;
			}
			i: i + 1;
		}
		return true;
	}

	local Function of Boolean is loadDebugLineSection(String is binaryPath){
		local FileStream is fs: ();
		if { !fs:open(path: binaryPath, mode: 'rb') } then { return false; }
		local List of Byte is hdr: fs:readBytes(maxBytes: 64);
		if { hdr:length() < 64 } then { fs:close(); return false; }
		# ELF64 little-endian magic check
		local Boolean is isElf: u8At(buf: hdr, off: 0) == 127
			&& u8At(buf: hdr, off: 1) == 69
			&& u8At(buf: hdr, off: 2) == 76
			&& u8At(buf: hdr, off: 3) == 70
			&& u8At(buf: hdr, off: 4) == 2
			&& u8At(buf: hdr, off: 5) == 1;
		if { !isElf } then { fs:close(); return false; }

		local Int is shoff: u64At(buf: hdr, off: 40);
		local Int is shentsize: u16At(buf: hdr, off: 58);
		local Int is shnum: u16At(buf: hdr, off: 60);
		local Int is shstrndx: u16At(buf: hdr, off: 62);
		if { shoff <= 0 || shentsize < 64 || shnum <= 0 || shstrndx >= shnum } then {
			fs:close();
			return false;
		}

		local Int is shTableBytes: shentsize * shnum;
		if { !fs:seek(offset: shoff, whence: 0) } then { fs:close(); return false; }
		local List of Byte is shTable: fs:readBytes(maxBytes: shTableBytes);
		if { shTable:length() < shTableBytes } then { fs:close(); return false; }

		local Int is strHdrOff: shstrndx * shentsize;
		local Int is strSecOff: u64At(buf: shTable, off: strHdrOff + 24);
		local Int is strSecSize: u64At(buf: shTable, off: strHdrOff + 32);
		if { strSecSize <= 0 || !fs:seek(offset: strSecOff, whence: 0) } then {
			fs:close();
			return false;
		}
		local List of Byte is shstr: fs:readBytes(maxBytes: strSecSize);

		local Int is dbgOff: -1;
		local Int is dbgSize: 0;
		local Int is si: 0;
		while { si < shnum && dbgOff < 0 } {
			local Int is entOff: si * shentsize;
			local Int is nameOff: u32At(buf: shTable, off: entOff);
			if { nameMatchesDebugLine(shstr: shstr, off: nameOff) } then {
				dbgOff: u64At(buf: shTable, off: entOff + 24);
				dbgSize: u64At(buf: shTable, off: entOff + 32);
			}
			si: si + 1;
		}
		if { dbgOff < 0 || dbgSize <= 0 || !fs:seek(offset: dbgOff, whence: 0) } then {
			fs:close();
			return false;
		}
		data: fs:readBytes(maxBytes: dbgSize);
		dataLen: data:length();
		cur: 0;
		fs:close();
		return dataLen > 0;
	}

	local Function of Int is parseHexPc(String is raw){
		local Int is idx: raw:indexOf(search: '0x');
		if { idx < 0 } then { return 0; }
		local Int is i: idx + 2;
		local Int is val: 0;
		while { i < raw:byteLength() } {
			local Int is b: raw:byteAt(index: i, default: 0);
			local Int is d: -1;
			if { b >= 48 && b <= 57 } then { d: b - 48; }
			if { b >= 97 && b <= 102 } then { d: 10 + (b - 97); }
			if { b >= 65 && b <= 70 } then { d: 10 + (b - 65); }
			if { d < 0 } then { return val; }
			val: (val * 16) + d;
			i: i + 1;
		}
		return val;
	}

	local Function of Int is matchRowRange(
		Array of Int is targetPcs,
		Array of Int is foundCols,
		Int is remaining,
		Int is prevAddr,
		Int is prevCol,
		Int is nextAddr
	){
		if { prevCol <= 0 || nextAddr <= prevAddr } then { return remaining; }
		local Int is rem: remaining;
		local Int is ti: 0;
		while { ti < targetPcs:length() } {
			if { foundCols:get(index: ti, default: 0) == 0 } then {
				local Int is tpc: targetPcs:get(index: ti, default: 0);
				if { tpc >= prevAddr && tpc < nextAddr } then {
					foundCols:set(index: ti, item: prevCol);
					rem: rem - 1;
				}
			}
			ti: ti + 1;
		}
		return rem;
	}

	local Function of Int is scanCompilationUnit(Array of Int is targetPcs, Array of Int is foundCols, Int is remaining){
		if { cur + 4 > dataLen } then { cur: dataLen; return remaining; }
		local Int is unitLen: nextU32();
		if { unitLen <= 0 || unitLen == 4294967295 } then { cur: dataLen; return remaining; }
		local Int is cuEnd: cur + unitLen;
		if { cuEnd > dataLen } then { cuEnd: dataLen; }

		local Int is version: nextU16();
		if { version < 2 || version > 5 } then { cur: cuEnd; return remaining; }
		local Int is addrSize: 8;
		if { version >= 5 } then {
			addrSize: nextU8();
			local Int is _segSize: nextU8();
		}
		local Int is headerLen: nextU32();
		local Int is progStart: cur + headerLen;
		local Int is minInstLen: nextU8();
		if { minInstLen <= 0 } then { minInstLen: 1; }
		if { version >= 4 } then {
			local Int is _maxOps: nextU8();
		}
		local Int is _defStmt: nextU8();
		local Int is _rawLineBase: nextU8();
		local Int is lineRange: nextU8();
		if { lineRange <= 0 } then { lineRange: 1; }
		local Int is opcodeBase: nextU8();
		local Array of Int is stdOpLens: Array();
		local Int is oi: 1;
		while { oi < opcodeBase } {
			stdOpLens:add(item: nextU8());
			oi: oi + 1;
		}

		cur: progStart;
		local Int is rem: remaining;
		local Int is addr: 0;
		local Int is col: 0;
		local Boolean is hasPrev: false;
		local Int is prevAddr: 0;
		local Int is prevCol: 0;

		while { cur < cuEnd && rem > 0 } {
			local Int is op: nextU8();
			if { op == 0 } then {
				local Int is extLen: nextUleb128();
				local Int is extEnd: cur + extLen;
				if { extLen > 0 && cur < extEnd } then {
					local Int is extOp: nextU8();
					if { extOp == 1 } then {
						if { hasPrev } then {
							rem: matchRowRange(targetPcs: targetPcs, foundCols: foundCols, remaining: rem, prevAddr: prevAddr, prevCol: prevCol, nextAddr: addr);
						}
						addr: 0;
						col: 0;
						hasPrev: false;
					} else {
						if { extOp == 2 } then {
							addr: if({ addrSize == 4 }, { nextU32() }, { nextU64() });
						}
					}
				}
				cur: extEnd;
			} else {
				if { op >= opcodeBase } then {
					local Int is adj: op - opcodeBase;
					addr: addr + ((adj / lineRange) * minInstLen);
					if { hasPrev } then {
						rem: matchRowRange(targetPcs: targetPcs, foundCols: foundCols, remaining: rem, prevAddr: prevAddr, prevCol: prevCol, nextAddr: addr);
					}
					prevAddr: addr;
					prevCol: col;
					hasPrev: true;
				} else {
					if { op == 1 } then {
						if { hasPrev } then {
							rem: matchRowRange(targetPcs: targetPcs, foundCols: foundCols, remaining: rem, prevAddr: prevAddr, prevCol: prevCol, nextAddr: addr);
						}
						prevAddr: addr;
						prevCol: col;
						hasPrev: true;
					} else {
						if { op == 2 } then {
							addr: addr + (nextUleb128() * minInstLen);
						} else {
							if { op == 3 } then {
								local Int is _dl: nextSleb128();
							} else {
								if { op == 5 } then {
									col: nextUleb128();
								} else {
									if { op == 8 } then {
										addr: addr + (((255 - opcodeBase) / lineRange) * minInstLen);
									} else {
										if { op == 9 } then {
											addr: addr + nextU16();
										} else {
											local Int is nOps: stdOpLens:get(index: op - 1, default: 0);
											times nOps {
												local Int is _skip: nextUleb128();
											}
										}
									}
								}
							}
						}
					}
				}
			}
		}
		cur: cuEnd;
		return rem;
	}

	## Resolves DWARF source columns in-place for any [frames] whose `column == 0` and `pc != ''`
	## by scanning `.debug_line` directly from [binaryPath].
	Function is resolveColumns(String is binaryPath, Array of DapFrame is frames){
		if { binaryPath == '' || frames:length() == 0 } then { return; }
		local Array of Int is frameIdxs: Array();
		local Array of Int is targetPcs: Array();
		local Array of Int is foundCols: Array();
		times frames:length() { (Int is i)
			local DapFrame is f: frames:get(index: i);
			if { f:column == 0 && f:pc != '' } then {
				local Int is pcVal: parseHexPc(raw: f:pc);
				if { pcVal > 0 } then {
					frameIdxs:add(item: i);
					# Caller frames hold return addresses; subtract 1 to land on the call instruction.
					targetPcs:add(item: if({ i == 0 }, { pcVal }, { pcVal - 1 }));
					foundCols:add(item: 0);
				}
			}
		}
		local Int is remaining: targetPcs:length();
		if { remaining == 0 } then { return; }
		if { !loadDebugLineSection(binaryPath: binaryPath) } then { return; }
		while { cur < dataLen && remaining > 0 } {
			remaining: scanCompilationUnit(targetPcs: targetPcs, foundCols: foundCols, remaining: remaining);
		}
		times frameIdxs:length() { (Int is k)
			local Int is colVal: foundCols:get(index: k, default: 0);
			if { colVal > 0 } then {
				frames:get(index: frameIdxs:get(index: k)):column: colVal;
			}
		}
	}
}
