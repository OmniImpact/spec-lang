#! Package base:tooling:debug
#! Pure-Spec variable filter and pretty-printer replacing `spec-dap.py` and `spec-gdb.py`.

Class is SpecValueFormatter{
	replace [String] is namespace: ['base', 'tooling', 'debug'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	held SpecValueFormatter is shared: ();

	held Array of String is INTERNAL_SUFFIXES: Array([
		'_spec_meta',
		'_spec_bases',
		'_spec_methods',
		'_vtable',
		'_held_getters',
		'_once'
	]);

	## Returns `true` when [name] is a compiler- or runtime-internal symbol that should be hidden.
	Function of Boolean is isInternalSymbol(String is name){
		if { name == '' || name:startsWith(prefix: '_') } then { return true; }
		if { name:startsWith(prefix: 'spec_') && name:endsWith(suffix: '_registry') } then { return true; }
		local Boolean is hidden: false;
		local Int is n: SpecValueFormatter:INTERNAL_SUFFIXES:length();
		local Int is i: 0;
		while { i < n && !hidden } {
			if { name:endsWith(suffix: SpecValueFormatter:INTERNAL_SUFFIXES:get(index: i)) } then {
				hidden: true;
			}
			i: i + 1;
		}
		return hidden;
	}

	## Strips leading `type = `, `volatile `, `const `, and `struct ` qualifiers from a GDB DWARF type string.
	Function of String is cleanType(String is rawType){
		local String is t: rawType:trim();
		if { t:startsWith(prefix: 'type = ') } then { t: t:substring(start: 7, end: t:length()):trim(); }
		if { t:startsWith(prefix: 'volatile ') } then { t: t:substring(start: 9, end: t:length()):trim(); }
		if { t:startsWith(prefix: 'const ') } then { t: t:substring(start: 6, end: t:length()):trim(); }
		if { t:startsWith(prefix: 'struct ') } then { t: t:substring(start: 7, end: t:length()):trim(); }
		return t;
	}

	## Returns the friendly Spec kind name (`String`, `Array`, `Map`, `Function`, or `''`) for a DWARF [typeName].
	Function of String is specKindForType(String is typeName){
		local String is t: cleanType(rawType: typeName);
		return match(when: [
			{ t:startsWith(prefix: 'SpecBuf') }: { 'String' },
			{ t:startsWith(prefix: 'SpecArray') }: { 'Array' },
			{ t:startsWith(prefix: 'SpecMap') }: { 'Map' },
			{ t:startsWith(prefix: 'SpecClosure') }: { 'Function' },
			else: { '' }
		]);
	}

	## Extracts a clean Spec class name from a GDB DWARF pointer type (e.g. `type = struct Material *` -> `Material`), or `''`.
	Function of String is structNameForType(String is typeName){
		local String is t: cleanType(rawType: typeName);
		if { !t:endsWith(suffix: '*') } then { return ''; }
		t: t:substring(start: 0, end: t:length() - 1):trim();
		if { t == '' || t == 'void' || t == 'char' } then { return ''; }
		if { t:startsWith(prefix: 'SpecBuf') || t:startsWith(prefix: 'SpecArray') || t:startsWith(prefix: 'SpecMap') || t:startsWith(prefix: 'SpecClosure') } then {
			return '';
		}
		return t;
	}

	## Extracts the quoted string literal from a GDB `char*` evaluation result (e.g. `0x5555 "hello"` -> `"hello"`).
	Function of String is extractGdbString(String is evalResult){
		local Int is q0: evalResult:indexOf(search: '"');
		if { q0 < 0 } then { return evalResult; }
		return evalResult:substring(start: q0, end: evalResult:length());
	}
}
