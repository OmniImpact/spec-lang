#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: MatchChecker.

Class is MatchChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, Statement, Parameter, Member, MemberKind, ClassInfo, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', [TypeChecker, CheckerScopeState]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array]],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	## Type-checks a Conditional:match arm table: keys
	## resolve against the subject class's held members (an array key
	## matches several), `else` names the fallback, and the arm closures
	## unify into the match's type. Exhaustiveness keys on the Enum
	## root: an Enum-rooted subject requires full coverage of its held
	## fields or an else arm; a value-yielding match over any other
	## class requires else (the subject may match no key).
	##
	## @param subj: The `on:` subject expression.
	## @param arms: The literal arm table (a MAP expression).
	## @return: The unified yield type, or Void.
	Function of Boolean is isNonEmptyMatchDefault(Expression is expr){
		return match(on: expr, when: [
			Expression:AnonFn: local Function of Boolean(Type is returnType, [Parameter] is params, [Statement] is body){
				return body:length() > 0;
			},
			else: { true }
		]);
	}

	Function of SemType is checkMatchArmYield(Expression is val, SemType is expected){
		local CheckerScopeState is savedArm: tc:saveScopeState();
		local Boolean is armIsVoidBlock: match(on: val, when: [
			Expression:AnonFn: local Function of Boolean(Type is rt, [Parameter] is _ps, [Statement] is _bd){
				return rt:name == '' || rt:name == tc:names:voidName();
			},
			else: { false }
		]);
		if { !expected:isEmpty() && !expected:isVoid() } then {
			tc:inValueBranch: true;
			tc:currentYieldExpectedSem: expected;
		} else if { armIsVoidBlock } then {
			tc:inBranchClosure: true;
		}
		tc:inferExpressionType(expr: val);
		tc:restoreScopeState(state: savedArm);
		local SemType is valSem: val:getSemType();
		if { valSem:hasFunctionReturn() } then {
			local SemType is yieldSem: valSem:functionReturn();
			if { !yieldSem:isEmpty() && !yieldSem:isVoid() } then {
				return yieldSem;
			}
		}
		return SemTypes:EMPTY;
	}

	local Function of Boolean is checkUnionMatchArmKey(
		Expression is key,
		Expression is val,
		SemType is subjSem,
		[SemType] is members,
		Array of String is covered
	){
		local String is keyTypeName: match(on: key, when: [
			Expression:Ident: local Function of String(String is name){ return name; },
			Expression:Path: local Function of String([String] is segments){
				return Array(segments):join(separator: ':');
			},
			else: { '' }
		]);
		local SemType is matchedMem: SemTypes:EMPTY;
		local Int is foundIdx: -1;
		local Int is mi: 0;
		while { foundIdx < 0 && mi < members:length() } {
			local SemType is m: members:get(index: mi);
			if { m:baseName() == keyTypeName || m:toKey() == keyTypeName || m:leafName() == keyTypeName } then {
				foundIdx: mi;
				matchedMem: m;
			}
			mi++;
		}
		if { foundIdx < 0 } then {
			tc:addError(line: tc:currentLine, msg: "Type '{{keyTypeName}}' is not a member of union '{{subjSem:toDisplayString()}}'.");
			return true;
		}
		local String is covKey: matchedMem:toKey();
		if { covered:indexOf(search: covKey, default: -1) >= 0 } then {
			tc:addError(line: tc:currentLine, msg: "Duplicate match arm for union member '{{matchedMem:toDisplayString()}}'.");
			return true;
		}
		covered:add(item: covKey);
		local Boolean is bad: false;
		match val when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is _bd){
				if { params:length() > 1 } then {
					tc:addError(
						line: tc:currentLine,
						msg: "Union match arm for '{{matchedMem:toDisplayString()}}' expects at most 1 parameter, got {{params:length()}}."
					);
					bad: true;
				}
				if { params:length() == 1 } then {
					local Parameter is bp: params:get(index: 0);
					if { bp:paramType:name == '' || bp:paramType:name == Primitive:ANY:value() } then {
						bp:paramType: matchedMem:toAstType();
					} else {
						local SemType is bpSem: tc:semTypeFromAst(t: bp:paramType);
						if { !tc:isAssignableSem(targetSem: bpSem, sourceSem: matchedMem) } then {
							tc:addError(
								line: tc:currentLine,
								msg: "Union match arm parameter '{{bp:name}}' has type '{{bpSem:toDisplayString()}}', expected '{{matchedMem:toDisplayString()}}'."
							);
							bad: true;
						}
					}
				}
			},
			else: {}
		]
		return bad;
	}

	Function of SemType is checkUnionMatchArms(SemType is subjSem, Expression is arms, SemType is expected, Expression is defaultArm, Boolean is hasDefault){
		local [SemType] is members: subjSem:unionMembers();
		local Array of String is covered: Array();
		local Boolean is hasElse: false;
		local Boolean is anyValue: false;
		local Boolean is anyVoid: false;
		local SemType is resSem: SemTypes:EMPTY;
		local Boolean is bad: false;
		local Boolean is unionExhaustive: false;
		local [Expression] is armKeys: [];
		local [Expression] is armVals: [];
		match arms when [
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				armKeys: keys;
				armVals: values;
			},
			else: {}
		]
		local Int is ki: 0;
		repeat armKeys:length() {
			local Expression is key: armKeys:get(index: ki);
			local Expression is val: armVals:get(index: ki);
			ki: ki + 1;
			local Boolean is keyIsElse: match(on: key, when: [
				Expression:Ident: local Function of Boolean(String is name){ return name == 'else'; },
				else: { false }
			]);
			if { hasElse && !keyIsElse } then {
				tc:addError(line: tc:currentLine, msg: 'Match arms after else are unreachable; move else last.');
				bad: true;
			}
			if { keyIsElse } then {
				if { hasElse } then {
					tc:addError(line: tc:currentLine, msg: 'Duplicate else arm in the match table.');
				}
				hasElse: true;
			} else {
				if { checkUnionMatchArmKey(key: key, val: val, subjSem: subjSem, members: members, covered: covered) } then {
					bad: true;
				}
			}
			local Boolean is valIsAnon: match(on: val, when: [
				Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
				else: { false }
			]);
			if { !valIsAnon } then {
				tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'Type: { ... }\'.');
				bad: true;
			} else {
				local SemType is yieldSem: checkMatchArmYield(val: val, expected: expected);
				if { yieldSem:isEmpty() || yieldSem:isVoid() } then {
					anyVoid: true;
				} else {
					anyValue: true;
					if { resSem:isEmpty() } then {
						resSem: yieldSem;
					} else {
						if { !tc:isAssignableSem(targetSem: resSem, sourceSem: yieldSem) && !tc:isAssignableSem(targetSem: yieldSem, sourceSem: resSem) } then {
							tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resSem:toDisplayString()}}' and '{{yieldSem:toDisplayString()}}').");
							bad: true;
						}
					}
				}
			}
		}
		if { hasDefault } then {
			local SemType is defYieldSem: checkMatchArmYield(val: defaultArm, expected: expected);
			if { defYieldSem:isEmpty() || defYieldSem:isVoid() } then {
				anyVoid: true;
			} else {
				anyValue: true;
				if { resSem:isEmpty() } then {
					resSem: defYieldSem;
				} else {
					if { !tc:isAssignableSem(targetSem: resSem, sourceSem: defYieldSem) && !tc:isAssignableSem(targetSem: defYieldSem, sourceSem: resSem) } then {
						tc:addError(line: tc:currentLine, msg: "The match default arm yields '{{defYieldSem:toDisplayString()}}', incompatible with '{{resSem:toDisplayString()}}'.");
						bad: true;
					}
				}
			}
		}
		if { !hasElse && !hasDefault } then {
			local Array of String is missingParts: Array();
			times members:length() { (Int is mi)
				local SemType is m: members:get(index: mi);
				if { covered:indexOf(search: m:toKey(), default: -1) < 0 } then {
					missingParts:add(item: m:toDisplayString());
				}
			}
			if { missingParts:length() > 0 } then {
				local String is missing: missingParts:join(separator: ', ');
				tc:addError(line: tc:currentLine, msg: "Non-exhaustive match on union '{{subjSem:toDisplayString()}}': missing {{missing}}.");
				bad: true;
			} else {
				unionExhaustive: true;
			}
		}
		# Written unconditionally so a nested match inside an arm body can never
		# leave a stale verdict behind (mirrors checkRootedMatchExhaustive).
		tc:lastMatchExhaustive: unionExhaustive;
		if { bad } then { return SemTypes:ANY; }
		if { anyValue && !anyVoid && !resSem:isEmpty() } then { return resSem; }
		return SemTypes:VOID;
	}

	local Function of String is resolveSubjectKeyOwner(String is subjT, String is keyName){
		local String is owner: tc:findHeldOwnerClass(className: subjT, memberName: keyName);
		if { owner != '' } then { return owner; }
		if { tc:isSimpleEnumName(name: subjT) } then {
			local ClassInfo is enumCls: tc:findClass(name: subjT);
			local Int is mi: 0;
			while { mi < enumCls:members:length() } {
				local Member is m: enumCls:members:get(index: mi);
				local Boolean is initIsArr: m:hasInit && match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function of Boolean([Expression] is items){ return true; },
					else: { false }
				]);
				if { m:name == keyName && !initIsArr } then { return subjT; }
				mi++;
			}
			return '';
		}
		if { tc:bindings:isClassModelEnum(c: tc:findClass(name: subjT)) } then {
			local ClassInfo is cmCls: tc:findClass(name: subjT);
			local Int is mi: 0;
			while { mi < cmCls:members:length() } {
				local Member is m: cmCls:members:get(index: mi);
				if { m:kind == MemberKind:CLASS && m:nestedClass:name == keyName } then { return subjT; }
				mi++;
			}
		}
		return '';
	}

	local Function of Boolean is bindVariantArmParams(
		String is owner,
		String is keyName,
		SemType is subjSem,
		[Parameter] is params
	){
		if { params:length() == 0 } then { return false; }
		local Boolean is bad: false;
		local Member is pvMem: (kind: MemberKind:FIELD);
		local ClassInfo is subCls: tc:findClass(name: "{{owner}}:{{keyName}}");
		if { tc:isSimpleEnumName(name: owner) } then {
			local ClassInfo is pvCls: tc:findClass(name: owner);
			local Int is mi: 0;
			while { pvMem:name == '' && mi < pvCls:members:length() } {
				local Member is m: pvCls:members:get(index: mi);
				local Boolean is initIsArr: m:hasInit && match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function of Boolean([Expression] is items){ return true; },
					else: { false }
				]);
				if { m:name == keyName && !initIsArr } then { pvMem: m; }
				mi++;
			}
		} else {
			if { subCls:name != '' } then {
				local Int is mi: 0;
				while { pvMem:name == '' && mi < subCls:members:length() } {
					local Member is m: subCls:members:get(index: mi);
					if { m:kind == MemberKind:METHOD && m:name == 'init' } then { pvMem: m; }
					mi++;
				}
			}
		}
		if { params:length() > pvMem:params:length() } then {
			tc:addError(
				line: tc:currentLine,
				msg: "Match arm for '{{owner}}:{{keyName}}' binds {{params:length()}} parameter(s), but the variant declares {{pvMem:params:length()}}."
			);
			bad: true;
		}
		local [SemType] is groundedArgs: [];
		if { subCls:typeParams:length() > 0 } then {
			if { subjSem:baseName() == subCls:name || subjSem:baseName() == owner } then {
				groundedArgs: subjSem:allArgs();
			}
		}
		times params:length() { (Int is pbi)
			local Parameter is bp: params:get(index: pbi);
			if { pbi < pvMem:params:length() } then {
				local Parameter is vp: pvMem:params:get(index: pbi);
				if { bp:paramType:name == '' || bp:paramType:name == Primitive:ANY:value() } then {
					if { groundedArgs:length() > pbi } then {
						bp:paramType: groundedArgs:get(index: pbi):toAstType();
					} else {
						bp:paramType: vp:paramType;
					}
				} else {
					local SemType is bpSem: tc:semTypeFromAst(t: bp:paramType);
					local SemType is vpSem: tc:semTypeFromAst(t: vp:paramType);
					if { groundedArgs:length() > 0 } then {
						vpSem: tc:substituteSemType(rawSem: vpSem, cls: subCls, typeArgs: groundedArgs);
					}
					if { !tc:isAssignableSem(targetSem: bpSem, sourceSem: vpSem) } then {
						tc:addError(
							line: tc:currentLine,
							msg: "Match arm parameter '{{bp:name}}' for '{{owner}}:{{keyName}}' has type '{{bpSem:toDisplayString()}}', expected '{{vpSem:toDisplayString()}}'."
						);
						bad: true;
					}
				}
			}
		}
		return bad;
	}

	local Function of Boolean is checkSubjectMatchKey(
		Expression is one,
		Expression is val,
		String is subjT,
		SemType is subjSem,
		Array of String is covered
	){
		local Boolean is bad: false;
		local Boolean is handledStr: match(on: one, when: [
			Expression:StringLit: local Function of Boolean(String is value){
				if { subjT != Primitive:STRING:value() } then {
					tc:addError(line: tc:currentLine, msg: "String-literal match keys match String subjects; '{{subjT}}' is not one.");
					bad: true;
				} else {
					local String is target: "str:{{value}}";
					if { covered:indexOf(search: target, default: -1) >= 0 } then {
						tc:addError(line: tc:currentLine, msg: "Duplicate match key '{{value}}'.");
						bad: true;
					} else {
						covered:add(item: target);
					}
				}
				return true;
			},
			else: { false }
		]);
		if { handledStr } then { return bad; }
		local String is keyName: match(on: one, when: [
			Expression:Ident: local Function of String(String is name){ return name; },
			Expression:Path: local Function of String([String] is segments){
				return if({ segments:length() > 0 }, { segments:get(index: segments:length() - 1) }, { '' });
			},
			else: { '' }
		]);
		if { keyName == '' } then {
			tc:addError(line: tc:currentLine, msg: 'Match keys must be held-member references.');
			return true;
		}
		local String is owner: resolveSubjectKeyOwner(subjT: subjT, keyName: keyName);
		if { owner == '' } then {
			tc:addError(line: tc:currentLine, msg: "Match key '{{keyName}}' is not a held member of '{{subjT}}'.");
			return true;
		}
		local String is target: "{{owner}}:{{keyName}}";
		if { covered:indexOf(search: target, default: -1) >= 0 } then {
			tc:addError(line: tc:currentLine, msg: "Duplicate match key '{{keyName}}'.");
			return true;
		}
		covered:add(item: target);
		if { tc:isSimpleEnumName(name: owner) || tc:bindings:isClassModelEnum(c: tc:findClass(name: owner)) } then {
			match val when [
				Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is _bd){
					if { bindVariantArmParams(owner: owner, keyName: keyName, subjSem: subjSem, params: params) } then {
						bad: true;
					}
				},
				else: {}
			]
		} else {
			tc:checkMemberVisibility(ownerClass: owner, member: tc:findHeldMember(className: subjT, memberName: keyName), memberName: keyName);
		}
		return bad;
	}

	local Function is checkRootedMatchExhaustive(
		String is subjT,
		Array of String is covered,
		Boolean is hasElse,
		Boolean is hasExplicitDefault
	){
		local ClassInfo is subjCls: tc:findClass(name: subjT);
		local Boolean is todayEnum: tc:isSimpleEnumName(name: subjT);
		local Array of String is missingParts: Array();
		local Int is mi: 0;
		while { mi < subjCls:members:length() } {
			local Member is m: subjCls:members:get(index: mi);
			local Boolean is initIsArr: m:hasInit && match(on: m:initExpr, when: [
				Expression:ArrayLit: local Function of Boolean([Expression] is items){ return true; },
				else: { false }
			]);
			local Boolean is variantMember: if(
				{ todayEnum },
				{ !initIsArr },
				{ m:kind == MemberKind:CLASS || (m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD)) }
			);
			if { variantMember } then {
				local String is vName: if({ m:kind == MemberKind:CLASS }, { m:nestedClass:name }, { m:name });
				if { covered:indexOf(search: "{{subjT}}:{{vName}}", default: -1) < 0 } then {
					missingParts:add(item: "{{subjT}}:{{vName}}");
				}
			}
			mi++;
		}
		local String is missing: missingParts:join(separator: ', ');
		tc:lastMatchExhaustive: missing == '';
		if { missing != '' && !hasElse && !hasExplicitDefault } then {
			tc:addError(line: tc:currentLine, msg: "Non-exhaustive match: missing arm(s) {{missing}} of '{{subjT}}'; add arms or an else.");
		}
		if { missing == '' && (hasElse || hasExplicitDefault) } then {
			tc:addError(line: tc:currentLine, msg: "Redundant else arm in exhaustive match on '{{subjT}}'; all variants are already covered.");
		}
	}

	local Function of Boolean is validateMatchDefaultClosure(Expression is defaultArm){
		local Boolean is defIsAnon: false;
		local Boolean is bad: false;
		match defaultArm when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is _bd){
				if { params:length() > 0 } then {
					tc:addError(line: tc:currentLine, msg: 'Match default arm takes no parameters.');
					bad: true;
				}
				defIsAnon: true;
			}
		] default {}
		if { !defIsAnon } then {
			tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'key: { ... }\'.');
			return false;
		}
		return !bad;
	}

	local Function of Boolean is checkArmBodyClosure(Expression is val){
		local Boolean is valIsAnon: match(on: val, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
			else: { false }
		]);
		if { !valIsAnon } then {
			tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'key: { ... }\'.');
			return false;
		}
		return true;
	}

	Function of SemType is checkMatchArms(
		Expression is subj,
		Expression is arms,
		SemType is expected,
		Expression is defaultArm,
		Boolean is hasDefault,
		Boolean is hasExplicitDefault: false
	){
		local SemType is subjSem: tc:inferExpressionType(expr: subj);
		if { subjSem:isUnion() } then {
			return checkUnionMatchArms(subjSem: subjSem, arms: arms, expected: expected, defaultArm: defaultArm, hasDefault: hasDefault);
		}
		local String is subjT: subjSem:baseName();
		if { subjT == '' || subjT == Primitive:ANY:value() || !tc:isRegisteredClassName(name: subjT) } then {
			tc:addError(line: tc:currentLine, msg: "Conditional:match subjects must be class-typed values; '{{subjT}}' cannot be matched.");
			return SemTypes:ANY;
		}
		if { tc:isPrimitive(t: subjT) && subjT != Primitive:STRING:value() && subjT != 'Str' } then {
			tc:addError(line: tc:currentLine, msg: 'Match subjects are class instances; primitive-typed held constants are compared directly with == or spec_string_equals.');
			return SemTypes:ANY;
		}
		local Boolean is rooted: tc:isSubclassOf(subName: subjT, baseName: tc:names:enumHeader());
		local Array of String is covered: Array();
		local Boolean is hasElse: false;
		local Boolean is anyValue: false;
		local Boolean is anyVoid: false;
		local SemType is resSem: SemTypes:EMPTY;
		local Boolean is bad: false;
		local [Expression] is armKeys: [];
		local [Expression] is armVals: [];
		match arms when [
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				armKeys: keys;
				armVals: values;
			},
			else: {}
		]
		local Map of Int is preMatchMoved: tc:cloneMovedVars();
		local Map of Int is mergedMatchMoved: tc:cloneMovedVars();
		local Int is ki: 0;
		repeat armKeys:length() {
			local Expression is key: armKeys:get(index: ki);
			local Expression is val: armVals:get(index: ki);
			ki: ki + 1;
			local Boolean is keyIsElse: match(on: key, when: [
				Expression:Ident: local Function of Boolean(String is name){ return name == 'else'; },
				else: { false }
			]);
			if { hasElse && !keyIsElse } then {
				tc:addError(line: tc:currentLine, msg: 'Match arms after else are unreachable; move else last.');
				bad: true;
			}
			if { keyIsElse } then {
				if { hasElse } then { tc:addError(line: tc:currentLine, msg: 'Duplicate else arm in the match table.'); }
				hasElse: true;
			} else {
				local [Expression] is keyTargets: match(on: key, when: [
					Expression:ArrayLit: local Function of [Expression]([Expression] is items){ return items; },
					else: { [key] }
				]);
				local Int is kti: 0;
				while { kti < keyTargets:length() } {
					if { checkSubjectMatchKey(one: keyTargets:get(index: kti), val: val, subjT: subjT, subjSem: subjSem, covered: covered) } then { bad: true; }
					kti++;
				}
			}
			if { !checkArmBodyClosure(val: val) } then {
				bad: true;
			} else {
				tc:movedVars: tc:cloneMovedVarsMap(src: preMatchMoved);
				local SemType is yieldSem: checkMatchArmYield(val: val, expected: expected);
				tc:unionMovedVars(dst: mergedMatchMoved, src: tc:movedVars);
				if { yieldSem:isEmpty() || yieldSem:isVoid() } then {
					anyVoid: true;
				} else {
					anyValue: true;
					if { resSem:isEmpty() } then { resSem: yieldSem; } else {
						if { !tc:isAssignableSem(targetSem: resSem, sourceSem: yieldSem) && !tc:isAssignableSem(targetSem: yieldSem, sourceSem: resSem) } then {
							tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resSem:toDisplayString()}}' and '{{yieldSem:toDisplayString()}}').");
							bad: true;
						}
					}
				}
			}
		}
		if { hasDefault } then {
			if { hasElse } then {
				tc:addError(line: tc:currentLine, msg: 'Match has both an else arm and a non-empty default; use only one.');
				bad: true;
			} else {
				hasElse: true;
				if { !validateMatchDefaultClosure(defaultArm: defaultArm) } then { bad: true; } else {
					tc:movedVars: tc:cloneMovedVarsMap(src: preMatchMoved);
					local SemType is defYieldSem: checkMatchArmYield(val: defaultArm, expected: expected);
					tc:unionMovedVars(dst: mergedMatchMoved, src: tc:movedVars);
					if { !defYieldSem:isEmpty() } then {
						anyValue: true;
						if { resSem:isEmpty() } then { resSem: defYieldSem; } else {
							if { !tc:isAssignableSem(targetSem: resSem, sourceSem: defYieldSem) && !tc:isAssignableSem(targetSem: defYieldSem, sourceSem: resSem) } then {
								tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resSem:toDisplayString()}}' and '{{defYieldSem:toDisplayString()}}').");
								bad: true;
							}
						}
					} else { anyVoid: true; }
				}
			}
		}
		tc:movedVars: mergedMatchMoved;
		if { bad } then { return if { anyValue && !resSem:isEmpty() } then { resSem } else { SemTypes:VOID }; }
		if { anyValue && anyVoid } then { tc:addError(line: tc:currentLine, msg: 'The match arms mix value-yielding and void closures.'); }
		if { rooted } then { checkRootedMatchExhaustive(subjT: subjT, covered: covered, hasElse: hasElse, hasExplicitDefault: hasExplicitDefault); }
		if { anyValue && !hasElse && !rooted } then { tc:addError(line: tc:currentLine, msg: 'A value-yielding match requires an else arm (the subject may match no key).'); }
		return if({ anyValue && !resSem:isEmpty() }, { resSem }, { SemTypes:VOID });
	}

	Function of SemType is checkPredicateArms(Expression is arms, SemType is expected, Expression is defaultArm, Boolean is hasDefault){
		local Boolean is hasElse: false;
		local Boolean is anyValue: false;
		local Boolean is anyVoid: false;
		local SemType is resSem: SemTypes:EMPTY;
		local Boolean is bad: false;
		local [Expression] is armKeys: [];
		local [Expression] is armVals: [];
		match arms when [
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				armKeys: keys;
				armVals: values;
			},
			else: {}
		]
		local Map of Int is prePredMoved: tc:cloneMovedVars();
		local Map of Int is mergedPredMoved: tc:cloneMovedVars();
		local Int is ki: 0;
		repeat armKeys:length() {
			local Expression is key: armKeys:get(index: ki);
			local Expression is val: armVals:get(index: ki);
			ki: ki + 1;
			local Boolean is keyIsElse: match(on: key, when: [
				Expression:Ident: local Function of Boolean(String is name){ return name == 'else'; },
				else: { false }
			]);
			if { hasElse && !keyIsElse } then {
				tc:addError(line: tc:currentLine, msg: 'Match arms after else are unreachable; move else last.');
				bad: true;
			}
			if { keyIsElse } then {
				if { hasElse } then {
					tc:addError(line: tc:currentLine, msg: 'Duplicate else arm in the match table.');
				}
				hasElse: true;
			} else {
				if { !validatePredicateKey(key: key) } then { bad: true; }
			}
			local Boolean is valIsAnon: match(on: val, when: [
				Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is params, [Statement] is _bd){
					if { params:length() > 0 } then {
						tc:addError(line: tc:currentLine, msg: 'Predicate match arms take no parameters (there is no subject to bind).');
						bad: true;
					}
					return true;
				},
				else: { false }
			]);
			if { !valIsAnon } then {
				tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'key: { ... }\'.');
				bad: true;
			} else {
				tc:movedVars: tc:cloneMovedVarsMap(src: prePredMoved);
				local SemType is yieldSem: checkMatchArmYield(val: val, expected: expected);
				tc:unionMovedVars(dst: mergedPredMoved, src: tc:movedVars);
				if { yieldSem:isEmpty() || yieldSem:isVoid() } then {
					anyVoid: true;
				} else {
					anyValue: true;
					if { resSem:isEmpty() } then {
						resSem: yieldSem;
					} else {
						if { !tc:isAssignableSem(targetSem: resSem, sourceSem: yieldSem) && !tc:isAssignableSem(targetSem: yieldSem, sourceSem: resSem) } then {
							tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resSem:toDisplayString()}}' and '{{yieldSem:toDisplayString()}}').");
							bad: true;
						}
					}
				}
			}
		}
		if { hasDefault } then {
			if { hasElse } then {
				tc:addError(line: tc:currentLine, msg: 'Match has both an else arm and a non-empty default; use only one.');
				bad: true;
			} else {
				hasElse: true;
				if { !validateMatchDefaultClosure(defaultArm: defaultArm) } then {
					bad: true;
				} else {
					tc:movedVars: tc:cloneMovedVarsMap(src: prePredMoved);
					local SemType is defYieldSem: checkMatchArmYield(val: defaultArm, expected: expected);
					tc:unionMovedVars(dst: mergedPredMoved, src: tc:movedVars);
					if { !defYieldSem:isEmpty() } then {
						anyValue: true;
						if { resSem:isEmpty() } then {
							resSem: defYieldSem;
						} else {
							if { !tc:isAssignableSem(targetSem: resSem, sourceSem: defYieldSem) && !tc:isAssignableSem(targetSem: defYieldSem, sourceSem: resSem) } then {
								tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resSem:toDisplayString()}}' and '{{defYieldSem:toDisplayString()}}').");
								bad: true;
							}
						}
					} else {
						anyVoid: true;
					}
				}
			}
		}
		tc:movedVars: mergedPredMoved;
		if { bad } then { return if { anyValue && !resSem:isEmpty() } then { resSem } else { SemTypes:VOID }; }
		if { anyValue && anyVoid } then {
			tc:addError(line: tc:currentLine, msg: 'The match arms mix value-yielding and void closures.');
		}
		if { anyValue && !hasElse } then {
			tc:addError(line: tc:currentLine, msg: 'A value-yielding predicate match requires an else arm (no key may hold).');
		}
		return if({ anyValue && !resSem:isEmpty() }, { resSem }, { SemTypes:VOID });
	}

	local Function of Boolean is validatePredicateKey(Expression is key){
		local Boolean is keyOk: false;
		local Boolean is bad: false;
		match key when [
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is _bd){
				if { params:length() > 0 } then {
					tc:addError(line: tc:currentLine, msg: 'Predicate match keys take no parameters.');
					bad: true;
				}
				if { returnType:name == '' || returnType:name == tc:names:voidName() } then {
					returnType:name: Primitive:BOOLEAN:value();
				}
				keyOk: true;
			}
		] default {}
		if { !keyOk } then {
			tc:addError(line: tc:currentLine, msg: 'Predicate match keys must be closures: `{ condition }`.');
			return false;
		}
		tc:inferExpressionType(expr: key);
		return !bad;
	}
}
