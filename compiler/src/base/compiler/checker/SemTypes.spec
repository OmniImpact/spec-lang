#! Package base:compiler:checker
#! Zero-allocation singleton cache and factory helpers for [SemType].
##
## Lives in base:compiler:checker (outside the AST arena) so the held
## singletons for primitives, Str, Empty, and bare containers remain immortal
## across compilation phases without ARC churn on every expression check.

Class is SemTypes{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Primitive, SemType, Type, TypeKind]],
		['base', 'struct', Array]
	];

	held SemType is EMPTY: SemType:Empty;
	held SemType is VOID: SemType:Prim(kind: Primitive:VOID);
	held SemType is ANY: SemType:Named(path: ['Any'], params: []);
	held SemType is INT: SemType:Prim(kind: Primitive:INT);
	held SemType is INT8: SemType:Prim(kind: Primitive:INT8);
	held SemType is INT16: SemType:Prim(kind: Primitive:INT16);
	held SemType is INT32: SemType:Prim(kind: Primitive:INT32);
	held SemType is INT128: SemType:Prim(kind: Primitive:INT128);
	held SemType is ISIZE: SemType:Prim(kind: Primitive:ISIZE);
	held SemType is FLOAT: SemType:Prim(kind: Primitive:FLOAT);
	held SemType is FLOAT32: SemType:Prim(kind: Primitive:FLOAT32);
	held SemType is BOOLEAN: SemType:Prim(kind: Primitive:BOOLEAN);
	held SemType is STRING: SemType:Named(path: ['String'], params: []);
	held SemType is STR: SemType:StrView;
	held SemType is BYTE: SemType:Prim(kind: Primitive:BYTE);
	held SemType is UINT8: SemType:Prim(kind: Primitive:UINT8);
	held SemType is UINT16: SemType:Prim(kind: Primitive:UINT16);
	held SemType is UINT32: SemType:Prim(kind: Primitive:UINT32);
	held SemType is UINT64: SemType:Prim(kind: Primitive:UINT64);
	held SemType is UINT128: SemType:Prim(kind: Primitive:UINT128);
	held SemType is USIZE: SemType:Prim(kind: Primitive:USIZE);
	held SemType is RUNE: SemType:Prim(kind: Primitive:RUNE);
	held SemType is RAWPTR: SemType:Prim(kind: Primitive:RAWPTR);
	held SemType is BARE_ARRAY: SemType:ArrayOf(elem: SemType:Empty);
	held SemType is BARE_LIST: SemType:ListOf(elem: SemType:Empty);
	held SemType is BARE_MAP: SemType:MapOf(key: SemType:Empty, val: SemType:Empty);
	held SemType is BARE_TABLE: SemType:Named(path: ['Table'], params: []);
	held SemType is BARE_FN: SemType:FnOf(ret: SemType:Empty, fnParams: [], hasFnParams: false);

	## Returns the cached singleton [SemType] for [kind].
	Function of SemType is prim(Primitive is kind){
		return match(on: kind, when: [
			Primitive:NONE: { SemTypes:EMPTY },
			Primitive:INT: { SemTypes:INT },
			Primitive:INT8: { SemTypes:INT8 },
			Primitive:INT16: { SemTypes:INT16 },
			Primitive:INT32: { SemTypes:INT32 },
			Primitive:INT128: { SemTypes:INT128 },
			Primitive:ISIZE: { SemTypes:ISIZE },
			Primitive:FLOAT: { SemTypes:FLOAT },
			Primitive:FLOAT32: { SemTypes:FLOAT32 },
			Primitive:BOOLEAN: { SemTypes:BOOLEAN },
			Primitive:BYTE: { SemTypes:BYTE },
			Primitive:UINT8: { SemTypes:UINT8 },
			Primitive:UINT16: { SemTypes:UINT16 },
			Primitive:UINT32: { SemTypes:UINT32 },
			Primitive:UINT64: { SemTypes:UINT64 },
			Primitive:UINT128: { SemTypes:UINT128 },
			Primitive:USIZE: { SemTypes:USIZE },
			Primitive:RUNE: { SemTypes:RUNE },
			Primitive:RAWPTR: { SemTypes:RAWPTR },
			Primitive:VOID: { SemTypes:VOID }
		]);
	}

	## Constructs a [SemType:Array], reusing [BARE_ARRAY] when [elem] is empty.
	Function of SemType is arrayOf(SemType is elem){
		if { elem:isEmpty() } then { return SemTypes:BARE_ARRAY; }
		return SemType:ArrayOf(elem: elem);
	}

	## Constructs a [SemType:List], reusing [BARE_LIST] when [elem] is empty.
	Function of SemType is listOf(SemType is elem){
		if { elem:isEmpty() } then { return SemTypes:BARE_LIST; }
		return SemType:ListOf(elem: elem);
	}

	## Constructs a [SemType:Map], reusing [BARE_MAP] when [key] or [val] is empty.
	Function of SemType is mapOf(SemType is key, SemType is val){
		if { key:isEmpty() || val:isEmpty() } then { return SemTypes:BARE_MAP; }
		return SemType:MapOf(key: key, val: val);
	}

	## Constructs a [SemType:Table], reusing [BARE_TABLE] when [key] or [val] is empty.
	Function of SemType is tableOf(SemType is key, SemType is val){
		if { key:isEmpty() || val:isEmpty() } then { return SemTypes:BARE_TABLE; }
		return SemType:Named(path: ['Table'], params: [key, val]);
	}

	## Constructs a [SemType:Fn], reusing [BARE_FN] when [ret] is empty or Void.
	Function of SemType is fnOf(SemType is ret){
		if { ret:isEmpty() || ret:isVoid() } then { return SemTypes:BARE_FN; }
		return SemType:FnOf(ret: ret, fnParams: [], hasFnParams: false);
	}

	## Constructs a typed [SemType:FnOf] with explicit parameter types.
	Function of SemType is fnSig(SemType is ret, [SemType] is fnParams){
		local SemType is cleanRet: if({ ret:isVoid() }, { SemTypes:EMPTY }, { ret });
		return SemType:FnOf(ret: cleanRet, fnParams: fnParams, hasFnParams: true);
	}

	## Constructs a deep read-only [SemType:ReadOnlyOf] (idempotent).
	Function of SemType is readOnlyOf(SemType is inner){
		if { inner:isEmpty() } then { return SemTypes:EMPTY; }
		if { inner:isReadOnly() } then { return inner; }
		return SemType:ReadOnlyOf(inner: inner);
	}

	## Constructs a thread-safe queued [SemType:QueueOf] (implicitly read-only payload).
	Function of SemType is queueOf(SemType is elem){
		if { elem:isEmpty() } then { return SemTypes:EMPTY; }
		return SemType:QueueOf(elem: elem:unwrapReadOnly());
	}

	## Constructs a lock-free atomic scalar [SemType:AtomicOf].
	Function of SemType is atomicOf(SemType is scalar){
		if { scalar:isEmpty() } then { return SemTypes:EMPTY; }
		return SemType:AtomicOf(scalar: scalar);
	}

	## Constructs a mutex-guarded shared mutable object [SemType:LockedOf].
	Function of SemType is lockedOf(SemType is inner){
		if { inner:isEmpty() } then { return SemTypes:EMPTY; }
		return SemType:LockedOf(inner: inner);
	}

	## Constructs a canonical [SemType:UnionOf]: flattens nested unions, deduplicates
	## by key, sorts canonically by key, and collapses a 1-member union to its member.
	Function of SemType is unionOf([SemType] is members){
		local [SemType] is flat: [];
		local [String] is keys: [];
		times members:length() { (Int is i)
			local SemType is m: members:get(index: i);
			if { !m:isEmpty() } then {
				local [SemType] is sub: if({ m:isUnion() }, { m:unionMembers() }, { [m] });
				times sub:length() { (Int is si)
					local SemType is sm: sub:get(index: si);
					local String is sk: sm:toKey();
					local Boolean is seen: false;
					local Int is ki: 0;
					while { !seen && ki < keys:length() } {
						if { keys:get(index: ki) == sk } then { seen: true; }
						ki++;
					}
					if { !seen && sk != '' } then {
						flat:push(item: sm);
						keys:push(item: sk);
					}
				}
			}
		}
		if { flat:length() == 0 } then { return SemTypes:EMPTY; }
		if { flat:length() == 1 } then { return flat:get(index: 0); }
		# Insertion sort by canonical key for deterministic order-independent union identity.
		local Int is si: 1;
		while { si < flat:length() } {
			local SemType is curM: flat:get(index: si);
			local String is curK: keys:get(index: si);
			local Int is j: si - 1;
			while { j >= 0 && keys:get(index: j) > curK } {
				flat:set(index: j + 1, item: flat:get(index: j));
				keys:set(index: j + 1, item: keys:get(index: j));
				j: j - 1;
			}
			flat:set(index: j + 1, item: curM);
			keys:set(index: j + 1, item: curK);
			si++;
		}
		return SemType:UnionOf(members: flat);
	}

	## Splits a qualified class name ('Outer:Inner') into path segments.
	Function of [String] is splitPath(String is name){
		if { name == '' } then { return []; }
		if { !name:contains(needle: ':') } then { return [name]; }
		local Array of String is parts: name:split(delimiter: ':');
		local [String] is out: [];
		times parts:length() { (Int is i)
			local String is seg: parts:get(index: i, default: '');
			if { seg != '' } then { out:push(item: seg); }
		}
		return out;
	}

	## Constructs a [SemType:Named] from a class name (possibly qualified like 'Outer:Inner').
	Function of SemType is named(String is name){
		if { name == '' } then { return SemTypes:EMPTY; }
		if { name == 'Str' } then { return SemTypes:STR; }
		local Primitive is p: Primitive:of(name);
		if { p != Primitive:NONE } then { return prim(kind: p); }
		if { name == 'Array' } then { return SemTypes:BARE_ARRAY; }
		if { name == 'List' } then { return SemTypes:BARE_LIST; }
		if { name == 'Map' } then { return SemTypes:BARE_MAP; }
		if { name == 'Function' } then { return SemTypes:BARE_FN; }
		return SemType:Named(path: splitPath(name: name), params: []);
	}

	## Constructs a parameterized [SemType:Named] (or builtin container/Fn when applicable).
	Function of SemType is namedWithParams(String is name, [SemType] is params){
		if { name == '' } then { return SemTypes:EMPTY; }
		if { params:length() == 0 } then { return named(name: name); }
		return match(on: name, when: [
			'Array': { arrayOf(elem: params:get(index: 0)) },
			'List': { listOf(elem: params:get(index: 0)) },
			'Map': {
				if({ params:length() >= 2 }, {
					mapOf(key: params:get(index: 0), val: params:get(index: 1))
				}, {
					if({ params:length() == 1 }, {
						mapOf(key: SemTypes:STRING, val: params:get(index: 0))
					}, {
						SemTypes:BARE_MAP
					})
				})
			},
			'Function': {
				local SemType is ret: if({ params:length() >= 2 }, { params:get(index: 1) }, { params:get(index: 0) });
				fnOf(ret: ret)
			},
			'|': { unionOf(members: params) },
			else: { SemType:Named(path: splitPath(name: name), params: params) }
		]);
	}

	## Constructs a [SemType:Named] directly from explicit path segments and params.
	Function of SemType is namedPath([String] is path, [SemType] is params){
		if { path:length() == 0 } then { return SemTypes:EMPTY; }
		if { path:length() == 1 } then {
			return namedWithParams(name: path:get(index: 0), params: params);
		}
		return SemType:Named(path: path, params: params);
	}

	## Converts a parser AST [Type] tree into a canonical [SemType] tree.
	Function of SemType is fromAstType(Type is t){
		if { t:kind == TypeKind:READ_ONLY && t:params:length() >= 1 } then {
			return readOnlyOf(inner: fromAstType(t: t:params:get(index: 0)));
		}
		if { t:kind == TypeKind:QUEUE && t:params:length() >= 1 } then {
			return queueOf(elem: fromAstType(t: t:params:get(index: 0)));
		}
		if { t:kind == TypeKind:ATOMIC && t:params:length() >= 1 } then {
			return atomicOf(scalar: fromAstType(t: t:params:get(index: 0)));
		}
		if { t:kind == TypeKind:LOCKED && t:params:length() >= 1 } then {
			return lockedOf(inner: fromAstType(t: t:params:get(index: 0)));
		}
		if { t:name == '' } then { return SemTypes:EMPTY; }
		if { t:isFunction() && t:hasFnParams } then {
			local SemType is retSem: SemTypes:EMPTY;
			if { t:params:length() > 0 } then {
				local Type is rAst: if({ t:params:length() >= 2 }, { t:params:get(index: 1) }, { t:params:get(index: 0) });
				retSem: fromAstType(t: rAst);
			}
			local [SemType] is fpSems: [];
			times t:fnParams:length() { (Int is fi)
				fpSems:push(item: fromAstType(t: t:fnParams:get(index: fi)));
			}
			return fnSig(ret: retSem, fnParams: fpSems);
		}
		if { t:params:length() == 0 } then {
			return named(name: t:name);
		}
		local [SemType] is ps: [];
		times t:params:length() { (Int is i)
			ps:push(item: fromAstType(t: t:params:get(index: i)));
		}
		return namedWithParams(name: t:name, params: ps);
	}
}
