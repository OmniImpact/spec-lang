#! Package base:sys
#! System interaction, process execution, and execution frames.

## Encapsulates source file provenance, line numbers, and column offsets.
##
## Used across compiler diagnostics, tokens, and runtime stack frames.

Form is SourceLocation{
	replace [String] is namespace: ['base', 'sys'];

	## File path or URI of the source file.
	String is file: '';

	## One-based line number in source.
	Int is line: 1;

	## One-based column number in source.
	Int is col: 1;

	## Length of the span in characters (0 when unspecified).
	Int is length: 0;

	## Formats the location as a standardized coordinate string.
	##
	## @return: "file:line:col", or "line:col" when no file is recorded.
	replace Function of String is toString(){
		local String is f: file;
		if { f:length() > 0 } then {
			return "{{f}}:{{line}}:{{col}}";
		}
		return "{{line}}:{{col}}";
	}
}
