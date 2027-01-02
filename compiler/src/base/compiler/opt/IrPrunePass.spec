#! Package base:compiler:opt
#! Whole-program reachability and dead vtable/itable slot pruning pass over [IrModule].
##
## Runs at the end of [OptimizerPipeline] (after devirtualization and inlining)
## on non-library, non-debug whole-program builds. Performs a BFS from the entry
## function, runtime allocator/ARC/pool roots, C-ABI callbacks, and active
## reflection registries, uses [VtableFamily] to retain only dynamically-invoked
## vtable/itable method slots, nulls dead slots, and drops unreachable functions
## before code generation.

Class of SpecOptimizer is IrPrunePass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, VtableFamily]],
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrModule, IrStruct, IrType]],
		['base', 'struct', [Array, Map]]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'ir-prune';
	}

	replace Function of Int is order(){
		return 90;
	}

	replace Function is runOnFunction(IrFunction is _fn){
		return;
	}

	local Function of String is stripAt(String is sym){
		if { sym:startsWith(prefix: '@') } then {
			return sym:substring(start: 1, end: sym:length());
		}
		return sym;
	}

	local Function is enqueueFn(
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		String is fnName
	){
		local String is bare: stripAt(sym: fnName);
		if { bare != '' && bare != 'null' && fnByName:has(key: bare) && !visited:has(key: bare) } then {
			visited:set(key: bare, value: true);
			queue:add(item: bare);
		}
	}

	local Function is enqueueStructTables(
		IrStruct is st,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is liveVtableFns
	){
		times st:vtableFns:length() { (Int is vi)
			local String is vf: st:vtableFns:get(index: vi);
			if { vf != '' && vf != 'null' } then {
				liveVtableFns:set(key: vf, value: true);
				enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: vf);
			}
		}
		times st:itableKeys:length() { (Int is ii)
			local [String] is fns: st:itableFns:get(index: ii);
			times fns:length() { (Int is fi)
				local String is fs: fns:get(index: fi);
				if { fs != '' && fs != 'null' && !fs:startsWith(prefix: '__field__:') } then {
					liveVtableFns:set(key: fs, value: true);
					enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: fs);
				}
			}
		}
	}

	local Function is enqueueClassReflection(
		IrModule is mod,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is liveVtableFns
	){
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			if { !st:isAnonymous } then {
				enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: st:constructFn);
				enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: st:destroyFn);
				enqueueStructTables(
					st: st, fnByName: fnByName, visited: visited,
					queue: queue, liveVtableFns: liveVtableFns
				);
				if { mod:emitMethodMeta } then {
					times st:metaMethodFns:length() { (Int is mi)
						enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: st:metaMethodFns:get(index: mi));
					}
				}
			}
		}
	}

	local Function is enqueueHeldReflection(
		IrModule is mod,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue
	){
		times mod:structs:length() { (Int is si)
			local IrStruct is st: mod:structs:get(index: si);
			if { !st:isAnonymous } then {
				times st:heldGetters:length() { (Int is hi)
					enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: st:heldGetters:get(index: hi));
				}
			}
		}
	}

	local Function is syncVisitEntries(
		IrModule is mod,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		Boolean is keepAll
	){
		times mod:visitFns:length() { (Int is vi)
			local String is df: stripAt(sym: mod:visitDestroyFns:get(index: vi));
			if { keepAll || visited:has(key: df) } then {
				enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: df);
				enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: mod:visitFns:get(index: vi));
			}
		}
	}

	local Function is enqueueSlotTargets(
		VtableFamily is vtFam,
		IrFunction is fn,
		Map of Boolean is seenSlots,
		Map of IrFunction is fnByName,
		Map of Boolean is visited,
		Array of String is queue,
		Map of Boolean is liveVtableFns
	){
		local Map of String is vtPtrStruct: Map();
		local Map of String is vtBaseStruct: Map();
		local Map of String is tagStruct: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:FieldPtr: local Function(String is dst, String is _objPtr, String is structName, Int is fieldIndex){
						if { fieldIndex == 1 && structName != '' } then {
							vtPtrStruct:set(key: dst, value: structName);
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is _ty){
						if { vtPtrStruct:has(key: slot) } then {
							vtBaseStruct:set(key: dst, value: vtPtrStruct:get(key: slot, default: ''));
						}
					},
					IrInst:GlobalAddr: local Function(String is dst, String is globalName){
						local String is bare: stripAt(sym: globalName);
						if { bare:startsWith(prefix: '.typename.') } then {
							tagStruct:set(key: dst, value: bare:substring(start: 10, end: bare:length()));
						}
					},
					IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is _rt, String is callee, [IrType] is _at, [String] is args){
						if { hasDst && stripAt(sym: callee) == '__spec_vtable_for' && args:length() >= 2
							&& vtBaseStruct:has(key: args:get(index: 0)) && tagStruct:has(key: args:get(index: 1)) } then {
							vtBaseStruct:set(key: dst, value: tagStruct:get(key: args:get(index: 1), default: ''));
						}
					},
					IrInst:PtrElem: local Function(String is _dst, String is basePtr, Int is index){
						if { vtBaseStruct:has(key: basePtr) } then {
							local String is sname: vtBaseStruct:get(key: basePtr, default: '');
							local String is slotKey: "{{sname}}#{{index}}";
							if { !seenSlots:has(key: slotKey) } then {
								seenSlots:set(key: slotKey, value: true);
								local Array of String is targets: vtFam:targetsFor(slotKey: slotKey);
								times targets:length() { (Int is ti)
									local String is tf: targets:get(index: ti, default: '');
									liveVtableFns:set(key: tf, value: true);
									enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: tf);
								}
							}
						}
					},
					else: {}
				]
			}
		}
	}

	local Function is pruneOneStructRefs(
		IrStruct is st,
		Map of Boolean is visited,
		Map of Boolean is liveVtableFns,
		Boolean is keepClassMeta,
		Boolean is keepHeld
	){
		if { !keepClassMeta } then {
			local Boolean is hasIt: st:itableKeys:length() > 0;
			times st:vtableFns:length() { (Int is vi)
				local String is vf: st:vtableFns:get(index: vi);
				if { !(vi == 2 && hasIt) && vf != 'null' && !liveVtableFns:has(key: vf) } then {
					st:vtableFns:set(index: vi, item: 'null');
				}
			}
			times st:itableKeys:length() { (Int is ii)
				local [String] is fns: st:itableFns:get(index: ii);
				times fns:length() { (Int is fi)
					local String is fs: fns:get(index: fi);
					if { fi != 2 && fs != 'null' && !fs:startsWith(prefix: '__field__:') && !liveVtableFns:has(key: fs) } then {
						fns:set(index: fi, item: 'null');
					}
				}
			}
			if { st:constructFn != 'null' && !visited:has(key: stripAt(sym: st:constructFn)) } then {
				st:constructFn: 'null';
			}
			times st:metaMethodFns:length() { (Int is mi)
				local String is mf: st:metaMethodFns:get(index: mi);
				if { mf != 'null' && !visited:has(key: stripAt(sym: mf)) } then {
					st:metaMethodFns:set(index: mi, item: 'null');
				}
			}
		}
		if { !keepHeld } then {
			times st:heldGetters:length() { (Int is hi)
				local String is hg: st:heldGetters:get(index: hi);
				if { hg != 'null' && !visited:has(key: stripAt(sym: hg)) } then {
					st:heldGetters:set(index: hi, item: 'null');
				}
			}
		}
	}

	local Function is pruneDeadStructRefs(
		IrModule is mod,
		Map of Boolean is visited,
		Map of Boolean is liveVtableFns,
		Boolean is keepClassMeta,
		Boolean is keepHeld
	){
		times mod:structs:length() { (Int is si)
			pruneOneStructRefs(
				st: mod:structs:get(index: si), visited: visited,
				liveVtableFns: liveVtableFns, keepClassMeta: keepClassMeta, keepHeld: keepHeld
			);
		}
	}

	replace Function is runOnModule(IrModule is mod){
		if { mod:isLibCacheBuild || mod:isOsShardOnly || mod:entryFunction == '' } then { return; }
		local Map of IrFunction is fnByName: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal } then {
				fnByName:set(key: fn:name, value: fn);
			}
		}
		local String is initEntry: "{{mod:entryFunction}}_init__body";
		if { !fnByName:has(key: 'main') && !fnByName:has(key: mod:entryFunction) && !fnByName:has(key: initEntry) } then {
			return;
		}

		local VtableFamily is vtFam: (mod: mod);
		local Map of Boolean is visited: Map();
		local Map of Boolean is seenSlots: Map();
		local Map of Boolean is liveVtableFns: Map();
		local Array of String is queue: Array();
		local Boolean is addedClassReg: false;
		local Boolean is addedHeldReg: false;
		local Boolean is addedVisitReg: false;

		local [String] is seeds: [
			'main', mod:entryFunction, initEntry,
			'Heap_allocMem', 'Heap_freeMem', 'Heap_reallocMem',
			'Arc_allocObj', 'Arc_allocObjAcyclic', 'Arc_retain', 'Arc_release',
			'Arc_destroyObj', 'Arc_recordPruneRescue',
			'Pool_poolFrame', 'Pool_poolReleaseTo', 'Pool_releaseToTransferring', 'Pool_claimPool',
			'Pool_threadCleanup', 'Pool_unclaimAddr', 'Cleanup_threadCleanup',
			'Buf_bufAppendBuf', 'Intern_internCstr'
		];
		times seeds:length() { (Int is si)
			enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: seeds:get(index: si));
		}
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && fn:isCAbi } then {
				enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: fn:name);
			}
		}

		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is curName: queue:get(index: qi, default: '');
			qi++;
			local IrFunction is fn: fnByName:get(key: curName, default: IrFunction(name: '', retType: IrType:Void));
			enqueueSlotTargets(
				vtFam: vtFam, fn: fn, seenSlots: seenSlots,
				fnByName: fnByName, visited: visited, queue: queue, liveVtableFns: liveVtableFns
			);
			times fn:blocks:length() { (Int is bi)
				local IrBlock is blk: fn:blocks:get(index: bi);
				times blk:insts:length() { (Int is ii)
					match blk:insts:get(index: ii) when [
						IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _args){
							local String is bare: stripAt(sym: callee);
							enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: bare);
							if { !addedClassReg && (bare == '__spec_mem_class_reg_addr' || bare == '__spec_mem_class_reg_count') } then {
								addedClassReg: true;
								enqueueClassReflection(
									mod: mod, fnByName: fnByName, visited: visited,
									queue: queue, liveVtableFns: liveVtableFns
								);
							} else if { !addedHeldReg && bare == '__spec_mem_held_reg_addr' } then {
								addedHeldReg: true;
								enqueueHeldReflection(mod: mod, fnByName: fnByName, visited: visited, queue: queue);
							} else if { !addedVisitReg && (bare == '__spec_mem_visit_reg_addr' || bare == '__spec_mem_visit_reg_count') } then {
								addedVisitReg: true;
								enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Arc_visitByDestroy');
								enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Arc_onVisitEdge');
								enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: 'Arc_addPossibleRoot');
							}
						},
						IrInst:GlobalAddr: local Function(String is _d, String is globalName){
							enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: globalName);
						},
						IrInst:AllocObj: local Function(String is _d, String is _structName, String is destroyFn){
							enqueueFn(fnByName: fnByName, visited: visited, queue: queue, fnName: destroyFn);
						},
						else: {}
					]
				}
			}
			if { qi == queue:length() && addedVisitReg } then {
				syncVisitEntries(
					mod: mod, fnByName: fnByName, visited: visited,
					queue: queue, keepAll: addedClassReg
				);
			}
		}

		pruneDeadStructRefs(
			mod: mod, visited: visited, liveVtableFns: liveVtableFns,
			keepClassMeta: addedClassReg, keepHeld: addedHeldReg
		);
		if { !addedVisitReg } then {
			mod:visitDestroyFns: [];
			mod:visitFns: [];
		} else if { !addedClassReg } then {
			local [String] is keptDestroy: [];
			local [String] is keptVisit: [];
			times mod:visitFns:length() { (Int is vi)
				local String is df: stripAt(sym: mod:visitDestroyFns:get(index: vi));
				if { visited:has(key: df) } then {
					keptDestroy:push(item: mod:visitDestroyFns:get(index: vi));
					keptVisit:push(item: mod:visitFns:get(index: vi));
				}
			}
			mod:visitDestroyFns: keptDestroy;
			mod:visitFns: keptVisit;
		}
		local [IrFunction] is keptFns: [];
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { fn:isExternal || visited:has(key: fn:name) } then {
				keptFns:push(item: fn);
			}
		}
		mod:functions: keptFns;
	}
}
