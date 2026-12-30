#! Package base:compiler:ast
#! Shared AST metadata sequence helpers supporting both `[...]` shorthand
#! (`ArrayLit`) and long-hand `List(...)` calls in `using`/`namespace` fields.

Class is AstMetadata{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [CallData, Expression]]
	];

	local held Function of Boolean is isListCall(CallData is data){
		if { data:name == 'List' } then { return true; }
		if { data:name != 'init' } then { return false; }
		return match(on: data:target, when: [
			Expression:Ident: local Function of Boolean(String is name){ return name == 'List'; },
			else: { false }
		]);
	}

	## True when [expr] is a metadata sequence (`[...]` or `List(...)`).
	held Function of Boolean is isSeqExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:ArrayLit: { true },
			Expression:Call: local Function of Boolean(CallData is data){
				return AstMetadata:isListCall(data: data);
			},
			else: { false }
		]);
	}

	## Extracts the element expressions of a `[...]` literal or `List(...)` call.
	held Function of [Expression] is extractSeqItems(Expression is expr){
		local [Expression] is out: [];
		match expr when [
			Expression:ArrayLit: local Function([Expression] is items){
				out: items;
			},
			Expression:Call: local Function(CallData is data){
				if { AstMetadata:isListCall(data: data) } then {
					times data:args:length() { (Int is ai)
						out:push(item: data:args:get(index: ai):value);
					}
				}
			},
			else: { }
		]
		return out;
	}

	## Normalizes long-hand `List(...)` calls in `using`/`namespace` metadata
	## into canonical `Expression:ArrayLit` nodes for uniform downstream handling.
	held Function of Expression is normalizeSeqExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:ArrayLit: local Function of Expression([Expression] is items){
				local [Expression] is norm: [];
				times items:length() { (Int is i)
					norm:push(item: AstMetadata:normalizeSeqExpr(expr: items:get(index: i)));
				}
				return Expression:ArrayLit(items: norm);
			},
			Expression:Call: local Function of Expression(CallData is data){
				if { !AstMetadata:isListCall(data: data) } then { return expr; }
				local [Expression] is norm: [];
				times data:args:length() { (Int is ai)
					norm:push(item: AstMetadata:normalizeSeqExpr(expr: data:args:get(index: ai):value));
				}
				return Expression:ArrayLit(items: norm);
			},
			else: { expr }
		]);
	}
}
