#! Package base:plugin:specnative
#! Pure static Linux x86-64 ELF64 executable serializer.
#! Packages `.text`, `.rodata`, and `.data` into a single `PT_LOAD` ELF64 image.

Class is Elf64Writer{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'plugin', 'specnative', ByteBuf]
	];

	held Int is BASE_VADDR: 0x400000;
	held Int is CODE_OFFSET: 0x80;

	ByteBuf is rodata: ();
	ByteBuf is data: ();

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
		local Int is raw: Elf64Writer:CODE_OFFSET + textLen;
		return raw + ((8 - (raw % 8)) % 8);
	}

	## Returns the 8-byte aligned file offset of `.data` given [textLen].
	Function of Int is dataOffset(Int is textLen){
		local Int is raw: rodataOffset(textLen: textLen) + rodata:length();
		return raw + ((8 - (raw % 8)) % 8);
	}

	## Packages [textBuf], `.rodata`, and `.data` into a runnable static ELF64 executable buffer.
	Function of ByteBuf is buildExecutable(ByteBuf is textBuf, Int is entryCodeOffset){
		local ByteBuf is out: ();
		local Int is textLen: textBuf:length();
		local Int is entryVaddr: Elf64Writer:BASE_VADDR + Elf64Writer:CODE_OFFSET + entryCodeOffset;
		local Int is roOff: rodataOffset(textLen: textLen);
		local Int is padRodata: roOff - (Elf64Writer:CODE_OFFSET + textLen);
		local Int is daOff: dataOffset(textLen: textLen);
		local Int is padData: daOff - (roOff + rodata:length());
		local Int is fileSize: daOff + data:length();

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
		out:writeU64(v: fileSize); # p_memsz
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
