#! Package base:compiler:checker
#! A semantic type error: source location span plus diagnostic, rendered with the
#! standard error presentation. Wraps [Error] so checker diagnostics carry
#! the same provenance story as scanner and parser diagnostics.

Class is TypeError{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	replace [[String]] is using: [
		['base', 'compiler', Error],
		['base', 'sys', SourceLocation],
		['base', 'sys', as Reflection()]
	];

	## One-based source line (0 when the error is program-level).
	Int is line: 0;

	## One-based source column (0 when unspecified).
	Int is col: 0;

	## Span length in characters (0 when unspecified).
	Int is length: 0;

	## Source file path (empty string when unspecified).
	String is file: '';

	## The diagnostic message.
	String is message: '';

	## Returns the structured source location span.
	##
	## @return: [SourceLocation] span.
	Function of SourceLocation is getLocation(){
		return SourceLocation(file: file, line: line, col: col, length: length);
	}

	## Renders the error with its provenance.
	##
	## @return: Multi-line diagnostic text.
	replace Function of String is toString(){
		local Error is e: Error(message: message, location: :getLocation());
		e:addTraceAt(className: Reflection:class(), methodName: Reflection:method(), line: line, col: col);
		return e:toString();
	}
}
