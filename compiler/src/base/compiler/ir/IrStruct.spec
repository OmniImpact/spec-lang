#! Package base:compiler:ir
#! Struct layout descriptor in an IR module.

Class is IrStruct{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', IrType],
		['base', 'struct', Map]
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
	local Map of Int is fieldIndexMap: Map();
	local Int is fieldIndexCount: 0;
	local Map of Int is vtableSlotMap: Map();
	local Int is vtableSlotCount: 0;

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
}
