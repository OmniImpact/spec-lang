#! Package specifide:model
#! Structured compiler or orchestrator diagnostic displayed in the `Build` tab.

## Clickable diagnostic entry parsed from a headless NDJSON `diagnostic` event.
Class is BuildDiagnostic{
	replace [String] is namespace: ['specifide', 'model'];

	String is severity: 'error';
	String is source: '';
	String is code: '';
	String is file: '';
	Int is line: 0;
	Int is col: 0;
	String is message: '';
	String is formatted: '';

	## Returns a concise single-line display label for lists/dropdowns.
	Function of String is displayLabel(){
		local String is prefix: if({ code != '' }, { "[{{code}}] " }, { '' });
		local String is loc: if({ file != '' && line > 0 }, { "{{file}}:{{line}} — " }, { if({ file != '' }, { "{{file}} — " }, { '' }) });
		return "{{prefix}}{{loc}}{{message}}";
	}
}
