#! Package base:tooling:lint:rules
#! Enforces transitive capability isolation for CIMV pure layers (`model/` and `view/`),
#! flagging direct or transitive calls to ambient OS/I/O providers (`File`, `Dir`, `Net`,
#! `Socket`, `Http`, `TlsClient`, `Process`, `Time`, `DateTime`, `AudioDevice`).

Class of LintRule is PureLayerCapabilityRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'analysis', WorkspaceIndex],
		['base', 'tooling', 'lint', [LintRule, LintIssue]],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Statement, Expression, CallData, NamedArg]],
		['base', 'struct', Map]
	];

	replace Function of String is id(){
		return 'pure-layer-capability';
	}

	replace Function of String is description(){
		return 'Flags direct or transitive ambient OS/I/O capability usage inside CIMV model/ and view/ layers.';
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of Boolean is isAmbientProvider(String is name){
		return name == 'File' || name == 'Dir' || name == 'Net' || name == 'Socket'
			|| name == 'Http' || name == 'TlsClient' || name == 'Process'
			|| name == 'Time' || name == 'DateTime' || name == 'AudioDevice';
	}

	local Function of String is pureLayerKind(ClassInfo is cls){
		local Array of String is segs: cls:namespaceSegments();
		if { segs:length() == 0 } then { return ''; }
		if { segs:get(index: 0, default: '') == 'base' } then { return ''; }
		local String is hit: '';
		times segs:length() { (Int is si)
			local String is s: segs:get(index: si, default: '');
			if { s == 'model' || s == 'view' } then {
				hit: s;
			}
		}
		return hit;
	}

	replace Function is checkProgramWithIndex(ProgramNode is program, WorkspaceIndex is index, [LintIssue] is issues){
		each program:classes { (ClassInfo is cls)
			local String is layer: pureLayerKind(cls: cls);
			if { layer != '' } then {
				checkPureClass(cls: cls, layer: layer, index: index, issues: issues);
			}
		}
	}

	local Function is checkPureClass(ClassInfo is cls, String is layer, WorkspaceIndex is index, [LintIssue] is issues){
		each cls:members { (Member is m)
			if { m:kind == MemberKind:METHOD && m:body:length() > 0 } then {
				local Map of Boolean is visited: Map();
				visited:set(key: "{{cls:name}}:{{m:name}}", value: true);
				local String is chain: findCapabilityInStmts(
					stmts: m:body, owner: cls, index: index, visited: visited, depth: 0
				);
				if { chain != '' } then {
					issues:push(item: LintIssue(
						line: m:line,
						isWarning: true,
						message: "CIMV '{{layer}}' class '{{cls:name}}:{{m:name}}' reaches ambient I/O capability via {{cls:name}}:{{m:name}} -> {{chain}}; inject an Interface port via Coordinator instead."
					));
				}
			}
		}
	}

	local Function of String is findCapabilityInStmts(
		[Statement] is stmts,
		ClassInfo is owner,
		WorkspaceIndex is index,
		Map of Boolean is visited,
		Int is depth
	){
		if { depth > 12 } then { return ''; }
		local String is found: '';
		each stmts { (Statement is st)
			if { found == '' } then {
				match st when [
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initExpr, Boolean is hasInit){
						if { hasInit } then {
							found: findCapabilityInExpr(expr: initExpr, owner: owner, index: index, visited: visited, depth: depth);
						}
					},
					Statement:Assign: local Function(Expression is _t, Expression is val){
						found: findCapabilityInExpr(expr: val, owner: owner, index: index, visited: visited, depth: depth);
					},
					Statement:Return: local Function(Expression is val, Boolean is hasVal){
						if { hasVal } then {
							found: findCapabilityInExpr(expr: val, owner: owner, index: index, visited: visited, depth: depth);
						}
					},
					Statement:Expr: local Function(Expression is e){
						found: findCapabilityInExpr(expr: e, owner: owner, index: index, visited: visited, depth: depth);
					}
				] default {}
			}
		}
		return found;
	}

	local Function of String is findCapabilityInExpr(
		Expression is expr,
		ClassInfo is owner,
		WorkspaceIndex is index,
		Map of Boolean is visited,
		Int is depth
	){
		local String is found: '';
		match expr when [
			Expression:Call: local Function(CallData is call){
				found: findCapabilityInCall(call: call, owner: owner, index: index, visited: visited, depth: depth);
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				found: findCapabilityInExpr(expr: l, owner: owner, index: index, visited: visited, depth: depth);
				if { found == '' } then {
					found: findCapabilityInExpr(expr: r, owner: owner, index: index, visited: visited, depth: depth);
				}
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				found: findCapabilityInExpr(expr: operand, owner: owner, index: index, visited: visited, depth: depth);
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				found: findCapabilityInStmts(stmts: body, owner: owner, index: index, visited: visited, depth: depth);
			}
		] default {}
		return found;
	}

	local Function of String is findCapabilityInCall(
		CallData is call,
		ClassInfo is owner,
		WorkspaceIndex is index,
		Map of Boolean is visited,
		Int is depth
	){
		local String is recvName: match(on: call:target, when: [
			Expression:Ident: local Function of String(String is id){ id },
			else: { '' }
		]);
		if { isAmbientProvider(name: recvName) } then {
			return "{{recvName}}:{{call:name}}";
		}
		local String is found: findCapabilityInExpr(expr: call:target, owner: owner, index: index, visited: visited, depth: depth);
		each call:args { (NamedArg is na)
			if { found == '' } then {
				found: findCapabilityInExpr(expr: na:value, owner: owner, index: index, visited: visited, depth: depth);
			}
		}
		if { found != '' } then { return found; }
		local ClassInfo is targetCls: if({ call:isBareCall || recvName == ':' || recvName == 'self' }, { owner }, { index:findClass(name: recvName) });
		if { targetCls:name == '' || targetCls:declKind == 'Interface' } then { return ''; }
		local String is key: "{{targetCls:name}}:{{call:name}}";
		if { visited:has(key: key) } then { return ''; }
		visited:set(key: key, value: true);
		each targetCls:members { (Member is tm)
			if { found == '' && tm:kind == MemberKind:METHOD && tm:name == call:name && tm:body:length() > 0 } then {
				local String is sub: findCapabilityInStmts(stmts: tm:body, owner: targetCls, index: index, visited: visited, depth: depth + 1);
				if { sub != '' } then {
					found: "{{targetCls:name}}:{{call:name}} -> {{sub}}";
				}
			}
		}
		return found;
	}
}
