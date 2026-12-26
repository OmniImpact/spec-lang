#! Package base:compiler:llvm
#! Emits LLVM IR types, casts, instructions, functions, C-string globals,
#! and DWARF debug metadata nodes for an IrModule.

Class is LlvmInstEmitter{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrParam, IrFunction, IrStruct, IrDebugVar]],
		['base', 'compiler', 'llvm', LlvmStructLayout],
		['base', 'struct', [Array, Map]]
	];

	Boolean is debugMode: false;
	Boolean is useComdatWeakOdr: false;
	Map of Boolean is acyclicStructs: Map();
	Map of Boolean is headerStructs: Map();
	Map of Boolean is invariantLoadSlots: Map();
	[String] is dbgNodes: [];
	Map of Int is dbgFileIds: Map();
	Map of Int is dbgLocIds: Map();
	Map of Int is dbgTypeIds: Map();
	Map of Int is dbgStructPtrIds: Map();
	Int is dbgUnitId: 0;
	Int is dbgEmptyId: 1;
	Int is dbgSubTypeId: 2;
	Int is dbgDefaultFileId: 3;
	Int is abiTmpSeq: 0;

	local Function of Int is addDbgNode(String is body){
		local Int is id: dbgNodes:length();
		dbgNodes:push(item: "!{{id}} = {{body}}");
		return id;
	}

	local Function of Int is irTypeByteSize(IrType is ty){
		return match(on: ty, when: [
			IrType:I1: { 1 },
			IrType:I8: { 1 },
			IrType:I16: { 2 },
			IrType:I32: { 4 },
			IrType:F32: { 4 },
			IrType:I128: { 16 },
			else: { 8 }
		]);
	}

	local Function of Int is dbgTypeForIr(IrType is ty){
		return match(on: ty, when: [
			IrType:I1: { dbgTypeIds:get(key: 'Boolean', default: 0) },
			IrType:I8: { dbgTypeIds:get(key: 'Byte', default: 0) },
			IrType:I16: { dbgTypeIds:get(key: 'Int16', default: 0) },
			IrType:I32: { dbgTypeIds:get(key: 'Int32', default: 0) },
			IrType:F32: { dbgTypeIds:get(key: 'Float32', default: 0) },
			IrType:F64: { dbgTypeIds:get(key: 'Float', default: 0) },
			IrType:Ptr: { dbgTypeIds:get(key: 'ptr', default: 0) },
			else: { dbgTypeIds:get(key: 'Int', default: 0) }
		]);
	}

	local Function is registerDebugStruct(IrStruct is st){
		local Map of String is fieldSpecTypes: Map();
		local Int is mfCount: st:metaFieldNames:length();
		times mfCount { (Int is mfi)
			if { mfi < st:metaFieldTypes:length() } then {
				fieldSpecTypes:set(
					key: st:metaFieldNames:get(index: mfi),
					value: st:metaFieldTypes:get(index: mfi)
				);
			}
		}
		local Array of String is memberRefs: Array();
		local Int is byteOff: 0;
		local Int is fCount: st:fieldTypes:length();
		local Int is fi: 0;
		while { fi < fCount } {
			local IrType is fty: st:fieldTypes:get(index: fi);
			local Int is sz: irTypeByteSize(ty: fty);
			local Int is rem: byteOff % sz;
			if { rem != 0 } then { byteOff: byteOff + (sz - rem); }
			local String is fname: if({ fi < st:fieldNames:length() }, { st:fieldNames:get(index: fi) }, { '' });
			local Boolean is isHeader: fname == '' || fname == 'rc' || fname == 'type_name' || fname == 'vtable';
			if { !isHeader } then {
				local String is fSpecTy: fieldSpecTypes:get(key: fname, default: '');
				local Int is fDbgTy: debugTypeIdForVar(irType: fty, specType: fSpecTy);
				local String is escF: escapeDebugStr(s: fname);
				local Int is mId: addDbgNode(
					body: "!DIDerivedType(tag: DW_TAG_member, name: \"{{escF}}\", file: !{{dbgDefaultFileId}}, line: 1, baseType: !{{fDbgTy}}, size: {{sz * 8}}, offset: {{byteOff * 8}})"
				);
				memberRefs:add(item: "!{{mId}}");
			}
			byteOff: byteOff + sz;
			fi++;
		}
		local Int is padRem: byteOff % 8;
		if { padRem != 0 } then { byteOff: byteOff + (8 - padRem); }
		if { byteOff == 0 } then { byteOff: 8; }
		local String is joinedMembers: memberRefs:join(separator: ', ');
		local String is openB: '!{';
		local String is closeB: '}';
		local String is elemsBody: "{{openB}}{{joinedMembers}}{{closeB}}";
		local Int is elemsId: if({ memberRefs:length() > 0 }, { addDbgNode(body: elemsBody) }, { dbgEmptyId });
		local String is escName: escapeDebugStr(s: st:name);
		local Int is stId: addDbgNode(
			body: "!DICompositeType(tag: DW_TAG_structure_type, name: \"{{escName}}\", file: !{{dbgDefaultFileId}}, line: 1, size: {{byteOff * 8}}, elements: !{{elemsId}})"
		);
		local Int is ptrId: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{{stId}}, size: 64)");
		dbgStructPtrIds:set(key: st:name, value: ptrId);
		if { st:qualifiedName != '' && st:qualifiedName != st:name } then {
			dbgStructPtrIds:set(key: st:qualifiedName, value: ptrId);
		}
	}

	local Function is initBuiltinDebugTypes(){
		dbgTypeIds:set(key: 'Int', value: addDbgNode(body: '!DIBasicType(name: "Int", size: 64, encoding: DW_ATE_signed)'));
		dbgTypeIds:set(key: 'Int32', value: addDbgNode(body: '!DIBasicType(name: "Int32", size: 32, encoding: DW_ATE_signed)'));
		dbgTypeIds:set(key: 'Int16', value: addDbgNode(body: '!DIBasicType(name: "Int16", size: 16, encoding: DW_ATE_signed)'));
		dbgTypeIds:set(key: 'Byte', value: addDbgNode(body: '!DIBasicType(name: "Byte", size: 8, encoding: DW_ATE_unsigned_char)'));
		dbgTypeIds:set(key: 'Boolean', value: addDbgNode(body: '!DIBasicType(name: "Boolean", size: 8, encoding: DW_ATE_boolean)'));
		dbgTypeIds:set(key: 'Float', value: addDbgNode(body: '!DIBasicType(name: "Float", size: 64, encoding: DW_ATE_float)'));
		dbgTypeIds:set(key: 'Float32', value: addDbgNode(body: '!DIBasicType(name: "Float32", size: 32, encoding: DW_ATE_float)'));
		local Int is charTy: addDbgNode(body: '!DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)');
		local Int is cstrTy: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{{charTy}}, size: 64)");
		local Int is voidPtr: addDbgNode(body: '!DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)');
		local Int is i64Ty: dbgTypeIds:get(key: 'Int', default: 0);
		dbgTypeIds:set(key: 'ptr', value: voidPtr);

		# SpecBuf (String)
		local Int is sbData: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_member, name: \"data\", file: !{{dbgDefaultFileId}}, line: 1, baseType: !{{cstrTy}}, size: 64, offset: 0)");
		local Int is sbLen: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_member, name: \"length\", file: !{{dbgDefaultFileId}}, line: 1, baseType: !{{i64Ty}}, size: 64, offset: 64)");
		local Int is sbElems: addDbgNode(body: "!{!{{sbData}}, !{{sbLen}}}");
		local Int is sbStruct: addDbgNode(body: "!DICompositeType(tag: DW_TAG_structure_type, name: \"SpecBuf\", file: !{{dbgDefaultFileId}}, line: 1, size: 128, elements: !{{sbElems}})");
		local Int is sbPtr: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{{sbStruct}}, size: 64)");
		dbgTypeIds:set(key: 'String', value: sbPtr);

		# SpecArray
		local Int is saData: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_member, name: \"data\", file: !{{dbgDefaultFileId}}, line: 1, baseType: !{{voidPtr}}, size: 64, offset: 0)");
		local Int is saLen: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_member, name: \"length\", file: !{{dbgDefaultFileId}}, line: 1, baseType: !{{i64Ty}}, size: 64, offset: 64)");
		local Int is saElems: addDbgNode(body: "!{!{{saData}}, !{{saLen}}}");
		local Int is saStruct: addDbgNode(body: "!DICompositeType(tag: DW_TAG_structure_type, name: \"SpecArray\", file: !{{dbgDefaultFileId}}, line: 1, size: 128, elements: !{{saElems}})");
		local Int is saPtr: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{{saStruct}}, size: 64)");
		dbgTypeIds:set(key: 'Array', value: saPtr);

		# SpecMap & SpecClosure
		local Int is smStruct: addDbgNode(body: "!DICompositeType(tag: DW_TAG_structure_type, name: \"SpecMap\", file: !{{dbgDefaultFileId}}, line: 1, size: 64, elements: !{{dbgEmptyId}})");
		dbgTypeIds:set(key: 'Map', value: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{{smStruct}}, size: 64)"));
		local Int is scStruct: addDbgNode(body: "!DICompositeType(tag: DW_TAG_structure_type, name: \"SpecClosure\", file: !{{dbgDefaultFileId}}, line: 1, size: 64, elements: !{{dbgEmptyId}})");
		dbgTypeIds:set(key: 'Function', value: addDbgNode(body: "!DIDerivedType(tag: DW_TAG_pointer_type, baseType: !{{scStruct}}, size: 64)"));
	}

	Function is initDebugState([IrStruct] is structs: []){
		dbgNodes: [
			'!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !3, producer: "spec", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug, enums: !1)',
			'!1 = !{}',
			'!2 = !DISubroutineType(types: !1)',
			'!3 = !DIFile(filename: "spec", directory: ".")'
		];
		dbgFileIds: Map();
		dbgLocIds: Map();
		dbgTypeIds: Map();
		dbgStructPtrIds: Map();
		initBuiltinDebugTypes();
		times structs:length() { (Int is si)
			registerDebugStruct(st: structs:get(index: si));
		}
	}

	local Function of Int is debugTypeIdForVar(IrType is irType, String is specType){
		if { irType != IrType:Ptr } then {
			return dbgTypeForIr(ty: irType);
		}
		if { specType == 'String' || specType == 'Str' } then {
			return dbgTypeIds:get(key: 'String', default: 0);
		}
		if { specType == 'Array' || specType:startsWith(prefix: 'Array__') || specType:startsWith(prefix: 'Array of ') } then {
			return dbgTypeIds:get(key: 'Array', default: 0);
		}
		if { specType == 'Map' || specType:startsWith(prefix: 'Map__') || specType:startsWith(prefix: 'Map of ') || specType:startsWith(prefix: 'Map[') } then {
			return dbgTypeIds:get(key: 'Map', default: 0);
		}
		if { specType == 'Function' } then {
			return dbgTypeIds:get(key: 'Function', default: 0);
		}
		if { dbgStructPtrIds:has(key: specType) } then {
			return dbgStructPtrIds:get(key: specType, default: 0);
		}
		return dbgTypeIds:get(key: 'ptr', default: 0);
	}

	Function of String is llvmType(IrType is ty){
		return match(on: ty, when: [
			IrType:Void: { 'void' },
			IrType:I1: { 'i1' },
			IrType:I8: { 'i8' },
			IrType:I16: { 'i16' },
			IrType:I32: { 'i32' },
			IrType:I64: { 'i64' },
			IrType:I128: { 'i128' },
			IrType:F32: { 'float' },
			IrType:F64: { 'double' },
			IrType:Ptr: { 'ptr' }
		]);
	}

	local Function of Int is irIntBits(IrType is ty){
		return match(on: ty, when: [
			IrType:I1: { 1 },
			IrType:I8: { 8 },
			IrType:I16: { 16 },
			IrType:I32: { 32 },
			IrType:I64: { 64 },
			IrType:I128: { 128 },
			else: { 0 }
		]);
	}

	local Function of Boolean is isFloatIr(IrType is ty){
		return ty == IrType:F32 || ty == IrType:F64;
	}

	Function of String is emitCast(String is dst, String is val, IrType is fromType, IrType is toType, Boolean is isUnsigned){
		local String is ft: llvmType(ty: fromType);
		local String is tt: llvmType(ty: toType);
		local Int is fBits: irIntBits(ty: fromType);
		local Int is tBits: irIntBits(ty: toType);
		local Boolean is fFloat: isFloatIr(ty: fromType);
		local Boolean is tFloat: isFloatIr(ty: toType);
		if { fromType == toType } then {
			if { fFloat } then { return "{{dst}} = fadd {{tt}} 0.0, {{val}}"; }
			if { fBits > 0 } then { return "{{dst}} = add {{tt}} 0, {{val}}"; }
			return "{{dst}} = bitcast {{ft}} {{val}} to {{tt}}";
		}
		if { fBits > 0 && tBits > 0 } then {
			if { toType == IrType:I1 } then { return "{{dst}} = icmp ne {{ft}} {{val}}, 0"; }
			if { fromType == IrType:I1 } then { return "{{dst}} = zext i1 {{val}} to {{tt}}"; }
			if { fBits > tBits } then { return "{{dst}} = trunc {{ft}} {{val}} to {{tt}}"; }
			if { isUnsigned } then { return "{{dst}} = zext {{ft}} {{val}} to {{tt}}"; }
			return "{{dst}} = sext {{ft}} {{val}} to {{tt}}";
		}
		if { fFloat && tFloat } then {
			if { fromType == IrType:F32 } then { return "{{dst}} = fpext float {{val}} to double"; }
			return "{{dst}} = fptrunc double {{val}} to float";
		}
		if { fBits > 0 && tFloat } then {
			if { isUnsigned || fromType == IrType:I1 } then { return "{{dst}} = uitofp {{ft}} {{val}} to {{tt}}"; }
			return "{{dst}} = sitofp {{ft}} {{val}} to {{tt}}";
		}
		if { fFloat && tBits > 0 } then {
			if { toType == IrType:I1 } then { return "{{dst}} = fcmp one {{ft}} {{val}}, 0.0"; }
			if { isUnsigned } then { return "{{dst}} = fptoui {{ft}} {{val}} to {{tt}}"; }
			return "{{dst}} = fptosi {{ft}} {{val}} to {{tt}}";
		}
		if { fBits > 0 && toType == IrType:Ptr } then { return "{{dst}} = inttoptr {{ft}} {{val}} to ptr"; }
		if { fromType == IrType:Ptr && tBits > 0 } then {
			local String is pv: if({ val == '0' }, { 'null' }, { val });
			return "{{dst}} = ptrtoint ptr {{pv}} to {{tt}}";
		}
		if { fromType == IrType:F64 && toType == IrType:Ptr } then {
			local String is bits64: "{{dst}}_bits";
			return "{{bits64}} = bitcast double {{val}} to i64\n  {{dst}} = inttoptr i64 {{bits64}} to ptr";
		}
		if { fromType == IrType:Ptr && toType == IrType:F64 } then {
			local String is bits64: "{{dst}}_bits";
			local String is pv64: if({ val == '0' }, { 'null' }, { val });
			return "{{bits64}} = ptrtoint ptr {{pv64}} to i64\n  {{dst}} = bitcast i64 {{bits64}} to double";
		}
		if { fromType == IrType:F32 && toType == IrType:Ptr } then {
			local String is bits32: "{{dst}}_bits";
			return "{{bits32}} = bitcast float {{val}} to i32\n  {{dst}} = inttoptr i32 {{bits32}} to ptr";
		}
		if { fromType == IrType:Ptr && toType == IrType:F32 } then {
			local String is bits32: "{{dst}}_bits";
			local String is pv32: if({ val == '0' }, { 'null' }, { val });
			return "{{bits32}} = ptrtoint ptr {{pv32}} to i32\n  {{dst}} = bitcast i32 {{bits32}} to float";
		}
		return "{{dst}} = bitcast {{ft}} {{val}} to {{tt}}";
	}

	Function of Int is internDebugFile(String is path){
		local String is norm: if({ path != '' }, { path }, { '<spec>' });
		if { dbgFileIds:has(key: norm) } then {
			return dbgFileIds:get(key: norm, default: 0);
		}
		local Int is lastSlash: -1;
		local Int is n: norm:length();
		times n { (Int is idx)
			if { norm:byteAt(index: idx, default: 0) == 47 } then { lastSlash: idx; }
		}
		local String is dir: '.';
		local String is file: norm;
		if { lastSlash >= 0 } then {
			dir: if({ lastSlash == 0 }, { '/' }, { norm:substring(start: 0, end: lastSlash) });
			file: norm:substring(start: lastSlash + 1, end: n);
		}
		local Int is id: dbgNodes:length();
		local String is escFile: escapeDebugStr(s: file);
		local String is escDir: escapeDebugStr(s: dir);
		dbgNodes:push(item: "!{{id}} = !DIFile(filename: \"{{escFile}}\", directory: \"{{escDir}}\")");
		dbgFileIds:set(key: norm, value: id);
		return id;
	}

	Function of Int is internDebugLoc(Int is spId, Int is line, Int is col: 1){
		local Int is effLine: if({ line > 0 }, { line }, { 1 });
		local Int is effCol: if({ col > 0 }, { col }, { 1 });
		local String is key: "{{spId}}:{{effLine}}:{{effCol}}";
		if { dbgLocIds:has(key: key) } then {
			return dbgLocIds:get(key: key, default: 0);
		}
		local Int is id: dbgNodes:length();
		dbgNodes:push(item: "!{{id}} = !DILocation(line: {{effLine}}, column: {{effCol}}, scope: !{{spId}})");
		dbgLocIds:set(key: key, value: id);
		return id;
	}

	local Function of String is escapeDebugStr(String is s){
		local Array of String is parts: Array();
		local Int is len: s:length();
		times len { (Int is i)
			local Int is b: s:byteAt(index: i, default: 0);
			if { b == 34 } then {
				parts:add(item: '\\"');
			} else {
				if { b == 92 } then {
					parts:add(item: '\\\\');
				} else {
					parts:add(item: s:substring(start: i, end: i + 1));
				}
			}
		}
		return parts:join(separator: '');
	}

	local Function of String is appendDbgToInst(String is ir, Int is locId){
		local String is suffix: ", !dbg !{{locId}}";
		local Array of String is parts: ir:split(delimiter: "\n");
		if { parts:length() <= 1 } then {
			return "{{ir}}{{suffix}}";
		}
		local Array of String is out: Array();
		times parts:length() { (Int is pi)
			out:add(item: "{{parts:get(index: pi, default: '')}}{{suffix}}");
		}
		return out:join(separator: "\n");
	}

	Function of String is emitDebugMetadata(){
		local Int is cuFileId: dbgDefaultFileId;
		local Int is dwarfVerId: dbgNodes:length();
		dbgNodes:push(item: "!{{dwarfVerId}} = !{i32 7, !\"Dwarf Version\", i32 5}");
		local Int is dbgVerId: dbgNodes:length();
		dbgNodes:push(item: "!{{dbgVerId}} = !{i32 2, !\"Debug Info Version\", i32 3}");
		local String is cuLine: "!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !{{cuFileId}}, producer: \"spec\", isOptimized: false, runtimeVersion: 0, emissionKind: FullDebug, enums: !1, splitDebugInlining: false, nameTableKind: None)";
		dbgNodes:set(index: 0, item: cuLine);

		local Array of String is out: Array([
			"!llvm.dbg.cu = !{!0}\n",
			"!llvm.module.flags = !{!{{dwarfVerId}}, !{{dbgVerId}}}\n\n"
		]);
		each dbgNodes { (String is node)
			out:add(item: "{{node}}\n");
		}
		return out:join(separator: '');
	}

	Function of String is emitCStrGlobal(String is sym, String is val, String is linkage: 'private', Boolean is significantAddr: false){
		local Int is byteLen: val:length() + 1;
		local String is esc: escapeLlvmBytes(s: val);
		local String is addrAttr: if({ significantAddr }, { '' }, { 'unnamed_addr ' });
		return "{{sym}} = {{linkage}} {{addrAttr}}constant [{{byteLen}} x i8] c\"{{esc}}\\00\"\n";
	}

	local Function of String is escapeLlvmBytes(Str is s){
		local Str is hex: '0123456789ABCDEF';
		local Array of String is parts: Array();
		local Int is len: s:length();
		times len { (Int is i)
			local Int is b: s:byteAt(index: i, default: 0);
			if { b < 32 || b >= 127 || b == 34 || b == 92 } then {
				local Int is hi: (b >> 4) & 15;
				local Int is lo: b & 15;
				parts:add(item: "\\{{hex:substring(start: hi, end: hi + 1)}}{{hex:substring(start: lo, end: lo + 1)}}");
			} else {
				parts:add(item: s:substring(start: i, end: i + 1));
			}
		}
		return parts:join(separator: '');
	}

	local Function of String is emitDbgDeclareForAlloca(
		IrInst is instObj,
		Map of IrDebugVar is dbgVarBySlot,
		Int is spId,
		Int is fnFileId,
		Int is fnLine,
		Int is instLocId
	){
		local String is allocSlot: match(on: instObj, when: [
			IrInst:Alloca: local Function of String(String is slot, IrType is _ty){ return slot; },
			else: { '' }
		]);
		if { allocSlot == '' || !dbgVarBySlot:has(key: allocSlot) } then { return ''; }
		local IrDebugVar is dv: dbgVarBySlot:get(key: allocSlot, default: IrDebugVar());
		dbgVarBySlot:remove(key: allocSlot);
		local Int is dvTyId: debugTypeIdForVar(irType: dv:irType, specType: dv:specType);
		local Int is dvLine: if({ dv:line > 0 }, { dv:line }, { if({ fnLine > 0 }, { fnLine }, { 1 }) });
		local String is escV: escapeDebugStr(s: dv:name);
		local String is argPart: if({ dv:argIndex > 0 }, { ", arg: {{dv:argIndex}}" }, { '' });
		local Int is varId: addDbgNode(
			body: "!DILocalVariable(name: \"{{escV}}\"{{argPart}}, scope: !{{spId}}, file: !{{fnFileId}}, line: {{dvLine}}, type: !{{dvTyId}})"
		);
		local Int is declLoc: if({ instLocId >= 0 }, { instLocId }, { internDebugLoc(spId: spId, line: dvLine, col: 1) });
		local String is exprStr: if({ dv:isBoxed }, { '!DIExpression(DW_OP_deref)' }, { '!DIExpression()' });
		return "  call void @llvm.dbg.declare(metadata ptr {{allocSlot}}, metadata !{{varId}}, metadata {{exprStr}}), !dbg !{{declLoc}}\n";
	}

	Function of String is emitFunction(IrFunction is fn, Boolean is availableExternally: false){
		local String is retStr: llvmType(ty: fn:retType);
		local Array of String is paramParts: Array();
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			paramParts:add(item: "{{llvmType(ty: p:ty)}} {{p:name}}");
		}
		local String is paramsStr: paramParts:join(separator: ', ');

		if { fn:isExternal } then {
			local String is extParams: paramsStr;
			if { fn:isVariadic } then {
				extParams: if({ extParams == '' }, { '...' }, { "{{extParams}}, ..." });
			}
			return "declare {{retStr}} @{{fn:name}}({{extParams}})\n";
		}

		local String is inlineAttr: if({ fn:alwaysInline && !debugMode }, { ' alwaysinline' }, { '' });
		local Int is spId: -1;
		local Int is fnFileId: dbgDefaultFileId;
		local String is spAttr: '';
		if { debugMode && fn:sourceFile != '' } then {
			fnFileId: internDebugFile(path: fn:sourceFile);
			local Int is fnLine: if({ fn:line > 0 }, { fn:line }, { 1 });
			spId: dbgNodes:length();
			local String is escFn: escapeDebugStr(s: fn:name);
			local String is spNode: "!{{spId}} = distinct !DISubprogram(name: \"{{escFn}}\", scope: !{{fnFileId}}, file: !{{fnFileId}}, line: {{fnLine}}, type: !2, scopeLine: {{fnLine}}, spFlags: DISPFlagDefinition, unit: !0)";
			dbgNodes:push(item: spNode);
			spAttr: " !dbg !{{spId}}";
		}

		local Map of IrDebugVar is dbgVarBySlot: Map();
		if { spId >= 0 } then {
			times fn:debugVars:length() { (Int is dvi)
				local IrDebugVar is dv: fn:debugVars:get(index: dvi);
				if { dv:slot != '' && !dbgVarBySlot:has(key: dv:slot) } then {
					dbgVarBySlot:set(key: dv:slot, value: dv);
				}
			}
		}

		local Boolean is isWeakOdr: !availableExternally && (
			fn:isSpecializedGeneric || fn:name:startsWith(prefix: '__spec_concat_') || fn:name:contains(needle: '__cspec_')
		);
		local String is linkage: if({ availableExternally }, { 'available_externally ' }, { if({ isWeakOdr }, { 'weak_odr ' }, { '' }) });
		local Boolean is emitComdat: isWeakOdr && useComdatWeakOdr;
		local String is comdatDecl: if({ emitComdat }, { "${{fn:name}} = comdat any\n" }, { '' });
		local String is comdatAttr: if({ emitComdat }, { ' comdat' }, { '' });
		local Array of String is out: Array(["{{comdatDecl}}define {{linkage}}{{retStr}} @{{fn:name}}({{paramsStr}}){{inlineAttr}}{{comdatAttr}}{{spAttr}} {\n"]);
		collectInvariantLoadSlots(fn: fn);
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			out:add(item: "{{blk:label}}:\n");
			times blk:insts:length() { (Int is ii)
				local IrInst is instObj: blk:insts:get(index: ii);
				local String is instStr: emitInst(inst: instObj);
				local Int is instLocId: -1;
				if { spId >= 0 } then {
					local Int is ln: blk:instLines:get(index: ii);
					if { ln <= 0 } then { ln: fn:line; }
					local Int is cl: if({ ii < blk:instCols:length() }, { blk:instCols:get(index: ii) }, { 1 });
					instLocId: internDebugLoc(spId: spId, line: ln, col: cl);
					instStr: appendDbgToInst(ir: instStr, locId: instLocId);
				}
				out:add(item: "  {{instStr}}\n");
				if { spId >= 0 && dbgVarBySlot:length() > 0 } then {
					local String is declLine: emitDbgDeclareForAlloca(
						instObj: instObj,
						dbgVarBySlot: dbgVarBySlot,
						spId: spId,
						fnFileId: fnFileId,
						fnLine: fn:line,
						instLocId: instLocId
					);
					if { declLine != '' } then { out:add(item: declLine); }
				}
			}
		}
		out:add(item: "}\n");
		invariantLoadSlots: Map();
		return out:join(separator: '');
	}

	## Identifies pointer slots targeting immutable object header fields
	## (type_name at index 0, vtable at index 1) and constant vtable function
	## slots so LLVM can attach !invariant.load and CSE/hoist dispatch loads.
	local Function is collectInvariantLoadSlots(IrFunction is fn){
		invariantLoadSlots: Map();
		if { headerStructs:length() == 0 } then { return; }
		local Map of Boolean is storedSlots: Map();
		local Map of Boolean is hdrFieldPtrs: Map();
		local Map of Boolean is vtFieldPtrs: Map();
		local Map of Boolean is vtRegs: Map();
		local Map of Boolean is vtSlotPtrs: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						storedSlots:set(key: slot, value: true);
					},
					IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){
						if { (fieldIndex == 0 || fieldIndex == 1) && headerStructs:get(key: structName, default: false) } then {
							hdrFieldPtrs:set(key: dst, value: true);
							if { fieldIndex == 1 } then { vtFieldPtrs:set(key: dst, value: true); }
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						if { ty == IrType:Ptr && vtFieldPtrs:has(key: slot) } then {
							vtRegs:set(key: dst, value: true);
						}
					},
					IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
						if { vtRegs:has(key: basePtr) } then {
							vtSlotPtrs:set(key: dst, value: true);
						}
					},
					else: { }
				]
			}
		}
		each hdrFieldPtrs:keys() { (String is slot)
			if { !storedSlots:has(key: slot) } then {
				invariantLoadSlots:set(key: slot, value: true);
			}
		}
		each vtSlotPtrs:keys() { (String is slot)
			if { !storedSlots:has(key: slot) } then {
				invariantLoadSlots:set(key: slot, value: true);
			}
		}
	}

	local Function of String is formatCallArgs([IrType] is argTypes, [String] is args){
		local Array of String is parts: Array();
		times args:length() { (Int is ai)
			parts:add(item: "{{llvmType(ty: argTypes:get(index: ai))}} {{args:get(index: ai, default: '')}}");
		}
		return parts:join(separator: ', ');
	}

	local Function of Boolean is hasCustomVisitOrAny(IrStruct is st){
		local Boolean is found: false;
		each st:vtableMethodNames { (String is mn)
			if { mn == 'visitArc' } then { found: true; }
		}
		each st:metaMethodNames { (String is mn)
			if { mn == 'visitArc' } then { found: true; }
		}
		local Int is fi: 2;
		while { fi < st:fieldNames:length() && !found } {
			if { st:fieldNames:get(index: fi):startsWith(prefix: '_arc_') } then { found: true; }
			fi++;
		}
		return found;
	}

	local Function of Boolean is isScalarOrStringType(String is ft){
		return ft == 'String' || ft == 'Str' || ft == 'Int' || ft == 'Int8' || ft == 'Int16'
			|| ft == 'Int32' || ft == 'Int64' || ft == 'Int128' || ft == 'ISize'
			|| ft == 'UInt8' || ft == 'UInt16' || ft == 'UInt32' || ft == 'UInt64'
			|| ft == 'UInt128' || ft == 'USize' || ft == 'Float' || ft == 'Float32'
			|| ft == 'Float64' || ft == 'Boolean' || ft == 'Byte' || ft == 'Rune'
			|| ft == 'RawPtr';
	}

	local Function of Boolean is pushTypeDep(String is ft, Map of String is nameByKey, [String] is outDeps){
		if { isScalarOrStringType(ft: ft) } then { return true; }
		local String is depName: nameByKey:get(key: ft, default: '');
		if { depName != '' } then {
			outDeps:push(item: depName);
			return true;
		}
		return false;
	}

	local Function of Boolean is collectSpecializedContainerDeps(String is sname, Map of String is nameByKey, [String] is outDeps){
		if { sname:startsWith(prefix: 'Array__') } then {
			return pushTypeDep(ft: sname:substring(start: 7, end: sname:length()), nameByKey: nameByKey, outDeps: outDeps);
		}
		if { sname:startsWith(prefix: 'List__') } then {
			return pushTypeDep(ft: sname:substring(start: 6, end: sname:length()), nameByKey: nameByKey, outDeps: outDeps);
		}
		if { sname:startsWith(prefix: 'Map__') } then {
			local String is rest: sname:substring(start: 5, end: sname:length());
			local Int is sep: rest:indexOf(search: '__', default: -1);
			if { sep <= 0 } then { return false; }
			local String is kType: rest:substring(start: 0, end: sep);
			local String is vType: rest:substring(start: sep + 2, end: rest:length());
			if { vType:contains(needle: '__') } then { return false; }
			return pushTypeDep(ft: kType, nameByKey: nameByKey, outDeps: outDeps)
				&& pushTypeDep(ft: vType, nameByKey: nameByKey, outDeps: outDeps);
		}
		return false;
	}

	local Function of Boolean is collectStructDeps(IrStruct is st, Map of String is nameByKey, Map of Boolean is customVisit, [String] is outDeps){
		if { st:isAnonymous || st:name == 'SpecUnion' } then { return false; }
		if { st:name:startsWith(prefix: 'Array__') || st:name:startsWith(prefix: 'List__') || st:name:startsWith(prefix: 'Map__') } then {
			return collectSpecializedContainerDeps(sname: st:name, nameByKey: nameByKey, outDeps: outDeps);
		}
		if { customVisit:get(key: st:name, default: false) } then { return false; }
		local Map[Int, String] is typeByIdx: Map();
		local Int is mfCount: st:metaFieldIndices:length();
		times mfCount { (Int is mfi)
			if { mfi < st:metaFieldTypes:length() } then {
				typeByIdx:set(key: st:metaFieldIndices:get(index: mfi), value: st:metaFieldTypes:get(index: mfi));
			}
		}
		local Boolean is candidate: true;
		local Int is arcFields: 0;
		local Int is fi: 2;
		while { fi < st:fieldIsArc:length() && candidate } {
			if { st:fieldIsArc:get(index: fi) } then {
				arcFields++;
				local String is ft: typeByIdx:get(key: fi, default: '');
				if { ft == 'String' || ft == 'Str' } then {
					# Immutable strings cannot form reference cycles.
				} else {
					local String is depName: nameByKey:get(key: ft, default: '');
					if { depName != '' } then {
						outDeps:push(item: depName);
					} else {
						candidate: false;
					}
				}
			}
			fi++;
		}
		if { candidate && arcFields == 0 && st:visitFn != '' && st:visitFn != 'null' } then {
			return false;
		}
		return candidate;
	}

	local Function of Boolean is typeTreeAcyclic(String is clsName, Map of Boolean is acyclic, Map[String, [String]] is children){
		local [String] is stack: [clsName];
		local Map of Boolean is visited: Map();
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			if { !visited:has(key: cur) } then {
				visited:set(key: cur, value: true);
				if { !acyclic:get(key: cur, default: false) } then { return false; }
				local [String] is subs: children:get(key: cur, default: []);
				each subs { (String is sub)
					if { !visited:has(key: sub) } then {
						stack:push(item: sub);
					}
				}
			}
		}
		return true;
	}

	local Function is markCustomVisitDescendants([IrStruct] is structs, Map[String, [String]] is children, Map of Boolean is customVisit){
		local [String] is stack: [];
		each structs { (IrStruct is st)
			if { hasCustomVisitOrAny(st: st) } then {
				customVisit:set(key: st:name, value: true);
				stack:push(item: st:name);
			}
		}
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			local [String] is subs: children:get(key: cur, default: []);
			each subs { (String is sub)
				if { !customVisit:get(key: sub, default: false) } then {
					customVisit:set(key: sub, value: true);
					stack:push(item: sub);
				}
			}
		}
	}

	local Function of Boolean is typeTreeInSet(
		String is clsName, Map of Boolean is setA, Map of Boolean is setB, Map[String, [String]] is children
	){
		local [String] is stack: [clsName];
		local Map of Boolean is visited: Map();
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			if { !visited:has(key: cur) } then {
				visited:set(key: cur, value: true);
				if { !setA:get(key: cur, default: false) && !setB:get(key: cur, default: false) } then { return false; }
				local [String] is subs: children:get(key: cur, default: []);
				each subs { (String is sub)
					if { !visited:has(key: sub) } then {
						stack:push(item: sub);
					}
				}
			}
		}
		return true;
	}

	local Function is markPureImmutableEnums(
		[IrStruct] is pending,
		Map[String, [String]] is depsMap,
		Map[String, [String]] is children
	){
		local Map of Boolean is pureEnum: Map();
		local [String] is enumStack: ['Enum'];
		local Map of Boolean is enumVisited: Map();
		while { enumStack:length() > 0 } {
			local String is cur: enumStack:pop();
			if { !enumVisited:has(key: cur) } then {
				enumVisited:set(key: cur, value: true);
				local [String] is subs: children:get(key: cur, default: []);
				each subs { (String is sub)
					if { !enumVisited:has(key: sub) } then {
						enumStack:push(item: sub);
					}
				}
			}
		}
		each pending { (IrStruct is st)
			if { enumVisited:has(key: st:name) && !acyclicStructs:get(key: st:name, default: false) } then {
				pureEnum:set(key: st:name, value: true);
			}
		}
		if { pureEnum:length() == 0 } then { return; }
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			each pending { (IrStruct is st)
				if { pureEnum:get(key: st:name, default: false) } then {
					local [String] is deps: depsMap:get(key: st:name, default: []);
					local Boolean is allOk: true;
					local Int is di: 0;
					while { di < deps:length() && allOk } {
						if { !typeTreeInSet(clsName: deps:get(index: di), setA: acyclicStructs, setB: pureEnum, children: children) } then {
							allOk: false;
						}
						di++;
					}
					if { !allOk } then {
						pureEnum:set(key: st:name, value: false);
						changed: true;
					}
				}
			}
		}
		each pending { (IrStruct is st)
			if { pureEnum:get(key: st:name, default: false) } then {
				acyclicStructs:set(key: st:name, value: true);
			}
		}
	}

	local Function is propagateAcyclicFixedPoint(
		[IrStruct] is pending,
		Map[String, [String]] is depsMap,
		Map[String, [String]] is children
	){
		local Boolean is changed: true;
		while { changed } {
			changed: false;
			each pending { (IrStruct is st)
				if { !acyclicStructs:get(key: st:name, default: false) } then {
					local [String] is deps: depsMap:get(key: st:name, default: []);
					local Boolean is allOk: true;
					local Int is di: 0;
					while { di < deps:length() && allOk } {
						if { !typeTreeAcyclic(clsName: deps:get(index: di), acyclic: acyclicStructs, children: children) } then {
							allOk: false;
						}
						di++;
					}
					if { allOk } then {
						acyclicStructs:set(key: st:name, value: true);
						changed: true;
					}
				}
			}
		}
	}

	## Computes the set of provably acyclic structs in [structs] using a bottom-up
	## fixed-point pass (plus greatest-fixed-point analysis for immutable Enum
	## hierarchies) so self-referential mutable classes, container-bearing,
	## closure-bearing, and polymorphic cyclic hierarchies stay conservatively cyclic.
	Function is initAcyclicStructs([IrStruct] is structs){
		acyclicStructs: Map();
		headerStructs: Map();
		local Map of String is nameByKey: Map();
		local Map[String, [String]] is children: Map();
		each structs { (IrStruct is st)
			local Boolean is hasHeader: st:fieldNames:length() >= 2 && st:fieldTypes:length() >= 2;
			if { hasHeader && st:fieldNames:get(index: 0) == 'type_name' && st:fieldNames:get(index: 1) == 'vtable' } then {
				if { st:fieldTypes:get(index: 0) == IrType:Ptr && st:fieldTypes:get(index: 1) == IrType:Ptr } then {
					headerStructs:set(key: st:name, value: true);
				}
			}
			nameByKey:set(key: st:name, value: st:name);
			if { st:qualifiedName != '' && st:qualifiedName != st:name } then {
				if { nameByKey:has(key: st:qualifiedName) } then {
					nameByKey:set(key: st:qualifiedName, value: '');
				} else {
					nameByKey:set(key: st:qualifiedName, value: st:name);
				}
			}
			if { st:fullName != '' } then { nameByKey:set(key: st:fullName, value: st:name); }
		}
		each structs { (IrStruct is st)
			each st:baseNames { (String is b)
				local String is bName: nameByKey:get(key: b, default: '');
				if { bName != '' } then {
					local [String] is list: children:get(key: bName, default: []);
					list:push(item: st:name);
					children:set(key: bName, value: list);
				}
			}
		}
		local Map of Boolean is customVisit: Map();
		markCustomVisitDescendants(structs: structs, children: children, customVisit: customVisit);
		local [IrStruct] is pending: [];
		local Map[String, [String]] is depsMap: Map();
		each structs { (IrStruct is st)
			local [String] is deps: [];
			if { collectStructDeps(st: st, nameByKey: nameByKey, customVisit: customVisit, outDeps: deps) } then {
				if { deps:length() == 0 } then {
					acyclicStructs:set(key: st:name, value: true);
				} else {
					pending:push(item: st);
					depsMap:set(key: st:name, value: deps);
				}
			}
		}
		propagateAcyclicFixedPoint(pending: pending, depsMap: depsMap, children: children);
		markPureImmutableEnums(pending: pending, depsMap: depsMap, children: children);
		propagateAcyclicFixedPoint(pending: pending, depsMap: depsMap, children: children);
	}

	local Function of String is emitAllocObjInst(String is dst, String is structName, String is destroyFn){
		local LlvmStructLayout is hdr: LlvmStructLayout:objHeader();
		local Int is tnIdx: hdr:fieldIndex(name: 'type_name');
		local Int is vtIdx: hdr:fieldIndex(name: 'vtable');
		local String is szPtr: "{{dst}}_szp";
		local String is szVal: "{{dst}}_sz";
		local String is tnPtr: "{{dst}}_tnp";
		local String is vtPtr: "{{dst}}_vtp";
		local String is allocFn: if({ acyclicStructs:get(key: structName, default: false) }, { '@spec_rt_alloc_acyclic' }, { '@spec_rt_alloc' });
		local Array of String is lines: Array([
			"{{szPtr}} = getelementptr %struct.{{structName}}, ptr null, i32 1",
			"  {{szVal}} = ptrtoint ptr {{szPtr}} to i64",
			"  {{dst}} = call ptr {{allocFn}}(i64 {{szVal}}, ptr {{destroyFn}})",
			"  {{tnPtr}} = getelementptr inbounds %struct.{{structName}}, ptr {{dst}}, i32 0, i32 {{tnIdx}}",
			"  store ptr @.typename.{{structName}}, ptr {{tnPtr}}",
			"  {{vtPtr}} = getelementptr inbounds %struct.{{structName}}, ptr {{dst}}, i32 0, i32 {{vtIdx}}",
			"  store ptr @.vtable.{{structName}}, ptr {{vtPtr}}"
		]);
		return lines:join(separator: "\n");
	}

	local Function of String is emitInitStackObjInst(String is dst, String is structName){
		local LlvmStructLayout is hdr: LlvmStructLayout:objHeader();
		local Int is tnIdx: hdr:fieldIndex(name: 'type_name');
		local Int is vtIdx: hdr:fieldIndex(name: 'vtable');
		local String is tnPtr: "{{dst}}_tnp";
		local String is vtPtr: "{{dst}}_vtp";
		local Array of String is lines: Array([
			"store %struct.{{structName}} zeroinitializer, ptr {{dst}}",
			"  {{tnPtr}} = getelementptr inbounds %struct.{{structName}}, ptr {{dst}}, i32 0, i32 {{tnIdx}}",
			"  store ptr @.typename.{{structName}}, ptr {{tnPtr}}",
			"  {{vtPtr}} = getelementptr inbounds %struct.{{structName}}, ptr {{dst}}, i32 0, i32 {{vtIdx}}",
			"  store ptr @.vtable.{{structName}}, ptr {{vtPtr}}"
		]);
		return lines:join(separator: "\n");
	}

	local Function of String is emitCmpInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
		local String is t: llvmType(ty: ty);
		if { isFloatIr(ty: ty) } then {
			local String is fpred: match(on: op, when: [
				'!=': { 'one' },
				'<': { 'olt' },
				'<=': { 'ole' },
				'>': { 'ogt' },
				'>=': { 'oge' },
				else: { 'oeq' }
			]);
			return "{{dst}} = fcmp {{fpred}} {{t}} {{lhs}}, {{rhs}}";
		}
		local String is ipred: match(on: op, when: [
			'!=': { 'ne' },
			'<': { 'slt' },
			'<=': { 'sle' },
			'>': { 'sgt' },
			'>=': { 'sge' },
			'u<': { 'ult' },
			'u<=': { 'ule' },
			'u>': { 'ugt' },
			'u>=': { 'uge' },
			else: { 'eq' }
		]);
		return "{{dst}} = icmp {{ipred}} {{t}} {{lhs}}, {{rhs}}";
	}

	local Function of String is emitIndirectCallAbi(
		String is dst, Boolean is hasDst, String is retAbi, String is retOutPtr,
		String is fnPtr, [String] is argAbis, [String] is args
	){
		local Array of String is lines: Array();
		local Array of String is callArgs: Array();
		local Boolean is isSret: retAbi:startsWith(prefix: 'sret:');
		local Boolean is isRegRet: retAbi:startsWith(prefix: 'reg:');
		if { isSret } then {
			local String is szStr: retAbi:substring(start: 5, end: retAbi:length());
			callArgs:add(item: "ptr sret([{{szStr}} x i8]) align 8 {{retOutPtr}}");
		}
		times argAbis:length() { (Int is ai)
			local String is ab: argAbis:get(index: ai, default: 'i64');
			local String is av: args:get(index: ai, default: '0');
			if { ab:startsWith(prefix: 'byval:') } then {
				local String is szStr: ab:substring(start: 6, end: ab:length());
				callArgs:add(item: "ptr byval([{{szStr}} x i8]) align 8 {{av}}");
			} else if { ab:startsWith(prefix: 'copyptr:') } then {
				local String is szStr: ab:substring(start: 8, end: ab:length());
				abiTmpSeq++;
				local String is tmpAlloca: "%__abi_cp_{{abiTmpSeq}}";
				lines:add(item: "{{tmpAlloca}} = alloca [{{szStr}} x i8], align 8");
				lines:add(item: "call ptr @memcpy(ptr {{tmpAlloca}}, ptr {{av}}, i64 {{szStr}})");
				callArgs:add(item: "ptr {{tmpAlloca}}");
			} else if { ab:startsWith(prefix: 'reg:') } then {
				local String is regTy: ab:substring(start: 4, end: ab:length());
				abiTmpSeq++;
				local String is tmpLd: "%__abi_ld_{{abiTmpSeq}}";
				lines:add(item: "{{tmpLd}} = load {{regTy}}, ptr {{av}}, align 1");
				callArgs:add(item: "{{regTy}} {{tmpLd}}");
			} else {
				callArgs:add(item: "{{ab}} {{av}}");
			}
		}
		local String is argsStr: callArgs:join(separator: ', ');
		if { isSret } then {
			lines:add(item: "call void {{fnPtr}}({{argsStr}})");
		} else if { isRegRet } then {
			local String is regRetTy: retAbi:substring(start: 4, end: retAbi:length());
			abiTmpSeq++;
			local String is tmpRet: "%__abi_ret_{{abiTmpSeq}}";
			lines:add(item: "{{tmpRet}} = call {{regRetTy}} {{fnPtr}}({{argsStr}})");
			lines:add(item: "store {{regRetTy}} {{tmpRet}}, ptr {{retOutPtr}}, align 1");
		} else if { hasDst && retAbi != 'void' } then {
			lines:add(item: "{{dst}} = call {{retAbi}} {{fnPtr}}({{argsStr}})");
		} else {
			lines:add(item: "call {{retAbi}} {{fnPtr}}({{argsStr}})");
		}
		return lines:join(separator: "\n  ");
	}

	Function of String is emitInst(IrInst is inst){
		return match(on: inst, when: [
			IrInst:ConstInt: local Function of String(String is dst, Int is value){
				return "{{dst}} = add i64 0, {{value}}";
			},
			IrInst:ConstIntTy: local Function of String(String is dst, Int is value, IrType is ty){
				return "{{dst}} = add {{llvmType(ty: ty)}} 0, {{value}}";
			},
			IrInst:ConstFloat: local Function of String(String is dst, String is text){
				return "{{dst}} = fadd double 0.0, {{text}}";
			},
			IrInst:ConstFloat32: local Function of String(String is dst, String is text){
				local String is f64Tmp: "{{dst}}_f64";
				return "{{f64Tmp}} = fadd double 0.0, {{text}}\n  {{dst}} = fptrunc double {{f64Tmp}} to float";
			},
			IrInst:ConstBool: local Function of String(String is dst, Boolean is value){
				return if({ value }, { "{{dst}} = add i1 0, 1" }, { "{{dst}} = add i1 0, 0" });
			},
			IrInst:ConstString: local Function of String(String is dst, Int is strId){
				return "{{dst}} = call ptr @__spec_intern_cached(ptr @.str.{{strId}}, ptr @.str.cache.{{strId}})";
			},
			IrInst:Alloca: local Function of String(String is slot, IrType is ty){
				return "{{slot}} = alloca {{llvmType(ty: ty)}}";
			},
			IrInst:Load: local Function of String(String is dst, String is slot, IrType is ty){
				if { ty == IrType:Ptr && invariantLoadSlots:has(key: slot) } then {
					return "{{dst}} = load ptr, ptr {{slot}}, !invariant.load !{}";
				}
				return "{{dst}} = load {{llvmType(ty: ty)}}, ptr {{slot}}";
			},
			IrInst:Store: local Function of String(String is slot, String is val, IrType is ty){
				return "store {{llvmType(ty: ty)}} {{val}}, ptr {{slot}}";
			},
			IrInst:BinOp: local Function of String(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return "{{dst}} = {{llvmBinOp(op: op, ty: ty)}} {{llvmType(ty: ty)}} {{lhs}}, {{rhs}}";
			},
			IrInst:UnaryOp: local Function of String(String is dst, String is op, String is operand, IrType is ty){
				local String is t: llvmType(ty: ty);
				if { op == '-' } then {
					return if({ isFloatIr(ty: ty) }, { "{{dst}} = fneg {{t}} {{operand}}" }, { "{{dst}} = sub {{t}} 0, {{operand}}" });
				}
				if { op == '!' } then { return "{{dst}} = xor i1 {{operand}}, 1"; }
				if { op == '~' } then { return "{{dst}} = xor {{t}} {{operand}}, -1"; }
				return "{{dst}} = add {{t}} 0, {{operand}}";
			},
			IrInst:Cmp: local Function of String(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
				return emitCmpInst(dst: dst, op: op, lhs: lhs, rhs: rhs, ty: ty);
			},
			IrInst:IrCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
				local String is argsStr: formatCallArgs(argTypes: argTypes, args: args);
				local String is rt: llvmType(ty: retType);
				return if({ hasDst }, { "{{dst}} = call {{rt}} @{{callee}}({{argsStr}})" }, { "call {{rt}} @{{callee}}({{argsStr}})" });
			},
			IrInst:IrCallVariadic: local Function of String(
				String is dst, Boolean is hasDst, IrType is retType, String is callee,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				local Array of String is fParts: Array();
				times fixedTypes:length() { (Int is fi)
					fParts:add(item: llvmType(ty: fixedTypes:get(index: fi)));
				}
				local String is fSig: if({ fParts:length() == 0 }, { '...' }, { "{{fParts:join(separator: ', ')}}, ..." });
				local String is argsStr: formatCallArgs(argTypes: argTypes, args: args);
				local String is rt: llvmType(ty: retType);
				return if({ hasDst }, { "{{dst}} = call {{rt}} ({{fSig}}) @{{callee}}({{argsStr}})" }, { "call {{rt}} ({{fSig}}) @{{callee}}({{argsStr}})" });
			},
			IrInst:IndirectCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				local String is argsStr: formatCallArgs(argTypes: argTypes, args: args);
				local String is rt: llvmType(ty: retType);
				return if({ hasDst }, { "{{dst}} = call {{rt}} {{fnPtr}}({{argsStr}})" }, { "call {{rt}} {{fnPtr}}({{argsStr}})" });
			},
			IrInst:IndirectCallVariadic: local Function of String(
				String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
				[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
			){
				local Array of String is fParts: Array();
				times fixedTypes:length() { (Int is fi)
					fParts:add(item: llvmType(ty: fixedTypes:get(index: fi)));
				}
				local String is fSig: if({ fParts:length() == 0 }, { '...' }, { "{{fParts:join(separator: ', ')}}, ..." });
				local String is argsStr: formatCallArgs(argTypes: argTypes, args: args);
				local String is rt: llvmType(ty: retType);
				return if({ hasDst }, { "{{dst}} = call {{rt}} ({{fSig}}) {{fnPtr}}({{argsStr}})" }, { "call {{rt}} ({{fSig}}) {{fnPtr}}({{argsStr}})" });
			},
			IrInst:IndirectCallAbi: local Function of String(
				String is dst, Boolean is hasDst, String is retAbi, String is retOutPtr,
				String is fnPtr, [String] is argAbis, [String] is args
			){
				return emitIndirectCallAbi(
					dst: dst, hasDst: hasDst, retAbi: retAbi, retOutPtr: retOutPtr,
					fnPtr: fnPtr, argAbis: argAbis, args: args
				);
			},
			IrInst:GlobalAddr: local Function of String(String is dst, String is globalName){
				return "{{dst}} = getelementptr i8, ptr @{{globalName}}, i64 0";
			},
			IrInst:AllocObj: local Function of String(String is dst, String is structName, String is destroyFn){
				return emitAllocObjInst(dst: dst, structName: structName, destroyFn: destroyFn);
			},
			IrInst:AllocaStruct: local Function of String(String is slot, String is structName){
				return "{{slot}} = alloca %struct.{{structName}}, align 8";
			},
			IrInst:InitStackObj: local Function of String(String is dst, String is structName){
				return emitInitStackObjInst(dst: dst, structName: structName);
			},
			IrInst:FieldPtr: local Function of String(String is dst, String is objPtr, String is structName, Int is fieldIndex){
				return "{{dst}} = getelementptr inbounds %struct.{{structName}}, ptr {{objPtr}}, i32 0, i32 {{fieldIndex}}";
			},
			IrInst:PtrElem: local Function of String(String is dst, String is basePtr, Int is index){
				return "{{dst}} = getelementptr ptr, ptr {{basePtr}}, i64 {{index}}";
			},
			IrInst:IrCast: local Function of String(String is dst, String is val, IrType is fromType, IrType is toType){
				return emitCast(dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: false);
			},
			IrInst:IrCastU: local Function of String(String is dst, String is val, IrType is fromType, IrType is toType){
				return emitCast(dst: dst, val: val, fromType: fromType, toType: toType, isUnsigned: true);
			},
			IrInst:Retain: local Function of String(String is val){ return "call ptr @spec_rt_retain(ptr {{val}})"; },
			IrInst:Release: local Function of String(String is val){ return "call void @spec_rt_release(ptr {{val}})"; },
			IrInst:Ret: local Function of String(Boolean is hasVal, String is val, IrType is ty){
				return if({ hasVal }, { "ret {{llvmType(ty: ty)}} {{val}}" }, { 'ret void' });
			},
			IrInst:Br: local Function of String(String is target){ return "br label %{{target}}"; },
			IrInst:CondBr: local Function of String(String is cond, String is thenLabel, String is elseLabel){
				return "br i1 {{cond}}, label %{{thenLabel}}, label %{{elseLabel}}";
			}
		]);
	}

	local Function of String is llvmBinOp(String is op, IrType is ty){
		if { isFloatIr(ty: ty) } then {
			return match(on: op, when: [
				'+': { 'fadd' },
				'-': { 'fsub' },
				'*': { 'fmul' },
				'/': { 'fdiv' },
				'%': { 'frem' },
				else: { 'fadd' }
			]);
		}
		return match(on: op, when: [
			'+': { 'add' },
			'-': { 'sub' },
			'*': { 'mul' },
			'/': { 'sdiv' },
			'%': { 'srem' },
			'u/': { 'udiv' },
			'u%': { 'urem' },
			['&', '&&']: { 'and' },
			['|', '||']: { 'or' },
			'^': { 'xor' },
			'<<': { 'shl' },
			'>>': { 'ashr' },
			'>>>': { 'lshr' },
			else: { 'add' }
		]);
	}
}
