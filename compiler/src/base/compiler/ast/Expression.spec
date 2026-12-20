#! Package base:compiler:ast
#! One expression node, modeled as a sum type.
##
## Expressions are represented as an enhanced enum (sum type): each variant
## carries only the payload fields relevant to its variant type, while shared
## product members (source line and resolved type) are defined once on the
## base enum.

Enum is Expression {
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	replace [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, NamedArg, Statement, Parameter, CallData, ClassInfo]],
		['base', 'sys', as Conditional()]
	];

	StringLit(String is value),
	NumberLit(Int is value, String is text),
	FloatLit(String is text),
	BoolLit(Boolean is value),
	Ident(String is name),
	Path([String] is segments),
	ArrayLit([Expression] is items),
	MapLit([Expression] is keys, [Expression] is values),
	Cast(Expression is inner, String is target, [Expression] is args),
	FieldAccess(Expression is target, String is fieldName),
	Index(Expression is target, Expression is index),
	Call(CallData is call),
	Binary(String is op, Expression is left, Expression is right),
	Unary(String is op, Expression is operand),
	AnonFn(Type is returnType, [Parameter] is params, [Statement] is body),
	AnonClass(ClassInfo is cls, [NamedArg] is inputArgs),
	UsingAs(String is className, [NamedArg] is args),
	Unknown,

	## One-based source line where the expression starts.
	Int is line: 0;

	## One-based source column where the expression starts (0 when unspecified).
	Int is col: 0;

	## Span length in characters (0 when unspecified).
	Int is length: 0;

	## Semantic [SemType] sum-type node resolved by the checker.
	SemType is semType: SemType:Empty;

	## Optional alias for `UsingAs` (`as ClassName(args) is alias`).
	String is usingAsAlias: '';

	## True when this expression was directly enclosed in parentheses `(...)`.
	Boolean is parenthesized: false;

	## True when this `AnonFn` is a concurrent task closure (`ThreadScope:spawn`,
	## `ThreadScope:spawnTyped`, `Parallel:run`) whose captured boxed locals must be
	## snapshotted into isolated heap boxes at closure creation time.
	Boolean is isConcurrentTask: false;

	## When non-empty, this parenthesized single-argument expression resolved as
	## an implicit constructor call `implicitCtorType:init(self)` at a target-typed site.
	String is implicitCtorType: '';

	## Selected `init` overload index when [implicitCtorType] is non-empty.
	Int is implicitCtorOverload: 0;

	## Semantic type of the inner expression before implicit constructor wrapping.
	SemType is implicitCtorInnerSem: SemType:Empty;

	## Owner class name when this Path/FieldAccess resolved to a first-class method reference.
	String is methodRefOwner: '';

	## Method name when this Path/FieldAccess resolved to a first-class method reference.
	String is methodRefName: '';

	## Selected overload index for a first-class method reference (0 for primary).
	Int is methodRefOverload: 0;

	## True when this method reference targets a `held` (class-scoped) method.
	Boolean is methodRefIsHeld: false;

	## True when this method reference targets a constructor (`Class:init` factory).
	Boolean is methodRefIsCtor: false;

	## Bound arity (number of parameters exposed by the resulting Function value; -1 if unset).
	Int is methodRefBoundArity: -1;

	## True when this expression resolved to a raw C-ABI function pointer (`RawPtr`) on a `sysabi` class.
	Boolean is isSysAbiFnPtr: false;

	## Full parsed target [Type] for `Expression:Cast` (supports parameterized cast targets).
	Type is castTargetType: Type:EMPTY;

	## Narrowed root class name for `Expression:Path` when the root local was narrowed by `is`.
	String is pathRootType: '';

	## Sets the one-based source line and optional column/span length.
	##
	## @param line: Source line number.
	## @param col: Source column number.
	## @param length: Span length in characters.
	Function of Expression is setLine(Int is line, Int is col: 0, Int is length: 0){
		:line: line;
		if { col > 0 } then { :col: col; }
		if { length > 0 } then { :length: length; }
		return :;
	}

	## Sets the semantic [SemType] sum-type resolved by the checker.
	Function is setSemType(SemType is st){
		semType: st;
	}

	## Returns the semantic [SemType] resolved by the checker ([SemType:Empty] if unset).
	Function of SemType is getSemType(){
		return semType;
	}

	## Returns the value expression of the call argument at [index].
	##
	## @param index: The argument index.
	## @return: The argument's value expression.
	Function of Expression is argValue(Int is index){
		return match(on: :, when: [
			Expression:Call: local Function of Expression(CallData is call){
				local NamedArg is arg: call:args:get(index: index);
				return arg:value;
			},
			else: { Expression:Unknown }
		]);
	}

	## Returns the name of the call argument at [index].
	##
	## @param index: The argument index.
	## @return: The argument's name (empty for positional).
	Function of String is argName(Int is index){
		return match(on: :, when: [
			Expression:Call: local Function of String(CallData is call){
				local NamedArg is arg: call:args:get(index: index);
				return arg:name;
			},
			else: { '' }
		]);
	}

	## Returns the number of call arguments.
	##
	## @return: The argument count.
	Function of Int is argCount(){
		return match(on: :, when: [
			Expression:Call: local Function of Int(CallData is call){
				return call:args:length();
			},
			else: { 0 }
		]);
	}
}
