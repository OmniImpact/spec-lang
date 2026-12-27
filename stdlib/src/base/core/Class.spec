#! Package base:core
#! The declaration root: composes the [Stringable] contract (which
#! brings the Loadable machinery with it) and provides the default
#! rendering.

## Root of class DECLARATIONS. Reading this class answers "what does a
## class add to what it inherits": the default rendering
## (`TypeName@hash`). The machinery (`using`, `namespace`, `init`) is
## inherited through Stringable -> Loadable; the loader consumes each
## by name, and the constructor is synthesized when a class declares
## none.

Object of Loadable is Class{
	replace [String] is namespace: ['base', 'core'];

	replace [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'struct', [List, Map, Table]],
		['base', 'sys', as Introspection()],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	local Function of Boolean is isScalarFieldType(String is t){
		return t == 'Int' || t == 'Int8' || t == 'Int16' || t == 'Int32' || t == 'Int128'
			|| t == 'UInt8' || t == 'UInt16' || t == 'UInt32' || t == 'UInt64' || t == 'UInt128'
			|| t == 'ISize' || t == 'USize' || t == 'Float' || t == 'Float32'
			|| t == 'Boolean' || t == 'Byte' || t == 'Rune' || t == 'RawPtr';
	}

	## Default initializer: assigns every named argument whose name and type
	## match an instance field on this object; raises [SpecError] on unknown
	## field names or incompatible runtime value types.
	## Subclasses override with `replace Function is init(){}` to block it.
	replace Function is init(Map of Any is *args){
		args:keys():each(action: local Function(String is name){
			local Any is val: args:getChecked(key: name);
			if { !Introspection:hasField(obj: :, name: name) } then {
				raiseError(error: SpecError(
					kind: 'InvalidInitArg',
					description: "Unknown field '{{name}}' in constructor call for '{{Introspection:typeIdentity(obj: :)}}'."
				));
				return;
			}
			local String is expected: Introspection:fieldType(obj: :, name: name);
			if { expected == 'Function' || expected == 'Any' } then {
				Introspection:setField(obj: :, name: name, value: val);
			} else {
				local String is actual: val:typeName();
				local Boolean is ok: actual == expected
					|| (actual == '' && :isScalarFieldType(t: expected))
					|| (actual != '' && Introspection:extendsClass(className: actual, baseName: expected));
				if { ok } then {
					Introspection:setField(obj: :, name: name, value: val);
				} else {
					raiseError(error: SpecError(
						kind: 'InvalidInitArg',
						description: "Cannot assign value of type '{{actual}}' to field '{{name}}' of type '{{expected}}' on '{{Introspection:typeIdentity(obj: :)}}'."
					));
				}
			}
		});
	}
	## Default rendering: the declaring type name and the object's
	## identity hash (`TypeName@hash`). Implements the [Stringable]
	## contract; classes override with `replace` to customize.
	##
	## @return: Textual representation.
	replace Function of String is toString(){
		return "{{Introspection:typeIdentity(obj: :)}}@{{Introspection:objectHash(obj: :)}}";
	}

	## Root fallback error handler: returns `false` so unhandled errors keep
	## bubbling up the stack until an enclosing handler returns `true` or the
	## error reaches the top of the stack and terminates the process.
	## Subclasses opt into intercepting bubbling errors with `replace`.
	Function of Boolean is SpecErrorHandler(SpecError is error){
		return false;
	}

	## Raises [error] on the current thread, unwinding the call stack cleanly
	## to the nearest enclosing [SpecErrorHandler] (or [Class:SpecErrorHandler]).
	Function is raiseError(SpecError is error){
		return;
	}
}
