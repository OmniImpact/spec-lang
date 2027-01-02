#! Package base:sysinternal
#! Portable 4-wide double-precision (`<4 x double>`) SIMD intrinsics lowered to LLVM vector IR.
##
## Only `base:sys:Simd` may call this floor class directly.

Class is Simd{
	replace [String] is namespace: ['base', 'sysinternal'];

	Function is fill4(Int is dst, Float is val);
	Function is add4(Int is dst, Int is a, Int is b);
	Function is sub4(Int is dst, Int is a, Int is b);
	Function is mul4(Int is dst, Int is a, Int is b);
	Function is scale4(Int is dst, Int is a, Float is scalar);
	Function is fma4(Int is dst, Int is a, Int is b, Int is c);
	Function is axpy4(Int is dst, Int is a, Float is scalar, Int is c);
	Function of Float is dot4(Int is a, Int is b);
	Function of Float is sum4(Int is a);
	Function is clamp4(Int is dst, Int is a, Float is lo, Float is hi);
	Function is sqrt4(Int is dst, Int is a);
	Function is abs4(Int is dst, Int is a);
	Function is min4(Int is dst, Int is a, Int is b);
	Function is max4(Int is dst, Int is a, Int is b);
	Function is fillSpanI32(Int is dst, Int is count, Int is argb);
	Function is blendSpanConstArgb(Int is dst, Int is count, Int is argb);
	Function is blendSpanAlphaCov(Int is dst, Int is covPtr, Int is count, Int is argb);
	Function is blitSpanSrcOver(Int is dst, Int is src, Int is count);
	Function is spanF64Fill(Int is dst, Int is count, Float is val);
	Function is spanF64Add(Int is dst, Int is a, Int is b, Int is count);
	Function is spanF64Sub(Int is dst, Int is a, Int is b, Int is count);
	Function is spanF64Mul(Int is dst, Int is a, Int is b, Int is count);
	Function is spanF64Scale(Int is dst, Int is a, Int is count, Float is scalar);
	Function is spanF64Axpy(Int is dst, Int is a, Int is b, Int is count, Float is scalar);
	Function is spanF64Clamp(Int is dst, Int is a, Int is count, Float is lo, Float is hi);
	Function of Float is spanF64Sum(Int is a, Int is count);
	Function of Float is spanF64Dot(Int is a, Int is b, Int is count);
}
