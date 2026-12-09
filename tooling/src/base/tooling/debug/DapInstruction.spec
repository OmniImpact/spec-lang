#! Package base:tooling:debug
#! Single disassembled machine instruction returned by a DAP `disassemble` request.

Class is DapInstruction{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	String is address: '';
	String is instruction: '';
	String is symbol: '';
	String is file: '';
	Int is line: 0;
}
