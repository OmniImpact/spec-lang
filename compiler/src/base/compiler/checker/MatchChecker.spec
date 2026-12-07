#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: MatchChecker.

Class is MatchChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, Statement, Parameter, Member, MemberKind, ClassInfo, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', [TypeChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array]],
		['base', 'iterator'],
		['base', 'sys', as Reflection()],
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

	Function of String is checkMatchArmYield(Expression is val, String is expected){
		local Boolean is savedArmValue: tc:inValueBranch;
		local String is savedArmExpected: tc:currentYieldExpected;
		if({ expected != '' && !tc:isVoid(t: expected) }, {
			tc:inValueBranch: true;
			tc:currentYieldExpected: expected;
		});
		tc:inferExpressionType(expr: val);
		tc:inValueBranch: savedArmValue;
		tc:currentYieldExpected: savedArmExpected;
		local SemType is valSem: val:getSemType();
		if({ valSem:hasFunctionReturn() }, {
			local String is yieldT: valSem:functionReturn():toKey();
			if({ !tc:isVoid(t: yieldT) }, {
				return yieldT;
			});
		});
		return '';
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
		while({ foundIdx < 0 && mi < members:length() }, {
			local SemType is m: members:get(index: mi);
			if({ m:baseName() == keyTypeName || m:toKey() == keyTypeName || m:leafName() == keyTypeName }, {
				foundIdx: mi;
				matchedMem: m;
			});
			mi++;
		});
		if({ foundIdx < 0 }, {
			tc:addError(line: tc:currentLine, msg: "Type '{{keyTypeName}}' is not a member of union '{{subjSem:toDisplayString()}}'.");
			return true;
		});
		local String is covKey: matchedMem:toKey();
		if({ covered:indexOf(search: covKey, default: -1) >= 0 }, {
			tc:addError(line: tc:currentLine, msg: "Duplicate match arm for union member '{{matchedMem:toDisplayString()}}'.");
			return true;
		});
		covered:add(item: covKey);
		local Boolean is bad: false;
		match(on: val, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is _bd){
				if({ params:length() > 1 }, {
					tc:addError(
						line: tc:currentLine,
						msg: "Union match arm for '{{matchedMem:toDisplayString()}}' expects at most 1 parameter, got {{params:length()}}."
					);
					bad: true;
				});
				if({ params:length() == 1 }, {
					local Parameter is bp: params:get(index: 0);
					if({ bp:paramType:name == '' || bp:paramType:name == Primitive:ANY:value() }, {
						bp:paramType: matchedMem:toAstType();
					}, {
						local SemType is bpSem: tc:semTypeFromAst(t: bp:paramType);
						if({ !tc:isAssignableSem(targetSem: bpSem, sourceSem: matchedMem) }, {
							tc:addError(
								line: tc:currentLine,
								msg: "Union match arm parameter '{{bp:name}}' has type '{{bpSem:toDisplayString()}}', expected '{{matchedMem:toDisplayString()}}'."
							);
							bad: true;
						});
					});
				});
			},
			else: {}
		]);
		return bad;
	}

	Function of String is checkUnionMatchArms(SemType is subjSem, Expression is arms, String is expected, Expression is defaultArm, Boolean is hasDefault){
		local [SemType] is members: subjSem:unionMembers();
		local Array of String is covered: Array();
		local Boolean is hasElse: false;
		local Boolean is anyValue: false;
		local Boolean is anyVoid: false;
		local String is resT: '';
		local Boolean is bad: false;
		local [Expression] is armKeys: [];
		local [Expression] is armVals: [];
		match(on: arms, when: [
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				armKeys: keys;
				armVals: values;
			},
			else: {}
		]);
		local Int is ki: 0;
		repeat(count: armKeys:length(), worker: {
			local Expression is key: armKeys:get(index: ki);
			local Expression is val: armVals:get(index: ki);
			ki: ki + 1;
			local Boolean is keyIsElse: match(on: key, when: [
				Expression:Ident: local Function of Boolean(String is name){ return name == 'else'; },
				else: { false }
			]);
			if({ hasElse && !keyIsElse }, {
				tc:addError(line: tc:currentLine, msg: 'Match arms after else are unreachable; move else last.');
				bad: true;
			});
			if({ keyIsElse }, {
				if({ hasElse }, {
					tc:addError(line: tc:currentLine, msg: 'Duplicate else arm in the match table.');
				});
				hasElse: true;
			}, {
				if({ checkUnionMatchArmKey(key: key, val: val, subjSem: subjSem, members: members, covered: covered) }, {
					bad: true;
				});
			});
			local Boolean is valIsAnon: match(on: val, when: [
				Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
				else: { false }
			]);
			if({ !valIsAnon }, {
				tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'Type: { ... }\'.');
				bad: true;
			}, {
				local String is yieldT: checkMatchArmYield(val: val, expected: expected);
				if({ yieldT == '' || tc:isVoid(t: yieldT) }, {
					anyVoid: true;
				}, {
					anyValue: true;
					if({ resT == '' }, {
						resT: yieldT;
					}, {
						if({ !tc:isAssignable(target: resT, source: yieldT) && !tc:isAssignable(target: yieldT, source: resT) }, {
							tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resT}}' and '{{yieldT}}').");
							bad: true;
						});
					});
				});
			});
		});
		if({ hasDefault }, {
			local String is defYieldT: checkMatchArmYield(val: defaultArm, expected: expected);
			if({ defYieldT == '' || tc:isVoid(t: defYieldT) }, {
				anyVoid: true;
			}, {
				anyValue: true;
				if({ resT == '' }, {
					resT: defYieldT;
				}, {
					if({ !tc:isAssignable(target: resT, source: defYieldT) && !tc:isAssignable(target: defYieldT, source: resT) }, {
						tc:addError(line: tc:currentLine, msg: "The match default arm yields '{{defYieldT}}', incompatible with '{{resT}}'.");
						bad: true;
					});
				});
			});
		});
		if({ !hasElse && !hasDefault }, {
			local Array of String is missingParts: Array();
			times(count: members:length(), worker: local Function(Int is mi){
				local SemType is m: members:get(index: mi);
				if({ covered:indexOf(search: m:toKey(), default: -1) < 0 }, {
					missingParts:add(item: m:toDisplayString());
				});
			});
			if({ missingParts:length() > 0 }, {
				local String is missing: missingParts:join(separator: ', ');
				tc:addError(line: tc:currentLine, msg: "Non-exhaustive match on union '{{subjSem:toDisplayString()}}': missing {{missing}}.");
				bad: true;
			});
		});
		if({ bad }, { return 'Any'; });
		if({ anyValue && !anyVoid && resT != '' }, { return resT; });
		return Primitive:VOID:value();
	}

	local Function of String is resolveSubjectKeyOwner(String is subjT, String is keyName){
		local String is owner: tc:findHeldOwnerClass(className: subjT, memberName: keyName);
		if({ owner != '' }, { return owner; });
		if({ tc:allEnumNames:has(key: subjT) }, {
			local ClassInfo is enumCls: tc:findClass(name: subjT);
			local Int is mi: 0;
			while({ mi < enumCls:members:length() }, {
				local Member is m: enumCls:members:get(index: mi);
				local Boolean is initIsArr: m:hasInit && match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function of Boolean([Expression] is items){ return true; },
					else: { false }
				]);
				if({ m:name == keyName && !initIsArr }, { return subjT; });
				mi++;
			});
			return '';
		});
		if({ tc:bindings:isClassModelEnum(c: tc:findClass(name: subjT)) }, {
			local ClassInfo is cmCls: tc:findClass(name: subjT);
			local Int is mi: 0;
			while({ mi < cmCls:members:length() }, {
				local Member is m: cmCls:members:get(index: mi);
				if({ m:kind == MemberKind:CLASS && m:nestedClass:name == keyName }, { return subjT; });
				mi++;
			});
		});
		return '';
	}

	local Function of Boolean is bindVariantArmParams(
		String is owner,
		String is keyName,
		String is subjFull,
		[Parameter] is params
	){
		if({ params:length() == 0 }, { return false; });
		local Boolean is bad: false;
		local Member is pvMem: Member(kind: MemberKind:FIELD);
		local ClassInfo is subCls: tc:findClass(name: "{{owner}}:{{keyName}}");
		if({ tc:allEnumNames:has(key: owner) }, {
			local ClassInfo is pvCls: tc:findClass(name: owner);
			while([Int is mi: 0], { pvMem:name == '' && mi < pvCls:members:length() }, {
				local Member is m: pvCls:members:get(index: mi);
				local Boolean is initIsArr: m:hasInit && match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function of Boolean([Expression] is items){ return true; },
					else: { false }
				]);
				if({ m:name == keyName && !initIsArr }, { pvMem: m; });
				mi++;
			});
		}, {
			if({ subCls:name != '' }, {
				while([Int is mi: 0], { pvMem:name == '' && mi < subCls:members:length() }, {
					local Member is m: subCls:members:get(index: mi);
					if({ m:kind == MemberKind:METHOD && m:name == 'init' }, { pvMem: m; });
					mi++;
				});
			});
		});
		if({ params:length() > pvMem:params:length() }, {
			tc:addError(
				line: tc:currentLine,
				msg: "Match arm for '{{owner}}:{{keyName}}' binds {{params:length()}} parameter(s), but the variant declares {{pvMem:params:length()}}."
			);
			bad: true;
		});
		local Array of String is groundedArgs: Array();
		if({ subCls:typeParams:length() > 0 }, {
			local SemType is subjSem: tc:parseSemType(s: subjFull);
			if({ subjSem:baseName() == subCls:name || subjSem:baseName() == owner }, {
				local [SemType] is subjArgs: subjSem:allArgs();
				times(count: subjArgs:length(), worker: local Function(Int is pai){
					groundedArgs:add(item: subjArgs:get(index: pai):toKey());
				});
			});
		});
		times(count: params:length(), worker: local Function(Int is pbi){
			local Parameter is bp: params:get(index: pbi);
			if({ pbi < pvMem:params:length() }, {
				local Parameter is vp: pvMem:params:get(index: pbi);
				if({ bp:paramType:name == '' || bp:paramType:name == Primitive:ANY:value() }, {
					if({ groundedArgs:length() > pbi }, {
						bp:paramType: tc:parseSemType(s: groundedArgs:get(index: pbi)):toAstType();
					}, {
						bp:paramType: vp:paramType;
					});
				}, {
					local String is bpT: tc:formatVarTypeString(t: bp:paramType);
					local String is vpT: tc:formatVarTypeString(t: vp:paramType);
					if({ groundedArgs:length() > 0 }, {
						vpT: tc:substituteTypeParam(rawType: vpT, cls: subCls, typeArgs: groundedArgs);
					});
					if({ !tc:isAssignable(target: bpT, source: vpT) }, {
						tc:addError(
							line: tc:currentLine,
							msg: "Match arm parameter '{{bp:name}}' for '{{owner}}:{{keyName}}' has type '{{bpT}}', expected '{{vpT}}'."
						);
						bad: true;
					});
				});
			});
		});
		return bad;
	}

	local Function of Boolean is checkSubjectMatchKey(
		Expression is one,
		Expression is val,
		String is subjT,
		String is subjFull,
		Array of String is covered
	){
		local Boolean is bad: false;
		local Boolean is handledStr: match(on: one, when: [
			Expression:StringLit: local Function of Boolean(String is value){
				if({ subjT != Primitive:STRING:value() }, {
					tc:addError(line: tc:currentLine, msg: "String-literal match keys match String subjects; '{{subjT}}' is not one.");
					bad: true;
				}, {
					local String is target: "str:{{value}}";
					if({ covered:indexOf(search: target, default: -1) >= 0 }, {
						tc:addError(line: tc:currentLine, msg: "Duplicate match key '{{value}}'.");
						bad: true;
					}, {
						covered:add(item: target);
					});
				});
				return true;
			},
			else: { false }
		]);
		if({ handledStr }, { return bad; });
		local String is keyName: match(on: one, when: [
			Expression:Ident: local Function of String(String is name){ return name; },
			Expression:Path: local Function of String([String] is segments){
				return if({ segments:length() > 0 }, { segments:get(index: segments:length() - 1) }, { '' });
			},
			else: { '' }
		]);
		if({ keyName == '' }, {
			tc:addError(line: tc:currentLine, msg: 'Match keys must be held-member references.');
			return true;
		});
		local String is owner: resolveSubjectKeyOwner(subjT: subjT, keyName: keyName);
		if({ owner == '' }, {
			tc:addError(line: tc:currentLine, msg: "Match key '{{keyName}}' is not a held member of '{{subjT}}'.");
			return true;
		});
		local String is target: "{{owner}}:{{keyName}}";
		if({ covered:indexOf(search: target, default: -1) >= 0 }, {
			tc:addError(line: tc:currentLine, msg: "Duplicate match key '{{keyName}}'.");
			return true;
		});
		covered:add(item: target);
		if({ tc:allEnumNames:has(key: owner) || tc:bindings:isClassModelEnum(c: tc:findClass(name: owner)) }, {
			match(on: val, when: [
				Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is _bd){
					if({ bindVariantArmParams(owner: owner, keyName: keyName, subjFull: subjFull, params: params) }, {
						bad: true;
					});
				},
				else: {}
			]);
		}, {
			tc:checkMemberVisibility(ownerClass: owner, member: tc:findHeldMember(className: subjT, memberName: keyName), memberName: keyName);
		});
		return bad;
	}

	local Function is checkRootedMatchExhaustive(
		String is subjT,
		Array of String is covered,
		Boolean is hasElse,
		Boolean is hasExplicitDefault
	){
		local ClassInfo is subjCls: tc:findClass(name: subjT);
		local Boolean is todayEnum: tc:allEnumNames:has(key: subjT);
		local Array of String is missingParts: Array();
		while([Int is mi: 0], { mi < subjCls:members:length() }, {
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
			if({ variantMember }, {
				local String is vName: if({ m:kind == MemberKind:CLASS }, { m:nestedClass:name }, { m:name });
				if({ covered:indexOf(search: "{{subjT}}:{{vName}}", default: -1) < 0 }, {
					missingParts:add(item: "{{subjT}}:{{vName}}");
				});
			});
			mi++;
		});
		local String is missing: missingParts:join(separator: ', ');
		if({ missing != '' && !hasElse && !hasExplicitDefault }, {
			tc:addError(line: tc:currentLine, msg: "Non-exhaustive match: missing arm(s) {{missing}} of '{{subjT}}'; add arms or an else.");
		});
		if({ missing == '' && (hasElse || hasExplicitDefault) }, {
			tc:addError(line: tc:currentLine, msg: "Redundant else arm in exhaustive match on '{{subjT}}'; all variants are already covered.");
		});
	}

	local Function of Boolean is validateMatchDefaultClosure(Expression is defaultArm){
		local Boolean is defIsAnon: false;
		local Boolean is bad: false;
		match(on: defaultArm, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is _bd){
				if({ params:length() > 0 }, {
					tc:addError(line: tc:currentLine, msg: 'Match default arm takes no parameters.');
					bad: true;
				});
				defIsAnon: true;
			}
		], default: {});
		if({ !defIsAnon }, {
			tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'key: { ... }\'.');
			return false;
		});
		return !bad;
	}

	local Function of Boolean is checkArmBodyClosure(Expression is val){
		local Boolean is valIsAnon: match(on: val, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
			else: { false }
		]);
		if({ !valIsAnon }, {
			tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'key: { ... }\'.');
			return false;
		});
		return true;
	}

	Function of String is checkMatchArms(
		Expression is subj,
		Expression is arms,
		String is expected,
		Expression is defaultArm,
		Boolean is hasDefault,
		Boolean is hasExplicitDefault: false
	){
		local SemType is subjSem: tc:inferExpressionType(expr: subj);
		if({ subjSem:isUnion() }, {
			return checkUnionMatchArms(subjSem: subjSem, arms: arms, expected: expected, defaultArm: defaultArm, hasDefault: hasDefault);
		});
		local String is subjFull: subjSem:toKey();
		local String is subjT: subjSem:baseName();
		if({ subjT == '' || subjT == Primitive:ANY:value() || !tc:registeredClasses:has(key: subjT) }, {
			tc:addError(line: tc:currentLine, msg: "Conditional:match subjects must be class-typed values; '{{subjT}}' cannot be matched.");
			return 'Any';
		});
		if({ tc:isPrimitive(t: subjT) && subjT != Primitive:STRING:value() && subjT != 'Str' }, {
			tc:addError(line: tc:currentLine, msg: 'Match subjects are class instances; primitive-typed held constants are compared directly with == or spec_string_equals.');
			return 'Any';
		});
		local Boolean is rooted: tc:isSubclassOf(subName: subjT, baseName: tc:names:enumHeader());
		local Array of String is covered: Array();
		local Boolean is hasElse: false;
		local Boolean is anyValue: false;
		local Boolean is anyVoid: false;
		local String is resT: '';
		local Boolean is bad: false;
		local [Expression] is armKeys: [];
		local [Expression] is armVals: [];
		match(on: arms, when: [
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				armKeys: keys;
				armVals: values;
			},
			else: {}
		]);
		local Int is ki: 0;
		repeat(count: armKeys:length(), worker: {
			local Expression is key: armKeys:get(index: ki);
			local Expression is val: armVals:get(index: ki);
			ki: ki + 1;
			local Boolean is keyIsElse: match(on: key, when: [
				Expression:Ident: local Function of Boolean(String is name){ return name == 'else'; },
				else: { false }
			]);
			if({ hasElse && !keyIsElse }, {
				tc:addError(line: tc:currentLine, msg: 'Match arms after else are unreachable; move else last.');
				bad: true;
			});
			if({ keyIsElse }, {
				if({ hasElse }, { tc:addError(line: tc:currentLine, msg: 'Duplicate else arm in the match table.'); });
				hasElse: true;
			}, {
				local [Expression] is keyTargets: match(on: key, when: [
					Expression:ArrayLit: local Function of [Expression]([Expression] is items){ return items; },
					else: { [key] }
				]);
				while([Int is kti: 0], { kti < keyTargets:length() }, {
					if({ checkSubjectMatchKey(one: keyTargets:get(index: kti), val: val, subjT: subjT, subjFull: subjFull, covered: covered) }, { bad: true; });
					kti++;
				});
			});
			if({ !checkArmBodyClosure(val: val) }, {
				bad: true;
			}, {
				local String is yieldT: checkMatchArmYield(val: val, expected: expected);
				if({ yieldT == '' || tc:isVoid(t: yieldT) }, {
					anyVoid: true;
				}, {
					anyValue: true;
					if({ resT == '' }, { resT: yieldT; }, {
						if({ !tc:isAssignable(target: resT, source: yieldT) && !tc:isAssignable(target: yieldT, source: resT) }, {
							tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resT}}' and '{{yieldT}}').");
							bad: true;
						});
					});
				});
			});
		});
		if({ hasDefault }, {
			if({ hasElse }, {
				tc:addError(line: tc:currentLine, msg: 'Match has both an else arm and a non-empty default; use only one.');
				bad: true;
			}, {
				hasElse: true;
				if({ !validateMatchDefaultClosure(defaultArm: defaultArm) }, { bad: true; }, {
					local String is defYieldT: checkMatchArmYield(val: defaultArm, expected: expected);
					if({ defYieldT != '' }, {
						anyValue: true;
						if({ resT == '' }, { resT: defYieldT; }, {
							if({ !tc:isAssignable(target: resT, source: defYieldT) && !tc:isAssignable(target: defYieldT, source: resT) }, {
								tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resT}}' and '{{defYieldT}}').");
								bad: true;
							});
						});
					}, { anyVoid: true; });
				});
			});
		});
		if({ bad }, { return if({ anyValue && resT != '' }, { resT }, { 'Void' }); });
		if({ anyValue && anyVoid }, { tc:addError(line: tc:currentLine, msg: 'The match arms mix value-yielding and void closures.'); });
		if({ rooted }, { checkRootedMatchExhaustive(subjT: subjT, covered: covered, hasElse: hasElse, hasExplicitDefault: hasExplicitDefault); });
		if({ anyValue && !hasElse && !rooted }, { tc:addError(line: tc:currentLine, msg: 'A value-yielding match requires an else arm (the subject may match no key).'); });
		return if({ anyValue && resT != '' }, { resT }, { 'Void' });
	}

	Function of String is checkPredicateArms(Expression is arms, String is expected, Expression is defaultArm, Boolean is hasDefault){
		local Boolean is hasElse: false;
		local Boolean is anyValue: false;
		local Boolean is anyVoid: false;
		local String is resT: '';
		local Boolean is bad: false;
		local [Expression] is armKeys: [];
		local [Expression] is armVals: [];
		match(on: arms, when: [
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				armKeys: keys;
				armVals: values;
			},
			else: {}
		]);
		local Int is ki: 0;
		repeat(count: armKeys:length(), worker: {
			local Expression is key: armKeys:get(index: ki);
			local Expression is val: armVals:get(index: ki);
			ki: ki + 1;
			local Boolean is keyIsElse: match(on: key, when: [
				Expression:Ident: local Function of Boolean(String is name){ return name == 'else'; },
				else: { false }
			]);
			if({ hasElse && !keyIsElse }, {
				tc:addError(line: tc:currentLine, msg: 'Match arms after else are unreachable; move else last.');
				bad: true;
			});
			if({ keyIsElse }, {
				if({ hasElse }, {
					tc:addError(line: tc:currentLine, msg: 'Duplicate else arm in the match table.');
				});
				hasElse: true;
			}, {
				if({ !validatePredicateKey(key: key) }, { bad: true; });
			});
			local Boolean is valIsAnon: match(on: val, when: [
				Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is params, [Statement] is _bd){
					if({ params:length() > 0 }, {
						tc:addError(line: tc:currentLine, msg: 'Predicate match arms take no parameters (there is no subject to bind).');
						bad: true;
					});
					return true;
				},
				else: { false }
			]);
			if({ !valIsAnon }, {
				tc:addError(line: tc:currentLine, msg: 'Match arm bodies must be closures: \'key: { ... }\'.');
				bad: true;
			}, {
				local String is yieldT: checkMatchArmYield(val: val, expected: expected);
				if({ yieldT == '' || tc:isVoid(t: yieldT) }, {
					anyVoid: true;
				}, {
					anyValue: true;
					if({ resT == '' }, {
						resT: yieldT;
					}, {
						if({ !tc:isAssignable(target: resT, source: yieldT) && !tc:isAssignable(target: yieldT, source: resT) }, {
							tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resT}}' and '{{yieldT}}').");
							bad: true;
						});
					});
				});
			});
		});
		if({ hasDefault }, {
			if({ hasElse }, {
				tc:addError(line: tc:currentLine, msg: 'Match has both an else arm and a non-empty default; use only one.');
				bad: true;
			}, {
				hasElse: true;
				if({ !validateMatchDefaultClosure(defaultArm: defaultArm) }, {
					bad: true;
				}, {
					local String is defYieldT: checkMatchArmYield(val: defaultArm, expected: expected);
					if({ defYieldT != '' }, {
						anyValue: true;
						if({ resT == '' }, {
							resT: defYieldT;
						}, {
							if({ !tc:isAssignable(target: resT, source: defYieldT) && !tc:isAssignable(target: defYieldT, source: resT) }, {
								tc:addError(line: tc:currentLine, msg: "The match arms yield incompatible types ('{{resT}}' and '{{defYieldT}}').");
								bad: true;
							});
						});
					}, {
						anyVoid: true;
					});
				});
			});
		});
		if({ bad }, { return if({ anyValue && resT != '' }, { resT }, { 'Void' }); });
		if({ anyValue && anyVoid }, {
			tc:addError(line: tc:currentLine, msg: 'The match arms mix value-yielding and void closures.');
		});
		if({ anyValue && !hasElse }, {
			tc:addError(line: tc:currentLine, msg: 'A value-yielding predicate match requires an else arm (no key may hold).');
		});
		return if({ anyValue && resT != '' }, { resT }, { 'Void' });
	}

	local Function of Boolean is validatePredicateKey(Expression is key){
		local Boolean is keyOk: false;
		local Boolean is bad: false;
		match(on: key, when: [
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is _bd){
				if({ params:length() > 0 }, {
					tc:addError(line: tc:currentLine, msg: 'Predicate match keys take no parameters.');
					bad: true;
				});
				if({ returnType:name == '' || returnType:name == tc:names:voidName() }, {
					returnType:name: Primitive:BOOLEAN:value();
				});
				keyOk: true;
			}
		], default: {});
		if({ !keyOk }, {
			tc:addError(line: tc:currentLine, msg: 'Predicate match keys must be closures: `{ condition }`.');
			return false;
		});
		tc:inferExpressionType(expr: key);
		return !bad;
	}
}
