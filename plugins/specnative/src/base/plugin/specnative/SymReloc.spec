#! Package base:plugin:specnative
#! Symbolic patch record (direct call, function address, or local branch target).

Class is SymReloc{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	Int is patchPos: 0;
	String is name: '';
}
