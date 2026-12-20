#! Package base:compiler:loader
#! Synthesizes synthetic backing fields for field-ful `as ClassName(...)`
#! instance imports (including inherited imports from base classes).

Class is InstanceImportSynthesizer{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, NamedArg, CallData, Expression, Type]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', ErrorText],
		['base', 'struct', Map],
		['base', 'iterator']
	];

	Loader is loader;
	local ErrorText is errText: ();
	local Int is synthAdded: 0;
	local Map of Boolean is reportedCollisions: Map();

	replace Function is init(Loader is loader){
		:loader: loader;
	}

	## Fixed-point synthesis walk over a class list (nested classes included).
	## Iterates until no new synthetic `_import_*` fields are added so transitive
	## `as ClassName()` chains are independent of class load order.
	##
	## @param classes: Candidate [ClassInfo] definitions.
	Function is synthesizeInto([ClassInfo] is classes){
		local Boolean is changed: true;
		while { changed } {
			local Int is before: synthAdded;
			synthesizePass(classes: classes);
			changed: synthAdded > before;
		}
	}

	local Function is synthesizePass([ClassInfo] is classes){
		range 0 classes:length() { (Int is sci)
			local ClassInfo is c: classes:get(index: sci);
			times c:members:length() { (Int is mi)
				local Member is m: c:members:get(index: mi);
				if { m:name == 'using' && m:hasInit } then {
					match m:initExpr when [
						Expression:ArrayLit: local Function([Expression] is items){
							times items:length() { (Int is ii)
								match items:get(index: ii) when [
									Expression:ArrayLit: local Function([Expression] is subItems){
										local String is pkgPrefix: '';
										times subItems:length() { (Int is si)
											local Expression is seg: subItems:get(index: si);
											match seg when [
												Expression:StringLit: local Function(String is value){
													if { value != '*' } then {
														if { pkgPrefix == '' } then {
															pkgPrefix: value;
														} else {
															pkgPrefix: pkgPrefix . ':' . value;
														}
													}
												},
												Expression:UsingAs: local Function(String is className, [NamedArg] is args){
													synthesizeFor(c: c, asExpr: seg, pkgPrefix: pkgPrefix);
												},
												Expression:ArrayLit: local Function([Expression] is grpItems){
													times grpItems:length() { (Int is gi)
														local Expression is g: grpItems:get(index: gi);
														match g when [
															Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
																synthesizeFor(c: c, asExpr: g, pkgPrefix: pkgPrefix);
															},
															else: {}
														]
													}
												},
												else: {}
											]
										}
									},
									else: {}
								]
							}
						},
						else: {}
					]
				}
			}
			times c:members:length() { (Int is mi)
				local Member is m: c:members:get(index: mi);
				if { m:kind == MemberKind:CLASS } then {
					local [ClassInfo] is one: [m:nestedClass];
					synthesizePass(classes: one);
				}
			}
			# an inner class inherits the enclosing
			# chain's as-imports — its instances carry their own synthesized
			# fields, so the inherited functions dispatch on the inner.
			synthesizeInheritedImports(cls: c);
		}
	}

	## Walks [cls]'s base lattice and synthesizes each ancestor's as-entries
	## onto [cls] itself (deduplicated per target by the field-presence
	## check in synthesizeFor).
	##
	## @param cls: The class receiving the inherited imports.
	## @param visited: The visited-class set — the walk marks on entry and
	## terminates on revisit (any depth, cycles included).
	Function is synthesizeInheritedImports(ClassInfo is cls, Map of String is visited: Map()){
		synthesizeInheritedImportsFrom(target: cls, cur: cls, visited: visited);
	}

	Function is synthesizeInheritedImportsFrom(ClassInfo is target, ClassInfo is cur, Map of String is visited){
		local String is curKey: cur:namespaceJoined() . ':' . cur:name;
		if { visited:has(key: curKey) } then {
			return;
		}
		visited:set(key: curKey, value: 'true');
		each cur:baseClasses { (String is baseName)
			local ClassInfo is base: loader:findLoadedBaseClass(childCls: cur, baseName: baseName);
			if { base:name != '' } then {
				times base:members:length() { (Int is mi)
					local Member is m: base:members:get(index: mi);
					if { m:name == 'using' && m:hasInit } then {
						match m:initExpr when [
							Expression:ArrayLit: local Function([Expression] is items){
								times items:length() { (Int is ii)
									match items:get(index: ii) when [
										Expression:ArrayLit: local Function([Expression] is subItems){
											local String is pkgPrefix: '';
											times subItems:length() { (Int is si)
												local Expression is seg: subItems:get(index: si);
												match seg when [
													Expression:StringLit: local Function(String is value){
														if { value != '*' } then {
															if { pkgPrefix == '' } then {
																pkgPrefix: value;
															} else {
																pkgPrefix: pkgPrefix . ':' . value;
															}
														}
													},
													Expression:UsingAs: local Function(String is className, [NamedArg] is args){
														synthesizeFor(c: target, asExpr: seg, pkgPrefix: pkgPrefix);
													},
													Expression:ArrayLit: local Function([Expression] is grpItems){
														times grpItems:length() { (Int is gi)
															local Expression is g: grpItems:get(index: gi);
															match g when [
																Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
																	synthesizeFor(c: target, asExpr: g, pkgPrefix: pkgPrefix);
																},
																else: {}
															]
														}
													},
													else: {}
												]
											}
										},
										else: {}
									]
								}
							},
							else: {}
						]
					}
				}
				synthesizeInheritedImportsFrom(target: target, cur: base, visited: visited);
			}
		}
	}

	## Synthesizes the hidden field for one as-entry when its target is
	## field-ful. The synthesized initializer is the constructor call with
	## the as-form's literal arguments, so argument checking happens
	## through the ordinary field-init path.
	##
	## @param c: The importing class.
	## @param asExpr: The USING_AS expression node.
	Function is synthesizeFor(ClassInfo is c, Expression is asExpr, String is pkgPrefix: ''){
		local String is targetName: '';
		local [NamedArg] is asArgs: [];
		match asExpr when [
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				targetName: className;
				asArgs: args;
			},
			else: {}
		]
		local ClassInfo is target: if({ pkgPrefix != '' }, {
			loader:findLoadedClassInNamespace(name: targetName, nsJoined: pkgPrefix);
		}, {
			loader:findLoadedClass(name: targetName);
		});
		if { target:name == '' || target:fullQualifiedName() == c:fullQualifiedName() } then {
			return;
		}
		local String is alias: asExpr:usingAsAlias;
		if { alias == '' && !isFieldFul(c: target) } then {
			return;
		}
		local String is fieldName: if({ alias != '' }, { alias }, { '_import_' . targetName });
		local Boolean is already: false;
		local [Member] is members: c:members;
		local Int is mi: 0;
		while { !already && mi < members:length() } {
			local Member is m: members:get(index: mi);
			if { m:name == fieldName } then {
				# an inherited-import synthesis
				# finds the field already synthesized from the class's own
				# using (or a prior ancestor hop) — deduplicate silently. A
				# DECLARED member with that name is still a collision.
				local Boolean is isCallInit: false;
				if { m:kind == MemberKind:FIELD && m:hasInit } then {
					match m:initExpr when [
						Expression:Call: local Function(CallData is call){
							isCallInit: true;
						},
						else: {}
					]
				}
				if { isCallInit } then {
					already: true;
				} else {
					already: true;
					local String is colKey: "{{c:namespaceJoined()}}:{{c:name}}:{{fieldName}}";
					if { !reportedCollisions:has(key: colKey) } then {
						reportedCollisions:set(key: colKey, value: true);
						loader:addParseError(item: errText:errSyntheticImportCollision(fieldName: fieldName, className: c:name));
					}
				}
			}
			mi++;
		}
		if { already } then {
			return;
		}
		local Member is field: (kind: MemberKind:FIELD);
		field:name: fieldName;
		field:memberType: Type(name: targetName);
		local Expression is recv: Expression:Ident(name: targetName);
		local CallData is callData: (target: recv, name: 'init', args: asArgs);
		local Expression is ctor: Expression:Call(call: callData);
		field:hasInit: true;
		field:initExpr: ctor;
		field:setSourceFile(file: c:sourceFile);
		field:setLine(line: asExpr:line);
		members:push(item: field);
		synthAdded: synthAdded + 1;
	}

	## True when [c] declares real instance fields (held and metadata
	## pseudo-members excluded).
	##
	## @param c: Candidate [ClassInfo] definition.
	## @return: true when field-ful.
	Function of Boolean is isFieldFul(ClassInfo is c){
		local Boolean is found: false;
		local Int is mi: 0;
		while { !found && mi < c:members:length() } {
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' } then {
				found: true;
			}
			mi++;
		}
		return found;
	}
}
