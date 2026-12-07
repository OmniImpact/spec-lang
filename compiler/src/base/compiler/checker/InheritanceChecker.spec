#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: InheritanceChecker.

Class is InheritanceChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, Parameter, Member, MemberKind, ClassInfo, ContractMethod, MetadataField, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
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

	## Finds the nearest parent implementation of a method (merge target),
	## walking base classes in declaration order.
	##
	## @param className: Child class whose parents are searched.
	## @param methodName: Method name to locate.
	## @return: The parent member, or an empty-named one when absent.
	Function of Member is findFirstSuperMethod(String is className, String is methodName){
		local ClassInfo is cls: tc:findClass(name: className);
		if({ cls:name == '' }, {
			return Member(kind: MemberKind:FIELD);
		});
		local Member is res: Member(kind: MemberKind:FIELD);
		each(list: cls:baseClasses, action: local Function(String is baseName){
			if({ res:name == '' }, {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if({ bCls:name != '' }, {
					local Member is m: tc:lookupAnyMember(className: tc:classLookupKey(cls: bCls), methodName: methodName);
					if({ m:kind == MemberKind:METHOD }, {
						res: m;
					});
				});
			});
		});
		return res;
	}

	## Collects every ancestor class declaring a concrete implementation of a
	## method, deduplicating shared bases by name.
	##
	## @param className: Class whose ancestors are searched.
	## @param methodName: Method name to collect.
	## @param seen: Dedup map of visited class names.
	## @param acc: Output array of declaring class names.
	Function is collectConcreteDeclarers(String is className, String is methodName, Map of String to String is seen, Array of String is acc){
		if({ seen:has(key: className) }, {
			return;
		});
		seen:set(key: className, value: 'true');
		local ClassInfo is cls: tc:findClass(name: className);
		if({ cls:name == '' }, {
			return;
		});
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name == methodName && m:body:length() > 0 }, {
				local Boolean is present: false;
				acc:each(action: local Function(String is n){
					if({ !present && n == className }, {
						present: true;
					});
				});
				if({ !present }, {
					acc:add(item: className);
				});
			});
		});
		each(list: cls:baseClasses, action: local Function(String is baseName){
			local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
			if({ bCls:name != '' }, {
				collectConcreteDeclarers(className: tc:classLookupKey(cls: bCls), methodName: methodName, seen: seen, acc: acc);
			});
		});
	}

	## Finds a member of any kind with the given name across all ancestors.
	##
	## @param className: Starting class whose bases are searched.
	## @param memberName: Member name to locate.
	## @return: The ancestor member, or an empty-named one when absent.
	Function of Member is findAncestorMember(String is className, String is memberName){
		local ClassInfo is cls: tc:findClass(name: className);
		if({ cls:name == '' }, {
			return Member(kind: MemberKind:FIELD);
		});
		local Member is res: Member(kind: MemberKind:FIELD);
		each(list: cls:baseClasses, action: local Function(String is baseName){
			if({ res:name == '' }, {
				local ClassInfo is anc: tc:findBaseClass(childCls: cls, baseName: baseName);
				if({ anc:name != '' }, {
					while([Int is mi: 0], { res:name == '' && mi < anc:members:length() }, {
						local Member is m: anc:members:get(index: mi);
						if({ m:name == memberName }, {
							res: m;
						});
						mi++;
					});
				});
			});
		});
		if({ res:name == '' }, {
			each(list: cls:baseClasses, action: local Function(String is baseName){
				if({ res:name == '' }, {
					local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
					if({ bCls:name != '' }, {
						res: findAncestorMember(className: tc:classLookupKey(cls: bCls), memberName: memberName);
					});
				});
			});
		});
		return res;
	}

	## Finds the nearest ancestor class declaring a member with the name.
	##
	## @param className: Starting class whose bases are searched.
	## @param memberName: Member name to locate.
	## @return: The declaring ancestor\'s name, or '' when absent.
	Function of String is findMemberOwnerClass(String is className, String is memberName){
		local ClassInfo is cls: tc:findClass(name: className);
		if({ cls:name == '' }, {
			return '';
		});
		local String is owner: '';
		while([Int is mi: 0], { owner == '' && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == memberName }, {
				owner: cls:name;
			});
			mi++;
		});
		if({ owner != '' }, {
			return owner;
		});
		each(list: cls:baseClasses, action: local Function(String is baseName){
			if({ owner == '' }, {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if({ bCls:name != '' }, {
					owner: findMemberOwnerClass(className: tc:classLookupKey(cls: bCls), memberName: memberName);
				});
			});
		});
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
		if({ className == '' || className == Primitive:ANY:value() }, {
			return '';
		});
		local ClassInfo is cls: tc:findClass(name: className);
		if({ cls:name == '' }, {
			return '';
		});
		local String is owner: '';
		while([Int is mi: 0], { owner == '' && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == memberName && m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) }, {
				owner: cls:name;
			});
			mi++;
		});
		if({ owner != '' }, {
			return owner;
		});
		each(list: cls:baseClasses, action: local Function(String is baseName){
			if({ owner == '' }, {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if({ bCls:name != '' }, {
					owner: findHeldOwnerClass(className: tc:classLookupKey(cls: bCls), memberName: memberName);
				});
			});
		});
		return owner;
	}

	## Finds the nearest HELD FIELD declaration (own, then ancestors).
	##
	## @param className: Starting class whose bases are searched.
	## @param memberName: Member name to locate.
	## @return: The member, or an empty-named one when absent.
	Function of Member is findHeldMember(String is className, String is memberName){
		local String is owner: findHeldOwnerClass(className: className, memberName: memberName);
		if({ owner == '' }, {
			return Member(kind: MemberKind:FIELD);
		});
		local ClassInfo is cls: tc:findClass(name: owner);
		local Member is res: Member(kind: MemberKind:FIELD);
		while([Int is mi: 0], { res:name == '' && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == memberName && m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) }, {
				res: m;
			});
			mi++;
		});
		return res;
	}

	## Finds the nearest HELD FUNCTION declaration (own, then ancestors).
	##
	## @param className: Starting class whose bases are searched.
	## @param methodName: Held function name to locate.
	## @return: The member, or an empty-named one when absent.
	Function of Member is findHeldMethod(String is className, String is methodName){
		if({ className == '' || className == Primitive:ANY:value() }, {
			return Member(kind: MemberKind:METHOD);
		});
		local ClassInfo is cls: tc:findClass(name: className);
		if({ cls:name == '' }, {
			return Member(kind: MemberKind:METHOD);
		});
		local Member is res: Member(kind: MemberKind:METHOD);
		while([Int is mi: 0], { res:name == '' && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == methodName && m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:HELD) }, {
				res: m;
			});
			mi++;
		});
		if({ res:name != '' }, {
			return res;
		});
		each(list: cls:baseClasses, action: local Function(String is baseName){
			if({ res:name == '' }, {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if({ bCls:name != '' }, {
					res: findHeldMethod(className: tc:classLookupKey(cls: bCls), methodName: methodName);
				});
			});
		});
		return res;
	}

	## Finds the nearest class declaring a HELD FUNCTION with the name
	## (nearest declaration wins).
	##
	## @param className: Starting class whose bases are searched.
	## @param methodName: Held function name to locate.
	## @return: The declaring class\'s name, or '' when absent.
	Function of String is findHeldMethodOwner(String is className, String is methodName){
		if({ className == '' || className == Primitive:ANY:value() }, {
			return '';
		});
		local ClassInfo is cls: tc:findClass(name: className);
		if({ cls:name == '' }, {
			return '';
		});
		local String is owner: '';
		while([Int is mi: 0], { owner == '' && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == methodName && m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:HELD) }, {
				owner: cls:name;
			});
			mi++;
		});
		if({ owner != '' }, {
			return owner;
		});
		each(list: cls:baseClasses, action: local Function(String is baseName){
			if({ owner == '' }, {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if({ bCls:name != '' }, {
					owner: findHeldMethodOwner(className: tc:classLookupKey(cls: bCls), methodName: methodName);
				});
			});
		});
		return owner;
	}

	## Looks up a held field's static type through the class lattice.
	##
	## @param className: Starting class name.
	## @param fieldName: Held field name.
	## @return: The field type name, or '' when absent.
	Function of String is lookupHeldFieldType(String is className, String is fieldName){
		local Member is m: findHeldMember(className: className, memberName: fieldName);
		if({ m:name == '' || m:kind != MemberKind:FIELD }, {
			return '';
		});
		return tc:formatTypeString(t: m:memberType);
	}

	## Validates visibility for a member access: `local` restricts to the
	## declaring class, `contained` to it and its subclasses.
	##
	## @param ownerClass: Declaring class (empty = none, allowed).
	## @param member: The resolved member.
	## @param memberName: Member name for diagnostics.
	Function is checkMemberVisibility(String is ownerClass, Member is member, String is memberName){
		if({ ownerClass == '' || ownerClass == 'Any' || memberName == ContractMethod:INIT:value() }, {
			return;
		});
		if({ member:hasModifier(kw: Keyword:LOCAL) }, {
			if({ tc:currentClassName != ownerClass }, {
				local String is msg: tc:errText:errMemberLocal(member: memberName, ownerClass: ownerClass, currentClass: tc:currentClassName);
				tc:addError(line: tc:currentLine, msg: msg);
			});
		}, {
			if({ member:hasModifier(kw: Keyword:CONTAINED) }, {
				if({ !tc:isSubclassOf(subName: tc:currentClassName, baseName: ownerClass) }, {
					local String is msg: tc:errText:errMemberContained(member: memberName, ownerClass: ownerClass, currentClass: tc:currentClassName);
					tc:addError(line: tc:currentLine, msg: msg);
				});
			});
		});
	}

	## Validates that `replace` and `merge` members actually target an
	## ancestor declaration of the same kind, and that they carry no
	## visibility modifiers. Root-contract members are exempt.
	##
	## @param classDef: Class to validate.
	local Function is checkShadowTargetMember(ClassInfo is classDef, Member is m){
		local Boolean is hasReplace: m:hasModifier(kw: Keyword:REPLACE);
		local Boolean is hasMerge: m:hasModifier(kw: Keyword:MERGE);
		if({ !hasReplace && !hasMerge }, { return; });
		if({ m:hasModifier(kw: Keyword:LOCAL) || m:hasModifier(kw: Keyword:CONTAINED) }, {
			local String is msg: "Member '{{m:name}}' in class '{{classDef:name}}' combines 'replace'/'merge' with a visibility modifier; replace and merge members are public by definition.";
			tc:addError(line: m:line, msg: msg);
			return;
		});
		local String is name: m:name;
		local Boolean is isExemptName: name == ContractMethod:INIT:value() || name == 'destroy'
			|| name == ContractMethod:USING:value() || name == MetadataField:NAMESPACE:value()
			|| name == MetadataField:CASTABLE:value() || name == ContractMethod:TO_STRING:value()
			|| findMemberOwnerClass(className: classDef:name, memberName: name) == Primitive:ANY:value();
		if({ isExemptName }, { return; });
		local Member is anc: findAncestorMember(className: classDef:name, memberName: name);
		if({ anc:name == '' }, {
			local String is what: if({ hasMerge }, { 'merge' }, { 'replace' });
			local String is msg: "Member '{{name}}' in class '{{classDef:name}}' declares '{{what}}' but no ancestor declares a member with that name.";
			tc:addError(line: m:line, msg: msg);
			return;
		});
		if({ anc:hasModifier(kw: Keyword:LOCAL) || anc:hasModifier(kw: Keyword:CONTAINED) }, {
			local String is vis: if({ anc:hasModifier(kw: Keyword:LOCAL) }, { 'local' }, { 'contained' });
			local String is msg: "Member '{{name}}' in class '{{classDef:name}}' targets a {{vis}} ancestor member; {{vis}} members cannot be replaced or merged.";
			tc:addError(line: m:line, msg: msg);
			return;
		});
		if({ anc:kind != m:kind }, {
			local String is msg: "Member '{{name}}' in class '{{classDef:name}}' is a {{m:kind:value()}} but the ancestor member it targets is a {{anc:kind:value()}}.";
			tc:addError(line: m:line, msg: msg);
		});
	}

	Function is checkShadowTargets(ClassInfo is classDef){
		times(count: classDef:members:length(), worker: local Function(Int is mi){
			checkShadowTargetMember(classDef: classDef, m: classDef:members:get(index: mi));
		});
	}

	local Function is checkHeldMethodMember(ClassInfo is classDef, Member is m){
		local Boolean is isRootContract: m:name == ContractMethod:INIT:value()
			|| m:name == ContractMethod:EVALUATE:value()
			|| m:name == ContractMethod:ITERATION:value()
			|| m:name == ContractMethod:TO_STRING:value();
		if({ isRootContract }, {
			tc:addError(line: m:line, msg: "Held function '{{m:name}}' in class '{{classDef:name}}' cannot be a root-contract member; held functions take no receiver and never dispatch dynamically.");
			return;
		});
		if({ m:name == ContractMethod:RESOLVE_HELD:value() }, {
			local String is resRetName: m:memberType:name;
			if({ m:memberType:name == 'Function' && m:memberType:params:length() > 0 }, {
				resRetName: m:memberType:params:get(index: 0):name;
			});
			local Boolean is sigOk: false;
			if({ m:params:length() == 2 }, {
				local Parameter is nameP: m:params:get(index: 0);
				local Parameter is missP: m:params:get(index: 1);
				local Type is missT: missP:paramType;
				if({ nameP:paramType:name == Primitive:STRING:value() && missT:name == 'Function' && missT:params:length() > 0 }, {
					local Type is missRet: missT:params:get(index: 0);
					sigOk: missRet:name == resRetName && resRetName != '' && !tc:isVoid(t: resRetName);
				});
			});
			if({ !sigOk }, {
				tc:addError(
					line: m:line,
					msg: "The resolution hook '{{m:name}}' in class '{{classDef:name}}' must be declared exactly 'held Function of <T> is resolveHeld(String is name, Function of <T> is missing)'; the missing branch is provided by the runtime and must return the same type the resolver searches for."
				);
			});
		});
		local Boolean is dupHeld: false;
		while([Int is gi: 0], { !dupHeld && gi < classDef:members:length() }, {
			local Member is g: classDef:members:get(index: gi);
			if({ g != m && g:kind == MemberKind:METHOD && g:name == m:name && g:hasModifier(kw: Keyword:HELD) }, {
				dupHeld: true;
			});
			gi++;
		});
		if({ dupHeld }, {
			tc:addError(line: m:line, msg: tc:errText:errHeldDuplicate(member: m:name));
		});
	}

	Function is checkHeldMembers(ClassInfo is classDef){
		while([Int is mi: 0], { mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			local Boolean is handled: false;
			if({ !m:hasModifier(kw: Keyword:HELD) }, {
				if({ m:kind == MemberKind:METHOD && m:name == ContractMethod:RESOLVE_HELD:value() }, {
					tc:addError(line: m:line, msg: "The resolution hook '{{m:name}}' in class '{{classDef:name}}' must be held: declare it 'held Function of Any is resolveHeld(String is name)'.");
				});
				handled: true;
			});
			if({ !handled && (m:hasModifier(kw: Keyword:REPLACE) || m:hasModifier(kw: Keyword:MERGE)) }, {
				tc:addError(line: m:line, msg: tc:errText:errHeldCombinesReplaceMerge(member: m:name, className: classDef:name));
				handled: true;
			});
			if({ !handled && (m:name == MetadataField:USING:value() || m:name == MetadataField:NAMESPACE:value() || m:name == MetadataField:CASTABLE:value()) }, {
				tc:addError(line: m:line, msg: "Loader directive '{{m:name}}' in class '{{classDef:name}}' cannot be 'held'.");
				handled: true;
			});
			if({ !handled && m:kind == MemberKind:CLASS }, {
				tc:addError(line: m:line, msg: "Nested class '{{m:name}}' in class '{{classDef:name}}' cannot be 'held'.");
				handled: true;
			});
			if({ !handled && m:kind == MemberKind:METHOD }, {
				handled: true;
				checkHeldMethodMember(classDef: classDef, m: m);
			});
			if({ !handled && !m:hasInit }, {
				tc:addError(line: m:line, msg: tc:errText:errHeldFieldRequiresInitializer(field: m:name, className: classDef:name));
			});
			mi++;
		});
	}

	## Rejects ambiguous inherited implementations: two distinct ancestors
	## with concrete bodies for the same method, where the class does not
	## declare it itself. Abstract declarations compose; diamond bases
	## deduplicate by name, and only maximal declarers compete.
	##
	## @param classDef: Class to validate.
	Function is checkMethodConflicts(ClassInfo is classDef){
		local Map of String to String is seenMethods: Map();
		each(list: classDef:baseClasses, action: local Function(String is baseName){
			local ClassInfo is anc: tc:findBaseClass(childCls: classDef, baseName: baseName);
			if({ anc:name != '' }, {
				times(count: anc:members:length(), worker: local Function(Int is mi){
					local Member is m: anc:members:get(index: mi);
					if({ m:kind == MemberKind:METHOD }, {
						seenMethods:set(key: m:name, value: 'true');
					});
				});
			});
		});
		local Array of String is names: seenMethods:keys();
		names:each(action: local Function(String is mName){
			local Boolean is declaredLocally: false;
			while([Int is mi: 0], { !declaredLocally && mi < classDef:members:length() }, {
				local Member is m: classDef:members:get(index: mi);
				if({ m:kind == MemberKind:METHOD && m:name == mName }, {
					declaredLocally: true;
				});
				mi++;
			});
			if({ !declaredLocally }, {
				local Map of String to String is seen: Map();
				local Array of String is declarers: Array();
				each(list: classDef:baseClasses, action: local Function(String is baseName){
					local ClassInfo is bCls: tc:findBaseClass(childCls: classDef, baseName: baseName);
					if({ bCls:name != '' }, {
						collectConcreteDeclarers(className: tc:classLookupKey(cls: bCls), methodName: mName, seen: seen, acc: declarers);
					});
				});
				local Array of String is maximal: Array();
				declarers:each(action: local Function(String is d){
					local Boolean is isSubsumed: false;
					declarers:each(action: local Function(String is other){
						if({ !isSubsumed && other != d && tc:isSubclassOf(subName: other, baseName: d) }, {
							isSubsumed: true;
						});
					});
					if({ !isSubsumed }, {
						maximal:add(item: d);
					});
				});
				if({ maximal:length() >= 2 }, {
					local String is msg: tc:errText:errConflictingInheritedMethods(
						className: classDef:name,
						method: mName,
						classA: maximal:get(index: 0),
						classB: maximal:get(index: 1)
					);
					tc:addError(line: classDef:line, msg: msg);
				});
			});
		});
	}

	## Validates inheritance, interface contracts, and override signatures.
	##
	## @param classDef: Class to inspect.
	local Function is checkParentAbstractMembers(ClassInfo is classDef, ClassInfo is parent, String is baseName){
		times(count: parent:members:length(), worker: local Function(Int is pmi){
			local Member is parentM: parent:members:get(index: pmi);
			local Boolean is isAbstract: (parentM:kind == MemberKind:FIELD && !parentM:hasInit)
				|| (parentM:kind == MemberKind:METHOD && parentM:body:length() == 0);
			if({ !isAbstract }, { return; });
			local Boolean is isImplemented: false;
			while([Int is mIdx: 0], { !isImplemented && mIdx < classDef:members:length() }, {
				local Member is subM: classDef:members:get(index: mIdx);
				if({ subM:name == parentM:name }, {
					if({ (subM:kind == MemberKind:METHOD && subM:body:length() > 0) || (subM:kind == MemberKind:FIELD && subM:hasInit) }, {
						isImplemented: true;
					});
				});
				mIdx++;
			});
			if({ !isImplemented }, {
				local String is msg: tc:errText:errUnimplementedAbstract(className: classDef:name, member: parentM:name, parentClass: baseName);
				tc:addError(line: classDef:line, msg: msg);
			});
		});
	}

	local Function is checkOverrideMethodSignature(ClassInfo is classDef, Member is subM, Member is parentM, String is baseName){
		if({ baseName == Primitive:ANY:value() }, {
			if({ !subM:hasModifier(kw: Keyword:REPLACE) && !subM:hasModifier(kw: Keyword:MERGE) }, {
				local String is msg: "Member '{{subM:name}}' in class '{{classDef:name}}' overrides root-contract member from 'Any', but is missing 'replace' modifier.";
				tc:addError(line: subM:line, msg: msg);
			});
			return;
		});
		if({ subM:name == 'init' }, { return; });
		if({ subM:params:length() != parentM:params:length() }, {
			local String is msg: "Method '{{subM:name}}' in class '{{classDef:name}}' parameter count mismatch with ancestor in '{{baseName}}'.";
			tc:addError(line: subM:line, msg: msg);
		}, {
			times(count: subM:params:length(), worker: local Function(Int is pIdx){
				local Parameter is subP: subM:params:get(index: pIdx);
				local Parameter is parentP: parentM:params:get(index: pIdx);
				if({ subP:paramType:name == 'Any' || subP:paramType:name == '' }, {
					subP:paramType: parentP:paramType;
				});
			});
		});
		local String is subRet: tc:resolveReturnType(t: subM:memberType);
		local String is parentRet: tc:resolveReturnType(t: parentM:memberType);
		if({ subM:memberType:name == '' || tc:isVoid(t: subM:memberType:name) }, {
			subM:memberType: parentM:memberType;
		}, {
			if({ !tc:isAssignable(target: subRet, source: parentRet) }, {
				local String is msg: "Method '{{subM:name}}' in class '{{classDef:name}}' return type '{{subRet}}' does not match ancestor return type '{{parentRet}}'.";
				tc:addError(line: subM:line, msg: msg);
			});
		});
	}

	local Function is checkParentOverrideMember(ClassInfo is classDef, Member is subM, Member is parentM, String is baseName){
		if({ parentM:hasModifier(kw: Keyword:LOCAL) || parentM:hasModifier(kw: Keyword:CONTAINED) }, {
			local String is vis: if({ parentM:hasModifier(kw: Keyword:LOCAL) }, { 'local' }, { 'contained' });
			local String is msg: "Member '{{subM:name}}' is {{vis}} in ancestor '{{baseName}}' and cannot be replaced or merged.";
			tc:addError(line: subM:line, msg: msg);
		});
		local Boolean is hasReplace: subM:hasModifier(kw: Keyword:REPLACE);
		local Boolean is hasMerge: subM:hasModifier(kw: Keyword:MERGE);
		if({ hasMerge }, {
			if({ subM:kind == MemberKind:METHOD }, {
				if({ parentM:kind == MemberKind:METHOD && parentM:body:length() == 0 }, {
					local String is msg: "Cannot merge method '{{subM:name}}' in class '{{classDef:name}}' with abstract method from '{{baseName}}'.";
					tc:addError(line: subM:line, msg: msg);
				});
			}, {
				applyMerge(classDef: classDef, subM: subM, parentM: parentM, baseName: baseName);
			});
		}, {
			if({ !hasReplace && subM:name != 'destroy' && !subM:name:startsWith(prefix: '_import_') }, {
				local String is msg: "Member '{{subM:name}}' in class '{{classDef:name}}' overrides ancestor member from '{{baseName}}', but is missing 'replace' modifier.";
				tc:addError(line: subM:line, msg: msg);
			});
		});
		if({ subM:kind == MemberKind:METHOD && parentM:kind == MemberKind:METHOD }, {
			checkOverrideMethodSignature(classDef: classDef, subM: subM, parentM: parentM, baseName: baseName);
		});
	}

	local Function is checkParentOverrides(ClassInfo is classDef, ClassInfo is parent, String is baseName){
		while([Int is smi: 0], { smi < classDef:members:length() }, {
			local Member is subM: classDef:members:get(index: smi);
			local Boolean is isOverridable: subM:kind != MemberKind:CLASS
				&& subM:name != MetadataField:NAMESPACE:value()
				&& subM:name != MetadataField:USING:value()
				&& subM:name != MetadataField:CASTABLE:value();
			if({ isOverridable }, {
				while([Int is pmi: 0], { pmi < parent:members:length() }, {
					local Member is parentM: parent:members:get(index: pmi);
					if({ parentM:kind != MemberKind:CLASS && subM:name == parentM:name }, {
						checkParentOverrideMember(classDef: classDef, subM: subM, parentM: parentM, baseName: baseName);
					});
					pmi++;
				});
			});
			smi++;
		});
	}

	Function is checkInheritance(ClassInfo is classDef){
		tc:currentSourceFile: classDef:sourceFile;
		local Boolean is hasInit: false;
		while([Int is mi: 0], { !hasInit && mi < classDef:members:length() }, {
			if({ classDef:members:get(index: mi):name == ContractMethod:INIT:value() }, { hasInit: true; });
			mi++;
		});
		each(list: classDef:baseClasses, action: local Function(String is baseName){
			local ClassInfo is parent: tc:findBaseClass(childCls: classDef, baseName: baseName);
			if({ parent:name == '' && baseName == classDef:name }, {
				tc:addError(line: classDef:line, msg: "Class '{{classDef:name}}' cannot inherit from itself.");
			});
			local Boolean is isOuterLink: classDef:outerName != ''
				&& (classDef:outerName == baseName || classDef:outerName:contains(needle: ':' . baseName));
			if({ parent:name == baseName && !isOuterLink }, {
				if({ hasInit && baseName != Primitive:ANY:value() }, {
					checkParentAbstractMembers(classDef: classDef, parent: parent, baseName: baseName);
				});
				checkParentOverrides(classDef: classDef, parent: parent, baseName: baseName);
			});
		});
		checkMethodConflicts(classDef: classDef);
		checkShadowTargets(classDef: classDef);
		checkHeldMembers(classDef: classDef);
		checkMetadataFieldTypes(classDef: classDef);
	}

	## Enforces canonical declared types on loader metadata fields:
	## `using` -> `[[String]]`, `namespace` -> `[String]`,
	## `castable` -> `Map of Any to Function`.
	##
	## @param classDef: Class to validate.
	Function is checkMetadataFieldTypes(ClassInfo is classDef){
		times(count: classDef:members:length(), worker: local Function(Int is mi){
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD }, {
				local Type is mt: m:memberType;
				if({ m:name == MetadataField:USING:value() }, {
					local Boolean is okUsing: mt:name == 'List' && mt:params:length() == 1
						&& mt:params:get(index: 0):name == 'List' && mt:params:get(index: 0):params:length() == 1
						&& mt:params:get(index: 0):params:get(index: 0):name == Primitive:STRING:value();
					if({ !okUsing }, {
						tc:addError(line: m:line, msg: "Metadata field 'using' in class '{{classDef:name}}' must have type '[[String]]'.");
					});
				});
				if({ m:name == MetadataField:NAMESPACE:value() }, {
					local Boolean is okNs: mt:name == 'List' && mt:params:length() == 1 && mt:params:get(index: 0):name == Primitive:STRING:value();
					if({ !okNs }, {
						tc:addError(line: m:line, msg: "Metadata field 'namespace' in class '{{classDef:name}}' must have type '[String]'.");
					});
				});
				if({ m:name == MetadataField:CASTABLE:value() }, {
					local Boolean is okCast: mt:name == 'Map' && mt:params:length() == 2
						&& mt:params:get(index: 0):name == Primitive:ANY:value()
						&& mt:params:get(index: 1):name == 'Function';
					if({ !okCast }, {
						tc:addError(line: m:line, msg: "Metadata field 'castable' in class '{{classDef:name}}' must have type 'Map of Any to Function'.");
					});
				});
			});
		});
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
		if({ subM:kind != MemberKind:FIELD }, {
			tc:addError(line: subM:line, msg: "'merge' is only valid on fields; member '{{subM:name}}' in class '{{classDef:name}}' is not a field.");
			return;
		});
		local String is typeName: subM:memberType:name;
		local Boolean is isMetaField: subM:name == 'using' || subM:name == 'namespace' || subM:name == 'castable';
		if({ !isMetaField }, {
			if({ !tc:isAssignable(target: 'Mergeable', source: typeName) }, {
				tc:addError(line: subM:line, msg: "'merge' requires a Mergeable field; '{{typeName}}' does not extend Mergeable.");
				return;
			});
			local String is parentTypeStr: tc:formatVarTypeString(t: parentM:memberType);
			local String is subTypeStr: tc:formatVarTypeString(t: subM:memberType);
			if({ parentTypeStr != '' && subTypeStr != '' && !tc:isAssignable(target: parentTypeStr, source: subTypeStr) }, {
				tc:addError(line: subM:line, msg: "'merge' field '{{subM:name}}' type '{{subTypeStr}}' does not match ancestor type '{{parentTypeStr}}' in '{{baseName}}'.");
				return;
			});
			return;
		});
		if({ !parentM:hasInit }, {
			return;
		});
		local Expression is parentInit: parentM:initExpr;
		local [Expression] is parentItems: [];
		local Boolean is parentIsList: false;
		match(on: parentInit, when: [
			Expression:ArrayLit: local Function([Expression] is items){
				parentIsList: true;
				parentItems: items;
			}
		], default: {});
		if({ !parentIsList }, {
			tc:addError(line: subM:line, msg: "'merge' requires a constant list literal in parent '{{baseName}}.{{parentM:name}}.");
			return;
		});
		if({ !subM:hasInit }, {
			return;
		});
		local Expression is childInit: subM:initExpr;
		local [Expression] is childItems: [];
		local Boolean is childIsList: false;
		match(on: childInit, when: [
			Expression:ArrayLit: local Function([Expression] is items){
				childIsList: true;
				childItems: items;
			}
		], default: {});
		if({ !childIsList }, {
			tc:addError(line: subM:line, msg: "'merge' requires a constant list literal initializer on '{{classDef:name}}.{{subM:name}}.");
			return;
		});
		local [Expression] is combined: [];
		times(count: parentItems:length(), worker: local Function(Int is pi){
			combined:push(item: parentItems:get(index: pi));
		});
		times(count: childItems:length(), worker: local Function(Int is ci){
			combined:push(item: childItems:get(index: ci));
		});
		local Expression is folded: Expression:ArrayLit(items: combined);
		folded:setLine(line: childInit:line);
		subM:initExpr: folded;
	}

	## Populates `fieldTypes` for a class including inherited fields.
	##
	## @param classDef: Class to collect from.
	Function is collectClassFieldTypes(ClassInfo is classDef){
		each(list: classDef:baseClasses, action: local Function(String is baseName){
			local ClassInfo is parent: tc:findBaseClass(childCls: classDef, baseName: baseName);
			if({ parent:name == '' && baseName == classDef:name }, {
				tc:addError(line: classDef:line, msg: "Class '{{classDef:name}}' cannot inherit from itself.");
			});
			if({ parent:name != '' }, {
				collectClassFieldTypes(classDef: parent);
			});
		});
		times(count: classDef:members:length(), worker: local Function(Int is mi){
			local Member is m: classDef:members:get(index: mi);
			# Metadata members carry no type and are not fields of the
			# generated struct; HELD members are class-scoped
			#  — an instance reference reaches exactly the
			# instance members, so held names stay out of fieldTypes.
			if({ m:kind == MemberKind:FIELD && m:memberType:name != '' && !m:hasModifier(kw: Keyword:HELD) }, {
				tc:fieldTypes:set(key: m:name, value: tc:semTypeFromAst(t: m:memberType));
			});
		});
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
		times(count: classDef:members:length(), worker: local Function(Int is mi){
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' && !m:hasModifier(kw: Keyword:HELD) }, {
				handlers:push(item: m);
			});
		});
		if({ handlers:length() == 0 }, { return; });
		local Int is catchAllCount: 0;
		local Array of String is seenKinds: Array();
		local Int is hi: 0;
		while({ hi < handlers:length() }, {
			local Member is m: handlers:get(index: hi);
			tc:currentLine: m:line;
			if({ m:sourceFile != '' }, {
				tc:currentSourceFile: m:sourceFile;
			});
			if({ m:params:length() != 1 }, {
				tc:addError(line: m:line, msg: "SpecErrorHandler must take exactly one parameter; found {{m:params:length()}}.");
			}, {
				local Parameter is p: m:params:get(index: 0);
				local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
				local String is pTy: pSem:toKey();
				local Boolean is paramOk: false;
				local String is kindTy: '';
				if({ pSem:baseName() == 'SpecError' && (!pSem:isGeneric() || pSem:elemType():isAny()) }, {
					paramOk: true;
					catchAllCount: catchAllCount + 1;
				}, {
					if({ pSem:baseName() == 'SpecError' && pSem:isGeneric() }, {
						kindTy: pSem:elemType():baseName();
					});
					local ClassInfo is kindCls: tc:findClass(name: kindTy);
					paramOk: kindCls:name != '' && kindCls:baseClass == tc:names:enumHeader();
				});
				if({ !paramOk }, {
					tc:addError(line: m:line, msg: "SpecErrorHandler parameter must be SpecError or SpecError of <kind enum>; found '{{pTy}}'.");
				}, {
					if({ kindTy != '' }, {
						local Boolean is dup: false;
						times(count: seenKinds:length(), worker: local Function(Int is si){
							if({ seenKinds:get(index: si, default: '') == kindTy }, {
								dup: true;
							});
						});
						if({ dup }, {
							tc:addError(line: m:line, msg: "Duplicate SpecErrorHandler kind '{{kindTy}}'; a class declares each kind at most once.");
						}, {
							seenKinds:add(item: kindTy);
						});
					});
				});
			});
			local String is retTy: tc:resolveReturnType(t: m:memberType);
			if({ retTy != 'Boolean' }, {
				tc:addError(line: m:line, msg: "SpecErrorHandler must return Boolean; found '{{retTy}}'.");
			});
			hi++;
		});
		if({ catchAllCount > 1 }, {
			local Member is second: handlers:get(index: 1);
			tc:currentLine: second:line;
			tc:addError(line: second:line, msg: "A class may declare at most one catch-all SpecErrorHandler; found {{catchAllCount}}.");
		});
	}

	local Function is checkClassFieldMember(ClassInfo is classDef, Member is m){
		tc:currentLine: m:line;
		if({ m:sourceFile != '' }, { tc:currentSourceFile: m:sourceFile; });
		if({ !m:name:startsWith(prefix: '_import_') }, {
			tc:validateTypeAccess(t: m:memberType, line: m:line);
		});
		local Boolean is isDataField: m:name != MetadataField:USING:value()
			&& m:name != MetadataField:NAMESPACE:value()
			&& m:name != MetadataField:CASTABLE:value()
			&& !m:name:startsWith(prefix: '_import_');
		if({ !isDataField }, { return; });
		local SemType is declaredSem: tc:semTypeFromAst(t: m:memberType);
		local String is declaredType: declaredSem:toKey();
		local Boolean is inThreadPkg: tc:namespaceEquals(
			segs: tc:currentClassDef:namespaceSegments(),
			want: Array(['base', 'sys', 'thread'])
		);
		if({ !inThreadPkg && tc:containsThreadScopeType(t: declaredType) }, {
			tc:addError(line: m:line, msg: "Cannot store 'ThreadScope' in field '{{classDef:name}}:{{m:name}}'; 'ThreadScope' is lexically scoped to 'ThreadScope:open' and cannot escape.");
		});
		if({ m:hasInit }, {
			local Boolean is savedHeldInit: tc:inHeldInit;
			if({ m:hasModifier(kw: Keyword:HELD) }, { tc:inHeldInit: true; });
			local SemType is initSem: tc:inferExpressionType(expr: m:initExpr, expected: declaredSem);
			tc:inHeldInit: savedHeldInit;
			if({ !tc:isAssignableSem(targetSem: declaredSem, sourceSem: initSem) }, {
				local String is msg: "Type mismatch in field '{{classDef:name}}:{{m:name}}': cannot assign '{{initSem:toKey()}}' to '{{declaredType}}'.";
				tc:addError(line: m:line, msg: msg);
			});
		});
	}

	local Function is checkClassMethodMember(ClassInfo is classDef, Member is m){
		tc:unassignedFields: Map();
		if({ m:name == ContractMethod:INIT:value() }, {
			times(count: classDef:members:length(), worker: local Function(Int is fmi){
				local Member is fm: classDef:members:get(index: fmi);
				if({ fm:kind == MemberKind:FIELD && !fm:hasInit && fm:name != ContractMethod:USING:value() && !fm:hasModifier(kw: Keyword:HELD) }, {
					tc:unassignedFields:set(key: fm:name, value: 'true');
				});
			});
		});
		local Boolean is savedHeldFn: tc:inHeldFunction;
		local Map of String to SemType is savedFnFields: tc:fieldTypes;
		if({ m:hasModifier(kw: Keyword:HELD) }, {
			tc:inHeldFunction: true;
			tc:fieldTypes: Map();
		});
		tc:checkMethod(method: m);
		if({ m:name == ContractMethod:INIT:value() && m:body:length() > 0 }, {
			times(count: classDef:members:length(), worker: local Function(Int is fmi){
				local Member is fm: classDef:members:get(index: fmi);
				local Boolean is stillUnassigned: fm:kind == MemberKind:FIELD && !fm:hasInit && !fm:hasModifier(kw: Keyword:HELD)
					&& fm:name != MetadataField:USING:value() && fm:name != MetadataField:NAMESPACE:value()
					&& fm:name != MetadataField:CASTABLE:value() && !fm:name:startsWith(prefix: '_import_')
					&& tc:unassignedFields:has(key: fm:name);
				if({ stillUnassigned }, {
					local String is fType: tc:formatVarTypeString(t: fm:memberType);
					local Boolean is isValPrim: tc:isNumericType(t: fType) || fType == Primitive:BOOLEAN:value();
					local Boolean is isAutoList: fm:memberType:isList() || tc:semTypeFromAst(t: fm:memberType):isList();
					local Boolean is isTypeParam: tc:strListHas(xs: classDef:typeParams, target: fType);
					if({ !isValPrim && !isAutoList && !isTypeParam }, {
						tc:addError(line: m:line, msg: "Field '{{fm:name}}' of type '{{tc:displayType(t: fType)}}' in class '{{classDef:name}}' is not initialized by 'init' (Spec does not have null).");
					});
				});
			});
		});
		tc:inHeldFunction: savedHeldFn;
		tc:fieldTypes: savedFnFields;
		tc:unassignedFields: Map();
	}

	local Function is checkClassUninitializedFields(ClassInfo is classDef, Boolean is classHasInit){
		if({ tc:bindings:isSysinternal(cls: classDef) || classDef:baseClass == tc:names:enumHeader() }, { return; });
		times(count: classDef:members:length(), worker: local Function(Int is fmi){
			local Member is fm: classDef:members:get(index: fmi);
			local Boolean is isUninitField: fm:kind == MemberKind:FIELD && !fm:hasInit
				&& fm:name != MetadataField:USING:value() && fm:name != MetadataField:NAMESPACE:value()
				&& fm:name != MetadataField:CASTABLE:value() && !fm:name:startsWith(prefix: '_import_');
			if({ isUninitField }, {
				local String is fType: tc:formatVarTypeString(t: fm:memberType);
				local Boolean is isValPrim: tc:isNumericType(t: fType) || fType == Primitive:BOOLEAN:value();
				local Boolean is isAutoList: fm:memberType:isList() || tc:semTypeFromAst(t: fm:memberType):isList();
				local Boolean is isTypeParam: tc:strListHas(xs: classDef:typeParams, target: fType);
				if({ !isValPrim && !isAutoList && !isTypeParam }, {
					if({ fm:hasModifier(kw: Keyword:HELD) }, {
						tc:addError(line: fm:line, msg: "Held field '{{fm:name}}' of type '{{tc:displayType(t: fType)}}' in class '{{classDef:name}}' must be initialized (Spec does not have null).");
					}, {
						local Boolean is isPubDefaultStr: !fm:hasModifier(kw: Keyword:LOCAL) && (fType == 'String' || fType == 'Str');
						if({ !classHasInit && !isPubDefaultStr }, {
							tc:addError(line: fm:line, msg: "Field '{{fm:name}}' of type '{{tc:displayType(t: fType)}}' in class '{{classDef:name}}' must be initialized or assigned in 'init' (Spec does not have null).");
						});
					});
				});
			});
		});
	}

	Function is checkClass(ClassInfo is classDef){
		tc:currentClassName: classDef:name;
		tc:currentClassDef: classDef;
		tc:currentSourceFile: classDef:sourceFile;
		tc:fieldTypes: Map();
		collectClassFieldTypes(classDef: classDef);

		times(count: classDef:members:length(), worker: local Function(Int is mi){
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD }, {
				checkClassFieldMember(classDef: classDef, m: m);
			});
		});

		checkSpecErrorHandlerGroup(classDef: classDef);

		local Boolean is classHasInit: false;
		times(count: classDef:members:length(), worker: local Function(Int is mi){
			local Member is m: classDef:members:get(index: mi);
			match(on: m:kind, when: [
				MemberKind:METHOD: {
					if({ m:name == ContractMethod:INIT:value() }, { classHasInit: true; });
					checkClassMethodMember(classDef: classDef, m: m);
				},
				MemberKind:CLASS: {
					local String is savedClass: tc:currentClassName;
					local ClassInfo is savedClassDef: tc:currentClassDef;
					local Map of String to SemType is savedFields: Map();
					tc:fieldTypes:keys():each(action: local Function(String is k){
						savedFields:set(key: k, value: tc:fieldTypes:get(key: k, default: SemTypes:EMPTY));
					});
					local Map of String to String is savedUnassigned: Map();
					tc:unassignedFields:keys():each(action: local Function(String is k){
						savedUnassigned:set(key: k, value: tc:unassignedFields:getString(key: k));
					});
					checkClass(classDef: m:nestedClass);
					tc:currentClassName: savedClass;
					tc:currentClassDef: savedClassDef;
					tc:fieldTypes: savedFields;
					tc:unassignedFields: savedUnassigned;
				},
				else: {}
			]);
		});
		checkClassUninitializedFields(classDef: classDef, classHasInit: classHasInit);
	}
}
