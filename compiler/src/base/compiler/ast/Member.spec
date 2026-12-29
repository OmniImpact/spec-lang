#! Package base:compiler:ast
#! One class member: a method, field, or nested class definition.

Class is Member{
	replace [String] is namespace: ['base', 'compiler', 'ast'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', [Keyword, Token]],
		['base', 'compiler', 'ast', [Type, MemberKind, Parameter, Statement, Expression, ClassInfo]]
	];

	## Member category for enum dispatch.
	MemberKind is kind: MemberKind:FIELD;

	## One-based source line where the member was declared.
	Int is line: 0;

	## Source file where the member was declared (set by the loader;
	## preserved per-fragment when grouped classes merge).
	String is sourceFile: '';

	## Declared modifiers (e.g. replace, local, contained).
	[String] is modifiers: [];

	## Return type for methods; value type for fields.
	Type is memberType: Type:EMPTY;

	## Member identifier.
	String is name: '';

	## METHOD: formal parameter list.
	[Parameter] is params: [];

	## METHOD: explicit generic type parameters (`Function ... is name[T, U](...)`).
	[String] is explicitTypeParams: [];

	## METHOD: implementation statements.
	[Statement] is body: [];

	## METHOD (two-pass parsing): deferred body tokens (`{ ... }`) collected
	## during Pass 1 and cleared once Pass 2 populates [body].
	[Token] is deferredBodyTokens: [];
	Boolean is hasDeferredBody: false;

	## METHOD: true when declared with a trailing `;` and no `{ ... }` body block.
	Boolean is isAbstract: false;

	## METHOD: cached read-only purity for `.speci` (`0` = unknown, `1` = pure, `2` = mutating).
	Int is cachedPurity: 0;

	## METHOD: cached bitmask of parameters invoked synchronously in a loop or with post-call self access (`-1` = unknown).
	Int is cachedSyncCbMask: -1;

	## METHOD: cached bitmask of parameters mutated by this method (`-1` = unknown).
	Int is cachedMutParamMask: -1;

	## METHOD: cached bitmask of parameters that may escape this method (`-1` = unknown).
	Int is cachedEscapeParamMask: -1;

	## METHOD: true when synthesized by `GenericSpecializer` for a method-level generic instantiation.
	Boolean is isSpecializedGeneric: false;

	## METHOD: true when this method is an unspecialized compile-time scope template (`:`, `:variants()`, `:fields()`).
	Boolean is isScopeTemplate: false;

	## FIELD: initializer expression and its presence flag.
	Expression is initExpr: Expression:Unknown;
	Boolean is hasInit: false;

	## CLASS: the nested class descriptor.
	ClassInfo is nestedClass: ClassInfo:EMPTY;

	## Sets the one-based source line.
	##
	## @param line: Source line number.
	Function is setLine(Int is line){
		:line: line;
	}

	## Sets the declaring source file.
	##
	## @param file: Source file path.
	Function is setSourceFile(String is file){
		sourceFile: file;
	}

	## Releases statement and expression nodes once method emission finishes.
	Function is clearBody(){
		body: [];
		deferredBodyTokens: [];
		hasDeferredBody: false;
	}

	## Releases deferred body tokens once Pass 2 finishes parsing the method body.
	Function is clearDeferredBody(){
		deferredBodyTokens: [];
		hasDeferredBody: false;
	}

	## True when the member carries the given modifier. Modifiers are
	## keywords ([Keyword:LOCAL], [Keyword:CONTAINED], [Keyword:REPLACE],
	## [Keyword:MERGE]).
	##
	## @param kw: The modifier keyword.
	## @return: true when present in [modifiers].
	Function of Boolean is hasModifier(Keyword is kw){
		local String is target: kw:value();
		local Boolean is found: false;
		local Int is i: 0;
		while { !found && i < modifiers:length() } {
			if { modifiers:get(index: i) == target } then { found: true; }
			i++;
		}
		return found;
	}

	local Function of Boolean is typeHasUnboundSingleUpper(Type is ty, [String] is bound){
		if { ty:name:length() == 1 } then {
			local Int is b: ty:name:byteAt(index: 0);
			if { b >= 65 && b <= 90 } then {
				local Boolean is isBound: false;
				local Int is bi: 0;
				while { !isBound && bi < bound:length() } {
					if { bound:get(index: bi) == ty:name } then { isBound: true; }
					bi++;
				}
				if { !isBound } then { return true; }
			}
		}
		local Int is pi: 0;
		while { pi < ty:params:length() } {
			if { typeHasUnboundSingleUpper(ty: ty:params:get(index: pi), bound: bound) } then { return true; }
			pi++;
		}
		local Int is fi: 0;
		while { fi < ty:fnParams:length() } {
			if { typeHasUnboundSingleUpper(ty: ty:fnParams:get(index: fi), bound: bound) } then { return true; }
			fi++;
		}
		return false;
	}

	## Returns true when this member is a method-level generic template (explicit
	## type parameters or an unbound single-uppercase type variable not in [boundTypeParams]).
	Function of Boolean is isGenericTemplate([String] is boundTypeParams: []){
		if { kind != MemberKind:METHOD } then { return false; }
		if { explicitTypeParams:length() > 0 } then { return true; }
		if { typeHasUnboundSingleUpper(ty: memberType, bound: boundTypeParams) } then { return true; }
		local Int is pi: 0;
		while { pi < params:length() } {
			if { typeHasUnboundSingleUpper(ty: params:get(index: pi):paramType, bound: boundTypeParams) } then { return true; }
			pi++;
		}
		return false;
	}
}
