#! Package base:tooling:lint:rules
#! Flags `using` imports (and `as ... is alias` bindings) that are never referenced in the class.

Class of LintRule is UnusedUsingRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [LintRule, SourceMasker]],
		['base', 'compiler', 'ast', [Type, Parameter]]
	];

	local Map of String is refs: Map();

	replace Function of String is id(){
		return 'unused-using';
	}

	replace Function of String is description(){
		return 'Flags unused class imports and unused `as ... is alias` bindings in `using`.';
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	local Function of String is extractUnusedName(String is msg){
		local Int is q1: msg:indexOf(search: "'", default: -1);
		if { q1 < 0 } then { return ''; }
		local String is rest: msg:substring(start: q1 + 1, end: msg:length());
		local Int is relQ2: rest:indexOf(search: "'", default: -1);
		if { relQ2 <= 0 } then { return ''; }
		return rest:substring(start: 0, end: relQ2);
	}

	local Function of Boolean is isIdentChar(String is ch){
		if { ch == '' } then { return false; }
		if { ch == '_' } then { return true; }
		if { ch >= 'a' && ch <= 'z' } then { return true; }
		if { ch >= 'A' && ch <= 'Z' } then { return true; }
		if { ch >= '0' && ch <= '9' } then { return true; }
		return false;
	}

	local Function of Int is findIdentIn(String is line, String is name, Int is startAt){
		local Int is pos: startAt;
		while { pos < line:length() } {
			local String is tail: line:substring(start: pos, end: line:length());
			local Int is relIdx: tail:indexOf(search: name, default: -1);
			if { relIdx < 0 } then { return -1; }
			local Int is idx: pos + relIdx;
			local String is prevCh: if({ idx > 0 }, { line:charAt(index: idx - 1, default: '') }, { '' });
			local Int is endPos: idx + name:length();
			local String is nextCh: if({ endPos < line:length() }, { line:charAt(index: endPos, default: '') }, { '' });
			if { !isIdentChar(ch: prevCh) && !isIdentChar(ch: nextCh) } then {
				return idx;
			}
			pos: idx + 1;
		}
		return -1;
	}

	local Function of Boolean is tryAddGroupedFix(String is sym, Int is targetLine, String is mline, String is rawLine, [LintFix] is fixes){
		local Int is firstOpen: mline:indexOf(search: '[', default: -1);
		if { firstOpen < 0 } then { return false; }
		local Int is relOpen: mline:substring(start: firstOpen + 1, end: mline:length()):indexOf(search: '[', default: -1);
		if { relOpen < 0 } then { return false; }
		local Int is innerOpen: firstOpen + 1 + relOpen;
		local Int is relClose: mline:substring(start: innerOpen + 1, end: mline:length()):indexOf(search: ']', default: -1);
		if { relClose < 0 } then { return false; }
		local Int is innerClose: innerOpen + 1 + relClose;

		local Int is symIdx: findIdentIn(line: mline, name: sym, startAt: innerOpen + 1);
		if { symIdx <= innerOpen || symIdx >= innerClose } then { return false; }

		local Int is afterIdx: symIdx + sym:length();
		local String is afterSlice: mline:substring(start: afterIdx, end: innerClose);
		local String is beforeSlice: mline:substring(start: innerOpen + 1, end: symIdx);
		local Int is commaAfter: afterSlice:indexOf(search: ',', default: -1);
		if { commaAfter >= 0 } then {
			local Int is delEnd: afterIdx + commaAfter + 1;
			while { delEnd < innerClose && rawLine:charAt(index: delEnd, default: '') == ' ' } {
				delEnd++;
			}
			fixes:push(item: LintFix(
				ruleId: id(),
				title: "Remove unused grouped import '{{sym}}'",
				safe: true,
				edits: [TextEdit(startLine: targetLine, startCol: symIdx, endLine: targetLine, endCol: delEnd, newText: '')]
			));
			return true;
		}
		local Int is lastCommaBefore: -1;
		local Int is bi: beforeSlice:length() - 1;
		while { bi >= 0 && lastCommaBefore < 0 } {
			if { beforeSlice:charAt(index: bi, default: '') == ',' } then {
				lastCommaBefore: bi;
			}
			bi--;
		}
		if { lastCommaBefore >= 0 } then {
			local Int is delStart: innerOpen + 1 + lastCommaBefore;
			fixes:push(item: LintFix(
				ruleId: id(),
				title: "Remove unused grouped import '{{sym}}'",
				safe: true,
				edits: [TextEdit(startLine: targetLine, startCol: delStart, endLine: targetLine, endCol: afterIdx, newText: '')]
			));
			return true;
		}
		return false;
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		local [String] is maskedLines: [];
		local SourceMasker is masker: ();
		times srcLines:length() { (Int is i)
			maskedLines:push(item: masker:maskLine(line: srcLines:get(index: i)));
		}

		local Map of String is deletedLines: Map();
		local Int is ii: 0;
		while { ii < issues:length() } {
			local LintIssue is iss: issues:get(index: ii);
			local String is sym: extractUnusedName(msg: iss:message);
			if { sym != '' && iss:line >= 1 && iss:line <= maskedLines:length() } then {
				# Find the actual line inside the `using: [ ... ];` block starting at iss:line
				local Int is targetLine: -1;
				local Int is scanLine: iss:line;
				while { scanLine <= maskedLines:length() && targetLine < 0 } {
					local String is scanM: maskedLines:get(index: scanLine - 1);
					if { findIdentIn(line: scanM, name: sym, startAt: 0) >= 0 } then {
						targetLine: scanLine;
					} else {
						if { scanLine > iss:line && scanM:contains(needle: '];') } then {
							scanLine: maskedLines:length();
						}
					}
					scanLine++;
				}
				if { targetLine >= 1 } then {
					local String is mline: maskedLines:get(index: targetLine - 1);
					local String is rawLine: srcLines:get(index: targetLine - 1);
					local Boolean is handledGrouped: tryAddGroupedFix(sym: sym, targetLine: targetLine, mline: mline, rawLine: rawLine, fixes: fixes);

					# Standalone import line: delete whole line (and trailing comma on previous line if last item)
					local String is lineKey: targetLine as String;
					if { !handledGrouped && !deletedLines:has(key: lineKey) && targetLine < srcLines:length() } then {
						addDeleteLineFix(lineKey: lineKey, targetLine: targetLine, rawLine: rawLine, sym: sym, srcLines: srcLines, deletedLines: deletedLines, fixes: fixes);
					}
				}
			}
			ii++;
		}
		return fixes;
	}

	local Function is addDeleteLineFix(
		String is lineKey,
		Int is targetLine,
		String is rawLine,
		String is sym,
		Array of String is srcLines,
		Map of String is deletedLines,
		[LintFix] is fixes
	){
		deletedLines:set(key: lineKey, value: '1');
		local [TextEdit] is edits: [
			TextEdit(startLine: targetLine, startCol: 0, endLine: targetLine + 1, endCol: 0, newText: '')
		];
		local String is trimmedRaw: rawLine:trim();
		if { !trimmedRaw:endsWith(suffix: ',') && targetLine >= 2 } then {
			local String is prevRaw: srcLines:get(index: targetLine - 2);
			local Int is prevLen: prevRaw:length();
			if { prevRaw:trim():endsWith(suffix: ',') } then {
				local Int is ci: prevLen - 1;
				while { ci >= 0 && prevRaw:charAt(index: ci, default: '') != ',' } {
					ci--;
				}
				if { ci >= 0 } then {
					edits:push(item: TextEdit(startLine: targetLine - 1, startCol: ci, endLine: targetLine - 1, endCol: ci + 1, newText: ''));
				}
			}
		}
		fixes:push(item: LintFix(
			ruleId: id(),
			title: "Remove unused import '{{sym}}'",
			safe: true,
			edits: edits
		));
	}

	local Function is markType(Type is t){
		if { t:name != '' } then {
			refs:set(key: t:name, value: '1');
		}
		each t:params { (Type is p)
			markType(t: p);
		}
		each t:fnParams { (Type is fp)
			markType(t: fp);
		}
	}

	local Function is markStmt(Statement is stmt){
		match stmt when [
			Statement:VarDecl: local Function([String] is _m, Type is t, String is _vn, Expression is initExpr, Boolean is hasInit){
				markType(t: t);
				if { hasInit } then { markExpr(expr: initExpr); }
			},
			Statement:Expr: local Function(Expression is e){
				markExpr(expr: e);
			},
			Statement:Assign: local Function(Expression is t, Expression is v){
				markExpr(expr: t);
				markExpr(expr: v);
			},
			Statement:Return: local Function(Expression is e, Boolean is hasE){
				if { hasE } then { markExpr(expr: e); }
			},
			Statement:Forward: local Function([NamedArg] is forwardArgs){
				times forwardArgs:length() { (Int is i)
					markExpr(expr: forwardArgs:get(index: i):value);
				}
			},
			Statement:ClassDecl: local Function(ClassInfo is nc){
				collectClassRefs(cls: nc);
			}
		]
	}

	local Function is markExpr(Expression is expr){
		match expr when [
			Expression:Ident: local Function(String is name){
				if { name != '' && name != ':' } then {
					refs:set(key: name, value: '1');
				}
			},
			Expression:Path: local Function([String] is segs){
				each segs { (String is s)
					if { s != '' && s != ':' } then {
						refs:set(key: s, value: '1');
					}
				}
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				refs:set(key: target, value: '1');
				markExpr(expr: inner);
				local Int is ai: 0;
				while { ai < args:length() } {
					markExpr(expr: args:get(index: ai));
					ai++;
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				markExpr(expr: target);
			},
			Expression:Index: local Function(Expression is target, Expression is idx){
				markExpr(expr: target);
				markExpr(expr: idx);
			},
			Expression:Call: local Function(CallData is cd){
				markExpr(expr: cd:target);
				if { cd:name != '' } then {
					refs:set(key: cd:name, value: '1');
				}
				local Int is ai: 0;
				while { ai < cd:args:length() } {
					markExpr(expr: cd:args:get(index: ai):value);
					ai++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				markExpr(expr: l);
				markExpr(expr: r);
			},
			Expression:Unary: local Function(String is _op, Expression is e){
				markExpr(expr: e);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					markExpr(expr: items:get(index: ii));
					ii++;
				}
			},
			Expression:MapLit: local Function([Expression] is ks, [Expression] is vs){
				local Int is ki: 0;
				while { ki < ks:length() } {
					markExpr(expr: ks:get(index: ki));
					ki++;
				}
				local Int is vi: 0;
				while { vi < vs:length() } {
					markExpr(expr: vs:get(index: vi));
					vi++;
				}
			},
			Expression:AnonFn: local Function(Type is rt, [Parameter] is params, [Statement] is body){
				markType(t: rt);
				local Int is pi: 0;
				while { pi < params:length() } {
					local Parameter is p: params:get(index: pi);
					markType(t: p:paramType);
					if { p:hasDefault } then { markExpr(expr: p:defaultExpr); }
					pi++;
				}
				local Int is si: 0;
				while { si < body:length() } {
					markStmt(stmt: body:get(index: si));
					si++;
				}
			},
			Expression:AnonClass: local Function(ClassInfo is anonCls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					markExpr(expr: inputArgs:get(index: ai):value);
				}
				times anonCls:baseTypeNodes:length() { (Int is bi)
					markType(t: anonCls:baseTypeNodes:get(index: bi));
				}
				times anonCls:members:length() { (Int is mi)
					local Member is am: anonCls:members:get(index: mi);
					markType(t: am:memberType);
					if { am:hasInit } then { markExpr(expr: am:initExpr); }
					times am:params:length() { (Int is pi)
						local Parameter is ap: am:params:get(index: pi);
						markType(t: ap:paramType);
						if { ap:hasDefault } then { markExpr(expr: ap:defaultExpr); }
					}
					times am:body:length() { (Int is si)
						markStmt(stmt: am:body:get(index: si));
					}
				}
			}
		] default {}
	}

	local Function is collectClassRefs(ClassInfo is cls){
		each cls:baseClasses { (String is bc)
			refs:set(key: bc, value: '1');
		}
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name != 'using' && m:name != 'namespace' } then {
				if { m:kind == MemberKind:FIELD } then {
					markType(t: m:memberType);
					if { m:hasInit } then { markExpr(expr: m:initExpr); }
				}
				if { m:kind == MemberKind:METHOD } then {
					markType(t: m:memberType);
					local Int is pi: 0;
					while { pi < m:params:length() } {
						local Parameter is p: m:params:get(index: pi);
						markType(t: p:paramType);
						if { p:hasDefault } then { markExpr(expr: p:defaultExpr); }
						pi++;
					}
					local Int is si: 0;
					while { si < m:body:length() } {
						markStmt(stmt: m:body:get(index: si));
						si++;
					}
				}
				if { m:kind == MemberKind:CLASS } then {
					collectClassRefs(cls: m:nestedClass);
				}
			}
			mi++;
		}
	}

	local Function is checkUsingSegment(Expression is seg, Int is fallbackLine, [LintIssue] is issues){
		local Int is issueLine: if({ seg:line > 0 }, { seg:line }, { fallbackLine });
		match seg when [
			Expression:Ident: local Function(String is name){
				if { name != '' && !refs:has(key: name) } then {
					issues:push(item: LintIssue(
						line: issueLine,
						isWarning: isWarning(),
						message: "Unused import '{{name}}' in 'using'."
					));
				}
			},
			Expression:UsingAs: local Function(String is className, [NamedArg] is _args){
				local String is alias: seg:usingAsAlias;
				if { alias != '' && !refs:has(key: alias) } then {
					issues:push(item: LintIssue(
						line: issueLine,
						isWarning: isWarning(),
						message: "Unused import alias '{{alias}}' for 'as {{className}}() is {{alias}}'."
					));
				}
			},
			Expression:ArrayLit: local Function([Expression] is grouped){
				local Int is gi: 0;
				while { gi < grouped:length() } {
					checkUsingSegment(seg: grouped:get(index: gi), fallbackLine: fallbackLine, issues: issues);
					gi++;
				}
			}
		] default {}
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		if { classDef:declKind == 'Object' } then { return; }
		refs: Map();
		collectClassRefs(cls: classDef);
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				local Int is usingLine: m:line;
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									local Int is si: 0;
									while { si < segs:length() } {
										checkUsingSegment(seg: segs:get(index: si), fallbackLine: usingLine, issues: issues);
										si++;
									}
								}
							] default {}
							ii++;
						}
					}
				] default {}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		}
	}
}
