#! Package base:compiler:opt
#! Closed-world vtable-family analysis shared by IR optimizer passes.
##
## Maps each (baseStructName, vtableSlotIndex) pair in an [IrModule] to the
## complete set of concrete implementation functions across all subtypes in
## the module, and resolves vtable-loaded function pointers inside an
## [IrFunction] back to their (baseStructName, vtableSlotIndex) slot key.

Class is VtableFamily{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Process()]
	];

	Map of Array of String is slotTargets: Map();
	Array of String is emptyTargets: Array();
	Map of String is emptyFnCalls: Map();
	Map of Map of String is precomputedFnCalls: Map();
	Boolean is fnCallsPrecomputed: false;

	replace Function is init(IrModule is mod){
		local Int is n: mod:structs:length();
		local Map of Array of IrStruct is subtypesByKey: Map();
		times n { (Int is si)
			local IrStruct is subSt: mod:structs:get(index: si);
			registerSubtype(map: subtypesByKey, key: subSt:name, subSt: subSt);
			times subSt:baseNames:length() { (Int is i)
				local String is bn: subSt:baseNames:get(index: i);
				if { bn != '' && bn != subSt:name } then {
					registerSubtype(map: subtypesByKey, key: bn, subSt: subSt);
				}
			}
		}
		times n { (Int is bi)
			local IrStruct is baseSt: mod:structs:get(index: bi);
			if { baseSt:vtableFns:length() > 0 } then {
				local [IrStruct] is subtypes: collectSubtypes(map: subtypesByKey, baseSt: baseSt);
				times baseSt:vtableFns:length() { (Int is slotIdx)
					local Array of String is targets: collectSlotTargets(baseSt: baseSt, subtypes: subtypes, slotIdx: slotIdx);
					if { targets:length() > 0 } then {
						Process:arrayFreeze(a: targets);
						slotTargets:set(key: "{{baseSt:name}}#{{slotIdx}}", value: targets);
					}
				}
			}
		}
		Process:mapFreeze(m: slotTargets);
		Process:mapFreeze(m: emptyFnCalls);
		Process:arrayFreeze(a: emptyTargets);
	}

	local Function is registerSubtype(Map of Array of IrStruct is map, String is key, IrStruct is subSt){
		local Array of IrStruct is arr: map:get(key: key, default: Array());
		arr:add(item: subSt);
		map:set(key: key, value: arr);
	}

	local Function is enqueueSubtypes(
		Map of Array of IrStruct is map, String is key, Map of Boolean is seen, [IrStruct] is queue
	){
		if { key == '' || !map:has(key: key) } then { return; }
		local Array of IrStruct is kids: map:get(key: key, default: Array());
		times kids:length() { (Int is i)
			local IrStruct is s: kids:get(index: i);
			if { !seen:has(key: s:name) } then {
				seen:set(key: s:name, value: true);
				queue:push(item: s);
			}
		}
	}

	local Function of [IrStruct] is collectSubtypes(Map of Array of IrStruct is map, IrStruct is baseSt){
		local [IrStruct] is queue: [baseSt];
		local Map of Boolean is seen: Map();
		seen:set(key: baseSt:name, value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local IrStruct is cur: queue:get(index: qi);
			qi++;
			enqueueSubtypes(map: map, key: cur:name, seen: seen, queue: queue);
			if { cur:fullName != '' && cur:fullName != cur:name } then {
				enqueueSubtypes(map: map, key: cur:fullName, seen: seen, queue: queue);
			}
			if { cur:qualifiedName != '' && cur:qualifiedName != cur:name && cur:qualifiedName != cur:fullName } then {
				enqueueSubtypes(map: map, key: cur:qualifiedName, seen: seen, queue: queue);
			}
		}
		return queue;
	}

	## Precomputes vtable-call resolution maps for every function in [mod] containing
	## an `IndirectCall` and freezes the table for lock-free concurrent worker reads.
	Function is precomputeFnCalls(IrModule is mod){
		if { fnCallsPrecomputed } then { return; }
		precomputedFnCalls: Map();
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && hasIndirectCall(fn: fn) } then {
				local Map of String is resolved: computeVtableCalls(fn: fn);
				if { resolved:length() > 0 } then {
					Process:mapFreeze(m: resolved);
					precomputedFnCalls:set(key: fn:name, value: resolved);
				}
			}
		}
		Process:mapFreeze(m: precomputedFnCalls);
		fnCallsPrecomputed: true;
	}

	local Function of Boolean is hasIndirectCall(IrFunction is fn){
		local Boolean is found: false;
		local Int is bi: 0;
		while { !found && bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { !found && ii < blk:insts:length() } {
				match blk:insts:get(index: ii) when [
					IrInst:IndirectCall: local Function(String is _d, Boolean is _hd, IrType is _rt, String is _fp, [IrType] is _at, [String] is _a){
						found: true;
					},
					else: {}
				]
				ii++;
			}
			bi++;
		}
		return found;
	}

	local Function of Array of String is collectSlotTargets(IrStruct is baseSt, [IrStruct] is subtypes, Int is slotIdx){
		local Array of String is targets: Array();
		local Map of Boolean is seen: Map();
		local String is mname: if({ slotIdx < baseSt:vtableMethodNames:length() }, {
			baseSt:vtableMethodNames:get(index: slotIdx)
		}, { '' });
		times subtypes:length() { (Int is ti)
			local IrStruct is subSt: subtypes:get(index: ti);
			addTarget(fnName: subSt:resolveVtableFn(recvStruct: baseSt:name, slot: slotIdx), seen: seen, out: targets);
			if { mname != '' } then {
				local Int is ms: subSt:vtableSlot(mname: mname);
				if { ms >= 0 && ms < subSt:vtableFns:length() } then {
					addTarget(fnName: subSt:vtableFns:get(index: ms), seen: seen, out: targets);
				}
			}
		}
		return targets;
	}

	local Function is addTarget(String is fnName, Map of Boolean is seen, Array of String is out){
		if { fnName != '' && fnName != 'null' && !seen:has(key: fnName) } then {
			seen:set(key: fnName, value: true);
			out:add(item: fnName);
		}
	}

	## Returns all possible target functions for [slotKey] ("StructName#slotIdx"),
	## or an empty array when unknown.
	Function of Array of String is targetsFor(String is slotKey){
		return slotTargets:get(key: slotKey, default: emptyTargets);
	}

	## Maps each vtable-loaded function pointer register in [fn] to its slot key
	## ("StructName#slotIdx"). Non-vtable IndirectCalls (e.g. closures) are omitted.
	Function of Map of String is resolveVtableCalls(IrFunction is fn){
		if { fnCallsPrecomputed } then {
			return precomputedFnCalls:get(key: fn:name, default: emptyFnCalls);
		}
		if { !hasIndirectCall(fn: fn) } then { return emptyFnCalls; }
		return computeVtableCalls(fn: fn);
	}

	local Function of Map of String is computeVtableCalls(IrFunction is fn){
		local Map of String is vtPtrStruct: Map();
		local Map of String is vtBaseStruct: Map();
		local Map of String is tagStruct: Map();
		local Map of String is fnSlotKey: Map();
		local Map of String is fnPtrKey: Map();
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				match blk:insts:get(index: ii) when [
					IrInst:FieldPtr: local Function(String is dst, String is _objPtr, String is structName, Int is fieldIndex){
						if { fieldIndex == 1 && structName != '' } then {
							vtPtrStruct:set(key: dst, value: structName);
						}
					},
					IrInst:Load: local Function(String is dst, String is slot, IrType is _ty){
						if { vtPtrStruct:has(key: slot) } then {
							vtBaseStruct:set(key: dst, value: vtPtrStruct:get(key: slot, default: ''));
						} else {
							if { fnSlotKey:has(key: slot) } then {
								fnPtrKey:set(key: dst, value: fnSlotKey:get(key: slot, default: ''));
							}
						}
					},
					IrInst:GlobalAddr: local Function(String is dst, String is globalName){
						if { globalName:startsWith(prefix: '.typename.') } then {
							tagStruct:set(key: dst, value: globalName:substring(start: 10, end: globalName:length()));
						}
					},
					IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is _rt, String is callee, [IrType] is _at, [String] is args){
						if { hasDst && callee == '__spec_vtable_for' && args:length() >= 2
							&& vtBaseStruct:has(key: args:get(index: 0)) && tagStruct:has(key: args:get(index: 1)) } then {
							vtBaseStruct:set(key: dst, value: tagStruct:get(key: args:get(index: 1), default: ''));
						}
					},
					IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
						if { vtBaseStruct:has(key: basePtr) } then {
							local String is sname: vtBaseStruct:get(key: basePtr, default: '');
							fnSlotKey:set(key: dst, value: "{{sname}}#{{index}}");
						}
					},
					else: { }
				]
				ii++;
			}
			bi++;
		}
		return fnPtrKey;
	}
}
