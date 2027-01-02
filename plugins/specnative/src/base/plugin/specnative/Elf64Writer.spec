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
	held Int is INTERP_OFFSET: 0x158;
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
	local Array of String is extraSecNames: Array();
	local Array of Int is extraSecTypes: Array();
	local Array of Int is extraSecLinks: Array();
	local Array of Int is extraSecInfos: Array();
	local Array of Int is extraSecAligns: Array();
	local Array of Int is extraSecEntSizes: Array();
	local Array of ByteBuf is extraSecData: Array();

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

	## Returns the 16-byte aligned file offset of `.rodata` given [textLen].
	Function of Int is rodataOffset(Int is textLen){
		local Int is raw: codeOffset() + textLen;
		return raw + ((16 - (raw % 16)) % 16);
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

	local Function is writePhdrSized(
		ByteBuf is out, Int is pType, Int is pFlags, Int is pOff,
		Int is pVaddr, Int is pFilesz, Int is pMemsz, Int is pAlign
	){
		out:writeI32(v: pType);
		out:writeI32(v: pFlags);
		out:writeU64(v: pOff);
		out:writeU64(v: pVaddr);
		out:writeU64(v: pVaddr);
		out:writeU64(v: pFilesz);
		out:writeU64(v: pMemsz);
		out:writeU64(v: pAlign);
	}

	local Function is writePhdr(ByteBuf is out, Int is pType, Int is pFlags, Int is pOff, Int is pVaddr, Int is pSize, Int is pAlign){
		writePhdrSized(
			out: out, pType: pType, pFlags: pFlags, pOff: pOff,
			pVaddr: pVaddr, pFilesz: pSize, pMemsz: pSize, pAlign: pAlign
		);
	}

	## Registers a non-loaded ELF64 section (e.g. `.symtab`, `.strtab`, `.debug_*`) to append after `.data`.
	Function is addExtraSection(
		String is name,
		Int is shType,
		Int is shLink,
		Int is shInfo,
		Int is shAlign,
		Int is shEntSize,
		ByteBuf is payload
	){
		extraSecNames:add(item: name);
		extraSecTypes:add(item: shType);
		extraSecLinks:add(item: shLink);
		extraSecInfos:add(item: shInfo);
		extraSecAligns:add(item: shAlign);
		extraSecEntSizes:add(item: shEntSize);
		extraSecData:add(item: payload);
	}

	local Function is writeShdr(
		ByteBuf is out,
		Int is shName,
		Int is shType,
		Int is shFlags,
		Int is shAddr,
		Int is shOff,
		Int is shSize,
		Int is shLink,
		Int is shInfo,
		Int is shAlign,
		Int is shEntSize
	){
		out:writeI32(v: shName);
		out:writeI32(v: shType);
		out:writeU64(v: shFlags);
		out:writeU64(v: shAddr);
		out:writeU64(v: shOff);
		out:writeU64(v: shSize);
		out:writeI32(v: shLink);
		out:writeI32(v: shInfo);
		out:writeU64(v: shAlign);
		out:writeU64(v: shEntSize);
	}

	local Function is appendSectionTable(ByteBuf is out, Int is cOff, Int is textLen, Int is roOff, Int is daOff){
		local ByteBuf is shstrtab: ();
		shstrtab:writeU8(v: 0);
		local Int is textNameOff: shstrtab:length();
		shstrtab:writeString(text: '.text', nulTerminate: true);
		local Int is rodataNameOff: shstrtab:length();
		shstrtab:writeString(text: '.rodata', nulTerminate: true);
		local Int is dataNameOff: shstrtab:length();
		shstrtab:writeString(text: '.data', nulTerminate: true);
		local Array of Int is extraNameOffs: Array();
		local Array of Int is extraFileOffs: Array();
		times extraSecNames:length() { (Int is ei)
			extraNameOffs:add(item: shstrtab:length());
			shstrtab:writeString(text: extraSecNames:get(index: ei, default: ''), nulTerminate: true);
			local Int is al: extraSecAligns:get(index: ei, default: 1);
			if { al > 1 } then { out:alignTo(alignment: al); }
			extraFileOffs:add(item: out:length());
			out:writeBuf(other: extraSecData:get(index: ei, default: ByteBuf()));
		}
		local Int is shstrNameOff: shstrtab:length();
		shstrtab:writeString(text: '.shstrtab', nulTerminate: true);
		local Int is shstrFileOff: out:length();
		out:writeBuf(other: shstrtab);

		out:alignTo(alignment: 8);
		local Int is shdrOff: out:length();
		# [0] SHT_NULL
		writeShdr(out: out, shName: 0, shType: 0, shFlags: 0, shAddr: 0, shOff: 0, shSize: 0, shLink: 0, shInfo: 0, shAlign: 0, shEntSize: 0);
		# [1] .text
		writeShdr(
			out: out, shName: textNameOff, shType: 1, shFlags: 6,
			shAddr: Elf64Writer:BASE_VADDR + cOff, shOff: cOff, shSize: textLen,
			shLink: 0, shInfo: 0, shAlign: 16, shEntSize: 0
		);
		# [2] .rodata
		writeShdr(
			out: out, shName: rodataNameOff, shType: 1, shFlags: 2,
			shAddr: Elf64Writer:BASE_VADDR + roOff, shOff: roOff, shSize: rodata:length(),
			shLink: 0, shInfo: 0, shAlign: 8, shEntSize: 0
		);
		# [3] .data
		writeShdr(
			out: out, shName: dataNameOff, shType: 1, shFlags: 3,
			shAddr: Elf64Writer:BASE_VADDR + daOff, shOff: daOff, shSize: data:length(),
			shLink: 0, shInfo: 0, shAlign: 8, shEntSize: 0
		);
		# [4..4+N-1] extra non-loaded sections
		times extraSecNames:length() { (Int is ei)
			local ByteBuf is secBuf: extraSecData:get(index: ei, default: ByteBuf());
			writeShdr(
				out: out,
				shName: extraNameOffs:get(index: ei, default: 0),
				shType: extraSecTypes:get(index: ei, default: 1),
				shFlags: 0, shAddr: 0,
				shOff: extraFileOffs:get(index: ei, default: 0),
				shSize: secBuf:length(),
				shLink: extraSecLinks:get(index: ei, default: 0),
				shInfo: extraSecInfos:get(index: ei, default: 0),
				shAlign: extraSecAligns:get(index: ei, default: 1),
				shEntSize: extraSecEntSizes:get(index: ei, default: 0)
			);
		}
		# [4+N] .shstrtab
		local Int is shstrIdx: 4 + extraSecNames:length();
		writeShdr(
			out: out, shName: shstrNameOff, shType: 3, shFlags: 0,
			shAddr: 0, shOff: shstrFileOff, shSize: shstrtab:length(),
			shLink: 0, shInfo: 0, shAlign: 1, shEntSize: 0
		);
		local Int is shnum: shstrIdx + 1;
		out:patchU64(offset: 40, v: shdrOff);
		out:patchU16(offset: 58, v: 64);
		out:patchU16(offset: 60, v: shnum);
		out:patchU16(offset: 62, v: shstrIdx);
	}

	## Packages [textBuf], `.rodata`, `.data`, and optional symbol/DWARF sections into a runnable ELF64 executable buffer.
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
		local Int is phnum: if({ isDynamic }, { 5 }, { 1 });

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
			writePhdr(out: out, pType: 6, pFlags: 4, pOff: 64, pVaddr: Elf64Writer:BASE_VADDR + 64, pSize: 280, pAlign: 8);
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
			# PT_TLS (256-byte zeroed Local-Exec TLS at fs:[-256..-8] for main + all pthread workers)
			writePhdrSized(out: out, pType: 7, pFlags: 4, pOff: 0, pVaddr: 0, pFilesz: 0, pMemsz: 256, pAlign: 16);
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

		if { extraSecNames:length() > 0 } then {
			appendSectionTable(out: out, cOff: cOff, textLen: textLen, roOff: roOff, daOff: daOff);
		}
		return out;
	}
}
