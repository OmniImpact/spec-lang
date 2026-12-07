#! Package base:compiler
#! The well-known names of the language: builtin type names and the
#! parser's sentinel markers.
##
## Centralized so passes reference intent (names:intName()) instead of
## scattering raw literals; a spelling change happens in exactly one
## place. Stateless utility: construct-and-call is the whole protocol.

Class is WellKnown{
	replace [String] is namespace: ['base', 'compiler'];

	replace [[String]] is using: [
		['base', 'compiler', 'ast', Primitive]
	];

	## The Int builtin type name.
	Function of String is intName(){
		return Primitive:INT:value();
	}

	## The Any builtin type name.
	Function of String is anyName(){
		return Primitive:ANY:value();
	}

	## The Void builtin type name.
	Function of String is voidName(){
		return Primitive:VOID:value();
	}

	## The Function builtin type name.
	Function of String is fnName(){
		return Primitive:FUNCTION:value();
	}

	## The List builtin type name.
	Function of String is listName(){
		return 'List';
	}

	## The String builtin type name.
	Function of String is stringName(){
		return Primitive:STRING:value();
	}

	## The Str builtin type name.
	Function of String is strName(){
		return 'Str';
	}

	## The Array builtin type name.
	Function of String is arrayName(){
		return 'Array';
	}

	## The Map builtin type name.
	Function of String is mapName(){
		return 'Map';
	}

	## The Buf builtin type name.
	Function of String is bufName(){
		return 'Buf';
	}

	## The SpecError root error class name.
	Function of String is specErrorName(){
		return 'SpecError';
	}

	## The Pool sysinternal class name.
	Function of String is poolName(){
		return 'Pool';
	}

	## The Loops control-flow provider name.
	Function of String is loopsName(){
		return 'Loops';
	}

	## The Conditional control-flow provider name.
	Function of String is conditionalName(){
		return 'Conditional';
	}

	## The Lazy evaluation provider name.
	Function of String is lazyName(){
		return 'Lazy';
	}

	## The void spelling for untyped method member types — delegates to
	## [voidName]: one canonical void spelling across the AST (the
	## lowercase split was historical legacy; normalized).
	Function of String is voidMemberType(){
		return voidName();
	}

	## The rejected legacy class-declaration spelling, recognized only to
	## produce its pointed diagnostic.
	Function of String is legacyClassSpelling(){
		return 'class';
	}

	## The implicit receiver identifier.
	Function of String is selfIdent(){
		return ':';
	}

	## The root class every class declaration derives from.
	Function of String is classHeader(){
		return 'Class';
	}

	## The root class every enum declaration derives from.
	Function of String is enumHeader(){
		return 'Enum';
	}

	## The true-literal lexeme.
	Function of String is boolTrue(){
		return 'true';
	}

	## The wildcard lexeme (all-members path access).
	Function of String is wildcard(){
		return '*';
	}
}
