#! Package base:struct
#! Full-featured associative map built over [Table].

## A full-featured associative key-value map backed by [Table].
##
## Monomorphized per instantiation (Map__String__Int and friends). Composes a
## lean [Table] for open-addressing storage and adds rich collection helpers
## (`keys` as [Array], `values`, `sortedKeys`, `eachSorted`, `filter`,
## `mapValues`, `getOrPut`, `any`, `count`, and typed getters).
## Use `||Map[...]||` for cross-thread sharing.

Class of Mergeable is Map[K: String, V]{
	replace [String] is namespace: ['base', 'struct'];

	replace [[String]] is using: [
		['base', 'core', Mergeable],
		['base', 'struct', [Array, Sort, Table]],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	local [K: V] is table;

	## Initializes a new [Map] instance with [keyKind], [valKind].
	replace Function is init(Int is keyKind: 0, Int is valKind: 0){
		table: (keyKind: keyKind, valKind: valKind);
	}

	## Initializes a [Map] by copying all entries from a [Table].
	replace Function is init([K: V] is table){
		:table: (keyKind: table:storageKeyKind(), valKind: table:storageValKind());
		:table:merge(other: table);
	}

	## Looks up the value mapped to [key], panicking if not found.
	Function of V is getChecked(K is key){
		return table:getChecked(key: key);
	}

	## Marks this map as frozen (immutable).
	Function is freeze(){
		table:freeze();
	}

	## Looks up the value mapped to [key], returning [default] if not found.
	##
	## @param key: Lookup key.
	## @param default: Fallback value returned if key is absent.
	## @return: Mapped value, or [default].
	## @fallback: Returns [default] when [key] does not exist in the map.
	Function of V is get(K is key, V is default){
		return table:get(key: key, default: default);
	}

	## Looks up a string value by key, returning [default] if not found.
	##
	## @param key: Lookup key.
	## @param default: Fallback string returned if key is absent.
	## @return: Mapped value, or [default].
	## @fallback: Returns [default] when [key] does not exist in the map.
	Function of String is getString(K is key, String is default: ''){
		return table:getAny(key: key, default: default) as String;
	}

	## Looks up an integer value by key, returning [default] if not found.
	##
	## @param key: Lookup key.
	## @param default: Fallback integer returned if key is absent.
	## @return: Mapped value, or [default].
	Function of Int is getInt(K is key, Int is default){
		local String is s: :getString(key: key);
		if { s:length() > 0 } then {
			return s:parseInt(base: 10, default: default);
		}
		return default;
	}

	## Looks up a float value by key, returning [default] if not found.
	##
	## @param key: Lookup key.
	## @param default: Fallback float returned if key is absent.
	## @return: Mapped value, or [default].
	Function of Float is getFloat(K is key, Float is default){
		return table:getAny(key: key, default: default) as Float;
	}

	## Looks up a boolean value by key, returning [default] if not found.
	##
	## @param key: Lookup key.
	## @param default: Fallback boolean returned if key is absent.
	## @return: Mapped value, or [default].
	Function of Boolean is getBool(K is key, Boolean is default){
		local String is s: :getString(key: key);
		return match(on: s, when: [
			'true': { true },
			'false': { false },
			else: { default }
		]);
	}

	## Inserts or updates an entry in the map, with an explicit per-entry ARC flag
	## (used by heterogeneous map literals and index assignment).
	Function is setEntry(K is key, V is value, Boolean is valIsArc){
		table:setEntry(key: key, value: value, valIsArc: valIsArc);
	}

	## Inserts or updates an entry in the map.
	##
	## @param key: Entry key.
	## @param value: Entry value.
	Function is set(K is key, V is value){
		table:set(key: key, value: value);
	}

	## Looks up [key] (or uses [default] when absent), invokes [fn] with the current
	## value, stores the returned value in a single hash-table probe, and returns it.
	##
	## @param key: Entry key.
	## @param default: Initial value passed to [fn] when [key] is absent.
	## @param fn: Updater function `(V is value) -> V`.
	## @return: The newly stored value.
	Function of V is update(K is key, V is default, Function of V is fn){
		return table:update(key: key, default: default, fn: fn);
	}

	## Determines whether an entry exists for the specified key.
	##
	## @param key: Key to test.
	## @return: `true` if key is present, `false` otherwise.
	Function of Boolean is has(K is key){
		return table:has(key: key);
	}

	## Removes the entry associated with [key].
	##
	## @param key: Key to remove.
	## @return: `true` if removed, `false` if key was not present.
	Function of Boolean is remove(K is key){
		return table:remove(key: key);
	}

	## Returns an array containing all keys currently present in the map.
	##
	## @return: [Array] of keys.
	Function of Array of K is keys(){
		return Array(items: table:keys());
	}

	## Returns the total number of entries in the map.
	##
	## @return: Entry count.
	Function of Int is length(){
		return table:length();
	}

	## Iterates through each key-value pair, invoking [action] with (key, value).
	##
	## @param action: Function invoked with (key, value) for each entry.
	Function is each(Function is action){
		table:each(action: action);
	}

	## Returns whether the map contains zero entries.
	##
	## @return: `true` if empty, `false` otherwise.
	Function of Boolean is isEmpty(){
		return table:isEmpty();
	}

	## Returns an array containing all values in key iteration order.
	##
	## @return: [Array] of values.
	Function of Array is values(){
		local Array is out: Array();
		table:each(action: local Function(K is k, Any is v){
			out:add(item: v);
		});
		return out;
	}

	## Removes all entries from the map.
	Function is clear(){
		table:clear();
	}

	## Copies all entries from [other] into this map, overwriting matching keys.
	##
	## @param other: Source map to merge in.
	replace Function is merge(Map[K, V] is other){
		other:each(action: local Function(K is k, V is v){
			table:set(key: k, value: v);
		});
	}

	## Returns a new map containing entries for which [predicate](key, value) returns `true`.
	##
	## @param predicate: Function taking (key, value) and returning `Boolean`.
	## @return: Filtered [Map].
	Function of Map[K, V] is filter(Function of Boolean is predicate){
		local Map[K, V] is out: Map(keyKind: table:storageKeyKind(), valKind: table:storageValKind());
		table:each(action: local Function(K is k, V is v){
			if { predicate(k, v) } then {
				out:set(key: k, value: v);
			}
		});
		return out;
	}

	## Returns `true` if any entry satisfies [predicate](key, value).
	##
	## @param predicate: Function taking (key, value) and returning `Boolean`.
	## @return: `true` if any entry matches.
	Function of Boolean is any(Function of Boolean is predicate){
		local Boolean is found: false;
		table:each(action: local Function(K is k, Any is v){
			if { !found && predicate(k, v) } then {
				found: true;
			}
		});
		return found;
	}

	## Counts entries for which [predicate](key, value) returns `true`.
	##
	## @param predicate: Function taking (key, value) and returning `Boolean`.
	## @return: Count of matching entries.
	Function of Int is count(Function of Boolean is predicate){
		local Int is total: 0;
		table:each(action: local Function(K is k, Any is v){
			if { predicate(k, v) } then {
				total: total + 1;
			}
		});
		return total;
	}

	## Returns a lean [Table] containing a shallow copy of all entries in this map.
	##
	## @return: A [Table] with the same key-value entries.
	Function of [K: V] is toTable(){
		local [K: V] is out: (keyKind: table:storageKeyKind(), valKind: table:storageValKind());
		out:merge(other: table);
		return out;
	}

	## Returns keys sorted according to [compare](a, b) -> Int.
	##
	## @param compare: Comparator returning < 0, 0, or > 0.
	## @return: Sorted [Array] of keys.
	Function of Array of K is sortedKeys(Function of Int is compare){
		local Array of K is ks: :keys();
		local Sort is s: ();
		s:sortBy(values: ks, compare: compare);
		return ks;
	}

	## Iterates entries in key order determined by [compare], invoking [action](key, value).
	##
	## @param compare: Comparator returning < 0, 0, or > 0.
	## @param action: Function invoked with (key, value) for each entry.
	Function is eachSorted(Function of Int is compare, Function is action){
		local Array of K is ks: :sortedKeys(compare: compare);
		local Int is i: 0;
		while { i < ks:length() } {
			local K is k: ks:get(index: i);
			action(k, table:getAny(key: k, default: 0));
			i: i + 1;
		}
	}

	## Returns a new map with each value transformed by [transform](value) -> V.
	##
	## @param transform: Function transforming each value.
	## @return: A new [Map] with transformed values.
	Function of Map[K, V] is mapValues(Function of V is transform){
		local Map[K, V] is out: Map(keyKind: table:storageKeyKind(), valKind: table:storageValKind());
		table:each(action: local Function(K is k, V is v){
			out:set(key: k, value: transform(v));
		});
		return out;
	}

	## Returns the value mapped to [key], or computes, inserts, and returns
	## [fallback]() when [key] is absent.
	##
	## @param key: Lookup key.
	## @param fallback: Factory invoked only when [key] is absent.
	## @return: Existing or newly inserted value.
	Function of V is getOrPut(K is key, Function of V is fallback){
		if { table:has(key: key) } then {
			return table:getChecked(key: key);
		}
		local V is val: fallback();
		table:set(key: key, value: val);
		return val;
	}
}
