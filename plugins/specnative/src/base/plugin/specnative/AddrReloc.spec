#! Package base:plugin:specnative
#! Absolute 64-bit address relocation record for `.rodata`, `.data`, or `.text`.

Class is AddrReloc{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	held Int is RODATA: 0;
	held Int is DATA: 1;
	held Int is CODE: 2;

	Int is patchPos: 0;
	Int is kind: 0;
	Int is offset: 0;
}
