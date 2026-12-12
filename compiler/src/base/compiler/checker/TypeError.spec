#! Package base:compiler:checker
#! A semantic type error: source location span plus diagnostic, rendered with the
#! standard error presentation. Wraps [Error] so checker diagnostics carry
#! the same provenance story as scanner and parser diagnostics.

Class is TypeError{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	replace [[String]] is using: [
		['base', 'compiler', [Error, ErrorCode]],
		['base', 'sys', [SourceLocation, StackFrame]]
	];

	## Standardized error code for this diagnostic.
	ErrorCode is code: ErrorCode:TYPE_ERROR;

	## One-based source line (0 when the error is program-level).
	Int is line: 0;

	## One-based source column (0 when unspecified).
	Int is col: 0;

	## Span length in characters (0 when unspecified).
	Int is length: 0;

	## Source file path (empty string when unspecified).
	String is file: '';

	## Enclosing user class name (empty when program-level).
	String is className: '';

	## Enclosing user method name (empty when program-level).
	String is methodName: '';

	## The diagnostic message.
	String is message: '';

	## Optional actionable note.
	String is note: '';

	## Compilation trace frames (innermost first).
	Array of StackFrame is trace: Array();

	## Returns the structured source location span.
	##
	## @return: [SourceLocation] span.
	Function of SourceLocation is getLocation(){
		return SourceLocation(file: file, line: line, col: col, length: length);
	}

	## Builds the underlying unified [Error] diagnostic.
	Function of Error is toError(){
		local Error is e: (
			message: message,
			location: :getLocation(),
			code: code,
			note: note,
			className: className,
			methodName: methodName
		);
		times trace:length() { (Int is i)
			local StackFrame is f: trace:get(index: i);
			local SourceLocation is fl: f:getLocation();
			e:addTraceAtFile(
				className: f:getClassName(),
				methodName: f:getMethodName(),
				file: fl:getFile(),
				line: fl:getLine(),
				col: fl:getCol()
			);
		}
		return e;
	}

	## Renders the error with optional ANSI color.
	Function of String is format(Boolean is color: false){
		return :toError():format(color: color);
	}

	## Renders the error with its provenance.
	##
	## @return: Multi-line diagnostic text.
	replace Function of String is toString(){
		return format(color: false);
	}
}
