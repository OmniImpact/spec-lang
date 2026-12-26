#! Package base:sys
#! System interaction, process execution, and execution frames.

## Represents an execution frame within a runtime call stack or error trace.

Form is StackFrame{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', SourceLocation]
	];

	## Source coordinate of this call frame.
	SourceLocation is location;

	## Enclosing class name (empty if standalone function).
	String is className: '';

	## Method or function name of this frame.
	String is methodName: '';

	## Initializes a stack frame.
	##
	## @param location: The source location where invocation occurred.
	## @param className: Name of the enclosing class.
	## @param methodName: Name of the executed method.
	replace Function is init(SourceLocation is location, String is className, String is methodName){
		:location: location;
		:className: className;
		:methodName: methodName;
	}

	## Formats the frame as a standardized stack trace line.
	##
	## @return: "Class:method (file:line:col)" form, omitting absent parts.
	replace Function of String is toString(){
		local String is locStr: '';
		if { location:line > 0 } then {
			locStr: " ({{location:toString()}})";
		}
		local String is cn: className;
		if { cn:length() > 0 } then {
			return "{{cn}}:{{methodName}}{{locStr}}";
		}
		return methodName . locStr;
	}
}
