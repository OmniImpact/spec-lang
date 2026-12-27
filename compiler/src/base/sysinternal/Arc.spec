#! Package base:sysinternal
#! Pure-Spec unmanaged floor for Automated Reference Counting (ARC) and TLS small-object freelists.
##
## Compiled in unmanaged mode by IrBuilder (no automatic retain/release/pool instrumentation).
## SpecHeader layout (16 bytes preceding object pointer):
##   offset  0: ref_count  (atomic i32)
##   offset  4: flags_slen (i32: low 16 bits = sflags [1=IMMORTAL, 2=HASLEN, 4=ARENA, 8=POSSIBLE_ROOT, 16=ACYCLIC, 32=IN_TLS_ROOT],
##                              high 16 bits = slen [0 = >64B, 1..4 = 16B..64B bucket + 1])
##   offset  8: destroy    (i64 function pointer: void (*)(void*))
##
## Small-object freelists live in Slab's per-thread ThreadState (TLS slot 14, offsets 0..239);
## the 256-slot direct-mapped per-thread possible-root cache lives at offsets 512..2559.
## See Pool.spec / Cleanup.spec / Slab.spec for the @_spec_tls_i64 slot map.

Class is Arc{
	replace [String] is namespace: ['base', 'sysinternal'];

	replace [[String]] is using: [
		['base', 'sysinternal', as Mem()],
		['base', 'sysinternal', as Conditional()],
		['base', 'sysinternal', as Loops()],
		['base', 'sysinternal', as Slab()],
		['base', 'sysinternal', as Heap()],
		['base', 'sysinternal', as Console()],
		['base', 'sysinternal', as Process()]
	];

	local Function of Int is allocObjWithFlags(Int is size, Int is destroyFn, Int is extraFlags){
		local Int is req: if({ size <= 0 }, { 1 }, { size });
		local Int is cls: Slab:classForSize(totalBytes: 16 + req);
		if { cls >= 0 } then {
			local Int is sh: Slab:allocSlot(cls: cls);
			Mem:storeI32(ptr: sh, byteOffset: 0, val: 1);
			Mem:storeI32(ptr: sh, byteOffset: 4, val: ((cls + 1) << 16) | extraFlags);
			Mem:storeI64(ptr: sh, byteOffset: 8, val: destroyFn);
			return sh + 16;
		}
		local Int is h: Heap:allocMem(bytes: 16 + req);
		Mem:storeI32(ptr: h, byteOffset: 0, val: 1);
		Mem:storeI32(ptr: h, byteOffset: 4, val: extraFlags);
		Mem:storeI64(ptr: h, byteOffset: 8, val: destroyFn);
		return h + 16;
	}

	Function of Int is allocObj(Int is size, Int is destroyFn){
		return :allocObjWithFlags(size: size, destroyFn: destroyFn, extraFlags: 0);
	}

	Function of Int is allocObjAcyclic(Int is size, Int is destroyFn){
		return :allocObjWithFlags(size: size, destroyFn: destroyFn, extraFlags: 16);
	}

	Function of Int is retain(Int is objAddr){
		if { objAddr == 0 } then { return 0; }
		local Int is h: objAddr - 16;
		if { Mem:loadI64(ptr: h, byteOffset: 8) == 73083690742142 } then {
			Mem:panic(msg: 'arc: retain of already-freed object');
		}
		if { !base:sysinternal:Mem:isMultithreaded() } then {
			local Int is sf0: Mem:loadI32(ptr: h, byteOffset: 4);
			if { (sf0 & 1) != 0 } then { return objAddr; }
			Mem:storeI32(ptr: h, byteOffset: 0, val: Mem:loadI32(ptr: h, byteOffset: 0) + 1);
			if { (sf0 & 16) == 0 } then {
				local Int is st0: base:sysinternal:Mem:arcPruneStateAddr();
				if { Mem:loadI64(ptr: st0, byteOffset: 56) != 0 } then {
					:recordPruneRescue(st: st0, objAddr: objAddr);
				}
			}
			return objAddr;
		}
		local Int is sf: Mem:atomicLoadI32(addr: h + 4);
		if { (sf & 1) != 0 } then { return objAddr; }
		Mem:atomicAddI32(addr: h, delta: 1);
		if { (sf & 16) == 0 } then {
			local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
			if { Mem:atomicLoadI64(addr: st + 56) != 0 } then {
				:recordPruneRescue(st: st, objAddr: objAddr);
			}
		}
		return objAddr;
	}

	local Function of Boolean is trySetImmortalBit(Int is h){
		if { !base:sysinternal:Mem:isMultithreaded() } then {
			local Int is sf0: Mem:loadI32(ptr: h, byteOffset: 4);
			if { (sf0 & 1) != 0 } then { return false; }
			Mem:storeI32(ptr: h, byteOffset: 4, val: sf0 | 1);
			return true;
		}
		local Int is hdr: Mem:atomicLoadI64(addr: h);
		local Int is sf: (hdr >> 32) & 4294967295;
		while { (sf & 1) == 0 } {
			if { Mem:atomicCasI64(addr: h, expected: hdr, desired: hdr | 4294967296) } then { return true; }
			hdr: Mem:atomicLoadI64(addr: h);
			sf: (hdr >> 32) & 4294967295;
		}
		return false;
	}

	local Function is runDestroyHook(Int is h, Int is objAddr, Int is d){
		if { d == 0 } then { return; }
		# Prevent re-entrant destruction if the destructor (or a closure
		# inside it) temporarily retains and releases `self` while `rc == 0`.
		:trySetImmortalBit(h: h);
		local Int is prevPhase: Mem:tlsGetI64(slot: 16);
		Mem:tlsSetI64(slot: 16, val: 0);
		Mem:callDestroy(fnPtr: d, objPtr: objAddr);
		Mem:tlsSetI64(slot: 16, val: prevPhase);
	}

	Function is destroyObj(Int is objAddr){
		local Int is h: objAddr - 16;
		local Int is d: Mem:loadI64(ptr: h, byteOffset: 8);
		if { d == 73083690742142 } then {
			Mem:panic(msg: 'arc: destroyObj of already-freed object');
		}
		:trySetImmortalBit(h: h);
		local Boolean is mt: base:sysinternal:Mem:isMultithreaded();
		local Int is sf0: if({ mt }, { Mem:atomicLoadI32(addr: h + 4) }, { Mem:loadI32(ptr: h, byteOffset: 4) });
		if { (sf0 & 40) != 0 } then {
			:removePossibleRoot(objAddr: objAddr);
		}
		Mem:storeI64(ptr: h, byteOffset: 8, val: 0);
		:runDestroyHook(h: h, objAddr: objAddr, d: d);
		local Int is sf2: if({ base:sysinternal:Mem:isMultithreaded() }, { Mem:atomicLoadI32(addr: h + 4) }, { Mem:loadI32(ptr: h, byteOffset: 4) });
		if { (sf2 & 4) != 0 } then { return; }
		local Int is slen: sf2 >> 16;
		if { slen != 0 } then {
			:freeOrQuarantine(ptr: h, kind: 0);
			return;
		}
		:freeOrQuarantine(ptr: h, kind: 1);
	}

	Function is release(Int is objAddr){
		if { objAddr == 0 } then { return; }
		local Int is h: objAddr - 16;
		if { Mem:loadI64(ptr: h, byteOffset: 8) == 73083690742142 } then {
			Mem:panic(msg: 'arc: release of already-freed object');
		}
		if { !base:sysinternal:Mem:isMultithreaded() } then {
			local Int is sf0: Mem:loadI32(ptr: h, byteOffset: 4);
			if { (sf0 & 1) != 0 } then { return; }
			local Int is rc0: Mem:loadI32(ptr: h, byteOffset: 0);
			if { rc0 == 0 } then {
				Mem:storeI32(ptr: h, byteOffset: 4, val: sf0 | 1);
				local Int is d00: Mem:loadI64(ptr: h, byteOffset: 8);
				Mem:storeI64(ptr: h, byteOffset: 8, val: 0);
				:runDestroyHook(h: h, objAddr: objAddr, d: d00);
				return;
			}
			if { rc0 == 1 } then {
				Mem:storeI32(ptr: h, byteOffset: 0, val: 0);
				:destroyObj(objAddr: objAddr);
				return;
			}
			Mem:storeI32(ptr: h, byteOffset: 0, val: rc0 - 1);
			return;
		}
		local Int is sf: Mem:atomicLoadI32(addr: h + 4);
		if { (sf & 1) != 0 } then { return; }
		local Int is rc: Mem:atomicLoadI32(addr: h);
		if { rc == 0 } then {
			if { :trySetImmortalBit(h: h) } then {
				local Int is d0: Mem:loadI64(ptr: h, byteOffset: 8);
				Mem:storeI64(ptr: h, byteOffset: 8, val: 0);
				:runDestroyHook(h: h, objAddr: objAddr, d: d0);
			}
			return;
		}
		local Int is old: Mem:atomicSubI32(addr: h, delta: 1);
		if { old == 1 } then {
			:destroyObj(objAddr: objAddr);
		}
	}

	Function is threadCleanup(){
		:flushTlsRoots(st: base:sysinternal:Mem:arcPruneStateAddr());
		Slab:threadCleanup();
	}

	Function of Int is hashAddr(Int is addr){
		local Int is h: (addr >> 4) ^ (addr >> 16);
		h: (h ^ (h >> 24)) * 1099511628211;
		return h ^ (h >> 32);
	}

	Function is lockWord(Int is lockAddr, String is timeoutMsg){
		if { Mem:atomicCasI64(addr: lockAddr, expected: 0, desired: 1) } then { return; }
		local Int is spins: 0;
		while { spins < 256 } {
			if { Mem:atomicLoadI64(addr: lockAddr) == 0 && Mem:atomicCasI64(addr: lockAddr, expected: 0, desired: 1) } then {
				return;
			}
			spins: spins + 1;
		}
		local Int is waits: 0;
		local Int is total: 0;
		while { waits < 1000 && total < 100000 } {
			local Int is cur: Mem:atomicLoadI64(addr: lockAddr);
			if { cur == 0 } then {
				if { Mem:atomicCasI64(addr: lockAddr, expected: 0, desired: 2) } then { return; }
				waits: 0;
			} else {
				if { cur == 1 } then {
					Mem:atomicCasI64(addr: lockAddr, expected: 1, desired: 2);
				}
				base:sysinternal:Mem:waitWord(addr: lockAddr, expected: 2, timeoutMs: 10);
				local Int is rspins: 0;
				while { rspins < 64 } {
					if { Mem:atomicLoadI64(addr: lockAddr) == 0 && Mem:atomicCasI64(addr: lockAddr, expected: 0, desired: 2) } then {
						return;
					}
					rspins: rspins + 1;
				}
				if { Mem:atomicLoadI64(addr: lockAddr) == 0 } then {
					waits: 0;
				} else {
					waits: waits + 1;
				}
			}
			total: total + 1;
		}
		Mem:panic(msg: timeoutMsg);
	}

	Function is unlockWord(Int is lockAddr){
		if { Mem:atomicCasI64(addr: lockAddr, expected: 1, desired: 0) } then { return; }
		if { Mem:atomicLoadI64(addr: lockAddr) != 0 } then {
			Mem:atomicStoreI64(addr: lockAddr, val: 0);
			base:sysinternal:Mem:wakeWord(addr: lockAddr);
		}
	}

	Function is lockRoots(Int is st){
		if { !base:sysinternal:Mem:isMultithreaded() } then { return; }
		:lockWord(lockAddr: st + 24, timeoutMsg: 'lock timeout (>10s): Arc.roots');
	}

	Function is unlockRoots(Int is st){
		if { Mem:loadI64(ptr: st, byteOffset: 24) != 0 } then {
			:unlockWord(lockAddr: st + 24);
		}
	}

	Function is rootsGrow(Int is st){
		local Int is oldBuf: Mem:loadI64(ptr: st, byteOffset: 0);
		local Int is oldCap: Mem:loadI64(ptr: st, byteOffset: 16);
		local Int is live: 0;
		if { oldBuf != 0 } then {
			local Int is ci: 0;
			while { ci < oldCap } {
				if { Mem:loadI64(ptr: oldBuf, byteOffset: ci * 8) > 1 } then {
					live: live + 1;
				}
				ci: ci + 1;
			}
		}
		local Int is newCap: if({ oldCap == 0 }, { 64 }, {
			if({ live * 10 >= oldCap * 4 }, { oldCap * 2 }, { oldCap })
		});
		local Int is newBuf: Heap:allocMem(bytes: newCap * 8);
		Mem:set(dst: newBuf, byteVal: 0, bytes: newCap * 8);
		local Int is newMask: newCap - 1;
		local Int is newUsed: 0;
		if { oldBuf != 0 } then {
			local Int is i: 0;
			while { i < oldCap } {
				local Int is v: Mem:loadI64(ptr: oldBuf, byteOffset: i * 8);
				if { v > 1 } then {
					local Int is idx: :hashAddr(addr: v) & newMask;
					while { Mem:loadI64(ptr: newBuf, byteOffset: idx * 8) != 0 } {
						idx: (idx + 1) & newMask;
					}
					Mem:storeI64(ptr: newBuf, byteOffset: idx * 8, val: v);
					newUsed: newUsed + 1;
				}
				i: i + 1;
			}
			Heap:freeMem(ptr: oldBuf);
		}
		Mem:storeI64(ptr: st, byteOffset: 0, val: newBuf);
		Mem:storeI64(ptr: st, byteOffset: 8, val: newUsed);
		Mem:storeI64(ptr: st, byteOffset: 16, val: newCap);
	}

	local Function of Int is ensureStripes(Int is st){
		local Int is sp: Mem:atomicLoadI64(addr: st);
		if { sp != 0 } then { return sp; }
		:lockRoots(st: st);
		sp: Mem:loadI64(ptr: st, byteOffset: 0);
		if { sp == 0 } then {
			sp: Heap:allocMem(bytes: 1600);
			Mem:set(dst: sp, byteVal: 0, bytes: 1600);
			Mem:atomicStoreI64(addr: st, val: sp);
		}
		:unlockRoots(st: st);
		return sp;
	}

	local Function is lockExt(Int is lockAddr){
		:lockWord(lockAddr: lockAddr, timeoutMsg: 'lock timeout (>10s): Arc.quarantine');
	}

	local Function is unlockExt(Int is lockAddr){
		:unlockWord(lockAddr: lockAddr);
	}

	local Function is quarantinePush(Int is ext, Int is ptr, Int is kind){
		:lockExt(lockAddr: ext + 8);
		local Int is lc: Mem:loadI64(ptr: ext, byteOffset: 24);
		local Int is len: lc & 4294967295;
		local Int is cap: (lc >> 32) & 4294967295;
		local Int is buf: Mem:loadI64(ptr: ext, byteOffset: 16);
		if { len >= cap } then {
			local Int is newCap: if({ cap == 0 }, { 64 }, { cap * 2 });
			local Int is newBuf: Heap:allocMem(bytes: newCap * 16);
			if { buf != 0 && len > 0 } then {
				Mem:copy(dst: newBuf, src: buf, bytes: len * 16);
				Heap:freeMem(ptr: buf);
			}
			buf: newBuf;
			cap: newCap;
			Mem:storeI64(ptr: ext, byteOffset: 16, val: buf);
		}
		Mem:storeI64(ptr: buf, byteOffset: len * 16, val: ptr);
		Mem:storeI64(ptr: buf, byteOffset: len * 16 + 8, val: kind);
		Mem:storeI64(ptr: ext, byteOffset: 24, val: (cap << 32) | (len + 1));
		:unlockExt(lockAddr: ext + 8);
	}

	Function is freeOrQuarantine(Int is ptr, Int is kind){
		if { ptr == 0 } then { return; }
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		if { !base:sysinternal:Mem:isMultithreaded() && Mem:loadI64(ptr: st, byteOffset: 56) == 0 } then {
			if { kind == 0 } then {
				Slab:freeSlot(slotAddr: ptr);
			} else {
				Heap:freeMem(ptr: ptr);
			}
			return;
		}
		local Int is sp: :ensureStripes(st: st);
		local Int is ext: sp + 512;
		if { Mem:atomicLoadI64(addr: st + 56) != 0 } then {
			:quarantinePush(ext: ext, ptr: ptr, kind: kind);
			return;
		}
		local Int is tid: Mem:tlsGetI64(slot: 14);
		local Int is inFreeSlot: ext + 64 + ((tid >> 12) & 15) * 64;
		Mem:atomicAddI64(addr: inFreeSlot, delta: 1);
		if { Mem:atomicLoadI64(addr: st + 56) != 0 } then {
			Mem:atomicAddI64(addr: inFreeSlot, delta: -1);
			:quarantinePush(ext: ext, ptr: ptr, kind: kind);
			return;
		}
		if { kind == 0 } then {
			Slab:freeSlot(slotAddr: ptr);
		} else {
			Heap:freeMem(ptr: ptr);
		}
		Mem:atomicAddI64(addr: inFreeSlot, delta: -1);
	}

	local Function is freeQuarantinedList(Int is qBuf, Int is qLen){
		if { qBuf == 0 } then { return; }
		local Int is qi: 0;
		while { qi < qLen } {
			local Int is qp: Mem:loadI64(ptr: qBuf, byteOffset: qi * 16);
			local Int is qk: Mem:loadI64(ptr: qBuf, byteOffset: qi * 16 + 8);
			:freeOrQuarantine(ptr: qp, kind: qk);
			qi: qi + 1;
		}
		Heap:freeMem(ptr: qBuf);
	}

	Function is recordPruneRescue(Int is st, Int is objAddr){
		local Int is sp: Mem:atomicLoadI64(addr: st);
		if { sp == 0 } then { return; }
		local Int is ext: sp + 512;
		:lockExt(lockAddr: ext + 32);
		local Int is lc: Mem:loadI64(ptr: ext, byteOffset: 48);
		local Int is len: lc & 4294967295;
		local Int is cap: (lc >> 32) & 4294967295;
		local Int is buf: Mem:loadI64(ptr: ext, byteOffset: 40);
		if { len >= cap } then {
			local Int is newCap: if({ cap == 0 }, { 64 }, { cap * 2 });
			local Int is newBuf: Heap:allocMem(bytes: newCap * 8);
			if { buf != 0 && len > 0 } then {
				Mem:copy(dst: newBuf, src: buf, bytes: len * 8);
				Heap:freeMem(ptr: buf);
			}
			buf: newBuf;
			cap: newCap;
			Mem:storeI64(ptr: ext, byteOffset: 40, val: buf);
		}
		Mem:storeI64(ptr: buf, byteOffset: len * 8, val: objAddr);
		Mem:storeI64(ptr: ext, byteOffset: 48, val: (cap << 32) | (len + 1));
		:unlockExt(lockAddr: ext + 32);
	}

	local Function is applyPruneRescues(Int is st, Int is ext, Int is ctx){
		:lockExt(lockAddr: ext + 32);
		local Int is rBuf: Mem:loadI64(ptr: ext, byteOffset: 40);
		local Int is rLen: Mem:loadI64(ptr: ext, byteOffset: 48) & 4294967295;
		Mem:storeI64(ptr: ext, byteOffset: 40, val: 0);
		Mem:storeI64(ptr: ext, byteOffset: 48, val: 0);
		:unlockExt(lockAddr: ext + 32);
		if { rBuf == 0 } then { return; }
		Mem:storeI64(ptr: ctx, byteOffset: 0, val: 2);
		local Int is mBuf: Mem:loadI64(ptr: ctx, byteOffset: 8);
		local Int is ri: 0;
		while { ri < rLen } {
			local Int is robj: Mem:loadI64(ptr: rBuf, byteOffset: ri * 8);
			local Int is idx: :ctxMapFind(ctx: ctx, objAddr: robj);
			if { idx >= 0 && Mem:loadI64(ptr: mBuf, byteOffset: idx * 32 + 16) == 1 } then {
				Mem:storeI64(ptr: mBuf, byteOffset: idx * 32 + 16, val: 2);
				:ctxPushWork(ctx: ctx, objAddr: robj);
			}
			ri: ri + 1;
		}
		Heap:freeMem(ptr: rBuf);
		:drainPruneWorklist(st: st, ctx: ctx);
	}

	local Function is clearPruneRescues(Int is ext){
		:lockExt(lockAddr: ext + 32);
		local Int is rBuf: Mem:loadI64(ptr: ext, byteOffset: 40);
		Mem:storeI64(ptr: ext, byteOffset: 40, val: 0);
		Mem:storeI64(ptr: ext, byteOffset: 48, val: 0);
		:unlockExt(lockAddr: ext + 32);
		if { rBuf != 0 } then { Heap:freeMem(ptr: rBuf); }
	}

	local Function of Int is stripeFor(Int is stripes, Int is objAddr){
		return stripes + (:hashAddr(addr: objAddr) & 15) * 32;
	}

	local Function is insertStripeEntryLocked(Int is st, Int is stripe, Int is objAddr){
		local Int is used: Mem:loadI64(ptr: stripe, byteOffset: 8);
		local Int is cap: Mem:loadI64(ptr: stripe, byteOffset: 16);
		if { cap == 0 || used * 10 >= cap * 6 } then {
			:rootsGrow(st: stripe);
			used: Mem:loadI64(ptr: stripe, byteOffset: 8);
			cap: Mem:loadI64(ptr: stripe, byteOffset: 16);
		}
		local Int is buf: Mem:loadI64(ptr: stripe, byteOffset: 0);
		local Int is mask: cap - 1;
		local Int is idx: :hashAddr(addr: objAddr) & mask;
		local Int is firstTomb: -1;
		local Boolean is done: false;
		while { !done } {
			local Int is slot: Mem:loadI64(ptr: buf, byteOffset: idx * 8);
			if { slot == objAddr } then {
				done: true;
			} else {
				if { slot == 0 } then {
					if { firstTomb >= 0 } then {
						Mem:storeI64(ptr: buf, byteOffset: firstTomb * 8, val: objAddr);
					} else {
						Mem:storeI64(ptr: buf, byteOffset: idx * 8, val: objAddr);
						Mem:storeI64(ptr: stripe, byteOffset: 8, val: used + 1);
					}
					Mem:atomicAddI64(addr: st + 8, delta: 1);
					done: true;
				} else {
					if { slot == 1 && firstTomb < 0 } then {
						firstTomb: idx;
					}
					idx: (idx + 1) & mask;
				}
			}
		}
	}

	local Function of Boolean is trySetFlagBit8(Int is h){
		local Int is hdr: Mem:atomicLoadI64(addr: h);
		local Int is rc: hdr & 4294967295;
		local Int is sf: (hdr >> 32) & 4294967295;
		while { rc > 0 && (sf & 61) == 0 } {
			if { Mem:atomicCasI64(addr: h, expected: hdr, desired: hdr | 34359738368) } then { return true; }
			hdr: Mem:atomicLoadI64(addr: h);
			rc: hdr & 4294967295;
			sf: (hdr >> 32) & 4294967295;
		}
		return false;
	}

	local Function of Boolean is trySetTlsRootBits(Int is h){
		local Int is hdr: Mem:atomicLoadI64(addr: h);
		local Int is rc: hdr & 4294967295;
		local Int is sf: (hdr >> 32) & 4294967295;
		while { rc > 0 && (sf & 61) == 0 } {
			if { Mem:atomicCasI64(addr: h, expected: hdr, desired: hdr | 171798691840) } then { return true; }
			hdr: Mem:atomicLoadI64(addr: h);
			rc: hdr & 4294967295;
			sf: (hdr >> 32) & 4294967295;
		}
		return false;
	}

	local Function of Boolean is tryClearTlsRootBits(Int is h){
		local Int is hdr: Mem:atomicLoadI64(addr: h);
		local Int is sf: (hdr >> 32) & 4294967295;
		while { (sf & 32) != 0 } {
			if { Mem:atomicCasI64(addr: h, expected: hdr, desired: hdr & (-171798691841)) } then { return true; }
			hdr: Mem:atomicLoadI64(addr: h);
			sf: (hdr >> 32) & 4294967295;
		}
		return false;
	}

	local Function of Boolean is trySwapTlsToStripe(Int is h){
		local Int is hdr: Mem:atomicLoadI64(addr: h);
		local Int is rc: hdr & 4294967295;
		local Int is sf: (hdr >> 32) & 4294967295;
		while { rc > 0 && (sf & 32) != 0 && (sf & 21) == 0 } {
			local Int is desired: (hdr & (-137438953473)) | 34359738368;
			if { Mem:atomicCasI64(addr: h, expected: hdr, desired: desired) } then { return true; }
			hdr: Mem:atomicLoadI64(addr: h);
			rc: hdr & 4294967295;
			sf: (hdr >> 32) & 4294967295;
		}
		return false;
	}

	local Function of Boolean is tryClearFlagBit8(Int is h){
		local Int is hdr: Mem:atomicLoadI64(addr: h);
		local Int is sf: (hdr >> 32) & 4294967295;
		while { (sf & 40) != 0 } {
			if { Mem:atomicCasI64(addr: h, expected: hdr, desired: hdr & (-171798691841)) } then { return true; }
			hdr: Mem:atomicLoadI64(addr: h);
			sf: (hdr >> 32) & 4294967295;
		}
		return false;
	}

	local Function is insertPossibleRootStripeLocked(Int is st, Int is stripe, Int is objAddr){
		local Int is h: objAddr - 16;
		local Int is df: Mem:loadI64(ptr: h, byteOffset: 8);
		if { df == 0 || df == 73083690742142 } then { return; }
		if { !:trySetFlagBit8(h: h) } then { return; }
		:insertStripeEntryLocked(st: st, stripe: stripe, objAddr: objAddr);
	}

	local Function is flushTlsObjToStripe(Int is st, Int is objAddr, Boolean is checkAutoPrune){
		local Int is stripes: :ensureStripes(st: st);
		local Int is stripe: :stripeFor(stripes: stripes, objAddr: objAddr);
		local Int is h: objAddr - 16;
		:lockRoots(st: stripe);
		local Int is df: Mem:loadI64(ptr: h, byteOffset: 8);
		if { df != 0 && df != 73083690742142 && :trySwapTlsToStripe(h: h) } then {
			:insertStripeEntryLocked(st: st, stripe: stripe, objAddr: objAddr);
		}
		:unlockRoots(st: stripe);
		if { checkAutoPrune } then {
			:maybeAutoPrune(st: st);
		}
	}

	local Function is flushTlsRoots(Int is st){
		local Int is myState: Mem:tlsGetI64(slot: 14);
		if { myState == 0 } then { return; }
		local Int is cache: myState + 512;
		local Int is i: 0;
		while { i < 256 } {
			local Int is obj: Mem:loadI64(ptr: cache, byteOffset: i * 8);
			if { obj != 0 } then {
				Mem:storeI64(ptr: cache, byteOffset: i * 8, val: 0);
				:flushTlsObjToStripe(st: st, objAddr: obj, checkAutoPrune: false);
			}
			i: i + 1;
		}
	}

	Function is setAutoPrune(Boolean is enabled, Int is threshold){
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		local Int is baseT: if({ threshold > 0 }, { threshold }, { 4096 });
		if { baseT > 1073741823 } then { baseT: 1073741823; }
		local Int is disBit: if({ enabled }, { 0 }, { 4611686018427387904 });
		:lockRoots(st: st);
		Mem:atomicStoreI64(addr: st + 16, val: disBit | (baseT << 32) | baseT);
		:unlockRoots(st: st);
	}

	Function of Int is pendingPossibleRoots(){
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		:flushTlsRoots(st: st);
		local Int is n: Mem:atomicLoadI64(addr: st + 8);
		return if({ n > 0 }, { n }, { 0 });
	}

	local Function is updateAutoPrunePacing(Int is st, Int is visited, Int is reclaimed){
		if { visited <= 0 } then { return; }
		:lockRoots(st: st);
		local Int is cfg: Mem:loadI64(ptr: st, byteOffset: 16);
		local Int is disBit: cfg & 4611686018427387904;
		local Int is baseT: (cfg >> 32) & 1073741823;
		if { baseT == 0 } then { baseT: 4096; }
		local Int is live: visited - reclaimed;
		if { live < 0 } then { live: 0; }
		local Int is nextT: baseT + live;
		if { nextT > 2147483647 } then { nextT: 2147483647; }
		Mem:atomicStoreI64(addr: st + 16, val: disBit | (baseT << 32) | nextT);
		:unlockRoots(st: st);
	}

	local Function is maybeAutoPrune(Int is st){
		local Int is cfg: Mem:atomicLoadI64(addr: st + 16);
		if { (cfg & 4611686018427387904) != 0 } then { return; }
		local Int is thresh: cfg & 4294967295;
		if { thresh == 0 } then { thresh: 4096; }
		if { Mem:atomicLoadI64(addr: st + 8) >= thresh && Mem:atomicLoadI64(addr: st + 56) == 0 } then {
			:prune();
		}
	}

	Function is addPossibleRoot(Int is objAddr){
		if { objAddr == 0 } then { return; }
		local Int is h: objAddr - 16;
		local Int is df0: Mem:loadI64(ptr: h, byteOffset: 8);
		if { df0 == 0 || df0 == 73083690742142 } then { return; }
		local Int is myState: Mem:tlsGetI64(slot: 14);
		if { myState != 0 } then {
			local Int is sf: Mem:atomicLoadI32(addr: h + 4);
			if { (sf & 61) != 0 } then { return; }
			if { (sf >> 16) != 0 } then {
				local Int is slab: h & (-65536);
				if { Mem:loadI64(ptr: slab, byteOffset: 16) == myState } then {
					local Int is slotOff: (:hashAddr(addr: objAddr) & 255) * 8;
					local Int is cache: myState + 512;
					local Int is old: Mem:loadI64(ptr: cache, byteOffset: slotOff);
					if { !:trySetTlsRootBits(h: h) } then { return; }
					Mem:storeI64(ptr: cache, byteOffset: slotOff, val: objAddr);
					if { old != 0 && old != objAddr } then {
						:flushTlsObjToStripe(st: base:sysinternal:Mem:arcPruneStateAddr(), objAddr: old, checkAutoPrune: true);
					}
					return;
				}
			}
		}
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		local Int is stripes: :ensureStripes(st: st);
		local Int is stripe: :stripeFor(stripes: stripes, objAddr: objAddr);
		:lockRoots(st: stripe);
		:insertPossibleRootStripeLocked(st: st, stripe: stripe, objAddr: objAddr);
		:unlockRoots(st: stripe);
		:maybeAutoPrune(st: st);
	}

	local Function is requeueUncollectedRoots(Int is st, Int is mBuf, Int is mCap){
		local Int is stripes: :ensureStripes(st: st);
		local Int is mi: 0;
		while { mi < mCap } {
			local Int is dk: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32);
			if { dk != 0 && Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 16) == 1 } then {
				local Int is expectedRc: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 24);
				local Int is dh: dk - 16;
				local Int is hdr64: Mem:atomicLoadI64(addr: dh);
				local Int is curRc: hdr64 & 4294967295;
				local Int is curSf: (hdr64 >> 32) & 4294967295;
				if { curRc > 0 && curRc == expectedRc && (curSf & 29) == 0 && Mem:loadI64(ptr: dh, byteOffset: 8) != 73083690742142 } then {
					if { Mem:atomicCasI64(addr: dh, expected: hdr64, desired: hdr64 + 1) } then {
						local Int is stripe: :stripeFor(stripes: stripes, objAddr: dk);
						:lockRoots(st: stripe);
						:insertPossibleRootStripeLocked(st: st, stripe: stripe, objAddr: dk);
						:unlockRoots(st: stripe);
						local Int is oldRc: Mem:atomicSubI32(addr: dh, delta: 1);
						if { oldRc == 1 } then {
							:destroyObj(objAddr: dk);
						}
					}
				}
			}
			mi: mi + 1;
		}
	}

	Function is removePossibleRoot(Int is objAddr){
		if { objAddr == 0 } then { return; }
		local Int is myState: Mem:tlsGetI64(slot: 14);
		if { myState != 0 } then {
			local Int is slotOff: (:hashAddr(addr: objAddr) & 255) * 8;
			local Int is cache: myState + 512;
			if { Mem:loadI64(ptr: cache, byteOffset: slotOff) == objAddr } then {
				Mem:storeI64(ptr: cache, byteOffset: slotOff, val: 0);
				if { :tryClearTlsRootBits(h: objAddr - 16) } then {
					return;
				}
			}
		}
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		local Int is stripes: Mem:atomicLoadI64(addr: st);
		if { stripes == 0 } then { return; }
		local Int is stripe: :stripeFor(stripes: stripes, objAddr: objAddr);
		local Int is h: objAddr - 16;
		:lockRoots(st: stripe);
		if { !:tryClearFlagBit8(h: h) } then {
			:unlockRoots(st: stripe);
			return;
		}
		local Int is buf: Mem:loadI64(ptr: stripe, byteOffset: 0);
		local Int is cap: Mem:loadI64(ptr: stripe, byteOffset: 16);
		if { buf != 0 && cap > 0 } then {
			local Int is mask: cap - 1;
			local Int is idx: :hashAddr(addr: objAddr) & mask;
			local Int is probes: 0;
			local Boolean is done: false;
			while { !done && probes < cap } {
				local Int is slot: Mem:loadI64(ptr: buf, byteOffset: idx * 8);
				if { slot == objAddr } then {
					Mem:storeI64(ptr: buf, byteOffset: idx * 8, val: 1);
					Mem:atomicAddI64(addr: st + 8, delta: -1);
					done: true;
				} else {
					if { slot == 0 } then {
						done: true;
					} else {
						idx: (idx + 1) & mask;
						probes: probes + 1;
					}
				}
			}
		}
		:unlockRoots(st: stripe);
	}

	local Function of Int is visitCapOf(Int is st){
		return Mem:loadI64(ptr: st, byteOffset: 40) & 4294967295;
	}

	Function is setCycleWarning(Boolean is enabled){
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		:lockRoots(st: st);
		local Int is cur: Mem:loadI64(ptr: st, byteOffset: 40);
		local Int is mode: if({ enabled }, { 2 }, { 1 });
		Mem:storeI64(ptr: st, byteOffset: 40, val: (cur & 4294967295) | (mode << 32));
		:unlockRoots(st: st);
	}

	local Function of Boolean is isCycleWarningEnabled(Int is st){
		return ((Mem:loadI64(ptr: st, byteOffset: 40) >> 32) & 3) == 2;
	}

	Function is ensureVisitMap(Int is st){
		if { Mem:atomicLoadI64(addr: st + 32) != 0 } then { return; }
		:lockRoots(st: st);
		if { Mem:atomicLoadI64(addr: st + 32) != 0 } then {
			:unlockRoots(st: st);
			return;
		}
		local Int is regAddr: base:sysinternal:Mem:visitRegistryAddr();
		local Int is regCount: base:sysinternal:Mem:visitRegistryCount();
		local Int is cap: 16;
		while { cap < regCount * 2 } {
			cap: cap * 2;
		}
		local Int is tbl: Heap:allocMem(bytes: cap * 16 + 512);
		Mem:set(dst: tbl, byteVal: 0, bytes: cap * 16 + 512);
		local Int is mask: cap - 1;
		local Int is i: 0;
		while { i < regCount } {
			local Int is dfn: Mem:loadI64(ptr: regAddr, byteOffset: i * 16);
			local Int is vfn: Mem:loadI64(ptr: regAddr, byteOffset: i * 16 + 8);
			if { dfn != 0 && vfn != 0 } then {
				local Int is idx: :hashAddr(addr: dfn) & mask;
				while { Mem:loadI64(ptr: tbl, byteOffset: idx * 16) != 0 } {
					idx: (idx + 1) & mask;
				}
				Mem:storeI64(ptr: tbl, byteOffset: idx * 16, val: dfn);
				Mem:storeI64(ptr: tbl, byteOffset: idx * 16 + 8, val: vfn);
			}
			i: i + 1;
		}
		local Int is prev40: Mem:loadI64(ptr: st, byteOffset: 40);
		Mem:storeI64(ptr: st, byteOffset: 40, val: (prev40 & -4294967296) | cap);
		Mem:atomicStoreI64(addr: st + 32, val: tbl);
		:unlockRoots(st: st);
	}

	Function of Int is lookupVisitFn(Int is st, Int is destroyFn){
		if { destroyFn == 0 } then { return 0; }
		:ensureVisitMap(st: st);
		local Int is tbl: Mem:loadI64(ptr: st, byteOffset: 32);
		local Int is cap: :visitCapOf(st: st);
		if { tbl == 0 || cap == 0 } then { return 0; }
		local Int is mask: cap - 1;
		local Int is idx: :hashAddr(addr: destroyFn) & mask;
		local Int is probes: 0;
		while { probes < cap } {
			local Int is k: Mem:loadI64(ptr: tbl, byteOffset: idx * 16);
			if { k == destroyFn } then {
				return Mem:loadI64(ptr: tbl, byteOffset: idx * 16 + 8);
			}
			if { k == 0 } then { return 0; }
			idx: (idx + 1) & mask;
			probes: probes + 1;
		}
		return 0;
	}

	Function is visitByDestroy(Int is destroyFn, Int is envAddr, Int is cbAddr){
		if { destroyFn == 0 || envAddr == 0 || cbAddr == 0 } then { return; }
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		local Int is vfn: :lookupVisitFn(st: st, destroyFn: destroyFn);
		if { vfn != 0 } then {
			base:sysinternal:Mem:callVisit(fnPtr: vfn, objPtr: envAddr, cbPtr: cbAddr);
		}
	}

	Function is ctxPushWork(Int is ctx, Int is objAddr){
		local Int is wLen: Mem:loadI64(ptr: ctx, byteOffset: 40);
		local Int is wCap: Mem:loadI64(ptr: ctx, byteOffset: 48);
		local Int is wBuf: Mem:loadI64(ptr: ctx, byteOffset: 32);
		if { wLen >= wCap } then {
			local Int is nCap: if({ wCap == 0 }, { 64 }, { wCap * 2 });
			local Int is nBuf: Heap:allocMem(bytes: nCap * 8);
			if { wBuf != 0 && wLen > 0 } then {
				Mem:copy(dst: nBuf, src: wBuf, bytes: wLen * 8);
				Heap:freeMem(ptr: wBuf);
			}
			wBuf: nBuf;
			Mem:storeI64(ptr: ctx, byteOffset: 32, val: nBuf);
			Mem:storeI64(ptr: ctx, byteOffset: 48, val: nCap);
		}
		Mem:storeI64(ptr: wBuf, byteOffset: wLen * 8, val: objAddr);
		Mem:storeI64(ptr: ctx, byteOffset: 40, val: wLen + 1);
	}

	Function is ctxMapGrow(Int is ctx){
		local Int is oldBuf: Mem:loadI64(ptr: ctx, byteOffset: 8);
		local Int is oldCap: Mem:loadI64(ptr: ctx, byteOffset: 24);
		local Int is newCap: if({ oldCap == 0 }, { 64 }, { oldCap * 2 });
		local Int is newBuf: Heap:allocMem(bytes: newCap * 32);
		Mem:set(dst: newBuf, byteVal: 0, bytes: newCap * 32);
		local Int is newMask: newCap - 1;
		if { oldBuf != 0 } then {
			local Int is i: 0;
			while { i < oldCap } {
				local Int is k: Mem:loadI64(ptr: oldBuf, byteOffset: i * 32);
				if { k != 0 } then {
					local Int is trc: Mem:loadI64(ptr: oldBuf, byteOffset: i * 32 + 8);
					local Int is sta: Mem:loadI64(ptr: oldBuf, byteOffset: i * 32 + 16);
					local Int is src: Mem:loadI64(ptr: oldBuf, byteOffset: i * 32 + 24);
					local Int is idx: :hashAddr(addr: k) & newMask;
					while { Mem:loadI64(ptr: newBuf, byteOffset: idx * 32) != 0 } {
						idx: (idx + 1) & newMask;
					}
					Mem:storeI64(ptr: newBuf, byteOffset: idx * 32, val: k);
					Mem:storeI64(ptr: newBuf, byteOffset: idx * 32 + 8, val: trc);
					Mem:storeI64(ptr: newBuf, byteOffset: idx * 32 + 16, val: sta);
					Mem:storeI64(ptr: newBuf, byteOffset: idx * 32 + 24, val: src);
				}
				i: i + 1;
			}
			Heap:freeMem(ptr: oldBuf);
		}
		Mem:storeI64(ptr: ctx, byteOffset: 8, val: newBuf);
		Mem:storeI64(ptr: ctx, byteOffset: 24, val: newCap);
	}

	Function of Int is ctxMapFind(Int is ctx, Int is objAddr){
		local Int is buf: Mem:loadI64(ptr: ctx, byteOffset: 8);
		local Int is cap: Mem:loadI64(ptr: ctx, byteOffset: 24);
		if { buf == 0 || cap == 0 } then { return -1; }
		local Int is mask: cap - 1;
		local Int is idx: :hashAddr(addr: objAddr) & mask;
		local Int is probes: 0;
		while { probes < cap } {
			local Int is k: Mem:loadI64(ptr: buf, byteOffset: idx * 32);
			if { k == objAddr } then { return idx; }
			if { k == 0 } then { return -1; }
			idx: (idx + 1) & mask;
			probes: probes + 1;
		}
		return -1;
	}

	Function of Int is ctxMapInsert(Int is ctx, Int is objAddr, Int is trialRc, Int is state, Int is snapRc){
		local Int is used: Mem:loadI64(ptr: ctx, byteOffset: 16);
		local Int is cap: Mem:loadI64(ptr: ctx, byteOffset: 24);
		if { cap == 0 || used * 10 >= cap * 6 } then {
			:ctxMapGrow(ctx: ctx);
			cap: Mem:loadI64(ptr: ctx, byteOffset: 24);
		}
		local Int is buf: Mem:loadI64(ptr: ctx, byteOffset: 8);
		local Int is mask: cap - 1;
		local Int is idx: :hashAddr(addr: objAddr) & mask;
		while { Mem:loadI64(ptr: buf, byteOffset: idx * 32) != 0 } {
			if { Mem:loadI64(ptr: buf, byteOffset: idx * 32) == objAddr } then {
				return idx;
			}
			idx: (idx + 1) & mask;
		}
		Mem:storeI64(ptr: buf, byteOffset: idx * 32, val: objAddr);
		Mem:storeI64(ptr: buf, byteOffset: idx * 32 + 8, val: trialRc);
		Mem:storeI64(ptr: buf, byteOffset: idx * 32 + 16, val: state);
		Mem:storeI64(ptr: buf, byteOffset: idx * 32 + 24, val: snapRc);
		Mem:storeI64(ptr: ctx, byteOffset: 16, val: used + 1);
		return idx;
	}

	Function is onVisitEdge(Int is childAddr){
		if { childAddr == 0 } then { return; }
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		local Int is ctx: Mem:loadI64(ptr: st, byteOffset: 48);
		if { ctx == 0 } then { return; }
		local Int is ch: childAddr - 16;
		local Int is cdf: Mem:loadI64(ptr: ch, byteOffset: 8);
		if { cdf == 0 || cdf == 73083690742142 } then { return; }
		local Int is sf: Mem:atomicLoadI32(addr: ch + 4);
		if { (sf & 21) != 0 } then { return; }
		local Int is rc: Mem:atomicLoadI32(addr: ch);
		if { rc <= 0 } then { return; }
		local Int is phase: Mem:loadI64(ptr: ctx, byteOffset: 0);
		if { phase == 1 } then {
			local Int is idx: :ctxMapFind(ctx: ctx, objAddr: childAddr);
			if { idx < 0 } then {
				:ctxMapInsert(ctx: ctx, objAddr: childAddr, trialRc: rc - 1, state: 1, snapRc: rc);
				:ctxPushWork(ctx: ctx, objAddr: childAddr);
			} else {
				local Int is buf: Mem:loadI64(ptr: ctx, byteOffset: 8);
				local Int is trc: Mem:loadI64(ptr: buf, byteOffset: idx * 32 + 8);
				Mem:storeI64(ptr: buf, byteOffset: idx * 32 + 8, val: trc - 1);
			}
			return;
		}
		if { phase == 2 } then {
			local Int is idx2: :ctxMapFind(ctx: ctx, objAddr: childAddr);
			if { idx2 >= 0 } then {
				local Int is buf2: Mem:loadI64(ptr: ctx, byteOffset: 8);
				if { Mem:loadI64(ptr: buf2, byteOffset: idx2 * 32 + 16) == 1 } then {
					Mem:storeI64(ptr: buf2, byteOffset: idx2 * 32 + 16, val: 2);
					:ctxPushWork(ctx: ctx, objAddr: childAddr);
				}
			}
			return;
		}
		if { phase == 3 } then {
			local Int is idx3: :ctxMapFind(ctx: ctx, objAddr: childAddr);
			if { idx3 >= 0 } then {
				local Int is buf3: Mem:loadI64(ptr: ctx, byteOffset: 8);
				if { Mem:loadI64(ptr: buf3, byteOffset: idx3 * 32 + 16) == 0 } then {
					Mem:storeI64(ptr: buf3, byteOffset: idx3 * 32 + 16, val: 1);
					:ctxPushWork(ctx: ctx, objAddr: childAddr);
				}
			}
		}
	}

	local Function is snapshotStripeLocked(Int is st, Int is stripe, Int is ctx){
		local Int is rootsBuf: Mem:loadI64(ptr: stripe, byteOffset: 0);
		local Int is rootsUsed: Mem:loadI64(ptr: stripe, byteOffset: 8);
		local Int is rootsCap: Mem:loadI64(ptr: stripe, byteOffset: 16);
		if { rootsBuf == 0 || rootsUsed <= 0 || rootsCap <= 0 } then { return; }
		local Int is drained: 0;
		local Int is ri: 0;
		while { ri < rootsCap } {
			local Int is obj: Mem:loadI64(ptr: rootsBuf, byteOffset: ri * 8);
			if { obj != 0 } then {
				Mem:storeI64(ptr: rootsBuf, byteOffset: ri * 8, val: 0);
				if { obj > 1 } then {
					drained: drained + 1;
					local Int is h: obj - 16;
					:tryClearFlagBit8(h: h);
					local Int is sf: Mem:atomicLoadI32(addr: h + 4);
					local Int is rc: Mem:atomicLoadI32(addr: h);
					local Int is df: Mem:loadI64(ptr: h, byteOffset: 8);
					if { (sf & 21) == 0 && rc > 0 && df != 73083690742142 && :ctxMapFind(ctx: ctx, objAddr: obj) < 0 } then {
						:ctxMapInsert(ctx: ctx, objAddr: obj, trialRc: rc, state: 1, snapRc: rc);
						:ctxPushWork(ctx: ctx, objAddr: obj);
					}
				}
			}
			ri: ri + 1;
		}
		Mem:storeI64(ptr: stripe, byteOffset: 8, val: 0);
		if { drained > 0 } then {
			Mem:atomicAddI64(addr: st + 8, delta: 0 - drained);
		}
	}

	local Function is snapshotPossibleRoots(Int is st, Int is ctx){
		local Int is stripes: Mem:atomicLoadI64(addr: st);
		if { stripes == 0 } then { return; }
		local Int is si: 0;
		while { si < 16 } {
			local Int is stripe: stripes + si * 32;
			:lockRoots(st: stripe);
			:snapshotStripeLocked(st: st, stripe: stripe, ctx: ctx);
			:unlockRoots(st: stripe);
			si: si + 1;
		}
	}

	local Function is drainPruneWorklist(Int is st, Int is ctx){
		while { Mem:loadI64(ptr: ctx, byteOffset: 40) > 0 } {
			local Int is wl: Mem:loadI64(ptr: ctx, byteOffset: 40) - 1;
			Mem:storeI64(ptr: ctx, byteOffset: 40, val: wl);
			local Int is cur: Mem:loadI64(ptr: Mem:loadI64(ptr: ctx, byteOffset: 32), byteOffset: wl * 8);
			local Int is dfn: Mem:loadI64(ptr: cur - 16, byteOffset: 8);
			if { dfn != 0 && dfn != 73083690742142 && Mem:atomicLoadI32(addr: cur - 16) > 0 } then {
				local Int is vfn: :lookupVisitFn(st: st, destroyFn: dfn);
				if { vfn != 0 } then {
					base:sysinternal:Mem:callVisitArc(fnPtr: vfn, objPtr: cur);
				}
			}
		}
	}

	local Function of Int is bufPutByte(Int is buf, Int is pos, Int is cap, Int is ch){
		if { pos >= cap } then { return pos; }
		Mem:storeByte(ptr: buf, byteOffset: pos, val: ch);
		return pos + 1;
	}

	local Function of Int is bufPutCstr(Int is buf, Int is pos, Int is cap, Int is cstrAddr){
		if { cstrAddr == 0 || cstrAddr < 4096 || pos >= cap } then { return pos; }
		local Int is n: Mem:cstrLen(cstrAddr: cstrAddr);
		local Int is rem: cap - pos;
		if { n > rem } then { n: rem; }
		if { n > 0 } then {
			Mem:copy(dst: buf + pos, src: cstrAddr, bytes: n);
		}
		return pos + n;
	}

	local Function of Int is bufPutUInt(Int is buf, Int is pos, Int is cap, Int is val){
		if { val <= 0 } then { return :bufPutByte(buf: buf, pos: pos, cap: cap, ch: 48); }
		local Int is tmp: Heap:allocMem(bytes: 32);
		local Int is len: 0;
		local Int is n: val;
		while { n > 0 && len < 24 } {
			local Int is d: n % 10;
			Mem:storeByte(ptr: tmp, byteOffset: len, val: 48 + d);
			n: n / 10;
			len: len + 1;
		}
		local Int is p: pos;
		while { len > 0 } {
			len: len - 1;
			p: :bufPutByte(buf: buf, pos: p, cap: cap, ch: Mem:loadByte(ptr: tmp, byteOffset: len));
		}
		Heap:freeMem(ptr: tmp);
		return p;
	}

	local Function of Int is bufPutWord4(Int is buf, Int is pos, Int is cap, Int is a, Int is b, Int is c, Int is d){
		local Int is p: :bufPutByte(buf: buf, pos: pos, cap: cap, ch: a);
		if { b != 0 } then { p: :bufPutByte(buf: buf, pos: p, cap: cap, ch: b); }
		if { c != 0 } then { p: :bufPutByte(buf: buf, pos: p, cap: cap, ch: c); }
		if { d != 0 } then { p: :bufPutByte(buf: buf, pos: p, cap: cap, ch: d); }
		return p;
	}

	local Function of Boolean is markWarnSignature(Int is st, Int is sig){
		:ensureVisitMap(st: st);
		local Int is tbl: Mem:loadI64(ptr: st, byteOffset: 32);
		local Int is vCap: :visitCapOf(st: st);
		if { tbl == 0 || vCap == 0 } then { return false; }
		local Int is dedup: tbl + vCap * 16;
		local Int is s: if({ sig == 0 }, { 1 }, { sig });
		local Int is idx: s & 63;
		local Int is probes: 0;
		while { probes < 64 } {
			local Int is cur: Mem:loadI64(ptr: dedup, byteOffset: idx * 8);
			if { cur == s } then { return false; }
			if { cur == 0 } then {
				Mem:storeI64(ptr: dedup, byteOffset: idx * 8, val: s);
				return true;
			}
			idx: (idx + 1) & 63;
			probes: probes + 1;
		}
		return false;
	}

	local Function is reportReclaimedCycle(Int is st, Int is deadObjs, Int is deadFns, Int is deadCount){
		if { deadCount <= 0 || !:isCycleWarningEnabled(st: st) } then { return; }
		local Int is grp: Heap:allocMem(bytes: 256);
		local Int is uniq: 0;
		local Int is sig: 0;
		local Boolean is overflow: false;
		local Int is i: 0;
		while { i < deadCount } {
			local Int is dfn: Mem:loadI64(ptr: deadFns, byteOffset: i * 8);
			local Int is obj: Mem:loadI64(ptr: deadObjs, byteOffset: i * 8);
			local Int is gi: 0;
			local Boolean is found: false;
			while { gi < uniq && !found } {
				if { Mem:loadI64(ptr: grp, byteOffset: gi * 24) == dfn } then {
					local Int is prevC: Mem:loadI64(ptr: grp, byteOffset: gi * 24 + 16);
					Mem:storeI64(ptr: grp, byteOffset: gi * 24 + 16, val: prevC + 1);
					found: true;
				}
				gi: gi + 1;
			}
			if { !found } then {
				sig: sig ^ :hashAddr(addr: dfn);
				if { uniq < 8 } then {
					Mem:storeI64(ptr: grp, byteOffset: uniq * 24, val: dfn);
					Mem:storeI64(ptr: grp, byteOffset: uniq * 24 + 8, val: obj);
					Mem:storeI64(ptr: grp, byteOffset: uniq * 24 + 16, val: 1);
					uniq: uniq + 1;
				} else {
					overflow: true;
				}
			}
			i: i + 1;
		}
		if { !:markWarnSignature(st: st, sig: sig) } then {
			Heap:freeMem(ptr: grp);
			return;
		}
		local Int is regAddr: base:sysinternal:Mem:visitRegistryAddr();
		local Int is regCount: base:sysinternal:Mem:visitRegistryCount();
		local Int is boxDfn: if({ regCount > 0 }, { Mem:loadI64(ptr: regAddr, byteOffset: 0) }, { 0 });
		local Int is cloDfn: if({ regCount > 1 }, { Mem:loadI64(ptr: regAddr, byteOffset: 16) }, { 0 });
		local Int is outBuf: Heap:allocMem(bytes: 512);
		local Int is cap: 512;
		# "[spec:arc] reclaimed "
		local Int is p: :bufPutWord4(buf: outBuf, pos: 0, cap: cap, a: 91, b: 115, c: 112, d: 101);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 99, b: 58, c: 97, d: 114);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 99, b: 93, c: 32, d: 114);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 101, b: 99, c: 108, d: 97);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 105, b: 109, c: 101, d: 100);
		p: :bufPutByte(buf: outBuf, pos: p, cap: cap, ch: 32);
		p: :bufPutUInt(buf: outBuf, pos: p, cap: cap, val: deadCount);
		# " cyclic object(s): "
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 32, b: 99, c: 121, d: 99);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 108, b: 105, c: 99, d: 32);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 111, b: 98, c: 106, d: 101);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 99, b: 116, c: 40, d: 115);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 41, b: 58, c: 32, d: 0);
		local Int is ui: 0;
		while { ui < uniq } {
			if { ui > 0 } then {
				p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 44, b: 32, c: 0, d: 0);
			}
			local Int is uDfn: Mem:loadI64(ptr: grp, byteOffset: ui * 24);
			local Int is uObj: Mem:loadI64(ptr: grp, byteOffset: ui * 24 + 8);
			local Int is uCnt: Mem:loadI64(ptr: grp, byteOffset: ui * 24 + 16);
			if { uDfn != 0 && uDfn == boxDfn } then {
				p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 66, b: 111, c: 120, d: 0);
			} else if { uDfn != 0 && uDfn == cloDfn } then {
				p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 67, b: 108, c: 111, d: 115);
				p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 117, b: 114, c: 101, d: 0);
			} else {
				local Int is tnPtr: Mem:loadI64(ptr: uObj, byteOffset: 0);
				if { tnPtr >= 4096 } then {
					p: :bufPutCstr(buf: outBuf, pos: p, cap: cap, cstrAddr: tnPtr);
				} else {
					p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 79, b: 98, c: 106, d: 0);
				}
			}
			p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 32, b: 40, c: 0, d: 0);
			p: :bufPutUInt(buf: outBuf, pos: p, cap: cap, val: uCnt);
			p: :bufPutByte(buf: outBuf, pos: p, cap: cap, ch: 41);
			ui: ui + 1;
		}
		if { overflow } then {
			p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 44, b: 32, c: 46, d: 46);
			p: :bufPutByte(buf: outBuf, pos: p, cap: cap, ch: 46);
		}
		base:sysinternal:Console:rt_error_line(data_addr: outBuf, len: p);
		Heap:freeMem(ptr: outBuf);
		Heap:freeMem(ptr: grp);
	}

	local Function is reportResurrectedCycle(Int is count){
		local Int is cap: 128;
		local Int is outBuf: Heap:allocMem(bytes: cap);
		local Int is p: 0;
		# "[ARC] Warning: "
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 91, b: 65, c: 82, d: 67);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 93, b: 32, c: 87, d: 97);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 114, b: 110, c: 105, d: 110);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 103, b: 58, c: 32, d: 0);
		p: :bufPutUInt(buf: outBuf, pos: p, cap: cap, val: count);
		# " object(s) resurrected during destroy()"
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 32, b: 111, c: 98, d: 106);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 101, b: 99, c: 116, d: 40);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 115, b: 41, c: 32, d: 114);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 101, b: 115, c: 117, d: 114);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 114, b: 101, c: 99, d: 116);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 101, b: 100, c: 32, d: 100);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 117, b: 114, c: 105, d: 110);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 103, b: 32, c: 100, d: 101);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 115, b: 116, c: 114, d: 111);
		p: :bufPutWord4(buf: outBuf, pos: p, cap: cap, a: 121, b: 40, c: 41, d: 0);
		base:sysinternal:Console:rt_error_line(data_addr: outBuf, len: p);
		Heap:freeMem(ptr: outBuf);
	}

	local Function of Int is spareResurrectedCycles(Int is deadObjs, Int is savedRcs, Int is deadCount){
		local Int is resCount: 0;
		local Int is i: 0;
		while { i < deadCount } {
			local Int is objP: Mem:loadI64(ptr: deadObjs, byteOffset: i * 8);
			if { Mem:atomicLoadI32(addr: objP - 16) > 1073741824 } then {
				resCount: resCount + 1;
			}
			i: i + 1;
		}
		if { resCount == 0 } then { return 0; }
		:reportResurrectedCycle(count: resCount);

		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		:lockWord(lockAddr: st + 56, timeoutMsg: 'lock timeout (>10s): Arc.prune');
		local Int is ctx: Heap:allocMem(bytes: 64);
		Mem:set(dst: ctx, byteVal: 0, bytes: 64);
		Mem:storeI64(ptr: ctx, byteOffset: 0, val: 3);
		Mem:storeI64(ptr: ctx, byteOffset: 56, val: st);
		Mem:storeI64(ptr: st, byteOffset: 48, val: ctx);

		i: 0;
		while { i < deadCount } {
			local Int is objP2: Mem:loadI64(ptr: deadObjs, byteOffset: i * 8);
			local Int is isRes: if({ Mem:atomicLoadI32(addr: objP2 - 16) > 1073741824 }, { 1 }, { 0 });
			:ctxMapInsert(ctx: ctx, objAddr: objP2, trialRc: i, state: isRes, snapRc: 0);
			if { isRes == 1 } then {
				:ctxPushWork(ctx: ctx, objAddr: objP2);
			}
			i: i + 1;
		}
		drainPruneWorklist(st: st, ctx: ctx);

		local Int is sparedArr: Heap:allocMem(bytes: deadCount);
		Mem:set(dst: sparedArr, byteVal: 0, bytes: deadCount);
		i: 0;
		while { i < deadCount } {
			local Int is objP3: Mem:loadI64(ptr: deadObjs, byteOffset: i * 8);
			local Int is cidx: :ctxMapFind(ctx: ctx, objAddr: objP3);
			if { cidx >= 0 } then {
				local Int is cbuf: Mem:loadI64(ptr: ctx, byteOffset: 8);
				if { Mem:loadI64(ptr: cbuf, byteOffset: cidx * 32 + 16) == 1 } then {
					Mem:storeByte(ptr: sparedArr, byteOffset: i, val: 1);
					local Int is delta: 1073741824 - Mem:loadI64(ptr: savedRcs, byteOffset: i * 8);
					Mem:atomicSubI32(addr: objP3 - 16, delta: delta);
					:addPossibleRoot(objAddr: objP3);
				}
			}
			i: i + 1;
		}

		local Int is finMap: Mem:loadI64(ptr: ctx, byteOffset: 8);
		if { finMap != 0 } then { Heap:freeMem(ptr: finMap); }
		local Int is finWork: Mem:loadI64(ptr: ctx, byteOffset: 32);
		if { finWork != 0 } then { Heap:freeMem(ptr: finWork); }
		Heap:freeMem(ptr: ctx);
		Mem:storeI64(ptr: st, byteOffset: 48, val: 0);
		:unlockWord(lockAddr: st + 56);
		return sparedArr;
	}

	local Function is destroyAndFreeDead(Int is deadObjs, Int is deadFns, Int is savedRcs, Int is deadCount){
		local Int is prevPhase: Mem:tlsGetI64(slot: 16);
		# Phase 1: run user destroy() hooks while all dead objects' fields are still intact
		Mem:tlsSetI64(slot: 16, val: 1);
		local Int is di: 0;
		while { di < deadCount } {
			local Int is fnP: Mem:loadI64(ptr: deadFns, byteOffset: di * 8);
			if { fnP != 0 } then {
				local Int is objP: Mem:loadI64(ptr: deadObjs, byteOffset: di * 8);
				Mem:callDestroy(fnPtr: fnP, objPtr: objP);
			}
			di: di + 1;
		}
		Mem:tlsSetI64(slot: 16, val: prevPhase);

		local Int is sparedArr: :spareResurrectedCycles(deadObjs: deadObjs, savedRcs: savedRcs, deadCount: deadCount);

		# Mark non-spared objects dead (skip retain/release, clear destroyFn, remove from possibleRoots)
		di: 0;
		while { di < deadCount } {
			if { sparedArr == 0 || Mem:loadByte(ptr: sparedArr, byteOffset: di) == 0 } then {
				local Int is zObj: Mem:loadI64(ptr: deadObjs, byteOffset: di * 8);
				local Int is zh: zObj - 16;
				:trySetImmortalBit(h: zh);
				local Int is zSf: Mem:atomicLoadI32(addr: zh + 4);
				if { (zSf & 40) != 0 } then {
					:removePossibleRoot(objAddr: zObj);
				}
				Mem:storeI64(ptr: zh, byteOffset: 8, val: 0);
			}
			di: di + 1;
		}

		# Phase 2: release ARC fields on all non-spared dead objects before freeing their headers
		Mem:tlsSetI64(slot: 16, val: 2);
		di: 0;
		while { di < deadCount } {
			if { sparedArr == 0 || Mem:loadByte(ptr: sparedArr, byteOffset: di) == 0 } then {
				local Int is fnP2: Mem:loadI64(ptr: deadFns, byteOffset: di * 8);
				if { fnP2 != 0 } then {
					local Int is objP2: Mem:loadI64(ptr: deadObjs, byteOffset: di * 8);
					Mem:callDestroy(fnPtr: fnP2, objPtr: objP2);
				}
			}
			di: di + 1;
		}
		Mem:tlsSetI64(slot: 16, val: prevPhase);
		# Free all non-spared dead object headers
		di: 0;
		while { di < deadCount } {
			if { sparedArr == 0 || Mem:loadByte(ptr: sparedArr, byteOffset: di) == 0 } then {
				local Int is objP3: Mem:loadI64(ptr: deadObjs, byteOffset: di * 8);
				local Int is dh2: objP3 - 16;
				local Int is sf2: Mem:atomicLoadI32(addr: dh2 + 4);
				if { (sf2 & 4) == 0 } then {
					local Int is slen: sf2 >> 16;
					if { slen != 0 } then {
						:freeOrQuarantine(ptr: dh2, kind: 0);
					} else {
						:freeOrQuarantine(ptr: dh2, kind: 1);
					}
				}
			}
			di: di + 1;
		}
		if { sparedArr != 0 } then {
			Heap:freeMem(ptr: sparedArr);
		}
	}

	local Function of Boolean is claimDeadObjects(Int is mBuf, Int is mCap, Int is deadCount, Int is outPair){
		local Int is deadObjs: Heap:allocMem(bytes: deadCount * 8);
		local Int is deadFns: Heap:allocMem(bytes: deadCount * 8);
		local Int is savedRcs: Heap:allocMem(bytes: deadCount * 8);
		local Boolean is ok: true;
		local Int is di: 0;
		local Int is mi: 0;
		while { ok && mi < mCap } {
			local Int is dk: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32);
			if { dk != 0 && Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 16) == 1 } then {
				local Int is dh: dk - 16;
				local Int is expRc: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 24);
				local Int is curHdr: Mem:atomicLoadI64(addr: dh);
				local Int is curRc: curHdr & 4294967295;
				local Int is curSf: (curHdr >> 32) & 4294967295;
				local Int is deadHdr: (curSf << 32) | 1073741824;
				if { curRc != expRc || !Mem:atomicCasI64(addr: dh, expected: curHdr, desired: deadHdr) } then {
					ok: false;
				} else {
					Mem:storeI64(ptr: deadObjs, byteOffset: di * 8, val: dk);
					Mem:storeI64(ptr: deadFns, byteOffset: di * 8, val: Mem:loadI64(ptr: dh, byteOffset: 8));
					Mem:storeI64(ptr: savedRcs, byteOffset: di * 8, val: expRc);
					di: di + 1;
				}
			}
			mi: mi + 1;
		}
		if { ok } then {
			local Int is vi: 0;
			while { ok && vi < di } {
				local Int is vObj: Mem:loadI64(ptr: deadObjs, byteOffset: vi * 8);
				if { Mem:atomicLoadI32(addr: vObj - 16) != 1073741824 } then {
					ok: false;
				}
				vi: vi + 1;
			}
		}
		if { !ok } then {
			local Int is rbObjs: Heap:allocMem(bytes: if({ di > 0 }, { di * 8 }, { 8 }));
			local Int is rbCount: 0;
			local Int is ri: 0;
			while { ri < di } {
				local Int is rObj: Mem:loadI64(ptr: deadObjs, byteOffset: ri * 8);
				local Int is delta: 1073741824 - Mem:loadI64(ptr: savedRcs, byteOffset: ri * 8);
				local Int is oldRc: Mem:atomicSubI32(addr: rObj - 16, delta: delta);
				if { oldRc == delta } then {
					Mem:storeI64(ptr: rbObjs, byteOffset: rbCount * 8, val: rObj);
					rbCount: rbCount + 1;
				}
				ri: ri + 1;
			}
			if { rbCount > 0 } then {
				Mem:storeI64(ptr: outPair, byteOffset: 16, val: rbObjs);
				Mem:storeI64(ptr: outPair, byteOffset: 24, val: rbCount);
			} else {
				Heap:freeMem(ptr: rbObjs);
			}
			Heap:freeMem(ptr: deadObjs);
			Heap:freeMem(ptr: deadFns);
			Heap:freeMem(ptr: savedRcs);
			return false;
		}
		Mem:storeI64(ptr: outPair, byteOffset: 0, val: deadObjs);
		Mem:storeI64(ptr: outPair, byteOffset: 8, val: deadFns);
		Mem:storeI64(ptr: outPair, byteOffset: 16, val: savedRcs);
		return true;
	}

	local Function is runPruneRescuePhase(Int is st, Int is ext, Int is ctx){
		Mem:storeI64(ptr: ctx, byteOffset: 0, val: 2);
		local Int is mBuf: Mem:loadI64(ptr: ctx, byteOffset: 8);
		local Int is mCap: Mem:loadI64(ptr: ctx, byteOffset: 24);
		local Int is mi: 0;
		while { mi < mCap } {
			local Int is k: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32);
			if { k != 0 } then {
				local Int is trc: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 8);
				local Int is sta: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 16);
				if { sta == 1 && trc > 0 } then {
					Mem:storeI64(ptr: mBuf, byteOffset: mi * 32 + 16, val: 2);
					:ctxPushWork(ctx: ctx, objAddr: k);
				}
			}
			mi: mi + 1;
		}
		drainPruneWorklist(st: st, ctx: ctx);
		:applyPruneRescues(st: st, ext: ext, ctx: ctx);
	}

	Function of Int is prune(){
		local Int is st: base:sysinternal:Mem:arcPruneStateAddr();
		local Int is sp: :ensureStripes(st: st);
		local Int is ext: sp + 512;
		if { !Mem:atomicCasI64(addr: st + 56, expected: 0, desired: 1) } then { return 0; }
		local Int is fi: 0;
		while { fi < 16 } {
			while { Mem:atomicLoadI64(addr: ext + 64 + fi * 64) != 0 } {
			}
			fi: fi + 1;
		}

		local Int is ctx: Heap:allocMem(bytes: 64);
		Mem:set(dst: ctx, byteVal: 0, bytes: 64);
		Mem:storeI64(ptr: ctx, byteOffset: 0, val: 1);
		Mem:storeI64(ptr: ctx, byteOffset: 56, val: st);
		Mem:storeI64(ptr: st, byteOffset: 48, val: ctx);

		# Flush calling thread's TLS cache and snapshot all stripes
		:flushTlsRoots(st: st);
		snapshotPossibleRoots(st: st, ctx: ctx);
		local Int is deadCount: 0;
		local Int is deadObjs: 0;
		local Int is deadFns: 0;
		local Int is savedRcs: 0;
		local Int is rbDeadObjs: 0;
		local Int is rbDeadCount: 0;
		if { Mem:loadI64(ptr: ctx, byteOffset: 40) > 0 } then {
			# Phase 1: Trial deletion (mark gray, subtract internal edges)
			drainPruneWorklist(st: st, ctx: ctx);
			# Phase 2: Rescue live objects (trialRc > 0) and everything reachable from them
			:runPruneRescuePhase(st: st, ext: ext, ctx: ctx);
			local Int is mBuf: Mem:loadI64(ptr: ctx, byteOffset: 8);
			local Int is mCap: Mem:loadI64(ptr: ctx, byteOffset: 24);
			local Int is mi: 0;

			# Phase 3: Lock rescue queue so no concurrent retain can complete undetected,
			# drain any last-instant rescues, and atomically CAS-claim dead headers.
			local Boolean is consistent: true;
			local Int is retries: 0;
			:lockExt(lockAddr: ext + 32);
			while { (Mem:loadI64(ptr: ext, byteOffset: 48) & 4294967295) != 0 && retries < 2 } {
				:unlockExt(lockAddr: ext + 32);
				:applyPruneRescues(st: st, ext: ext, ctx: ctx);
				retries: retries + 1;
				:lockExt(lockAddr: ext + 32);
			}
			if { (Mem:loadI64(ptr: ext, byteOffset: 48) & 4294967295) != 0 } then {
				consistent: false;
			}
			mi: 0;
			while { consistent && mi < mCap } {
				local Int is dk: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32);
				if { dk != 0 && Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 16) == 1 } then {
					local Int is expectedRc: Mem:loadI64(ptr: mBuf, byteOffset: mi * 32 + 24);
					if { Mem:atomicLoadI32(addr: dk - 16) != expectedRc } then {
						consistent: false;
					} else {
						deadCount: deadCount + 1;
					}
				}
				mi: mi + 1;
			}

			if { consistent && deadCount > 0 } then {
				local Int is outPair: Heap:allocMem(bytes: 32);
				Mem:set(dst: outPair, byteVal: 0, bytes: 32);
				if { :claimDeadObjects(mBuf: mBuf, mCap: mCap, deadCount: deadCount, outPair: outPair) } then {
					deadObjs: Mem:loadI64(ptr: outPair, byteOffset: 0);
					deadFns: Mem:loadI64(ptr: outPair, byteOffset: 8);
					savedRcs: Mem:loadI64(ptr: outPair, byteOffset: 16);
				} else {
					rbDeadObjs: Mem:loadI64(ptr: outPair, byteOffset: 16);
					rbDeadCount: Mem:loadI64(ptr: outPair, byteOffset: 24);
					consistent: false;
					deadCount: 0;
				}
				Heap:freeMem(ptr: outPair);
			}
			:unlockExt(lockAddr: ext + 32);

			local Int is visitedCount: Mem:loadI64(ptr: ctx, byteOffset: 16);
			if { !consistent } then {
				:requeueUncollectedRoots(st: st, mBuf: mBuf, mCap: mCap);
				deadCount: 0;
			}
			:updateAutoPrunePacing(st: st, visited: visitedCount, reclaimed: deadCount);
		}

		local Int is finMap: Mem:loadI64(ptr: ctx, byteOffset: 8);
		if { finMap != 0 } then { Heap:freeMem(ptr: finMap); }
		local Int is finWork: Mem:loadI64(ptr: ctx, byteOffset: 32);
		if { finWork != 0 } then { Heap:freeMem(ptr: finWork); }
		Heap:freeMem(ptr: ctx);
		Mem:storeI64(ptr: st, byteOffset: 48, val: 0);
		:clearPruneRescues(ext: ext);
		:lockExt(lockAddr: ext + 8);
		local Int is qBuf: Mem:loadI64(ptr: ext, byteOffset: 16);
		local Int is qLen: Mem:loadI64(ptr: ext, byteOffset: 24) & 4294967295;
		Mem:storeI64(ptr: ext, byteOffset: 16, val: 0);
		Mem:storeI64(ptr: ext, byteOffset: 24, val: 0);
		:unlockExt(lockAddr: ext + 8);
		:unlockWord(lockAddr: st + 56);

		:freeRollbackDead(rbDeadObjs: rbDeadObjs, rbDeadCount: rbDeadCount);
		if { deadCount > 0 } then {
			:reportReclaimedCycle(st: st, deadObjs: deadObjs, deadFns: deadFns, deadCount: deadCount);
			:destroyAndFreeDead(deadObjs: deadObjs, deadFns: deadFns, savedRcs: savedRcs, deadCount: deadCount);
			Heap:freeMem(ptr: deadObjs);
			Heap:freeMem(ptr: deadFns);
			Heap:freeMem(ptr: savedRcs);
		}
		:freeQuarantinedList(qBuf: qBuf, qLen: qLen);
		Slab:trimSpares();
		return deadCount;
	}

	local Function is freeRollbackDead(Int is rbDeadObjs, Int is rbDeadCount){
		if { rbDeadCount <= 0 } then { return; }
		local Int is rbi: 0;
		while { rbi < rbDeadCount } {
			:destroyObj(objAddr: Mem:loadI64(ptr: rbDeadObjs, byteOffset: rbi * 8));
			rbi: rbi + 1;
		}
		Heap:freeMem(ptr: rbDeadObjs);
	}
}
