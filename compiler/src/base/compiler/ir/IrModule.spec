#! Package base:compiler:ir
#! Top-level IR module containing structs, string literals, and functions.

Class is IrModule{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrType, IrStruct, IrFunction]],
		['base', 'struct', Map]
	];

	[IrStruct] is structs: [];
	Map of IrStruct is structMap: Map();
	[IrFunction] is functions: [];
	[String] is stringLiterals: [];
	Map of Int is stringIds: Map();
	[String] is globalNames: [];
	[IrType] is globalTypes: [];
	[String] is globalInits: [];
	Map of Boolean is globalSeen: Map();
	[String] is visitDestroyFns: [];
	[String] is visitFns: [];
	[Int] is rttiPairStrIds: [];
	[String] is knownConcatFns: [];
	[String] is knownIntToStrFns: [];
	String is entryFunction: '';

	replace Function is init(){
	}

	Function is addVisitEntry(String is destroyFn, String is visitFn){
		visitDestroyFns:push(item: destroyFn);
		visitFns:push(item: visitFn);
	}

	Function is addRttiPair(Int is actualStrId, Int is targetStrId){
		rttiPairStrIds:push(item: actualStrId);
		rttiPairStrIds:push(item: targetStrId);
	}

	Function is addGlobal(String is name, IrType is ty, String is initVal){
		if { globalSeen:has(key: name) } then { return; }
		globalSeen:set(key: name, value: true);
		globalNames:push(item: name);
		globalTypes:push(item: ty);
		globalInits:push(item: initVal);
	}

	Function of Int is internStringLiteral(String is value){
		if { stringIds:has(key: value) } then {
			return stringIds:get(key: value, default: 0);
		}
		local Int is id: stringLiterals:length();
		stringLiterals:push(item: value);
		stringIds:set(key: value, value: id);
		return id;
	}

	Function of Boolean is hasStruct(String is name){
		return structMap:has(key: name);
	}

	Function is addStruct(IrStruct is s){
		if { structMap:has(key: s:name) } then { return; }
		structMap:set(key: s:name, value: s);
		structs:push(item: s);
	}

	Function is addFunction(IrFunction is fn){
		functions:push(item: fn);
	}

	Function of IrStruct is findStruct(String is name){
		return structMap:get(key: name, default: IrStruct(name: ''));
	}
}
