#! Package base:compiler:llvm
#! Emits LLVM IR types, casts, instructions, functions, C-string globals,
#! and DWARF debug metadata nodes for an IrModule.

Class is LlvmInstEmitter{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrParam, IrFunction]],
		['base', 'compiler', 'llvm', LlvmStructLayout],
		['base', 'struct', [Array, Map]]
	];

	Boolean is debugMode: false;
	[String] is dbgNodes: [];
	Map of String to Int is dbgFileIds: Map();
	Map of String to Int is dbgLocIds: Map();
	Int is dbgUnitId: 0;
	Int is dbgEmptyId: 1;
	Int is dbgSubTypeId: 2;

	Function is initDebugState(){
		dbgNodes: [
			'!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !0, producer: "spec", isOptimized: false, runtimeVersion: 0, emissionKind: LineTablesOnly, enums: !1)',
			'!1 = !{}',
			'!2 = !DISubroutineType(types: !1)'
		];
		dbgFileIds: Map();
		dbgLocIds: Map();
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
		if({ fromType == toType }, {
			if({ fFloat }, { return "{{dst}} = fadd {{tt}} 0.0, {{val}}"; });
			if({ fBits > 0 }, { return "{{dst}} = add {{tt}} 0, {{val}}"; });
			return "{{dst}} = bitcast {{ft}} {{val}} to {{tt}}";
		});
		if({ fBits > 0 && tBits > 0 }, {
			if({ toType == IrType:I1 }, { return "{{dst}} = icmp ne {{ft}} {{val}}, 0"; });
			if({ fromType == IrType:I1 }, { return "{{dst}} = zext i1 {{val}} to {{tt}}"; });
			if({ fBits > tBits }, { return "{{dst}} = trunc {{ft}} {{val}} to {{tt}}"; });
			if({ isUnsigned }, { return "{{dst}} = zext {{ft}} {{val}} to {{tt}}"; });
			return "{{dst}} = sext {{ft}} {{val}} to {{tt}}";
		});
		if({ fFloat && tFloat }, {
			if({ fromType == IrType:F32 }, { return "{{dst}} = fpext float {{val}} to double"; });
			return "{{dst}} = fptrunc double {{val}} to float";
		});
		if({ fBits > 0 && tFloat }, {
			if({ isUnsigned || fromType == IrType:I1 }, { return "{{dst}} = uitofp {{ft}} {{val}} to {{tt}}"; });
			return "{{dst}} = sitofp {{ft}} {{val}} to {{tt}}";
		});
		if({ fFloat && tBits > 0 }, {
			if({ toType == IrType:I1 }, { return "{{dst}} = fcmp one {{ft}} {{val}}, 0.0"; });
			if({ isUnsigned }, { return "{{dst}} = fptoui {{ft}} {{val}} to {{tt}}"; });
			return "{{dst}} = fptosi {{ft}} {{val}} to {{tt}}";
		});
		if({ fBits > 0 && toType == IrType:Ptr }, { return "{{dst}} = inttoptr {{ft}} {{val}} to ptr"; });
		if({ fromType == IrType:Ptr && tBits > 0 }, { return "{{dst}} = ptrtoint ptr {{val}} to {{tt}}"; });
		if({ fromType == IrType:F64 && toType == IrType:Ptr }, {
			local String is bits64: "{{dst}}_bits";
			return "{{bits64}} = bitcast double {{val}} to i64\n  {{dst}} = inttoptr i64 {{bits64}} to ptr";
		});
		if({ fromType == IrType:Ptr && toType == IrType:F64 }, {
			local String is bits64: "{{dst}}_bits";
			return "{{bits64}} = ptrtoint ptr {{val}} to i64\n  {{dst}} = bitcast i64 {{bits64}} to double";
		});
		if({ fromType == IrType:F32 && toType == IrType:Ptr }, {
			local String is bits32: "{{dst}}_bits";
			return "{{bits32}} = bitcast float {{val}} to i32\n  {{dst}} = inttoptr i32 {{bits32}} to ptr";
		});
		if({ fromType == IrType:Ptr && toType == IrType:F32 }, {
			local String is bits32: "{{dst}}_bits";
			return "{{bits32}} = ptrtoint ptr {{val}} to i32\n  {{dst}} = bitcast i32 {{bits32}} to float";
		});
		return "{{dst}} = bitcast {{ft}} {{val}} to {{tt}}";
	}

	Function of Int is internDebugFile(String is path){
		local String is norm: if({ path != '' }, { path }, { '<spec>' });
		if({ dbgFileIds:has(key: norm) }, {
			return dbgFileIds:get(key: norm, default: 0);
		});
		local Int is lastSlash: -1;
		local Int is n: norm:length();
		times(count: n, worker: local Function(Int is idx){
			if({ norm:byteAt(index: idx, default: 0) == 47 }, { lastSlash: idx; });
		});
		local String is dir: '.';
		local String is file: norm;
		if({ lastSlash >= 0 }, {
			dir: if({ lastSlash == 0 }, { '/' }, { norm:substring(start: 0, end: lastSlash) });
			file: norm:substring(start: lastSlash + 1, end: n);
		});
		local Int is id: dbgNodes:length();
		local String is escFile: escapeDebugStr(s: file);
		local String is escDir: escapeDebugStr(s: dir);
		dbgNodes:push(item: "!{{id}} = !DIFile(filename: \"{{escFile}}\", directory: \"{{escDir}}\")");
		dbgFileIds:set(key: norm, value: id);
		return id;
	}

	Function of Int is internDebugLoc(Int is spId, Int is line){
		local Int is effLine: if({ line > 0 }, { line }, { 1 });
		local String is key: "{{spId}}:{{effLine}}";
		if({ dbgLocIds:has(key: key) }, {
			return dbgLocIds:get(key: key, default: 0);
		});
		local Int is id: dbgNodes:length();
		dbgNodes:push(item: "!{{id}} = !DILocation(line: {{effLine}}, column: 1, scope: !{{spId}})");
		dbgLocIds:set(key: key, value: id);
		return id;
	}

	local Function of String is escapeDebugStr(String is s){
		local Array of String is parts: Array();
		local Int is len: s:length();
		times(count: len, worker: local Function(Int is i){
			local Int is b: s:byteAt(index: i, default: 0);
			if({ b == 34 }, {
				parts:add(item: '\\"');
			}, {
				if({ b == 92 }, {
					parts:add(item: '\\\\');
				}, {
					parts:add(item: s:substring(start: i, end: i + 1));
				});
			});
		});
		return parts:join(separator: '');
	}

	local Function of String is appendDbgToInst(String is ir, Int is locId){
		local String is suffix: ", !dbg !{{locId}}";
		local Array of String is parts: ir:split(delimiter: "\n");
		if({ parts:length() <= 1 }, {
			return "{{ir}}{{suffix}}";
		});
		local Array of String is out: Array();
		times(count: parts:length(), worker: local Function(Int is pi){
			out:add(item: "{{parts:get(index: pi, default: '')}}{{suffix}}");
		});
		return out:join(separator: "\n");
	}

	Function of String is emitDebugMetadata(){
		local Int is cuFileId: if({ dbgNodes:length() <= 3 }, { internDebugFile(path: 'main.spec') }, { 3 });
		local Int is dwarfVerId: dbgNodes:length();
		dbgNodes:push(item: "!{{dwarfVerId}} = !{i32 7, !\"Dwarf Version\", i32 5}");
		local Int is dbgVerId: dbgNodes:length();
		dbgNodes:push(item: "!{{dbgVerId}} = !{i32 2, !\"Debug Info Version\", i32 3}");
		local String is cuLine: "!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !{{cuFileId}}, producer: \"spec\", isOptimized: false, runtimeVersion: 0, emissionKind: LineTablesOnly, enums: !1, splitDebugInlining: false, nameTableKind: None)";
		dbgNodes:set(index: 0, item: cuLine);

		local Array of String is out: Array([
			"!llvm.dbg.cu = !{!0}\n",
			"!llvm.module.flags = !{!{{dwarfVerId}}, !{{dbgVerId}}}\n\n"
		]);
		each(list: dbgNodes, action: local Function(String is node){
			out:add(item: "{{node}}\n");
		});
		return out:join(separator: '');
	}

	Function of String is emitCStrGlobal(String is sym, String is val, String is linkage: 'private'){
		local Int is byteLen: val:length() + 1;
		local String is esc: escapeLlvmBytes(s: val);
		return "{{sym}} = {{linkage}} unnamed_addr constant [{{byteLen}} x i8] c\"{{esc}}\\00\"\n";
	}

	local Function of String is escapeLlvmBytes(Str is s){
		local Str is hex: '0123456789ABCDEF';
		local Array of String is parts: Array();
		local Int is len: s:length();
		times(count: len, worker: local Function(Int is i){
			local Int is b: s:byteAt(index: i, default: 0);
			if({ b < 32 || b >= 127 || b == 34 || b == 92 }, {
				local Int is hi: (b >> 4) & 15;
				local Int is lo: b & 15;
				parts:add(item: "\\{{hex:substring(start: hi, end: hi + 1)}}{{hex:substring(start: lo, end: lo + 1)}}");
			}, {
				parts:add(item: s:substring(start: i, end: i + 1));
			});
		});
		return parts:join(separator: '');
	}

	Function of String is emitFunction(IrFunction is fn, Boolean is availableExternally: false){
		local String is retStr: llvmType(ty: fn:retType);
		local Array of String is paramParts: Array();
		times(count: fn:params:length(), worker: local Function(Int is pi){
			local IrParam is p: fn:params:get(index: pi);
			paramParts:add(item: "{{llvmType(ty: p:ty)}} {{p:name}}");
		});
		local String is paramsStr: paramParts:join(separator: ', ');

		if({ fn:isExternal }, {
			return "declare {{retStr}} @{{fn:name}}({{paramsStr}})\n";
		});

		local String is inlineAttr: if({ fn:alwaysInline && !debugMode }, { ' alwaysinline' }, { '' });
		local Int is spId: -1;
		local String is spAttr: '';
		if({ debugMode && fn:sourceFile != '' }, {
			local Int is fileId: internDebugFile(path: fn:sourceFile);
			local Int is fnLine: if({ fn:line > 0 }, { fn:line }, { 1 });
			spId: dbgNodes:length();
			local String is escFn: escapeDebugStr(s: fn:name);
			local String is spNode: "!{{spId}} = distinct !DISubprogram(name: \"{{escFn}}\", scope: !{{fileId}}, file: !{{fileId}}, line: {{fnLine}}, type: !2, scopeLine: {{fnLine}}, spFlags: DISPFlagDefinition, unit: !0)";
			dbgNodes:push(item: spNode);
			spAttr: " !dbg !{{spId}}";
		});

		local String is linkage: if({ availableExternally }, { 'available_externally ' }, { '' });
		local Array of String is out: Array(["define {{linkage}}{{retStr}} @{{fn:name}}({{paramsStr}}){{inlineAttr}}{{spAttr}} {\n"]);
		times(count: fn:blocks:length(), worker: local Function(Int is bi){
			local IrBlock is blk: fn:blocks:get(index: bi);
			out:add(item: "{{blk:label}}:\n");
			times(count: blk:insts:length(), worker: local Function(Int is ii){
				local String is instStr: emitInst(inst: blk:insts:get(index: ii));
				if({ spId >= 0 }, {
					local Int is ln: blk:instLines:get(index: ii);
					if({ ln <= 0 }, { ln: fn:line; });
					local Int is locId: internDebugLoc(spId: spId, line: ln);
					instStr: appendDbgToInst(ir: instStr, locId: locId);
				});
				out:add(item: "  {{instStr}}\n");
			});
		});
		out:add(item: "}\n");
		return out:join(separator: '');
	}

	local Function of String is formatCallArgs([IrType] is argTypes, [String] is args){
		local Array of String is parts: Array();
		times(count: args:length(), worker: local Function(Int is ai){
			parts:add(item: "{{llvmType(ty: argTypes:get(index: ai))}} {{args:get(index: ai, default: '')}}");
		});
		return parts:join(separator: ', ');
	}

	local Function of String is emitAllocObjInst(String is dst, String is structName, String is destroyFn){
		local LlvmStructLayout is hdr: LlvmStructLayout:objHeader();
		local Int is tnIdx: hdr:fieldIndex(name: 'type_name');
		local Int is vtIdx: hdr:fieldIndex(name: 'vtable');
		local String is szPtr: "{{dst}}_szp";
		local String is szVal: "{{dst}}_sz";
		local String is tnPtr: "{{dst}}_tnp";
		local String is vtPtr: "{{dst}}_vtp";
		local Array of String is lines: Array([
			"{{szPtr}} = getelementptr %struct.{{structName}}, ptr null, i32 1",
			"  {{szVal}} = ptrtoint ptr {{szPtr}} to i64",
			"  {{dst}} = call ptr @spec_rt_alloc(i64 {{szVal}}, ptr {{destroyFn}})",
			"  {{tnPtr}} = getelementptr inbounds %struct.{{structName}}, ptr {{dst}}, i32 0, i32 {{tnIdx}}",
			"  store ptr @.typename.{{structName}}, ptr {{tnPtr}}",
			"  {{vtPtr}} = getelementptr inbounds %struct.{{structName}}, ptr {{dst}}, i32 0, i32 {{vtIdx}}",
			"  store ptr @.vtable.{{structName}}, ptr {{vtPtr}}"
		]);
		return lines:join(separator: "\n");
	}

	local Function of String is emitCmpInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
		local String is t: llvmType(ty: ty);
		if({ isFloatIr(ty: ty) }, {
			local String is fpred: match(on: op, when: [
				'!=': { 'one' },
				'<': { 'olt' },
				'<=': { 'ole' },
				'>': { 'ogt' },
				'>=': { 'oge' },
				else: { 'oeq' }
			]);
			return "{{dst}} = fcmp {{fpred}} {{t}} {{lhs}}, {{rhs}}";
		});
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
				if({ op == '-' }, {
					return if({ isFloatIr(ty: ty) }, { "{{dst}} = fneg {{t}} {{operand}}" }, { "{{dst}} = sub {{t}} 0, {{operand}}" });
				});
				if({ op == '!' }, { return "{{dst}} = xor i1 {{operand}}, 1"; });
				if({ op == '~' }, { return "{{dst}} = xor {{t}} {{operand}}, -1"; });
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
			IrInst:IndirectCall: local Function of String(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
				local String is argsStr: formatCallArgs(argTypes: argTypes, args: args);
				local String is rt: llvmType(ty: retType);
				return if({ hasDst }, { "{{dst}} = call {{rt}} {{fnPtr}}({{argsStr}})" }, { "call {{rt}} {{fnPtr}}({{argsStr}})" });
			},
			IrInst:GlobalAddr: local Function of String(String is dst, String is globalName){
				return "{{dst}} = getelementptr i8, ptr @{{globalName}}, i64 0";
			},
			IrInst:AllocObj: local Function of String(String is dst, String is structName, String is destroyFn){
				return emitAllocObjInst(dst: dst, structName: structName, destroyFn: destroyFn);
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
		if({ isFloatIr(ty: ty) }, {
			return match(on: op, when: [
				'+': { 'fadd' },
				'-': { 'fsub' },
				'*': { 'fmul' },
				'/': { 'fdiv' },
				'%': { 'frem' },
				else: { 'fadd' }
			]);
		});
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
