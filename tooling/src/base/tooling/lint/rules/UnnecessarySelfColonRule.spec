#! Package base:tooling:lint:rules
#! Flags unnecessary leading `:` (`self:`) on fields and method calls when not shadowed by a local or parameter.

Class of LintRule is UnnecessarySelfColonRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [LintRule, SourceMasker]],
		['base', 'compiler', 'ast', Parameter]
	];

	local Map of String is localNames: Map();
	local Int is currentLine: 0;
	local Boolean is classHasAsScope: false;

	replace Function of String is id(){
		return 'unnecessary-self-colon';
	}

	replace Function of String is description(){
		return 'Flags leading `:` on self fields and calls when no local variable or parameter shadows the name.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	local Function of Boolean is isIdentChar(String is ch){
		if { ch == '' } then { return false; }
		if { ch == '_' } then { return true; }
		if { ch >= 'a' && ch <= 'z' } then { return true; }
		if { ch >= 'A' && ch <= 'Z' } then { return true; }
		if { ch >= '0' && ch <= '9' } then { return true; }
		return false;
	}

	local Function of String is extractFlaggedName(String is msg){
		local Int is q1: msg:indexOf(search: "on ':", default: -1);
		if { q1 < 0 } then { return ''; }
		local Int is start: q1 + 5;
		local Int is endIdx: start;
		while { endIdx < msg:length() && isIdentChar(ch: msg:charAt(index: endIdx, default: '')) } {
			endIdx++;
		}
		if { endIdx <= start } then { return ''; }
		return msg:substring(start: start, end: endIdx);
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		local [String] is maskedLines: [];
		local SourceMasker is masker: ();
		times srcLines:length() { (Int is i)
			maskedLines:push(item: masker:maskLine(line: srcLines:get(index: i)));
		}

		local Map of String is seen: Map();
		local Int is ii: 0;
		while { ii < issues:length() } {
			local LintIssue is iss: issues:get(index: ii);
			local String is sym: extractFlaggedName(msg: iss:message);
			if { sym != '' && iss:line >= 1 && iss:line <= maskedLines:length() } then {
				local String is needle: ':' . sym;
				local Int is scanLn: iss:line;
				local Int is maxScan: iss:line + 25;
				if { maxScan > maskedLines:length() } then { maxScan: maskedLines:length(); }
				local Boolean is foundOnFirst: false;
				local Boolean is stopScan: false;
				while { scanLn <= maxScan && !stopScan } {
					local String is mline: maskedLines:get(index: scanLn - 1);
					if { scanLineForSelfColon(mline: mline, needle: needle, scanLn: scanLn, issLine: iss:line, sym: sym, seen: seen, fixes: fixes) } then {
						foundOnFirst: true;
						stopScan: true;
					}
					if { foundOnFirst || mline:contains(needle: ';') } then {
						stopScan: true;
					}
					scanLn++;
				}
			}
			ii++;
		}
		return fixes;
	}

	local Function of Boolean is scanLineForSelfColon(
		String is mline,
		String is needle,
		Int is scanLn,
		Int is issLine,
		String is sym,
		Map of String is seen,
		[LintFix] is fixes
	){
		local Int is searchFrom: 0;
		local Boolean is found: false;
		while { searchFrom < mline:length() } {
			local String is tail: mline:substring(start: searchFrom, end: mline:length());
			local Int is relIdx: tail:indexOf(search: needle, default: -1);
			if { relIdx < 0 } then { return found; }
			local Int is idx: searchFrom + relIdx;
			tryRecordSelfColonFix(mline: mline, idx: idx, needleLen: needle:length(), scanLn: scanLn, _issLine: issLine, sym: sym, seen: seen, fixes: fixes);
			if { seen:has(key: "{{scanLn}}:{{idx}}") && scanLn == issLine } then {
				found: true;
			}
			searchFrom: idx + 1;
		}
		return found;
	}

	local Function is tryRecordSelfColonFix(
		String is mline,
		Int is idx,
		Int is needleLen,
		Int is scanLn,
		Int is _issLine,
		String is sym,
		Map of String is seen,
		[LintFix] is fixes
	){
		local String is prevCh: if({ idx > 0 }, { mline:charAt(index: idx - 1, default: '') }, { '' });
		local Int is afterPos: idx + needleLen;
		local String is nextCh: if({ afterPos < mline:length() }, { mline:charAt(index: afterPos, default: '') }, { '' });
		if { isIdentChar(ch: prevCh) || prevCh == ':' || isIdentChar(ch: nextCh) } then { return; }
		local String is key: "{{scanLn}}:{{idx}}";
		if { seen:has(key: key) } then { return; }
		seen:set(key: key, value: '1');
		fixes:push(item: LintFix(
			ruleId: id(),
			title: "Remove redundant ':' on ':{{sym}}'",
			safe: true,
			edits: [TextEdit(startLine: scanLn, startCol: idx, endLine: scanLn, endCol: idx + 1, newText: '')]
		));
	}

	local Function is collectStmtLocals(Statement is stmt){
		match stmt when [
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
				localNames:set(key: varName, value: '1');
				if { hasInit } then { collectExprLocals(expr: initExpr); }
			},
			Statement:Expr: local Function(Expression is e){
				collectExprLocals(expr: e);
			},
			Statement:Assign: local Function(Expression is t, Expression is v){
				collectExprLocals(expr: t);
				collectExprLocals(expr: v);
			},
			Statement:Return: local Function(Expression is e, Boolean is hasE){
				if { hasE } then { collectExprLocals(expr: e); }
			}
		] default {}
	}

	local Function is collectExprLocals(Expression is expr){
		match expr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is params, [Statement] is body){
				local Int is pi: 0;
				while { pi < params:length() } {
					localNames:set(key: params:get(index: pi):name, value: '1');
					pi++;
				}
				local Int is si: 0;
				while { si < body:length() } {
					collectStmtLocals(stmt: body:get(index: si));
					si++;
				}
			},
			Expression:Call: local Function(CallData is cd){
				collectExprLocals(expr: cd:target);
				local Int is ai: 0;
				while { ai < cd:args:length() } {
					collectExprLocals(expr: cd:args:get(index: ai):value);
					ai++;
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					collectExprLocals(expr: items:get(index: ii));
					ii++;
				}
			},
			Expression:MapLit: local Function([Expression] is ks, [Expression] is vs){
				local Int is ki: 0;
				while { ki < ks:length() } {
					collectExprLocals(expr: ks:get(index: ki));
					ki++;
				}
				local Int is vi: 0;
				while { vi < vs:length() } {
					collectExprLocals(expr: vs:get(index: vi));
					vi++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				collectExprLocals(expr: l);
				collectExprLocals(expr: r);
			},
			Expression:Unary: local Function(String is _op, Expression is e){
				collectExprLocals(expr: e);
			},
			Expression:FieldAccess: local Function(Expression is t, String is _f){
				collectExprLocals(expr: t);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectExprLocals(expr: inner);
				local Int is ai: 0;
				while { ai < args:length() } {
					collectExprLocals(expr: args:get(index: ai));
					ai++;
				}
			}
		] default {}
	}

	local Function of Boolean is isSelfIdent(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:Ident: local Function(String is name){
				if { name == ':' } then { res: true; }
			}
		] default {}
		return res;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Boolean is prevAsScope: classHasAsScope;
		classHasAsScope: false;
		local Int is ui: 0;
		while { ui < classDef:members:length() } {
			local Member is um: classDef:members:get(index: ui);
			if { um:name == 'using' && um:hasInit } then {
				match um:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									local Int is si: 0;
									while { si < segs:length() } {
										match segs:get(index: si) when [
											Expression:UsingAs: local Function(String is cn, [NamedArg] is _args){
												if { cn != 'Conditional' } then { classHasAsScope: true; }
											},
											Expression:ArrayLit: local Function([Expression] is innerSegs){
												local Int is ji: 0;
												while { ji < innerSegs:length() } {
													match innerSegs:get(index: ji) when [
														Expression:UsingAs: local Function(String is cn, [NamedArg] is _args){
															if { cn != 'Conditional' } then { classHasAsScope: true; }
														}
													] default {}
													ji++;
												}
											}
										] default {}
										si++;
									}
								}
							] default {}
							ii++;
						}
					}
				] default {}
			}
			ui++;
		}
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				localNames: Map();
				local Int is pi: 0;
				while { pi < m:params:length() } {
					localNames:set(key: m:params:get(index: pi):name, value: '1');
					pi++;
				}
				local Int is si: 0;
				while { si < m:body:length() } {
					collectStmtLocals(stmt: m:body:get(index: si));
					si++;
				}
				si: 0;
				while { si < m:body:length() } {
					checkStatement(stmt: m:body:get(index: si), issues: issues);
					si++;
				}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		}
		classHasAsScope: prevAsScope;
	}

	local Function of Boolean is isKeywordCall(String is name){
		return name == 'of' || name == 'is' || name == 'if' || name == 'as' || name == 'to' || name == 'in' || name == 'on' || name == 'each' || name == 'while' || name == 'times' || name == 'repeat' || name == 'run' || name == 'unless' || name == 'match';
	}

	local Function of Boolean is isCompilerSynthField(String is name){
		return name == '_backing' || name == '_tag' || name == '_variant_name';
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then {
			currentLine: stmt:line;
		}
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		local Int is issueLine: if({ expr:line > 0 }, { expr:line }, { currentLine });
		match expr when [
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				if { isSelfIdent(expr: target) && !isCompilerSynthField(name: fieldName) && !localNames:has(key: fieldName) } then {
					issues:push(item: LintIssue(
						line: issueLine,
						isWarning: isWarning(),
						message: "Unnecessary leading ':' on ':{{fieldName}}'; no local or parameter shadows '{{fieldName}}'."
					));
				}
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() >= 2 && segs:get(index: 0) == ':' } then {
					local String is first: segs:get(index: 1);
					if { first != '' && !isCompilerSynthField(name: first) && !localNames:has(key: first) } then {
						issues:push(item: LintIssue(
							line: issueLine,
							isWarning: isWarning(),
							message: "Unnecessary leading ':' on ':{{first}}'; no local or parameter shadows '{{first}}'."
						));
					}
				}
			},
			Expression:Call: local Function(CallData is cd){
				if { !classHasAsScope && !cd:isBareCall && isSelfIdent(expr: cd:target) && cd:name != '' && !isKeywordCall(name: cd:name) &&
					cd:name != 'fields' && cd:name != 'variants' && cd:name != 'firstVariant' &&
					!localNames:has(key: cd:name) } then {
					issues:push(item: LintIssue(
						line: issueLine,
						isWarning: isWarning(),
						message: "Unnecessary leading ':' on ':{{cd:name}}(...)'; use '{{cd:name}}(...)' directly."
					));
				}
			}
		] default {}
		traverseExpression(expr: expr, issues: issues);
	}
}
