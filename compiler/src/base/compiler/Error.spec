#! Package base:compiler
#! A compiler diagnostic with provenance.
##
## An [Error] carries a human-readable message, a structured [SourceLocation]
## coordinate span, plus a trace of [StackFrame] entries recording where
## in the compilation it arose and how it propagated (scan -> parse -> check -> generate).
## Producers append frames as the error moves up; `toString` renders message then
## trace, innermost first, so traced output reads like a story.

Class is Error{
	replace [String] is namespace: ['base', 'compiler'];

	replace [[String]] is using: [
		['base', 'compiler', [ErrorCode, DiagnosticRenderer]],
		['base', 'sys', StackFrame],
		['base', 'sys', SourceLocation]
	];

	## Standardized error code for this diagnostic.
	local ErrorCode is code: ErrorCode:TYPE_ERROR;

	## The diagnostic message.
	local String is message: '';

	## Optional actionable note.
	local String is note: '';

	## Enclosing user class name (when known).
	local String is className: '';

	## Enclosing user method name (when known).
	local String is methodName: '';

	## The source location span.
	local SourceLocation is location;

	## Propagation provenance, innermost first.
	local Array of StackFrame is trace: Array();

	## Initializes an error with its message, optional source location, error code, and note.
	##
	## @param message: Full diagnostic text.
	## @param location: Structured source location span.
	## @param code: Standardized error code.
	## @param note: Optional actionable note.
	## @param className: Enclosing user class name.
	## @param methodName: Enclosing user method name.
	replace Function is init(
		String is message,
		SourceLocation is location: (file: '', line: 0, col: 0, length: 0),
		ErrorCode is code: ErrorCode:TYPE_ERROR,
		String is note: '',
		String is className: '',
		String is methodName: ''
	){
		:message: message;
		:location: location;
		:code: code;
		:note: note;
		:className: className;
		:methodName: methodName;
		trace: Array();
	}

	## Appends a provenance frame carrying source coordinates.
	##
	## @param className: Name of the class that observed the error.
	## @param methodName: Name of the method that observed the error.
	## @param line: One-based line of the observation.
	## @param col: One-based column of the observation.
	Function is addTraceAt(String is className, String is methodName, Int is line, Int is col){
		local SourceLocation is loc: (file: location:getFile(), line: line, col: col);
		trace:add(item: StackFrame(location: loc, className: className, methodName: methodName));
	}

	## Appends a provenance frame carrying explicit file and source coordinates.
	Function is addTraceAtFile(String is className, String is methodName, String is file, Int is line, Int is col){
		local SourceLocation is loc: (file: file, line: line, col: col);
		trace:add(item: StackFrame(location: loc, className: className, methodName: methodName));
	}

	## Returns the standardized error code.
	Function of ErrorCode is getCode(){
		return code;
	}

	## Sets the standardized error code.
	Function is setCode(ErrorCode is code){
		:code: code;
	}

	## Returns the optional actionable note.
	Function of String is getNote(){
		return note;
	}

	## Sets the optional actionable note.
	Function is setNote(String is note){
		:note: note;
	}

	## Returns the diagnostic message.
	##
	## @return: Message string.
	Function of String is getMessage(){
		return message;
	}

	## Returns the structured source location.
	##
	## @return: [SourceLocation] span.
	Function of SourceLocation is getLocation(){
		return location;
	}

	## Sets or updates the structured source location.
	##
	## @param loc: The updated source location.
	Function is setLocation(SourceLocation is loc){
		location: loc;
	}

	## Returns the propagation trace.
	##
	## @return: [StackFrame] entries, innermost first.
	Function of Array of StackFrame is getTrace(){
		return trace;
	}

	## Renders the diagnostic using the standard Spec compiler format.
	##
	## @param color: Enables ANSI color output when true.
	## @return: Multi-line diagnostic text.
	Function of String is format(Boolean is color: false){
		return DiagnosticRenderer(color: color):render(
			code: code,
			message: message,
			location: location,
			trace: trace,
			note: note,
			className: className,
			methodName: methodName
		);
	}

	## Renders message, location, context, trace lines, and note in plain text.
	##
	## @return: Multi-line diagnostic text.
	replace Function of String is toString(){
		return format(color: false);
	}
}
