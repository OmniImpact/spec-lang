#! Package base:compiler:ast
#! A type reference in the source: a base name plus optional generic arguments.
##
## AST nodes are transparent data records: fields are public because the
## compiler passes (parser, checker, generator) read and write them
## directly; behavior lives in the passes, except where noted.

Class is Type{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Primitive, TypeKind]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'struct', Array]
	];

	## Shared empty sentinel for read-only default/fallback returns.
	held Type is EMPTY: (name: '');

	## Base type identifier (e.g. Int, String, Array).
	String is name: '';

	## Generic type arguments (e.g. String in Array of String).
	[Type] is params: [];

	## Parameter types for typed Function signatures (e.g. [Int, String] in Function(Int, String)).
	[Type] is fnParams: [];

	## True when this Function type carries an explicit parameter list (even if empty, i.e. Function()).
	Boolean is hasFnParams: false;

	## Structural qualifier kind (`NORMAL`, `READ_ONLY`, `QUEUE`, `ATOMIC`, `LOCKED`).
	TypeKind is kind: TypeKind:NORMAL;

	## Produces a parameterized generic type descriptor. Self-free
	## factory: Type is field-ful, so this call never goes through the
	## elided instance path (E2 v1); it constructs explicitly.
	##
	## @param name: Base type name.
	## @param params: Generic type arguments.
	## @return: The new [Type].
	held Function of Type is withParams(String is name, [Type] is params){
		local Type is t: (name: name);
		t:params: params;
		return t;
	}

	## Produces a deep read-only type (`<<inner>>`).
	held Function of Type is readOnly(Type is inner){
		local Type is t: (name: '<<>>');
		t:kind: TypeKind:READ_ONLY;
		t:params: [inner];
		return t;
	}

	## Produces a thread-safe queued type (`>>elem<<`).
	held Function of Type is queue(Type is elem){
		local Type is t: (name: '>><<');
		t:kind: TypeKind:QUEUE;
		t:params: [elem];
		return t;
	}

	## Produces a lock-free atomic scalar type (`|scalar|`).
	held Function of Type is atomic(Type is scalar){
		local Type is t: (name: '||');
		t:kind: TypeKind:ATOMIC;
		t:params: [scalar];
		return t;
	}

	## Produces a mutex-guarded shared mutable object type (`||inner||`).
	held Function of Type is locked(Type is inner){
		local Type is t: (name: '||||');
		t:kind: TypeKind:LOCKED;
		t:params: [inner];
		return t;
	}

	## Produces the current-scope self type (`:` in type position).
	held Function of Type is selfType(){
		local Type is t: (name: ':');
		t:kind: TypeKind:SELF;
		return t;
	}

	## True when this type represents the current scope's concrete type (`:`).
	Function of Boolean is isSelfType(){
		return kind == TypeKind:SELF || name == ':';
	}

	## Structural equality over the [Type] tree (`:kind`, `:name`, `:params`, and `:fnParams`).
	Function of Boolean is equals(Type is other){
		if { kind != other:kind || name != other:name || params:length() != other:params:length()
			|| hasFnParams != other:hasFnParams || fnParams:length() != other:fnParams:length() } then {
			return false;
		}
		local Int is i: 0;
		while { i < params:length() } {
			local Type is pA: params:get(index: i);
			local Type is pB: other:params:get(index: i);
			if { !pA:equals(other: pB) } then {
				return false;
			}
			i++;
		}
		local Int is fi: 0;
		while { fi < fnParams:length() } {
			local Type is fpA: fnParams:get(index: fi);
			local Type is fpB: other:fnParams:get(index: fi);
			if { !fpA:equals(other: fpB) } then {
				return false;
			}
			fi++;
		}
		return true;
	}

	## Deep clone of this [Type] tree.
	Function of Type is clone(){
		local [Type] is cp: [];
		times params:length() { (Int is i)
			local Type is p: params:get(index: i);
			cp:push(item: p:clone());
		}
		local Type is out: if({ cp:length() == 0 }, { Type:init(name: name) }, { Type:withParams(name: name, params: cp) });
		out:kind: kind;
		if { hasFnParams } then {
			local [Type] is cfp: [];
			times fnParams:length() { (Int is fi)
				cfp:push(item: fnParams:get(index: fi):clone());
			}
			out:fnParams: cfp;
			out:hasFnParams: true;
		}
		return out;
	}

	## True when this type carries generic arguments.
	##
	## @return: true when [params] is non-empty.
	Function of Boolean is isGeneric(){
		return kind == TypeKind:NORMAL && params:length() > 0 && name != '|';
	}

	## True when this type is a deep read-only type (`<<T>>`).
	Function of Boolean is isReadOnly(){
		return kind == TypeKind:READ_ONLY;
	}

	## True when this type is a thread-safe queue type (`>>T<<`).
	Function of Boolean is isQueue(){
		return kind == TypeKind:QUEUE;
	}

	## True when this type is a lock-free atomic scalar type (`|Scalar|`).
	Function of Boolean is isAtomic(){
		return kind == TypeKind:ATOMIC;
	}

	## True when this type is a mutex-guarded shared mutable type (`||T||`).
	Function of Boolean is isLocked(){
		return kind == TypeKind:LOCKED;
	}

	## Unwraps one or more `<<...>>` read-only qualifiers, returning the underlying [Type].
	Function of Type is unwrapReadOnly(){
		if { kind == TypeKind:READ_ONLY && params:length() >= 1 } then {
			return params:get(index: 0):unwrapReadOnly();
		}
		return :;
	}

	## True when this type is a union (`A | B`).
	Function of Boolean is isUnion(){
		return name == '|';
	}

	## True when this type descriptor is unset/empty.
	Function of Boolean is isEmpty(){
		return name == '';
	}

	## Resolves the base name against the authoritative [Primitive] enum.
	Function of Primitive is primitive(){
		return Primitive:of(name);
	}

	## True when this type is a builtin primitive (not a class).
	Function of Boolean is isPrimitive(){
		return Primitive:of(name) != Primitive:NONE;
	}

	## True when this type is an unboxed machine scalar primitive (excludes Any and Function).
	Function of Boolean is isScalarPrimitive(){
		return isPrimitive();
	}

	## True when this type is Void.
	Function of Boolean is isVoid(){
		return Primitive:of(name) == Primitive:VOID;
	}

	## True when this type is Any.
	Function of Boolean is isAny(){
		return name == 'Any';
	}

	## True when this type is a signed integer primitive (Int8/16/32/Int/Int128/ISize).
	Function of Boolean is isSignedInt(){
		local Primitive is p: Primitive:of(name);
		return p == Primitive:INT || p == Primitive:INT8 || p == Primitive:INT16 || p == Primitive:INT32 || p == Primitive:INT128 || p == Primitive:ISIZE;
	}

	## True when this type is an unsigned integer primitive (Byte/UInt8/16/32/64/128/USize/Rune).
	Function of Boolean is isUnsigned(){
		local Primitive is p: Primitive:of(name);
		return p == Primitive:BYTE || p == Primitive:UINT8 || p == Primitive:UINT16 || p == Primitive:UINT32
			|| p == Primitive:UINT64 || p == Primitive:UINT128 || p == Primitive:USIZE || p == Primitive:RUNE;
	}

	## True when this type is a floating-point primitive (Float32/Float).
	Function of Boolean is isFloat(){
		local Primitive is p: Primitive:of(name);
		return p == Primitive:FLOAT || p == Primitive:FLOAT32;
	}

	## True when this type is any integer primitive (signed or unsigned).
	Function of Boolean is isIntLike(){
		return isSignedInt() || isUnsigned();
	}

	## True when this type is any numeric primitive (integer or floating-point).
	Function of Boolean is isNumeric(){
		return isIntLike() || isFloat();
	}

	## True when this type is RawPtr.
	Function of Boolean is isRawPtr(){
		return Primitive:of(name) == Primitive:RAWPTR;
	}

	## True when this type is Array (bare or parameterized).
	Function of Boolean is isArray(){
		return name == 'Array';
	}

	## True when this type is List (bare or parameterized).
	Function of Boolean is isList(){
		return name == 'List';
	}

	## True when this type is Map (bare or parameterized).
	Function of Boolean is isMap(){
		return name == 'Map';
	}

	## True when this type is Function (bare or with return type).
	Function of Boolean is isFunction(){
		return name == 'Function';
	}

	## True when this type is a builtin container (Array, List, or Map).
	Function of Boolean is isContainer(){
		return name == 'Array' || name == 'List' || name == 'Map';
	}

	## Returns the single element type of a 1-arg generic, or an empty [Type].
	Function of Type is elemType(){
		if { params:length() >= 1 } then {
			return params:get(index: 0);
		}
		return Type:EMPTY;
	}

	## Returns the key type of a parameterized Map, or an empty [Type].
	Function of Type is mapKeyType(){
		if { name == 'Map' && params:length() >= 1 } then {
			return params:get(index: 0);
		}
		return Type:EMPTY;
	}

	## Returns the value type of a parameterized Map, or an empty [Type].
	Function of Type is mapValType(){
		if { name == 'Map' && params:length() >= 2 } then {
			return params:get(index: 1);
		}
		return Type:EMPTY;
	}

	## Returns the return type of a Function type, or an empty [Type].
	Function of Type is functionReturn(){
		if { name == 'Function' && params:length() >= 1 } then {
			return params:get(index: 0);
		}
		return Type:EMPTY;
	}

	## Formats the type into canonical Spec syntax
	## (e.g. Array of String, Map[String, Int]). The joining keyword
	## resolves from the Keyword enum so formatting cannot drift from the
	## lexer's keyword set.
	##
	## @return: Canonical type string.
	replace Function of String is toString(){
		if { kind == TypeKind:READ_ONLY && params:length() >= 1 } then {
			return "<<{{params:get(index: 0):toString()}}>>";
		}
		if { kind == TypeKind:QUEUE && params:length() >= 1 } then {
			return ">>{{params:get(index: 0):toString()}}<<";
		}
		if { kind == TypeKind:ATOMIC && params:length() >= 1 } then {
			return "|{{params:get(index: 0):toString()}}|";
		}
		if { kind == TypeKind:LOCKED && params:length() >= 1 } then {
			return "||{{params:get(index: 0):toString()}}||";
		}
		local String is fnSuffix: '';
		if { hasFnParams } then {
			local Array of String is fparts: Array();
			times fnParams:length() { (Int is fi)
				fparts:add(item: fnParams:get(index: fi):toString());
			}
			fnSuffix: "({{fparts:join(separator: ', ')}})";
		}
		if { params:length() == 0 } then {
			return name . fnSuffix;
		}
		if { params:length() == 1 } then {
			local Type is p0: params:get(index: 0);
			return "{{name}} {{Keyword:OF:value()}} {{p0:toString()}}{{fnSuffix}}";
		}
		local Array of String is formatted: Array();
		local Int is pi: 0;
		while { pi < params:length() } {
			formatted:add(item: params:get(index: pi):toString());
			pi++;
		}
		return "{{name}}[{{formatted:join(separator: ', ')}}]{{fnSuffix}}";
	}
}
