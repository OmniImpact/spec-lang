#! Package base:tooling:lint:rules
#! Suggests template strings (`"...{{expr}}..."`) instead of `.` string concatenation with expressions.

Class of LintRule is TemplateStringRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', [LintRule, SourceMasker]]
	];

	local [String] is maskedLines: [];

	replace Function is checkSource(String is source, [LintIssue] is issues){
		maskedLines: [];
		local SourceMasker is masker: SourceMasker();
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

	local Function of Int is countStrLits(Expression is expr){
		local Int is count: 0;
		local Boolean is handled: false;
		match(on: expr, when: [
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
		], default: {});
		if { handled } then { return count; }
		return 0;
	}

	local Function of Int is countNonLits(Expression is expr){
		local Int is count: 0;
		local Boolean is handled: false;
		match(on: expr, when: [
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
		], default: {});
		if { handled } then { return count; }
		return 1;
	}

	local Function of Boolean is hasTextLit(Expression is expr){
		local Boolean is res: false;
		match(on: expr, when: [
			Expression:StringLit: local Function(String is v){
				if { v:trim():length() > 0 } then { res: true; }
			},
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					res: hasTextLit(expr: l) || hasTextLit(expr: r);
				}
			}
		], default: {});
		return res;
	}

	local Function of Boolean is hasStringCast(Expression is expr){
		local Boolean is res: false;
		match(on: expr, when: [
			Expression:Cast: local Function(Expression is _inner, String is target, [Expression] is _args){
				if { target == 'String' } then { res: true; }
			},
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					res: hasStringCast(expr: l) || hasStringCast(expr: r);
				}
			}
		], default: {});
		return res;
	}

	local Function of Boolean is isDotConcat(Expression is expr){
		local Boolean is res: false;
		match(on: expr, when: [
			Expression:Binary: local Function(String is op, Expression is _l, Expression is _r){
				if { op == '.' } then { res: true; }
			}
		], default: {});
		return res;
	}

	local Function is traverseNonConcat(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if { op == '.' } then {
					traverseNonConcat(expr: l, issues: issues);
					traverseNonConcat(expr: r, issues: issues);
					return;
				}
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}

	local Function of Boolean is hasDotNearLine(Int is startLn){
		local Int is ln: startLn;
		local Int is maxLn: startLn + 6;
		if { maxLn > maskedLines:length() } then { maxLn: maskedLines:length(); }
		while { ln <= maxLn } {
			if { ln >= 1 && maskedLines:get(index: ln - 1):contains(needle: '.') } then {
				return true;
			}
			ln++;
		}
		return false;
	}

	local Function of String is identName(Expression is expr){
		local String is res: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is name){
				res: name;
			}
		], default: {});
		return res;
	}

	local Function of Boolean is isSelfConcatAssign(Statement is stmt, String is targetName){
		local Boolean is ok: false;
		match(on: stmt, when: [
			Statement:Assign: local Function(Expression is lhs, Expression is rhs){
				local String is ln: identName(expr: lhs);
				if { ln != '' && (targetName == '' || ln == targetName) && isDotConcat(expr: rhs) } then {
					match(on: rhs, when: [
						Expression:Binary: local Function(String is _op, Expression is l, Expression is _r){
							if { identName(expr: l) == ln || isDotConcat(expr: l) } then {
								ok: true;
							}
						}
					], default: {});
				}
			}
		], default: {});
		return ok;
	}

	local Function is checkConsecutiveConcats([Statement] is stmts, [LintIssue] is issues){
		local Int is si: 0;
		while { si < stmts:length() } {
			local Statement is st: stmts:get(index: si);
			if { isSelfConcatAssign(stmt: st, targetName: '') } then {
				local String is varName: '';
				match(on: st, when: [
					Statement:Assign: local Function(Expression is lhs, Expression is _rhs){
						varName: identName(expr: lhs);
					}
				], default: {});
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
		match(on: expr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				checkConsecutiveConcats(stmts: body, issues: issues);
			}
		], default: {});
		if { isDotConcat(expr: expr) } then {
			local Int is litCount: countStrLits(expr: expr);
			local Int is nonLitCount: countNonLits(expr: expr);
			local Int is totalParts: litCount + nonLitCount;
			local Boolean is messy: hasStringCast(expr: expr) || litCount >= 2 || (totalParts >= 4 && hasTextLit(expr: expr));
			if { hasDotNearLine(startLn: expr:line) && litCount >= 1 && nonLitCount >= 1 && messy } then {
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
