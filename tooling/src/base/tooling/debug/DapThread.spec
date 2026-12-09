#! Package base:tooling:debug
#! Single OS thread entry returned by a DAP `threads` request.

Class is DapThread{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	Int is id: 0;
	String is name: '';
}
