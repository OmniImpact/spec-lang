#! Package base:compiler
#! Stable diagnostic error codes for all compiler phases.

## Standardized compiler error codes shared across lexing, parsing, package loading,
## static type checking, and LLVM/IR code generation.
Enum of String is ErrorCode {
	replace [String] is namespace: ['base', 'compiler'];

	LEX_ERROR: 'E0100',
	SYNTAX_ERROR: 'E0200',
	LOAD_ERROR: 'E0300',
	TYPE_ERROR: 'E0400',
	UNKNOWN_SYMBOL: 'E0401',
	TYPE_MISMATCH: 'E0402',
	OVERLOAD_ERROR: 'E0403',
	ACCESS_ERROR: 'E0404',
	OWNERSHIP_ERROR: 'E0405',
	INHERITANCE_ERROR: 'E0406',
	CONTROL_FLOW_ERROR: 'E0407',
	CODEGEN_ERROR: 'E0500',

	## Returns the human-readable phase/category label for this error code.
	Function of String is kindLabel(){
		local String is c: value();
		if { c:startsWith(prefix: 'E01') } then { return 'LexError'; }
		if { c:startsWith(prefix: 'E02') } then { return 'SyntaxError'; }
		if { c:startsWith(prefix: 'E03') } then { return 'LoadError'; }
		if { c:startsWith(prefix: 'E05') } then { return 'CodegenError'; }
		return 'TypeError';
	}
}
