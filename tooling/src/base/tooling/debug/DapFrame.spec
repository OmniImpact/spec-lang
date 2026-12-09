#! Package base:tooling:debug
#! Single call-stack frame returned by a DAP `stackTrace` request.
##
## Example:
## ```spec
## local DapFrame is f: DapFrame(id: 1, name: 'Main_init', file: 'src/Main.spec', line: 12);
## ```

Class is DapFrame{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	Int is id: 0;
	String is name: '';
	String is file: '';
	Int is line: 0;
	Int is column: 0;
	String is pc: '';
}
