#! specunit: suite
#! Verifies that `Any` class fields ARC-retain heap objects across scope exit
#! and safely handle raw non-ARC addresses (both default-initialized and
#! reassigned) without use-after-free panics or crashing during release/destroy.

Class of SpecUnitTest is TestAnyFieldArc{
	replace [[String]] is using: [
		['specunit', SpecUnitTest],
		['specunit', SpecUnitRunner],
		['specunit', as Assert()],
		['base', 'sys', as Loops()],
		['base', 'sys', as Mem()]
	];

	Function is storeTemporaryViaMethod(AnyHolder is h){
		local AnyPayload is p: AnyPayload(label: 'retained-method', tag: 77);
		h:setPayload(p: p);
	}

	Function is storeTemporaryDirectField(AnyHolder is h){
		local AnyPayload is p: AnyPayload(label: 'retained-direct', tag: 99);
		h:slot: p;
	}

	Function is churnPool(){
		local Int is i: 0;
		while({ i < 200 }, {
			local AnyPayload is tmp: AnyPayload(label: 'churn_' . i, tag: i);
			i: i + 1;
		});
	}

	## Heap object stored in an `Any` field via a method (`:slot: p`) must stay
	## alive after the caller's local goes out of scope and pool slots churn.
	Function is testAnyFieldRetainsHeapObjectViaMethod(){
		local AnyHolder is h: AnyHolder();
		:storeTemporaryViaMethod(h: h);
		:churnPool();
		local AnyPayload is got: h:slot as AnyPayload;
		Assert:areEqualString('retained-method', got:label);
		Assert:areEqualInt(77, got:tag);
	}

	## Heap object stored via direct member assignment (`h:slot: p`) must also
	## be ARC-retained across scope exit.
	Function is testAnyFieldRetainsHeapObjectDirectAssign(){
		local AnyHolder is h: AnyHolder();
		:storeTemporaryDirectField(h: h);
		:churnPool();
		local AnyPayload is got: h:slot as AnyPayload;
		Assert:areEqualString('retained-direct', got:label);
		Assert:areEqualInt(99, got:tag);
	}

	## Reassigning an `Any` field between heap objects and raw non-ARC values,
	## and destroying a holder whose `Any` field holds either a heap object or a
	## raw non-ARC address, must never crash or corrupt refcounts.
	Function is testAnyFieldReassignAndRawAddrSafety(){
		local AnyHolder is h: AnyHolder();
		Assert:areEqualInt(42, Mem:objToAddr(obj: h:rawSlot));

		# Heap -> Heap -> RawAddr -> RawAddr -> Heap
		h:setPayload(p: AnyPayload(label: 'first', tag: 1));
		h:setPayload(p: AnyPayload(label: 'second', tag: 2));
		h:slot: Mem:scalarToAny(val: 12345);
		Assert:areEqualInt(12345, Mem:objToAddr(obj: h:slot));
		h:slot: Mem:scalarToAny(val: 999);
		Assert:areEqualInt(999, Mem:objToAddr(obj: h:slot));
		h:setPayload(p: AnyPayload(label: 'third', tag: 3));
		:churnPool();
		local AnyPayload is got: h:slot as AnyPayload;
		Assert:areEqualString('third', got:label);
		Assert:areEqualInt(3, got:tag);

		# Holder ending with a raw non-ARC address must destroy cleanly
		local AnyHolder is rawOnly: AnyHolder();
		rawOnly:slot: Mem:scalarToAny(val: 777);
		Assert:areEqualInt(777, Mem:objToAddr(obj: rawOnly:slot));
	}
}

Class is AnyPayload{
	String is label: '';
	Int is tag: 0;

	replace Function is init(String is label, Int is tag){
		:label: label;
		:tag: tag;
	}
}

Class is AnyHolder{
	replace [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	Any is slot: Mem:scalarToAny(val: 0);
	Any is rawSlot: Mem:scalarToAny(val: 42);

	Function is setPayload(AnyPayload is p){
		:slot: p;
	}
}
