#! Package spechook
#! Thin CLI entry point for the Antigravity Spec code-review lifecycle hook.

## Reads one Antigravity hook JSON payload from standard input, delegates to
## [ReviewHookProcessor], and writes the JSON response to standard output.
Class is SpecHook{
	replace [String] is namespace: ['spechook'];

	merge [[String]] is using: [
		['base', 'struct', [List, Map]],
		['base', 'sys', as Input()],
		['base', 'sys', as Output()],
		['spechook', ReviewHookProcessor]
	];

	replace Function is init(Map of String is args){
		local String is payload: readAllStdin();
		local String is response: ReviewHookProcessor():process(payloadJson: payload);
		Output:line(text: response);
	}

	local Function of String is readAllStdin(){
		local [Byte] is buf: [];
		local Boolean is reading: true;
		while { reading } {
			local String is chunk: Input:readBytes(count: 4096);
			if { chunk:length() == 0 } then {
				reading: false;
			} else {
				buf:appendString(value: chunk);
			}
		}
		return buf:toString();
	}
}
