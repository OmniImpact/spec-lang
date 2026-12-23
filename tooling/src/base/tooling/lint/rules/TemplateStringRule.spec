#! Package base:tooling:lint:rules
#! Suggests template strings (`"...{{expr}}..."`) instead of `.` string concatenation with expressions.

Class of LintRule is TemplateStringRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [LintRule, SourceMasker]]
	];

	local [String] is maskedLines: [];

	replace Function is checkSource(String is source, [LintIssue] is issues){
		maskedLines: [];
		local SourceMasker is masker: ();
		source:lines():each(action: local Function(String is line){
			maskedLines:push(item: masker:maskLine(line: line));
		});
	}

	replace Function of String is id(){
		return 'template-string';
	}

	replace Function of String is description(){
		return 'Suggests template strings ("...{{expr}}...") when concatenating literals with expressions.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	local Function of String is tryConvertConcatToTemplate(String is rawExpr){
		local [String] is parts: [];
		local Int is start: 0;
		local Int is parenD: 0;
		local Int is brackD: 0;
		local Boolean is inSingle: false;
		local Boolean is inDouble: false;
		local Int is n: rawExpr:length();
		local Int is i: 0;
		while { i < n } {
			local String is ch: rawExpr:charAt(index: i, default: '');
			if { inSingle } then {
				if { ch == "\\" } then { return ''; }
				if { ch == "'" } then { inSingle: false; }
			} else {
				if { inDouble } then {
					return '';
				} else {
					if { ch == "'" } then {
						inSingle: true;
					} else {
						if { ch == '"' } then {
							return '';
						} else {
							if { ch == '(' } then { parenD: parenD + 1; }
							if { ch == ')' } then { parenD: parenD - 1; }
							if { ch == '[' } then { brackD: brackD + 1; }
							if { ch == ']' } then { brackD: brackD - 1; }
							if { parenD == 0 && brackD == 0 && ch == '.' && i > 0 && i + 1 < n } then {
								local String is prevCh: rawExpr:charAt(index: i - 1, default: '');
								local String is nextCh: rawExpr:charAt(index: i + 1, default: '');
								if { prevCh == ' ' && nextCh == ' ' } then {
									parts:push(item: rawExpr:substring(start: start, end: i):trim());
									start: i + 1;
								}
							}
						}
					}
				}
			}
			i: i + 1;
		}
		if { inSingle || inDouble || parenD != 0 || brackD != 0 } then { return ''; }
		parts:push(item: rawExpr:substring(start: start, end: n):trim());
		if { parts:length() < 2 } then { return ''; }

		local Array of String is outParts: Array();
		local Int is litCount: 0;
		local Int is exprCount: 0;
		times parts:length() { (Int is pi)
			local String is part: parts:get(index: pi);
			if { part == '' } then { return ''; }
			local Int is plen: part:length();
			if { plen >= 2 && part:startsWith(prefix: "'") && part:endsWith(suffix: "'") } then {
				local String is inner: part:substring(start: 1, end: plen - 1);
				if { inner:contains(needle: '"') || inner:contains(needle: '{{') || inner:contains(needle: "'") || inner:contains(needle: "\\") } then {
					return '';
				}
				outParts:add(item: inner);
				litCount: litCount + 1;
			} else {
				if { part:contains(needle: '"') || part:contains(needle: "'") || part:contains(needle: '{') || part:contains(needle: '}') } then {
					return '';
				}
				local String is cleanPart: part;
				if { cleanPart:startsWith(prefix: '(') && cleanPart:endsWith(suffix: ' as String)') } then {
					cleanPart: cleanPart:substring(start: 1, end: cleanPart:length() - 11):trim();
				}
				outParts:add(item: '{{' . cleanPart . '}}');
				exprCount: exprCount + 1;
			}
		}
		if { litCount == 0 || exprCount == 0 } then { return ''; }
		return '"' . outParts:join(separator: '') . '"';
	}

	local Function is collectLineFix(LintIssue is iss, Array of String is srcLines, [LintFix] is fixes){
		if { !iss:message:startsWith(prefix: 'Consider using a template string') || iss:line < 1 || iss:line > srcLines:length() } then { return; }
		local String is line: srcLines:get(index: iss:line - 1);
		if { !line:contains(needle: ' . ') || !line:trim():endsWith(suffix: ';') } then { return; }
		local Int is semiPos: line:length() - 1;
		while { semiPos > 0 && line:charAt(index: semiPos, default: '') != ';' } {
			semiPos: semiPos - 1;
		}
		local Int is rhsStart: -1;
		local Int is retPos: line:indexOf(search: 'return ', default: -1);
		if { retPos >= 0 && retPos < semiPos } then {
			rhsStart: retPos + 7;
		} else {
			local Int is colPos: line:indexOf(search: ': ', default: -1);
			if { colPos >= 0 && colPos < semiPos && !line:substring(start: 0, end: colPos):contains(needle: '(') } then {
				rhsStart: colPos + 2;
			}
		}
		if { rhsStart < 0 || rhsStart >= semiPos } then { return; }
		local String is tpl: tryConvertConcatToTemplate(rawExpr: line:substring(start: rhsStart, end: semiPos));
		if { tpl == '' } then { return; }
		fixes:push(item: LintFix(
			ruleId: id(),
			title: 'Convert string concatenation to template string',
			safe: true,
			edits: [TextEdit(startLine: iss:line, startCol: rhsStart, endLine: iss:line, endCol: semiPos, newText: tpl)]
		));
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		times issues:length() { (Int is ii)
			collectLineFix(iss: issues:get(index: ii), srcLines: srcLines, fixes: fixes);
		}
		return fixes;
	}

	local Function of Int is countStrLits(Expression is expr){
		local Int is count: 0;
		local Boolean is handled: false;
		match expr when [
			Expression:StringLit: local Function(String is _v){
				count: 1;
				handled: true;
			},
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					count: countStrLits(expr: l) + countStrLits(expr: r);
					handled: true;
				}
			}
		] default {}
		if { handled } then { return count; }
		return 0;
	}

	local Function of Int is countNonLits(Expression is expr){
		local Int is count: 0;
		local Boolean is handled: false;
		match expr when [
			Expression:StringLit: local Function(String is _v){
				count: 0;
				handled: true;
			},
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					count: countNonLits(expr: l) + countNonLits(expr: r);
					handled: true;
				}
			}
		] default {}
		if { handled } then { return count; }
		return 1;
	}

	local Function of Boolean is hasTextLit(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:StringLit: local Function(String is v){
				if { v:trim():length() > 0 } then { res: true; }
			},
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					res: hasTextLit(expr: l) || hasTextLit(expr: r);
				}
			}
		] default {}
		return res;
	}

	local Function of Boolean is hasTemplateUnsafeLit(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:StringLit: local Function(String is v){
				if { v:contains(needle: '"') || v:contains(needle: "\\") || v:contains(needle: '{{') } then {
					res: true;
				}
			},
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					res: hasTemplateUnsafeLit(expr: l) || hasTemplateUnsafeLit(expr: r);
				}
			}
		] default {}
		return res;
	}

	local Function of Boolean is hasStringCast(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:Cast: local Function(Expression is _inner, String is target, [Expression] is _args){
				if { target == 'String' } then { res: true; }
			},
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					res: hasStringCast(expr: l) || hasStringCast(expr: r);
				}
			}
		] default {}
		return res;
	}

	local Function of Boolean is isDotConcat(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:Binary: local Function(String is op, Expression is _l, Expression is _r){
				if { op == '.' } then { res: true; }
			}
		] default {}
		return res;
	}

	local Function is traverseNonConcat(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					traverseNonConcat(expr: l, issues: issues);
					traverseNonConcat(expr: r, issues: issues);
					return;
				}
			}
		] default {}
		traverseExpression(expr: expr, issues: issues);
	}

	local Function of Boolean is isAsciiDigit(String is ch){
		if { ch:length() == 0 } then { return false; }
		local Int is code: ch:byteAt(index: 0);
		return code >= 48 && code <= 57;
	}

	local Function of Boolean is lineHasConcatDot(String is ln){
		local Int is n: ln:length();
		local Int is i: 0;
		while { i < n } {
			if { ln:charAt(index: i, default: '') == '.' } then {
				local Boolean is prevDigit: i > 0 && isAsciiDigit(ch: ln:charAt(index: i - 1, default: ''));
				local Boolean is nextDigit: i + 1 < n && isAsciiDigit(ch: ln:charAt(index: i + 1, default: ''));
				if { !prevDigit && !nextDigit } then {
					return true;
				}
			}
			i++;
		}
		return false;
	}

	local Function of Boolean is hasDotNearLine(Int is startLn){
		local Int is ln: startLn;
		local Int is maxLn: startLn + 6;
		if { maxLn > maskedLines:length() } then { maxLn: maskedLines:length(); }
		while { ln <= maxLn } {
			if { ln >= 1 } then {
				local String is mline: maskedLines:get(index: ln - 1);
				if { lineHasConcatDot(ln: mline) } then {
					return true;
				}
				if { mline:contains(needle: ';') } then {
					return false;
				}
			}
			ln++;
		}
		return false;
	}

	local Function of String is identName(Expression is expr){
		local String is res: '';
		match expr when [
			Expression:Ident: local Function(String is name){
				res: name;
			}
		] default {}
		return res;
	}

	local Function of Boolean is isSelfConcatAssign(Statement is stmt, String is targetName){
		local Boolean is ok: false;
		match stmt when [
			Statement:Assign: local Function(Expression is lhs, Expression is rhs){
				local String is ln: identName(expr: lhs);
				if { ln != '' && (targetName == '' || ln == targetName) && isDotConcat(expr: rhs) } then {
					match rhs when [
						Expression:Binary: local Function(String is _op, Expression is l, Expression is _r){
							if { identName(expr: l) == ln || isDotConcat(expr: l) } then {
								ok: true;
							}
						}
					] default {}
				}
			}
		] default {}
		return ok;
	}

	local Function is checkConsecutiveConcats([Statement] is stmts, [LintIssue] is issues){
		local Int is si: 0;
		while { si < stmts:length() } {
			local Statement is st: stmts:get(index: si);
			if { isSelfConcatAssign(stmt: st, targetName: '') } then {
				local String is varName: '';
				match st when [
					Statement:Assign: local Function(Expression is lhs, Expression is _rhs){
						varName: identName(expr: lhs);
					}
				] default {}
				local Int is runEnd: si + 1;
				while { runEnd < stmts:length() && isSelfConcatAssign(stmt: stmts:get(index: runEnd), targetName: varName) } {
					runEnd++;
				}
				if { runEnd - si >= 3 && hasDotNearLine(startLn: st:line) } then {
					issues:push(item: LintIssue(
						line: st:line,
						isWarning: isWarning(),
						message: "Consecutive '.' concatenations to '{{varName}}'; consider combining into a template string."
					));
				}
				si: runEnd;
			} else {
				si++;
			}
		}
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		traverseClass(classDef: classDef, issues: issues);
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				checkConsecutiveConcats(stmts: m:body, issues: issues);
			}
			mi++;
		}
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				checkConsecutiveConcats(stmts: body, issues: issues);
			}
		] default {}
		if { isDotConcat(expr: expr) } then {
			local Int is litCount: countStrLits(expr: expr);
			local Int is nonLitCount: countNonLits(expr: expr);
			local Int is totalParts: litCount + nonLitCount;
			local Boolean is messy: hasStringCast(expr: expr) || litCount >= 2 || (totalParts >= 4 && hasTextLit(expr: expr));
			if { hasDotNearLine(startLn: expr:line) && litCount >= 1 && nonLitCount >= 1 && messy && !hasTemplateUnsafeLit(expr: expr) } then {
				issues:push(item: LintIssue(
					line: expr:line,
					isWarning: isWarning(),
					message: 'Consider using a template string ("...{{expr}}...") instead of `.` concatenation.'
				));
			}
			traverseNonConcat(expr: expr, issues: issues);
			return;
		}
		traverseExpression(expr: expr, issues: issues);
	}
}
