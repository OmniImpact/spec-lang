#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: AccessAndVisibilityChecker.

Class is AccessAndVisibilityChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, Parameter, Member, MemberKind, ClassInfo, NamedArg, Primitive]],
		['base', 'compiler', 'checker', [TypeChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Reflection()],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	## True when the current class, or any ancestor (all parents,
	## transitively), instance-imports [className] — as-imports are
	## inherited like the fields they synthesize (§2.1).
	##
	## @param className: Receiver class name.
	## @return: true when imported somewhere up the chain.
	Function of Boolean is isAsImportedInherited(String is className){
		return importsAsAnywhere(clsName: tc:currentClassName, targetName: className);
	}

	## Whether a local or field named [name] shadows the bare-call
	## resolution (E9). Only a Function-typed binding does: the bare
	## `name(...)` form is a call, and a call resolves to a callable —
	## a non-Function local that happens to share the name (a String
	## `line` beside an imported Output:line) must not silence the
	## provider. The parser normalizes every bare call to the
	## self-receiver shape, so this guard is what keeps ordinary
	## variable names out of the call's way.
	##
	## @param name: The bare call's method name.
	## @return: true when a Function-typed local or field holds the name.
	Function of Boolean is shadowsAsFunction(String is name, Boolean is isBareCall: true){
		if { !isBareCall } then {
			return tc:fieldTypes:get(key: name, default: SemTypes:EMPTY):isFunction();
		}
		if { tc:localVars:has(key: name) } then {
			return tc:localVars:get(key: name, default: SemTypes:EMPTY):isFunction();
		}
		return tc:fieldTypes:get(key: name, default: SemTypes:EMPTY):isFunction();
	}

	## Recursive import search over the ancestor lattice.
	##
	## @param clsName: Class being visited.
	## @param targetName: The imported class name sought.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	## @return: true when found on this class or an ancestor.
	Function of Boolean is importsAsAnywhere(String is clsName, String is targetName, Map of String is visited: Map:init()){
		if { clsName == '' || clsName == 'Any' || visited:has(key: clsName) } then {
			return false;
		}
		visited:set(key: clsName, value: 'true');
		local ClassInfo is cls: tc:findClass(name: clsName);
		if { cls:name == '' } then {
			return false;
		}
		if { cls:instanceImportsAs(name: targetName) } then {
			return true;
		}
		local Boolean is viaParent: false;
		each cls:baseClasses { (String is baseName)
			if { !viaParent } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' && importsAsAnywhere(clsName: tc:classLookupKey(cls: bCls), targetName: targetName, visited: visited) } then {
					viaParent: true;
				}
			}
		}
		return viaParent;
	}

	## §2.3: collects the as-imported classes providing
	## [methodName] for the bare scope of the current class — own
	## bindings plus every ancestor's, one level deep. Order-stable
	## diagnostics; duplicates dropped.
	##
	## @param methodName: The bare-called function name.
	## @return: Provider class names in walk order.
	Function of Array of String is bareScopeProviders(String is methodName){
		local Array of String is out: Array();
		collectBareProviders(clsName: tc:currentClassName, methodName: methodName, acc: out);
		return out;
	}

	## Recursive provider collection over the ancestor lattice.
	##
	## @param clsName: Class being visited.
	## @param methodName: The bare-called function name.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	## @param acc: The provider accumulator.
	Function is collectBareProviders(String is clsName, String is methodName, Map of String is visited: Map:init(), Array of String is acc){
		if { clsName == '' || clsName == 'Any' || visited:has(key: clsName) } then {
			return;
		}
		visited:set(key: clsName, value: 'true');
		local ClassInfo is cls: tc:findClass(name: clsName);
		if { cls:name == '' } then {
			return;
		}
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						times items:length() { (Int is ii)
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is subItems){
									times subItems:length() { (Int is si)
										local Expression is seg: subItems:get(index: si);
										match seg when [
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												if { seg:usingAsAlias == '' } then {
													local Boolean is already: false;
													acc:each(action: local Function(String is got){
														if { got == className } then {
															already: true;
														}
													});
													local String is pOwner: tc:findMemberOwnerClass(className: className, memberName: methodName);
													local Boolean is isUserOwner: pOwner != '' && pOwner != 'Class'
														&& pOwner != 'Stringable' && pOwner != 'Loadable' && pOwner != 'Any' && pOwner != 'Object' && pOwner != 'Partial' && pOwner != 'Interface';
													if { !already && className != tc:currentClassName && isUserOwner } then {
														acc:add(item: className);
													}
												}
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times grpItems:length() { (Int is gi)
													local Expression is gseg: grpItems:get(index: gi);
													match gseg when [
														Expression:UsingAs: local Function(String is className, [NamedArg] is args){
															if { gseg:usingAsAlias == '' } then {
																local Boolean is already: false;
																acc:each(action: local Function(String is got){
																	if { got == className } then {
																		already: true;
																	}
																});
																local String is pOwner: tc:findMemberOwnerClass(className: className, memberName: methodName);
																local Boolean is isUserOwner: pOwner != '' && pOwner != 'Class'
																	&& pOwner != 'Stringable' && pOwner != 'Loadable' && pOwner != 'Any' && pOwner != 'Object' && pOwner != 'Partial' && pOwner != 'Interface';
																if { !already && className != tc:currentClassName && isUserOwner } then {
																	acc:add(item: className);
																}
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
					},
					else: {}
				]
			}
		}
		each cls:baseClasses { (String is baseName)
			local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
			if { bCls:name != '' } then {
				collectBareProviders(clsName: tc:classLookupKey(cls: bCls), methodName: methodName, visited: visited, acc: acc);
			}
		}
	}

	## the per-scope nested-type
	## map. Built once for [className] — own nested classes, the
	## as-imported classes' nested classes, then the base lattice (the
	## outer link serves the inner-of-inner walk) — so a bare nested
	## reference resolves with ONE lookup instead of a per-type lattice
	## walk. [nestedScopeMap] is cleared and rebuilt when the scope
	## changes, keeping the working set small.
	##
	## @param className: The class whose scope resolves the reference.
	## @param typeName: The bare nested-class name sought.
	## @return: The qualified identities, or an empty Array when none.
	Function of Array of String is nestedScopeResolve(String is className, String is typeName){
		if { tc:nestedScopeFor != className } then {
			tc:nestedScopeMap: Map();
			tc:nestedScopeFor: className;
			collectNestedScopeEntries(clsName: className);
		}
		return tc:nestedScopeMap:get(key: typeName, default: Array());
	}

	## One scope-map pass over the ancestor lattice: every visited class
	## contributes its own nested classes and its as-imported classes'
	## nested classes to [nestedScopeMap].
	##
	## @param clsName: Class being visited.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	Function is collectNestedScopeEntries(String is clsName, Map of String is visited: Map:init()){
		if { clsName == '' || clsName == 'Any' || visited:has(key: clsName) } then {
			return;
		}
		visited:set(key: clsName, value: 'true');
		local ClassInfo is cls: tc:findClass(name: clsName);
		if { cls:name == '' } then {
			return;
		}
		# Own nested classes.
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				appendNestedScopeEntry(bare: m:nestedClass:name, q: m:nestedClass:qualifiedName());
			}
		}
		# The as-imported classes' nested classes.
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						times items:length() { (Int is ii)
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									times segs:length() { (Int is si)
										match segs:get(index: si) when [
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												local ClassInfo is provCls: tc:findClass(name: className);
												if { provCls:name != '' } then {
													times provCls:members:length() { (Int is nmi)
														local Member is nm: provCls:members:get(index: nmi);
														if { nm:kind == MemberKind:CLASS } then {
															appendNestedScopeEntry(bare: nm:nestedClass:name, q: nm:nestedClass:qualifiedName());
														}
													}
												}
											},
											Expression:ArrayLit: local Function([Expression] is grp){
												times grp:length() { (Int is gi)
													match grp:get(index: gi) when [
														Expression:UsingAs: local Function(String is gClassName, [NamedArg] is _ga){
															local ClassInfo is provCls: tc:findClass(name: gClassName);
															if { provCls:name != '' } then {
																times provCls:members:length() { (Int is nmi)
																	local Member is nm: provCls:members:get(index: nmi);
																	if { nm:kind == MemberKind:CLASS } then {
																		appendNestedScopeEntry(bare: nm:nestedClass:name, q: nm:nestedClass:qualifiedName());
																	}
																}
															}
														}
													] default {}
												}
											}
										] default {}
									}
								}
							] default {}
						}
					}
				] default {}
			}
		}
		each cls:baseClasses { (String is baseName)
			local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
			if { bCls:name != '' } then {
				collectNestedScopeEntries(clsName: tc:classLookupKey(cls: bCls), visited: visited);
			}
		}
	}

	## Adds one qualified identity under its bare name, deduplicating.
	##
	## @param bare: The nested class's bare name (the map key).
	## @param q: The qualified identity ('Outer:Inner').
	Function is appendNestedScopeEntry(String is bare, String is q){
		if { bare == '' || q == '' } then {
			return;
		}
		if { !tc:nestedScopeMap:has(key: bare) } then {
			tc:nestedScopeMap:set(key: bare, value: Array([q]));
		} else {
			local Array of String is cur: tc:nestedScopeMap:get(key: bare, default: Array());
			local Boolean is dup: false;
			cur:each(action: local Function(String is got){
				if { got == q } then {
					dup: true;
				}
			});
			if { !dup } then {
				cur:add(item: q);
			}
		}
	}

	## True when an ancestor of [className] (any parent, transitively)
	## declares [methodName] as a method. The starting class's own members
	## are excluded — an overload group on the class itself is legal.
	##
	## @param className: The class whose ancestors are walked.
	## @param methodName: The member name.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	## @return: true when an ancestor declares the name.
	Function of Boolean is ancestorDeclares(String is className, String is methodName, Map of String is visited: Map:init()){
		if { className == '' || className == 'Any' || visited:has(key: className) } then {
			return false;
		}
		visited:set(key: className, value: 'true');
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			local Array of String is parts: className:split(delimiter: ':');
			cls: tc:findClass(name: parts:get(index: 0));
		}
		if { cls:name == '' } then {
			return false;
		}
		local Boolean is viaParent: false;
		each cls:baseClasses { (String is baseName)
			if { !viaParent } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' && declaresOrInherits(className: tc:classLookupKey(cls: bCls), methodName: methodName, visited: visited) } then {
					viaParent: true;
				}
			}
		}
		return viaParent;
	}

	## True when [className] declares [methodName] or inherits it from an
	## ancestor (all parents walked, nearest declaration wins).
	##
	## @param className: Class being visited.
	## @param methodName: The member name.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	## @return: true when declared here or inherited.
	Function of Boolean is declaresOrInherits(String is className, String is methodName, Map of String is visited: Map:init()){
		if { className == '' || className == 'Any' || visited:has(key: className) } then {
			return false;
		}
		visited:set(key: className, value: 'true');
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			local Array of String is parts: className:split(delimiter: ':');
			cls: tc:findClass(name: parts:get(index: 0));
		}
		if { cls:name == '' } then {
			return false;
		}
		local Boolean is found: false;
		local Int is mi: 0;
		while { !found && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == methodName } then {
				found: true;
			}
			mi++;
		}
		if { found } then {
			return true;
		}
		local Boolean is viaParent: false;
		each cls:baseClasses { (String is baseName)
			if { !viaParent } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' && declaresOrInherits(className: tc:classLookupKey(cls: bCls), methodName: methodName, visited: visited) } then {
					viaParent: true;
				}
			}
		}
		return viaParent;
	}

	## True when the nearest declaring ancestor of [methodName] above
	## [className] carries an overload group (two or more same-name
	## methods) — such names cannot be replaced or merged. The starting
	## class's own members are excluded.
	##
	## @param className: The class whose ancestors are walked.
	## @param methodName: The member name.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	## @return: true when the inherited name is overloaded.
	Function of Boolean is ancestorOverloaded(String is className, String is methodName, Map of String is visited: Map:init()){
		if { className == '' || className == 'Any' || visited:has(key: className) } then {
			return false;
		}
		visited:set(key: className, value: 'true');
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			local Array of String is parts: className:split(delimiter: ':');
			cls: tc:findClass(name: parts:get(index: 0));
		}
		if { cls:name == '' } then {
			return false;
		}
		local Boolean is viaParent: false;
		each cls:baseClasses { (String is baseName)
			if { !viaParent } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' && nearestGroupOverloaded(className: tc:classLookupKey(cls: bCls), methodName: methodName, visited: visited) } then {
					viaParent: true;
				}
			}
		}
		return viaParent;
	}

	## True when the nearest declaration of [methodName] at or above
	## [className] is an overload group.
	##
	## @param className: Class being visited.
	## @param methodName: The member name.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	## @return: true when the nearest declaration is overloaded.
	Function of Boolean is nearestGroupOverloaded(String is className, String is methodName, Map of String is visited: Map:init()){
		if { className == '' || className == 'Any' || visited:has(key: className) } then {
			return false;
		}
		visited:set(key: className, value: 'true');
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			local Array of String is parts: className:split(delimiter: ':');
			cls: tc:findClass(name: parts:get(index: 0));
		}
		if { cls:name == '' } then {
			return false;
		}
		local Int is groupSize: 0;
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == methodName } then {
				groupSize++;
			}
		}
		if { groupSize >= 2 } then {
			return true;
		}
		if { groupSize == 1 } then {
			return false;
		}
		local Boolean is viaParent: false;
		each cls:baseClasses { (String is baseName)
			if { !viaParent } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' && nearestGroupOverloaded(className: tc:classLookupKey(cls: bCls), methodName: methodName, visited: visited) } then {
					viaParent: true;
				}
			}
		}
		return viaParent;
	}

	## §I.1: validates every class's same-name METHOD groups —
	## identical signatures are the duplicate error; overload groups must
	## declare concrete parameter types and must not shadow an inherited
	## name (the virtual machinery is name-keyed; overloads dispatch
	## directly). The per-member body nests instead of returning early: an
	## iteration closure's early `return` compiles to a loop `break`.
	local Function is checkOverloadGroupLegality(ClassInfo is c, Member is m){
		local [Member] is members: c:members;
		local Int is a: 0;
		while { a < members:length() } {
			local Member is ma: members:get(index: a);
			if { ma:kind == MemberKind:METHOD && ma:name == m:name } then {
				local Int is b: a + 1;
				while { b < members:length() } {
					local Member is mb: members:get(index: b);
					if { mb:kind == MemberKind:METHOD && mb:name == m:name && checkerSameSignature(a: ma, b: mb) } then {
						tc:addError(line: m:line, msg: "Methods '{{m:name}}' in class '{{c:name}}' declare identical signatures; overloads must differ (§I.1).");
					}
					b++;
				}
			}
			a++;
		}
		local Boolean is nonConcrete: false;
		local Int is gi: 0;
		while { !nonConcrete && gi < members:length() } {
			local Member is g: members:get(index: gi);
			if { g:kind == MemberKind:METHOD && g:name == m:name } then {
				local Boolean is sharesArity: overloadSharesArity(members: members, target: g, name: m:name);
				local Int is gpi: 0;
				while { gpi < g:params:length() && !nonConcrete } {
					local String is pt: g:params:get(index: gpi):paramType:name;
					if { pt == '' || pt == Primitive:ANY:value() || (sharesArity && tc:strListHas(xs: c:typeParams, target: pt)) } then {
						nonConcrete: true;
					}
					gpi++;
				}
			}
			gi++;
		}
		if { nonConcrete } then {
			tc:addError(line: m:line, msg: "Overloaded method '{{m:name}}' must declare concrete parameter types (§I.3).");
		}
		if { m:name != 'init' && m:name != 'SpecErrorHandler' && ancestorDeclares(className: c:name, methodName: m:name) } then {
			tc:addError(line: m:line, msg: "Cannot overload '{{m:name}}': the name is declared on an ancestor (§I.3).");
		}
	}

	local Function of Boolean is overloadSharesArity([Member] is members, Member is target, String is name){
		local Int is oi: 0;
		while { oi < members:length() } {
			local Member is other: members:get(index: oi);
			if { other != target && other:kind == MemberKind:METHOD && other:name == name && other:params:length() == target:params:length() } then {
				return true;
			}
			oi++;
		}
		return false;
	}

	local Function is checkClassOverloadLegality(ClassInfo is c){
		local [Member] is members: c:members;
		local Int is i: 0;
		while { i < members:length() } {
			local Member is m: members:get(index: i);
			if { m:kind == MemberKind:METHOD } then {
				local Boolean is earlier: false;
				local Int is ei: 0;
				while { !earlier && ei < i } {
					local Member is g: members:get(index: ei);
					if { g:kind == MemberKind:METHOD && g:name == m:name } then { earlier: true; }
					ei++;
				}
				if { !earlier } then {
					local Int is groupSize: 0;
					times members:length() { (Int is gi)
						local Member is g: members:get(index: gi);
						if { g:kind == MemberKind:METHOD && g:name == m:name } then { groupSize++; }
					}
					if { groupSize >= 2 } then {
						checkOverloadGroupLegality(c: c, m: m);
					}
				}
			}
			i++;
		}
	}

	Function is checkOverloadLegality(){
		times tc:programClasses:length() { (Int is pci)
			checkClassOverloadLegality(c: tc:programClasses:get(index: pci));
		}
	}

	## §I.1: signature equality for the legality pass —
	## parameter count, names, and types all equal; type spellings are
	## canonicalized before comparison.
	##
	## @param a: First member.
	## @param b: Second member.
	## @return: true when signatures are identical.
	Function of Boolean is checkerSameSignature(Member is a, Member is b){
		if { a:params:length() != b:params:length() } then {
			return false;
		}
		local Boolean is same: true;
		local Int is idx: 0;
		while { same && idx < a:params:length() } {
			local Parameter is pa: a:params:get(index: idx);
			local Parameter is pb: b:params:get(index: idx);
			if { pa:name != pb:name || !tc:semReturnTypeFromAst(t: pa:paramType):equals(other: tc:semReturnTypeFromAst(t: pb:paramType)) } then {
				same: false;
			}
			idx++;
		}
		return same;
	}

	## §I.6: the import gate. True when [targetName] is
	## usable by [className] in type positions and for construction:
	## the X3 stratum, the class itself, an ancestor, the same source
	## file, or any using entry of the class or its ancestors (type
	## imports, as-imports, and package wildcards all grant).
	##
	## @param className: The enclosing class.
	## @param targetName: The referenced class name.
	## @return: true when access is granted.
	Function of Boolean is classHasAccess(String is className, String is targetName){
		local Boolean is isBuiltin: targetName == '' || tc:isPrimitive(t: targetName)
			|| targetName == 'Array' || targetName == 'Map' || targetName == 'List'
			|| targetName == 'Str' || targetName == 'String' || targetName == 'SpecError'
			|| targetName == 'Mergeable' || targetName == 'Function' || targetName == 'LoopControl';
		if { isBuiltin } then {
			return true;
		}
		return accessInClass(className: className, targetName: targetName);
	}

	## True when segment array [fullSegs] equals [prefixSegs] or begins with [prefixSegs] as a package prefix.
	Function of Boolean is namespaceHasPrefix(Array of String is fullSegs, Array of String is prefixSegs){
		if { prefixSegs:length() == 0 || fullSegs:length() < prefixSegs:length() } then {
			return false;
		}
		local Int is i: 0;
		while { i < prefixSegs:length() } {
			if { fullSegs:get(index: i) != prefixSegs:get(index: i) } then {
				return false;
			}
			i: i + 1;
		}
		return true;
	}

	## True when segment array [segs] exactly equals [want].
	Function of Boolean is namespaceEquals(Array of String is segs, Array of String is want){
		if { segs:length() != want:length() } then {
			return false;
		}
		return namespaceHasPrefix(fullSegs: segs, prefixSegs: want);
	}

	## The compilation-unit grant: any class declared in [sourceFile] is
	## accessible, and any same-file class's using entries grant the
	## target (type import, as-import, or package wildcard).
	##
	## @param sourceFile: The visiting class's source file.
	## @param targetName: The referenced class name.
	## @param targetNsSegs: The target's declared namespace segments ([] when unknown).
	## @return: true when the file grants access.
	Function of Boolean is fileGrants(String is sourceFile, String is targetName, Array of String is targetNsSegs){
		# An empty sourceFile is one anonymous unit (the self-checking
		# snippets): its classes grant one another.
		local Boolean is granted: false;
		local Int is pci: 0;
		while { !granted && pci < tc:programClasses:length() } {
			local ClassInfo is c: tc:programClasses:get(index: pci);
			if { c:sourceFile == sourceFile } then {
				# the flattened nested classes match their qualified
				# identity too — the outer's own rewritten references
				# ('LibA:Helper') grant as the bare declaration does.
				if { c:name == targetName || c:qualifiedName() == targetName } then {
					return true;
				}
				local Int is mi: 0;
				while { !granted && mi < c:members:length() } {
					local Member is m: c:members:get(index: mi);
					if { m:name == 'using' && m:hasInit } then {
						match m:initExpr when [
							Expression:ArrayLit: local Function([Expression] is items){
								local Int is ii: 0;
								while { !granted && ii < items:length() } {
									match items:get(index: ii) when [
										Expression:ArrayLit: local Function([Expression] is segs){
											local String is terminal: '';
											local Array of String is terminals: Array();
											local Array of String is nsSegs: Array();
											times segs:length() { (Int is si)
												match segs:get(index: si) when [
													Expression:Ident: local Function(String is s){
														terminal: s;
													},
													Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
														terminal: target;
														match inner when [
															Expression:Ident: local Function(String is orig){
																terminals:add(item: orig);
															}
														] default {}
													},
													Expression:UsingAs: local Function(String is className, [NamedArg] is args){
														terminal: className;
													},
													Expression:ArrayLit: local Function([Expression] is grpItems){
														times grpItems:length() { (Int is gi)
															match grpItems:get(index: gi) when [
																Expression:Ident: local Function(String is gs){
																	terminals:add(item: gs);
																},
																Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
																	terminals:add(item: target);
																	match inner when [
																		Expression:Ident: local Function(String is orig){
																			terminals:add(item: orig);
																		}
																	] default {}
																},
																Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
																	terminals:add(item: gclassName);
																}
															] default {}
														}
													},
													Expression:StringLit: local Function(String is s){
														if { s != '*' } then {
															nsSegs:add(item: s);
														}
													}
												] default {
												}
											}
											# The as-form and plain type import both grant the class
											# itself (type annotations, construction, static/instance
											# calls) as well as qualified nested references ('Outer:Inner').
											local String is targetRoot: targetName:split(delimiter: ':'):get(index: 0);
											if { terminal == targetName || terminal == targetRoot } then {
												granted: true;
											}
											terminals:each(action: local Function(String is tm){
												if { tm == targetName || tm == targetRoot } then {
													granted: true;
												}
											});
											if {
												terminal == ''
												&& terminals:length() == 0
												&& targetNsSegs:length() > 0
												&& namespaceHasPrefix(fullSegs: targetNsSegs, prefixSegs: nsSegs)
											} then {
												granted: true;
											}
										}
									] default {
									}
									ii++;
								}
							}
						] default {
						}
					}
					mi++;
				}
			}
			pci++;
		}
		return granted;
	}

	local Function of Boolean is usingSegsGrantTarget([Expression] is segs, String is targetName, Array of String is targetNsSegs){
		local String is terminal: '';
		local Array of String is terminals: Array();
		local Array of String is nsSegs: Array();
		times segs:length() { (Int is si)
			match segs:get(index: si) when [
				Expression:Ident: local Function(String is s){ terminal: s; },
				Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
					terminal: target;
					match inner when [
						Expression:Ident: local Function(String is orig){ terminals:add(item: orig); }
					] default {}
				},
				Expression:UsingAs: local Function(String is className, [NamedArg] is args){ terminal: className; },
				Expression:ArrayLit: local Function([Expression] is grpItems){
					times grpItems:length() { (Int is gi)
						match grpItems:get(index: gi) when [
							Expression:Ident: local Function(String is gs){ terminals:add(item: gs); },
							Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
								terminals:add(item: target);
								match inner when [
									Expression:Ident: local Function(String is orig){ terminals:add(item: orig); }
								] default {}
							},
							Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){ terminals:add(item: gclassName); }
						] default {}
					}
				},
				Expression:StringLit: local Function(String is s){
					if { s != '*' } then { nsSegs:add(item: s); }
				}
			] default {}
		}
		local String is targetRoot: targetName:split(delimiter: ':'):get(index: 0);
		if { terminal == targetName || terminal == targetRoot } then { return true; }
		local Boolean is matched: false;
		terminals:each(action: local Function(String is tm){
			if { tm == targetName || tm == targetRoot } then { matched: true; }
		});
		if { matched } then { return true; }
		return terminal == '' && terminals:length() == 0 && targetNsSegs:length() > 0
			&& namespaceHasPrefix(fullSegs: targetNsSegs, prefixSegs: nsSegs);
	}

	## Recursive access walk over the ancestor lattice.
	##
	## @param className: Class being visited.
	## @param targetName: The referenced class name.
	## @param visited: The visited-class set — the walk marks on entry
	## and terminates on revisit (any depth, cycles included).
	## @return: true when access is granted at this level or above.
	Function of Boolean is accessInClass(String is className, String is targetName, Map of String is visited: Map:init()){
		if { visited:has(key: className) || className == '' } then {
			return false;
		}
		visited:set(key: className, value: 'true');
		if { className == targetName } then {
			return true;
		}
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			local Array of String is parts: className:split(delimiter: ':');
			cls: tc:findClass(name: parts:get(index: 0));
		}
		if { cls:name == '' } then {
			return false;
		}
		local Array of String is targetNsSegs: Array();
		local ClassInfo is tgt: tc:findClass(name: targetName);
		if { tgt:name != '' } then {
			targetNsSegs: tgt:namespaceSegments();
		}
		# The file's compilation unit: same-file classes are accessible, and
		# every same-file class's using declaration grants (nested classes
		# live under the outer class's using).
		if { fileGrants(sourceFile: cls:sourceFile, targetName: targetName, targetNsSegs: targetNsSegs) } then {
			return true;
		}
		local Boolean is granted: false;
		local Int is mi: 0;
		while { !granted && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { !granted && ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									if { usingSegsGrantTarget(segs: segs, targetName: targetName, targetNsSegs: targetNsSegs) } then {
										granted: true;
									}
								}
							] default {}
							ii++;
						}
					}
				] default {}
			}
			mi++;
		}
		if { granted } then {
			return true;
		}
		local Boolean is viaParent: false;
		each cls:baseClasses { (String is baseName)
			if { !viaParent } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' && accessInClass(className: tc:classLookupKey(cls: bCls), targetName: targetName, visited: visited) } then {
					viaParent: true;
				}
			}
		}
		return viaParent;
	}

	## §I.6: gates a declared type — the base name and every
		## type argument must be accessible from the enclosing class.

	##
	## @param t: The declared type.
	## @param line: The declaration's source line.
	Function is validateTypeAccess(Type is t, Int is line){
		if { t:isReadOnly() || t:isQueue() } then {
			if { t:params:length() >= 1 } then {
				validateTypeAccess(t: t:params:get(index: 0), line: line);
			}
			return;
		}
		if { t:isAtomic() } then {
			if { t:params:length() >= 1 } then {
				local Type is innerT: t:params:get(index: 0);
				validateTypeAccess(t: innerT, line: line);
				local Boolean is isTypeParam: tc:strListHas(xs: tc:currentClassDef:typeParams, target: innerT:name)
					|| tc:currentMethodTypeParams:has(key: innerT:name);
				if { !isTypeParam } then {
					local SemType is innerSem: tc:semTypeFromAst(t: innerT);
					if { !innerSem:isAtomicCapableScalar() } then {
						tc:addError(line: line, msg: "Atomic type '|{{innerSem:toDisplayString()}}|' only supports primitive scalar types (Int, Float, Boolean, etc.).");
					}
				}
			}
			return;
		}
		if { t:name == '' } then {
			return;
		}
		if { t:name == '|' } then {
			times t:params:length() { (Int is pi)
				validateTypeAccess(t: t:params:get(index: pi), line: line);
			}
			return;
		}
		if { t:name:startsWith(prefix: 'Function:') } then {
			tc:addError(line: line, msg: "Function type must use 'Function of <Ret>' or 'Function[<Arg>, <Ret>]', not colon syntax.");
			return;
		}
		# the bare nested-class
		# reference resolves through the per-scope map — one lookup. Exactly
		# one provider rewrites the type to its qualified identity (the
		# parent grant covers it downstream); several collide and force the
		# qualification — the same rule the bare function calls run.
		if { !t:name:contains(needle: ':') } then {
			local Array of String is provs: nestedScopeResolve(className: tc:currentClassName, typeName: t:name);
			if { provs:length() == 1 } then {
				t:name: provs:get(index: 0);
			}
			if { provs:length() > 1 } then {
				local String is listed: '';
				provs:each(action: local Function(String is p){
					if { listed == '' } then {
						listed: p;
					} else {
						listed: "{{listed}} and {{p}}";
					}
				});
				tc:addError(line: line, msg: "Type '{{t:name}}' is provided by {{listed}}; qualify the reference.");
				return;
			}
		}
		if { tc:isRegisteredClassName(name: t:name) && !classHasAccess(className: tc:currentClassName, targetName: t:name) } then {
			tc:addError(line: line, msg: "'{{t:name}}' is not imported by '{{tc:currentClassName}}'; add it to the using declaration (§I.6).");
		} else {
			local Boolean is isUnknownType: !tc:isPrimitive(t: t:name) && !tc:isRegisteredClassName(name: t:name)
				&& !tc:isSimpleEnumName(name: t:name)
				&& !tc:strListHas(xs: tc:currentClassDef:typeParams, target: t:name)
				&& !tc:currentMethodTypeParams:has(key: t:name);
			if { isUnknownType } then {
				tc:addError(line: line, msg: "Unknown or unimported type '{{t:name}}' in '{{tc:currentClassName}}'.");
			}
		}
		times t:params:length() { (Int is pi)
			validateTypeAccess(t: t:params:get(index: pi), line: line);
		}
	}
}
