#! Package base:plugin:specnative
#! Position-independent symbolic data and TLS relocation record stored in a [LoweredChunk].
#! Resolved against [NativeDataLayout] and target ELF64 mode at final link time so lowered
#! machine code can be cached on disk (`.specnc`) across builds.

Class is SymDataReloc{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	held Int is STR_HDR: 0;
	held Int is STR_CSTR: 1;
	held Int is SYM: 2;
	held Int is F64_CONST: 3;
	held Int is F64_ABS_MASK: 4;
	held Int is TLS_SLOT: 5;

	Int is patchPos: 0;
	Int is kind: 0;
	String is name: '';
	Int is bits: 0;
}
