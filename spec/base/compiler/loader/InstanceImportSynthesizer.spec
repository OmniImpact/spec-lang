#! Package base:compiler:loader
#! Synthesizes synthetic backing fields for field-ful `as ClassName(...)`
#! instance imports (including inherited imports from base classes).

Class is InstanceImportSynthesizer{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, NamedArg, CallData, Expression, Type]],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', ErrorText],
		['base', 'struct', Map],
		['base', 'iterator']
	];

	Loader is loader;
	local ErrorText is errText: ErrorText();

	replace Function is init(Loader is loader){
		:loader: loader;
	}

	## Recursive synthesis walk over a class list (nested classes included).
	##
	## @param classes: Candidate [ClassInfo] definitions.
	Function is synthesizeInto([ClassInfo] is classes){
		range(start: 0, end: classes:length(), worker: local Function(Int is sci){
			local ClassInfo is c: classes:get(index: sci);
			times(count: c:members:length(), worker: local Function(Int is mi){
				local Member is m: c:members:get(index: mi);
				if({ m:name == 'using' && m:hasInit }, {
					match(on: m:initExpr, when: [
						Expression:ArrayLit: local Function([Expression] is items){
							times(count: items:length(), worker: local Function(Int is ii){
								match(on: items:get(index: ii), when: [
									Expression:ArrayLit: local Function([Expression] is subItems){
										local String is pkgPrefix: '';
										times(count: subItems:length(), worker: local Function(Int is si){
											local Expression is seg: subItems:get(index: si);
											match(on: seg, when: [
												Expression:StringLit: local Function(String is value){
													if({ value != '*' }, {
														if({ pkgPrefix == '' }, {
															pkgPrefix: value;
														}, {
															pkgPrefix: pkgPrefix . ':' . value;
														});
													});
												},
												Expression:UsingAs: local Function(String is className, [NamedArg] is args){
													synthesizeFor(c: c, asExpr: seg, pkgPrefix: pkgPrefix);
												},
												Expression:ArrayLit: local Function([Expression] is grpItems){
													times(count: grpItems:length(), worker: local Function(Int is gi){
														local Expression is g: grpItems:get(index: gi);
														match(on: g, when: [
															Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
																synthesizeFor(c: c, asExpr: g, pkgPrefix: pkgPrefix);
															},
															else: {}
														]);
													});
												},
												else: {}
											]);
										});
									},
									else: {}
								]);
							});
						},
						else: {}
					]);
				});
			});
			times(count: c:members:length(), worker: local Function(Int is mi){
				local Member is m: c:members:get(index: mi);
				if({ m:kind == MemberKind:CLASS }, {
					local [ClassInfo] is one: [m:nestedClass];
					synthesizeInto(classes: one);
				});
			});
			# an inner class inherits the enclosing
			# chain's as-imports — its instances carry their own synthesized
			# fields, so the inherited functions dispatch on the inner.
			synthesizeInheritedImports(cls: c);
		});
	}

	## Walks [cls]'s base lattice and synthesizes each ancestor's as-entries
	## onto [cls] itself (deduplicated per target by the field-presence
	## check in synthesizeFor).
	##
	## @param cls: The class receiving the inherited imports.
	## @param visited: The visited-class set — the walk marks on entry and
	## terminates on revisit (any depth, cycles included).
	Function is synthesizeInheritedImports(ClassInfo is cls, Map of String to String is visited: Map()){
		synthesizeInheritedImportsFrom(target: cls, cur: cls, visited: visited);
	}

	Function is synthesizeInheritedImportsFrom(ClassInfo is target, ClassInfo is cur, Map of String to String is visited){
		local String is curKey: cur:namespaceJoined() . ':' . cur:name;
		if({ visited:has(key: curKey) }, {
			return;
		});
		visited:set(key: curKey, value: 'true');
		each(list: cur:baseClasses, action: local Function(String is baseName){
			local ClassInfo is base: loader:findLoadedBaseClass(childCls: cur, baseName: baseName);
			if({ base:name != '' }, {
				times(count: base:members:length(), worker: local Function(Int is mi){
					local Member is m: base:members:get(index: mi);
					if({ m:name == 'using' && m:hasInit }, {
						match(on: m:initExpr, when: [
							Expression:ArrayLit: local Function([Expression] is items){
								times(count: items:length(), worker: local Function(Int is ii){
									match(on: items:get(index: ii), when: [
										Expression:ArrayLit: local Function([Expression] is subItems){
											local String is pkgPrefix: '';
											times(count: subItems:length(), worker: local Function(Int is si){
												local Expression is seg: subItems:get(index: si);
												match(on: seg, when: [
													Expression:StringLit: local Function(String is value){
														if({ value != '*' }, {
															if({ pkgPrefix == '' }, {
																pkgPrefix: value;
															}, {
																pkgPrefix: pkgPrefix . ':' . value;
															});
														});
													},
													Expression:UsingAs: local Function(String is className, [NamedArg] is args){
														synthesizeFor(c: target, asExpr: seg, pkgPrefix: pkgPrefix);
													},
													Expression:ArrayLit: local Function([Expression] is grpItems){
														times(count: grpItems:length(), worker: local Function(Int is gi){
															local Expression is g: grpItems:get(index: gi);
															match(on: g, when: [
																Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
																	synthesizeFor(c: target, asExpr: g, pkgPrefix: pkgPrefix);
																},
																else: {}
															]);
														});
													},
													else: {}
												]);
											});
										},
										else: {}
									]);
								});
							},
							else: {}
						]);
					});
				});
				synthesizeInheritedImportsFrom(target: target, cur: base, visited: visited);
			});
		});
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
		match(on: asExpr, when: [
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				targetName: className;
				asArgs: args;
			},
			else: {}
		]);
		local ClassInfo is target: if({ pkgPrefix != '' }, {
			loader:findLoadedClassInNamespace(name: targetName, nsJoined: pkgPrefix);
		}, {
			loader:findLoadedClass(name: targetName);
		});
		if({ target:name == '' }, {
			return;
		});
		local String is alias: asExpr:usingAsAlias;
		if({ alias == '' && !isFieldFul(c: target) }, {
			return;
		});
		local String is fieldName: if({ alias != '' }, { alias }, { '_import_' . targetName });
		local Boolean is already: false;
		local [Member] is members: c:members;
		while([Int is mi: 0], { !already && mi < members:length() }, {
			local Member is m: members:get(index: mi);
			if({ m:name == fieldName }, {
				# an inherited-import synthesis
				# finds the field already synthesized from the class's own
				# using (or a prior ancestor hop) — deduplicate silently. A
				# DECLARED member with that name is still a collision.
				local Boolean is isCallInit: false;
				if({ m:kind == MemberKind:FIELD && m:hasInit }, {
					match(on: m:initExpr, when: [
						Expression:Call: local Function(CallData is call){
							isCallInit: true;
						},
						else: {}
					]);
				});
				if({ isCallInit }, {
					already: true;
				}, {
					loader:addParseError(item: errText:errSyntheticImportCollision(fieldName: fieldName, className: c:name));
				});
			});
			mi++;
		});
		if({ already }, {
			return;
		});
		local Member is field: Member(kind: MemberKind:FIELD);
		field:name: fieldName;
		field:memberType: Type(name: targetName);
		local Expression is recv: Expression:Ident(name: targetName);
		local CallData is callData: CallData(target: recv, name: 'init', args: asArgs);
		local Expression is ctor: Expression:Call(call: callData);
		field:hasInit: true;
		field:initExpr: ctor;
		field:setSourceFile(file: c:sourceFile);
		field:setLine(line: asExpr:line);
		members:push(item: field);
	}

	## True when [c] declares real fields (metadata pseudo-members excluded).
	##
	## @param c: Candidate [ClassInfo] definition.
	## @return: true when field-ful.
	Function of Boolean is isFieldFul(ClassInfo is c){
		local Boolean is found: false;
		while([Int is mi: 0], { !found && mi < c:members:length() }, {
			local Member is m: c:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' }, {
				found: true;
			});
			mi++;
		});
		return found;
	}
}
