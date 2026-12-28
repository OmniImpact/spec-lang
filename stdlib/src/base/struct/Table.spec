#! Package base:struct
#! Lean associative hash table declared with `[K: V]` syntax (e.g. `[String: Int]`).

## A lean, high-performance associative key-value hash table declared with `[K: V]` syntax.
##
## Monomorphized per instantiation (`Table__String__Int` and friends) with a flat
## open-addressing hash table (32 bytes per slot: keyBits, valBits, hash,
## state, isArc) over `base:sys:Mem`. Use `||[K: V]||` for cross-thread sharing,
## or wrap in `Map` for higher-level sorting, filtering, and typed conversion helpers.

Class of Mergeable is Table[K: String, V]{
	replace [String] is namespace: ['base', 'struct'];

	replace [[String]] is using: [
		['base', 'core', Mergeable],
		['base', 'sys', as Mem()],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	local Int is buckets: 0;
	local Int is nbuckets: 0;
	local Int is len: 0;
	local Int is used: 0;
	local Int is modCount: 0;
	local Int is keyKind: 0;
	local Int is valKind: 0;
	local Boolean is frozen: false;

	## Initializes a new [Table] instance with [keyKind], [valKind].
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

	## Returns the internal key storage kind tag (0 String/Any, 1 Int/Boolean, 2 Float, 3 object).
	Function of Int is storageKeyKind(){
		return keyKind;
	}

	## Returns the internal value storage kind tag (1 ARC/Any, 0 raw scalar).
	Function of Int is storageValKind(){
		return valKind;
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
		modCount: modCount + 1;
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
			Mem:panic(msg: 'Table key not found');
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
		Mem:panic(msg: 'Table key not found');
		return Mem:scalarToAny(val: 0);
	}

	## Marks this table as frozen (immutable).
	Function is freeze(){
		frozen: true;
	}

	## Looks up the value mapped to [key], returning [default] if not found.
	##
	## @param key: Lookup key.
	## @param default: Fallback value returned if key is absent.
	## @return: Mapped value, or [default].
	## @fallback: Returns [default] when [key] does not exist in the table.
	Function of V is get(K is key, V is default){
		return :getRaw(keyBits: Mem:objToAddr(obj: key), def: default);
	}

	## Looks up the value mapped to [key] as [Any], returning [default] if not found.
	Function of Any is getAny(K is key, Any is default){
		return :getRaw(keyBits: Mem:objToAddr(obj: key), def: default);
	}

	## Inserts or updates an entry in the table, with an explicit per-entry ARC flag.
	Function is setEntry(K is key, V is value, Boolean is valIsArc){
		if { frozen } then {
			Mem:panic(msg: 'Mutation attempted on frozen Table');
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

	## Inserts or updates an entry in the table.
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
			Mem:panic(msg: 'Mutation attempted on frozen Table');
			return default;
		}
		local Int is keyBits: :normKeyBits(keyBits: Mem:objToAddr(obj: key));
		if { keyKind == 0 && keyBits == 0 } then { return default; }
		local Int is h: :computeHash(keyBits: keyBits);
		local Int is slot: :findSlot(keyBits: keyBits, h: h);
		local Int is savedMod: modCount;
		local Boolean is prevIsArc: false;
		local V is curVal: default;
		if { slot != 0 } then {
			local Int is oldBits: Mem:loadI64(ptr: slot, byteOffset: 8);
			local Int is oldIsArc: Mem:loadByte(ptr: slot, byteOffset: 25);
			prevIsArc: oldIsArc != 0;
			if { (prevIsArc || valKind == 1) && oldBits != 0 } then {
				Mem:retainAddr(objAddr: oldBits);
				Mem:claimPoolAddr(objAddr: oldBits);
			}
			curVal: Mem:scalarToAny(val: oldBits);
		}
		local V is nextVal: fn(value: curVal);
		# Fast path: single-probe in-place store when fn() did not structurally
		# mutate this table (no growBuckets/remove/clear and not frozen).
		if { !frozen && slot != 0 && modCount == savedMod } then {
			local Int is newBits: Mem:objToAddr(obj: nextVal);
			local Boolean is retainVal: prevIsArc || (valKind == 1);
			local Int is arcByte: if({ retainVal }, { 1 }, { 0 });
			if { retainVal && newBits != 0 } then {
				Mem:retainAddr(objAddr: newBits);
			}
			local Int is curOldBits: Mem:loadI64(ptr: slot, byteOffset: 8);
			local Int is curOldArc: Mem:loadByte(ptr: slot, byteOffset: 25);
			Mem:storeI64(ptr: slot, byteOffset: 8, val: newBits);
			Mem:storeByte(ptr: slot, byteOffset: 25, val: arcByte);
			if { (curOldArc != 0 || valKind == 1) && curOldBits != 0 } then {
				Mem:releaseAddr(objAddr: curOldBits);
			}
			return nextVal;
		}
		# Slow path (absent key or re-entrant structural mutation): re-probe via setEntry.
		:setEntry(key: key, value: nextVal, valIsArc: prevIsArc);
		return nextVal;
	}

	## Determines whether an entry exists for [key].
	##
	## @param key: Key to test.
	## @return: `true` if key is present, `false` otherwise.
	Function of Boolean is has(K is key){
		local Int is keyBits: :normKeyBits(keyBits: Mem:objToAddr(obj: key));
		if { keyKind == 0 && keyBits == 0 } then { return false; }
		local Int is h: :computeHash(keyBits: keyBits);
		return :findSlot(keyBits: keyBits, h: h) != 0;
	}

	## Removes the entry associated with [key].
	##
	## @param key: Key to remove.
	## @return: `true` if removed, `false` if key was not present.
	Function of Boolean is remove(K is key){
		if { frozen } then {
			Mem:panic(msg: 'Mutation attempted on frozen Table');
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
			modCount: modCount + 1;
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

	## Returns a list containing all keys currently present in the table.
	##
	## @return: [List] of keys.
	Function of [K] is keys(){
		local [K] is ks: [];
		local Int is i: 0;
		while { i < nbuckets } {
			local Int is slot: buckets + (i * 32);
			if { Mem:loadByte(ptr: slot, byteOffset: 24) == 1 } then {
				local Int is kBits: Mem:loadI64(ptr: slot, byteOffset: 0);
				ks:push(item: Mem:scalarToAny(val: kBits));
			}
			i: i + 1;
		}
		return ks;
	}

	## Returns the total number of entries in the table.
	##
	## @return: Entry count.
	Function of Int is length(){
		return len;
	}

	## Returns whether the table contains zero entries.
	##
	## @return: `true` if empty, `false` otherwise.
	Function of Boolean is isEmpty(){
		return :length() == 0;
	}

	## Iterates through each key-value pair, invoking [action] with (key, value).
	##
	## @param action: Function invoked with (key, value) for each entry.
	Function is each(Function is action){
		local [K] is ks: :keys();
		times ks:length() { (Int is i)
			local K is k: ks:get(index: i);
			if { :has(key: k) } then {
				action(k, :getRaw(keyBits: Mem:objToAddr(obj: k), def: 0));
			}
		}
	}

	## Removes all entries from the table.
	Function is clear(){
		local [K] is ks: :keys();
		times ks:length() { (Int is i)
			:remove(key: ks:get(index: i));
		}
	}

	## Copies all entries from this table into [dst], preserving per-entry ARC flags.
	Function is copyInto(Table[K, V] is dst){
		if { buckets == 0 } then { return; }
		times nbuckets { (Int is i)
			local Int is slot: buckets + (i * 32);
			if { Mem:loadByte(ptr: slot, byteOffset: 24) == 1 } then {
				local Int is kBits: Mem:loadI64(ptr: slot, byteOffset: 0);
				local Int is vBits: Mem:loadI64(ptr: slot, byteOffset: 8);
				local Boolean is vIsArc: Mem:loadByte(ptr: slot, byteOffset: 25) != 0;
				dst:setEntry(
					key: Mem:scalarToAny(val: kBits),
					value: Mem:scalarToAny(val: vBits),
					valIsArc: vIsArc
				);
			}
		}
	}

	## Copies all entries from [other] into this table, overwriting matching keys.
	##
	## @param other: Source table to merge in.
	replace Function is merge(Table[K, V] is other){
		other:copyInto(dst: :);
	}
}
