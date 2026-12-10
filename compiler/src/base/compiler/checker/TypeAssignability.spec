#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: TypeAssignability.

Class is TypeAssignability{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, Member, MemberKind, ClassInfo, ContractMethod, Primitive]],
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

	Function is rebuildClassIndex(){
		tc:classByQual: Map();
		tc:nsToClasses: Map();
		tc:classByBare: Map();
		tc:classByFloor: Map();
		tc:classByNested: Map();
		local Int is count: tc:programClasses:length();
		local Int is i: 0;
		while { i < count } {
			local ClassInfo is c: tc:programClasses:get(index: i);
			local String is cNs: c:namespaceJoined();
			if { cNs != '' && c:outerName == '' } then {
				local Array of String is nsArr: tc:nsToClasses:get(key: cNs, default: Array());
				nsArr:add(item: c:name);
				tc:nsToClasses:set(key: cNs, value: nsArr);
			}
			if { c:outerName == '' } then {
				local String is q: "{{cNs}}:{{c:name}}";
				if { !tc:classByQual:has(key: q) } then {
					tc:classByQual:set(key: q, value: c);
				}
				local Array of String is cSegs: c:namespaceSegments();
				local Boolean is isFloor: cSegs:length() > 0 && cSegs:get(index: cSegs:length() - 1) == 'sysinternal';
				if { !isFloor } then {
					if { !tc:classByBare:has(key: c:name) } then {
						tc:classByBare:set(key: c:name, value: c);
					}
				} else {
					if { !tc:classByFloor:has(key: c:name) } then {
						tc:classByFloor:set(key: c:name, value: c);
					}
				}
			} else {
				local String is nq: c:qualifiedName();
				local String is q: "{{cNs}}:{{nq}}";
				if { !tc:classByQual:has(key: q) } then {
					tc:classByQual:set(key: q, value: c);
				}
				if { !tc:classByNested:has(key: nq) } then {
					tc:classByNested:set(key: nq, value: c);
				}
			}
			i++;
		}
	}

	## Finds a class descriptor by name.
	##
	## @param name: Target class name.
	## @return: The descriptor, or an unnamed one when absent.
	Function of ClassInfo is findClass(String is name){
		local ClassInfo is emptyRes: (name: '', baseClass: '', members: []);
		local Boolean is hasColon: name:contains(needle: ':');
		if { hasColon } then {
			if { tc:classByQual:has(key: name) } then {
				return tc:classByQual:get(key: name, default: emptyRes);
			}
			if { tc:currentClassDef:name != '' } then {
				local Int is cIdx: name:indexOf(search: ':', default: -1);
				if { cIdx > 0 } then {
					local String is head: name:substring(start: 0, end: cIdx);
					local String is tail: name:substring(start: cIdx + 1, end: name:length());
					local String is impOuter: tc:currentImportQualified(bareName: head);
					if { impOuter != '' && !impOuter:contains(needle: 'sysinternal:') } then {
						local String is impNested: "{{impOuter}}:{{tail}}";
						if { tc:classByQual:has(key: impNested) } then {
							return tc:classByQual:get(key: impNested, default: emptyRes);
						}
					}
				}
				local String is curNs: tc:currentClassDef:namespaceJoined();
				if { !curNs:endsWith(suffix: 'sysinternal') } then {
					local String is sameNested: "{{curNs}}:{{name}}";
					if { tc:classByQual:has(key: sameNested) } then {
						return tc:classByQual:get(key: sameNested, default: emptyRes);
					}
				}
			}
			if { tc:classByNested:has(key: name) } then {
				return tc:classByNested:get(key: name, default: emptyRes);
			}
			return emptyRes;
		}
		if { tc:currentClassDef:name != '' } then {
			if { tc:currentClassDef:name == name } then {
				return tc:currentClassDef;
			}
			local String is impQ: tc:currentImportQualified(bareName: name);
			if { impQ != '' && !impQ:contains(needle: 'sysinternal:') && tc:classByQual:has(key: impQ) } then {
				return tc:classByQual:get(key: impQ, default: emptyRes);
			}
			local String is curNs: tc:currentClassDef:namespaceJoined();
			if { !curNs:endsWith(suffix: 'sysinternal') } then {
				local String is sameQ: "{{curNs}}:{{name}}";
				if { tc:classByQual:has(key: sameQ) } then {
					return tc:classByQual:get(key: sameQ, default: emptyRes);
				}
			}
		}
		if { tc:classByBare:has(key: name) } then {
			return tc:classByBare:get(key: name, default: emptyRes);
		}
		if { tc:classByFloor:has(key: name) } then {
			return tc:classByFloor:get(key: name, default: emptyRes);
		}
		return emptyRes;
	}

	## Resolves [baseName] as a parent of [childCls], checking [childCls]'s
	## `using` imports first and never returning [childCls] itself.
	## Returns a unique lookup key for [cls] that round-trips through [findClass].
	Function of String is classLookupKey(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		local String is q: cls:qualifiedName();
		return "{{ns}}:{{q}}";
	}

	## Scans [cls]'s own `using` declaration for [bareName] without recursing into bases.
	Function of String is directImportQualifiedFor(ClassInfo is cls, String is bareName){
		local String is found: '';
		local Int is mi: 0;
		while { found == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { found == '' && ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									local String is nsJoined: '';
									local String is targetOrig: '';
									times segs:length() { (Int is si)
										match segs:get(index: si) when [
											Expression:StringLit: local Function(String is s){
												if { s != '*' } then {
													nsJoined: if({ nsJoined == '' }, { s }, { nsJoined . ':' . s });
												}
											},
											Expression:Ident: local Function(String is s){
												if { s == bareName } then { targetOrig: s; }
											},
											Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
												if { target == bareName } then {
													match inner when [
														Expression:Ident: local Function(String is orig){ targetOrig: orig; }
													] default {}
												}
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times grpItems:length() { (Int is gi)
													match grpItems:get(index: gi) when [
														Expression:Ident: local Function(String is gs){
															if { gs == bareName } then { targetOrig: gs; }
														},
														Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
															if { target == bareName } then {
																match inner when [
																	Expression:Ident: local Function(String is orig){ targetOrig: orig; }
																] default {}
															}
														}
													] default {}
												}
											}
										] default {}
									}
									if { targetOrig != '' && nsJoined != '' } then {
										found: "{{nsJoined}}:{{targetOrig}}";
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
		return found;
	}

	## Resolves [baseName] as a parent of [childCls], checking [childCls]'s
	## `using` imports first and never returning [childCls] itself.
	Function of ClassInfo is findBaseClass(ClassInfo is childCls, String is baseName){
		local ClassInfo is emptyRes: (name: '', baseClass: '', members: []);
		if { baseName == '' } then { return emptyRes; }
		local String is selfQ: classLookupKey(cls: childCls);
		if { baseName:contains(needle: ':') } then {
			if { tc:classByQual:has(key: baseName) } then {
				local ClassInfo is cand: tc:classByQual:get(key: baseName, default: emptyRes);
				if { classLookupKey(cls: cand) != selfQ } then { return cand; }
			}
			if { tc:classByNested:has(key: baseName) } then {
				local ClassInfo is cand: tc:classByNested:get(key: baseName, default: emptyRes);
				if { classLookupKey(cls: cand) != selfQ } then { return cand; }
			}
			return emptyRes;
		}
		local String is impQ: directImportQualifiedFor(cls: childCls, bareName: baseName);
		if { impQ != '' && !impQ:contains(needle: 'sysinternal:') && tc:classByQual:has(key: impQ) } then {
			local ClassInfo is cand: tc:classByQual:get(key: impQ, default: emptyRes);
			if { classLookupKey(cls: cand) != selfQ } then { return cand; }
		}
		local String is curNs: childCls:namespaceJoined();
		if { childCls:outerName != '' && (childCls:outerName == baseName || childCls:outerName:endsWith(suffix: ':' . baseName)) } then {
			local String is outerQ: "{{curNs}}:{{childCls:outerName}}";
			if { tc:classByQual:has(key: outerQ) } then {
				local ClassInfo is cand: tc:classByQual:get(key: outerQ, default: emptyRes);
				if { classLookupKey(cls: cand) != selfQ } then { return cand; }
			}
		}
		if { !curNs:endsWith(suffix: 'sysinternal') } then {
			local String is sameQ: "{{curNs}}:{{baseName}}";
			if { tc:classByQual:has(key: sameQ) } then {
				local ClassInfo is cand: tc:classByQual:get(key: sameQ, default: emptyRes);
				if { classLookupKey(cls: cand) != selfQ } then { return cand; }
			}
		}
		if { tc:classByBare:has(key: baseName) } then {
			local ClassInfo is cand: tc:classByBare:get(key: baseName, default: emptyRes);
			if { classLookupKey(cls: cand) != selfQ } then { return cand; }
		}
		if { tc:classByFloor:has(key: baseName) } then {
			local ClassInfo is cand: tc:classByFloor:get(key: baseName, default: emptyRes);
			if { classLookupKey(cls: cand) != selfQ } then { return cand; }
		}
		return emptyRes;
	}

	## True when [subName] inherits from [baseName] (transitively).
	##
	## @param subName: Candidate subtype.
	## @param baseName: Candidate base type.
	## @return: Subclass relationship.
	Function of Boolean is isSubclassOf(String is subName, String is baseName, Map of String is visited: Map:init()){
		if { subName == '' || baseName == '' } then {
			return false;
		}
		if { subName == baseName } then {
			return true;
		}
		local ClassInfo is subCls: findClass(name: subName);
		if { subCls:name == '' } then {
			return false;
		}
		local String is subQ: classLookupKey(cls: subCls);
		if { visited:has(key: subQ) } then {
			return false;
		}
		visited:set(key: subQ, value: 'true');
		if { subQ == baseName } then {
			return true;
		}
		local ClassInfo is baseCls: findClass(name: baseName);
		if { baseCls:name != '' && subQ == classLookupKey(cls: baseCls) } then {
			return true;
		}
		local Boolean is matched: false;
		each subCls:baseClasses { (String is pName)
			if { !matched } then {
				local ClassInfo is pCls: findBaseClass(childCls: subCls, baseName: pName);
				if { pCls:name != '' } then {
					local String is pQ: classLookupKey(cls: pCls);
					local Boolean is parentMatches: (baseCls:name != '' && pQ == classLookupKey(cls: baseCls))
						|| (baseCls:name == '' && pName == baseName)
						|| isSubclassOf(subName: pQ, baseName: baseName, visited: visited);
					if { parentMatches } then {
						matched: true;
					}
				}
			}
		}
		return matched;
	}

	## True when [name] is part of the implicit root declaration spine
	## (`Class -> Stringable -> Loadable -> base:sysinternal:Loadable -> Any`
	## or `Enum`). Every class inherits these implicitly, so they do not
	## count as a shared user parent class when unifying array element types.
	##
	## @param name: Class name.
	## @return: true when [name] is an implicit root class.
	Function of Boolean is isImplicitRootClass(String is name){
		return name == 'Any' || name == 'Object' || name == 'Class' || name == 'Partial' || name == 'Interface'
			|| name == 'Stringable' || name == 'Loadable' || name == 'base:sysinternal:Loadable' || name == 'Enum';
	}

	## Collects all non-implicit-root ancestor classes of [className] in
	## declaration order across single and multiple inheritance.
	##
	## @param className: Starting class name.
	## @param visited: Cycle/revisit guard map.
	## @param acc: Output array of ancestor class names.
	Function is collectUserAncestors(String is className, Map of String is visited: Map:init(), Array of String is acc){
		if { className == '' || isImplicitRootClass(name: className) } then {
			return;
		}
		local ClassInfo is cls: findClass(name: className);
		if { cls:name == '' } then {
			return;
		}
		local String is clsQ: classLookupKey(cls: cls);
		if { visited:has(key: clsQ) } then {
			return;
		}
		visited:set(key: clsQ, value: 'true');
		each cls:baseClasses { (String is baseName)
			if { !isImplicitRootClass(name: baseName) } then {
				local ClassInfo is bCls: findBaseClass(childCls: cls, baseName: baseName);
				local String is bKey: if({ bCls:name != '' }, { classLookupKey(cls: bCls) }, { baseName });
				if { !visited:has(key: bKey) } then {
					local Boolean is present: false;
					acc:each(action: local Function(String is existing){
						if { existing == bKey } then {
							present: true;
						}
					});
					if { !present } then {
						acc:add(item: bKey);
					}
				}
			}
		}
		each cls:baseClasses { (String is baseName)
			local ClassInfo is bCls: findBaseClass(childCls: cls, baseName: baseName);
			if { bCls:name != '' } then {
				collectUserAncestors(className: classLookupKey(cls: bCls), visited: visited, acc: acc);
			}
		}
	}

	## Normalizes 'of' and bracketed generic type spellings ('Array of String',
	## 'Map[String, Int]') to the canonical colon form ('Array:String',
	## 'Map:String:Int').
	##
	## @param t: Type name.
	## @return: Normalized type name.
	Function of String is normalizeContainerType(String is t){
		local String is norm: t;
		local Int is ofIdx: norm:indexOf(search: ' of ', default: -1);
		while { ofIdx > 0 } {
			norm: "{{norm:substring(start: 0, end: ofIdx)}}:{{norm:substring(start: ofIdx + 4, end: norm:length())}}";
			ofIdx: norm:indexOf(search: ' of ', default: -1);
		}
		if { norm:contains(needle: '[') && norm:endsWith(suffix: ']') } then {
			norm: norm:replaceAll(search: '[', replacement: ':'):replaceAll(search: ', ', replacement: ':');
			norm: norm:replaceAll(search: ',', replacement: ':'):replaceAll(search: ']', replacement: '');
		}
		return norm;
	}

	## Validates that all element types in an array are mutually compatible:
	## either all the same primitive type, all the same class/container type,
	## or all sharing a user parent class via single or multiple inheritance.
	## Emits a diagnostic and returns '' when incompatible.
	##
	## @param elemTypes: Inferred types of the array's elements.
	## @return: The unified element type, or '' when empty or incompatible.
	Function of String is unifyArrayElementTypes(Array of String is elemTypes){
		local Array of String is concrete: Array();
		elemTypes:each(action: local Function(String is rawT){
			if { rawT != '' && rawT != Primitive:ANY:value() } then {
				concrete:add(item: normalizeContainerType(t: rawT));
			}
		});
		if { concrete:length() == 0 } then {
			return '';
		}
		local String is firstT: concrete:get(index: 0);
		if { concrete:length() == 1 } then {
			return firstT;
		}
		local Boolean is allSame: true;
		concrete:each(action: local Function(String is ct){
			if { ct != firstT } then {
				allSame: false;
			}
		});
		if { allSame } then {
			return firstT;
		}
		local SemType is firstSem: tc:parseSemType(s: firstT);
		# Function references / closures.
		if { firstSem:isFunction() } then {
			local String is badFn: '';
			concrete:each(action: local Function(String is ct){
				if { badFn == '' && !tc:parseSemType(s: ct):isFunction() } then {
					badFn: ct;
				}
			});
			if { badFn != '' } then {
				reportIncompatibleArrayElem(firstT: firstT, otherT: badFn);
				return '';
			}
			return 'Function';
		}
		# Primitive types must all be the exact same primitive type.
		if { firstSem:isPrimitive() } then {
			local String is badPrim: '';
			concrete:each(action: local Function(String is ct){
				if { badPrim == '' && ct != firstT } then {
					badPrim: ct;
				}
			});
			reportIncompatibleArrayElem(firstT: firstT, otherT: badPrim);
			return '';
		}
		# Nested container types (Array, List, Map).
		if { firstSem:isContainer() } then {
			return unifyContainerArrayElemTypes(firstT: firstT, firstSem: firstSem, concrete: concrete);
		}
		# Class / enum types: check that none of the remaining elements are
		# primitives, containers, or distinct traditional enums.
		local String is mismatchT: '';
		concrete:each(action: local Function(String is ct){
			if { mismatchT == '' && ct != firstT } then {
				local SemType is ctSem: tc:parseSemType(s: ct);
				if { ctSem:isPrimitive() || ctSem:isFunction() || ctSem:isContainer() || tc:isSimpleEnumName(name: firstT) || tc:isSimpleEnumName(name: ct) } then {
					mismatchT: ct;
				}
			}
		});
		if { mismatchT != '' } then {
			reportIncompatibleArrayElem(firstT: firstT, otherT: mismatchT);
			return '';
		}
		# Search for a shared user parent class across single and multiple inheritance.
		local Array of String is candidates: Array([firstT]);
		collectUserAncestors(className: firstT, acc: candidates);
		local String is sharedParent: '';
		candidates:each(action: local Function(String is cand){
			if { sharedParent == '' && !isImplicitRootClass(name: cand) } then {
				local Boolean is allMatch: true;
				concrete:each(action: local Function(String is ct){
					if { allMatch && !isSubclassOf(subName: ct, baseName: cand) } then {
						allMatch: false;
					}
				});
				if { allMatch } then {
					sharedParent: cand;
				}
			}
		});
		if { sharedParent != '' } then {
			return sharedParent;
		}
		local String is badCls: '';
		concrete:each(action: local Function(String is ct){
			if { badCls == '' && ct != firstT } then {
				badCls: ct;
			}
		});
		reportIncompatibleArrayElem(firstT: firstT, otherT: badCls);
		return '';
	}

	local Function of String is unifyContainerArrayElemTypes(String is firstT, SemType is firstSem, Array of String is concrete){
		local String is firstBase: firstSem:baseName();
		local String is badCont: '';
		concrete:each(action: local Function(String is ct){
			if { badCont == '' && tc:parseSemType(s: ct):baseName() != firstBase } then {
				badCont: ct;
			}
		});
		if { badCont != '' } then {
			reportIncompatibleArrayElem(firstT: firstT, otherT: badCont);
			return '';
		}
		if { firstBase == 'Array' || firstBase == 'List' } then {
			local Array of String is innerTypes: Array();
			concrete:each(action: local Function(String is ct){
				local String is et: tc:parseSemType(s: ct):elemType():toKey();
				if { et != '' } then { innerTypes:add(item: et); }
			});
			if { innerTypes:length() == 0 } then { return firstBase; }
			local String is innerU: unifyArrayElementTypes(elemTypes: innerTypes);
			if { innerU == '' } then { return ''; }
			return (firstBase . ':' . innerU):intern();
		}
		return firstT;
	}

	local Function is reportIncompatibleArrayElem(String is firstT, String is otherT){
		local String is detail: 'array elements must all be the same primitive type, the same class type, or share a parent class';
		tc:addError(line: tc:currentLine, msg: "Incompatible array element types: '{{firstT}}' and '{{otherT}}' ({{detail}}).");
	}

	## True when [st] is an inherently immutable value type (primitive scalar, String/Str, simple enum, or already ReadOnly/Queue/Atomic).
	Function of Boolean is isInherentlyImmutableSem(SemType is st){
		if { st:isEmpty() || st:isAny() || st:isReadOnly() || st:isQueue() || st:isAtomic() } then {
			return true;
		}
		if { st:isNumeric() || st:primitive() == Primitive:BOOLEAN || st:isStringLike() || st:isRawPtr() } then {
			return true;
		}
		if { st:isNamed() } then {
			local String is bn: st:baseName();
			if { tc:isSimpleEnumName(name: bn) } then { return true; }
		}
		return false;
	}

	## Determines whether a structured source [SemType] is assignable to a target [SemType].
	Function of Boolean is isAssignableSem(SemType is targetSem, SemType is sourceSem){
		if { targetSem:isEmpty() || sourceSem:isEmpty() || targetSem:isAny() || sourceSem:isAny() } then {
			return true;
		}
		if { targetSem:equals(other: sourceSem) } then {
			return true;
		}
		if { targetSem:isAtomic() } then {
			if { sourceSem:isAtomic() } then {
				return targetSem:atomicScalar():equals(other: sourceSem:atomicScalar());
			}
			return isAssignableSem(targetSem: targetSem:atomicScalar(), sourceSem: sourceSem);
		}
		if { sourceSem:isAtomic() } then {
			if { targetSem:isUnion() } then {
				local [SemType] is tmemsA: targetSem:unionMembers();
				local Int is tia: 0;
				while { tia < tmemsA:length() } {
					if { isAssignableSem(targetSem: tmemsA:get(index: tia), sourceSem: sourceSem) } then { return true; }
					tia++;
				}
			}
			return false;
		}
		if { targetSem:isQueue() } then {
			if { sourceSem:isQueue() } then {
				return targetSem:queueElem():equals(other: sourceSem:queueElem());
			}
			return false;
		}
		if { sourceSem:isQueue() } then {
			if { targetSem:isUnion() } then {
				local [SemType] is tmemsQ: targetSem:unionMembers();
				local Int is tiq: 0;
				while { tiq < tmemsQ:length() } {
					if { isAssignableSem(targetSem: tmemsQ:get(index: tiq), sourceSem: sourceSem) } then { return true; }
					tiq++;
				}
			}
			return false;
		}
		if { targetSem:isReadOnly() } then {
			return isAssignableSem(targetSem: targetSem:unwrapReadOnly(), sourceSem: sourceSem:unwrapReadOnly());
		}
		if { sourceSem:isReadOnly() } then {
			local SemType is sInner: sourceSem:unwrapReadOnly();
			if { targetSem:isUnion() } then {
				local [SemType] is tmemsR: targetSem:unionMembers();
				local Int is tir: 0;
				while { tir < tmemsR:length() } {
					if { isAssignableSem(targetSem: tmemsR:get(index: tir), sourceSem: sourceSem) } then { return true; }
					tir++;
				}
				return false;
			}
			if { isInherentlyImmutableSem(st: sInner) } then {
				return isAssignableSem(targetSem: targetSem, sourceSem: sInner);
			}
			return false;
		}
		if { sourceSem:isUnion() } then {
			local [SemType] is smems: sourceSem:unionMembers();
			local Boolean is allOk: smems:length() > 0;
			local Int is si: 0;
			while { allOk && si < smems:length() } {
				if { !isAssignableSem(targetSem: targetSem, sourceSem: smems:get(index: si)) } then {
					allOk: false;
				}
				si++;
			}
			return allOk;
		}
		if { targetSem:isUnion() } then {
			local [SemType] is tmems: targetSem:unionMembers();
			local Int is ti: 0;
			while { ti < tmems:length() } {
				if { isAssignableSem(targetSem: tmems:get(index: ti), sourceSem: sourceSem) } then {
					return true;
				}
				ti++;
			}
			return false;
		}
		local String is tBase: targetSem:baseName();
		local String is sBase: sourceSem:baseName();
		if { tBase == 'Float' && sBase == Primitive:INT:value() } then {
			return true;
		}
		if { targetSem:isFunction() && sourceSem:isFunction() } then {
			if { targetSem:hasFunctionReturn() } then {
				if { !sourceSem:hasFunctionReturn() } then {
					return false;
				}
				local SemType is tRet: targetSem:functionReturn();
				local SemType is sRet: sourceSem:functionReturn();
				if { !isAssignableSem(targetSem: tRet, sourceSem: sRet) } then {
					return false;
				}
			}
			if { targetSem:hasFunctionParams() && sourceSem:hasFunctionParams() } then {
				local [SemType] is tParams: targetSem:functionParams();
				local [SemType] is sParams: sourceSem:functionParams();
				if { tParams:length() != sParams:length() } then {
					return false;
				}
				local Int is fpi: 0;
				while { fpi < tParams:length() } {
					# Contravariant parameter check: source accepting a wider type satisfies target.
					if { !isAssignableSem(targetSem: sParams:get(index: fpi), sourceSem: tParams:get(index: fpi)) } then {
						return false;
					}
					fpi++;
				}
			}
			return true;
		}
		if { tBase == sBase || isSubclassOf(subName: sBase, baseName: tBase) } then {
			local [SemType] is tArgs: targetSem:allArgs();
			local [SemType] is sArgs: sourceSem:allArgs();
			if { tArgs:length() > 0 && sArgs:length() == 0 } then {
				local ClassInfo is srcCls: tc:findClass(name: sBase);
				local Int is bti: 0;
				while { bti < srcCls:baseTypeNodes:length() } {
					local Type is bNode: srcCls:baseTypeNodes:get(index: bti);
					if { (bNode:name == tBase || isSubclassOf(subName: bNode:name, baseName: tBase)) && bNode:params:length() > 0 } then {
						local [SemType] is bArgs: [];
						times bNode:params:length() { (Int is bai)
							bArgs:push(item: tc:semTypeFromAst(t: bNode:params:get(index: bai)));
						}
						sArgs: bArgs;
					}
					bti++;
				}
			}
			if { tArgs:length() > 0 && sArgs:length() > 0 } then {
				local Boolean is argsOk: true;
				local Int is pIdx: 0;
				while { argsOk && pIdx < tArgs:length() && pIdx < sArgs:length() } {
					local SemType is tp: tArgs:get(index: pIdx);
					local SemType is sp: sArgs:get(index: pIdx);
					if { !isAssignableSem(targetSem: tp, sourceSem: sp) } then {
						argsOk: false;
					}
					pIdx: pIdx + 1;
				}
				return argsOk;
			}
			return true;
		}
		return false;
	}

	## Determines whether a source type is assignable to a target type.
	##
	## @param target: Target type name.
	## @param source: Source type name.
	## @return: true when compatible.
	Function of Boolean is isAssignable(String is target, String is source){
		if { target == source || target == Primitive:ANY:value() || source == Primitive:ANY:value() || target == '' || source == '' } then {
			return true;
		}
		return isAssignableSem(targetSem: tc:parseSemType(s: target), sourceSem: tc:parseSemType(s: source));
	}

	## the member-lookup root for a (possibly
	## qualified) receiver type. The qualified nested-class reference
	## ('Outer:Inner') resolves to the inner class itself; container and
	## grounded forms ('Array:String', 'Box of Int') resolve no qualified
	## class and keep the bare-root walk. The of-form arrives with its
	## arguments still attached — the callers' of-branch grounds them.
	##
	## @param className: The receiver type string.
	## @return: The class name to start the member walk from.
	Function of String is memberLookupRoot(String is className){
		local String is root: className:split(delimiter: ':'):get(index: 0);
		if { className:contains(needle: ':') } then {
			local ClassInfo is qCls: findClass(name: className);
			if { qCls:name != '' && (classLookupKey(cls: qCls) == className || qCls:qualifiedName() == className) } then {
				root: className;
			}
		}
		return root;
	}

	## Looks up a member of any kind by name on a class or its bases.
	##
	## @param className: Class whose members are searched.
	## @param methodName: Member name to locate.
	## @return: The member, or an empty-named one when absent.
	Function of Member is lookupAnyMember(String is className, String is methodName){
		if { className == '' || className == Primitive:ANY:value() } then {
			return Member(kind: MemberKind:FIELD);
		}
		local String is baseClassName: memberLookupRoot(className: className);
		local ClassInfo is cls: findClass(name: baseClassName);
		if { cls:name == '' } then {
			return Member(kind: MemberKind:FIELD);
		}
		local Member is res: (kind: MemberKind:FIELD);
		local Int is mi: 0;
		while { res:name == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { !m:hasModifier(kw: Keyword:HELD) && m:kind == MemberKind:METHOD && m:name == methodName } then {
				res: m;
			}
			mi++;
		}
		if { res:name != '' } then {
			return res;
		}
		local Member is inherited: (kind: MemberKind:FIELD);
		each cls:baseClasses { (String is baseName)
			if { inherited:name == '' } then {
				local ClassInfo is bCls: findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					inherited: lookupAnyMember(className: classLookupKey(cls: bCls), methodName: methodName);
				}
			}
		}
		return inherited;
	}

	## Looks up an enum variant member.
	##
	## @param enumName: Parent enum name.
	## @param variantName: Variant name.
	## @return: The variant member, or an empty-named one.
	Function of Member is lookupEnumVariant(String is enumName, String is variantName){
		local ClassInfo is cls: findClass(name: enumName);
		local Member is res: (kind: MemberKind:FIELD);
		local Int is mi: 0;
		while { res:name == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:name == variantName } then {
				res: m;
			}
			mi++;
		}
		return res;
	}

	## Looks up a field's static [SemType] on a receiver [SemType] and its ancestors.
	Function of SemType is lookupFieldSemType(SemType is recvSem, String is fieldName){
		if { recvSem:isEmpty() || recvSem:isAny() } then {
			return SemTypes:EMPTY;
		}
		local [SemType] is recvArgs: recvSem:allArgs();
		local String is baseClassName: recvSem:baseName();
		local ClassInfo is cls: findClass(name: baseClassName);
		if { cls:name == '' } then {
			return SemTypes:EMPTY;
		}
		local Member is foundM: (kind: MemberKind:FIELD);
		local Int is mi: 0;
		while { foundM:name == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { !m:hasModifier(kw: Keyword:HELD) && m:kind == MemberKind:FIELD && m:name == fieldName } then {
				foundM: m;
			}
			mi++;
		}
		if { foundM:name != '' } then {
			return tc:substituteSemType(rawSem: tc:semTypeFromAst(t: foundM:memberType), cls: cls, typeArgs: recvArgs);
		}
		local SemType is inherited: SemTypes:EMPTY;
		each cls:baseClasses { (String is baseName)
			if { inherited:isEmpty() } then {
				local ClassInfo is bCls: findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					inherited: lookupFieldSemType(recvSem: SemTypes:named(name: classLookupKey(cls: bCls)), fieldName: fieldName);
				}
			}
		}
		return inherited;
	}

	## Looks up a field's static type on a class and its ancestors.
	##
	## @param className: Starting class name.
	## @param fieldName: Field name.
	## @return: The field type name, or '' when absent.
	Function of String is lookupFieldType(String is className, String is fieldName){
		if { className == '' || className == Primitive:ANY:value() } then {
			return '';
		}
		return lookupFieldSemType(recvSem: tc:parseSemType(s: className), fieldName: fieldName):toKey();
	}

	## Looks up a method's return [SemType] on a class and its ancestors.
	##
	## @param recvSem: Receiver semantic type.
	## @param methodName: Method name.
	## @return: The return [SemType], or EMPTY when absent.
	Function of SemType is lookupMethodReturnSem(SemType is recvSem, String is methodName){
		if { recvSem:isEmpty() || recvSem:isAny() } then {
			return SemTypes:EMPTY;
		}
		local [SemType] is recvArgs: recvSem:allArgs();
		local String is baseClassName: if({ recvArgs:length() > 0 }, { recvSem:baseName() }, { memberLookupRoot(className: recvSem:toKey()) });
		if { methodName == ContractMethod:INIT:value() && tc:isRegisteredClassName(name: baseClassName) && !tc:isSimpleEnumName(name: baseClassName) } then {
			return recvSem;
		}
		local ClassInfo is cls: findClass(name: baseClassName);
		if { cls:name == '' } then {
			return SemTypes:EMPTY;
		}
		local Member is foundM: (kind: MemberKind:FIELD);
		local Int is mi: 0;
		while { foundM:name == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { !m:hasModifier(kw: Keyword:HELD) && m:kind == MemberKind:METHOD && m:name == methodName } then {
				foundM: m;
			}
			mi++;
		}
		if { foundM:name != '' } then {
			local SemType is subSem: tc:substituteSemType(rawSem: tc:semTypeFromAst(t: foundM:memberType), cls: cls, typeArgs: recvArgs);
			if { subSem:isFunction() } then {
				if { subSem:hasFunctionReturn() } then {
					return subSem:functionReturn();
				}
				return SemTypes:VOID;
			}
			return subSem;
		}
		local SemType is inherited: SemTypes:EMPTY;
		each cls:baseClasses { (String is baseName)
			if { inherited:isEmpty() } then {
				local ClassInfo is bCls: findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' } then {
					inherited: lookupMethodReturnSem(recvSem: SemTypes:named(name: classLookupKey(cls: bCls)), methodName: methodName);
				}
			}
		}
		return inherited;
	}

	## Looks up a method's return type on a class and its ancestors.
	##
	## @param className: Starting class name.
	## @param methodName: Method name.
	## @return: The return type name, or '' when absent.
	Function of String is lookupMethodReturnType(String is className, String is methodName){
		if { className == '' || className == Primitive:ANY:value() } then {
			return '';
		}
		return lookupMethodReturnSem(recvSem: tc:parseSemType(s: className), methodName: methodName):toKey();
	}
}
