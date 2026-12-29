#! Package base:compiler:ir
#! Struct layout descriptor in an IR module.

Class is IrStruct{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrType],
		['base', 'struct', Map],
		['base', 'sys', as Process()]
	];

	String is name: '';
	String is qualifiedName: '';
	String is fullName: '';
	String is sourceFileBase: '';
	[String] is fieldNames: [];
	[IrType] is fieldTypes: [];
	[Boolean] is fieldIsArc: [];
	[String] is vtableMethodNames: [];
	[String] is vtableFns: [];
	[String] is itableKeys: [];
	[[String]] is itableFns: [];
	[String] is baseNames: [];
	String is constructFn: 'null';
	String is destroyFn: 'null';
	String is visitFn: 'null';
	[String] is metaMethodNames: [];
	[String] is metaMethodFns: [];
	[Int] is metaMethodFlags: [];
	[Int] is metaMethodLines: [];
	[String] is metaFieldNames: [];
	[String] is metaFieldTypes: [];
	[Int] is metaFieldIndices: [];
	[Int] is metaFieldFlags: [];
	[String] is heldNames: [];
	[String] is heldGetters: [];
	Boolean is isAnonymous: false;
	Boolean is isInterface: false;
	String is sysAbiOs: '';
	local Map of Int is fieldIndexMap: Map();
	local Int is fieldIndexCount: 0;
	local Map of Int is vtableSlotMap: Map();
	local Int is vtableSlotCount: 0;
	local Map of Int is itableKeyMap: Map();
	local Int is itableKeyCount: 0;

	replace Function is init(){
	}

	replace Function is init(String is name){
		:name: name;
	}

	Function of Int is addField(String is name, IrType is ty){
		local Int is idx: fieldNames:length();
		fieldNames:push(item: name);
		fieldTypes:push(item: ty);
		local Boolean is isPtr: ty == IrType:Ptr;
		fieldIsArc:push(item: isPtr);
		if { !fieldIndexMap:has(key: name) } then {
			fieldIndexMap:set(key: name, value: idx);
		}
		fieldIndexCount: fieldNames:length();
		return idx;
	}

	Function of Int is addFieldArc(String is name, IrType is ty, Boolean is isArc){
		local Int is idx: fieldNames:length();
		fieldNames:push(item: name);
		fieldTypes:push(item: ty);
		fieldIsArc:push(item: isArc);
		if { !fieldIndexMap:has(key: name) } then {
			fieldIndexMap:set(key: name, value: idx);
		}
		fieldIndexCount: fieldNames:length();
		return idx;
	}

	Function of Int is fieldIndex(String is name){
		local Int is n: fieldNames:length();
		if { fieldIndexCount != n } then {
			fieldIndexMap: Map();
			times n { (Int is i)
				local String is fn: fieldNames:get(index: i);
				if { !fieldIndexMap:has(key: fn) } then {
					fieldIndexMap:set(key: fn, value: i);
				}
			}
			fieldIndexCount: n;
		}
		return fieldIndexMap:get(key: name, default: -1);
	}

	Function of Int is vtableSlot(String is mname){
		local Int is n: vtableMethodNames:length();
		if { vtableSlotCount != n } then {
			vtableSlotMap: Map();
			times n { (Int is i)
				local String is mn: vtableMethodNames:get(index: i);
				if { !vtableSlotMap:has(key: mn) } then {
					vtableSlotMap:set(key: mn, value: i);
				}
			}
			vtableSlotCount: n;
		}
		return vtableSlotMap:get(key: mname, default: -1);
	}

	Function is setVtableMethod(String is mname, String is fnName){
		local Int is idx: vtableSlot(mname: mname);
		if { idx >= 0 } then {
			if { fnName != 'null' } then {
				vtableFns:set(index: idx, item: fnName);
			}
		} else {
			local Int is newIdx: vtableMethodNames:length();
			vtableMethodNames:push(item: mname);
			vtableFns:push(item: fnName);
			vtableSlotMap:set(key: mname, value: newIdx);
			vtableSlotCount: vtableMethodNames:length();
		}
	}

	## Attaches an interface/secondary-base dispatch table [fns] keyed by [ifaceName].
	Function is addItable(String is ifaceName, [String] is fns){
		if { itableKeyCount != itableKeys:length() } then {
			itableKeyMap: Map();
			times itableKeys:length() { (Int is ii)
				itableKeyMap:set(key: itableKeys:get(index: ii), value: ii);
			}
			itableKeyCount: itableKeys:length();
		}
		if { itableKeyMap:has(key: ifaceName) } then {
			local Int is existingIdx: itableKeyMap:get(key: ifaceName, default: -1);
			if { existingIdx >= 0 && existingIdx < itableFns:length() } then {
				itableFns:set(index: existingIdx, item: fns);
				return;
			}
		}
		local Int is idx: itableKeys:length();
		itableKeys:push(item: ifaceName);
		itableFns:push(item: fns);
		itableKeyMap:set(key: ifaceName, value: idx);
		itableKeyCount: itableKeys:length();
	}

	## Populates and freezes internal lookup maps for lock-free concurrent reads.
	Function is freezeLookupMaps(){
		if { fieldIndexCount != fieldNames:length() } then {
			fieldIndexMap: Map();
			times fieldNames:length() { (Int is i)
				fieldIndexMap:set(key: fieldNames:get(index: i), value: i);
			}
			fieldIndexCount: fieldNames:length();
		}
		if { vtableSlotCount != vtableMethodNames:length() } then {
			vtableSlotMap: Map();
			times vtableMethodNames:length() { (Int is i)
				local String is mn: vtableMethodNames:get(index: i);
				if { !vtableSlotMap:has(key: mn) } then {
					vtableSlotMap:set(key: mn, value: i);
				}
			}
			vtableSlotCount: vtableMethodNames:length();
		}
		if { itableKeyCount != itableKeys:length() } then {
			itableKeyMap: Map();
			times itableKeys:length() { (Int is i)
				itableKeyMap:set(key: itableKeys:get(index: i), value: i);
			}
			itableKeyCount: itableKeys:length();
		}
		Process:mapFreeze(m: fieldIndexMap);
		Process:mapFreeze(m: vtableSlotMap);
		Process:mapFreeze(m: itableKeyMap);
	}

	## Resolves the concrete function symbol for static receiver [recvStruct] at [slot].
	Function of String is resolveVtableFn(String is recvStruct, Int is slot){
		if { slot < 0 } then { return 'null'; }
		if { slot >= 3 && recvStruct != '' && recvStruct != name && itableKeys:length() > 0 } then {
			local Int is nIt: itableKeys:length();
			if { itableKeyCount != nIt } then {
				itableKeyMap: Map();
				times nIt { (Int is ii)
					itableKeyMap:set(key: itableKeys:get(index: ii), value: ii);
				}
				itableKeyCount: nIt;
			}
			local Int is itIdx: itableKeyMap:get(key: recvStruct, default: -1);
			if { itIdx >= 0 && itIdx < itableFns:length() } then {
				local [String] is tbl: itableFns:get(index: itIdx);
				if { slot < tbl:length() } then {
					return tbl:get(index: slot);
				}
				return 'null';
			}
		}
		if { slot < vtableFns:length() } then {
			return vtableFns:get(index: slot);
		}
		return 'null';
	}
}
