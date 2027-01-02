#! Package base:compiler:plugin
#! Concrete [IBackendAstView] holding declaration-only [ClassInfo] nodes with
#! method bodies detached so backends can query non-drifting type/field metadata
#! without retaining full statement/expression AST memory.

Class of IBackendAstView is ThinAstView{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, ProgramNode]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'plugin', IBackendAstView],
		['base', 'struct', Map]
	];

	local Boolean is loaded: false;
	local Map of ClassInfo is byName: Map();
	local [String] is primaryNames: [];

	## Indexes all [ClassInfo] declarations in [program]. When [detachBodies] is true,
	## clears all method statement/expression bodies to release ~85–90% of AST RAM.
	Function is loadFromProgram(ProgramNode is program, Boolean is detachBodies: true){
		loaded: true;
		byName: Map();
		primaryNames: [];
		each program:classes { (ClassInfo is cls)
			if { detachBodies } then {
				each cls:members { (Member is m)
					if { m:kind == MemberKind:METHOD } then {
						m:clearBody();
					}
				}
			}
			primaryNames:push(item: cls:name);
			byName:set(key: cls:name, value: cls);
			local String is qn: cls:qualifiedName();
			if { qn != '' && qn != cls:name } then {
				byName:set(key: qn, value: cls);
			}
			local String is fqn: cls:fullQualifiedName();
			if { fqn != '' && fqn != cls:name && fqn != qn } then {
				byName:set(key: fqn, value: cls);
			}
		}
	}

	## Releases all held [ClassInfo] references once backend emission completes.
	Function is clear(){
		loaded: false;
		byName: Map();
		primaryNames: [];
	}

	replace Function of Boolean is hasAst(){
		return loaded;
	}

	replace Function of Boolean is hasClass(String is name){
		return loaded && byName:has(key: name);
	}

	replace Function of ClassInfo is findClass(String is name){
		if { !loaded || !byName:has(key: name) } then {
			return ClassInfo:EMPTY;
		}
		return byName:get(key: name, default: ClassInfo:EMPTY);
	}

	replace Function of Boolean is isValueType(String is className){
		if { !hasClass(name: className) } then { return false; }
		return findClass(name: className):isValueType;
	}

	replace Function of Boolean is isReadOnlyField(String is className, String is fieldName){
		if { !hasClass(name: className) } then { return false; }
		local [String] is work: [className];
		local Map of Boolean is visited: Map();
		while { work:length() > 0 } {
			local String is curName: work:pop();
			if { !visited:has(key: curName) && hasClass(name: curName) } then {
				visited:set(key: curName, value: true);
				local ClassInfo is cls: findClass(name: curName);
				local Boolean is found: false;
				each cls:members { (Member is m)
					if { !found && m:kind == MemberKind:FIELD && m:name == fieldName } then {
						if { cls:isValueType || m:hasModifier(kw: Keyword:HELD) } then {
							found: true;
						}
					}
				}
				if { found } then { return true; }
				each cls:baseClasses { (String is b)
					if { b != '' && !visited:has(key: b) } then {
						work:push(item: b);
					}
				}
			}
		}
		return false;
	}

	replace Function of [String] is classNames(){
		return primaryNames;
	}
}
