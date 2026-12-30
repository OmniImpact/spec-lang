#! Package base:plugin:specllvm
#! Canonical field layouts for C-ABI runtime structs emitted by LlvmEmitter.
##
## Centralizes field order, LLVM types, constant aggregate formatting, and
## named field indices so LlvmEmitter and IrBuilder do not duplicate raw
## '{ ptr, ptr, i32 }' literals or magic GEP offsets.

Class is LlvmStructLayout{
	replace [String] is namespace: ['base', 'plugin', 'specllvm'];

	String is structName: '';
	[String] is fieldNames: [];
	[String] is fieldTypes: [];

	Function of LlvmStructLayout is addField(String is name, String is llvmType){
		fieldNames:push(item: name);
		fieldTypes:push(item: llvmType);
		return :;
	}

	Function of Int is fieldCount(){
		return fieldNames:length();
	}

	Function of Int is fieldIndex(String is name){
		local Int is found: -1;
		local Int is i: 0;
		while { found < 0 && i < fieldNames:length() } {
			if { fieldNames:get(index: i) == name } then {
				found: i;
			}
			i++;
		}
		return found;
	}

	Function of String is llvmType(){
		local String is body: '';
		range 0 fieldTypes:length() { (Int is i)
			if { i > 0 } then { body: body . ', '; }
			body: body . fieldTypes:get(index: i);
		}
		return "{ {{body}} }";
	}

	Function of String is formatConst([String] is values){
		local String is body: '';
		range 0 fieldTypes:length() { (Int is i)
			if { i > 0 } then { body: body . ', '; }
			local String is ty: fieldTypes:get(index: i);
			local String is val: if({ i < values:length() }, { values:get(index: i) }, { 'null' });
			body: "{{body}}{{ty}} {{val}}";
		}
		return "{{llvmType()}} { {{body}} }";
	}

	held Function of LlvmStructLayout is objHeader(){
		local LlvmStructLayout is s: (structName: 'ObjHeader');
		s:addField(name: 'type_name', llvmType: 'ptr');
		s:addField(name: 'vtable', llvmType: 'ptr');
		return s;
	}

	held Function of LlvmStructLayout is methodMeta(){
		local LlvmStructLayout is s: (structName: 'SpecMethodMeta');
		s:addField(name: 'name', llvmType: 'ptr');
		s:addField(name: 'fn', llvmType: 'ptr');
		s:addField(name: 'flags', llvmType: 'i32');
		s:addField(name: 'line', llvmType: 'i32');
		return s;
	}

	held Function of LlvmStructLayout is fieldMeta(){
		local LlvmStructLayout is s: (structName: 'SpecFieldMeta');
		s:addField(name: 'name', llvmType: 'ptr');
		s:addField(name: 'type_name', llvmType: 'ptr');
		s:addField(name: 'byte_offset', llvmType: 'i32');
		s:addField(name: 'flags', llvmType: 'i32');
		return s;
	}

	held Function of LlvmStructLayout is classMeta(){
		local LlvmStructLayout is s: (structName: 'SpecClassMeta');
		s:addField(name: 'name', llvmType: 'ptr');
		s:addField(name: 'source_file', llvmType: 'ptr');
		s:addField(name: 'base_names', llvmType: 'ptr');
		s:addField(name: 'base_count', llvmType: 'i32');
		s:addField(name: 'construct', llvmType: 'ptr');
		s:addField(name: 'methods', llvmType: 'ptr');
		s:addField(name: 'method_count', llvmType: 'i32');
		s:addField(name: 'fields', llvmType: 'ptr');
		s:addField(name: 'field_count', llvmType: 'i32');
		s:addField(name: 'full_name', llvmType: 'ptr');
		return s;
	}

	held Function of LlvmStructLayout is heldEntry(){
		local LlvmStructLayout is s: (structName: 'SpecHeldEntry');
		s:addField(name: 'type_name', llvmType: 'ptr');
		s:addField(name: 'names', llvmType: 'ptr');
		s:addField(name: 'count', llvmType: 'i32');
		s:addField(name: 'getters', llvmType: 'ptr');
		return s;
	}
}
