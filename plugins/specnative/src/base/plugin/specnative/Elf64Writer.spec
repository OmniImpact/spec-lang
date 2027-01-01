#! Package base:plugin:specnative
#! Linux x86-64 ELF64 executable serializer supporting both pure static single-`PT_LOAD`
#! executables (zero libc) and dynamic `PT_INTERP`/`PT_DYNAMIC` executables for `DynLib` C interop.

Class is Elf64Writer{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', ByteBuf],
		['base', 'struct', [Array, Map]]
	];

	held Int is BASE_VADDR: 0x400000;
	held Int is CODE_OFFSET: 0x80;
	held Int is DYN_CODE_OFFSET: 0x180;
	held Int is INTERP_OFFSET: 0x120;
	held String is LINUX_INTERP: '/lib64/ld-linux-x86-64.so.2';

	ByteBuf is rodata: ();
	ByteBuf is data: ();
	Boolean is isDynamic: false;
	Map of Int is gotSymOffsets: Map();

	local Array of Int is neededStrOffs: Array();
	local Int is dynEntryCount: 0;
	local Int is dynstrOff: 0;
	local Int is dynstrSize: 0;
	local Int is dynsymOff: 0;
	local Int is hashOff: 0;
	local Int is relaOff: 0;
	local Int is relaCount: 0;
	local Int is gotOff: 0;
	local Int is dynamicOff: 0;

	## Returns the file offset where `.text` begins (`0x80` static, `0x180` dynamic).
	Function of Int is codeOffset(){
		return if({ isDynamic }, { Elf64Writer:DYN_CODE_OFFSET }, { Elf64Writer:CODE_OFFSET });
	}

	## Adds a NUL-terminated byte string to `.rodata` and returns its offset within `.rodata`.
	Function of Int is addRodataCstr(String is text){
		local Int is off: rodata:length();
		rodata:writeString(text: text, nulTerminate: true);
		return off;
	}

	## Reserves [bytes] zeroed bytes in `.rodata` aligned to 8 bytes and returns the offset.
	Function of Int is reserveRodataBytes(Int is bytes){
		rodata:alignTo(alignment: 8);
		local Int is off: rodata:length();
		rodata:writeZeros(count: bytes);
		return off;
	}

	## Reserves an 8-byte aligned zeroed word in `.data` and returns its offset within `.data`.
	Function of Int is reserveDataWord(){
		return reserveDataBytes(bytes: 8);
	}

	## Reserves [bytes] zeroed bytes in `.data` aligned to 8 bytes and returns the offset.
	Function of Int is reserveDataBytes(Int is bytes){
		data:alignTo(alignment: 8);
		local Int is off: data:length();
		data:writeZeros(count: bytes);
		return off;
	}

	## Returns the 8-byte aligned file offset of `.rodata` given [textLen].
	Function of Int is rodataOffset(Int is textLen){
		local Int is raw: codeOffset() + textLen;
		return raw + ((8 - (raw % 8)) % 8);
	}

	## Returns the 8-byte aligned file offset of `.data` given [textLen].
	Function of Int is dataOffset(Int is textLen){
		local Int is raw: rodataOffset(textLen: textLen) + rodata:length();
		return raw + ((8 - (raw % 8)) % 8);
	}

	## Enables dynamic ELF64 mode and reserves `.dynstr`, `.dynsym`, `.hash`, `.rela.dyn`, `.got`, and `.dynamic`.
	Function is prepareDynamicImports([String] is neededLibs, [String] is symNames){
		isDynamic: true;
		gotSymOffsets: Map();
		neededStrOffs: Array();
		dynstrOff: rodata:length();
		rodata:writeU8(v: 0);
		times neededLibs:length() { (Int is li)
			neededStrOffs:add(item: rodata:length() - dynstrOff);
			rodata:writeString(text: neededLibs:get(index: li), nulTerminate: true);
		}
		local Array of Int is nameOffs: Array();
		times symNames:length() { (Int is si)
			nameOffs:add(item: rodata:length() - dynstrOff);
			rodata:writeString(text: symNames:get(index: si), nulTerminate: true);
		}
		dynstrSize: rodata:length() - dynstrOff;

		rodata:alignTo(alignment: 8);
		dynsymOff: rodata:length();
		rodata:writeZeros(count: 24); # STN_UNDEF
		times symNames:length() { (Int is si)
			rodata:writeI32(v: nameOffs:get(index: si, default: 0));
			rodata:writeU8(v: 0x12); # STB_GLOBAL | STT_FUNC
			rodata:writeU8(v: 0);
			rodata:writeU16(v: 0); # SHN_UNDEF
			rodata:writeU64(v: 0);
			rodata:writeU64(v: 0);
		}

		rodata:alignTo(alignment: 4);
		hashOff: rodata:length();
		rodata:writeI32(v: 1); # nbucket
		rodata:writeI32(v: 1 + symNames:length()); # nchain
		rodata:writeZeros(count: (2 + symNames:length()) * 4);

		relaCount: symNames:length();
		relaOff: reserveRodataBytes(bytes: relaCount * 24);

		gotOff: reserveDataBytes(bytes: relaCount * 8);
		times symNames:length() { (Int is si)
			gotSymOffsets:set(key: symNames:get(index: si), value: gotOff + si * 8);
		}
		dynEntryCount: neededStrOffs:length() + 10;
		dynamicOff: reserveDataBytes(bytes: dynEntryCount * 16);
	}

	local Function is patchDynEntry(Int is idx, Int is tag, Int is val){
		local Int is off: dynamicOff + idx * 16;
		data:patchU64(offset: off, v: tag);
		data:patchU64(offset: off + 8, v: val);
	}

	## Patches `.rela.dyn` (`R_X86_64_GLOB_DAT`) and `.dynamic` once section virtual addresses are known.
	Function is patchDynamicTables(Int is rodataVaddr, Int is dataVaddr){
		if { !isDynamic } then { return; }
		times relaCount { (Int is i)
			local Int is rOff: relaOff + i * 24;
			rodata:patchU64(offset: rOff, v: dataVaddr + gotOff + i * 8);
			rodata:patchU64(offset: rOff + 8, v: ((i + 1) << 32) | 6);
			rodata:patchU64(offset: rOff + 16, v: 0);
		}
		local Int is di: 0;
		times neededStrOffs:length() { (Int is li)
			patchDynEntry(idx: di, tag: 1, val: neededStrOffs:get(index: li, default: 0));
			di++;
		}
		patchDynEntry(idx: di, tag: 5, val: rodataVaddr + dynstrOff);
		patchDynEntry(idx: di + 1, tag: 6, val: rodataVaddr + dynsymOff);
		patchDynEntry(idx: di + 2, tag: 10, val: dynstrSize);
		patchDynEntry(idx: di + 3, tag: 11, val: 24);
		patchDynEntry(idx: di + 4, tag: 4, val: rodataVaddr + hashOff);
		patchDynEntry(idx: di + 5, tag: 7, val: rodataVaddr + relaOff);
		patchDynEntry(idx: di + 6, tag: 8, val: relaCount * 24);
		patchDynEntry(idx: di + 7, tag: 9, val: 24);
		patchDynEntry(idx: di + 8, tag: 24, val: 0);
		patchDynEntry(idx: di + 9, tag: 0, val: 0);
	}

	local Function is writePhdr(ByteBuf is out, Int is pType, Int is pFlags, Int is pOff, Int is pVaddr, Int is pSize, Int is pAlign){
		out:writeI32(v: pType);
		out:writeI32(v: pFlags);
		out:writeU64(v: pOff);
		out:writeU64(v: pVaddr);
		out:writeU64(v: pVaddr);
		out:writeU64(v: pSize);
		out:writeU64(v: pSize);
		out:writeU64(v: pAlign);
	}

	## Packages [textBuf], `.rodata`, and `.data` into a runnable static or dynamic ELF64 executable buffer.
	Function of ByteBuf is buildExecutable(ByteBuf is textBuf, Int is entryCodeOffset){
		local ByteBuf is out: ();
		local Int is textLen: textBuf:length();
		local Int is cOff: codeOffset();
		local Int is entryVaddr: Elf64Writer:BASE_VADDR + cOff + entryCodeOffset;
		local Int is roOff: rodataOffset(textLen: textLen);
		local Int is padRodata: roOff - (cOff + textLen);
		local Int is daOff: dataOffset(textLen: textLen);
		local Int is padData: daOff - (roOff + rodata:length());
		local Int is fileSize: daOff + data:length();
		local Int is phnum: if({ isDynamic }, { 4 }, { 1 });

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
		out:writeU16(v: phnum); # e_phnum
		out:writeU16(v: 0); # e_shentsize
		out:writeU16(v: 0); # e_shnum
		out:writeU16(v: 0); # e_shstrndx

		if { isDynamic } then {
			local Int is interpLen: Elf64Writer:LINUX_INTERP:byteLength() + 1;
			writePhdr(out: out, pType: 6, pFlags: 4, pOff: 64, pVaddr: Elf64Writer:BASE_VADDR + 64, pSize: 224, pAlign: 8);
			writePhdr(
				out: out, pType: 3, pFlags: 4, pOff: Elf64Writer:INTERP_OFFSET,
				pVaddr: Elf64Writer:BASE_VADDR + Elf64Writer:INTERP_OFFSET, pSize: interpLen, pAlign: 1
			);
			writePhdr(out: out, pType: 1, pFlags: 7, pOff: 0, pVaddr: Elf64Writer:BASE_VADDR, pSize: fileSize, pAlign: 0x1000);
			local Int is dynFileOff: daOff + dynamicOff;
			writePhdr(
				out: out, pType: 2, pFlags: 6, pOff: dynFileOff,
				pVaddr: Elf64Writer:BASE_VADDR + dynFileOff, pSize: dynEntryCount * 16, pAlign: 8
			);
			out:writeString(text: Elf64Writer:LINUX_INTERP, nulTerminate: true);
		} else {
			writePhdr(out: out, pType: 1, pFlags: 7, pOff: 0, pVaddr: Elf64Writer:BASE_VADDR, pSize: fileSize, pAlign: 0x1000);
		}

		out:writeZeros(count: cOff - out:length());
		out:writeBuf(other: textBuf);
		out:writeZeros(count: padRodata);
		out:writeBuf(other: rodata);
		out:writeZeros(count: padData);
		out:writeBuf(other: data);
		return out;
	}
}
