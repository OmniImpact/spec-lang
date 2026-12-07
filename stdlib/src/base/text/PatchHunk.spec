#! Package base:text
#! Single unified diff hunk (`@@ -oldStart,oldCount +newStart,newCount @@`).

## Represents one contiguous hunk inside a unified [Patch].
Class is PatchHunk{
	replace [String] is namespace: ['base', 'text'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## 1-based start line in the original file.
	Int is oldStart: 1;

	## Number of lines from the original file covered by this hunk.
	Int is oldCount: 0;

	## 1-based start line in the updated file.
	Int is newStart: 1;

	## Number of lines in the updated file covered by this hunk.
	Int is newCount: 0;

	## Hunk body lines prefixed with `' '`, `'-'`, or `'+'`.
	[String] is lines: [];

	## Formats the hunk in standard unified diff format.
	replace Function of String is toString(){
		local Array of String is parts: Array(["@@ -{{oldStart}},{{oldCount}} +{{newStart}},{{newCount}} @@"]);
		times(count: lines:length(), worker: local Function(Int is i){
			parts:add(item: lines:get(index: i));
		});
		return parts:join(separator: "\n");
	}
}
