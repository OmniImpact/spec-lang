#! Package base:plugin:specnative
#! ELF64 symbol table (`.symtab`/`.strtab`) and DWARF v4 debug section emitter
#! (`.debug_abbrev`, `.debug_info`, `.debug_line`, `.debug_str`) for `specnative`.

Class is Elf64DebugEmitter{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrType],
		['base', 'plugin', 'specnative', ByteBuf],
		['base', 'struct', [Array, Map]]
	];

	# Function symbol table records
	local Array of String is symNames: Array();
	local Array of Int is symOffsets: Array();
	local Array of Int is symSizes: Array();

	# Source file table (1-based DWARF file index)
	local Array of String is filePaths: Array();
	local Map of Int is fileIndices: Map();

	# Line table entries (parallel arrays, sorted by emission order)
	local Array of Int is lineCodeOffs: Array();
	local Array of Int is lineFileIds: Array();
	local Array of Int is lineNums: Array();
	local Array of Int is lineCols: Array();
	local Int is lastLineFile: -1;
	local Int is lastLineNum: -1;
	local Int is lastLineCol: -1;

	# Subprogram debug records (parallel arrays)
	local Array of String is fnDbgNames: Array();
	local Array of Int is fnDbgFileIds: Array();
	local Array of Int is fnDbgLines: Array();
	local Array of Int is fnDbgStarts: Array();
	local Array of Int is fnDbgEnds: Array();
	local Array of Int is fnDbgVarStarts: Array();
	local Array of Int is fnDbgVarCounts: Array();

	# Local/parameter variable debug records (parallel arrays)
	local Array of String is varNames: Array();
	local Array of Int is varDisps: Array();
	local Array of Int is varTypeKinds: Array(); # 0=Int,1=Float,2=Float32,3=Boolean,4=Byte,5=Int16,6=Int32,7=Ptr
	local Array of Int is varLines: Array();
	local Array of Boolean is varIsParams: Array();

	## Resets all accumulated symbol and DWARF debug records.
	Function is reset(){
		symNames: Array();
		symOffsets: Array();
		symSizes: Array();
		filePaths: Array();
		fileIndices: Map();
		lineCodeOffs: Array();
		lineFileIds: Array();
		lineNums: Array();
		lineCols: Array();
		lastLineFile: -1;
		lastLineNum: -1;
		lastLineCol: -1;
		fnDbgNames: Array();
		fnDbgFileIds: Array();
		fnDbgLines: Array();
		fnDbgStarts: Array();
		fnDbgEnds: Array();
		fnDbgVarStarts: Array();
		fnDbgVarCounts: Array();
		varNames: Array();
		varDisps: Array();
		varTypeKinds: Array();
		varLines: Array();
		varIsParams: Array();
	}

	## Records a function symbol in `.text` for `.symtab`.
	Function is addFuncSymbol(String is name, Int is startOff, Int is size){
		if { name == '' } then { return; }
		symNames:add(item: name);
		symOffsets:add(item: startOff);
		symSizes:add(item: if({ size > 0 }, { size }, { 1 }));
	}

	## Interns a source file path and returns its 1-based DWARF file index.
	Function of Int is internFile(String is path){
		local String is norm: if({ path != '' }, { path }, { '<spec>' });
		if { fileIndices:has(key: norm) } then {
			return fileIndices:get(key: norm, default: 1);
		}
		filePaths:add(item: norm);
		local Int is idx: filePaths:length();
		fileIndices:set(key: norm, value: idx);
		return idx;
	}

	## Resets deduplication state at the start of a new function so the first instruction emits a line row.
	Function is beginFunctionLines(){
		lastLineFile: -1;
		lastLineNum: -1;
		lastLineCol: -1;
	}

	## Records a source line/column mapping at `.text` offset [codeOff].
	Function is addLine(Int is codeOff, Int is fileId, Int is line, Int is col){
		if { line <= 0 || fileId <= 0 } then { return; }
		local Int is c: if({ col > 0 }, { col }, { 1 });
		if { fileId == lastLineFile && line == lastLineNum && c == lastLineCol } then { return; }
		lastLineFile: fileId;
		lastLineNum: line;
		lastLineCol: c;
		lineCodeOffs:add(item: codeOff);
		lineFileIds:add(item: fileId);
		lineNums:add(item: line);
		lineCols:add(item: c);
	}

	## Begins a DWARF `DW_TAG_subprogram` record and returns its index.
	Function of Int is beginSubprogram(String is name, Int is fileId, Int is line, Int is startOff){
		local Int is idx: fnDbgNames:length();
		fnDbgNames:add(item: name);
		fnDbgFileIds:add(item: fileId);
		fnDbgLines:add(item: if({ line > 0 }, { line }, { 1 }));
		fnDbgStarts:add(item: startOff);
		fnDbgEnds:add(item: startOff);
		fnDbgVarStarts:add(item: varNames:length());
		fnDbgVarCounts:add(item: 0);
		return idx;
	}

	## Appends a local or parameter variable record to the current subprogram.
	Function is addSubprogramVar(Int is subIdx, String is name, Int is rbpDisp, IrType is irType, Int is line, Boolean is isParam){
		if { name == '' || subIdx < 0 || subIdx >= fnDbgVarCounts:length() } then { return; }
		varNames:add(item: name);
		varDisps:add(item: rbpDisp);
		varTypeKinds:add(item: irTypeToKind(ty: irType));
		varLines:add(item: if({ line > 0 }, { line }, { 1 }));
		varIsParams:add(item: isParam);
		fnDbgVarCounts:set(index: subIdx, item: fnDbgVarCounts:get(index: subIdx, default: 0) + 1);
	}

	## Finalizes the end `.text` offset of subprogram [subIdx].
	Function is endSubprogram(Int is subIdx, Int is endOff){
		if { subIdx < 0 || subIdx >= fnDbgEnds:length() } then { return; }
		fnDbgEnds:set(index: subIdx, item: endOff);
	}

	local Function of Int is irTypeToKind(IrType is ty){
		return match(on: ty, when: [
			IrType:F64: { 1 },
			IrType:F32: { 2 },
			IrType:I1: { 3 },
			IrType:I8: { 4 },
			IrType:I16: { 5 },
			IrType:I32: { 6 },
			IrType:Ptr: { 7 },
			else: { 0 }
		]);
	}

	local Function is writeUleb128(ByteBuf is buf, Int is val){
		local Int is v: if({ val < 0 }, { 0 }, { val });
		local Boolean is more: true;
		while { more } {
			local Int is b: v & 127;
			v: v >> 7;
			if { v != 0 } then {
				buf:writeU8(v: b | 128);
			} else {
				buf:writeU8(v: b);
				more: false;
			}
		}
	}

	local Function is writeSleb128(ByteBuf is buf, Int is val){
		local Int is v: val;
		local Boolean is more: true;
		while { more } {
			local Int is b: v & 127;
			v: v >> 7;
			local Boolean is signBit: (b & 64) != 0;
			if { (v == 0 && !signBit) || (v == -1 && signBit) } then {
				buf:writeU8(v: b);
				more: false;
			} else {
				buf:writeU8(v: b | 128);
			}
		}
	}

	## Builds the `.symtab` and `.strtab` buffers for all recorded function symbols.
	## [textSectionIdx] is the 1-based ELF section header index of `.text`.
	Function is buildSymtab(Int is textVaddr, Int is textSectionIdx, ByteBuf is symtabOut, ByteBuf is strtabOut){
		strtabOut:writeU8(v: 0);
		# STN_UNDEF (24 bytes)
		symtabOut:writeZeros(count: 24);
		times symNames:length() { (Int is i)
			local Int is nameOff: strtabOut:length();
			strtabOut:writeString(text: symNames:get(index: i, default: ''), nulTerminate: true);
			symtabOut:writeI32(v: nameOff);
			symtabOut:writeU8(v: 0x12); # STB_GLOBAL | STT_FUNC
			symtabOut:writeU8(v: 0);    # STV_DEFAULT
			symtabOut:writeU16(v: textSectionIdx);
			symtabOut:writeU64(v: textVaddr + symOffsets:get(index: i, default: 0));
			symtabOut:writeU64(v: symSizes:get(index: i, default: 1));
		}
	}

	## Builds the DWARF v4 `.debug_line` section buffer.
	Function of ByteBuf is buildDebugLine(Int is textVaddr, Int is textLen){
		local ByteBuf is out: ();
		if { filePaths:length() == 0 } then {
			internFile(path: '<spec>');
		}
		local Int is unitLenPatch: out:length();
		out:writeI32(v: 0); # unit_length placeholder
		local Int is unitStart: out:length();
		out:writeU16(v: 4); # DWARF version 4
		local Int is hdrLenPatch: out:length();
		out:writeI32(v: 0); # header_length placeholder
		local Int is hdrStart: out:length();
		out:writeU8(v: 1);  # minimum_instruction_length
		out:writeU8(v: 1);  # maximum_operations_per_instruction
		out:writeU8(v: 1);  # default_is_stmt
		out:writeU8(v: 251); # line_base = -5 (signed i8)
		out:writeU8(v: 14); # line_range
		out:writeU8(v: 13); # opcode_base
		# Standard opcode lengths (opcodes 1..12)
		local [Int] is opLens: [0, 1, 1, 1, 1, 0, 0, 0, 1, 0, 0, 1];
		times opLens:length() { (Int is oi)
			out:writeU8(v: opLens:get(index: oi));
		}
		# include_directories: empty (full/relative paths in file_names)
		out:writeU8(v: 0);
		# file_names: (name, dir_idx=0, mtime=0, size=0), terminated by 0
		times filePaths:length() { (Int is fi)
			out:writeString(text: filePaths:get(index: fi, default: '<spec>'), nulTerminate: true);
			out:writeU8(v: 0); # dir_index
			out:writeU8(v: 0); # mtime
			out:writeU8(v: 0); # size
		}
		out:writeU8(v: 0);
		out:patchI32(offset: hdrLenPatch, v: out:length() - hdrStart);

		# Line number program
		local Int is curAddr: 0;
		local Int is curFile: 1;
		local Int is curLine: 1;
		local Int is curCol: 0;
		local Boolean is hasAddr: false;
		times lineCodeOffs:length() { (Int is li)
			local Int is targetAddr: textVaddr + lineCodeOffs:get(index: li, default: 0);
			local Int is fId: lineFileIds:get(index: li, default: 1);
			local Int is ln: lineNums:get(index: li, default: 1);
			local Int is col: lineCols:get(index: li, default: 1);
			if { !hasAddr || targetAddr < curAddr } then {
				# DW_LNE_set_address (extended opcode 2, len=9)
				out:writeU8(v: 0);
				out:writeU8(v: 9);
				out:writeU8(v: 2);
				out:writeU64(v: targetAddr);
				curAddr: targetAddr;
				hasAddr: true;
			} else if { targetAddr > curAddr } then {
				# DW_LNS_advance_pc (opcode 2)
				out:writeU8(v: 2);
				writeUleb128(buf: out, val: targetAddr - curAddr);
				curAddr: targetAddr;
			}
			if { fId != curFile } then {
				out:writeU8(v: 4); # DW_LNS_set_file
				writeUleb128(buf: out, val: fId);
				curFile: fId;
			}
			if { col != curCol } then {
				out:writeU8(v: 5); # DW_LNS_set_column
				writeUleb128(buf: out, val: col);
				curCol: col;
			}
			if { ln != curLine } then {
				out:writeU8(v: 3); # DW_LNS_advance_line
				writeSleb128(buf: out, val: ln - curLine);
				curLine: ln;
			}
			out:writeU8(v: 1); # DW_LNS_copy
		}
		# End sequence at textVaddr + textLen
		local Int is endAddr: textVaddr + textLen;
		if { !hasAddr || endAddr < curAddr } then {
			out:writeU8(v: 0);
			out:writeU8(v: 9);
			out:writeU8(v: 2);
			out:writeU64(v: endAddr);
		} else if { endAddr > curAddr } then {
			out:writeU8(v: 2);
			writeUleb128(buf: out, val: endAddr - curAddr);
		}
		out:writeU8(v: 0);
		out:writeU8(v: 1);
		out:writeU8(v: 1); # DW_LNE_end_sequence
		out:patchI32(offset: unitLenPatch, v: out:length() - unitStart);
		return out;
	}

	local Function is emitAbbrevAttr(ByteBuf is ab, Int is attr, Int is form){
		writeUleb128(buf: ab, val: attr);
		writeUleb128(buf: ab, val: form);
	}

	local Function is emitDebugAbbrevTable(ByteBuf is abbrevOut){
		# Abbrev 1: DW_TAG_compile_unit (0x11), DW_CHILDREN_yes (1)
		writeUleb128(buf: abbrevOut, val: 1);
		writeUleb128(buf: abbrevOut, val: 0x11);
		abbrevOut:writeU8(v: 1);
		emitAbbrevAttr(ab: abbrevOut, attr: 0x25, form: 0x0E); # DW_AT_producer, DW_FORM_strp
		emitAbbrevAttr(ab: abbrevOut, attr: 0x13, form: 0x05); # DW_AT_language, DW_FORM_data2
		emitAbbrevAttr(ab: abbrevOut, attr: 0x03, form: 0x0E); # DW_AT_name, DW_FORM_strp
		emitAbbrevAttr(ab: abbrevOut, attr: 0x1B, form: 0x0E); # DW_AT_comp_dir, DW_FORM_strp
		emitAbbrevAttr(ab: abbrevOut, attr: 0x11, form: 0x01); # DW_AT_low_pc, DW_FORM_addr
		emitAbbrevAttr(ab: abbrevOut, attr: 0x12, form: 0x07); # DW_AT_high_pc, DW_FORM_data8 (length)
		emitAbbrevAttr(ab: abbrevOut, attr: 0x10, form: 0x17); # DW_AT_stmt_list, DW_FORM_sec_offset
		emitAbbrevAttr(ab: abbrevOut, attr: 0, form: 0);

		# Abbrev 2: DW_TAG_base_type (0x24), DW_CHILDREN_no (0)
		writeUleb128(buf: abbrevOut, val: 2);
		writeUleb128(buf: abbrevOut, val: 0x24);
		abbrevOut:writeU8(v: 0);
		emitAbbrevAttr(ab: abbrevOut, attr: 0x03, form: 0x0E); # DW_AT_name, DW_FORM_strp
		emitAbbrevAttr(ab: abbrevOut, attr: 0x3E, form: 0x0B); # DW_AT_encoding, DW_FORM_data1
		emitAbbrevAttr(ab: abbrevOut, attr: 0x0B, form: 0x0B); # DW_AT_byte_size, DW_FORM_data1
		emitAbbrevAttr(ab: abbrevOut, attr: 0, form: 0);

		# Abbrev 3: DW_TAG_pointer_type (0x0F), DW_CHILDREN_no (0)
		writeUleb128(buf: abbrevOut, val: 3);
		writeUleb128(buf: abbrevOut, val: 0x0F);
		abbrevOut:writeU8(v: 0);
		emitAbbrevAttr(ab: abbrevOut, attr: 0x0B, form: 0x0B); # DW_AT_byte_size, DW_FORM_data1
		emitAbbrevAttr(ab: abbrevOut, attr: 0, form: 0);

		# Abbrev 4: DW_TAG_subprogram (0x2E), DW_CHILDREN_yes (1)
		writeUleb128(buf: abbrevOut, val: 4);
		writeUleb128(buf: abbrevOut, val: 0x2E);
		abbrevOut:writeU8(v: 1);
		emitAbbrevAttr(ab: abbrevOut, attr: 0x03, form: 0x0E); # DW_AT_name, DW_FORM_strp
		emitAbbrevAttr(ab: abbrevOut, attr: 0x3A, form: 0x06); # DW_AT_decl_file, DW_FORM_data4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x3B, form: 0x06); # DW_AT_decl_line, DW_FORM_data4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x11, form: 0x01); # DW_AT_low_pc, DW_FORM_addr
		emitAbbrevAttr(ab: abbrevOut, attr: 0x12, form: 0x07); # DW_AT_high_pc, DW_FORM_data8
		emitAbbrevAttr(ab: abbrevOut, attr: 0x40, form: 0x18); # DW_AT_frame_base, DW_FORM_exprloc
		emitAbbrevAttr(ab: abbrevOut, attr: 0, form: 0);

		# Abbrev 5: DW_TAG_formal_parameter (0x05), DW_CHILDREN_no (0)
		writeUleb128(buf: abbrevOut, val: 5);
		writeUleb128(buf: abbrevOut, val: 0x05);
		abbrevOut:writeU8(v: 0);
		emitAbbrevAttr(ab: abbrevOut, attr: 0x03, form: 0x0E); # DW_AT_name, DW_FORM_strp
		emitAbbrevAttr(ab: abbrevOut, attr: 0x3A, form: 0x06); # DW_AT_decl_file, DW_FORM_data4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x3B, form: 0x06); # DW_AT_decl_line, DW_FORM_data4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x49, form: 0x13); # DW_AT_type, DW_FORM_ref4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x02, form: 0x18); # DW_AT_location, DW_FORM_exprloc
		emitAbbrevAttr(ab: abbrevOut, attr: 0, form: 0);

		# Abbrev 6: DW_TAG_variable (0x34), DW_CHILDREN_no (0)
		writeUleb128(buf: abbrevOut, val: 6);
		writeUleb128(buf: abbrevOut, val: 0x34);
		abbrevOut:writeU8(v: 0);
		emitAbbrevAttr(ab: abbrevOut, attr: 0x03, form: 0x0E); # DW_AT_name, DW_FORM_strp
		emitAbbrevAttr(ab: abbrevOut, attr: 0x3A, form: 0x06); # DW_AT_decl_file, DW_FORM_data4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x3B, form: 0x06); # DW_AT_decl_line, DW_FORM_data4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x49, form: 0x13); # DW_AT_type, DW_FORM_ref4
		emitAbbrevAttr(ab: abbrevOut, attr: 0x02, form: 0x18); # DW_AT_location, DW_FORM_exprloc
		emitAbbrevAttr(ab: abbrevOut, attr: 0, form: 0);
		abbrevOut:writeU8(v: 0); # end of abbrev table
	}

	## Builds `.debug_abbrev`, `.debug_info`, and `.debug_str` (DWARF v4).
	Function is buildDebugInfo(
		Int is textVaddr,
		Int is textLen,
		String is compDir,
		String is mainFile,
		ByteBuf is abbrevOut,
		ByteBuf is infoOut,
		ByteBuf is strOut
	){
		emitDebugAbbrevTable(abbrevOut: abbrevOut);

		# 2) .debug_str intern table + .debug_info CU header
		local Map of Int is strOffs: Map();
		strOut:writeU8(v: 0);
		local Int is cuStart: infoOut:length();
		infoOut:writeI32(v: 0); # unit_length placeholder
		local Int is cuBodyStart: infoOut:length();
		infoOut:writeU16(v: 4); # DWARF version 4
		infoOut:writeI32(v: 0); # debug_abbrev_offset
		infoOut:writeU8(v: 8);  # address_size

		# Compile Unit DIE (Abbrev 1)
		writeUleb128(buf: infoOut, val: 1);
		infoOut:writeI32(v: addDbgStr(strOut: strOut, strOffs: strOffs, text: 'specnative'));
		infoOut:writeU16(v: 0x000C); # DW_LANG_C99
		infoOut:writeI32(v: addDbgStr(strOut: strOut, strOffs: strOffs, text: if({ mainFile != '' }, { mainFile }, { '<spec>' })));
		infoOut:writeI32(v: addDbgStr(strOut: strOut, strOffs: strOffs, text: if({ compDir != '' }, { compDir }, { '.' })));
		infoOut:writeU64(v: textVaddr);
		infoOut:writeU64(v: textLen);
		infoOut:writeI32(v: 0); # DW_AT_stmt_list = 0

		# Base type DIEs (kinds 0..7)
		local Array of Int is typeDieOffs: Array();
		local [String] is bNames: ['Int', 'Float', 'Float32', 'Boolean', 'Byte', 'Int16', 'Int32'];
		local [Int] is bEncs: [0x05, 0x04, 0x04, 0x02, 0x07, 0x05, 0x05]; # signed, float, float, bool, unsigned, signed, signed
		local [Int] is bSizes: [8, 8, 4, 1, 1, 2, 4];
		times bNames:length() { (Int is ti)
			typeDieOffs:add(item: infoOut:length() - cuStart);
			writeUleb128(buf: infoOut, val: 2);
			infoOut:writeI32(v: addDbgStr(strOut: strOut, strOffs: strOffs, text: bNames:get(index: ti)));
			infoOut:writeU8(v: bEncs:get(index: ti));
			infoOut:writeU8(v: bSizes:get(index: ti));
		}
		# Kind 7: void* pointer type (Abbrev 3)
		typeDieOffs:add(item: infoOut:length() - cuStart);
		writeUleb128(buf: infoOut, val: 3);
		infoOut:writeU8(v: 8);

		# Subprogram DIEs + variable children
		times fnDbgNames:length() { (Int is fi)
			local Int is fStart: fnDbgStarts:get(index: fi, default: 0);
			local Int is fEnd: fnDbgEnds:get(index: fi, default: fStart);
			local Int is fLen: if({ fEnd > fStart }, { fEnd - fStart }, { 1 });
			local Int is fFile: fnDbgFileIds:get(index: fi, default: 1);
			writeUleb128(buf: infoOut, val: 4);
			infoOut:writeI32(v: addDbgStr(strOut: strOut, strOffs: strOffs, text: fnDbgNames:get(index: fi, default: '')));
			infoOut:writeI32(v: fFile);
			infoOut:writeI32(v: fnDbgLines:get(index: fi, default: 1));
			infoOut:writeU64(v: textVaddr + fStart);
			infoOut:writeU64(v: fLen);
			# DW_AT_frame_base = [DW_OP_reg6 (rbp = 0x56)]
			writeUleb128(buf: infoOut, val: 1);
			infoOut:writeU8(v: 0x56);

			local Int is vStart: fnDbgVarStarts:get(index: fi, default: 0);
			local Int is vCount: fnDbgVarCounts:get(index: fi, default: 0);
			times vCount { (Int is vi)
				local Int is idx: vStart + vi;
				local Boolean is isP: varIsParams:get(index: idx, default: false);
				writeUleb128(buf: infoOut, val: if({ isP }, { 5 }, { 6 }));
				infoOut:writeI32(v: addDbgStr(strOut: strOut, strOffs: strOffs, text: varNames:get(index: idx, default: '')));
				infoOut:writeI32(v: fFile);
				infoOut:writeI32(v: varLines:get(index: idx, default: 1));
				local Int is tk: varTypeKinds:get(index: idx, default: 0);
				infoOut:writeI32(v: typeDieOffs:get(index: tk, default: 0));
				# DW_AT_location = [DW_OP_fbreg (0x91), sleb128(rbpDisp)]
				local ByteBuf is locBuf: ();
				locBuf:writeU8(v: 0x91);
				writeSleb128(buf: locBuf, val: varDisps:get(index: idx, default: 0));
				writeUleb128(buf: infoOut, val: locBuf:length());
				infoOut:writeBuf(other: locBuf);
			}
			infoOut:writeU8(v: 0); # end of subprogram children
		}
		infoOut:writeU8(v: 0); # end of CU children
		infoOut:patchI32(offset: cuStart, v: infoOut:length() - cuBodyStart);
	}

	local Function of Int is addDbgStr(ByteBuf is strOut, Map of Int is strOffs, String is text){
		if { strOffs:has(key: text) } then {
			return strOffs:get(key: text, default: 0);
		}
		local Int is off: strOut:length();
		strOut:writeString(text: text, nulTerminate: true);
		strOffs:set(key: text, value: off);
		return off;
	}
}
