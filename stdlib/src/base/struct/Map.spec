#! Package base:struct
#! Contiguous dynamic collections and associative hash maps.

## An associative key-value map.
##
## Monomorphized per instantiation (Map__String__Int and friends) with a flat
## open-addressing hash table (32 bytes per slot: keyBits, valBits, hash,
## state, isArc) over base:sys:Mem. Use `||Map[...]||` for cross-thread sharing.

Class of Mergeable is Map[K: String, V]{
	replace [String] is namespace: ['base', 'struct'];

	replace [[String]] is using: [
		['base', 'core', Mergeable],
		['base', 'struct', [Array, Sort, Table]],
		['base', 'sys', as Mem()],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	local Int is buckets: 0;
	local Int is nbuckets: 0;
	local Int is len: 0;
	local Int is used: 0;
	local Int is keyKind: 0;
	local Int is valKind: 0;
	local Boolean is frozen: false;

	## Initializes a new [Map] instance with [keyKind], [valKind].
	replace Function is init(Int is keyKind: 0, Int is valKind: 0){
		:keyKind: keyKind;
		:valKind: valKind;
		nbuckets: 16;
		len: 0;
		used: 0;
		local Int is raw: Mem:alloc(bytes: 8 + 512);
		Mem:storeI64(ptr: raw, byteOffset: 0, val: 16);
		buckets: raw + 8;
	}

	## Initializes a [Map] by copying all entries from a [Table].
	replace Function is init([K: V] is table){
		keyKind: table:storageKeyKind();
		valKind: table:storageValKind();
		nbuckets: 16;
		len: 0;
		used: 0;
		local Int is raw: Mem:alloc(bytes: 8 + 512);
		Mem:storeI64(ptr: raw, byteOffset: 0, val: 16);
		buckets: raw + 8;
		table:each(action: local Function(K is k, V is v){
			:set(key: k, value: v);
		});
	}

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		if { buckets == 0 } then { return; }
		local Int is i: 0;
		while { i < nbuckets } {
			local Int is slot: buckets + (i * 32);
			if { Mem:loadByte(ptr: slot, byteOffset: 24) == 1 } then {
				local Int is kBits: Mem:loadI64(ptr: slot, byteOffset: 0);
				if { keyKind == 0 && kBits != 0 } then {
					Mem:releaseAddr(objAddr: kBits);
				}
				local Int is vBits: Mem:loadI64(ptr: slot, byteOffset: 8);
				local Int is isArc: Mem:loadByte(ptr: slot, byteOffset: 25);
				if { (isArc != 0 || valKind == 1) && vBits != 0 } then {
					Mem:releaseAddr(objAddr: vBits);
				}
			}
			i: i + 1;
		}
		local Int is oldBuckets: buckets;
		buckets: 0;
		Mem:freeDeferred(ptr: oldBuckets - 8);
	}

	## Executes visit arc with [cb].
	Function is visitArc(Int is cb){
		local Int is b: buckets;
		if { b == 0 } then {
			return;
		}
		local Int is nb: Mem:loadI64(ptr: b, byteOffset: -8);
		local Int is i: 0;
		while { i < nb } {
			local Int is slot: b + (i * 32);
			if { Mem:loadByte(ptr: slot, byteOffset: 24) == 1 } then {
				local Int is kBits: Mem:loadI64(ptr: slot, byteOffset: 0);
				if { keyKind == 0 && kBits != 0 } then {
					Mem:callVisitCb(cbPtr: cb, childAddr: kBits);
				}
				local Int is vBits: Mem:loadI64(ptr: slot, byteOffset: 8);
				local Int is isArc: Mem:loadByte(ptr: slot, byteOffset: 25);
				if { (isArc != 0 || valKind == 1) && vBits != 0 } then {
					Mem:callVisitCb(cbPtr: cb, childAddr: vBits);
				}
			}
			i: i + 1;
		}
	}

	local Function of Int is hashString(Int is strAddr){
		if { strAddr == 0 } then { return 0; }
		local Int is data: Mem:loadI64(ptr: strAddr, byteOffset: 0);
		local Int is slen: Mem:loadI64(ptr: strAddr, byteOffset: 8);
		local Int is h: 1469598103934665603;
		local Int is i: 0;
		while { i < slen } {
			h: (h ^ Mem:loadByte(ptr: data, byteOffset: i)) * 1099511628211;
			i: i + 1;
		}
		return h;
	}

	local Function of Int is hashBits(Int is k){
		local Int is s1: (k >> 30) & 17179869183;
		k: (k ^ s1) * 1099511628211;
		local Int is s2: (k >> 27) & 137438953471;
		k: (k ^ s2) * 6364136223846793005;
		local Int is s3: (k >> 31) & 8589934591;
		return k ^ s3;
	}

	local Function of Int is computeHash(Int is keyBits){
		if { keyKind == 0 } then {
			return :hashString(strAddr: keyBits);
		}
		return :hashBits(k: keyBits);
	}

	local Function of Boolean is strKeyEquals(Int is aAddr, Int is bAddr){
		if { aAddr == bAddr } then { return true; }
		if { aAddr == 0 || bAddr == 0 } then { return false; }
		local Int is aLen: Mem:loadI64(ptr: aAddr, byteOffset: 8);
		local Int is bLen: Mem:loadI64(ptr: bAddr, byteOffset: 8);
		if { aLen != bLen } then { return false; }
		if { aLen == 0 } then { return true; }
		local Int is aData: Mem:loadI64(ptr: aAddr, byteOffset: 0);
		local Int is bData: Mem:loadI64(ptr: bAddr, byteOffset: 0);
		return Mem:cmp(a: aData, b: bData, bytes: aLen) == 0;
	}

	local Function of Int is findSlot(Int is keyBits, Int is h){
		local Int is mask: nbuckets - 1;
		local Int is idx: h & mask;
		while { true } {
			local Int is slot: buckets + (idx * 32);
			local Int is st: Mem:loadByte(ptr: slot, byteOffset: 24);
			if { st == 0 } then { return 0; }
			if { st == 1 && Mem:loadI64(ptr: slot, byteOffset: 16) == h } then {
				local Int is cKey: Mem:loadI64(ptr: slot, byteOffset: 0);
				local Boolean is matched: if({ keyKind == 0 }, {
					:strKeyEquals(aAddr: cKey, bAddr: keyBits)
				}, {
					cKey == keyBits
				});
				if { matched } then { return slot; }
			}
			idx: (idx + 1) & mask;
		}
		return 0;
	}

	local Function is growBuckets(){
		local Int is newNb: if({ len * 2 < nbuckets }, { nbuckets }, { nbuckets * 2 });
		local Int is newMask: newNb - 1;
		local Int is grownRaw: Mem:alloc(bytes: 8 + newNb * 32);
		Mem:storeI64(ptr: grownRaw, byteOffset: 0, val: newNb);
		local Int is grown: grownRaw + 8;
		local Int is i: 0;
		while { i < nbuckets } {
			local Int is oldSlot: buckets + (i * 32);
			if { Mem:loadByte(ptr: oldSlot, byteOffset: 24) == 1 } then {
				local Int is h: Mem:loadI64(ptr: oldSlot, byteOffset: 16);
				local Int is idx: h & newMask;
				while { Mem:loadByte(ptr: grown + (idx * 32), byteOffset: 24) != 0 } {
					idx: (idx + 1) & newMask;
				}
				local Int is dst: grown + (idx * 32);
				Mem:storeI64(ptr: dst, byteOffset: 0, val: Mem:loadI64(ptr: oldSlot, byteOffset: 0));
				Mem:storeI64(ptr: dst, byteOffset: 8, val: Mem:loadI64(ptr: oldSlot, byteOffset: 8));
				Mem:storeI64(ptr: dst, byteOffset: 16, val: h);
				Mem:storeByte(ptr: dst, byteOffset: 25, val: Mem:loadByte(ptr: oldSlot, byteOffset: 25));
				Mem:storeByte(ptr: dst, byteOffset: 24, val: 1);
			}
			i: i + 1;
		}
		local Int is oldBuckets: buckets;
		buckets: grown;
		nbuckets: newNb;
		used: len;
		Mem:freeDeferred(ptr: oldBuckets - 8);
	}

	local Function of Int is normKeyBits(Int is keyBits){
		if { keyKind == 2 && (keyBits << 1) == 0 } then { return 0; }
		return keyBits;
	}

	local Function of Any is getRaw(Int is keyBits, Any is def){
		keyBits: :normKeyBits(keyBits: keyBits);
		if { keyKind == 0 && keyBits == 0 } then { return def; }
		local Int is h: :computeHash(keyBits: keyBits);
		local Int is slot: :findSlot(keyBits: keyBits, h: h);
		if { slot != 0 } then {
			local Int is valBits: Mem:loadI64(ptr: slot, byteOffset: 8);
			local Int is isArc: Mem:loadByte(ptr: slot, byteOffset: 25);
			if { (isArc != 0 || valKind == 1) && valBits != 0 } then {
				Mem:retainAddr(objAddr: valBits);
				Mem:claimPoolAddr(objAddr: valBits);
			}
			return Mem:scalarToAny(val: valBits);
		}
		return def;
	}

	## Looks up the value mapped to [key], panicking if not found.
	Function of V is getChecked(K is key){
		local Int is keyBits: :normKeyBits(keyBits: Mem:objToAddr(obj: key));
		if { keyKind == 0 && keyBits == 0 } then {
			Mem:panic(msg: 'Map key not found');
			return Mem:scalarToAny(val: 0);
		}
		local Int is h: :computeHash(keyBits: keyBits);
		local Int is slot: :findSlot(keyBits: keyBits, h: h);
		if { slot != 0 } then {
			local Int is valBits: Mem:loadI64(ptr: slot, byteOffset: 8);
			local Int is isArc: Mem:loadByte(ptr: slot, byteOffset: 25);
			if { (isArc != 0 || valKind == 1) && valBits != 0 } then {
				Mem:retainAddr(objAddr: valBits);
				Mem:claimPoolAddr(objAddr: valBits);
			}
			return Mem:scalarToAny(val: valBits);
		}
		Mem:panic(msg: 'Map key not found');
		return Mem:scalarToAny(val: 0);
	}

	## Marks this map as frozen (immutable).
	Function is freeze(){
		frozen: true;
	}

	## Looks up the value mapped to [key], returning [default] if not found.
	##
	## @param key: Lookup key string.
	## @param default: Fallback value returned if key is absent.
	## @return: Mapped value, or [default].
	## @fallback: Returns [default] when [key] does not exist in the map.
	Function of V is get(K is key, V is default){
		return :getRaw(keyBits: Mem:objToAddr(obj: key), def: default);
	}

	## Looks up a string value by key, returning [default] if not found.
	##
	## @param key: Lookup key.
	## @param default: Fallback string returned if key is absent.
	## @return: Mapped value, or [default].
	## @fallback: Returns [default] when [key] does not exist in the map.
	Function of String is getString(K is key, String is default: ''){
		return :getRaw(keyBits: Mem:objToAddr(obj: key), def: default) as String;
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
		return :getRaw(keyBits: Mem:objToAddr(obj: key), def: default) as Float;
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
		if { frozen } then {
			Mem:panic(msg: 'Mutation attempted on frozen Map');
			return;
		}
		local Int is keyBits: :normKeyBits(keyBits: Mem:objToAddr(obj: key));
		if { keyKind == 0 && keyBits == 0 } then { return; }
		local Int is valBits: Mem:objToAddr(obj: value);
		local Boolean is retainVal: valIsArc || (valKind == 1);
		local Int is arcByte: if({ retainVal }, { 1 }, { 0 });
		if { (used + 1) * 10 >= nbuckets * 7 } then {
			:growBuckets();
		}
		local Int is h: :computeHash(keyBits: keyBits);
		local Int is mask: nbuckets - 1;
		local Int is idx: h & mask;
		local Int is firstTomb: 0;
		while { true } {
			local Int is slot: buckets + (idx * 32);
			local Int is st: Mem:loadByte(ptr: slot, byteOffset: 24);
			if { st == 0 } then {
				local Int is target: if({ firstTomb != 0 }, { firstTomb }, { slot });
				if { retainVal && valBits != 0 } then {
					Mem:retainAddr(objAddr: valBits);
				}
				if { keyKind == 0 && keyBits != 0 } then {
					Mem:retainAddr(objAddr: keyBits);
				}
				Mem:storeI64(ptr: target, byteOffset: 0, val: keyBits);
				Mem:storeI64(ptr: target, byteOffset: 8, val: valBits);
				Mem:storeI64(ptr: target, byteOffset: 16, val: h);
				Mem:storeByte(ptr: target, byteOffset: 25, val: arcByte);
				Mem:storeByte(ptr: target, byteOffset: 24, val: 1);
				len: len + 1;
				if { firstTomb == 0 } then { used: used + 1; }
				return;
			}
			if { st == 2 } then {
				if { firstTomb == 0 } then { firstTomb: slot; }
			} else {
				if { Mem:loadI64(ptr: slot, byteOffset: 16) == h } then {
					local Int is cKey: Mem:loadI64(ptr: slot, byteOffset: 0);
					local Boolean is matched: if({ keyKind == 0 }, {
						:strKeyEquals(aAddr: cKey, bAddr: keyBits)
					}, {
						cKey == keyBits
					});
					if { matched } then {
						if { retainVal && valBits != 0 } then {
							Mem:retainAddr(objAddr: valBits);
						}
						local Int is oldVal: Mem:loadI64(ptr: slot, byteOffset: 8);
						local Int is oldIsArc: Mem:loadByte(ptr: slot, byteOffset: 25);
						Mem:storeI64(ptr: slot, byteOffset: 8, val: valBits);
						Mem:storeByte(ptr: slot, byteOffset: 25, val: arcByte);
						if { (oldIsArc != 0 || valKind == 1) && oldVal != 0 } then {
							Mem:releaseAddr(objAddr: oldVal);
						}
						return;
					}
				}
			}
			idx: (idx + 1) & mask;
		}
	}

	## Inserts or updates an entry in the map.
	##
	## @param key: Entry key.
	## @param value: Entry value.
	Function is set(K is key, V is value){
		:setEntry(key: key, value: value, valIsArc: false);
	}

	local Function of Boolean is slotMatches(Int is slot, Int is keyBits, Int is h){
		if { Mem:loadI64(ptr: slot, byteOffset: 16) != h } then { return false; }
		local Int is cKey: Mem:loadI64(ptr: slot, byteOffset: 0);
		if { keyKind == 0 } then { return :strKeyEquals(aAddr: cKey, bAddr: keyBits); }
		return cKey == keyBits;
	}

	## Looks up [key] (or uses [default] when absent), invokes [fn] with the current
	## value, stores the returned value in a single hash-table probe, and returns it.
	##
	## @param key: Entry key.
	## @param default: Initial value passed to [fn] when [key] is absent.
	## @param fn: Updater function `(V is value) -> V`.
	## @return: The newly stored value.
	Function of V is update(K is key, V is default, Function of V is fn){
		if { frozen } then {
			Mem:panic(msg: 'Mutation attempted on frozen Map');
			return default;
		}
		local Int is keyBits: :normKeyBits(keyBits: Mem:objToAddr(obj: key));
		if { keyKind == 0 && keyBits == 0 } then { return default; }
		local Int is arcByte: if({ valKind == 1 }, { 1 }, { 0 });
		if { (used + 1) * 10 >= nbuckets * 7 } then {
			:growBuckets();
		}
		local Int is h: :computeHash(keyBits: keyBits);
		local Int is mask: nbuckets - 1;
		local Int is idx: h & mask;
		local Int is firstTomb: 0;
		while { true } {
			local Int is slot: buckets + (idx * 32);
			local Int is st: Mem:loadByte(ptr: slot, byteOffset: 24);
			if { st == 0 } then {
				local Int is target: if({ firstTomb != 0 }, { firstTomb }, { slot });
				local V is nextVal: fn(value: default);
				local Int is nextBits: Mem:objToAddr(obj: nextVal);
				if { valKind == 1 && nextBits != 0 } then { Mem:retainAddr(objAddr: nextBits); }
				if { keyKind == 0 && keyBits != 0 } then { Mem:retainAddr(objAddr: keyBits); }
				Mem:storeI64(ptr: target, byteOffset: 0, val: keyBits);
				Mem:storeI64(ptr: target, byteOffset: 8, val: nextBits);
				Mem:storeI64(ptr: target, byteOffset: 16, val: h);
				Mem:storeByte(ptr: target, byteOffset: 25, val: arcByte);
				Mem:storeByte(ptr: target, byteOffset: 24, val: 1);
				len: len + 1;
				if { firstTomb == 0 } then { used: used + 1; }
				return nextVal;
			}
			if { st == 2 } then {
				if { firstTomb == 0 } then { firstTomb: slot; }
			} else {
				if { :slotMatches(slot: slot, keyBits: keyBits, h: h) } then {
					local Int is oldBits: Mem:loadI64(ptr: slot, byteOffset: 8);
					local Int is oldIsArc: Mem:loadByte(ptr: slot, byteOffset: 25);
					if { (oldIsArc != 0 || valKind == 1) && oldBits != 0 } then {
						Mem:retainAddr(objAddr: oldBits);
						Mem:claimPoolAddr(objAddr: oldBits);
					}
					local V is curVal: Mem:scalarToAny(val: oldBits);
					local V is nextVal: fn(value: curVal);
					local Int is nextBits: Mem:objToAddr(obj: nextVal);
					if { valKind == 1 && nextBits != 0 } then { Mem:retainAddr(objAddr: nextBits); }
					Mem:storeI64(ptr: slot, byteOffset: 8, val: nextBits);
					Mem:storeByte(ptr: slot, byteOffset: 25, val: arcByte);
					if { (oldIsArc != 0 || valKind == 1) && oldBits != 0 } then { Mem:releaseAddr(objAddr: oldBits); }
					return nextVal;
				}
			}
			idx: (idx + 1) & mask;
		}
		return default;
	}

	## Determines whether an entry exists for the specified key.
	##
	## @param key: Key to test.
	## @return: `true` if key is present, `false` otherwise.
	Function of Boolean is has(K is key){
		local Int is keyBits: :normKeyBits(keyBits: Mem:objToAddr(obj: key));
		if { keyKind == 0 && keyBits == 0 } then { return false; }
		local Int is h: :computeHash(keyBits: keyBits);
		local Boolean is found: :findSlot(keyBits: keyBits, h: h) != 0;
		return found;
	}

	## Removes the entry associated with [key].
	##
	## @param key: Key to remove.
	## @return: `true` if removed, `false` if key was not present.
	Function of Boolean is remove(K is key){
		if { frozen } then {
			Mem:panic(msg: 'Mutation attempted on frozen Map');
			return false;
		}
		local Int is keyBits: :normKeyBits(keyBits: Mem:objToAddr(obj: key));
		if { keyKind == 0 && keyBits == 0 } then { return false; }
		local Int is h: :computeHash(keyBits: keyBits);
		local Int is slot: :findSlot(keyBits: keyBits, h: h);
		if { slot != 0 } then {
			local Int is cKey: Mem:loadI64(ptr: slot, byteOffset: 0);
			local Int is valBits: Mem:loadI64(ptr: slot, byteOffset: 8);
			local Int is isArc: Mem:loadByte(ptr: slot, byteOffset: 25);
			Mem:storeI64(ptr: slot, byteOffset: 0, val: 0);
			Mem:storeI64(ptr: slot, byteOffset: 8, val: 0);
			Mem:storeByte(ptr: slot, byteOffset: 24, val: 2);
			Mem:storeByte(ptr: slot, byteOffset: 25, val: 0);
			len: len - 1;
			if { keyKind == 0 && cKey != 0 } then {
				Mem:releaseAddr(objAddr: cKey);
			}
			if { (isArc != 0 || valKind == 1) && valBits != 0 } then {
				Mem:releaseAddr(objAddr: valBits);
			}
			return true;
		}
		return false;
	}

	## Returns an array containing all keys currently present in the map.
	##
	## @return: [Array] of keys.
	Function of Array of K is keys(){
		local Array of K is a: Array();
		local Int is i: 0;
		while { i < nbuckets } {
			local Int is slot: buckets + (i * 32);
			if { Mem:loadByte(ptr: slot, byteOffset: 24) == 1 } then {
				local Int is kBits: Mem:loadI64(ptr: slot, byteOffset: 0);
				a:add(item: Mem:scalarToAny(val: kBits));
			}
			i: i + 1;
		}
		return a;
	}

	## Returns the total number of entries in the map.
	##
	## @return: Entry count.
	Function of Int is length(){
		if { frozen } then { return len; }
		local Int is n: len;
		return n;
	}

	## Iterates through each key-value pair, invoking [action] with (key, value).
	##
	## @param action: Function invoked with (key, value) for each entry.
	Function is each(Function is action){
		local Array of K is ks: :keys();
		local Int is i: 0;
		while { i < ks:length() } {
			local K is k: ks:get(index: i);
			action(k, :getRaw(keyBits: Mem:objToAddr(obj: k), def: 0));
			i: i + 1;
		}
	}

	## Returns whether the map contains zero entries.
	##
	## @return: `true` if empty, `false` otherwise.
	Function of Boolean is isEmpty(){
		return :length() == 0;
	}

	## Returns an array containing all values in key iteration order.
	##
	## @return: [Array] of values.
	Function of Array is values(){
		local Array is out: Array();
		:each(action: local Function(K is k, Any is v){
			out:add(item: v);
		});
		return out;
	}

	## Removes all entries from the map.
	Function is clear(){
		local Array of K is ks: :keys();
		ks:each(action: local Function(K is k){
			:remove(key: k);
		});
	}

	## Copies all entries from [other] into this map, overwriting matching keys.
	##
	## @param other: Source map to merge in.
	replace Function is merge(Map[K, V] is other){
		other:each(action: local Function(K is k, V is v){
			:set(key: k, value: v);
		});
	}

	## Returns a new map containing entries for which [predicate](key, value) returns `true`.
	##
	## @param predicate: Function taking (key, value) and returning `Boolean`.
	## @return: Filtered [Map].
	Function of Map[K, V] is filter(Function of Boolean is predicate){
		local Map[K, V] is out: Map:init(keyKind: keyKind, valKind: valKind);
		:each(action: local Function(K is k, V is v){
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
		:each(action: local Function(K is k, Any is v){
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
		:each(action: local Function(K is k, Any is v){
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
		local [K: V] is out: (keyKind: keyKind, valKind: valKind);
		:each(action: local Function(K is k, V is v){
			out:set(key: k, value: v);
		});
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
			action(k, :getRaw(keyBits: Mem:objToAddr(obj: k), def: 0));
			i: i + 1;
		}
	}

	## Returns a new map with each value transformed by [transform](value) -> V.
	##
	## @param transform: Function transforming each value.
	## @return: A new [Map] with transformed values.
	Function of Map[K, V] is mapValues(Function of V is transform){
		local Map[K, V] is out: Map:init(keyKind: keyKind, valKind: valKind);
		:each(action: local Function(K is k, V is v){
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
		if { :has(key: key) } then {
			return :getChecked(key: key);
		}
		local V is val: fallback();
		:set(key: key, value: val);
		return val;
	}
}
