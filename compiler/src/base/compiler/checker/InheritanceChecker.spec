#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: InheritanceChecker.

Class is InheritanceChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, Parameter, Member, MemberKind, ClassInfo, ContractMethod, MetadataField, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', [TypeChecker, CheckerScopeState, SysAbiChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	## Finds the nearest parent implementation of a method (merge target),
	## walking base classes in declaration order.
	##
	## @param className: Child class whose parents are searched.
	## @param methodName: Method name to locate.
	## @return: The parent member, or an empty-named one when absent.
	Function of Member is findFirstSuperMethod(String is className, String is methodName){
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return Member(kind: MemberKind:FIELD);
		}
		local Member is res: (kind: MemberKind:FIELD);
		each cls:baseClasses { (String is baseName)
			if { res:name == '' } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					local Member is m: tc:lookupAnyMember(className: tc:classLookupKey(cls: bCls), methodName: methodName);
					if { m:kind == MemberKind:METHOD } then {
						res: m;
					}
				}
			}
		}
		return res;
	}

	## Collects every ancestor class declaring a concrete implementation of a
	## method, deduplicating shared bases by name.
	##
	## @param className: Class whose ancestors are searched.
	## @param methodName: Method name to collect.
	## @param seen: Dedup map of visited class names.
	## @param acc: Output array of declaring class names.
	Function is collectConcreteDeclarers(String is className, String is methodName, Map of String is seen, Array of String is acc){
		if { seen:has(key: className) } then {
			return;
		}
		seen:set(key: className, value: 'true');
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return;
		}
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == methodName && (m:body:length() > 0 || (cls:bodiesOmitted && !m:isAbstract)) } then {
				local Boolean is present: false;
				acc:each(action: local Function(String is n){
					if { !present && n == className } then {
						present: true;
					}
				});
				if { !present } then {
					acc:add(item: className);
				}
			}
		}
		each cls:baseClasses { (String is baseName)
			local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
			if { bCls:name != '' } then {
				collectConcreteDeclarers(className: tc:classLookupKey(cls: bCls), methodName: methodName, seen: seen, acc: acc);
			}
		}
	}

	## Finds a member of any kind with the given name across all ancestors.
	##
	## @param className: Starting class whose bases are searched.
	## @param memberName: Member name to locate.
	## @return: The ancestor member, or an empty-named one when absent.
	Function of Member is findAncestorMember(String is className, String is memberName){
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return Member(kind: MemberKind:FIELD);
		}
		local Member is res: (kind: MemberKind:FIELD);
		each cls:baseClasses { (String is baseName)
			if { res:name == '' } then {
				local ClassInfo is anc: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { anc:name != '' } then {
					local Int is mi: 0;
					while { res:name == '' && mi < anc:members:length() } {
						local Member is m: anc:members:get(index: mi);
						if { m:name == memberName } then {
							res: m;
						}
						mi++;
					}
				}
			}
		}
		if { res:name == '' } then {
			each cls:baseClasses { (String is baseName)
				if { res:name == '' } then {
					local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
					if { bCls:name != '' } then {
						res: findAncestorMember(className: tc:classLookupKey(cls: bCls), memberName: memberName);
					}
				}
			}
		}
		return res;
	}

	## Finds the nearest ancestor class declaring a member with the name.
	##
	## @param className: Starting class whose bases are searched.
	## @param memberName: Member name to locate.
	## @return: The declaring ancestor\'s name, or '' when absent.
	Function of String is findMemberOwnerClass(String is className, String is memberName){
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return '';
		}
		local String is owner: '';
		local Int is mi: 0;
		while { owner == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == memberName } then {
				owner: cls:name;
			}
			mi++;
		}
		if { owner != '' } then {
			return owner;
		}
		each cls:baseClasses { (String is baseName)
			if { owner == '' } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					owner: findMemberOwnerClass(className: tc:classLookupKey(cls: bCls), memberName: memberName);
				}
			}
		}
		return owner;
	}

	## Finds the nearest class (self, then ancestors) declaring a HELD
	## FIELD with the name. The class-name prefix
	## reaches exactly these members.
	##
	## @param className: Starting class whose bases are searched.
	## @param memberName: Member name to locate.
	## @return: The declaring class\'s name, or '' when absent.
	Function of String is findHeldOwnerClass(String is className, String is memberName){
		if { className == '' || className == tc:names:anyName() } then {
			return '';
		}
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return '';
		}
		local String is owner: '';
		local Int is mi: 0;
		while { owner == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == memberName && m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) } then {
				owner: cls:name;
			}
			mi++;
		}
		if { owner != '' } then {
			return owner;
		}
		each cls:baseClasses { (String is baseName)
			if { owner == '' } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					owner: findHeldOwnerClass(className: tc:classLookupKey(cls: bCls), memberName: memberName);
				}
			}
		}
		return owner;
	}

	## Finds the nearest HELD FIELD declaration (own, then ancestors).
	##
	## @param className: Starting class whose bases are searched.
	## @param memberName: Member name to locate.
	## @return: The member, or an empty-named one when absent.
	Function of Member is findHeldMember(String is className, String is memberName, Map of String is visited: Map()){
		if { visited:has(key: className) || className == '' } then {
			return Member(kind: MemberKind:FIELD);
		}
		visited:set(key: className, value: 'true');
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return Member(kind: MemberKind:FIELD);
		}
		local Member is res: (kind: MemberKind:FIELD);
		local Int is mi: 0;
		while { res:name == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == memberName && m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) } then {
				res: m;
			}
			mi++;
		}
		if { res:name != '' } then {
			return res;
		}
		each cls:baseClasses { (String is baseName)
			if { res:name == '' } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					res: findHeldMember(className: tc:classLookupKey(cls: bCls), memberName: memberName, visited: visited);
				}
			}
		}
		return res;
	}

	## Finds the nearest HELD FUNCTION declaration (own, then ancestors).
	##
	## @param className: Starting class whose bases are searched.
	## @param methodName: Held function name to locate.
	## @return: The member, or an empty-named one when absent.
	Function of Member is findHeldMethod(String is className, String is methodName){
		if { className == '' || className == tc:names:anyName() } then {
			return Member(kind: MemberKind:METHOD);
		}
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return Member(kind: MemberKind:METHOD);
		}
		local Member is res: (kind: MemberKind:METHOD);
		local Int is mi: 0;
		while { res:name == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == methodName && m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:HELD) } then {
				res: m;
			}
			mi++;
		}
		if { res:name != '' } then {
			return res;
		}
		each cls:baseClasses { (String is baseName)
			if { res:name == '' } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					res: findHeldMethod(className: tc:classLookupKey(cls: bCls), methodName: methodName);
				}
			}
		}
		return res;
	}

	## Finds the nearest class declaring a HELD FUNCTION with the name
	## (nearest declaration wins).
	##
	## @param className: Starting class whose bases are searched.
	## @param methodName: Held function name to locate.
	## @return: The declaring class\'s name, or '' when absent.
	Function of String is findHeldMethodOwner(String is className, String is methodName){
		if { className == '' || className == tc:names:anyName() } then {
			return '';
		}
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			return '';
		}
		local String is owner: '';
		local Int is mi: 0;
		while { owner == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == methodName && m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:HELD) } then {
				owner: cls:name;
			}
			mi++;
		}
		if { owner != '' } then {
			return owner;
		}
		each cls:baseClasses { (String is baseName)
			if { owner == '' } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					owner: findHeldMethodOwner(className: tc:classLookupKey(cls: bCls), methodName: methodName);
				}
			}
		}
		return owner;
	}

	## Looks up a held field's static type through the class lattice.
	##
	## @param className: Starting class name.
	## @param fieldName: Held field name.
	## @return: The held field [SemType], or [SemTypes:EMPTY] when absent.
	Function of SemType is lookupHeldFieldSem(String is className, String is fieldName){
		local Member is m: findHeldMember(className: className, memberName: fieldName);
		if { m:name == '' || m:kind != MemberKind:FIELD } then {
			return SemTypes:EMPTY;
		}
		return tc:semReturnTypeFromAst(t: m:memberType);
	}

	## Validates visibility for a member access: `local` restricts to the
	## declaring class, `contained` to it and its subclasses.
	##
	## @param ownerClass: Declaring class (empty = none, allowed).
	## @param member: The resolved member.
	## @param memberName: Member name for diagnostics.
	Function is checkMemberVisibility(String is ownerClass, Member is member, String is memberName){
		if { ownerClass == '' || ownerClass == 'Any' || memberName == ContractMethod:INIT:value() } then {
			return;
		}
		local String is curKey: tc:classLookupKey(cls: tc:currentClassDef);
		local ClassInfo is oCls: tc:findClass(name: ownerClass);
		local String is ownerDisplay: if({ oCls:name != '' }, { oCls:name }, { ownerClass });
		if { member:hasModifier(kw: Keyword:LOCAL) } then {
			if { tc:currentClassName != ownerClass && curKey != ownerClass } then {
				local String is msg: tc:errText:errMemberLocal(member: memberName, ownerClass: ownerDisplay, currentClass: tc:currentClassName);
				tc:addError(line: tc:currentLine, msg: msg);
			}
		} else {
			if { member:hasModifier(kw: Keyword:CONTAINED) } then {
				if { !tc:isSubclassOf(subName: curKey, baseName: ownerClass) } then {
					local String is msg: tc:errText:errMemberContained(member: memberName, ownerClass: ownerDisplay, currentClass: tc:currentClassName);
					tc:addError(line: tc:currentLine, msg: msg);
				}
			}
		}
	}

	## Validates that `replace` and `merge` members actually target an
	## ancestor declaration of the same kind, and that they carry no
	## visibility modifiers. Root-contract members are exempt.
	##
	## @param classDef: Class to validate.
	local Function is checkShadowTargetMember(ClassInfo is classDef, Member is m){
		local Boolean is hasReplace: m:hasModifier(kw: Keyword:REPLACE);
		local Boolean is hasMerge: m:hasModifier(kw: Keyword:MERGE);
		if { !hasReplace && !hasMerge } then { return; }
		if { m:hasModifier(kw: Keyword:LOCAL) || m:hasModifier(kw: Keyword:CONTAINED) } then {
			local String is msg: "Member '{{m:name}}' in class '{{classDef:name}}' combines 'replace'/'merge' with a visibility modifier; replace and merge members are public by definition.";
			tc:addError(line: m:line, msg: msg);
			return;
		}
		local String is name: m:name;
		local String is clsKey: tc:classLookupKey(cls: classDef);
		local Boolean is isExemptName: name == ContractMethod:INIT:value() || name == 'destroy'
			|| name == ContractMethod:USING:value() || name == MetadataField:NAMESPACE:value()
			|| name == MetadataField:CASTABLE:value() || name == ContractMethod:TO_STRING:value()
			|| findMemberOwnerClass(className: clsKey, memberName: name) == tc:names:anyName();
		if { isExemptName } then { return; }
		local Member is anc: findAncestorMember(className: clsKey, memberName: name);
		if { anc:name == '' } then {
			local String is what: if({ hasMerge }, { 'merge' }, { 'replace' });
			local String is msg: "Member '{{name}}' in class '{{classDef:name}}' declares '{{what}}' but no ancestor declares a member with that name.";
			tc:addError(line: m:line, msg: msg);
			return;
		}
		if { anc:hasModifier(kw: Keyword:LOCAL) || anc:hasModifier(kw: Keyword:CONTAINED) } then {
			local String is vis: if({ anc:hasModifier(kw: Keyword:LOCAL) }, { 'local' }, { 'contained' });
			local String is msg: "Member '{{name}}' in class '{{classDef:name}}' targets a {{vis}} ancestor member; {{vis}} members cannot be replaced or merged.";
			tc:addError(line: m:line, msg: msg);
			return;
		}
		if { anc:kind != m:kind } then {
			local String is msg: "Member '{{name}}' in class '{{classDef:name}}' is a {{m:kind:value()}} but the ancestor member it targets is a {{anc:kind:value()}}.";
			tc:addError(line: m:line, msg: msg);
		}
	}

	Function is checkShadowTargets(ClassInfo is classDef){
		times classDef:members:length() { (Int is mi)
			checkShadowTargetMember(classDef: classDef, m: classDef:members:get(index: mi));
		}
	}

	local Function is checkHeldMethodMember(ClassInfo is classDef, Member is m){
		local Boolean is isRootContract: m:name == ContractMethod:INIT:value()
			|| m:name == ContractMethod:EVALUATE:value()
			|| m:name == ContractMethod:ITERATION:value()
			|| m:name == ContractMethod:TO_STRING:value();
		if { isRootContract } then {
			tc:addError(line: m:line, msg: "Held function '{{m:name}}' in class '{{classDef:name}}' cannot be a root-contract member; held functions take no receiver and never dispatch dynamically.");
			return;
		}
		if { m:name == ContractMethod:RESOLVE_HELD:value() } then {
			local String is resRetName: m:memberType:name;
			if { m:memberType:name == 'Function' && m:memberType:params:length() > 0 } then {
				resRetName: m:memberType:params:get(index: 0):name;
			}
			local Boolean is sigOk: false;
			if { m:params:length() == 2 } then {
				local Parameter is nameP: m:params:get(index: 0);
				local Parameter is missP: m:params:get(index: 1);
				local Type is missT: missP:paramType;
				if { nameP:paramType:name == tc:names:stringName() && missT:name == 'Function' && missT:params:length() > 0 } then {
					local Type is missRet: missT:params:get(index: 0);
					sigOk: missRet:name == resRetName && resRetName != '' && resRetName != Primitive:VOID:value();
				}
			}
			if { !sigOk } then {
				tc:addError(
					line: m:line,
					msg: "The resolution hook '{{m:name}}' in class '{{classDef:name}}' must be declared exactly 'held Function of <T> is resolveHeld(String is name, Function of <T> is missing)'; the missing branch is provided by the runtime and must return the same type the resolver searches for."
				);
			}
		}
		local Boolean is dupHeld: false;
		local Int is gi: 0;
		while { !dupHeld && gi < classDef:members:length() } {
			local Member is g: classDef:members:get(index: gi);
			if { g != m && g:kind == MemberKind:METHOD && g:name == m:name && g:hasModifier(kw: Keyword:HELD) } then {
				dupHeld: true;
			}
			gi++;
		}
		if { dupHeld } then {
			tc:addError(line: m:line, msg: tc:errText:errHeldDuplicate(member: m:name));
		}
	}

	Function is checkHeldMembers(ClassInfo is classDef){
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			local Boolean is handled: false;
			if { !m:hasModifier(kw: Keyword:HELD) } then {
				if { m:kind == MemberKind:METHOD && m:name == ContractMethod:RESOLVE_HELD:value() } then {
					tc:addError(line: m:line, msg: "The resolution hook '{{m:name}}' in class '{{classDef:name}}' must be held: declare it 'held Function of Any is resolveHeld(String is name)'.");
				}
				handled: true;
			}
			if { !handled && (m:hasModifier(kw: Keyword:REPLACE) || m:hasModifier(kw: Keyword:MERGE)) } then {
				tc:addError(line: m:line, msg: tc:errText:errHeldCombinesReplaceMerge(member: m:name, className: classDef:name));
				handled: true;
			}
			if { !handled && (m:name == MetadataField:USING:value() || m:name == MetadataField:NAMESPACE:value() || m:name == MetadataField:CASTABLE:value()) } then {
				tc:addError(line: m:line, msg: "Loader directive '{{m:name}}' in class '{{classDef:name}}' cannot be 'held'.");
				handled: true;
			}
			if { !handled && m:kind == MemberKind:CLASS } then {
				tc:addError(line: m:line, msg: "Nested class '{{m:name}}' in class '{{classDef:name}}' cannot be 'held'.");
				handled: true;
			}
			if { !handled && m:kind == MemberKind:METHOD } then {
				handled: true;
				checkHeldMethodMember(classDef: classDef, m: m);
			}
			if { !handled && !m:hasInit } then {
				tc:addError(line: m:line, msg: tc:errText:errHeldFieldRequiresInitializer(field: m:name, className: classDef:name));
			}
			mi++;
		}
	}

	## Rejects ambiguous inherited implementations: two distinct ancestors
	## with concrete bodies for the same method, where the class does not
	## declare it itself. Abstract declarations compose; diamond bases
	## deduplicate by name, and only maximal declarers compete.
	##
	## @param classDef: Class to validate.
	Function is checkMethodConflicts(ClassInfo is classDef){
		local Map of String is seenMethods: Map();
		each classDef:baseClasses { (String is baseName)
			local ClassInfo is anc: tc:findBaseClass(childCls: classDef, baseName: baseName);
			if { anc:name != '' } then {
				times anc:members:length() { (Int is mi)
					local Member is m: anc:members:get(index: mi);
					if { m:kind == MemberKind:METHOD } then {
						seenMethods:set(key: m:name, value: 'true');
					}
				}
			}
		}
		local Array of String is names: seenMethods:keys();
		names:each(action: local Function(String is mName){
			local Boolean is declaredLocally: false;
			local Int is mi: 0;
			while { !declaredLocally && mi < classDef:members:length() } {
				local Member is m: classDef:members:get(index: mi);
				if { m:kind == MemberKind:METHOD && m:name == mName } then {
					declaredLocally: true;
				}
				mi++;
			}
			if { !declaredLocally } then {
				local Map of String is seen: Map();
				local Array of String is declarers: Array();
				each classDef:baseClasses { (String is baseName)
					local ClassInfo is bCls: tc:findBaseClass(childCls: classDef, baseName: baseName);
					if { bCls:name != '' } then {
						collectConcreteDeclarers(className: tc:classLookupKey(cls: bCls), methodName: mName, seen: seen, acc: declarers);
					}
				}
				local Array of String is maximal: Array();
				declarers:each(action: local Function(String is d){
					local Boolean is isSubsumed: false;
					declarers:each(action: local Function(String is other){
						if { !isSubsumed && other != d && tc:isSubclassOf(subName: other, baseName: d) } then {
							isSubsumed: true;
						}
					});
					if { !isSubsumed } then {
						maximal:add(item: d);
					}
				});
				if { maximal:length() >= 2 } then {
					local String is d0: maximal:get(index: 0);
					local String is d1: maximal:get(index: 1);
					local ClassInfo is c0: tc:findClass(name: d0);
					local ClassInfo is c1: tc:findClass(name: d1);
					local String is msg: tc:errText:errConflictingInheritedMethods(
						className: classDef:name,
						method: mName,
						classA: if({ c0:name != '' }, { c0:fullQualifiedName() }, { d0 }),
						classB: if({ c1:name != '' }, { c1:fullQualifiedName() }, { d1 })
					);
					tc:addError(line: classDef:line, msg: msg);
				}
			}
		});
	}

	local Function of Boolean is hasImplementedAbstractMember(ClassInfo is classDef, String is memberName, Boolean is isAbstractField){
		local Int is mIdx: 0;
		while { mIdx < classDef:members:length() } {
			local Member is subM: classDef:members:get(index: mIdx);
			if { subM:name == memberName } then {
				if { isAbstractField && subM:kind == MemberKind:FIELD && !subM:hasModifier(kw: Keyword:HELD) } then {
					return true;
				}
				if { !isAbstractField && subM:kind == MemberKind:METHOD && (subM:body:length() > 0 || (classDef:bodiesOmitted && !subM:isAbstract)) } then {
					return true;
				}
			}
			mIdx++;
		}
		return false;
	}

	## Validates inheritance, interface contracts, and override signatures.
	##
	## @param classDef: Class to inspect.
	local Function is checkParentAbstractMembers(ClassInfo is classDef, ClassInfo is parent, String is baseName){
		times parent:members:length() { (Int is pmi)
			local Member is parentM: parent:members:get(index: pmi);
			local Boolean is isAbstractField: parentM:kind == MemberKind:FIELD && !parentM:hasInit && !parentM:hasModifier(kw: Keyword:HELD);
			local Boolean is isAbstractMethod: parentM:kind == MemberKind:METHOD && (parentM:isAbstract || (!parent:bodiesOmitted && parentM:body:length() == 0));
			if { isAbstractField || isAbstractMethod } then {
				if { !hasImplementedAbstractMember(classDef: classDef, memberName: parentM:name, isAbstractField: isAbstractField) } then {
					local String is msg: tc:errText:errUnimplementedAbstract(className: classDef:name, member: parentM:name, parentClass: baseName);
					tc:addError(line: classDef:line, msg: msg);
				}
			}
		}
	}

	local Function is checkOverrideMethodSignature(ClassInfo is classDef, Member is subM, Member is parentM, String is baseName){
		if { baseName == tc:names:anyName() } then {
			if { !subM:hasModifier(kw: Keyword:REPLACE) && !subM:hasModifier(kw: Keyword:MERGE) } then {
				local String is msg: "Member '{{subM:name}}' in class '{{classDef:name}}' overrides root-contract member from 'Any', but is missing 'replace' modifier.";
				tc:addError(line: subM:line, msg: msg);
			}
			return;
		}
		if { subM:name == 'init' } then { return; }
		if { subM:params:length() != parentM:params:length() } then {
			local String is msg: "Method '{{subM:name}}' in class '{{classDef:name}}' parameter count mismatch with ancestor in '{{baseName}}'.";
			tc:addError(line: subM:line, msg: msg);
		} else {
			times subM:params:length() { (Int is pIdx)
				local Parameter is subP: subM:params:get(index: pIdx);
				local Parameter is parentP: parentM:params:get(index: pIdx);
				if { subP:paramType:name == 'Any' || subP:paramType:name == '' } then {
					subP:paramType: parentP:paramType;
				}
			}
		}
		local Map of SemType is baseSubst: Map();
		local ClassInfo is pCls: tc:findBaseClass(childCls: classDef, baseName: baseName);
		if { pCls:typeParams:length() > 0 } then {
			times classDef:baseTypeNodes:length() { (Int is bni)
				local Type is bn: classDef:baseTypeNodes:get(index: bni);
				if { bn:name == baseName || bn:name == pCls:name } then {
					local Int is pi: 0;
					while { pi < pCls:typeParams:length() && pi < bn:params:length() } {
						baseSubst:set(key: pCls:typeParams:get(index: pi), value: tc:semTypeFromAst(t: bn:params:get(index: pi)));
						pi++;
					}
				}
			}
		}
		local SemType is subRetSem: tc:semReturnTypeFromAst(t: subM:memberType);
		local SemType is parentRetSem: tc:semReturnTypeFromAst(t: parentM:memberType):substitute(subst: baseSubst);
		if { subM:memberType:name == '' || subRetSem:isVoid() } then {
			if { !parentRetSem:isEmpty() && !parentRetSem:isVoid() } then {
				subM:memberType: parentM:memberType;
			}
		} else {
			if { !tc:isAssignableSem(targetSem: parentRetSem, sourceSem: subRetSem) && !tc:isAssignableSem(targetSem: subRetSem, sourceSem: parentRetSem) } then {
				local String is subRet: if({ subRetSem:isEmpty() }, { 'Void' }, { subRetSem:toDisplayString() });
				local String is parentRet: if({ parentRetSem:isEmpty() }, { 'Void' }, { parentRetSem:toDisplayString() });
				local String is msg: "Method '{{subM:name}}' in class '{{classDef:name}}' return type '{{subRet}}' does not match ancestor return type '{{parentRet}}'.";
				tc:addError(line: subM:line, msg: msg);
			}
		}
	}

	local Function is checkParentOverrideMember(ClassInfo is classDef, Member is subM, Member is parentM, String is baseName, Boolean is parentOmitted){
		if { parentM:hasModifier(kw: Keyword:LOCAL) || parentM:hasModifier(kw: Keyword:CONTAINED) } then {
			local String is vis: if({ parentM:hasModifier(kw: Keyword:LOCAL) }, { 'local' }, { 'contained' });
			local String is msg: "Member '{{subM:name}}' is {{vis}} in ancestor '{{baseName}}' and cannot be replaced or merged.";
			tc:addError(line: subM:line, msg: msg);
		}
		local Boolean is hasReplace: subM:hasModifier(kw: Keyword:REPLACE);
		local Boolean is hasMerge: subM:hasModifier(kw: Keyword:MERGE);
		if { hasMerge } then {
			if { subM:kind == MemberKind:METHOD } then {
				if { parentM:kind == MemberKind:METHOD && (parentM:isAbstract || (!parentOmitted && parentM:body:length() == 0)) } then {
					local String is msg: "Cannot merge method '{{subM:name}}' in class '{{classDef:name}}' with abstract method from '{{baseName}}'.";
					tc:addError(line: subM:line, msg: msg);
				}
			} else {
				applyMerge(classDef: classDef, subM: subM, parentM: parentM, baseName: baseName);
			}
		} else {
			if { !hasReplace && subM:name != 'destroy' && !subM:name:startsWith(prefix: '_import_') } then {
				local String is msg: "Member '{{subM:name}}' in class '{{classDef:name}}' overrides ancestor member from '{{baseName}}', but is missing 'replace' modifier.";
				tc:addError(line: subM:line, msg: msg);
			}
		}
		if { subM:kind == MemberKind:METHOD && parentM:kind == MemberKind:METHOD } then {
			checkOverrideMethodSignature(classDef: classDef, subM: subM, parentM: parentM, baseName: baseName);
		} else if { subM:kind == MemberKind:FIELD && parentM:kind == MemberKind:FIELD } then {
			local SemType is subFieldSem: tc:semTypeFromAst(t: subM:memberType);
			local SemType is parentFieldSem: tc:semTypeFromAst(t: parentM:memberType);
			if { !subFieldSem:isEmpty() && !parentFieldSem:isEmpty() && !tc:isAssignableSem(targetSem: parentFieldSem, sourceSem: subFieldSem) } then {
				local String is msg: "Field '{{subM:name}}' in class '{{classDef:name}}' type '{{subFieldSem:toDisplayString()}}' does not match ancestor field type '{{parentFieldSem:toDisplayString()}}'.";
				tc:addError(line: subM:line, msg: msg);
			}
		}
	}

	local Function is checkParentOverrides(ClassInfo is classDef, ClassInfo is parent, String is baseName){
		local Int is smi: 0;
		while { smi < classDef:members:length() } {
			local Member is subM: classDef:members:get(index: smi);
			local Boolean is isOverridable: subM:kind != MemberKind:CLASS
				&& subM:name != MetadataField:NAMESPACE:value()
				&& subM:name != MetadataField:USING:value()
				&& subM:name != MetadataField:CASTABLE:value();
			if { isOverridable } then {
				local Int is pmi: 0;
				while { pmi < parent:members:length() } {
					local Member is parentM: parent:members:get(index: pmi);
					if { parentM:kind != MemberKind:CLASS && subM:name == parentM:name } then {
						checkParentOverrideMember(
							classDef: classDef, subM: subM, parentM: parentM,
							baseName: baseName, parentOmitted: parent:bodiesOmitted
						);
					}
					pmi++;
				}
			}
			smi++;
		}
	}

	Function is checkInheritance(ClassInfo is classDef){
		tc:currentSourceFile: classDef:sourceFile;
		local Boolean is hasInit: false;
		local Int is mi: 0;
		while { !hasInit && mi < classDef:members:length() } {
			if { classDef:members:get(index: mi):name == ContractMethod:INIT:value() } then { hasInit: true; }
			mi++;
		}
		each classDef:baseClasses { (String is baseName)
			local ClassInfo is parent: tc:findBaseClass(childCls: classDef, baseName: baseName);
			if { parent:name == '' && baseName == classDef:name } then {
				tc:addError(line: classDef:line, msg: "Class '{{classDef:name}}' cannot inherit from itself.");
			}
			local Boolean is isOuterLink: classDef:outerName != ''
				&& (classDef:outerName == baseName || classDef:outerName:contains(needle: ':' . baseName));
			if { parent:name == baseName && !isOuterLink } then {
				if { hasInit && baseName != tc:names:anyName() } then {
					checkParentAbstractMembers(classDef: classDef, parent: parent, baseName: baseName);
				}
				checkParentOverrides(classDef: classDef, parent: parent, baseName: baseName);
			}
		}
		checkMethodConflicts(classDef: classDef);
		checkShadowTargets(classDef: classDef);
		checkHeldMembers(classDef: classDef);
		checkMetadataFieldTypes(classDef: classDef);
	}

	## Enforces canonical declared types on loader metadata fields:
	## `using` -> `[[String]]`, `namespace` -> `[String]`,
	## `castable` -> `Map[Any, Function]`.
	##
	## @param classDef: Class to validate.
	Function is checkMetadataFieldTypes(ClassInfo is classDef){
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:FIELD } then {
				local Type is mt: m:memberType;
				if { m:name == MetadataField:USING:value() } then {
					local Boolean is okUsing: mt:name == 'List' && mt:params:length() == 1
						&& mt:params:get(index: 0):name == 'List' && mt:params:get(index: 0):params:length() == 1
						&& mt:params:get(index: 0):params:get(index: 0):name == tc:names:stringName();
					if { !okUsing } then {
						tc:addError(line: m:line, msg: "Metadata field 'using' in class '{{classDef:name}}' must have type '[[String]]'.");
					}
				}
				if { m:name == MetadataField:NAMESPACE:value() } then {
					local Boolean is okNs: mt:name == 'List' && mt:params:length() == 1 && mt:params:get(index: 0):name == tc:names:stringName();
					if { !okNs } then {
						tc:addError(line: m:line, msg: "Metadata field 'namespace' in class '{{classDef:name}}' must have type '[String]'.");
					}
				}
				if { m:name == MetadataField:CASTABLE:value() } then {
					local Boolean is okCast: (mt:name == 'Table' || mt:name == 'Map') && mt:params:length() == 2
						&& mt:params:get(index: 0):name == tc:names:anyName()
						&& mt:params:get(index: 1):name == 'Function';
					if { !okCast } then {
						tc:addError(line: m:line, msg: "Metadata field 'castable' in class '{{classDef:name}}' must have type '[Any: Function]'.");
					}
				}
			}
		}
	}

	## Folds a `merge` field override into its parent array literal: the
	## child initializer is rewritten to parent items followed by child
	## items, so the merge ceases to exist before code generation.
	##
	## @param classDef: Declaring class.
	## @param subM: Child field member carrying `merge`.
	## @param parentM: Ancestor member being merged with.
	## @param baseName: Ancestor class name for diagnostics.
	Function is applyMerge(ClassInfo is classDef, Member is subM, Member is parentM, String is baseName){
		if { subM:kind != MemberKind:FIELD } then {
			tc:addError(line: subM:line, msg: "'merge' is only valid on fields; member '{{subM:name}}' in class '{{classDef:name}}' is not a field.");
			return;
		}
		local String is typeName: subM:memberType:name;
		local Boolean is isMetaField: subM:name == 'using' || subM:name == 'namespace' || subM:name == 'castable';
		if { !isMetaField } then {
			if { !tc:isAssignableSem(targetSem: SemTypes:named(name: 'Mergeable'), sourceSem: SemTypes:named(name: typeName)) } then {
				tc:addError(line: subM:line, msg: "'merge' requires a Mergeable field; '{{typeName}}' does not extend Mergeable.");
				return;
			}
			local SemType is parentSem: tc:semTypeFromAst(t: parentM:memberType);
			local SemType is subSem: tc:semTypeFromAst(t: subM:memberType);
			if { !parentSem:isEmpty() && !subSem:isEmpty() && !tc:isAssignableSem(targetSem: parentSem, sourceSem: subSem) } then {
				tc:addError(line: subM:line, msg: "'merge' field '{{subM:name}}' type '{{subSem:toDisplayString()}}' does not match ancestor type '{{parentSem:toDisplayString()}}' in '{{baseName}}'.");
				return;
			}
			return;
		}
		if { !parentM:hasInit } then {
			return;
		}
		local Expression is parentInit: parentM:initExpr;
		local [Expression] is parentItems: [];
		local Boolean is parentIsList: false;
		match parentInit when [
			Expression:ArrayLit: local Function([Expression] is items){
				parentIsList: true;
				parentItems: items;
			}
		] default {}
		if { !parentIsList } then {
			tc:addError(line: subM:line, msg: "'merge' requires a constant list literal in parent '{{baseName}}.{{parentM:name}}.");
			return;
		}
		if { !subM:hasInit } then {
			return;
		}
		local Expression is childInit: subM:initExpr;
		local [Expression] is childItems: [];
		local Boolean is childIsList: false;
		match childInit when [
			Expression:ArrayLit: local Function([Expression] is items){
				childIsList: true;
				childItems: items;
			}
		] default {}
		if { !childIsList } then {
			tc:addError(line: subM:line, msg: "'merge' requires a constant list literal initializer on '{{classDef:name}}.{{subM:name}}.");
			return;
		}
		local [Expression] is combined: [];
		times parentItems:length() { (Int is pi)
			combined:push(item: parentItems:get(index: pi));
		}
		times childItems:length() { (Int is ci)
			combined:push(item: childItems:get(index: ci));
		}
		local Expression is folded: Expression:ArrayLit(items: combined);
		folded:setLine(line: childInit:line);
		subM:initExpr: folded;
	}

	## Populates `fieldTypes` for a class including inherited fields.
	##
	## @param classDef: Class to collect from.
	Function is collectClassFieldTypes(ClassInfo is classDef){
		each classDef:baseClasses { (String is baseName)
			local ClassInfo is parent: tc:findBaseClass(childCls: classDef, baseName: baseName);
			if { parent:name == '' && baseName == classDef:name } then {
				tc:addError(line: classDef:line, msg: "Class '{{classDef:name}}' cannot inherit from itself.");
			}
			if { parent:name != '' } then {
				collectClassFieldTypes(classDef: parent);
			}
		}
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			# Metadata members carry no type and are not fields of the
			# generated struct; HELD members are class-scoped
			#  — an instance reference reaches exactly the
			# instance members, so held names stay out of fieldTypes.
			if { m:kind == MemberKind:FIELD && m:memberType:name != '' && !m:hasModifier(kw: Keyword:HELD) } then {
				tc:fieldTypes:set(key: m:name, value: tc:semTypeFromAst(t: m:memberType));
			}
		}
	}

	## Validates all members of a class definition.
	##
	## @param classDef: Class definition.
	## The SpecErrorHandler boundary is typed: every handler must return
	## Boolean (the unwind walk consumes the result as handled), take
	## exactly one parameter, and that parameter must be the error
	## currency — bare `SpecError` (the catch-all) or `SpecError of <kind
	## enum>` (typed dispatch). A class may declare several
	## handlers: at most one catch-all and no duplicate kind enums; the
	## emitter generates a dispatcher that routes by the raised error's
	## kind, most-specific (kinded) first, and leaves non-matching kinds
	## unhandled (re-raise) unless the catch-all claims them.
	Function is checkSpecErrorHandlerGroup(ClassInfo is classDef){
		local Int is probe: 0;
		probe: probe;
		local [Member] is handlers: [];
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' && !m:hasModifier(kw: Keyword:HELD) } then {
				handlers:push(item: m);
			}
		}
		if { handlers:length() == 0 } then { return; }
		local Int is catchAllCount: 0;
		local Array of String is seenKinds: Array();
		local Int is hi: 0;
		while { hi < handlers:length() } {
			local Member is m: handlers:get(index: hi);
			tc:currentLine: m:line;
			if { m:sourceFile != '' } then {
				tc:currentSourceFile: m:sourceFile;
			}
			if { m:params:length() != 1 } then {
				tc:addError(line: m:line, msg: "SpecErrorHandler must take exactly one parameter; found {{m:params:length()}}.");
			} else {
				local Parameter is p: m:params:get(index: 0);
				local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
				local String is pTy: pSem:toKey();
				local Boolean is paramOk: false;
				local String is kindTy: '';
				if { pSem:baseName() == 'SpecError' && (!pSem:isGeneric() || pSem:elemType():isAny()) } then {
					paramOk: true;
					catchAllCount: catchAllCount + 1;
				} else {
					if { pSem:baseName() == 'SpecError' && pSem:isGeneric() } then {
						kindTy: pSem:elemType():baseName();
					}
					local ClassInfo is kindCls: tc:findClass(name: kindTy);
					paramOk: kindCls:name != '' && kindCls:baseClass == tc:names:enumHeader();
				}
				if { !paramOk } then {
					tc:addError(line: m:line, msg: "SpecErrorHandler parameter must be SpecError or SpecError of <kind enum>; found '{{pTy}}'.");
				} else {
					if { kindTy != '' } then {
						local Boolean is dup: false;
						times seenKinds:length() { (Int is si)
							if { seenKinds:get(index: si, default: '') == kindTy } then {
								dup: true;
							}
						}
						if { dup } then {
							tc:addError(line: m:line, msg: "Duplicate SpecErrorHandler kind '{{kindTy}}'; a class declares each kind at most once.");
						} else {
							seenKinds:add(item: kindTy);
						}
					}
				}
			}
			local SemType is retSem: tc:semReturnTypeFromAst(t: m:memberType);
			if { retSem:primitive() != Primitive:BOOLEAN } then {
				tc:addError(line: m:line, msg: "SpecErrorHandler must return Boolean; found '{{retSem:toDisplayString()}}'.");
			}
			hi++;
		}
		if { catchAllCount > 1 } then {
			local Member is second: handlers:get(index: 1);
			tc:currentLine: second:line;
			tc:addError(line: second:line, msg: "A class may declare at most one catch-all SpecErrorHandler; found {{catchAllCount}}.");
		}
	}

	local Function is checkClassFieldMember(ClassInfo is classDef, Member is m){
		tc:currentLine: m:line;
		if { m:sourceFile != '' } then { tc:currentSourceFile: m:sourceFile; }
		if { !m:name:startsWith(prefix: '_import_') } then {
			tc:validateTypeAccess(t: m:memberType, line: m:line);
		}
		local Boolean is isDataField: m:name != MetadataField:USING:value()
			&& m:name != MetadataField:NAMESPACE:value()
			&& m:name != MetadataField:CASTABLE:value()
			&& !m:name:startsWith(prefix: '_import_');
		if { !isDataField } then { return; }
		local SemType is declaredSem: tc:semTypeFromAst(t: m:memberType);
		local Boolean is inThreadPkg: tc:isInThreadPackage();
		if { !inThreadPkg && tc:containsThreadScopeSem(st: declaredSem) } then {
			tc:addError(line: m:line, msg: "Cannot store 'ThreadScope' in field '{{classDef:name}}:{{m:name}}'; 'ThreadScope' is lexically scoped to 'ThreadScope:open' and cannot escape.");
		}
		if { m:hasInit } then {
			local CheckerScopeState is savedHeldInit: tc:saveScopeState();
			if { m:hasModifier(kw: Keyword:HELD) } then { tc:inHeldInit: true; }
			local SemType is initSem: tc:inferExpressionType(expr: m:initExpr, expected: declaredSem);
			tc:restoreScopeState(state: savedHeldInit);
			if { !tc:isAssignableSem(targetSem: declaredSem, sourceSem: initSem) } then {
				local String is msg: "Type mismatch in field '{{classDef:name}}:{{m:name}}': cannot assign '{{initSem:toDisplayString()}}' to '{{declaredSem:toDisplayString()}}'.";
				tc:addError(line: m:line, msg: msg);
			}
		}
	}

	local Function is checkClassMethodMember(ClassInfo is classDef, Member is m){
		if { m:isScopeTemplate } then { return; }
		tc:unassignedFields: Map();
		if { m:name == ContractMethod:INIT:value() } then {
			times classDef:members:length() { (Int is fmi)
				local Member is fm: classDef:members:get(index: fmi);
				if { fm:kind == MemberKind:FIELD && !fm:hasInit && fm:name != ContractMethod:USING:value() && !fm:hasModifier(kw: Keyword:HELD) } then {
					tc:unassignedFields:set(key: fm:name, value: 'true');
				}
			}
		}
		local CheckerScopeState is savedFn: tc:saveScopeState(saveFieldsRef: true);
		if { m:hasModifier(kw: Keyword:HELD) } then {
			tc:inHeldFunction: true;
			tc:fieldTypes: Map();
		}
		tc:checkMethod(method: m);
		if { m:name == ContractMethod:INIT:value() && m:body:length() > 0 } then {
			times classDef:members:length() { (Int is fmi)
				local Member is fm: classDef:members:get(index: fmi);
				local Boolean is stillUnassigned: fm:kind == MemberKind:FIELD && !fm:hasInit && !fm:hasModifier(kw: Keyword:HELD)
					&& fm:name != MetadataField:USING:value() && fm:name != MetadataField:NAMESPACE:value()
					&& fm:name != MetadataField:CASTABLE:value() && !fm:name:startsWith(prefix: '_import_')
					&& tc:unassignedFields:has(key: fm:name);
				if { stillUnassigned } then {
					local SemType is fSem: tc:semTypeFromAst(t: fm:memberType);
					local Boolean is isValPrim: fSem:isNumeric() || fSem:primitive() == Primitive:BOOLEAN;
					local Boolean is isAutoList: fm:memberType:isList() || fSem:isList();
					local Boolean is isTypeParam: tc:strListHas(xs: classDef:typeParams, target: fSem:baseName());
					if { !isValPrim && !isAutoList && !isTypeParam } then {
						tc:addError(line: m:line, msg: "Field '{{fm:name}}' of type '{{fSem:toDisplayString()}}' in class '{{classDef:name}}' is not initialized by 'init' (Spec does not have null).");
					}
				}
			}
		}
		tc:restoreScopeState(state: savedFn);
		tc:unassignedFields: Map();
	}

	local Function is checkClassUninitializedFields(ClassInfo is classDef, Boolean is classHasInit){
		if { tc:bindings:isSysinternal(cls: classDef) || classDef:baseClass == tc:names:enumHeader() } then { return; }
		times classDef:members:length() { (Int is fmi)
			local Member is fm: classDef:members:get(index: fmi);
			local Boolean is isUninitField: fm:kind == MemberKind:FIELD && !fm:hasInit
				&& fm:name != MetadataField:USING:value() && fm:name != MetadataField:NAMESPACE:value()
				&& fm:name != MetadataField:CASTABLE:value() && !fm:name:startsWith(prefix: '_import_');
			if { isUninitField } then {
				local SemType is fSem: tc:semTypeFromAst(t: fm:memberType);
				local Boolean is isValPrim: fSem:isNumeric() || fSem:primitive() == Primitive:BOOLEAN;
				local Boolean is isAutoList: fm:memberType:isList() || fSem:isList();
				local Boolean is isTypeParam: tc:strListHas(xs: classDef:typeParams, target: fSem:baseName());
				if { !isValPrim && !isAutoList && !isTypeParam } then {
					if { fm:hasModifier(kw: Keyword:HELD) } then {
						tc:addError(line: fm:line, msg: "Held field '{{fm:name}}' of type '{{fSem:toDisplayString()}}' in class '{{classDef:name}}' must be initialized (Spec does not have null).");
					} else {
						local Boolean is isPubDefaultStr: !fm:hasModifier(kw: Keyword:LOCAL) && tc:isSubclassOf(subName: fSem:baseName(), baseName: tc:names:strName());
						if { !classHasInit && !isPubDefaultStr && classDef:declKind != 'Interface' } then {
							tc:addError(line: fm:line, msg: "Field '{{fm:name}}' of type '{{fSem:toDisplayString()}}' in class '{{classDef:name}}' must be initialized or assigned in 'init' (Spec does not have null).");
						}
					}
				}
			}
		}
	}

	local Function of Boolean is isSimpleLiteralExpr(Expression is expr){
		local Boolean is simple: false;
		match expr when [
			Expression:NumberLit: local Function(Int is _v, String is _t){ simple: true; },
			Expression:FloatLit: local Function(String is _v){ simple: true; },
			Expression:StringLit: local Function(String is _v){ simple: true; },
			Expression:BoolLit: local Function(Boolean is _v){ simple: true; }
		] default {}
		return simple;
	}

	local Function of Boolean is skippedClassNeedsDefaultWork(ClassInfo is classDef){
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:hasInit && m:name != MetadataField:USING:value() && m:name != MetadataField:NAMESPACE:value() } then {
				if { !isSimpleLiteralExpr(expr: m:initExpr) } then { return true; }
			} else if { m:kind == MemberKind:METHOD } then {
				if { m:explicitTypeParams:length() > 0 && !classDef:bodiesOmitted } then { return true; }
				times m:params:length() { (Int is pi)
					local Parameter is p: m:params:get(index: pi);
					if { p:hasDefault && !isSimpleLiteralExpr(expr: p:defaultExpr) } then { return true; }
				}
			} else if { m:kind == MemberKind:CLASS } then {
				return true;
			}
		}
		return false;
	}

	local Function is annotateSkippedClassDefaults(ClassInfo is classDef){
		if { !skippedClassNeedsDefaultWork(classDef: classDef) } then { return; }
		tc:currentClassName: classDef:name;
		tc:currentClassDef: classDef;
		tc:currentSourceFile: classDef:sourceFile;
		each classDef:baseClasses { (String is baseName)
			local ClassInfo is bCls: tc:findBaseClass(childCls: classDef, baseName: baseName);
			tc:hAccess:checkContainedTypeAccess(targetCls: bCls, line: classDef:line);
		}
		tc:fieldTypes: Map();
		collectClassFieldTypes(classDef: classDef);
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:hasInit && m:name != MetadataField:USING:value() && m:name != MetadataField:NAMESPACE:value() } then {
				if { !isSimpleLiteralExpr(expr: m:initExpr) } then {
					local SemType is fSem: tc:semTypeFromAst(t: m:memberType);
					tc:inferExpressionType(expr: m:initExpr, expected: fSem);
				}
			} else if { m:kind == MemberKind:METHOD } then {
				if { m:explicitTypeParams:length() > 0 && !classDef:bodiesOmitted } then {
					checkClassMethodMember(classDef: classDef, m: m);
				} else {
					times m:params:length() { (Int is pi)
						local Parameter is p: m:params:get(index: pi);
						if { p:hasDefault && !isSimpleLiteralExpr(expr: p:defaultExpr) } then {
							local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
							tc:inferExpressionType(expr: p:defaultExpr, expected: pSem);
						}
					}
				}
			} else if { m:kind == MemberKind:CLASS } then {
				local CheckerScopeState is savedCls: tc:saveScopeState(saveClassContext: true);
				annotateSkippedClassDefaults(classDef: m:nestedClass);
				tc:restoreScopeState(state: savedCls);
			}
		}
	}

	Function is checkClass(ClassInfo is classDef){
		if { classDef:skipBodyCheck } then {
			if { !tc:skipAnnotateSkippedDefaults } then {
				annotateSkippedClassDefaults(classDef: classDef);
			}
			return;
		}
		tc:currentClassName: classDef:name;
		tc:currentClassDef: classDef;
		tc:currentSourceFile: classDef:sourceFile;
		each classDef:baseClasses { (String is baseName)
			local ClassInfo is bCls: tc:findBaseClass(childCls: classDef, baseName: baseName);
			tc:hAccess:checkContainedTypeAccess(targetCls: bCls, line: classDef:line);
		}
		tc:fieldTypes: Map();
		collectClassFieldTypes(classDef: classDef);

		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:FIELD } then {
				checkClassFieldMember(classDef: classDef, m: m);
			}
		}

		checkSpecErrorHandlerGroup(classDef: classDef);

		local Boolean is classHasInit: false;
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			match m:kind when [
				MemberKind:METHOD: {
					if { m:name == ContractMethod:INIT:value() } then { classHasInit: true; }
					checkClassMethodMember(classDef: classDef, m: m);
				},
				MemberKind:CLASS: {
					local CheckerScopeState is savedCls: tc:saveScopeState(saveClassContext: true);
					checkClass(classDef: m:nestedClass);
					tc:restoreScopeState(state: savedCls);
				},
				else: {}
			]
		}
		checkClassUninitializedFields(classDef: classDef, classHasInit: classHasInit);
		if { classDef:isSysAbi() } then {
			SysAbiChecker(tc: tc):checkSysAbiClass(cls: classDef);
		}
		local PluginRegistry is clsPlugs: tc:pluginScopes:forClass(cls: classDef);
		if { !clsPlugs:isEmpty() } then {
			clsPlugs:checkClass(cls: classDef, ctx: tc:pluginContext());
		}
	}
}
