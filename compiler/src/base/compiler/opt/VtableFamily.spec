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
		['base', 'struct', [Array, Map]]
	];

	Map of Array of String is slotTargets: Map();
	Array of String is emptyTargets: Array();

	replace Function is init(IrModule is mod){
		local Int is n: mod:structs:length();
		local Int is bi: 0;
		while { bi < n } {
			local IrStruct is baseSt: mod:structs:get(index: bi);
			if { baseSt:vtableFns:length() > 0 } then {
				local [IrStruct] is subtypes: [];
				local Int is si: 0;
				while { si < n } {
					local IrStruct is subSt: mod:structs:get(index: si);
					if { isSubtype(subSt: subSt, baseSt: baseSt) } then {
						subtypes:push(item: subSt);
					}
					si++;
				}
				local Int is slotIdx: 0;
				while { slotIdx < baseSt:vtableFns:length() } {
					local Array of String is targets: collectSlotTargets(baseSt: baseSt, subtypes: subtypes, slotIdx: slotIdx);
					if { targets:length() > 0 } then {
						slotTargets:set(key: "{{baseSt:name}}#{{slotIdx}}", value: targets);
					}
					slotIdx++;
				}
			}
			bi++;
		}
	}

	local Function of Array of String is collectSlotTargets(IrStruct is baseSt, [IrStruct] is subtypes, Int is slotIdx){
		local Array of String is targets: Array();
		local Map of Boolean is seen: Map();
		local String is mname: if({ slotIdx < baseSt:vtableMethodNames:length() }, {
			baseSt:vtableMethodNames:get(index: slotIdx)
		}, { '' });
		times subtypes:length() { (Int is ti)
			local IrStruct is subSt: subtypes:get(index: ti);
			if { slotIdx < subSt:vtableFns:length() } then {
				addTarget(fnName: subSt:vtableFns:get(index: slotIdx), seen: seen, out: targets);
			}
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

	local Function of Boolean is isSubtype(IrStruct is subSt, IrStruct is baseSt){
		if { subSt:name == baseSt:name } then { return true; }
		local String is bFull: baseSt:fullName;
		local Int is i: 0;
		while { i < subSt:baseNames:length() } {
			local String is bn: subSt:baseNames:get(index: i);
			if { bn == baseSt:name || (bFull != '' && bn == bFull) } then {
				return true;
			}
			i++;
		}
		return false;
	}

	## Returns all possible target functions for [slotKey] ("StructName#slotIdx"),
	## or an empty array when unknown.
	Function of Array of String is targetsFor(String is slotKey){
		return slotTargets:get(key: slotKey, default: emptyTargets);
	}

	## Maps each vtable-loaded function pointer register in [fn] to its slot key
	## ("StructName#slotIdx"). Non-vtable IndirectCalls (e.g. closures) are omitted.
	Function of Map of String is resolveVtableCalls(IrFunction is fn){
		local Map of String is vtPtrStruct: Map();
		local Map of String is vtBaseStruct: Map();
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
