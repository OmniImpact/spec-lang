#! Package svgrender:view
#! Pure CLI output view for `svgrender`.

## Pure CIMV CLI output boundary for `svgrender`.
Class is CliView{
	replace [String] is namespace: ['svgrender', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Output()]
	];

	## Prints a standard output status line.
	Function is printInfo(String is msg){
		line(msg);
	}

	## Prints an error message.
	Function is printError(String is msg){
		line("Error: {{msg}}");
	}
}
