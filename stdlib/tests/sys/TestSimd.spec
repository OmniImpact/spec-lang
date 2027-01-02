#! specunit: suite
#! Runtime tests for arbitrary-length tiered `base:sys:Simd:spanF64*` kernels and
#! `IrSimdLoopPass` counted-loop lowering (including partial-overlap fallback).

Class of SpecUnitTest is TestSimd{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'sys', [as Mem(), as Simd()]]
	];

	replace [Str] is testGroup: ['sys', 'simd'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of Boolean is nearEq(Float is a, Float is b){
		local Float is d: a - b;
		if { d < 0.0 } then { d: 0.0 - d; }
		return d < 0.000001;
	}

	Function is testSpanF64FillAddSubMulAcrossTiers(){
		local [Int] is lens: [0, 1, 2, 3, 4, 7, 8, 9, 17];
		local Int is a: Mem:alloc(bytes: 32 * 8);
		local Int is b: Mem:alloc(bytes: 32 * 8);
		local Int is dst: Mem:alloc(bytes: 32 * 8);
		times lens:length() { (Int is li)
			local Int is n: lens:get(index: li);
			Simd:spanF64Fill(dst: a, count: n, val: 2.5);
			Simd:spanF64Fill(dst: b, count: n, val: 1.5);
			Simd:spanF64Add(dst: dst, a: a, b: b, count: n);
			times n { (Int is i)
				Assert:isTrue(nearEq(a: Mem:loadF64(ptr: dst, byteOffset: i * 8), b: 4.0));
			}
			Simd:spanF64Sub(dst: dst, a: a, b: b, count: n);
			times n { (Int is i)
				Assert:isTrue(nearEq(a: Mem:loadF64(ptr: dst, byteOffset: i * 8), b: 1.0));
			}
			Simd:spanF64Mul(dst: dst, a: a, b: b, count: n);
			times n { (Int is i)
				Assert:isTrue(nearEq(a: Mem:loadF64(ptr: dst, byteOffset: i * 8), b: 3.75));
			}
		}
		Mem:free(ptr: a);
		Mem:free(ptr: b);
		Mem:free(ptr: dst);
	}

	Function is testSpanF64ScaleAxpyClampReduce(){
		local [Int] is lens: [0, 1, 2, 3, 4, 7, 8, 9, 17];
		local Int is a: Mem:alloc(bytes: 32 * 8);
		local Int is b: Mem:alloc(bytes: 32 * 8);
		local Int is dst: Mem:alloc(bytes: 32 * 8);
		times lens:length() { (Int is li)
			local Int is n: lens:get(index: li);
			local Float is expSum: 0.0;
			local Float is expDot: 0.0;
			times n { (Int is i)
				local Float is av: (i + 1) as Float;
				local Float is bv: 2.0;
				Mem:storeF64(ptr: a, byteOffset: i * 8, val: av);
				Mem:storeF64(ptr: b, byteOffset: i * 8, val: bv);
				expSum: expSum + av;
				expDot: expDot + (av * bv);
			}
			Assert:isTrue(nearEq(a: Simd:spanF64Sum(a: a, count: n), b: expSum));
			Assert:isTrue(nearEq(a: Simd:spanF64Dot(a: a, b: b, count: n), b: expDot));

			Simd:spanF64Scale(dst: dst, a: a, count: n, scalar: 3.0);
			times n { (Int is i)
				Assert:isTrue(nearEq(a: Mem:loadF64(ptr: dst, byteOffset: i * 8), b: ((i + 1) as Float) * 3.0));
			}
			Simd:spanF64Axpy(dst: dst, a: a, b: b, count: n, scalar: 2.0);
			times n { (Int is i)
				Assert:isTrue(nearEq(a: Mem:loadF64(ptr: dst, byteOffset: i * 8), b: ((i + 1) as Float) * 2.0 + 2.0));
			}
			Simd:spanF64Clamp(dst: dst, a: a, count: n, lo: 3.0, hi: 6.0);
			times n { (Int is i)
				local Float is av: (i + 1) as Float;
				local Float is exp: if({ av < 3.0 }, { 3.0 }, { if({ av > 6.0 }, { 6.0 }, { av }) });
				Assert:isTrue(nearEq(a: Mem:loadF64(ptr: dst, byteOffset: i * 8), b: exp));
			}
		}
		Mem:free(ptr: a);
		Mem:free(ptr: b);
		Mem:free(ptr: dst);
	}

	Function is testSimdLoopPassAndOverlapFallback(){
		local Int is n: 19;
		local Int is a: Mem:alloc(bytes: 32 * 8);
		local Int is dst: Mem:alloc(bytes: 32 * 8);
		local Int is i: 0;
		while { i < n } {
			Mem:storeF64(ptr: a, byteOffset: i * 8, val: (i + 1) as Float);
			i++;
		}
		# Stride-1 scale loop (disjoint buffers -> SIMD fast path).
		i: 0;
		while { i < n } {
			local Float is v: Mem:loadF64(ptr: a, byteOffset: i * 8);
			Mem:storeF64(ptr: dst, byteOffset: i * 8, val: v * 2.0);
			i++;
		}
		Assert:isTrue(i == n);
		times n { (Int is k)
			Assert:isTrue(nearEq(a: Mem:loadF64(ptr: dst, byteOffset: k * 8), b: ((k + 1) as Float) * 2.0));
		}

		# Stride-1 sum reduction loop.
		local Float is total: 0.0;
		i: 0;
		while { i < n } {
			total: total + Mem:loadF64(ptr: a, byteOffset: i * 8);
			i++;
		}
		Assert:isTrue(nearEq(a: total, b: 190.0));

		# Partial forward overlap (`dst = a + 8`) must fall back to scalar loop semantics.
		Mem:storeF64(ptr: a, byteOffset: 0, val: 1.0);
		local Int is ovDst: a + 8;
		local Int is ovN: 10;
		i: 0;
		while { i < ovN } {
			local Float is v: Mem:loadF64(ptr: a, byteOffset: i * 8);
			Mem:storeF64(ptr: ovDst, byteOffset: i * 8, val: v * 2.0);
			i++;
		}
		# Expected sequential recurrence: a[k] = 2^k for k=0..10 (a[10] == 1024.0).
		Assert:isTrue(nearEq(a: Mem:loadF64(ptr: a, byteOffset: 10 * 8), b: 1024.0));

		Mem:free(ptr: a);
		Mem:free(ptr: dst);
	}
}
