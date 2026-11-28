#! Package speclint:rules
#! Checks `using` declarations against ancestor classes so inherited imports are absorbed via `merge`.

Class of LintRule is MergeUsingRule{
	replace [String] is namespace: ['speclint', 'rules'];

	replace [[String]] is using: [
		['speclint', [LintRule, LintIssue]],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Expression, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	Map of String to ClassInfo is knownClasses: Map();

	replace Function is init(){
		:knownClasses: Map();
	}

	replace Function of String is id(){
		'merge-using';
	}

	replace Function of String is description(){
		'Systematically checks if `using` imports can be absorbed from ancestor classes via `merge`.';
	}

	replace Function of Boolean is isWarning(){
		false;
	}

	## Registers loaded classes from an external class table (e.g. Linter audit) for cross-file parent lookup.
	Function is setKnownClasses(Map of String to ClassInfo is classes){
		:knownClasses: classes;
	}

	local Function of String is leafKey(Expression is expr){
		local String is out: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is name){ out: name; },
			Expression:StringLit: local Function(String is value){ out: value; },
			Expression:UsingAs: local Function(String is className, [NamedArg] is _args){
				if({ expr:usingAsAlias == '' }, {
					out: 'as ' . className . '()';
				}, {
					out: 'as ' . className . ' is ' . expr:usingAsAlias;
				});
			}
		], default: {});
		return out;
	}

	local Function of Array of String is extractUsingKeys(Expression is initExpr){
		local Array of String is keys: Array();
		match(on: initExpr, when: [
			Expression:ArrayLit: local Function([Expression] is items){
				while([Int is ii: 0], { ii < items:length() }, {
					match(on: items:get(index: ii), when: [
						Expression:ArrayLit: local Function([Expression] is segs){
							local String is prefix: '';
							local Int is n: segs:length();
							if({ n > 0 }, {
								local Expression is lastSeg: segs:get(index: n - 1);
								local Int is pi: 0;
								while({ pi < n - 1 }, {
									local String is pk: :leafKey(expr: segs:get(index: pi));
									if({ pk != '' }, {
										prefix: if({ prefix == '' }, { pk }, { prefix . ':' . pk });
									});
									pi++;
								});
								match(on: lastSeg, when: [
									Expression:ArrayLit: local Function([Expression] is grpItems){
										while([Int is gi: 0], { gi < grpItems:length() }, {
											local String is gk: :leafKey(expr: grpItems:get(index: gi));
											if({ gk != '' }, {
												keys:add(item: if({ prefix == '' }, { gk }, { prefix . ':' . gk }));
											});
											gi++;
										});
									}
								], default: {
									local String is lk: :leafKey(expr: lastSeg);
									if({ lk != '' }, {
										keys:add(item: if({ prefix == '' }, { lk }, { prefix . ':' . lk }));
									});
								});
							});
						}
					], default: {});
					ii++;
				});
			}
		], default: {});
		return keys;
	}

	local Function is registerClassesFromProgram(ProgramNode is program, Map of String to ClassInfo is out){
		local Int is i: 0;
		while({ i < program:classes:length() }, {
			local ClassInfo is c: program:classes:get(index: i);
			out:set(key: c:name, value: c);
			local Int is mi: 0;
			while({ mi < c:members:length() }, {
				local Member is m: c:members:get(index: mi);
				if({ m:kind == MemberKind:CLASS }, {
					out:set(key: m:nestedClass:name, value: m:nestedClass);
				});
				mi++;
			});
			i++;
		});
	}

	local Function is collectAncestorUsing(ClassInfo is classDef, Map of String to ClassInfo is classMap, Map of String to String is out){
		# Every non-Enum class implicitly inherits `as Conditional()` and `as Loops()` from Class.
		out:set(key: 'base:sys:as Conditional()', value: 'Class');
		out:set(key: 'base:sys:as Loops()', value: 'Class');

		local Map of String to Boolean is visited: Map();
		local String is curName: classDef:baseClass;
		while({ curName != '' && curName != 'Class' && curName != 'Enum' && !visited:has(key: curName) }, {
			visited:set(key: curName, value: true);
			local ClassInfo is parent: classMap:get(key: curName, default: ClassInfo(name: '', baseClass: '', members: []));
			if({ parent:name == '' }, {
				curName: '';
			}, {
				local Int is mi: 0;
				while({ mi < parent:members:length() }, {
					local Member is pm: parent:members:get(index: mi);
					if({ pm:name == 'using' && pm:hasInit }, {
						local Array of String is pKeys: :extractUsingKeys(initExpr: pm:initExpr);
						local Int is ki: 0;
						while({ ki < pKeys:length() }, {
							local String is k: pKeys:get(index: ki);
							if({ !out:has(key: k) }, {
								out:set(key: k, value: parent:name);
							});
							ki++;
						});
					});
					mi++;
				});
				curName: parent:baseClass;
			});
		});
	}

	replace Function is checkProgram(ProgramNode is program, [LintIssue] is issues){
		local Map of String to ClassInfo is classMap: Map();
		local Array of String is kKeys: :knownClasses:keys();
		local Int is ki: 0;
		while({ ki < kKeys:length() }, {
			local String is kn: kKeys:get(index: ki);
			classMap:set(key: kn, value: :knownClasses:get(key: kn, default: ClassInfo(name: '', baseClass: '', members: [])));
			ki++;
		});
		:registerClassesFromProgram(program: program, out: classMap);

		local Int is ci: 0;
		while({ ci < program:classes:length() }, {
			:checkClassWithMap(classDef: program:classes:get(index: ci), classMap: classMap, issues: issues);
			ci++;
		});
	}

	local Function is checkClassWithMap(ClassInfo is classDef, Map of String to ClassInfo is classMap, [LintIssue] is issues){
		if({ classDef:name != 'Class' && classDef:name != 'Conditional' && classDef:name != 'Loops' && classDef:baseClass != 'Enum' }, {
			local Map of String to String is inherited: Map();
			:collectAncestorUsing(classDef: classDef, classMap: classMap, out: inherited);

			while([Int is mi: 0], { mi < classDef:members:length() }, {
				local Member is m: classDef:members:get(index: mi);
				if({ m:name == 'using' && m:hasInit }, {
					local Array of String is ownKeys: :extractUsingKeys(initExpr: m:initExpr);
					local Array of String is redundant: Array();
					local String is firstProvider: '';
					local Int is oi: 0;
					while({ oi < ownKeys:length() }, {
						local String is k: ownKeys:get(index: oi);
						if({ inherited:has(key: k) }, {
							redundant:add(item: k);
							if({ firstProvider == '' }, {
								firstProvider: inherited:get(key: k, default: 'parent');
							});
						});
						oi++;
					});
					if({ redundant:length() > 0 }, {
						local String is listStr: redundant:join(separator: ', ');
						if({ m:hasModifier(kw: Keyword:REPLACE) && !m:hasModifier(kw: Keyword:MERGE) }, {
							issues:push(item: LintIssue(
								ruleId: :id(),
								line: m:line,
								isWarning: :isWarning(),
								message: "Use 'merge' instead of 'replace' on 'using' and remove inherited import(s) from " . firstProvider . ': ' . listStr
							));
						}, {
						if({ m:hasModifier(kw: Keyword:MERGE) }, {
							issues:push(item: LintIssue(
								ruleId: :id(),
								line: m:line,
								isWarning: :isWarning(),
								message: "Redundant 'using' import(s) already inherited via 'merge' from " . firstProvider . ': ' . listStr
							));
						}); });
					});
				});
				if({ m:kind == MemberKind:CLASS }, {
					:checkClassWithMap(classDef: m:nestedClass, classMap: classMap, issues: issues);
				});
				mi++;
			});
		});
	}
}
