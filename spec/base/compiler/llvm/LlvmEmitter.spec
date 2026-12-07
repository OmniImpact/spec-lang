#! Package base:compiler:llvm
#! Emits target-agnostic LLVM IR (.ll text with opaque ptr) from an IrModule,
#! supporting single-file and parallel sharded compilation.

Class is LlvmEmitter{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrParam, IrStruct, IrFunction, IrModule]],
		['base', 'compiler', 'llvm', [LlvmRuntimePrelude, LlvmStructLayout, LlvmInstEmitter]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', 'thread', [ThreadScope, Task, ReadOnly]]
	];

	Boolean is debugMode: false;
	LlvmInstEmitter is instEm: LlvmInstEmitter();

	Function of String is llvmType(IrType is ty){
		return instEm:llvmType(ty: ty);
	}

	local Function of String is emitExternalSpecDecls(IrModule is mod){
		local Map of String to Boolean is known: Map();
		local Array of String is preludeSyms: Array([
			'spec_rt_alloc', 'spec_rt_retain', 'spec_rt_release', 'spec_rt_mark_immortal',
			'spec_pool_frame', 'spec_pool_release_to', 'spec_pool_release_to_transfer', 'spec_claim_pool',
			'spec_rt_closure_new', 'spec_rt_closure_new_arity', 'spec_rt_check_closure_arity',
			'spec_rt_box_new', 'spec_rt_box_get', 'spec_rt_box_set',
			'spec_string_intern', 'spec_to_string_float', 'spec_to_string_bool',
			'spec_panic', 'spec_panic_byte_range', 'spec_panic_cast',
			'spec_buf_destroy', 'spec_buf_to_cstring', 'spec_string_copy', 'spec_string_concat', 'spec_type_name',
			'spec_math_log', 'spec_math_log2', 'spec_math_log10', 'spec_fast_random_seed', 'spec_math_random',
			'spec_time_monotonic_ns', 'spec_atomic_add', 'spec_atomic_put', 'spec_atomic_get',
			'spec_pal_random_bytes', 'spec_simd_fill4',
			'spec_simd_add4', 'spec_simd_sub4', 'spec_simd_mul4', 'spec_simd_scale4',
			'spec_simd_fma4', 'spec_simd_dot4', 'spec_simd_clamp4',
			'spec_simd_axpy4', 'spec_simd_sum4', 'spec_simd_sqrt4',
			'spec_simd_abs4', 'spec_simd_min4', 'spec_simd_max4'
		]);
		times(count: preludeSyms:length(), worker: local Function(Int is pi){
			known:set(key: preludeSyms:get(index: pi, default: ''), value: true);
		});
		times(count: mod:functions:length(), worker: local Function(Int is fi){
			known:set(key: mod:functions:get(index: fi):name, value: true);
		});
		local Array of String is out: Array();
		times(count: mod:functions:length(), worker: local Function(Int is fi){
			local IrFunction is fn: mod:functions:get(index: fi);
			times(count: fn:blocks:length(), worker: local Function(Int is bi){
				local IrBlock is blk: fn:blocks:get(index: bi);
				times(count: blk:insts:length(), worker: local Function(Int is ii){
					match(on: blk:insts:get(index: ii), when: [
						IrInst:IrCall: local Function(String is _dst, Boolean is _hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is _args){
							if({ callee:startsWith(prefix: 'spec_') && !known:has(key: callee) }, {
								known:set(key: callee, value: true);
								local Array of String is sigParts: Array();
								times(count: argTypes:length(), worker: local Function(Int is ai){
									sigParts:add(item: instEm:llvmType(ty: argTypes:get(index: ai)));
								});
								local String is sig: sigParts:join(separator: ', ');
								out:add(item: "declare {{instEm:llvmType(ty: retType)}} @{{callee}}({{sig}})\n");
							});
						}
					], default: {});
				});
			});
		});
		return out:join(separator: '');
	}

	local Function of Boolean is blockUsesArcPrune(IrBlock is blk){
		local Boolean is found: false;
		times(count: blk:insts:length(), worker: local Function(Int is ii){
			if({ !found }, {
				match(on: blk:insts:get(index: ii), when: [
					IrInst:IrCall: local Function(String is _dst, Boolean is _hasDst, IrType is _ret, String is callee, [IrType] is _at, [String] is _av){
						if({ callee == 'Arc_prune' || callee == 'Mem_prune' }, { found: true; });
					}
				], default: {});
			});
		});
		return found;
	}

	local Function of Boolean is moduleUsesArcPrune(IrModule is mod){
		local Boolean is found: false;
		times(count: mod:functions:length(), worker: local Function(Int is fi){
			if({ !found }, {
				local IrFunction is fn: mod:functions:get(index: fi);
				if({ fn:name != 'Mem_prune' && fn:name != 'Arc_prune' }, {
					times(count: fn:blocks:length(), worker: local Function(Int is bi){
						if({ !found && blockUsesArcPrune(blk: fn:blocks:get(index: bi)) }, { found: true; });
					});
				});
			});
		});
		return found;
	}

	local Function is emitStructReflectionMeta(
		IrStruct is st,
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
		if({ st:baseNames:length() > 0 }, {
			local Array of String is bItems: Array();
			range(start: 0, end: st:baseNames:length(), worker: local Function(Int is bi){
				local String is bSym: "@.bname.{{st:name}}.{{bi}}";
				out:add(item: instEm:emitCStrGlobal(sym: bSym, val: st:baseNames:get(index: bi)));
				bItems:add(item: "ptr {{bSym}}");
			});
			out:add(item: "@.bases.{{st:name}} = private constant [{{st:baseNames:length()}} x ptr] [{{bItems:join(separator: ', ')}}]\n");
			basesRef: "@.bases.{{st:name}}";
		});

		local String is methodsRef: 'null';
		if({ st:metaMethodNames:length() > 0 }, {
			local Array of String is mItems: Array();
			range(start: 0, end: st:metaMethodNames:length(), worker: local Function(Int is mi){
				local String is mSym: "@.mname.{{st:name}}.{{mi}}";
				out:add(item: instEm:emitCStrGlobal(sym: mSym, val: st:metaMethodNames:get(index: mi)));
				local String is mfn: st:metaMethodFns:get(index: mi);
				local String is mfnRef: if({ mfn == 'null' }, { 'null' }, { "@{{mfn}}" });
				local Int is mfl: st:metaMethodFlags:get(index: mi);
				local Int is mln: st:metaMethodLines:get(index: mi);
				mItems:add(item: methodMetaLayout:formatConst(values: [mSym, mfnRef, mfl as String, mln as String]));
			});
			local String is mJoined: mItems:join(separator: ', ');
			out:add(item: "@.methods.{{st:name}} = private constant [{{st:metaMethodNames:length()}} x {{methodMetaType}}] [{{mJoined}}]\n");
			methodsRef: "@.methods.{{st:name}}";
		});

		local String is fieldsRef: 'null';
		if({ st:metaFieldNames:length() > 0 }, {
			local Array of String is mfItems: Array();
			range(start: 0, end: st:metaFieldNames:length(), worker: local Function(Int is mfi){
				local String is fnSym: "@.fname.{{st:name}}.{{mfi}}";
				local String is ftSym: "@.ftype.{{st:name}}.{{mfi}}";
				out:add(item: instEm:emitCStrGlobal(sym: fnSym, val: st:metaFieldNames:get(index: mfi)));
				out:add(item: instEm:emitCStrGlobal(sym: ftSym, val: st:metaFieldTypes:get(index: mfi)));
				local Int is mfidx: st:metaFieldIndices:get(index: mfi);
				local Int is mffl: st:metaFieldFlags:get(index: mfi);
				local String is offExpr: "ptrtoint (ptr getelementptr (%struct.{{st:name}}, ptr null, i32 0, i32 {{mfidx}}) to i32)";
				mfItems:add(item: fieldMetaLayout:formatConst(values: [fnSym, ftSym, offExpr, mffl as String]));
			});
			local String is mfJoined: mfItems:join(separator: ', ');
			out:add(item: "@.fields.{{st:name}} = private constant [{{st:metaFieldNames:length()}} x {{fieldMetaType}}] [{{mfJoined}}]\n");
			fieldsRef: "@.fields.{{st:name}}";
		});

		local String is ctorPtr: if({ st:constructFn == 'null' }, { 'null' }, { "@{{st:constructFn}}" });
		local [String] is metaVals: [
			"@.typename.{{st:name}}", "@.src.{{st:name}}", basesRef, st:baseNames:length() as String,
			ctorPtr, methodsRef, st:metaMethodNames:length() as String, fieldsRef, st:metaFieldNames:length() as String
		];
		out:add(item: "@.meta.{{st:name}} = private constant {{classMetaLayout:formatConst(values: metaVals)}}\n");
		classMetaRefs:add(item: "ptr @.meta.{{st:name}}");

		if({ st:heldNames:length() > 0 }, {
			local Array of String is hnItems: Array();
			local Array of String is hgItems: Array();
			range(start: 0, end: st:heldNames:length(), worker: local Function(Int is hi){
				local String is hSym: "@.hname.{{st:name}}.{{hi}}";
				out:add(item: instEm:emitCStrGlobal(sym: hSym, val: st:heldNames:get(index: hi)));
				local String is hg: st:heldGetters:get(index: hi);
				local String is hgPtr: if({ hg == 'null' }, { 'null' }, { "@{{hg}}" });
				hnItems:add(item: "ptr {{hSym}}");
				hgItems:add(item: "ptr {{hgPtr}}");
			});
			out:add(item: "@.held_names.{{st:name}} = private constant [{{st:heldNames:length()}} x ptr] [{{hnItems:join(separator: ', ')}}]\n");
			out:add(item: "@.held_getters.{{st:name}} = private constant [{{st:heldGetters:length()}} x ptr] [{{hgItems:join(separator: ', ')}}]\n");
			local [String] is heVals: [
				"@.typename.{{st:name}}", "@.held_names.{{st:name}}",
				st:heldNames:length() as String, "@.held_getters.{{st:name}}"
			];
			heldEntryItems:add(item: heldEntryLayout:formatConst(values: heVals));
		});
	}

	local Function of String is emitPrimaryBody(IrModule is mod, Boolean is isShard){
		local Array of String is out: Array();
		local String is gLink: if({ isShard }, { 'hidden' }, { 'internal' });
		local String is vtLink: if({ isShard }, { 'hidden ' }, { '' });
		local String is strLink: if({ isShard }, { 'hidden' }, { 'private' });

		range(start: 0, end: mod:globalNames:length(), worker: local Function(Int is gi){
			local String is gn: mod:globalNames:get(index: gi);
			local IrType is gt: mod:globalTypes:get(index: gi);
			local String is giv: mod:globalInits:get(index: gi);
			out:add(item: "@{{gn}} = {{gLink}} global {{instEm:llvmType(ty: gt)}} {{giv}}\n");
		});
		if({ mod:globalNames:length() > 0 }, { out:add(item: "\n"); });

		local LlvmStructLayout is methodMetaLayout: LlvmStructLayout:methodMeta();
		local LlvmStructLayout is fieldMetaLayout: LlvmStructLayout:fieldMeta();
		local LlvmStructLayout is classMetaLayout: LlvmStructLayout:classMeta();
		local LlvmStructLayout is heldEntryLayout: LlvmStructLayout:heldEntry();
		local String is heldEntryType: heldEntryLayout:llvmType();
		local Array of String is classMetaRefs: Array();
		local Array of String is heldEntryItems: Array();

		times(count: mod:structs:length(), worker: local Function(Int is si){
			local IrStruct is st: mod:structs:get(index: si);
			local Array of String is fieldParts: Array();
			range(start: 0, end: st:fieldTypes:length(), worker: local Function(Int is fi){
				fieldParts:add(item: instEm:llvmType(ty: st:fieldTypes:get(index: fi)));
			});
			out:add(item: "%struct.{{st:name}} = type { {{fieldParts:join(separator: ', ')}} }\n");
			local String is qn: if({ st:qualifiedName != '' }, { st:qualifiedName }, { st:name });
			out:add(item: instEm:emitCStrGlobal(sym: "@.typename.{{st:name}}", val: qn, linkage: strLink));
			local Int is vtLen: st:vtableFns:length();
			if({ vtLen > 0 }, {
				local Array of String is vtParts: Array();
				range(start: 0, end: vtLen, worker: local Function(Int is vi){
					local String is vfn: st:vtableFns:get(index: vi);
					vtParts:add(item: if({ vfn == 'null' }, { 'ptr null' }, { "ptr @{{vfn}}" }));
				});
				out:add(item: "@.vtable.{{st:name}} = {{vtLink}}constant [{{vtLen}} x ptr] [{{vtParts:join(separator: ', ')}}]\n");
			}, {
				out:add(item: "@.vtable.{{st:name}} = {{vtLink}}constant [1 x ptr] zeroinitializer\n");
			});
			emitStructReflectionMeta(
				st: st, out: out, classMetaRefs: classMetaRefs, heldEntryItems: heldEntryItems,
				methodMetaLayout: methodMetaLayout, fieldMetaLayout: fieldMetaLayout,
				classMetaLayout: classMetaLayout, heldEntryLayout: heldEntryLayout
			);
		});
		if({ mod:structs:length() > 0 }, { out:add(item: "\n"); });

		local Int is cmCount: classMetaRefs:length();
		if({ cmCount > 0 }, {
			out:add(item: "@spec_class_registry = constant [{{cmCount}} x ptr] [{{classMetaRefs:join(separator: ', ')}}]\n");
		}, {
			out:add(item: "@spec_class_registry = constant [1 x ptr] zeroinitializer\n");
		});
		out:add(item: "define i32 @spec_class_registry_count() {\n  ret i32 {{cmCount}}\n}\n");
		out:add(item: emitVisitRegistry(mod: mod));

		heldEntryItems:add(item: "{{heldEntryType}} zeroinitializer");
		out:add(item: "@spec_held_registry = constant [{{heldEntryItems:length()}} x {{heldEntryType}}] [{{heldEntryItems:join(separator: ', ')}}]\n\n");

		range(start: 0, end: mod:stringLiterals:length(), worker: local Function(Int is li){
			out:add(item: instEm:emitCStrGlobal(sym: "@.str.{{li}}", val: mod:stringLiterals:get(index: li), linkage: strLink));
			out:add(item: "@.str.cache.{{li}} = {{gLink}} global ptr null, align 8\n");
		});
		if({ mod:stringLiterals:length() > 0 }, { out:add(item: "\n"); });
		return out:join(separator: '');
	}

	local Function of String is emitModuleHeader(IrModule is mod){
		local LlvmRuntimePrelude is prelude: LlvmRuntimePrelude();
		local Boolean is hasPrune: moduleUsesArcPrune(mod: mod);
		local Str is preText: prelude:emitAll(enablePrune: hasPrune);
		local String is extDecls: emitExternalSpecDecls(mod: mod);
		local String is body: emitPrimaryBody(mod: mod, isShard: false);
		return "; Spec LLVM IR\n{{preText}}\n{{extDecls}}\n{{body}}";
	}

	local Function of String is emitShardHeader(IrModule is mod, Boolean is isPrimary){
		local LlvmRuntimePrelude is prelude: LlvmRuntimePrelude();
		local Boolean is hasPrune: moduleUsesArcPrune(mod: mod);
		local Str is preText: prelude:emitAllForShard(isPrimary: isPrimary, enablePrune: hasPrune);
		local String is extDecls: emitExternalSpecDecls(mod: mod);
		if({ isPrimary }, {
			local String is body: emitPrimaryBody(mod: mod, isShard: true);
			return "; Spec LLVM IR (shard)\n{{preText}}\n{{extDecls}}\n{{body}}";
		});
		local Array of String is out: Array(["; Spec LLVM IR (shard)\n{{preText}}\n{{extDecls}}\n"]);
		range(start: 0, end: mod:globalNames:length(), worker: local Function(Int is egi){
			local String is egn: mod:globalNames:get(index: egi);
			local IrType is egt: mod:globalTypes:get(index: egi);
			out:add(item: "@{{egn}} = external hidden global {{instEm:llvmType(ty: egt)}}\n");
		});
		times(count: mod:structs:length(), worker: local Function(Int is esi){
			local IrStruct is est: mod:structs:get(index: esi);
			local Array of String is eParts: Array();
			range(start: 0, end: est:fieldTypes:length(), worker: local Function(Int is efi){
				eParts:add(item: instEm:llvmType(ty: est:fieldTypes:get(index: efi)));
			});
			out:add(item: "%struct.{{est:name}} = type { {{eParts:join(separator: ', ')}} }\n");
			out:add(item: "@.typename.{{est:name}} = external hidden unnamed_addr constant i8\n");
			out:add(item: "@.vtable.{{est:name}} = external hidden constant i8\n");
		});
		out:add(item: "@spec_class_registry = external constant i8\n@spec_held_registry = external constant i8\n"
			. "@spec_visit_registry = external constant i8\ndeclare i32 @spec_class_registry_count()\n"
			. "declare i32 @spec_visit_registry_count()\n");
		range(start: 0, end: mod:stringLiterals:length(), worker: local Function(Int is eli){
			out:add(item: "@.str.{{eli}} = external hidden unnamed_addr constant i8\n@.str.cache.{{eli}} = external hidden global ptr\n");
		});
		out:add(item: "\n");
		return out:join(separator: '');
	}

	local Function of String is emitVisitRegistry(IrModule is mod){
		local Int is nMod: mod:visitDestroyFns:length();
		local Int is total: nMod + 2;
		local Array of String is items: Array([
			'{ ptr, ptr } { ptr @__spec_box_destroy, ptr @__spec_box_visit }',
			'{ ptr, ptr } { ptr @__spec_closure_destroy, ptr @__spec_closure_visit }'
		]);
		range(start: 0, end: nMod, worker: local Function(Int is vi){
			local String is dfn: mod:visitDestroyFns:get(index: vi);
			local String is vfn: mod:visitFns:get(index: vi);
			items:add(item: "{ ptr, ptr } { ptr @{{dfn}}, ptr @{{vfn}} }");
		});
		local String is joinedItems: items:join(separator: ', ');
		return "@spec_visit_registry = constant [{{total}} x { ptr, ptr }] [{{joinedItems}}]\ndefine i32 @spec_visit_registry_count() {\n  ret i32 {{total}}\n}\n";
	}

	local Function of String is emitFunctionDecl(IrFunction is fn){
		local String is retStr: instEm:llvmType(ty: fn:retType);
		local Array of String is paramParts: Array();
		times(count: fn:params:length(), worker: local Function(Int is pi){
			local IrParam is p: fn:params:get(index: pi);
			paramParts:add(item: "{{instEm:llvmType(ty: p:ty)}} {{p:name}}");
		});
		return "declare {{retStr}} @{{fn:name}}({{paramParts:join(separator: ', ')}})\n";
	}

	local Function is collectShardCalledFns(
		IrModule is modLocal,
		[Int] is myFnsLocal,
		[Int] is ownerShardLocal,
		[String] is fnAvailExtLocal,
		Int is myShard,
		Map of String to Boolean is calledInShard
	){
		local Function is recordCalls: local Function(IrFunction is scanFn){
			times(count: scanFn:blocks:length(), worker: local Function(Int is bi){
				local IrBlock is blk: scanFn:blocks:get(index: bi);
				times(count: blk:insts:length(), worker: local Function(Int is ii){
					match(on: blk:insts:get(index: ii), when: [
						IrInst:IrCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _av){
							calledInShard:set(key: callee, value: true);
						}
					], default: {});
				});
			});
		};
		range(start: 0, end: myFnsLocal:length(), worker: local Function(Int is k){
			recordCalls(scanFn: modLocal:functions:get(index: myFnsLocal:get(index: k)));
		});
		calledInShard:set(key: 'Arc_allocObj', value: true);
		calledInShard:set(key: 'Arc_retain', value: true);
		calledInShard:set(key: 'Arc_release', value: true);
		calledInShard:set(key: 'Pool_poolFrame', value: true);
		calledInShard:set(key: 'Pool_poolReleaseTo', value: true);
		calledInShard:set(key: 'Pool_claimPool', value: true);

		local Int is nFn: modLocal:functions:length();
		local Map of Int to Boolean is expanded: Map();
		local Boolean is progress: true;
		while({ progress }, {
			progress: false;
			local [Int] is hopFns: [];
			range(start: 0, end: nFn, worker: local Function(Int is hi){
				if({ !expanded:has(key: hi) && ownerShardLocal:get(index: hi) != myShard && fnAvailExtLocal:get(index: hi) != '' }, {
					if({ calledInShard:has(key: modLocal:functions:get(index: hi):name) }, {
						expanded:set(key: hi, value: true);
						hopFns:push(item: hi);
					});
				});
			});
			if({ hopFns:length() > 0 }, {
				progress: true;
				range(start: 0, end: hopFns:length(), worker: local Function(Int is hj){
					recordCalls(scanFn: modLocal:functions:get(index: hopFns:get(index: hj)));
				});
			});
		});
	}

	local Function of Task of String is spawnShardWorker(
		ThreadScope is scope,
		Int is myShard,
		String is myHdr,
		Boolean is dbgFlag,
		[Int] is myBucket,
		ReadOnly of IrModule is roMod,
		ReadOnly of [Int] is roOwnerShard,
		ReadOnly of [String] is roFnDecls,
		ReadOnly of [String] is roFnAvailExt
	){
		local ReadOnly of [Int] is roMyFns: ReadOnly(value: myBucket);
		return scope:spawn(task: local Function of String(){
			local LlvmEmitter is wEm: LlvmEmitter();
			wEm:debugMode: dbgFlag;
			wEm:instEm:debugMode: dbgFlag;
			if({ dbgFlag }, { wEm:instEm:initDebugState(); });
			local Array of String is out: Array([myHdr]);
			local [Int] is ownerShardLocal: roOwnerShard:get();
			local [String] is fnDeclsLocal: roFnDecls:get();
			local [String] is fnAvailExtLocal: roFnAvailExt:get();
			local [Int] is myFnsLocal: roMyFns:get();
			local IrModule is modLocal: roMod:get();
			local Int is nFn: modLocal:functions:length();
			local Map of String to Boolean is calledInShard: Map();
			if({ !dbgFlag }, {
				wEm:collectShardCalledFns(
					modLocal: modLocal, myFnsLocal: myFnsLocal, ownerShardLocal: ownerShardLocal,
					fnAvailExtLocal: fnAvailExtLocal, myShard: myShard, calledInShard: calledInShard
				);
			});
			range(start: 0, end: nFn, worker: local Function(Int is di){
				if({ ownerShardLocal:get(index: di) != myShard }, {
					local String is aeBody: fnAvailExtLocal:get(index: di);
					if({ !dbgFlag && aeBody != '' && calledInShard:has(key: modLocal:functions:get(index: di):name) }, {
						out:add(item: aeBody);
					}, {
						out:add(item: fnDeclsLocal:get(index: di));
					});
				});
			});
			out:add(item: "\n");
			range(start: 0, end: myFnsLocal:length(), worker: local Function(Int is k){
				out:add(item: "{{wEm:instEm:emitFunction(fn: modLocal:functions:get(index: myFnsLocal:get(index: k)))}}\n");
			});
			if({ dbgFlag }, { out:add(item: wEm:instEm:emitDebugMetadata()); });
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
		times(count: nFn, worker: local Function(Int is i){ sortedIdx:push(item: i); });
		range(start: 1, end: nFn, worker: local Function(Int is si){
			local Int is keyIdx: sortedIdx:get(index: si);
			local Int is keyW: weights:get(index: keyIdx);
			local Int is sj: si - 1;
			while({ sj >= 0 && weights:get(index: sortedIdx:get(index: sj)) < keyW }, {
				sortedIdx:set(index: sj + 1, item: sortedIdx:get(index: sj));
				sj: sj - 1;
			});
			sortedIdx:set(index: sj + 1, item: keyIdx);
		});
		local [Int] is bucketWeights: [];
		repeat(count: nShards, worker: {
			local [Int] is emptyBucket: [];
			buckets:push(item: emptyBucket);
			bucketWeights:push(item: 0);
		});
		repeat(count: nFn, worker: { ownerShard:push(item: 0); });
		times(count: nFn, worker: local Function(Int is pi){
			local Int is fi: sortedIdx:get(index: pi);
			local Int is fw: weights:get(index: fi);
			local Int is bestB: 0;
			local Int is bestL: bucketWeights:get(index: 0);
			range(start: 1, end: nShards, worker: local Function(Int is bi){
				local Int is curL: bucketWeights:get(index: bi);
				if({ curL < bestL }, { bestL: curL; bestB: bi; });
			});
			buckets:get(index: bestB):push(item: fi);
			bucketWeights:set(index: bestB, item: bestL + fw);
			ownerShard:set(index: fi, item: bestB);
		});
	}

	## Emits [mod] split across [shards] independent LLVM IR translation units
	## for parallel clang -c compilation.
	Function of [String] is emitShardsScoped(IrModule is mod, ThreadScope is scope, Int is shards: 1){
		local Int is nFn: mod:functions:length();
		if({ shards <= 1 || nFn <= 1 }, { return [emitModule(mod: mod)]; });
		local Int is nShards: if({ shards < nFn }, { shards }, { nFn });
		local Boolean is dbgFlag: debugMode;
		instEm:debugMode: dbgFlag;
		local [Int] is weights: [];
		local [String] is fnDecls: [];
		local [String] is fnAvailExt: [];
		times(count: nFn, worker: local Function(Int is i){
			local IrFunction is f0: mod:functions:get(index: i);
			local Int is w0: 1;
			range(start: 0, end: f0:blocks:length(), worker: local Function(Int is bi0){
				w0: w0 + f0:blocks:get(index: bi0):insts:length();
			});
			weights:push(item: w0);
			fnDecls:push(item: emitFunctionDecl(fn: f0));
			if({ !dbgFlag && !f0:isExternal && f0:name != 'main' && (f0:alwaysInline || w0 <= 40) }, {
				fnAvailExt:push(item: instEm:emitFunction(fn: f0, availableExternally: true));
			}, {
				fnAvailExt:push(item: '');
			});
		});

		local [[Int]] is buckets: [];
		local [Int] is ownerShard: [];
		partitionFunctionsLpt(weights: weights, nShards: nShards, buckets: buckets, ownerShard: ownerShard);

		local String is primaryHdr: emitShardHeader(mod: mod, isPrimary: true);
		local String is secondaryHdr: emitShardHeader(mod: mod, isPrimary: false);
		local ReadOnly of IrModule is roMod: ReadOnly(value: mod);
		local ReadOnly of [Int] is roOwnerShard: ReadOnly(value: ownerShard);
		local ReadOnly of [String] is roFnDecls: ReadOnly(value: fnDecls);
		local ReadOnly of [String] is roFnAvailExt: ReadOnly(value: fnAvailExt);

		local [Task of String] is shardTasks: [];
		local Int is s: 0;
		while({ s < nShards }, {
			local String is myHdr: if({ s == 0 }, { primaryHdr }, { secondaryHdr });
			shardTasks:push(item: spawnShardWorker(
				scope: scope, myShard: s, myHdr: myHdr, dbgFlag: dbgFlag, myBucket: buckets:get(index: s),
				roMod: roMod, roOwnerShard: roOwnerShard, roFnDecls: roFnDecls, roFnAvailExt: roFnAvailExt
			));
			s++;
		});
		local [String] is results: [];
		range(start: 0, end: shardTasks:length(), worker: local Function(Int is ri){
			results:push(item: shardTasks:get(index: ri):await());
		});
		return results;
	}

	Function of String is emitModule(IrModule is mod){
		instEm:debugMode: debugMode;
		local Array of String is out: Array([emitModuleHeader(mod: mod)]);
		if({ debugMode }, { instEm:initDebugState(); });
		range(start: 0, end: mod:functions:length(), worker: local Function(Int is fi){
			out:add(item: "{{instEm:emitFunction(fn: mod:functions:get(index: fi))}}\n");
		});
		if({ debugMode }, { out:add(item: instEm:emitDebugMetadata()); });
		return out:join(separator: '');
	}

	local Function of Task of String is spawnModuleChunkWorker(
		ThreadScope is scope,
		ReadOnly of IrModule is roMod,
		Int is sIdx,
		Int is eIdx
	){
		return scope:spawn(task: local Function of String(){
			local LlvmInstEmitter is wInst: LlvmInstEmitter();
			local IrModule is modLocal: roMod:get();
			local Array of String is chunk: Array();
			range(start: sIdx, end: eIdx, worker: local Function(Int is k){
				chunk:add(item: "{{wInst:emitFunction(fn: modLocal:functions:get(index: k))}}\n");
			});
			return chunk:join(separator: '');
		});
	}

	## Emits an [IrModule] to LLVM IR text, parallelizing per-function emission
	## across [threads] tasks inside [scope] when debug metadata is disabled.
	Function of String is emitModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		if({ debugMode || threads <= 1 || mod:functions:length() <= 1 }, {
			return emitModule(mod: mod);
		});
		local Int is nFn: mod:functions:length();
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local ReadOnly of IrModule is roMod: ReadOnly(value: mod);
		local [Task of String] is workerTasks: [];
		local Int is curStart: 0;
		local Int is w: 0;
		while({ w < nWorkers }, {
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			workerTasks:push(item: spawnModuleChunkWorker(scope: scope, roMod: roMod, sIdx: sIdx, eIdx: eIdx));
			w++;
		});
		local Array of String is out: Array([emitModuleHeader(mod: mod)]);
		times(count: workerTasks:length(), worker: local Function(Int is wi){
			out:add(item: workerTasks:get(index: wi):await());
		});
		return out:join(separator: '');
	}
}
