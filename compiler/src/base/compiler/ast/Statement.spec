#! Package base:compiler:ast
#! One statement node, modeled as a sum type.
##
## Statements are represented as an enhanced enum (sum type): each variant
## carries only the payload fields relevant to its variant type, while shared
## product members (like source line) are defined once on the base enum.

Enum is Statement {
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	replace [[String]] is using: [
		['base', 'compiler', 'ast', [Type, Expression, NamedArg, ClassInfo]]
	];

	VarDecl([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit),
	Assign(Expression is assignTarget, Expression is assignValue),
	Return(Expression is returnExpr, Boolean is hasReturnExpr),
	ClassDecl(ClassInfo is nestedClass),
	Expr(Expression is exprStmt),
	Forward([NamedArg] is forwardArgs),

	## One-based source line where the statement starts.
	Int is line: 0;

	## One-based source column where the statement starts.
	Int is col: 1;

	## Sets the one-based source line (and optional column).
	##
	## @param line: Source line number.
	## @param col: One-based source column number.
	Function of Statement is setLine(Int is line, Int is col: 1){
		:line: line;
		if { col > 0 } then { :col: col; }
		return :;
	}
}
