#! Package base:plugin:specllvm
#! Emits target-agnostic LLVM IR (.ll text with opaque ptr) from an IrModule,
#! supporting single-file and parallel sharded compilation.

Class is LlvmEmitter{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrParam, IrStruct, IrFunction, IrModule]],
		['base', 'plugin', 'specllvm', [LlvmRuntimePrelude, LlvmStructLayout, LlvmInstEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]]
	];

	Boolean is debugMode: false;
	Boolean is useComdatWeakOdr: false;
	LlvmInstEmitter is instEm: ();
	Map of Boolean is skipEmitFnNames: Map();

	local Function of Boolean is effectiveComdatWeakOdr(IrModule is mod){
		if { mod:splitOsShards } then { return false; }
		return useComdatWeakOdr || Process:osName() == 'windows';
	}

	Function of String is llvmType(IrType is ty){
		return instEm:llvmType(ty: ty);
	}

	local Function of Map of String is buildExternalSpecDeclMap(IrModule is mod){
		local Map of Boolean is known: Map();
		local Array of String is preludeSyms: LlvmRuntimePrelude:definedSymbols();
		times preludeSyms:length() { (Int is pi)
			known:set(key: preludeSyms:get(index: pi, default: ''), value: true);
		}
		times mod:functions:length() { (Int is fi)
			known:set(key: mod:functions:get(index: fi):name, value: true);
		}
		local Map of String is out: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function(String is _dst, Boolean is _hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is _args){
							if { callee:startsWith(prefix: 'spec_') && !known:has(key: callee) } then {
								known:set(key: callee, value: true);
								local Array of String is sigParts: Array();
								times argTypes:length() { (Int is ai)
									sigParts:add(item: instEm:llvmType(ty: argTypes:get(index: ai)));
								}
								local String is sig: sigParts:join(separator: ', ');
								out:set(key: callee, value: "declare {{instEm:llvmType(ty: retType)}} @{{callee}}({{sig}})\n");
							}
						}
					] default {}
				}
			}
		}
		return out;
	}

	local Function of String is emitExternalSpecDecls(IrModule is mod){
		local Map of String is declMap: buildExternalSpecDeclMap(mod: mod);
		local Array of String is out: Array();
		each declMap:keys() { (String is k)
			out:add(item: declMap:get(key: k, default: ''));
		}
		return out:join(separator: '');
	}

	local Function of Int is scanFnPreludeUsage(IrFunction is fn, Int is curMask){
		local Int is mask: curMask;
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				if { mask != 3 } then {
					match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _av){
							if { callee:startsWith(prefix: 'spec_simd_') } then { mask: mask | 1; }
							if { callee:startsWith(prefix: '__spec_dynlib_') } then { mask: mask | 2; }
						},
						else: {}
					]
				}
			}
		}
		return mask;
	}

	local Function of Int is scanPreludeUsageMask(IrModule is mod){
		local Int is mask: 0;
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && mask != 3 } then {
				mask: scanFnPreludeUsage(fn: fn, curMask: mask);
			}
		}
		return mask;
	}

	local Function is emitStructReflectionMeta(
		IrStruct is st,
		Boolean is emitMethodMeta,
		Array of String is out,
		Array of String is classMetaRefs,
		Array of String is heldEntryItems,
		LlvmStructLayout is methodMetaLayout,
		LlvmStructLayout is fieldMetaLayout,
		LlvmStructLayout is classMetaLayout,
		LlvmStructLayout is heldEntryLayout
	){
		local String is methodMetaType: methodMetaLayout:llvmType();
		local String is fieldMetaType: fieldMetaLayout:llvmType();
		out:add(item: instEm:emitCStrGlobal(sym: "@.src.{{st:name}}", val: st:sourceFileBase));
		local String is basesRef: 'null';
		if { st:baseNames:length() > 0 } then {
			local Array of String is bItems: Array();
			range 0 st:baseNames:length() { (Int is bi)
				local String is bSym: "@.bname.{{st:name}}.{{bi}}";
				out:add(item: instEm:emitCStrGlobal(sym: bSym, val: st:baseNames:get(index: bi)));
				bItems:add(item: "ptr {{bSym}}");
			}
			out:add(item: "@.bases.{{st:name}} = private constant [{{st:baseNames:length()}} x ptr] [{{bItems:join(separator: ', ')}}]\n");
			basesRef: "@.bases.{{st:name}}";
		}

		local String is methodsRef: 'null';
		local Int is emittedMethodCount: 0;
		if { emitMethodMeta && st:metaMethodNames:length() > 0 } then {
			local Array of String is mItems: Array();
			range 0 st:metaMethodNames:length() { (Int is mi)
				local String is mSym: "@.mname.{{st:name}}.{{mi}}";
				out:add(item: instEm:emitCStrGlobal(sym: mSym, val: st:metaMethodNames:get(index: mi)));
				local String is mfn: st:metaMethodFns:get(index: mi);
				local String is mfnRef: if({ mfn == 'null' }, { 'null' }, { "@{{mfn}}" });
				local Int is mfl: st:metaMethodFlags:get(index: mi);
				local Int is mln: st:metaMethodLines:get(index: mi);
				mItems:add(item: methodMetaLayout:formatConst(values: [mSym, mfnRef, mfl as String, mln as String]));
			}
			local String is mJoined: mItems:join(separator: ', ');
			out:add(item: "@.methods.{{st:name}} = private constant [{{st:metaMethodNames:length()}} x {{methodMetaType}}] [{{mJoined}}]\n");
			methodsRef: "@.methods.{{st:name}}";
			emittedMethodCount: st:metaMethodNames:length();
		}

		local String is fieldsRef: 'null';
		if { st:metaFieldNames:length() > 0 } then {
			local Array of String is mfItems: Array();
			range 0 st:metaFieldNames:length() { (Int is mfi)
				local String is fnSym: "@.fname.{{st:name}}.{{mfi}}";
				local String is ftSym: "@.ftype.{{st:name}}.{{mfi}}";
				out:add(item: instEm:emitCStrGlobal(sym: fnSym, val: st:metaFieldNames:get(index: mfi)));
				out:add(item: instEm:emitCStrGlobal(sym: ftSym, val: st:metaFieldTypes:get(index: mfi)));
				local Int is mfidx: st:metaFieldIndices:get(index: mfi);
				local Int is mffl: st:metaFieldFlags:get(index: mfi);
				local String is offExpr: "ptrtoint (ptr getelementptr (%struct.{{st:name}}, ptr null, i32 0, i32 {{mfidx}}) to i32)";
				mfItems:add(item: fieldMetaLayout:formatConst(values: [fnSym, ftSym, offExpr, mffl as String]));
			}
			local String is mfJoined: mfItems:join(separator: ', ');
			out:add(item: "@.fields.{{st:name}} = private constant [{{st:metaFieldNames:length()}} x {{fieldMetaType}}] [{{mfJoined}}]\n");
			fieldsRef: "@.fields.{{st:name}}";
		}

		local String is ctorPtr: if({ st:constructFn == 'null' }, { 'null' }, { "@{{st:constructFn}}" });
		local [String] is metaVals: [
			"@.typename.{{st:name}}", "@.src.{{st:name}}", basesRef, st:baseNames:length() as String,
			ctorPtr, methodsRef, emittedMethodCount as String, fieldsRef,
			st:metaFieldNames:length() as String, "@.fullname.{{st:name}}"
		];
		out:add(item: "@.meta.{{st:name}} = private constant {{classMetaLayout:formatConst(values: metaVals)}}\n");
		classMetaRefs:add(item: "ptr @.meta.{{st:name}}");

		if { st:heldNames:length() > 0 } then {
			local Array of String is hnItems: Array();
			local Array of String is hgItems: Array();
			range 0 st:heldNames:length() { (Int is hi)
				local String is hSym: "@.hname.{{st:name}}.{{hi}}";
				out:add(item: instEm:emitCStrGlobal(sym: hSym, val: st:heldNames:get(index: hi)));
				local String is hg: st:heldGetters:get(index: hi);
				local String is hgPtr: if({ hg == 'null' }, { 'null' }, { "@{{hg}}" });
				hnItems:add(item: "ptr {{hSym}}");
				hgItems:add(item: "ptr {{hgPtr}}");
			}
			out:add(item: "@.held_names.{{st:name}} = private constant [{{st:heldNames:length()}} x ptr] [{{hnItems:join(separator: ', ')}}]\n");
			out:add(item: "@.held_getters.{{st:name}} = private constant [{{st:heldGetters:length()}} x ptr] [{{hgItems:join(separator: ', ')}}]\n");
			local [String] is heVals: [
				"@.typename.{{st:name}}", "@.held_names.{{st:name}}",
				st:heldNames:length() as String, "@.held_getters.{{st:name}}"
			];
			heldEntryItems:add(item: heldEntryLayout:formatConst(values: heVals));
		}
	}

	local Function of String is emitVtableForHelper(){
		return "define internal ptr @__spec_vtable_for(ptr %vt, ptr %tag) alwaysinline {\n"
			. "entry:\n"
			. "  %itp = getelementptr ptr, ptr %vt, i64 2\n"
			. "  %it = load ptr, ptr %itp\n"
			. "  %has = icmp ne ptr %it, null\n"
			. "  br i1 %has, label %loop, label %ret_vt\n"
			. "loop:\n"
			. "  %i = phi i64 [ 0, %entry ], [ %ni, %next ]\n"
			. "  %ep = getelementptr ptr, ptr %it, i64 %i\n"
			. "  %et = load ptr, ptr %ep\n"
			. "  %done = icmp eq ptr %et, null\n"
			. "  br i1 %done, label %ret_vt, label %chk\n"
			. "chk:\n"
			. "  %hit = icmp eq ptr %et, %tag\n"
			. "  br i1 %hit, label %found, label %next\n"
			. "found:\n"
			. "  %fi = add i64 %i, 1\n"
			. "  %fp = getelementptr ptr, ptr %it, i64 %fi\n"
			. "  %tbl = load ptr, ptr %fp\n"
			. "  ret ptr %tbl\n"
			. "next:\n"
			. "  %ni = add i64 %i, 2\n"
			. "  br label %loop\n"
			. "ret_vt:\n"
			. "  ret ptr %vt\n"
			. "}\n\n";
	}

	local Function of String is emitStructItables(IrStruct is st){
		local Int is nIt: st:itableKeys:length();
		if { nIt == 0 } then { return ''; }
		local Array of String is lines: Array();
		local Array of String is entries: Array();
		range 0 nIt { (Int is ii)
			local String is ifName: st:itableKeys:get(index: ii);
			local [String] is fns: st:itableFns:get(index: ii);
			local Array of String is fnParts: Array();
			range 0 fns:length() { (Int is fi)
				local String is fnSym: fns:get(index: fi);
				if { fnSym:startsWith(prefix: '__field__:') } then {
					local Array of String is fParts: fnSym:split(delimiter: ':');
					local String is cStName: fParts:get(index: 1, default: st:name);
					local String is cFidx: fParts:get(index: 2, default: '0');
					fnParts:add(item: "ptr getelementptr (%struct.{{cStName}}, ptr null, i32 0, i32 {{cFidx}})");
				} else {
					fnParts:add(item: if({ fnSym == 'null' }, { 'ptr null' }, { "ptr @{{fnSym}}" }));
				}
			}
			lines:add(item: "@.itbl.{{st:name}}.{{ifName}} = internal constant [{{fns:length()}} x ptr] [{{fnParts:join(separator: ', ')}}]\n");
			entries:add(item: "ptr @.typename.{{ifName}}");
			entries:add(item: "ptr @.itbl.{{st:name}}.{{ifName}}");
		}
		entries:add(item: 'ptr null');
		entries:add(item: 'ptr null');
		lines:add(item: "@.itable.{{st:name}} = internal constant [{{(nIt * 2) + 2}} x ptr] [{{entries:join(separator: ', ')}}]\n");
		return lines:join(separator: '');
	}

	local Function of String is emitPrimaryBody(IrModule is mod, Boolean is isShard, Boolean is emitStrings: true){
		local Array of String is out: Array();
		local String is gLink: if({ isShard }, { 'hidden' }, { 'internal' });
		local String is vtLink: if({ isShard }, { 'hidden ' }, { '' });
		local String is strLink: if({ isShard }, { 'hidden' }, { 'private' });

		range 0 mod:globalNames:length() { (Int is gi)
			local String is gn: mod:globalNames:get(index: gi);
			local IrType is gt: mod:globalTypes:get(index: gi);
			local String is giv: mod:globalInits:get(index: gi);
			local Boolean is gTls: mod:globalThreadLocal:get(index: gi, default: false);
			local Int is gArr: mod:globalArrayLen:get(index: gi, default: 0);
			local String is tlsKw: if({ gTls }, { 'thread_local ' }, { '' });
			local String is tyStr: if({ gArr > 0 }, { "[{{gArr}} x {{instEm:llvmType(ty: gt)}}]" }, { instEm:llvmType(ty: gt) });
			out:add(item: "@{{gn}} = {{gLink}} {{tlsKw}}global {{tyStr}} {{giv}}\n");
		}
		if { mod:globalNames:length() > 0 } then { out:add(item: "\n"); }

		local LlvmStructLayout is methodMetaLayout: LlvmStructLayout:methodMeta();
		local LlvmStructLayout is fieldMetaLayout: LlvmStructLayout:fieldMeta();
		local LlvmStructLayout is classMetaLayout: LlvmStructLayout:classMeta();
		local LlvmStructLayout is heldEntryLayout: LlvmStructLayout:heldEntry();
		local String is heldEntryType: heldEntryLayout:llvmType();
		local Array of String is classMetaRefs: Array();
		local Array of String is heldEntryItems: Array();

		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			if { !mod:splitOsShards || st:sysAbiOs == '' } then {
				local Array of String is fieldParts: Array();
				range 0 st:fieldTypes:length() { (Int is fi)
					fieldParts:add(item: instEm:llvmType(ty: st:fieldTypes:get(index: fi)));
				}
				out:add(item: "%struct.{{st:name}} = type { {{fieldParts:join(separator: ', ')}} }\n");
				local String is qn: if({ st:qualifiedName != '' }, { st:qualifiedName }, { st:name });
				out:add(item: instEm:emitCStrGlobal(sym: "@.typename.{{st:name}}", val: qn, linkage: strLink, significantAddr: true));
				local String is fnStr: if({ st:fullName != '' }, { st:fullName }, { qn });
				out:add(item: instEm:emitCStrGlobal(sym: "@.fullname.{{st:name}}", val: fnStr, linkage: strLink));
				local Int is vtLen: st:vtableFns:length();
				if { vtLen > 0 } then {
					local Boolean is hasItable: st:itableKeys:length() > 0;
					if { hasItable } then {
						out:add(item: emitStructItables(st: st));
					}
					local Array of String is vtParts: Array();
					range 0 vtLen { (Int is vi)
						if { vi == 2 && hasItable } then {
							vtParts:add(item: "ptr @.itable.{{st:name}}");
						} else {
							local String is vfn: st:vtableFns:get(index: vi);
							vtParts:add(item: if({ vfn == 'null' }, { 'ptr null' }, { "ptr @{{vfn}}" }));
						}
					}
					out:add(item: "@.vtable.{{st:name}} = {{vtLink}}constant [{{vtLen}} x ptr] [{{vtParts:join(separator: ', ')}}]\n");
				} else {
					out:add(item: "@.vtable.{{st:name}} = {{vtLink}}constant [1 x ptr] zeroinitializer\n");
				}
				if { !st:isAnonymous } then {
					emitStructReflectionMeta(
						st: st, emitMethodMeta: mod:emitMethodMeta, out: out, classMetaRefs: classMetaRefs,
						heldEntryItems: heldEntryItems, methodMetaLayout: methodMetaLayout,
						fieldMetaLayout: fieldMetaLayout, classMetaLayout: classMetaLayout,
						heldEntryLayout: heldEntryLayout
					);
				}
			}
		}
		if { mod:structs:length() > 0 } then { out:add(item: "\n"); }
		out:add(item: emitVtableForHelper());

		local Int is cmCount: classMetaRefs:length();
		if { cmCount > 0 } then {
			out:add(item: "@spec_class_registry = constant [{{cmCount}} x ptr] [{{classMetaRefs:join(separator: ', ')}}]\n");
		} else {
			out:add(item: "@spec_class_registry = constant [1 x ptr] zeroinitializer\n");
		}
		out:add(item: "define i32 @spec_class_registry_count() {\n  ret i32 {{cmCount}}\n}\n");
		if { !isShard } then {
			out:add(item: emitVisitCtor(mod: mod, ownedFns: Map(), matchAll: true, includeBuiltins: true));
		}

		heldEntryItems:add(item: "{{heldEntryType}} zeroinitializer");
		out:add(item: "@spec_held_registry = constant [{{heldEntryItems:length()}} x {{heldEntryType}}] [{{heldEntryItems:join(separator: ', ')}}]\n");
		out:add(item: emitRttiPairsRegistry(mod: mod));
		out:add(item: "\n");

		if { emitStrings } then {
			range 0 mod:stringLiterals:length() { (Int is li)
				out:add(item: instEm:emitCStrGlobal(sym: "@.str.{{li}}", val: mod:stringLiterals:get(index: li), linkage: 'private'));
				out:add(item: "@.str.cache.{{li}} = internal global ptr null, align 8\n");
			}
			if { mod:stringLiterals:length() > 0 } then { out:add(item: "\n"); }
		}
		return out:join(separator: '');
	}

	local Function of String is emitModuleHeader(IrModule is mod){
		local Int is pMask: scanPreludeUsageMask(mod: mod);
		local Boolean is incSimd: (pMask & 1) != 0;
		local Boolean is incDyn: (pMask & 2) != 0;
		if { mod:splitOsShards } then {
			return emitShardHeader(mod: mod, isPrimary: true, includeSimd: incSimd, includeDynLib: incDyn);
		}
		local LlvmRuntimePrelude is prelude: ();
		local Str is preText: prelude:emitAll(enablePrune: true, includeSimd: incSimd, includeDynLib: incDyn);
		local String is extDecls: emitExternalSpecDecls(mod: mod);
		local String is body: emitPrimaryBody(mod: mod, isShard: false);
		return "; Spec LLVM IR\n{{preText}}\n{{extDecls}}\n{{body}}";
	}

	local Function of String is emitShardHeader(
		IrModule is mod,
		Boolean is isPrimary,
		Boolean is emitStrings: true,
		Boolean is includeSimd: true,
		Boolean is includeDynLib: true
	){
		local LlvmRuntimePrelude is prelude: ();
		local Str is preText: prelude:emitAllForShard(
			isPrimary: isPrimary, enablePrune: true, includeSimd: includeSimd, includeDynLib: includeDynLib
		);
		local String is extDecls: emitExternalSpecDecls(mod: mod);
		if { isPrimary } then {
			local String is body: emitPrimaryBody(mod: mod, isShard: true, emitStrings: emitStrings);
			return "; Spec LLVM IR (shard)\n{{preText}}\n{{extDecls}}\n{{body}}";
		}
		local Array of String is out: Array(["; Spec LLVM IR (shard)\n{{preText}}\n{{extDecls}}\n"]);
		range 0 mod:globalNames:length() { (Int is egi)
			local String is egn: mod:globalNames:get(index: egi);
			local IrType is egt: mod:globalTypes:get(index: egi);
			local Boolean is eTls: mod:globalThreadLocal:get(index: egi, default: false);
			local Int is eArr: mod:globalArrayLen:get(index: egi, default: 0);
			local String is eTlsKw: if({ eTls }, { 'thread_local ' }, { '' });
			local String is eTyStr: if({ eArr > 0 }, { "[{{eArr}} x {{instEm:llvmType(ty: egt)}}]" }, { instEm:llvmType(ty: egt) });
			out:add(item: "@{{egn}} = external hidden {{eTlsKw}}global {{eTyStr}}\n");
		}
		times mod:structs:length() { (Int is esi)
			local IrStruct is est: mod:structs:get(index: esi);
			local Array of String is eParts: Array();
			range 0 est:fieldTypes:length() { (Int is efi)
				eParts:add(item: instEm:llvmType(ty: est:fieldTypes:get(index: efi)));
			}
			out:add(item: "%struct.{{est:name}} = type { {{eParts:join(separator: ', ')}} }\n");
			out:add(item: "@.typename.{{est:name}} = external hidden constant i8\n");
			out:add(item: "@.vtable.{{est:name}} = external hidden constant i8\n");
		}
		out:add(item: "@spec_class_registry = external dso_local constant i8\n@spec_held_registry = external dso_local constant i8\n@__spec_rtti_pairs = external dso_local constant i8\ndeclare i32 @spec_class_registry_count()\n");
		out:add(item: emitVtableForHelper());
		out:add(item: "\n");
		return out:join(separator: '');
	}

	local Function of String is emitRttiPairsRegistry(IrModule is mod){
		local Int is n: mod:rttiPairStrIds:length();
		if { n == 0 } then {
			return "@__spec_rtti_pairs = constant [2 x ptr] zeroinitializer\n";
		}
		local Array of String is items: Array();
		range 0 n { (Int is ri)
			items:add(item: "ptr @.str.{{mod:rttiPairStrIds:get(index: ri)}}");
		}
		return "@__spec_rtti_pairs = constant [{{n}} x ptr] [{{items:join(separator: ', ')}}]\n";
	}

	local Function of String is emitVisitCtor(
		IrModule is mod,
		Map of Boolean is ownedFns,
		Boolean is matchAll,
		Boolean is includeBuiltins
	){
		local Array of String is out: Array();
		local Array of String is ctors: Array();
		if { includeBuiltins } then {
			out:add(item: "@.spec_visit_builtins = private unnamed_addr constant [2 x { ptr, ptr }] [{ ptr, ptr } { ptr @__spec_box_destroy, ptr @__spec_box_visit }, { ptr, ptr } { ptr @__spec_closure_destroy, ptr @__spec_closure_visit }]\n");
			out:add(item: "define internal void @__spec_reg_visit_builtins() {\n  call void @spec_register_visit_entries(ptr @.spec_visit_builtins, i32 2)\n  ret void\n}\n");
			ctors:add(item: "{ i32, ptr, ptr } { i32 65534, ptr @__spec_reg_visit_builtins, ptr null }");
		}
		local Array of String is items: Array();
		local Int is nMod: mod:visitDestroyFns:length();
		range 0 nMod { (Int is vi)
			local String is dfn: mod:visitDestroyFns:get(index: vi);
			local String is vfn: mod:visitFns:get(index: vi);
			if { matchAll || ownedFns:has(key: vfn) } then {
				items:add(item: "{ ptr, ptr } { ptr @{{dfn}}, ptr @{{vfn}} }");
			}
		}
		if { items:length() > 0 } then {
			local Int is cnt: items:length();
			out:add(item: "@.spec_visit_entries = private unnamed_addr constant [{{cnt}} x { ptr, ptr }] [{{items:join(separator: ', ')}}]\n");
			out:add(item: "define internal void @__spec_reg_visit_entries() {\n  call void @spec_register_visit_entries(ptr @.spec_visit_entries, i32 {{cnt}})\n  ret void\n}\n");
			ctors:add(item: "{ i32, ptr, ptr } { i32 65535, ptr @__spec_reg_visit_entries, ptr null }");
		}
		if { ctors:length() > 0 } then {
			out:add(item: "@llvm.global_ctors = appending global [{{ctors:length()}} x { i32, ptr, ptr }] [{{ctors:join(separator: ', ')}}]\n");
		}
		return out:join(separator: '');
	}

	local Function of String is emitFunctionDecl(IrFunction is fn){
		local String is retStr: instEm:llvmType(ty: fn:retType);
		local Array of String is paramParts: Array();
		times fn:params:length() { (Int is pi)
			local IrParam is p: fn:params:get(index: pi);
			paramParts:add(item: "{{instEm:llvmType(ty: p:ty)}} {{p:name}}");
		}
		local String is sig: paramParts:join(separator: ', ');
		if { fn:isVariadic } then {
			sig: if({ sig == '' }, { '...' }, { "{{sig}}, ..." });
		}
		return "declare {{retStr}} @{{fn:name}}({{sig}})\n";
	}

	local Function is recordShardSym(String is raw, Map of Boolean is calledInShard){
		if { raw:startsWith(prefix: '@') && raw:length() > 1 } then {
			calledInShard:set(key: raw:substring(start: 1, end: raw:length()), value: true);
		}
	}

	local Function is collectShardCalledFns(
		IrModule is modLocal,
		[Int] is myFnsLocal,
		[Int] is ownerShardLocal,
		[String] is fnAvailExtLocal,
		Int is myShard,
		Map of Boolean is calledInShard
	){
		local Function is recordCalls: local Function(IrFunction is scanFn){
			times scanFn:blocks:length() { (Int is bi)
				local IrBlock is blk: scanFn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is av){
							local String is cleanCallee: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
							calledInShard:set(key: cleanCallee, value: true);
							each av { (String is a) recordShardSym(raw: a, calledInShard: calledInShard); }
						},
						IrInst:IrCallVariadic: local Function(
							String is _d, Boolean is _hd, IrType is _rt, String is callee,
							[IrType] is _ft, [IrType] is _at, [String] is av
						){
							local String is cleanCallee: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
							calledInShard:set(key: cleanCallee, value: true);
							each av { (String is a) recordShardSym(raw: a, calledInShard: calledInShard); }
						},
						IrInst:IndirectCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _at, [String] is av){
							recordShardSym(raw: fp, calledInShard: calledInShard);
							each av { (String is a) recordShardSym(raw: a, calledInShard: calledInShard); }
						},
						IrInst:IndirectCallVariadic: local Function(String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _ft, [IrType] is _at, [String] is av){
							recordShardSym(raw: fp, calledInShard: calledInShard);
							each av { (String is a) recordShardSym(raw: a, calledInShard: calledInShard); }
						},
						IrInst:IndirectCallAbi: local Function(String is _d, Boolean is _hd, String is _ra, String is _ro, String is fp, [String] is _aa, [String] is av){
							recordShardSym(raw: fp, calledInShard: calledInShard);
							each av { (String is a) recordShardSym(raw: a, calledInShard: calledInShard); }
						},
						IrInst:AllocObj: local Function(String is _d, String is _sn, String is df){
							if { df != '' && df != 'null' } then {
								local String is cleanDf: if({ df:startsWith(prefix: '@') }, { df:substring(start: 1, end: df:length()) }, { df });
								calledInShard:set(key: cleanDf, value: true);
							}
						},
						IrInst:GlobalAddr: local Function(String is _d, String is gn){
							local String is cleanGn: if({ gn:startsWith(prefix: '@') }, { gn:substring(start: 1, end: gn:length()) }, { gn });
							calledInShard:set(key: cleanGn, value: true);
						},
						IrInst:IrCast: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
							recordShardSym(raw: val, calledInShard: calledInShard);
						},
						IrInst:Store: local Function(String is _sl, String is val, IrType is _ty){
							recordShardSym(raw: val, calledInShard: calledInShard);
						},
						IrInst:Ret: local Function(Boolean is _hv, String is val, IrType is _ty){
							recordShardSym(raw: val, calledInShard: calledInShard);
						}
					] default {}
				}
			}
		};
		range 0 myFnsLocal:length() { (Int is k)
			recordCalls(scanFn: modLocal:functions:get(index: myFnsLocal:get(index: k)));
		}
		calledInShard:set(key: 'Arc_allocObj', value: true);
		calledInShard:set(key: 'Arc_allocObjAcyclic', value: true);
		calledInShard:set(key: 'Arc_retain', value: true);
		calledInShard:set(key: 'Arc_release', value: true);
		calledInShard:set(key: 'Arc_destroyObj', value: true);
		calledInShard:set(key: 'Arc_onVisitEdge', value: true);
		calledInShard:set(key: 'Arc_visitByDestroy', value: true);
		calledInShard:set(key: 'Arc_addPossibleRoot', value: true);
		calledInShard:set(key: 'Arc_recordPruneRescue', value: true);
		calledInShard:set(key: 'Arc_prune', value: true);
		calledInShard:set(key: 'Buf_bufAppendBuf', value: true);
		calledInShard:set(key: 'Cleanup_threadCleanup', value: true);
		calledInShard:set(key: 'Heap_allocMem', value: true);
		calledInShard:set(key: 'Heap_freeMem', value: true);
		calledInShard:set(key: 'Heap_reallocMem', value: true);
		calledInShard:set(key: 'Intern_internCstr', value: true);
		calledInShard:set(key: 'Pool_poolFrame', value: true);
		calledInShard:set(key: 'Pool_poolReleaseTo', value: true);
		calledInShard:set(key: 'Pool_releaseToTransferring', value: true);
		calledInShard:set(key: 'Pool_threadCleanup', value: true);
		calledInShard:set(key: 'Pool_unclaimAddr', value: true);
		calledInShard:set(key: 'Pool_claimPool', value: true);

		local Int is nFn: modLocal:functions:length();
		local Map[Int, Boolean] is expanded: Map();
		local Boolean is progress: true;
		while { progress } {
			progress: false;
			local [Int] is hopFns: [];
			range 0 nFn { (Int is hi)
				if { !expanded:has(key: hi) && ownerShardLocal:get(index: hi) != myShard && fnAvailExtLocal:get(index: hi) != '' } then {
					if { calledInShard:has(key: modLocal:functions:get(index: hi):name) } then {
						expanded:set(key: hi, value: true);
						hopFns:push(item: hi);
					}
				}
			}
			if { hopFns:length() > 0 } then {
				progress: true;
				range 0 hopFns:length() { (Int is hj)
					recordCalls(scanFn: modLocal:functions:get(index: hopFns:get(index: hj)));
				}
			}
		}
	}

	local Function is collectFnStrIds(IrFunction is sFn, Map[Int, Boolean] is usedStrIds){
		times sFn:blocks:length() { (Int is bi)
			local IrBlock is blk: sFn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:ConstString: local Function(String is _d, Int is strId){
						usedStrIds:set(key: strId, value: true);
					},
					IrInst:GlobalAddr: local Function(String is _d, String is gname){
						if { gname:startsWith(prefix: '.str.') && gname:length() > 5 } then {
							local Int is sid: 0;
							local Boolean is okDigits: true;
							range 5 gname:length() { (Int is gi)
								local Int is b: gname:byteAt(index: gi);
								if { b >= 48 && b <= 57 } then {
									sid: sid * 10 + (b - 48);
								} else {
									okDigits: false;
								}
							}
							if { okDigits } then { usedStrIds:set(key: sid, value: true); }
						}
					}
				] default {}
			}
		}
	}

	local Function is collectPrimaryHeaderFns(IrModule is modLocal, Map of Boolean is calledInShard){
		each modLocal:globalInits { (String is giv)
			recordShardSym(raw: giv, calledInShard: calledInShard);
		}
		times modLocal:structs:length() { (Int is si)
			local IrStruct is st: modLocal:structs:get(index: si);
			local Boolean is hasItable: st:itableKeys:length() > 0;
			range 0 st:vtableFns:length() { (Int is vi)
				if { !(vi == 2 && hasItable) } then {
					local String is vfn: st:vtableFns:get(index: vi);
					if { vfn != '' && vfn != 'null' } then { calledInShard:set(key: vfn, value: true); }
				}
			}
			each st:itableFns { ([String] is row)
				each row { (String is ifn)
					if { ifn != '' && ifn != 'null' && !ifn:startsWith(prefix: '__field__:') } then {
						calledInShard:set(key: ifn, value: true);
					}
				}
			}
			if { !st:isAnonymous } then {
				if { st:constructFn != '' && st:constructFn != 'null' } then {
					calledInShard:set(key: st:constructFn, value: true);
				}
				each st:heldGetters { (String is hg)
					if { hg != '' && hg != 'null' } then { calledInShard:set(key: hg, value: true); }
				}
				if { modLocal:emitMethodMeta } then {
					each st:metaMethodFns { (String is mf)
						if { mf != '' && mf != 'null' } then { calledInShard:set(key: mf, value: true); }
					}
				}
			}
		}
	}

	local Function of Task of String is spawnShardWorker(
		ThreadScope is scope,
		Int is myShard,
		String is myHdr,
		Boolean is dbgFlag,
		Boolean is comdatFlag,
		Boolean is includeBuiltins,
		[Int] is myBucket,
		IrModule is mod,
		[Int] is ownerShard,
		[String] is fnDecls,
		[String] is fnAvailExt
	){
		local >>[Int]<< is myFnsQ: ();
		myFnsQ:push(item: myBucket);
		local >>IrModule<< is modQ: ();
		modQ:push(item: mod);
		local >>[Int]<< is ownerShardQ: ();
		ownerShardQ:push(item: ownerShard);
		local >>[String]<< is fnDeclsQ: ();
		fnDeclsQ:push(item: fnDecls);
		local >>[String]<< is fnAvailExtQ: ();
		fnAvailExtQ:push(item: fnAvailExt);
		return scope:spawnTyped(task: local Function of String(){
			local LlvmEmitter is wEm: ();
			wEm:debugMode: dbgFlag;
			wEm:instEm:debugMode: dbgFlag;
			wEm:instEm:useComdatWeakOdr: comdatFlag;
			local IrModule is modLocal: modQ:pop(default: IrModule());
			wEm:instEm:initAcyclicStructs(structs: modLocal:structs);
			if { dbgFlag } then { wEm:instEm:initDebugState(structs: modLocal:structs); }
			local Array of String is out: Array([myHdr]);
			if { dbgFlag } then { out:add(item: "declare void @llvm.dbg.declare(metadata, metadata, metadata)\n"); }
			local [Int] is ownerShardLocal: ownerShardQ:pop(default: []);
			local [String] is fnDeclsLocal: fnDeclsQ:pop(default: []);
			local [String] is fnAvailExtLocal: fnAvailExtQ:pop(default: []);
			local [Int] is myFnsLocal: myFnsQ:pop(default: []);
			local Int is nFn: modLocal:functions:length();
			local Map[Int, Boolean] is usedStrIds: Map();
			if { includeBuiltins } then {
				range 0 modLocal:rttiPairStrIds:length() { (Int is rpi)
					usedStrIds:set(key: modLocal:rttiPairStrIds:get(index: rpi), value: true);
				}
			}
			local Map of Boolean is ownedFns: Map();
			range 0 myFnsLocal:length() { (Int is k0)
				local IrFunction is ownFn: modLocal:functions:get(index: myFnsLocal:get(index: k0));
				ownedFns:set(key: ownFn:name, value: true);
				wEm:collectFnStrIds(sFn: ownFn, usedStrIds: usedStrIds);
			}
			local Map of Boolean is calledInShard: Map();
			times modLocal:visitDestroyFns:length() { (Int is vi)
				local String is vdName: modLocal:visitDestroyFns:get(index: vi);
				local String is vfName: modLocal:visitFns:get(index: vi);
				if { ownedFns:has(key: vfName) } then {
					calledInShard:set(key: vdName, value: true);
				}
			}
			if { !dbgFlag } then {
				if { myShard == 0 } then {
					wEm:collectPrimaryHeaderFns(modLocal: modLocal, calledInShard: calledInShard);
				}
				wEm:collectShardCalledFns(
					modLocal: modLocal, myFnsLocal: myFnsLocal, ownerShardLocal: ownerShardLocal,
					fnAvailExtLocal: fnAvailExtLocal, myShard: myShard, calledInShard: calledInShard
				);
			}
			local Array of String is declOut: Array();
			local Map of Boolean is seenDecls: Map();
			range 0 nFn { (Int is di)
				if { ownerShardLocal:get(index: di) != myShard } then {
					local String is dName: modLocal:functions:get(index: di):name;
					if { !ownedFns:has(key: dName) && !seenDecls:has(key: dName) } then {
						seenDecls:set(key: dName, value: true);
						local String is aeBody: fnAvailExtLocal:get(index: di);
						if { !dbgFlag && aeBody != '' && calledInShard:has(key: dName) } then {
							wEm:collectFnStrIds(sFn: modLocal:functions:get(index: di), usedStrIds: usedStrIds);
							declOut:add(item: aeBody);
						} else if { dbgFlag || calledInShard:has(key: dName) } then {
							declOut:add(item: fnDeclsLocal:get(index: di));
						}
					}
				}
			}
			local Array of Int is strIdKeys: usedStrIds:keys();
			range 0 strIdKeys:length() { (Int is ski)
				local Int is sid: strIdKeys:get(index: ski, default: -1);
				if { sid >= 0 && sid < modLocal:stringLiterals:length() } then {
					out:add(item: wEm:instEm:emitCStrGlobal(sym: "@.str.{{sid}}", val: modLocal:stringLiterals:get(index: sid), linkage: 'private'));
					out:add(item: "@.str.cache.{{sid}} = internal global ptr null, align 8\n");
				}
			}
			if { strIdKeys:length() > 0 } then { out:add(item: "\n"); }
			out:add(item: declOut:join(separator: ''));
			out:add(item: "\n");
			local Map of Boolean is emittedOwned: Map();
			range 0 myFnsLocal:length() { (Int is k)
				local IrFunction is myFn: modLocal:functions:get(index: myFnsLocal:get(index: k));
				if { !emittedOwned:has(key: myFn:name) } then {
					emittedOwned:set(key: myFn:name, value: true);
					out:add(item: "{{wEm:instEm:emitFunction(fn: myFn)}}\n");
				}
			}
			out:add(item: wEm:emitVisitCtor(mod: modLocal, ownedFns: ownedFns, matchAll: false, includeBuiltins: includeBuiltins));
			if { dbgFlag } then { out:add(item: wEm:instEm:emitDebugMetadata()); }
			return out:join(separator: '');
		});
	}

	local Function is partitionFunctionsLpt(
		[Int] is weights,
		Int is nShards,
		[[Int]] is buckets,
		[Int] is ownerShard
	){
		local Int is nFn: weights:length();
		local [Int] is sortedIdx: [];
		times nFn { (Int is i) sortedIdx:push(item: i); }
		range 1 nFn { (Int is si)
			local Int is keyIdx: sortedIdx:get(index: si);
			local Int is keyW: weights:get(index: keyIdx);
			local Int is sj: si - 1;
			while { sj >= 0 && weights:get(index: sortedIdx:get(index: sj)) < keyW } {
				sortedIdx:set(index: sj + 1, item: sortedIdx:get(index: sj));
				sj: sj - 1;
			}
			sortedIdx:set(index: sj + 1, item: keyIdx);
		}
		local [Int] is bucketWeights: [];
		repeat nShards {
			local [Int] is emptyBucket: [];
			buckets:push(item: emptyBucket);
			bucketWeights:push(item: 0);
		}
		repeat nFn { ownerShard:push(item: 0); }
		times nFn { (Int is pi)
			local Int is fi: sortedIdx:get(index: pi);
			local Int is fw: weights:get(index: fi);
			if { fw <= 0 } then {
				ownerShard:set(index: fi, item: -1);
			} else {
				local Int is bestB: 0;
				local Int is bestL: bucketWeights:get(index: 0);
				range 1 nShards { (Int is bi)
					local Int is curL: bucketWeights:get(index: bi);
					if { curL < bestL } then { bestL: curL; bestB: bi; }
				}
				buckets:get(index: bestB):push(item: fi);
				bucketWeights:set(index: bestB, item: bestL + fw);
				ownerShard:set(index: fi, item: bestB);
			}
		}
	}

	## Emits [mod] split across [shards] independent LLVM IR translation units
	## for parallel clang -c compilation.
	Function of [String] is emitShardsScoped(IrModule is mod, ThreadScope is scope, Int is shards: 1, Boolean is allowSingleModule: true){
		local Int is nFn: mod:functions:length();
		if { allowSingleModule && (shards <= 1 || nFn <= 1) && skipEmitFnNames:length() == 0 } then { return [emitModule(mod: mod)]; }
		local Int is nShards: if({ shards < nFn }, { shards }, { nFn });
		local Boolean is dbgFlag: debugMode;
		instEm:debugMode: dbgFlag;
		instEm:initAcyclicStructs(structs: mod:structs);
		local [Int] is weights: [];
		local [String] is fnDecls: [];
		local [String] is fnAvailExt: [];
		times nFn { (Int is i)
			local IrFunction is f0: mod:functions:get(index: i);
			local Boolean is skipF0: f0:isExternal || skipEmitFnNames:has(key: f0:name);
			local Int is w0: if({ skipF0 }, { 0 }, { 1 });
			if { !skipF0 } then {
				range 0 f0:blocks:length() { (Int is bi0)
					w0: w0 + f0:blocks:get(index: bi0):insts:length();
				}
			}
			weights:push(item: w0);
			fnDecls:push(item: emitFunctionDecl(fn: f0));
			local Boolean is isPoolDrain: f0:name == 'Pool_poolReleaseTo' || f0:name == 'Pool_releaseToTransferring';
			if { nShards > 1 && !dbgFlag && !f0:isExternal && !skipF0 && !isPoolDrain && f0:name != 'main' && (w0 <= 40 || (f0:alwaysInline && w0 <= 80)) } then {
				fnAvailExt:push(item: instEm:emitFunction(fn: f0, availableExternally: true));
			} else {
				fnAvailExt:push(item: '');
			}
		}

		local [[Int]] is buckets: [];
		local [Int] is ownerShard: [];
		partitionFunctionsLpt(weights: weights, nShards: nShards, buckets: buckets, ownerShard: ownerShard);

		local Int is pMask: scanPreludeUsageMask(mod: mod);
		local Boolean is incSimd: (pMask & 1) != 0;
		local Boolean is incDyn: (pMask & 2) != 0;
		local String is primaryHdr: emitShardHeader(mod: mod, isPrimary: true, emitStrings: false, includeSimd: incSimd, includeDynLib: incDyn);
		local String is secondaryHdr: emitShardHeader(mod: mod, isPrimary: false, emitStrings: false, includeSimd: incSimd, includeDynLib: incDyn);

		local Boolean is comdatFlag: effectiveComdatWeakOdr(mod: mod);
		local [Task of String] is shardTasks: [];
		local Int is s: 0;
		while { s < nShards } {
			local String is myHdr: if({ s == 0 }, { primaryHdr }, { secondaryHdr });
			shardTasks:push(item: spawnShardWorker(
				scope: scope, myShard: s, myHdr: myHdr, dbgFlag: dbgFlag, comdatFlag: comdatFlag, includeBuiltins: s == 0, myBucket: buckets:get(index: s),
				mod: mod, ownerShard: ownerShard, fnDecls: fnDecls, fnAvailExt: fnAvailExt
			));
			s++;
		}
		local [String] is results: [];
		range 0 shardTasks:length() { (Int is ri)
			results:push(item: shardTasks:get(index: ri):await());
		}
		return results;
	}

	local Function of Boolean is tryAddSynthHelper(String is rawSym, Map of Boolean is specGenFns, Map of Boolean is out){
		if { rawSym == '' } then { return false; }
		local String is sym: if({ rawSym:startsWith(prefix: '@') }, { rawSym:substring(start: 1, end: rawSym:length()) }, { rawSym });
		if { sym == '' || out:has(key: sym) } then { return false; }
		if {
			specGenFns:has(key: sym)
			|| sym:startsWith(prefix: '__spec_concat_')
			|| sym:contains(needle: '__cspec_')
		} then {
			out:set(key: sym, value: true);
			return true;
		}
		return false;
	}

	local Function of Boolean is scanFnSynthHelpers(IrFunction is fn, Map of Boolean is specGenFns, Map of Boolean is out){
		local Boolean is added: false;
		each fn:blocks { (IrBlock is blk)
			each blk:insts { (IrInst is inst)
				match inst when [
					IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _a){
						if { tryAddSynthHelper(rawSym: callee, specGenFns: specGenFns, out: out) } then { added: true; }
					},
					IrInst:GlobalAddr: local Function(String is _d, String is globalName){
						if { tryAddSynthHelper(rawSym: globalName, specGenFns: specGenFns, out: out) } then { added: true; }
					},
					IrInst:AllocObj: local Function(String is _d, String is _sn, String is destroyFn){
						if { tryAddSynthHelper(rawSym: destroyFn, specGenFns: specGenFns, out: out) } then { added: true; }
					},
					else: {}
				];
			}
		}
		return added;
	}

	local Function of [Int] is buildSliceBucket(
		IrModule is mod,
		Map of Boolean is fnNames,
		Map of Int is fnIdxByName,
		Map of Boolean is specGenFns
	){
		local Map of Boolean is synthHelpers: Map();
		local [Int] is queue: [];
		each fnNames:keys() { (String is k)
			if { fnIdxByName:has(key: k) } then {
				queue:push(item: fnIdxByName:get(key: k, default: -1));
			}
		}
		local Int is qi: 0;
		while { qi < queue:length() } {
			local Int is fi: queue:get(index: qi);
			qi++;
			if { fi >= 0 && fi < mod:functions:length() } then {
				local Map of Boolean is found: Map();
				if { scanFnSynthHelpers(fn: mod:functions:get(index: fi), specGenFns: specGenFns, out: found) } then {
					each found:keys() { (String is sh)
						if { !synthHelpers:has(key: sh) && !fnNames:has(key: sh) && fnIdxByName:has(key: sh) } then {
							synthHelpers:set(key: sh, value: true);
							queue:push(item: fnIdxByName:get(key: sh, default: -1));
						} else if { !synthHelpers:has(key: sh) && !fnNames:has(key: sh) } then {
							synthHelpers:set(key: sh, value: true);
						}
					}
				}
			}
		}
		local [Int] is bucket: [];
		local Map of Boolean is seenIdx: Map();
		each queue { (Int is idx)
			if { idx >= 0 } then {
				local String is ik: "{{idx}}";
				if { !seenIdx:has(key: ik) } then {
					seenIdx:set(key: ik, value: true);
					bucket:push(item: idx);
				}
			}
		}
		return bucket;
	}

	local Function is recordSliceRefSym(
		String is raw,
		Map of Boolean is calledInShard,
		Map of Boolean is usedGlobals,
		Map of Boolean is usedTypenames,
		Map of Boolean is usedVtables
	){
		if { !raw:startsWith(prefix: '@') || raw:length() <= 1 } then { return; }
		local String is sym: raw:substring(start: 1, end: raw:length());
		if { sym:startsWith(prefix: '.typename.') } then {
			usedTypenames:set(key: sym:substring(start: 10, end: sym:length()), value: true);
		} else if { sym:startsWith(prefix: '.vtable.') } then {
			usedVtables:set(key: sym:substring(start: 8, end: sym:length()), value: true);
		} else {
			calledInShard:set(key: sym, value: true);
			usedGlobals:set(key: sym, value: true);
		}
	}

	local Function is addRuntimeBuiltinsToCalled(Map of Boolean is calledInShard){
		calledInShard:set(key: 'Arc_allocObj', value: true);
		calledInShard:set(key: 'Arc_allocObjAcyclic', value: true);
		calledInShard:set(key: 'Arc_retain', value: true);
		calledInShard:set(key: 'Arc_release', value: true);
		calledInShard:set(key: 'Arc_destroyObj', value: true);
		calledInShard:set(key: 'Arc_onVisitEdge', value: true);
		calledInShard:set(key: 'Arc_visitByDestroy', value: true);
		calledInShard:set(key: 'Arc_addPossibleRoot', value: true);
		calledInShard:set(key: 'Arc_recordPruneRescue', value: true);
		calledInShard:set(key: 'Arc_prune', value: true);
		calledInShard:set(key: 'Buf_bufAppendBuf', value: true);
		calledInShard:set(key: 'Cleanup_threadCleanup', value: true);
		calledInShard:set(key: 'Heap_allocMem', value: true);
		calledInShard:set(key: 'Heap_freeMem', value: true);
		calledInShard:set(key: 'Heap_reallocMem', value: true);
		calledInShard:set(key: 'Intern_internCstr', value: true);
		calledInShard:set(key: 'Pool_poolFrame', value: true);
		calledInShard:set(key: 'Pool_poolReleaseTo', value: true);
		calledInShard:set(key: 'Pool_releaseToTransferring', value: true);
		calledInShard:set(key: 'Pool_threadCleanup', value: true);
		calledInShard:set(key: 'Pool_unclaimAddr', value: true);
		calledInShard:set(key: 'Pool_claimPool', value: true);
	}

	local Function is recordSliceArgSyms(
		[String] is vals,
		Map of Boolean is calledInShard,
		Map of Boolean is usedGlobals,
		Map of Boolean is usedTypenames,
		Map of Boolean is usedVtables
	){
		each vals { (String is v)
			recordSliceRefSym(
				raw: v, calledInShard: calledInShard, usedGlobals: usedGlobals,
				usedTypenames: usedTypenames, usedVtables: usedVtables
			);
		}
	}

	local Function is collectSliceRefs(
		IrModule is modLocal,
		[Int] is myFnsLocal,
		Map of Boolean is calledInShard,
		Map of Boolean is usedStructs,
		Map of Boolean is usedTypenames,
		Map of Boolean is usedVtables,
		Map of Boolean is usedGlobals
	){
		range 0 myFnsLocal:length() { (Int is k)
			local IrFunction is scanFn: modLocal:functions:get(index: myFnsLocal:get(index: k));
			times scanFn:blocks:length() { (Int is bi)
				local IrBlock is blk: scanFn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is av){
							local String is clean: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
							calledInShard:set(key: clean, value: true);
							recordSliceArgSyms(vals: av, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:IrCallVariadic: local Function(
							String is _d, Boolean is _hd, IrType is _rt, String is callee,
							[IrType] is _ft, [IrType] is _at, [String] is av
						){
							local String is clean: if({ callee:startsWith(prefix: '@') }, { callee:substring(start: 1, end: callee:length()) }, { callee });
							calledInShard:set(key: clean, value: true);
							recordSliceArgSyms(vals: av, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:IndirectCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _at, [String] is av){
							recordSliceRefSym(raw: fp, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
							recordSliceArgSyms(vals: av, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:IndirectCallVariadic: local Function(String is _d, Boolean is _hd, IrType is _rt, String is fp, [IrType] is _ft, [IrType] is _at, [String] is av){
							recordSliceRefSym(raw: fp, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
							recordSliceArgSyms(vals: av, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:IndirectCallAbi: local Function(String is _d, Boolean is _hd, String is _ra, String is _ro, String is fp, [String] is _aa, [String] is av){
							recordSliceRefSym(raw: fp, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
							recordSliceArgSyms(vals: av, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:AllocObj: local Function(String is _d, String is sn, String is df){
							usedStructs:set(key: sn, value: true);
							usedTypenames:set(key: sn, value: true);
							usedVtables:set(key: sn, value: true);
							if { df != '' && df != 'null' } then {
								local String is cleanDf: if({ df:startsWith(prefix: '@') }, { df:substring(start: 1, end: df:length()) }, { df });
								calledInShard:set(key: cleanDf, value: true);
							}
						},
						IrInst:InitStackObj: local Function(String is _d, String is sn){
							usedStructs:set(key: sn, value: true);
							usedTypenames:set(key: sn, value: true);
							usedVtables:set(key: sn, value: true);
						},
						IrInst:AllocaStruct: local Function(String is _sl, String is sn){ usedStructs:set(key: sn, value: true); },
						IrInst:FieldPtr: local Function(String is _d, String is op, String is sn, Int is _fi){
							usedStructs:set(key: sn, value: true);
							recordSliceRefSym(raw: op, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:PtrElem: local Function(String is _d, String is bp, Int is _idx){
							recordSliceRefSym(raw: bp, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:GlobalAddr: local Function(String is _d, String is gn){
							local String is rawGn: if({ gn:startsWith(prefix: '@') }, { gn }, { "@{{gn}}" });
							recordSliceRefSym(raw: rawGn, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:IrCast: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
							recordSliceRefSym(raw: val, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:IrCastU: local Function(String is _d, String is val, IrType is _ft, IrType is _tt){
							recordSliceRefSym(raw: val, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:Load: local Function(String is _d, String is sl, IrType is _ty){
							recordSliceRefSym(raw: sl, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:Store: local Function(String is sl, String is val, IrType is _ty){
							recordSliceArgSyms(vals: [sl, val], calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:UnaryOp: local Function(String is _d, String is _op, String is operand, IrType is _ty){
							recordSliceRefSym(raw: operand, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:Retain: local Function(String is val){
							recordSliceRefSym(raw: val, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:Release: local Function(String is val){
							recordSliceRefSym(raw: val, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:Ret: local Function(Boolean is _hv, String is val, IrType is _ty){
							recordSliceRefSym(raw: val, calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:Cmp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
							recordSliceArgSyms(vals: [lhs, rhs], calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						},
						IrInst:BinOp: local Function(String is _d, String is _op, String is lhs, String is rhs, IrType is _ty){
							recordSliceArgSyms(vals: [lhs, rhs], calledInShard: calledInShard, usedGlobals: usedGlobals, usedTypenames: usedTypenames, usedVtables: usedVtables);
						}
					] default {}
				}
			}
		}
		addRuntimeBuiltinsToCalled(calledInShard: calledInShard);
	}

	local Function of String is buildSliceBaseHeader(Boolean is includeSimd, Boolean is includeDynLib){
		local LlvmRuntimePrelude is prelude: ();
		local Str is preText: prelude:emitAllForShard(
			isPrimary: false, enablePrune: true, includeSimd: includeSimd, includeDynLib: includeDynLib
		);
		local String is regDecls: "@spec_class_registry = external dso_local constant i8\n@spec_held_registry = external dso_local constant i8\n@__spec_rtti_pairs = external dso_local constant i8\ndeclare i32 @spec_class_registry_count()\n";
		return "; Spec LLVM IR (slice)\n{{preText}}\n{{regDecls}}{{emitVtableForHelper()}}\n";
	}

	local Function of Task of String is spawnSliceWorker(
		ThreadScope is scope,
		String is baseHdr,
		Boolean is comdatFlag,
		[Int] is myBucket,
		IrModule is mod,
		Map of String is fnDeclByName,
		Map of String is structDefByName,
		Map of String is globalDeclByName,
		Map of String is extSpecDeclByName
	){
		local >>[Int]<< is myFnsQ: ();
		myFnsQ:push(item: myBucket);
		local >>IrModule<< is modQ: ();
		modQ:push(item: mod);
		local >>Map of String<< is fnDeclQ: ();
		fnDeclQ:push(item: fnDeclByName);
		local >>Map of String<< is structDefQ: ();
		structDefQ:push(item: structDefByName);
		local >>Map of String<< is globalDeclQ: ();
		globalDeclQ:push(item: globalDeclByName);
		local >>Map of String<< is extDeclQ: ();
		extDeclQ:push(item: extSpecDeclByName);
		return scope:spawnTyped(task: local Function of String(){
			local LlvmEmitter is wEm: ();
			wEm:instEm:useComdatWeakOdr: comdatFlag;
			local IrModule is modLocal: modQ:pop(default: IrModule());
			local [Int] is myFnsLocal: myFnsQ:pop(default: []);
			local Map of String is fnDeclsMap: fnDeclQ:pop(default: Map());
			local Map of String is structDefsMap: structDefQ:pop(default: Map());
			local Map of String is globalDeclsMap: globalDeclQ:pop(default: Map());
			local Map of String is extDeclsMap: extDeclQ:pop(default: Map());
			wEm:instEm:initAcyclicStructs(structs: modLocal:structs);
			local Array of String is out: Array([baseHdr]);
			local Map[Int, Boolean] is usedStrIds: Map();
			local Map of Boolean is ownedFns: Map();
			range 0 myFnsLocal:length() { (Int is k0)
				local IrFunction is ownFn: modLocal:functions:get(index: myFnsLocal:get(index: k0));
				ownedFns:set(key: ownFn:name, value: true);
				wEm:collectFnStrIds(sFn: ownFn, usedStrIds: usedStrIds);
			}
			local Map of Boolean is calledInShard: Map();
			local Map of Boolean is usedStructs: Map();
			local Map of Boolean is usedTypenames: Map();
			local Map of Boolean is usedVtables: Map();
			local Map of Boolean is usedGlobals: Map();
			times modLocal:visitDestroyFns:length() { (Int is vi)
				local String is vdName: modLocal:visitDestroyFns:get(index: vi);
				local String is vfName: modLocal:visitFns:get(index: vi);
				if { ownedFns:has(key: vfName) } then {
					calledInShard:set(key: vdName, value: true);
				}
			}
			wEm:collectSliceRefs(
				modLocal: modLocal, myFnsLocal: myFnsLocal,
				calledInShard: calledInShard, usedStructs: usedStructs,
				usedTypenames: usedTypenames, usedVtables: usedVtables, usedGlobals: usedGlobals
			);
			each usedGlobals:keys() { (String is gn)
				if { globalDeclsMap:has(key: gn) } then {
					out:add(item: globalDeclsMap:get(key: gn, default: ''));
				}
			}
			each usedStructs:keys() { (String is sn)
				if { structDefsMap:has(key: sn) } then {
					out:add(item: structDefsMap:get(key: sn, default: ''));
				}
			}
			each usedTypenames:keys() { (String is tn)
				out:add(item: "@.typename.{{tn}} = external hidden constant i8\n");
			}
			each usedVtables:keys() { (String is vn)
				out:add(item: "@.vtable.{{vn}} = external hidden constant i8\n");
			}
			local Array of Int is strIdKeys: usedStrIds:keys();
			range 0 strIdKeys:length() { (Int is ski)
				local Int is sid: strIdKeys:get(index: ski, default: -1);
				if { sid >= 0 && sid < modLocal:stringLiterals:length() } then {
					out:add(item: wEm:instEm:emitCStrGlobal(sym: "@.str.{{sid}}", val: modLocal:stringLiterals:get(index: sid), linkage: 'private'));
					out:add(item: "@.str.cache.{{sid}} = internal global ptr null, align 8\n");
				}
			}
			if { strIdKeys:length() > 0 } then { out:add(item: "\n"); }
			each calledInShard:keys() { (String is cname)
				if { !ownedFns:has(key: cname) } then {
					if { fnDeclsMap:has(key: cname) } then {
						out:add(item: fnDeclsMap:get(key: cname, default: ''));
					} else if { extDeclsMap:has(key: cname) } then {
						out:add(item: extDeclsMap:get(key: cname, default: ''));
					}
				}
			}
			out:add(item: "\n");
			local Map of Boolean is emittedOwned: Map();
			range 0 myFnsLocal:length() { (Int is k)
				local IrFunction is myFn: modLocal:functions:get(index: myFnsLocal:get(index: k));
				if { !emittedOwned:has(key: myFn:name) } then {
					emittedOwned:set(key: myFn:name, value: true);
					out:add(item: "{{wEm:instEm:emitFunction(fn: myFn)}}\n");
				}
			}
			out:add(item: wEm:emitVisitCtor(mod: modLocal, ownedFns: ownedFns, matchAll: false, includeBuiltins: false));
			return out:join(separator: '');
		});
	}

	## Emits one secondary shard per entry in [sliceFnSets] in bounded parallel waves
	## of at most [threads] tasks, using minimal per-slice headers and external
	## declarations and invoking [onSlice](index, llText) after each wave so callers
	## can stream `.ll` files to disk without buffering all slices in RAM.
	Function is emitSlicesStreamScoped(
		IrModule is mod,
		[Map of Boolean] is sliceFnSets,
		ThreadScope is scope,
		Function is onSlice,
		Int is threads: 1,
		Map of Boolean is ownedBySlices: Map()
	){
		local Int is nSlices: sliceFnSets:length();
		if { nSlices == 0 } then { return; }
		local Int is nFn: mod:functions:length();
		local Map of String is fnDeclByName: Map();
		local Map of Boolean is specGenFns: Map();
		local Map of Int is fnIdxByName: Map();
		times nFn { (Int is i)
			local IrFunction is f0: mod:functions:get(index: i);
			fnDeclByName:set(key: f0:name, value: emitFunctionDecl(fn: f0));
			fnIdxByName:set(key: f0:name, value: i);
			if { f0:isSpecializedGeneric && !f0:isExternal && !ownedBySlices:has(key: f0:name) } then {
				specGenFns:set(key: f0:name, value: true);
			}
		}
		local Map of String is structDefByName: Map();
		times mod:structs:length() { (Int is esi)
			local IrStruct is est: mod:structs:get(index: esi);
			local Array of String is eParts: Array();
			range 0 est:fieldTypes:length() { (Int is efi)
				eParts:add(item: instEm:llvmType(ty: est:fieldTypes:get(index: efi)));
			}
			structDefByName:set(key: est:name, value: "%struct.{{est:name}} = type { {{eParts:join(separator: ', ')}} }\n");
		}
		local Map of String is globalDeclByName: Map();
		range 0 mod:globalNames:length() { (Int is egi)
			local String is egn: mod:globalNames:get(index: egi);
			local IrType is egt: mod:globalTypes:get(index: egi);
			local Boolean is eTls: mod:globalThreadLocal:get(index: egi, default: false);
			local Int is eArr: mod:globalArrayLen:get(index: egi, default: 0);
			local String is eTlsKw: if({ eTls }, { 'thread_local ' }, { '' });
			local String is eTyStr: if({ eArr > 0 }, { "[{{eArr}} x {{instEm:llvmType(ty: egt)}}]" }, { instEm:llvmType(ty: egt) });
			globalDeclByName:set(key: egn, value: "@{{egn}} = external hidden {{eTlsKw}}global {{eTyStr}}\n");
		}
		local Map of String is extSpecDeclByName: buildExternalSpecDeclMap(mod: mod);
		local [String] is baseHdrCache: ['', '', '', ''];
		local Boolean is comdatFlag: effectiveComdatWeakOdr(mod: mod);
		local Int is waveSize: if({ threads > 1 }, { threads }, { 1 });
		local Int is baseIdx: 0;
		while { baseIdx < nSlices } {
			local Int is endIdx: baseIdx + waveSize;
			if { endIdx > nSlices } then { endIdx: nSlices; }
			local [Task of String] is tasks: [];
			local [Int] is taskSliceIdx: [];
			local Int is si: baseIdx;
			while { si < endIdx } {
				local [Int] is bucket: buildSliceBucket(
					mod: mod, fnNames: sliceFnSets:get(index: si), fnIdxByName: fnIdxByName, specGenFns: specGenFns
				);
				if { bucket:length() > 0 } then {
					local Int is sMask: 0;
					each bucket { (Int is bi)
						if { sMask != 3 } then {
							sMask: scanFnPreludeUsage(fn: mod:functions:get(index: bi), curMask: sMask);
						}
					}
					local String is baseHdr: baseHdrCache:get(index: sMask);
					if { baseHdr == '' } then {
						baseHdr: buildSliceBaseHeader(includeSimd: (sMask & 1) != 0, includeDynLib: (sMask & 2) != 0);
						baseHdrCache:set(index: sMask, item: baseHdr);
					}
					tasks:push(item: spawnSliceWorker(
						scope: scope, baseHdr: baseHdr, comdatFlag: comdatFlag,
						myBucket: bucket, mod: mod, fnDeclByName: fnDeclByName,
						structDefByName: structDefByName, globalDeclByName: globalDeclByName,
						extSpecDeclByName: extSpecDeclByName
					));
					taskSliceIdx:push(item: si);
				} else {
					onSlice(si, '');
				}
				si++;
			}
			times tasks:length() { (Int is ti)
				onSlice(taskSliceIdx:get(index: ti), tasks:get(index: ti):await());
			}
			baseIdx: endIdx;
		}
	}

	## Emits one secondary shard per entry in [sliceFnSets] in parallel, returning
	## all slice texts. Prefer [emitSlicesStreamScoped] for large slice batches.
	Function of [String] is emitSlicesBatchScoped(
		IrModule is mod,
		[Map of Boolean] is sliceFnSets,
		ThreadScope is scope,
		Map of Boolean is ownedBySlices: Map()
	){
		local [String] is out: [];
		times sliceFnSets:length() { (Int is _i) out:push(item: ''); }
		emitSlicesStreamScoped(
			mod: mod, sliceFnSets: sliceFnSets, scope: scope, threads: 8, ownedBySlices: ownedBySlices,
			onSlice: local Function(Int is idx, String is text){ out:set(index: idx, item: text); }
		);
		return out;
	}

	Function of String is emitModule(IrModule is mod){
		instEm:debugMode: debugMode;
		instEm:useComdatWeakOdr: effectiveComdatWeakOdr(mod: mod);
		instEm:initAcyclicStructs(structs: mod:structs);
		local Array of String is out: Array([emitModuleHeader(mod: mod)]);
		if { debugMode } then {
			instEm:initDebugState(structs: mod:structs);
			out:add(item: "declare void @llvm.dbg.declare(metadata, metadata, metadata)\n");
		}
		range 0 mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { mod:splitOsShards && fn:sysAbiOs != '' } then {
				if { !fn:isExternal } then {
					out:add(item: emitFunctionDecl(fn: fn));
				}
			} else {
				out:add(item: "{{instEm:emitFunction(fn: fn)}}\n");
			}
		}
		if { debugMode } then { out:add(item: instEm:emitDebugMetadata()); }
		return out:join(separator: '');
	}

	local Function of Task of String is spawnModuleChunkWorker(
		ThreadScope is scope,
		IrModule is mod,
		Boolean is comdatFlag,
		Int is sIdx,
		Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		modQ:push(item: mod);
		return scope:spawnTyped(task: local Function of String(){
			local LlvmInstEmitter is wInst: ();
			wInst:useComdatWeakOdr: comdatFlag;
			local IrModule is modLocal: modQ:pop(default: IrModule());
			wInst:initAcyclicStructs(structs: modLocal:structs);
			local Array of String is chunk: Array();
			range sIdx eIdx { (Int is k)
				local IrFunction is fn: modLocal:functions:get(index: k);
				if { modLocal:splitOsShards && fn:sysAbiOs != '' } then {
					if { !fn:isExternal } then {
						local String is retStr: wInst:llvmType(ty: fn:retType);
						local Array of String is pParts: Array();
						times fn:params:length() { (Int is pi)
							local IrParam is p: fn:params:get(index: pi);
							pParts:add(item: "{{wInst:llvmType(ty: p:ty)}} {{p:name}}");
						}
						local String is pSig: pParts:join(separator: ', ');
						if { fn:isVariadic } then {
							pSig: if({ pSig == '' }, { '...' }, { "{{pSig}}, ..." });
						}
						chunk:add(item: "declare {{retStr}} @{{fn:name}}({{pSig}})\n");
					}
				} else {
					chunk:add(item: "{{wInst:emitFunction(fn: fn)}}\n");
				}
			}
			return chunk:join(separator: '');
		});
	}

	## Emits an [IrModule] to LLVM IR text, parallelizing per-function emission
	## across [threads] tasks inside [scope] when debug metadata is disabled.
	Function of String is emitModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		if { debugMode || threads <= 1 || mod:functions:length() <= 1 } then {
			return emitModule(mod: mod);
		}
		local Int is nFn: mod:functions:length();
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local Boolean is comdatFlag: effectiveComdatWeakOdr(mod: mod);
		local [Task of String] is workerTasks: [];
		local Int is curStart: 0;
		local Int is w: 0;
		while { w < nWorkers } {
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			workerTasks:push(item: spawnModuleChunkWorker(scope: scope, mod: mod, comdatFlag: comdatFlag, sIdx: sIdx, eIdx: eIdx));
			w++;
		}
		local Array of String is out: Array([emitModuleHeader(mod: mod)]);
		times workerTasks:length() { (Int is wi)
			out:add(item: workerTasks:get(index: wi):await());
		}
		return out:join(separator: '');
	}

	## Emits a standalone LLVM IR shard containing only OS-specific `*:sysabi:{linux,macos,windows}`
	## functions and extern declarations, plus external declarations for any core helpers they call.
	Function of String is emitOsShard(IrModule is mod){
		instEm:debugMode: false;
		instEm:useComdatWeakOdr: false;
		instEm:initAcyclicStructs(structs: mod:structs);
		local LlvmRuntimePrelude is prelude: ();
		local Str is preText: prelude:emitAllForShard(isPrimary: false, enablePrune: true);
		local String is extDecls: emitExternalSpecDecls(mod: mod);
		local Array of String is out: Array(["; Spec LLVM IR (sysabi OS shard)\n{{preText}}\n{{extDecls}}\n"]);
		range 0 mod:globalNames:length() { (Int is egi)
			local String is egn: mod:globalNames:get(index: egi);
			local IrType is egt: mod:globalTypes:get(index: egi);
			local Boolean is eTls: mod:globalThreadLocal:get(index: egi, default: false);
			local Int is eArr: mod:globalArrayLen:get(index: egi, default: 0);
			local String is eTlsKw: if({ eTls }, { 'thread_local ' }, { '' });
			local String is eTyStr: if({ eArr > 0 }, { "[{{eArr}} x {{instEm:llvmType(ty: egt)}}]" }, { instEm:llvmType(ty: egt) });
			out:add(item: "@{{egn}} = external hidden {{eTlsKw}}global {{eTyStr}}\n");
		}
		times mod:structs:length() { (Int is esi)
			local IrStruct is est: mod:structs:get(index: esi);
			local Array of String is eParts: Array();
			range 0 est:fieldTypes:length() { (Int is efi)
				eParts:add(item: instEm:llvmType(ty: est:fieldTypes:get(index: efi)));
			}
			out:add(item: "%struct.{{est:name}} = type { {{eParts:join(separator: ', ')}} }\n");
			if { est:sysAbiOs != '' } then {
				local String is eqn: if({ est:qualifiedName != '' }, { est:qualifiedName }, { est:name });
				out:add(item: instEm:emitCStrGlobal(sym: "@.typename.{{est:name}}", val: eqn, linkage: 'internal', significantAddr: true));
				out:add(item: "@.vtable.{{est:name}} = internal constant [1 x ptr] zeroinitializer\n");
			} else {
				out:add(item: "@.typename.{{est:name}} = external hidden constant i8\n");
				out:add(item: "@.vtable.{{est:name}} = external hidden constant i8\n");
			}
		}
		out:add(item: "@spec_class_registry = external dso_local constant i8\n@spec_held_registry = external dso_local constant i8\n@__spec_rtti_pairs = external dso_local constant i8\ndeclare i32 @spec_class_registry_count()\n\n");
		out:add(item: emitVtableForHelper());
		local Map of Boolean is calledSyms: Map();
		local Map of Boolean is usedStrIds: Map();
		local [Int] is usedStrList: [];
		local Map of Boolean is calledDestroySyms: Map();
		range 0 mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { fn:sysAbiOs != '' && !fn:isExternal } then {
				times fn:blocks:length() { (Int is bi)
					local IrBlock is blk: fn:blocks:get(index: bi);
					times blk:insts:length() { (Int is ii)
						match blk:insts:get(index: ii) when [
							IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _av){
								calledSyms:set(key: callee, value: true);
							},
							IrInst:IrCallVariadic: local Function(
								String is _d, Boolean is _hd, IrType is _rt, String is callee,
								[IrType] is _ft, [IrType] is _at, [String] is _av
							){
								calledSyms:set(key: callee, value: true);
							},
							IrInst:GlobalAddr: local Function(String is _d, String is gname){
								calledSyms:set(key: gname, value: true);
							},
							IrInst:AllocObj: local Function(String is _d, String is _sn, String is destroyFn){
								if { destroyFn != '' && destroyFn != 'null' } then {
									calledSyms:set(key: destroyFn, value: true);
									calledDestroySyms:set(key: destroyFn, value: true);
								}
							},
							IrInst:ConstString: local Function(String is _d, Int is strId){
								local String is sk: "{{strId}}";
								if { !usedStrIds:has(key: sk) } then {
									usedStrIds:set(key: sk, value: true);
									usedStrList:push(item: strId);
								}
							}
						] default {}
					}
				}
			}
		}
		each usedStrList { (Int is sid)
			if { sid >= 0 && sid < mod:stringLiterals:length() } then {
				out:add(item: instEm:emitCStrGlobal(sym: "@.str.{{sid}}", val: mod:stringLiterals:get(index: sid), linkage: 'private'));
				out:add(item: "@.str.cache.{{sid}} = internal global ptr null, align 8\n");
			}
		}
		local Map of Boolean is declaredOsSyms: Map();
		range 0 mod:functions:length() { (Int is fi)
			local IrFunction is f0: mod:functions:get(index: fi);
			if { f0:sysAbiOs == '' && (calledSyms:has(key: f0:name) || preText:contains(needle: "@{{f0:name}}(")) } then {
				if { !declaredOsSyms:has(key: f0:name) } then {
					declaredOsSyms:set(key: f0:name, value: true);
					out:add(item: emitFunctionDecl(fn: f0));
				}
			} else if { f0:sysAbiOs != '' } then {
				declaredOsSyms:set(key: f0:name, value: true);
			}
		}
		each calledDestroySyms:keys() { (String is dfn)
			local String is dfnClean: if({ dfn:startsWith(prefix: '@') }, { dfn:substring(start: 1, end: dfn:length()) }, { dfn });
			if { !declaredOsSyms:has(key: dfnClean) } then {
				declaredOsSyms:set(key: dfnClean, value: true);
				out:add(item: "declare void @{{dfnClean}}(ptr)\n");
			}
		}
		range 0 mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { fn:sysAbiOs != '' } then {
				out:add(item: "{{instEm:emitFunction(fn: fn)}}\n");
			}
		}
		return out:join(separator: '');
	}
}
