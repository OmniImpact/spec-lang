#! Package base:compiler:opt
#! Unified compile-time constant lattice value for IR constant-field propagation.

Enum is ConstVal {
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	CInt(Int is v),
	CBool(Boolean is v),
	CFloat(String is text),
	CFloat32(String is text),
	CStr(Int is strId),
	CNull,
	Poison
}
