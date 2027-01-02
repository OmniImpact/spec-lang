#! Package base:sys
#! Portable 4-wide double-precision (`<4 x double>`) SIMD primitives backed by LLVM vector IR.

Class is Simd{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'sysinternal', Simd]
	];

	## Stores 4 copies of [val] at [dst].
	Function is fill4(Int is dst, Float is val){
		base:sysinternal:Simd:fill4(dst: dst, val: val);
	}

	## Computes `dst[0..3] = a[0..3] + b[0..3]`.
	Function is add4(Int is dst, Int is a, Int is b){
		base:sysinternal:Simd:add4(dst: dst, a: a, b: b);
	}

	## Computes `dst[0..3] = a[0..3] - b[0..3]`.
	Function is sub4(Int is dst, Int is a, Int is b){
		base:sysinternal:Simd:sub4(dst: dst, a: a, b: b);
	}

	## Computes `dst[0..3] = a[0..3] * b[0..3]`.
	Function is mul4(Int is dst, Int is a, Int is b){
		base:sysinternal:Simd:mul4(dst: dst, a: a, b: b);
	}

	## Computes `dst[0..3] = a[0..3] * scalar`.
	Function is scale4(Int is dst, Int is a, Float is scalar){
		base:sysinternal:Simd:scale4(dst: dst, a: a, scalar: scalar);
	}

	## Computes `dst[0..3] = a[0..3] * b[0..3] + c[0..3]`.
	Function is fma4(Int is dst, Int is a, Int is b, Int is c){
		base:sysinternal:Simd:fma4(dst: dst, a: a, b: b, c: c);
	}

	## Computes the 4-lane dot product `sum(a[0..3] * b[0..3])`.
	Function of Float is dot4(Int is a, Int is b){
		return base:sysinternal:Simd:dot4(a: a, b: b);
	}

	## Clamps `a[0..3]` to `[lo, hi]` and writes to `dst[0..3]`.
	Function is clamp4(Int is dst, Int is a, Float is lo, Float is hi){
		base:sysinternal:Simd:clamp4(dst: dst, a: a, lo: lo, hi: hi);
	}

	## Computes `dst[0..3] = a[0..3] * scalar + c[0..3]`.
	Function is axpy4(Int is dst, Int is a, Float is scalar, Int is c){
		base:sysinternal:Simd:axpy4(dst: dst, a: a, scalar: scalar, c: c);
	}

	## Returns the horizontal sum `a[0] + a[1] + a[2] + a[3]`.
	Function of Float is sum4(Int is a){
		return base:sysinternal:Simd:sum4(a: a);
	}

	## Computes `dst[0..3] = sqrt(a[0..3])`.
	Function is sqrt4(Int is dst, Int is a){
		base:sysinternal:Simd:sqrt4(dst: dst, a: a);
	}

	## Computes `dst[0..3] = abs(a[0..3])`.
	Function is abs4(Int is dst, Int is a){
		base:sysinternal:Simd:abs4(dst: dst, a: a);
	}

	## Computes `dst[0..3] = min(a[0..3], b[0..3])`.
	Function is min4(Int is dst, Int is a, Int is b){
		base:sysinternal:Simd:min4(dst: dst, a: a, b: b);
	}

	## Computes `dst[0..3] = max(a[0..3], b[0..3])`.
	Function is max4(Int is dst, Int is a, Int is b){
		base:sysinternal:Simd:max4(dst: dst, a: a, b: b);
	}

	## Fills [count] 32-bit ARGB pixels at [dst] with [argb] using SIMD.
	Function is fillSpanI32(Int is dst, Int is count, Int is argb){
		base:sysinternal:Simd:fillSpanI32(dst: dst, count: count, argb: argb);
	}

	## Blends [count] 32-bit ARGB pixels at [dst] with constant [argb] using SIMD src-over.
	Function is blendSpanConstArgb(Int is dst, Int is count, Int is argb){
		base:sysinternal:Simd:blendSpanConstArgb(dst: dst, count: count, argb: argb);
	}

	## Blends [count] pixels at [dst] with [argb] scaled by per-pixel `Float` coverage at [covPtr].
	Function is blendSpanAlphaCov(Int is dst, Int is covPtr, Int is count, Int is argb){
		base:sysinternal:Simd:blendSpanAlphaCov(dst: dst, covPtr: covPtr, count: count, argb: argb);
	}

	## Composites [count] ARGB pixels from [src] over [dst] using src-over blending.
	Function is blitSpanSrcOver(Int is dst, Int is src, Int is count){
		base:sysinternal:Simd:blitSpanSrcOver(dst: dst, src: src, count: count);
	}

	## Fills [count] 64-bit floats at [dst] with [val] using tiered SIMD.
	Function is spanF64Fill(Int is dst, Int is count, Float is val){
		base:sysinternal:Simd:spanF64Fill(dst: dst, count: count, val: val);
	}

	## Computes `dst[i] = a[i] + b[i]` for [count] 64-bit floats using tiered SIMD.
	Function is spanF64Add(Int is dst, Int is a, Int is b, Int is count){
		base:sysinternal:Simd:spanF64Add(dst: dst, a: a, b: b, count: count);
	}

	## Computes `dst[i] = a[i] - b[i]` for [count] 64-bit floats using tiered SIMD.
	Function is spanF64Sub(Int is dst, Int is a, Int is b, Int is count){
		base:sysinternal:Simd:spanF64Sub(dst: dst, a: a, b: b, count: count);
	}

	## Computes `dst[i] = a[i] * b[i]` for [count] 64-bit floats using tiered SIMD.
	Function is spanF64Mul(Int is dst, Int is a, Int is b, Int is count){
		base:sysinternal:Simd:spanF64Mul(dst: dst, a: a, b: b, count: count);
	}

	## Computes `dst[i] = a[i] * scalar` for [count] 64-bit floats using tiered SIMD.
	Function is spanF64Scale(Int is dst, Int is a, Int is count, Float is scalar){
		base:sysinternal:Simd:spanF64Scale(dst: dst, a: a, count: count, scalar: scalar);
	}

	## Computes `dst[i] = a[i] * scalar + b[i]` for [count] 64-bit floats using tiered SIMD.
	Function is spanF64Axpy(Int is dst, Int is a, Int is b, Int is count, Float is scalar){
		base:sysinternal:Simd:spanF64Axpy(dst: dst, a: a, b: b, count: count, scalar: scalar);
	}

	## Clamps `a[i]` to `[lo, hi]` and writes [count] 64-bit floats to [dst] using tiered SIMD.
	Function is spanF64Clamp(Int is dst, Int is a, Int is count, Float is lo, Float is hi){
		base:sysinternal:Simd:spanF64Clamp(dst: dst, a: a, count: count, lo: lo, hi: hi);
	}

	## Returns the sum of [count] 64-bit floats at [a] using tiered SIMD.
	Function of Float is spanF64Sum(Int is a, Int is count){
		return base:sysinternal:Simd:spanF64Sum(a: a, count: count);
	}

	## Returns the dot product of [count] 64-bit floats at [a] and [b] using tiered SIMD.
	Function of Float is spanF64Dot(Int is a, Int is b, Int is count){
		return base:sysinternal:Simd:spanF64Dot(a: a, b: b, count: count);
	}
}
